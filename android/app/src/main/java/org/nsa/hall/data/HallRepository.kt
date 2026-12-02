package org.nsa.hall.data

import android.content.Context
import android.os.Build
import android.os.StatFs
import androidx.room.withTransaction
import androidx.work.*
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.BuildConfig
import org.nsa.hall.security.*
import org.nsa.hall.transfer.TransferWorker
import org.nsa.hall.transfer.TransferScheduling
import org.nsa.hall.transfer.TerminalNotices
import org.nsa.hall.transfer.remainingStorageBudget
import org.nsa.hall.transfer.ContentHealth
import org.nsa.hall.transfer.Installation
import org.nsa.hall.transfer.SaveManager
import org.nsa.hall.transfer.StorageReconciliation
import org.nsa.hall.transfer.MaintenancePlan
import org.nsa.hall.transfer.CleanupRecorder
import org.nsa.hall.transfer.measureOwnedTree
import org.nsa.hall.transfer.requireOwnedChild
import org.nsa.hall.transfer.deletePrivateTree
import org.nsa.hall.transfer.syncDirectory
import org.nsa.hall.runtime.RuntimeLease
import org.nsa.hall.runtime.SessionReconciliation
import org.nsa.hall.runtime.reconcileStoppedSessionsUnderOperationLock
import java.io.File
import java.net.URLEncoder
import java.util.UUID
import java.util.concurrent.atomic.AtomicLong

