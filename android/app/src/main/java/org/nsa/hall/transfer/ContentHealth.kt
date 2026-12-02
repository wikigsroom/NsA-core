package org.nsa.hall.transfer

import androidx.room.withTransaction
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.sync.withLock
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.BuildConfig
import org.nsa.hall.data.*
import org.nsa.hall.security.*
import java.io.File
import java.nio.file.Files
import java.time.Instant
import java.util.zip.ZipFile
import kotlin.coroutines.coroutineContext

internal fun priorInstallations(records: List<InstallRecord>, active: InstallRecord): List<InstallRecord> {
    val order = compareBy<InstallRecord> { it.installed }.thenBy { it.releaseId }
    return records.filter { it.gameId == active.gameId && order.compare(it, active) < 0 }.sortedWith(order.reversed())
}

/** Local rollback confidence; never a catalogue compatibility or QA approval. */
class ContentHealth(private val repository: HallRepository) {
    private val dao = repository.dao
    private fun identity(manifest: JSONObject) = JSONObject()
        .put("manifest_sha256", manifest.getString("_verified_sha256"))
        .put("app_build_id", repository.trust.appBuildId).put("registry_sha256", repository.trust.registryHash)
        .put("app_version_code", BuildConfig.VERSION_CODE)

    internal suspend fun stageUnderOperationLock(session: SessionRecord) {
        if (session.state != "ended" || session.error.isNotBlank() || session.saveSeq < 1) return
        val record = dao.install(session.gameId, session.releaseId) ?: return
        val trace = dao.sessionDiagnostic(session.id)?.payload?.let(::JSONObject) ?: return
        val phases = trace.getJSONArray("phases").objects().map { it.getString("phase") }.toSet()
        if (!phases.containsAll(setOf("first_frame", "interactive", "save_committed", "exit_complete", "return_to_hall"))) return
        val index = dao.fact("save-index:${session.gameId}")?.value?.let(::JSONObject) ?: return
        if (index.optString("kind") != "native" || index.optString("session_id") != session.id || index.optString("source_release_id") != session.releaseId || index.optLong("native_commit_seq") != session.saveSeq) return
        val candidate = identity(JSONObject(record.manifest)).put("session_id", session.id)
            .put("game_id", session.gameId).put("release_id", session.releaseId)
            .put("save_revision", index.getLong("revision")).put("created_at", Instant.now().toString())
        dao.putFact(Fact("content-health-candidate:${session.gameId}", candidate.toString()))
    }

    suspend fun confirm(game: String) = repository.operationLock.withLock {
        repository.requireIdle()
        val candidate = dao.fact("content-health-candidate:$game")?.value?.let(::JSONObject) ?: error("请先完成一次正常游玩、保存并退出，再确认本地可用版本")
        val release = candidate.getString("release_id")
        require(dao.game(game)?.activeRelease == release) { "游戏版本已变化，请重新游玩确认" }
        val session = dao.session(candidate.getString("session_id")) ?: error("本次游玩记录已过期，请重新游玩")
        require(session.state == "ended" && session.error.isBlank() && session.releaseId == release)
        val record = dao.install(game, release) ?: error("安装记录缺失")
        require(jsonEquivalent(identity(JSONObject(record.manifest)), JSONObject(candidate.toString()).apply { listOf("session_id", "game_id", "release_id", "save_revision", "created_at").forEach { remove(it) } })) { "App 或运行组件已变化，请重新游玩确认" }
        repository.validateInstalledUnderOperationLock(record, full = true)
        val index = dao.fact("save-index:$game")?.value?.let(::JSONObject) ?: error("缺少有效存档")
        require(index.getLong("revision") == candidate.getLong("save_revision") && index.optString("session_id") == session.id && index.optString("source_release_id") == release)
        require(index.getString("compatibility_group") == JSONObject(record.manifest).getJSONObject("save").getString("compatibility_group"))
        val root = repository.saveRoot(game)
        val files = JSONArray()
        root.walkTopDown().onEnter { require(!Files.isSymbolicLink(it.toPath())); true }.forEach { file ->
            coroutineContext.ensureActive(); require(!Files.isSymbolicLink(file.toPath()))
            if (file.isFile) { require(files.length() < 100000); files.put(JSONObject().put("path", file.relativeTo(root).invariantSeparatorsPath).put("bytes", file.length().toString()).put("sha256", sha256Checked(file))) }
        }
        require(files.length() > 0) { "存档尚未写入文件，请重新保存" }
        val health = JSONObject(candidate.toString()).put("confirmed_at", Instant.now().toString())
            .put("player_confirmed_operable", true).put("save_files_sha256", sha256(canonicalIndexBytes(files)))
        repository.database.withTransaction {
            dao.putInstall(record.copy(healthy = true))
            dao.putFact(Fact("content-health:$game:$release", health.toString()))
            dao.deleteFact("content-health-candidate:$game")
        }
    }

    internal suspend fun healthy(record: InstallRecord): Boolean {
        if (!record.healthy || record.state != "ready") return false
        val fact = dao.fact("content-health:${record.gameId}:${record.releaseId}")?.value?.let(::JSONObject) ?: return false
        val manifest = JSONObject(record.manifest)
        return fact.optBoolean("player_confirmed_operable") && fact.optString("manifest_sha256") == manifest.getString("_verified_sha256") && fact.optString("app_build_id") == repository.trust.appBuildId && fact.optString("registry_sha256") == repository.trust.registryHash
    }