class HallRepository(val context: Context) {
    val database = HallDatabase.open(context)
    val dao = database.dao()
    val preferences = Preferences(context)
    val api = Api(context, preferences)
    val trust = Trust(context)
    val catalog = MutableStateFlow<List<JSONObject>>(emptyList())
    val catalogueError = MutableStateFlow("")
    val catalogueErrorCode = MutableStateFlow("")
    val catalogueUpdated = MutableStateFlow("")
    val compatibilityRevision = MutableStateFlow(0L)
    val busy = MutableStateFlow(false)
    val ready = MutableStateFlow(false)
    val cleanupReceipt = MutableStateFlow<JSONObject?>(null)
    val initializationError = MutableStateFlow("")
    val recoveryWarning = MutableStateFlow("")
    val hasCatalogueCache = MutableStateFlow(false)
    val restoredCatalogue = MutableStateFlow(false)
    val catalogueContext = MutableStateFlow(JSONObject().put("query", "").put("genre", ""))
    val facts = File(context.filesDir, "content").apply { mkdirs() }
    val transferRoot = File(context.filesDir, "transfers").apply { mkdirs() }
    val operationLock = Mutex()
    val saveExchange by lazy { org.nsa.hall.transfer.SaveExchange(this) }
    private var cursor: String? = null
    private val catalogueRevision = AtomicLong()
    private val initializationLock = Mutex()
    private val policyLock = Mutex()
    private val catalogueCommitLock = Mutex()
    private val transferCommandLock = Mutex()
    val blockedVersions = MutableStateFlow<Set<String>>(emptySet())
    private val blockedReleases get() = blockedVersions.value
    private var initialized = false
    private val scheduledTransfers = java.util.concurrent.ConcurrentHashMap<String, Long>()
    private var coldTransfersReconciled = false
    private var exitHistoryChecked = false
    fun observeScheduledTransfer(id: String, generation: Long) { scheduledTransfers[id] = generation }
    internal fun observedTransferDeliveries(): Map<String, Long> = scheduledTransfers.toMap()
    /** Runs before either scheduler may resume old work. Task Manager need not
     * deliver a callback; process exit identity is consumed in the same durable
     * transaction as conservative pause, before a new visible command is ready. */
    private suspend fun reconcileSystemStopUnderInitializationLock() {
        if (exitHistoryChecked) return
        val exits = runCatching { context.getSystemService(android.app.ActivityManager::class.java)
            .getHistoricalProcessExitReasons(context.packageName, 0, 32)
            .filter { it.processName == context.packageName && it.reason == android.app.ApplicationExitInfo.REASON_USER_REQUESTED }
            .map { sha256("${it.pid}:${it.timestamp}:${it.reason}".toByteArray()) } }.getOrNull()
        operationLock.withLock { transferCommandLock.withLock {
            val seen = dao.fact("transfer-user-stops")?.value?.let(::JSONArray)?.strings().orEmpty()
            if (exits == null || exits.any { it !in seen }) {
                database.withTransaction {
                    dao.allTransfers().forEach { dao.systemPauseTransfer(it.id, it.commandGeneration, "用户或系统已结束上次下载；可信分块保留，请在大厅点击继续") }
                    if (exits != null) dao.putFact(Fact("transfer-user-stops", JSONArray((exits + seen).distinct().take(64)).toString()))
                }
                dao.allTransfers().filter { it.state == "system_paused" }.forEach { TransferScheduling(this@HallRepository).cancelJob(it.id) }
            }
        } }
        exitHistoryChecked = true
    }
    suspend fun scheduledTransferSnapshot(): List<TransferRecord> = initializationLock.withLock {
        reconcileSystemStopUnderInitializationLock()
        dao.allTransfers().filter { it.intent == "run" && it.ownerGameId == it.gameId && it.state !in setOf("failed", "completed", "cancelled") }
    }
    fun releaseRoot(game: String, release: String) = File(facts, "${safeId(game)}/versions/${safeId(release)}")
    fun saveRoot(game: String) = File(context.filesDir, "players/local/saves/${safeId(game)}/committed")
    fun settingRoot(game: String) = File(context.filesDir, "players/local/settings/${safeId(game)}").apply { mkdirs() }
    fun cacheBinding(manifest: JSONObject): String {
        val measured = capability()
        return sha256(("cache-v2:" + manifest.getString("release_id") + ':' + manifest.getJSONObject("runtime").toString() + ':' +
            manifest.getJSONObject("file_index").getString("sha256") + ':' + trust.slot(manifest, verifyFile = false).getString("library_sha256") + ':' +
            measured.optString("gpu_family") + ':' + measured.optString("gpu_driver_digest") + ':' + Build.FINGERPRINT).toByteArray())
    }
    fun cachePath(game: String, manifest: JSONObject): File = File(context.filesDir, "runtime-cache/${safeId(game)}/${cacheBinding(manifest)}")
    fun cacheRoot(game: String, manifest: JSONObject): File = cachePath(game, manifest).apply { mkdirs() }
    suspend fun initialize(transferDelivery: Boolean = false) = withContext(Dispatchers.IO) {
      DeviceCapabilities.start(context, trust.appBuildId)
      initializationLock.withLock {
        try {
        reconcileSystemStopUnderInitializationLock()
        if (!transferDelivery && !coldTransfersReconciled) {
            operationLock.withLock { transferCommandLock.withLock { TransferScheduling(this@HallRepository).recoverColdStart(observedTransferDeliveries()) } }
            coldTransfersReconciled = true
        }
        if (initialized) {
            if (catalogueContext.value.optString("endpoint") != api.endpoint()) catalogueCommitLock.withLock {
                catalogueRevision.incrementAndGet(); catalog.value = emptyList(); cursor = null
                hasCatalogueCache.value = false; restoredCatalogue.value = false; catalogueUpdated.value = ""; catalogueError.value = ""
                catalogueContext.value = CatalogueBinding(api.endpoint(), "", "").json()
                dao.putFact(Fact("catalogue-intent", catalogueContext.value.toString()))
            }
            return@withLock
        }
        operationLock.withLock {
        val cleanup = File(context.filesDir, "maintenance/cleanup-latest.json")
        if (cleanup.isFile && cleanup.length() in 1..65536 && !java.nio.file.Files.isSymbolicLink(cleanup.toPath())) cleanupReceipt.value = runCatching { strictObject(cleanup.readBytes()) }.getOrNull()
        val measured = capability()
        val cacheIdentity = compatibilityCacheIdentity(trust.appBuildId, trust.registryHash, measured, trust.executionBindings(measured))
        if (dao.fact("compatibility-cache-identity")?.value != cacheIdentity) invalidateCompatibilityCache(cacheIdentity)
        val cache = dao.fact("catalogue")?.value
        val snapshot = dao.fact("catalogue-context")?.value?.let(::JSONObject)
        val submitted = dao.fact("catalogue-intent")?.value?.let(::JSONObject)
        val restoredContext = restoreCatalogueContext(api.endpoint(), submitted, snapshot)
        val cachedEndpoint = dao.fact("catalogue-endpoint")?.value ?: dao.fact("catalogue-context")?.value?.let(::JSONObject)?.optString("endpoint")
        hasCatalogueCache.value = cache != null && (cachedEndpoint == null || cachedEndpoint == api.endpoint())
        catalog.value = if (hasCatalogueCache.value) JSONArray(cache!!).objects() else emptyList()
        catalogueUpdated.value = if (hasCatalogueCache.value) dao.fact("catalogue-updated")?.value.orEmpty() else ""
        catalogueContext.value = restoredContext
        if (submitted != null || snapshot != null) {
            catalog.value = restoredContext.optJSONArray("items")?.objects().orEmpty()
            catalogueUpdated.value = restoredContext.optString("updated_at")
            hasCatalogueCache.value = restoredContext.has("items")
            cursor = restoredContext.optString("next_cursor").takeUnless { it.isBlank() || it == "null" }
        }
        restoredCatalogue.value = hasCatalogueCache.value
        if (!RuntimeLease.held(context.filesDir)) trimSessionLogs()
        org.nsa.hall.transfer.IndexStore.reap(File(context.cacheDir, "indexes"))
        dao.expireSessionDiagnostics(System.currentTimeMillis() - 7L * 86400000); dao.trimSessionDiagnostics()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork("local-maintenance", ExistingPeriodicWorkPolicy.KEEP, PeriodicWorkRequestBuilder<org.nsa.hall.transfer.MaintenanceWorker>(12, java.util.concurrent.TimeUnit.HOURS).build())
        try { UsageObservations(this@HallRepository).resume() } catch (error: CancellationException) { throw error } catch (_: Exception) { /* Optional observations cannot prevent local recovery. */ }
        currentPolicy()?.let { policy -> trust.revokedKeys = policy.getJSONArray("revoked_key_ids").strings().toSet() + (dao.fact("policy-revoked:${endpointKey()}")?.value?.let(::JSONArray)?.strings().orEmpty()) }
        reconcileKnownBlocks()
        when (reconcileStoppedSessionsUnderOperationLock()) {
            is SessionReconciliation.Idle -> {
                SaveManager(this@HallRepository).recoverAllUnderOperationLock()
                Installation(this@HallRepository).recover()
            }
            SessionReconciliation.Owned -> Unit
            SessionReconciliation.Unknown -> error("无法确认游戏进程状态，继续保护资源与存档；请稍后重试")
        }
        StorageReconciliation(this@HallRepository).reconcile()
        initialized = true
        ready.value = true; initializationError.value = ""
        } } catch (error: Exception) { initializationError.value = error.message ?: "本地数据恢复尚未完成"; throw error }
        runCatching { TerminalNotices(this@HallRepository).recover() }
        scheduleDownloads()
      }
    }
    private suspend fun invalidateCompatibilityCache(cacheIdentity: String) {
        database.withTransaction {
            dao.allGames().forEach { old ->
                val detail = old.detail.takeIf { it.isNotBlank() }?.let(::JSONObject)?.apply { optJSONObject("game")?.let { put("game", invalidateCachedCompatibility(it)) } }
                dao.putGame(old.copy(summary = invalidateCachedCompatibility(JSONObject(old.summary)).toString(), detail = detail?.toString().orEmpty()))
            }
            dao.fact("catalogue")?.value?.let(::JSONArray)?.let { items -> dao.putFact(Fact("catalogue", JSONArray(items.objects().map(::invalidateCachedCompatibility)).toString())) }
            dao.fact("catalogue-context")?.value?.let(::JSONObject)?.let { snapshot ->
                snapshot.optJSONArray("items")?.let { snapshot.put("items", JSONArray(it.objects().map(::invalidateCachedCompatibility))) }
                dao.putFact(Fact("catalogue-context", snapshot.toString()))
            }
            dao.putFact(Fact("compatibility-cache-identity", cacheIdentity))

        }
        catalog.value = catalog.value.map { localSupport(invalidateCachedCompatibility(it)) }
        catalogueContext.value = JSONObject(catalogueContext.value.toString()).apply {
            optJSONArray("items")?.let { put("items", JSONArray(it.objects().map(::invalidateCachedCompatibility))) }
        }
        compatibilityRevision.value += 1
    }
    suspend fun refreshCapabilityPresentation(): Boolean = withContext(Dispatchers.IO) {
        if (!ready.value) return@withContext false
        catalogueCommitLock.withLock {
            val measured = capability()
            val identity = compatibilityCacheIdentity(trust.appBuildId, trust.registryHash, measured, trust.executionBindings(measured))
            if (dao.fact("compatibility-cache-identity")?.value == identity) return@withLock false
            catalogueRevision.incrementAndGet()
            invalidateCompatibilityCache(identity); busy.value = false
            true
        }
    }