    internal suspend fun olderInstallations(game: String): List<InstallRecord> {
        val active = dao.game(game)?.activeRelease?.let { dao.install(game, it) } ?: return emptyList()
        return priorInstallations(dao.installs(game), active)
    }
    internal suspend fun rollbackCandidate(game: String): InstallRecord? {
        val active = dao.game(game)?.activeRelease ?: return null
        val save = dao.fact("save-index:$game")?.value?.let(::JSONObject)
        val group = save?.optString("compatibility_group") ?: dao.install(game, active)?.manifest?.let(::JSONObject)?.getJSONObject("save")?.getString("compatibility_group")
        for (record in olderInstallations(game)) {
            if (record.releaseId == active || !healthy(record) || JSONObject(record.manifest).getJSONObject("save").getString("compatibility_group") != group) continue
            try { repository.validateInstalledUnderOperationLock(record, full = true); return record }
            catch (error: CancellationException) { throw error }
            catch (_: Exception) { /* Try the next locally confirmed compatible version. */ }
        }
        return null
    }

    private suspend fun collectionUnderLock(game: String): MaintenancePlan {
        repository.requireIdle()
        require(dao.activeTransfer(game) == null && !Installation(repository).hasPending(game)) { "请先完成下载、恢复与清理" }
        require(dao.fact("pending-save")?.value?.let(::JSONObject)?.optString("game_id") != game) { "请先完成存档操作" }
        val active = dao.game(game)?.activeRelease ?: error("没有可清理的安装版本")
        val current = dao.install(game, active) ?: error("当前版本记录不完整，请先修复")
        require(healthy(current)) { "请先确认当前版本在本机可用，再清理旧版本" }
        repository.validateInstalledUnderOperationLock(current, full = true)
        val retained = mutableSetOf(active)
        val previous = rollbackCandidate(game)
        if (previous != null) retained.add(previous.releaseId)
        else if (olderInstallations(game).any { it.healthy }) {
            error("旧版本的运行条件暂未确认，已保留供恢复检查")
        }
        dao.fact("save-index:$game")?.value?.let(::JSONObject)?.optString("source_release_id")?.let(retained::add)
        val backups = File(repository.context.filesDir, "players/local/backups/${safeId(game)}")
        for (file in backups.listFiles().orEmpty().filter { it.name.endsWith(".nsa-save.zip") }) {
            // An unreadable backup prevents collection; never guess its origin.
            requireOwnedChild(file, repository.context.filesDir)
            ZipFile(file).use { zip ->
                val entry = zip.getEntry("backup.json") ?: error("备份来源信息不完整，旧版本已保留")
                require(entry.size in 1..1048576)
                retained.add(strictObject(zip.getInputStream(entry).use { it.readBounded(1048577) }).getString("source_release_id"))
            }
        }
        val candidates = dao.installs(game).filter { it.releaseId !in retained }
        val targets = candidates.map { repository.releaseRoot(game, it.releaseId) }
        var bytes = 0L; var files = 0L
        val binding = StringBuilder("old-versions:$game:$active:").append(repository.trust.registryHash)
            .append(':').append(dao.fact("save-index:$game")?.value).append(':').append(retained.sorted().joinToString(","))
        candidates.zip(targets).forEach { (record, root) ->
            requireOwnedChild(root, repository.context.filesDir)
            val measure = measureOwnedTree(root)
            bytes = Math.addExact(bytes, measure.bytes); files = Math.addExact(files, measure.files)
            binding.append('|').append(record.releaseId).append(':').append(record.state).append(':').append(record.manifest).append(':').append(measure.fingerprint)
        }
        val labels = candidates.map { record ->
            val version = JSONObject(record.manifest).optString("game_version").ifBlank { record.releaseId }
            "版本 $version（${record.releaseId}，清理后失去该回退选择）"
        }
        return MaintenancePlan("old-versions", game, true, sha256(binding.toString().toByteArray()), bytes, files,
            dao.fact("save-index:$game")?.value?.let(::JSONObject)?.optString("committed_at").orEmpty(), targets, labels)
    }
    suspend fun collectionPlan(game: String): MaintenancePlan = repository.operationLock.withLock { collectionUnderLock(game) }
    /** Confirmation re-evaluates ownership, live references and byte fingerprints. */
    suspend fun collect(plan: MaintenancePlan): JSONObject = repository.operationLock.withLock {
        require(plan.action == "old-versions")
        val fresh = collectionUnderLock(plan.gameId)
        require(fresh.identity == plan.identity) { "版本或回退条件已变化，请重新预览清理范围" }
        val receipt = CleanupRecorder(repository, fresh.action, fresh.gameId, fresh.targets, fresh.labels)
        var failure: Throwable? = null
        try {
            fresh.targets.forEach { root ->
                val record = dao.install(plan.gameId, root.name) ?: error("版本记录已变化，请重新预览")
                dao.putInstall(record.copy(state = "repair_required", healthy = false))
                deletePrivateTree(root); root.parentFile?.takeIf { it.isDirectory }?.let(::syncDirectory)
                dao.deleteInstall(record.gameId, record.releaseId); dao.deleteFact("content-health:${record.gameId}:${record.releaseId}")
            }
        } catch (error: Throwable) { failure = error; throw error }
        finally { receipt.finish(failure) }
        repository.cleanupReceipt.value!!
    }
}