    suspend fun refresh(query: String = "", genre: String = "", more: Boolean = false) = withContext(Dispatchers.IO) {
        val revision = catalogueRevision.incrementAndGet()
        val submittedQuery = limitCodePoints(query, 64)
        val binding = CatalogueBinding(api.endpoint(), submittedQuery, genre)
        var requestCursor: String? = null
        busy.value = true
        try {
            catalogueCommitLock.withLock {
                if (revision != catalogueRevision.get()) return@withContext
                val previous = CatalogueBinding.read(catalogueContext.value)
                if (more) {
                    require(previous == binding && hasCatalogueCache.value) { "筛选已改变，请先重新搜索再加载更多" }
                    requestCursor = cursor ?: return@withContext
                } else if (previous != binding) {
                    catalog.value = emptyList(); cursor = null
                    hasCatalogueCache.value = false; restoredCatalogue.value = false; catalogueUpdated.value = ""
                }
                // Persist the submitted intent before HTTP. A failed Q2 must
                // never restore Q1 results below a Q2 search field.
                dao.putFact(Fact("catalogue-intent", binding.json().toString()))
                catalogueContext.value = binding.json().apply { if (more) put("next_cursor", requestCursor) }
            }
            val params = buildList { add("limit=24"); if (submittedQuery.isNotBlank()) add("q=" + URLEncoder.encode(submittedQuery, "UTF-8")); if (genre.isNotBlank()) add("genre=" + URLEncoder.encode(genre, "UTF-8")); if (requestCursor != null) add("cursor=" + URLEncoder.encode(requestCursor, "UTF-8")) }
            val page = api.request("/v1/catalogue?" + params.joinToString("&"))
            val items = page.getJSONArray("items").objects()
            if (items.isNotEmpty()) {
                val evaluated = api.request("/v1/compatibility/evaluate", compatibilityContext().put("release_ids", JSONArray(items.map { it.getString("release_id") })))
                val byRelease = compatibilityEvaluations(evaluated).associateBy { it.getString("release_id") }
                items.forEach { item -> byRelease[item.getString("release_id")]?.getJSONObject("compatibility")?.let { item.put("compatibility", it) } }
            }
            items.forEach(::localSupport)
            if (revision != catalogueRevision.get()) return@withContext
            val resultItems = if (more) (catalog.value + items).distinctBy { it.getString("game_id") } else items
            val updated = page.optString("updated_at")
            val snapshot = binding.json().put("items", JSONArray(resultItems)).put("updated_at", updated).put("next_cursor", page.optString("next_cursor"))
            catalogueCommitLock.withLock {
            if (revision != catalogueRevision.get() || api.endpoint() != binding.endpoint) return@withContext
            database.withTransaction {
                dao.putFact(Fact("catalogue-context", snapshot.toString()))
                if (query.isBlank() && genre.isBlank()) { dao.putFact(Fact("catalogue", JSONArray(resultItems).toString())); dao.putFact(Fact("catalogue-updated", updated)); dao.putFact(Fact("catalogue-endpoint", api.endpoint())) }
                items.forEach { summary -> val id = summary.getString("game_id"); val old = dao.game(id); dao.putGame((old ?: GameRecord(id, summary.toString())).copy(summary = summary.toString())) }
            }
            if (revision != catalogueRevision.get()) return@withContext
            catalog.value = resultItems; catalogueUpdated.value = updated
            cursor = page.optString("next_cursor").takeUnless { it == "null" || it.isBlank() }
            catalogueContext.value = snapshot; hasCatalogueCache.value = true; restoredCatalogue.value = false
            catalogueError.value = ""
            catalogueErrorCode.value = ""
            }
            runCatching { updatePolicies() }
        } catch (error: CancellationException) { throw error }
        catch (error: Exception) { if (revision == catalogueRevision.get()) { catalogueError.value = error.message ?: "无法连接游戏目录"; catalogueErrorCode.value = (error as? ApiException)?.code.orEmpty() } } finally { if (revision == catalogueRevision.get()) busy.value = false }
    }
    suspend fun detail(id: String): JSONObject = withContext(Dispatchers.IO) {
        val capabilityVersion = compatibilityRevision.value
        try {
            val detail = api.request("/v1/games/${safeId(id)}")
            val evaluation = api.request("/v1/compatibility/evaluate", compatibilityContext().put("release_ids", JSONArray().put(detail.getJSONObject("game").getString("release_id"))))
            compatibilityEvaluations(evaluation).firstOrNull()?.optJSONObject("compatibility")?.let { detail.getJSONObject("game").put("compatibility", it) }
            localSupport(detail.getJSONObject("game"))
            catalogueCommitLock.withLock {
            require(capabilityVersion == compatibilityRevision.value) { "设备能力已更新，请刷新适配结果" }
            database.withTransaction {
                // Network waits must not restore a pre-install active pointer.
                val latest = dao.game(id) ?: GameRecord(id, detail.getJSONObject("game").toString())
                dao.putGame(latest.copy(summary = detail.getJSONObject("game").toString(), detail = detail.toString()))
            }
            }
            detail
        }
        catch (error: CancellationException) { throw error }
        catch (error: Exception) {
            // Authoritative refusal is not a network-success cache fallback.
            if (error is ApiException && error.status in listOf(401, 403, 404, 410)) {
                runCatching { updatePolicies() }
                throw error
            }
            val game = dao.game(id)
            if (game?.detail?.isNotEmpty() == true) JSONObject(game.detail).apply { localSupport(getJSONObject("game")); put("cached", true) } else throw error
        }
    }
    internal fun localSupport(summary: JSONObject): JSONObject {
        val blocked = summary.optString("release_id") in blockedReleases
        if (blocked) {
            if (!summary.optBoolean("known_blocked")) summary.optJSONObject("compatibility")?.let { summary.put("historical_compatibility", it) }
            summary.put("known_blocked", true)
        } else if (summary.optBoolean("known_blocked")) {
            summary.remove("known_blocked"); summary.remove("historical_compatibility")
            summary.put("compatibility", invalidateCachedCompatibility(summary).getJSONObject("compatibility"))
        }
        fun setSupport(status: String, reason: String) {
            summary.put("compatibility", JSONObject().put("status", status).put("reason_code", reason)
                .put("evaluated_at", java.time.Instant.now().toString()).put("known_limitations", JSONArray()))
        }
        if (blocked) { setSupport("blocked", "release_blocked"); return summary }
        val runtime = summary.optJSONObject("runtime")
        if (runtime != null) {
            try { trust.slot(summary, verifyFile = false) }
            catch (_: Exception) { setSupport("app_update_required", "compiled_runtime_mismatch"); return summary }
            summary.optJSONObject("minimum_capability")?.let {
                if (!meetsMinimum(capability(), it)) {
                    val missingGraphics = listOf("gpu_family", "gpu_driver_digest", "vulkan_api", "features").any { key -> it.has(key) && !capability().has(key) }
                    if (missingGraphics && DeviceCapabilities.probeState.value in setOf("not_started", "running")) setSupport("unverified", "capability_probe_pending")
                    else setSupport("unsupported", "minimum_capability")
                }
            }
        } else if (summary.optJSONObject("compatibility")?.optString("status") == "verified") setSupport("unverified", "local_admission_metadata_missing")
        return summary
    }
    private suspend fun reconcileKnownBlocks() = catalogueCommitLock.withLock {
        val policy = dao.fact("policy-releases:${endpointKey()}")?.value?.let(::JSONArray) ?: currentPolicy()?.optJSONArray("releases") ?: JSONArray()
        blockedVersions.value = policy.objects().filter { it.optString("state") == "blocked" }.map { it.getString("release_id") }.toSet()
        database.withTransaction {
            dao.allGames().forEach { old ->
                val detail = old.detail.takeIf(String::isNotBlank)?.let(::JSONObject)?.apply { localSupport(getJSONObject("game")) }
                dao.putGame(old.copy(summary = localSupport(JSONObject(old.summary)).toString(), detail = detail?.toString().orEmpty()))
            }
            dao.fact("catalogue")?.value?.let(::JSONArray)?.let { dao.putFact(Fact("catalogue", JSONArray(it.objects().map(::localSupport)).toString())) }
            dao.fact("catalogue-context")?.value?.let(::JSONObject)?.let { snapshot ->
                snapshot.optJSONArray("items")?.let { snapshot.put("items", JSONArray(it.objects().map(::localSupport))) }
                dao.putFact(Fact("catalogue-context", snapshot.toString()))
            }
        }
        catalog.value = catalog.value.map { localSupport(JSONObject(it.toString())) }
        catalogueContext.value = JSONObject(catalogueContext.value.toString()).apply { optJSONArray("items")?.let { put("items", JSONArray(it.objects().map(::localSupport))) } }
    }
    fun compatibilityContext(): JSONObject {
        val measured = capability()
        return JSONObject().put("app_version_code", BuildConfig.VERSION_CODE).put("app_build_id", trust.appBuildId)
            .put("runtime_registry_sha256", trust.registryHash).put("capability", measured).put("runtime_bindings", trust.executionBindings(measured))
    }
    fun capability() = DeviceCapabilities.read(context)
    suspend fun grant(manifest: JSONObject, objectKey: String, experimental: Boolean, network: android.net.Network? = null): JSONObject {
        val evaluation = api.request("/v1/compatibility/evaluate", compatibilityContext().put("release_ids", JSONArray().put(manifest.getString("release_id"))), network)
        compatibilityEvaluations(evaluation)
        return api.request("/v1/download-sessions", JSONObject().put("release_id", manifest.getString("release_id")).put("manifest_sha256", manifest.getString("_verified_sha256")).put("object_id", manifest.getJSONObject(objectKey).getString("object_id")).put("app_version_code", BuildConfig.VERSION_CODE).put("app_build_id", trust.appBuildId).put("runtime_registry_sha256", trust.registryHash).put("capability_context_id", evaluation.getString("capability_context_id")).put("experimental_acknowledged", experimental), network)
    }
    suspend fun enqueue(detail: JSONObject, cellular: Boolean, experimental: Boolean, source: androidx.activity.ComponentActivity? = null): String = operationLock.withLock {
        val summary = detail.getJSONObject("game"); val gameId = summary.getString("game_id"); val releaseId = summary.getString("release_id")
        dao.activeTransfer(gameId)?.let { existing ->
            require(existing.releaseId == releaseId && JSONObject(existing.manifest).optString("_verified_sha256") == detail.optString("manifest_sha256")) { "此游戏已有其他目标任务，请先处理原任务" }
            return@withLock existing.id
        }
        val envelope = api.request("/v1/releases/$releaseId/manifest")
        val manifest = trust.verify(envelope.toString().toByteArray(), "release", detail.getString("manifest_sha256"))
        require(manifest.getString("game_id") == gameId && manifest.getString("release_id") == releaseId)
        trust.slot(manifest)
        manifest.put("_verified_sha256", envelope.getString("payload_sha256"))
        manifest.put("_envelope", envelope)
        require(availableBytes() >= additionalBytes(manifest, 0, 0)) { "可用空间不足；需要下载文件、展开文件与安全预留空间" }
        // Recheck server authorization before persisting a task. The worker
        // obtains its own short-lived grant when it starts or resumes.
        grant(manifest, "archive", experimental)
        val task = TransferRecord(UUID.randomUUID().toString(), gameId, releaseId, manifest.toString(), total = checkedBytes(manifest.getJSONObject("archive").getString("bytes")), cellularApproved = cellular, experimentalApproved = experimental)
        transferCommandLock.withLock {
            dao.putTransfer(task)
            TransferScheduling(this@HallRepository).submit(task.id, source)
        }
        task.id
    }
    fun availableBytes() = StatFs(context.filesDir.absolutePath).availableBytes
    fun additionalBytes(manifest: JSONObject, downloaded: Long, installed: Long, allocatedFileIndex: Long = 0, allocatedChunkIndex: Long = 0, allocatedFinalIndex: Long = 0): Long {
        val archive = checkedBytes(manifest.getJSONObject("archive").getString("bytes")); val expanded = checkedBytes(manifest.getString("unpacked_bytes")); val working = checkedBytes(manifest.getString("working_bytes"))
        return remainingStorageBudget(archive, expanded, working,
            checkedBytes(manifest.getJSONObject("file_index").getString("bytes")), checkedBytes(manifest.getJSONObject("chunk_index").getString("bytes")),
            downloaded, installed, allocatedFileIndex, allocatedChunkIndex, allocatedFinalIndex)
    }
    fun scheduleDownloads() {
        TransferScheduling(this).wakeLegacy()
    }
    suspend fun transferAction(id: String, action: String, source: androidx.activity.ComponentActivity? = null) = transferCommandLock.withLock {
        when (action) {
            "pause" -> dao.pauseTransfer(id)
            "resume", "retry" -> dao.resumeTransfer(id)
            "cancel" -> dao.cancelTransfer(id)
            "cellular" -> dao.approveCellular(id)
            "cleanup" -> Unit
            else -> return@withLock
        }
        val scheduling = TransferScheduling(this)
        when (action) {
            "pause" -> scheduling.cancelJob(id)
            "cancel", "cleanup" -> { scheduling.cancelJob(id); scheduling.cleanup() }
            else -> scheduling.submit(id, source)
        }
    }
    suspend fun favorite(id: String) = database.withTransaction { dao.game(id)?.let { dao.putGame(it.copy(favorite = !it.favorite)) } }
    private suspend fun endpointKey() = sha256(api.endpoint().toByteArray())
    suspend fun currentPolicy(): JSONObject? {
        val key = endpointKey()
        val scope = dao.fact("policy-active:$key")?.value
        if (scope != null) return dao.fact("policy:$scope")?.value?.let(::JSONObject)
        val legacyEndpoint = dao.fact("policy-endpoint")?.value
        if (legacyEndpoint == null || legacyEndpoint == api.endpoint()) {
            val legacy = dao.fact("policy")?.value?.let(::JSONObject) ?: return null
            dao.putFact(Fact("policy-endpoint", api.endpoint()))
            return legacy
        }
        return null
    }
    suspend fun updatePolicies(network: android.net.Network? = null) {
        val response = api.policyResponse(network)
        policyLock.withLock { database.withTransaction {
            val envelope = response.envelope
            val incoming = trust.verify(envelope.toString().toByteArray(), "policy")
            val visibility = incoming.optString("visibility_scope", "legacy")
            require(visibility in setOf("official", "internal", "legacy"))
            val scope = response.scope + ":" + visibility
            val old = dao.fact("policy:$scope")?.value?.let(::JSONObject)
            val accepted = acceptPolicy(old, incoming, envelope.getString("payload_sha256"), scope)
            val key = sha256(response.endpoint.toByteArray())
            var previous = dao.fact("policy-releases:$key")?.value?.let(::JSONArray) ?: JSONArray()
            if (previous.length() == 0 && response.endpoint == api.endpoint()) currentPolicy()?.let { previous = mergeReleasePolicies(previous, it) }
            val merged = mergeReleasePolicies(previous, incoming)
            dao.putFact(Fact("policy:$scope", accepted.toString()))
            dao.putFact(Fact("policy-active:$key", scope))
            dao.putFact(Fact("policy-releases:$key", merged.toString()))
            val revoked = (dao.fact("policy-revoked:$key")?.value?.let(::JSONArray)?.strings().orEmpty() + accepted.getJSONArray("revoked_key_ids").strings()).toSortedSet()
            dao.putFact(Fact("policy-revoked:$key", JSONArray(revoked.toList()).toString()))
            if (response.endpoint == api.endpoint()) trust.revokedKeys = revoked
        } }
        reconcileKnownBlocks()
    }
    suspend fun requireIdle(gameId: String? = null) {
        require(dao.unfinished().none { gameId == null || it.gameId == gameId } && !RuntimeLease.held(context.filesDir)) { "请先返回并结束正在运行的游戏" }
    }
    private suspend fun requireLaunchPolicy(releaseId: String) {
        val policy = currentPolicy() ?: error("首次启动需要连接目录完成准备，请联网后重试")
        val known = dao.fact("policy-releases:${endpointKey()}")?.value?.let(::JSONArray) ?: policy.getJSONArray("releases")
        require(known.objects().none { it.getString("release_id") == releaseId && it.getString("state") == "blocked" }) { "此版本已暂停运行，请检查游戏更新" }
    }
    /** Also serializes policy publication against the final session claim. */
    internal suspend fun createSessionUnderOperationLock(id: String, gameId: String, releaseId: String): SessionRecord = policyLock.withLock {
        database.withTransaction {
            requireIdle(); requireLaunchPolicy(releaseId)
            require(dao.game(gameId)?.activeRelease == releaseId && dao.install(gameId, releaseId)?.state == "ready") { "启动目标已变化，请重新选择游戏" }
            val generation = Math.addExact(dao.fact("session-generation")?.value?.toIntOrNull() ?: 0, 1)
            dao.putFact(Fact("session-generation", generation.toString()))
            SessionRecord(id, gameId, releaseId, generation, "validating").also { dao.putSession(it) }
        }
    }
    internal suspend fun validateInstalledUnderOperationLock(install: InstallRecord, full: Boolean = false) {
        checkInstalledIntegrity(install, full)
        val manifest = JSONObject(install.manifest)
        val payload = trust.verify(manifest.getJSONObject("_envelope").toString().toByteArray(), "release", manifest.getString("_verified_sha256"), installedPayload = true)
        require(jsonEquivalent(payload, JSONObject(manifest.toString()).apply { remove("_envelope"); remove("_verified_sha256") }))
        require(manifest.getString("game_id") == install.gameId && manifest.getString("release_id") == install.releaseId)
        try { updatePolicies() } catch (error: CancellationException) { throw error } catch (error: Exception) { if (!manifest.getBoolean("offline_permitted")) throw error }
        policyLock.withLock { requireLaunchPolicy(install.releaseId) }
        trust.slot(manifest)
        require(meetsMinimum(capability(), manifest.getJSONObject("minimum_capability"))) { "此设备不满足运行能力" }
    }
    suspend fun preflight(gameId: String): Pair<GameRecord, InstallRecord> = operationLock.withLock { preflightUnderOperationLock(gameId) }
    internal suspend fun preflightUnderOperationLock(gameId: String): Pair<GameRecord, InstallRecord> {
        require(ready.value) { "正在恢复本地数据，请稍候" }; requireIdle()
        require(dao.allTransfers().none { it.gameId == gameId && it.state in listOf("installing", "verifying") }) { "正在校验或安装此游戏" }
        val game = dao.game(gameId) ?: error("游戏不存在")
        val install = dao.install(gameId, game.activeRelease) ?: error("请先下载并安装此游戏")
        checkInstalledIntegrity(install)
        val manifest = JSONObject(install.manifest)
        val authoritative = trust.verify(manifest.getJSONObject("_envelope").toString().toByteArray(), "release", manifest.getString("_verified_sha256"), installedPayload = true)
        require(jsonEquivalent(authoritative, JSONObject(manifest.toString()).apply { remove("_envelope"); remove("_verified_sha256") })) { "本地安装信息已变更，请重新校验" }
        require(manifest.getString("game_id") == gameId && manifest.getString("release_id") == install.releaseId)
        SaveManager(this).requireCompatibleRetainedSave(gameId, manifest)
        try { updatePolicies() } catch (error: CancellationException) { throw error } catch (error: Exception) { if (!manifest.getBoolean("offline_permitted")) throw error }
        policyLock.withLock { requireLaunchPolicy(install.releaseId) }
        trust.slot(manifest)
        val root = releaseRoot(gameId, install.releaseId)
        require(meetsMinimum(capability(), manifest.getJSONObject("minimum_capability"))) { "此设备不满足游戏所需的运行能力" }
        require(File(root, ".ready.json").isFile) { "游戏安装记录不完整，请修复" }
        require(availableBytes() >= maxOf(256 * 1024 * 1024L, checkedBytes(manifest.getString("working_bytes")))) { "运行所需空间不足" }
        return game to install
    }
    private suspend fun checkInstalledIntegrity(install: InstallRecord, full: Boolean = false) {
        val problem = if (install.state != "ready") "已标记为待修复" else StorageReconciliation(this).installationProblem(install, full = full)
        if (problem != null) {
            dao.putInstall(install.copy(state = "repair_required", healthy = false))
            throw IllegalStateException("游戏资源需要修复，请到管理游戏校验或重新下载")
        }
    }
    private suspend fun maintenanceUnderLock(action: String, gameId: String, keepSaves: Boolean): MaintenancePlan {
        require(action in setOf("resources", "saves", "cache", "settings", "temporary"))
        requireIdle(gameId.takeIf { it.isNotBlank() })
        val pending = dao.fact("pending-save")?.value?.let(::JSONObject)
        if (action in setOf("resources", "saves", "settings")) require(pending?.optString("game_id") != gameId) { "请先完成或取消此游戏的存档操作" }
        if (action in setOf("resources", "saves", "settings")) require(listOf("import-journal.json", "import-owner.json", "before-import").none { File(saveRoot(gameId).parentFile, it).exists() }) { "此游戏的存档恢复尚未完成，请先重试本地恢复" }
        if (action == "resources") require(dao.activeTransfer(gameId) == null && !Installation(this).hasPending(gameId)) { "请先完成下载任务与资源恢复" }
        val roots = mutableListOf<File>(); val labels = mutableListOf<String>()
        fun add(file: File, label: String) {
            val anchor = if (file.absolutePath.startsWith(context.cacheDir.absolutePath + File.separator)) context.cacheDir else context.filesDir
            requireOwnedChild(file, anchor); roots += file; labels += label
        }
        if (action == "resources") dao.installs(gameId).forEach { add(releaseRoot(gameId, it.releaseId), "游戏资源 " + JSONObject(it.manifest).optString("game_version", it.releaseId)) }
        if (action == "saves" || action == "resources" && !keepSaves) {
            add(saveRoot(gameId).parentFile!!, "当前存档与本地恢复材料")
            add(File(context.filesDir, "players/local/backups/${safeId(gameId)}"), "本地存档备份")
        }
        if (action == "cache") add(File(context.filesDir, "runtime-cache/${safeId(gameId)}"), "可重建游戏缓存")
        if (action == "settings") add(File(context.filesDir, "players/local/settings/${safeId(gameId)}"), "此游戏的本地设置")
        if (action == "temporary") {
            add(File(context.cacheDir, "exports"), "历史导出临时目录"); add(File(context.cacheDir, "save-import"), "历史导入临时目录")
            val keep = pending?.optString("file").orEmpty()
            val exchange = File(context.filesDir, "save-exchange"); requireOwnedChild(exchange, context.filesDir)
            require(!java.nio.file.Files.isSymbolicLink(exchange.toPath()))
            exchange.listFiles().orEmpty().filter { it.isFile && it.name.matches(Regex("[A-Za-z0-9.-]+\\.nsa-save\\.zip(?:\\.partial)?")) && (keep.isEmpty() || it.name != keep && !it.name.startsWith("$keep.")) }
                .sortedBy { it.name }.forEach { add(it, "无引用的存档交换临时文件") }
        }
        var bytes = 0L; var files = 0L
        val identity = StringBuilder("$action:$gameId:$keepSaves:").append(dao.game(gameId)?.activeRelease).append(':').append(pending?.optString("id"))
        roots.forEach { root -> val size = measureOwnedTree(root); bytes = Math.addExact(bytes, size.bytes); files = Math.addExact(files, size.files); identity.append('|').append(root.absolutePath).append(':').append(size.fingerprint) }
        val commit = gameId.takeIf { it.isNotBlank() }?.let { dao.fact("save-index:$it")?.value?.let(::JSONObject)?.optString("committed_at") }.orEmpty()
        identity.append(':').append(commit)
        return MaintenancePlan(action, gameId, keepSaves, sha256(identity.toString().toByteArray()), bytes, files, commit, roots, labels)
    }
    suspend fun maintenancePlan(action: String, gameId: String = "", keepSaves: Boolean = true) = withContext(Dispatchers.IO) {
        if (action == "old-versions") org.nsa.hall.transfer.ContentHealth(this@HallRepository).collectionPlan(gameId)
        else operationLock.withLock { maintenanceUnderLock(action, gameId, keepSaves) }
    }
    suspend fun executeMaintenance(plan: MaintenancePlan): JSONObject = withContext(Dispatchers.IO) {
        if (plan.action == "old-versions") return@withContext org.nsa.hall.transfer.ContentHealth(this@HallRepository).collect(plan)
        operationLock.withLock {
        val fresh = maintenanceUnderLock(plan.action, plan.gameId, plan.keepSaves)
        require(fresh.identity == plan.identity) { "清理范围已变化，请重新检查并确认" }
        val receipt = CleanupRecorder(this@HallRepository, plan.action, plan.gameId, fresh.targets, fresh.labels)
        var failure: Throwable? = null
        try {
            fun remove(root: File) { deletePrivateTree(root); root.parentFile?.takeIf { it.isDirectory }?.let(::syncDirectory) }
            if (plan.action == "resources") {
                dao.installs(plan.gameId).forEach { record ->
                    dao.putInstall(record.copy(state = "repair_required", healthy = false)); remove(releaseRoot(plan.gameId, record.releaseId)); dao.deleteInstall(plan.gameId, record.releaseId)
                }
                dao.gameRelease(plan.gameId, "")
                if (!plan.keepSaves) fresh.targets.takeLast(2).forEach(::remove)
            } else fresh.targets.forEach(::remove)
            if (plan.action == "saves" || plan.action == "resources" && !plan.keepSaves) { dao.deleteFact("save-index:${plan.gameId}"); dao.deleteFact("save-seq:${plan.gameId}") }
            if (plan.action == "settings") dao.gameSettings(plan.gameId, "{}")
            if (plan.action in setOf("cache", "resources")) dao.deleteFact("runtime-cache:${plan.gameId}")
        } catch (error: Throwable) { failure = error; throw error }
        finally { receipt.finish(failure) }
        cleanupReceipt.value!!
    } }
    suspend fun deleteResources(gameId: String, keepSaves: Boolean) = executeMaintenance(maintenancePlan("resources", gameId, keepSaves))
    suspend fun clearCache(gameId: String) = executeMaintenance(maintenancePlan("cache", gameId))
    suspend fun trimSessionLogs(maximum: Long = 48L * 1024 * 1024): org.nsa.hall.transfer.LogCollectionResult {
        val result = org.nsa.hall.transfer.collectSessionLogs(File(context.filesDir, "sessions"), maximum)
        val receipt = JSONObject().put("completed_at", result.completedAt).put("deleted_files", result.deletedFiles)
            .put("deleted_bytes", result.deletedBytes.toString()).put("remaining_bytes", result.remainingBytes.toString())
            .put("expired_files", result.expiredFiles).put("failed_files", result.failedFiles)
            .put("maximum_bytes", result.maximumBytes.toString()).put("complete", result.complete).toString()
        database.withTransaction {
            dao.putFact(Fact("local-cleanup:${result.completedAt}-${UUID.randomUUID()}", receipt))
            dao.putFact(Fact("local-cleanup-latest", receipt))
            dao.facts("local-cleanup:%", 129).sortedByDescending { it.key }.forEachIndexed { index, fact ->
                val at = runCatching { JSONObject(fact.value).getLong("completed_at") }.getOrDefault(0)
                if (index >= 100 || at < result.completedAt - 7L * 86400000) dao.deleteFact(fact.key)
            }
        }
        return result
    }
    suspend fun resetSettings(gameId: String) = executeMaintenance(maintenancePlan("settings", gameId))
    suspend fun deleteSaves(gameId: String) = executeMaintenance(maintenancePlan("saves", gameId))
    suspend fun rollback(gameId: String) = operationLock.withLock {
        requireIdle()
        require(dao.activeTransfer(gameId) == null && !Installation(this).hasPending(gameId)) { "请先完成下载任务与资源清理" }
        val game = dao.game(gameId) ?: error("游戏不存在")
        require(dao.fact("pending-save")?.value?.let(::JSONObject)?.optString("game_id") != gameId) { "请先完成存档操作" }
        val previous = ContentHealth(this).rollbackCandidate(gameId) ?: error("没有适用于当前 App 与存档的本地可用旧版本")
        validateInstalledUnderOperationLock(previous, full = true)
        SaveManager(this).recoverUnderOperationLock(gameId)
        if (saveRoot(gameId).walkTopDown().any { it.isFile }) SaveManager(this).backupUnderOperationLock(gameId, "before-rollback")
        database.withTransaction {
            dao.putFact(Fact("rollback:$gameId", JSONObject().put("from_release_id", game.activeRelease).put("to_release_id", previous.releaseId).put("at", java.time.Instant.now().toString()).toString()))
            dao.gameRelease(gameId, previous.releaseId)
        }
    }
}
fun JSONArray.objects() = (0 until length()).map { getJSONObject(it) }
