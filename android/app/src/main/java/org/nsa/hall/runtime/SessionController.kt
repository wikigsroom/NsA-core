package org.nsa.hall.runtime

import android.app.Activity
import android.app.ActivityManager
import android.content.*
import android.os.*
import android.os.Process
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.sync.withLock
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.room.withTransaction
import org.json.JSONObject
import org.nsa.hall.data.*
import org.nsa.hall.security.safeId
import org.nsa.hall.transfer.SaveManager
import java.io.File
import java.util.UUID
import java.lang.ref.WeakReference

class SessionController(private val repository: HallRepository, private val scope: CoroutineScope) {
    val message = MutableStateFlow("")
    val launching = MutableStateFlow(false)
    val protectedRuntime = MutableStateFlow(false)
    val connectingExisting = MutableStateFlow(false)
    val cancellationEpoch = MutableStateFlow(0L)
    val hallCoversReleased = MutableStateFlow(false)
    val phase = MutableStateFlow("idle")
    val stageTimedOut = MutableStateFlow(false)
    val runtimeSettings = MutableStateFlow<RuntimeSettingsRequest?>(null)
    val runtimeCache = MutableStateFlow<JSONObject?>(null)
    private var settingsAcknowledgement: Pair<String, CompletableDeferred<Boolean>>? = null
    private var phaseAt = 0L
    private var phaseWatchdog: Job? = null
    private fun setPhase(value: String) {
        if (phase.value != value) { phase.value = value; phaseAt = SystemClock.elapsedRealtime(); stageTimedOut.value = false }
        message.value = when (value) { "checking_resources" -> "正在核对资源与存档"; "runtime_integrity" -> "正在校验运行组件"; "validating" -> "正在核对游戏数据"; "loading_modules" -> "正在加载游戏数据"; "preparing_graphics" -> "正在准备图形窗口"; else -> "游戏已接管运行窗口" }
        sendWindowMessage(Protocol.LAUNCH_STATUS, message.value)
    }
    private fun sendWindowMessage(kind: Int, text: String = "") {
        val current = session ?: return
        runCatching { game?.send(Message.obtain(null, kind).apply { data = Bundle().apply {
            putString("session_id", current.id); putInt("generation", current.generation); putString("nonce", nonce); putString("message", text)
        } }) }
    }
    private var handoffAcknowledged = false
    private var game: Messenger? = null
    private var session: SessionRecord? = null
    private var nonce = ""
    private var activity = WeakReference<Activity>(null)
    private var preparedForActivity = false
    private var enterGameRequested = false
    @Volatile private var launchToken = ""
    @Volatile private var cancelled = false
    private var finishing = false
    private var recovering = false
    private var connection: ServiceConnection? = null
    private var connectionEpoch = 0L
    private var pid = 0
    private var lastHeartbeat = 0L
    private var watchdogWarned = false
    private var timeout: Job? = null
    private var pendingContext: JSONObject? = null
    private var attemptGameId = ""
    private var attemptReleaseId = ""
    private val events = Channel<Pair<Int, Bundle>>(256)
    private val incoming = Messenger(Handler(Looper.getMainLooper()) { event -> events.trySend(event.what to Bundle(event.data)); true })
    init { scope.launch { for ((kind, data) in events) {
        when (kind) {
            Protocol.PREPARED -> prepared(data)
            Protocol.EVENT -> acceptEvent(data.getString("json") ?: "")
            Protocol.HEARTBEAT -> if (belongsToSession(data)) lastHeartbeat = SystemClock.elapsedRealtime()
            Protocol.CLOSED -> if (belongsToSession(data)) finish(if (data.getString("json") in listOf("forced", "cancelled")) "cancelled" else "ended")
            Protocol.UNAVAILABLE -> unavailable(data)
            Protocol.OPEN_SETTINGS -> openRuntimeSettings(data)
            Protocol.SETTINGS_APPLIED -> if (belongsToSession(data) && data.getString("nonce") == nonce) {
                runCatching { JSONObject(data.getString("json") ?: "{}") }.getOrNull()?.let { response ->
                    settingsAcknowledgement?.takeIf { it.first == response.optString("request_id") }?.second?.complete(response.optBoolean("success"))
                }
            }
            Protocol.CACHE_STATUS -> if (belongsToSession(data) && data.getString("nonce") == nonce) {
                runCatching { cacheObservation(data.getString("json").orEmpty()) }.getOrNull()?.let { value ->
                    val current = session
                    if (current != null) {
                        value.put("session_id", current.id).put("release_id", current.releaseId).put("binding", org.nsa.hall.security.sha256(pendingContext?.optString("cache_root").orEmpty().toByteArray())).put("observed_at", System.currentTimeMillis())
                        runtimeCache.value = value
                        withContext(Dispatchers.IO) { repository.dao.putFact(Fact("runtime-cache:${current.gameId}", value.toString())) }
                    }
                }
            }
        }
    } } }
    private suspend fun openRuntimeSettings(data: Bundle) {
        if (!belongsToSession(data) || data.getString("nonce") != nonce) return
        val current = session ?: return; val config = pendingContext ?: return
        val raw = runCatching { JSONObject(data.getString("json") ?: "{}") }.getOrNull() ?: return
        val snapshot = runCatching { normalizeRuntimeSettings(raw, config.optBoolean("touch_pad"), config.optBoolean("performance_overlay")) }.getOrNull() ?: return
        runtimeSettings.value = RuntimeSettingsRequest(UUID.randomUUID().toString(), current.id, current.gameId, current.generation,
            snapshot.toString(), config.optBoolean("live_settings", false) && raw.has("audio"), config.optBoolean("touch_pad"), config.optBoolean("performance_overlay"))
        launching.value = false; hallCoversReleased.value = false
    }
    private suspend fun applySettings(request: RuntimeSettingsRequest, value: JSONObject) {
        val current = session ?: error("游戏会话已结束")
        require(current.id == request.sessionId && current.generation == request.generation && runtimeSettings.value?.id == request.id) { "游戏会话已变化，请重新打开控制设置" }
        require(settingsAcknowledgement == null) { "上次设置仍在确认，请稍后重试" }
        val id = UUID.randomUUID().toString(); val acknowledgement = CompletableDeferred<Boolean>()
        settingsAcknowledgement = id to acknowledgement
        try {
            game?.send(Message.obtain(null, Protocol.APPLY_SETTINGS).apply { data = Bundle().apply {
                putString("session_id", current.id); putInt("generation", current.generation); putString("nonce", nonce)
                putString("request_id", id); putString("json", value.toString())
            } }) ?: error("暂时无法连接游戏，当前游戏继续保持暂停")
            val accepted = withTimeoutOrNull(5000) { acknowledgement.await() } ?: error("运行组件暂未确认设置，游戏继续暂停；可重试或取消并返回")
            require(accepted) { "运行组件未接受这些设置，游戏仍保持暂停；可取消并返回" }
        } finally { if (settingsAcknowledgement?.first == id) settingsAcknowledgement = null }
    }
    suspend fun finishRuntimeSettings(source: Activity, requestId: String, changes: JSONObject?, resume: Boolean = true) = withContext(Dispatchers.Main.immediate) {
        val request = runtimeSettings.value ?: error("控制设置已关闭")
        require(request.id == requestId) { "控制设置已变化，请重新打开" }
        val value = normalizeRuntimeSettings(changes ?: JSONObject(request.original), request.pad, request.performance)
        if (request.live) applySettings(request, value) else require(changes == null) { "此运行组件仅支持下次启动应用设置" }
        if (changes != null) {
            val contextSnapshot = pendingContext?.let { JSONObject(it.toString()) }
            val merged = withContext(Dispatchers.IO) { repository.operationLock.withLock { repository.database.withTransaction {
                require(repository.dao.unfinished().any { it.id == request.sessionId }) { "游戏会话已结束，请在管理页修改下次启动设置" }
                val game = repository.dao.game(request.gameId) ?: error("游戏记录不可用")
                val settings = JSONObject(game.settings); value.keys().forEach { settings.put(it, value.get(it)) }
                repository.dao.gameSettings(request.gameId, settings.toString())
                contextSnapshot?.put("settings_json", settings.toString())?.let { repository.dao.putFact(Fact("runtime-context:${request.sessionId}", it.toString())) }
                settings
            } } }
            if (session?.id == request.sessionId) pendingContext?.put("settings_json", merged.toString())
        }
        require(session?.id == request.sessionId) { "会话已经结束，已保存设置将在下次启动生效" }
        game?.send(Message.obtain(null, Protocol.RETURN_FROM_SETTINGS).apply { data = Bundle().apply {
            putString("session_id", request.sessionId); putInt("generation", request.generation); putString("nonce", nonce); putBoolean("resume", resume)
        } }) ?: error("暂时无法返回游戏，设置页仍保留")
        runtimeSettings.value = null
        if (resume) launch(source, request.gameId)
    }

    /** Reattach using the persisted identity; a database row alone is no proof. */
    suspend fun recover(): Boolean {
        if (session != null || launching.value || finishing || recovering) return false
        recovering = true
        try {
            // Initialization may have observed a live lease just before the
            // old game exited. Recheck now; an empty PID/old row is not proof.
            val ownership = withContext(Dispatchers.IO) { repository.operationLock.withLock {
                repository.reconcileStoppedSessionsUnderOperationLock()
            } }
            if (session != null || launching.value || finishing) return false
            when (ownership) {
                is SessionReconciliation.Idle -> {
                    if (ownership.closedSessions > 0) message.value = "上次游戏进程已结束。请从游戏库重新进入，读取已提交的存档；未写入的即时进度无法恢复。"
                    else if (protectedRuntime.value) message.value = ""
                    protectedRuntime.value = false
                    return ownership.closedSessions > 0
                }
                SessionReconciliation.Unknown -> {
                    protectedRuntime.value = true
                    message.value = "无法确认游戏进程状态，继续保护存档；请稍后重试或结束游戏进程"
                    return false
                }
                SessionReconciliation.Owned -> Unit
            }
            val active = withContext(Dispatchers.IO) { repository.dao.unfinished().firstOrNull() }
            protectedRuntime.value = true
            if (active == null) { message.value = "发现尚未结束的游戏进程，请先结束后再管理数据"; return false }
            session = active; launchToken = active.id; cancelled = false
            val stored = withContext(Dispatchers.IO) { repository.dao.fact("runtime-context:${active.id}")?.value?.let { runCatching { JSONObject(it) }.getOrNull() } }
            val storedNonce = stored?.opt("nonce") as? String
            val storedGeneration = stored?.opt("generation") as? Int
            if (stored == null || stored.opt("session_id") != active.id || storedGeneration != active.generation || storedNonce.isNullOrBlank()) {
                message.value = "游戏进程仍占用存档，但恢复信息不完整；可先结束该进程"
                return false
            }
            pendingContext = stored; nonce = storedNonce; launching.value = true
            enterGameRequested = false
            message.value = "正在重新连接上次游戏；完成前继续保护存档"
            connect(stored, true)
            return false
        } finally {
            recovering = false
        }
    }
    private fun connect(config: JSONObject, reconnect: Boolean) {
        val id = config.getString("session_id")
        val epoch = ++connectionEpoch
        cancellationEpoch.value = epoch
        connectingExisting.value = reconnect
        if (reconnect) enterGameRequested = false
        connection = object : ServiceConnection {
            override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
                if (cancelled || launchToken != id || finishing || epoch != connectionEpoch) return
                game = Messenger(binder)
                runCatching { binder?.linkToDeath({ scope.launch { connectionLost(id, epoch) } }, 0) }
                runCatching { game?.send(Message.obtain(null, if (reconnect) Protocol.RECONNECT else Protocol.PREPARE).apply { replyTo = incoming; data = Bundle().apply { putString("json", config.toString()) } }) }
                    .onFailure { scope.launch { connectionLost(id, epoch) } }
            }
            override fun onServiceDisconnected(name: ComponentName?) { scope.launch { connectionLost(id, epoch) } }
            override fun onBindingDied(name: ComponentName?) { scope.launch { connectionLost(id, epoch) } }
        }
        require(repository.context.bindService(Intent(repository.context, GameProcessService::class.java), connection!!, Context.BIND_AUTO_CREATE))
        timeout?.cancel()
        val connectedAt = SystemClock.elapsedRealtime()
        lastHeartbeat = 0L
        watchdogWarned = false
        timeout = scope.launch {
            while (session != null && launchToken == id) {
                delay(10000)
                if (!watchdogWarned && sessionUnresponsive(SystemClock.elapsedRealtime(), connectedAt, lastHeartbeat)) {
                    watchdogWarned = true
                    launching.value = false
                    message.value = "游戏进程暂时没有响应；资源与存档继续受保护，可重试连接或选择结束"
                }
            }
        }
    }
    private suspend fun connectionLost(id: String, epoch: Long) {
        delay(500)
        if (id != launchToken || finishing || epoch != connectionEpoch) return
        if (!RuntimeLease.held(repository.context.filesDir)) finish("crashed", "游戏进程已结束；可重新启动或导出诊断", id)
        else { launching.value = false; message.value = "与游戏失去连接，存档仍受保护；请重试连接或结束游戏" }
    }
    private suspend fun unavailable(bundle: Bundle) {
        val active = session ?: return
        val json = runCatching { JSONObject(bundle.getString("json") ?: "{}") }.getOrNull() ?: return
        val suppliedNonce = bundle.getString("nonce") ?: json.optString("nonce")
        if (bundle.getString("session_id") != active.id || bundle.getInt("generation", -1) != active.generation || suppliedNonce != nonce) return
        pid = bundle.getInt("pid")
        if (bundle.getBoolean("preparation_failed") || json.optBoolean("preparation_failed")) finish("failed", "运行组件未通过准备校验，请更新 App 或重新检查组件", active.id)
        else finish("crashed", "原游戏会话已结束；存档以上次真实写入为准", active.id)
    }
    private fun belongsToSession(data: Bundle): Boolean = session?.let {
        !finishing && data.getString("session_id") == it.id && data.getInt("generation", -1) == it.generation && data.getInt("pid") == pid
    } ?: false
    fun launch(source: Activity, gameId: String) {
        if (launching.value || finishing || recovering) return
        runtimeSettings.value?.let { runtimeSettings.value = it.copy(visit = it.visit + 1); message.value = "请先应用或取消当前控制设置"; return }
        session?.let { active ->
            if (active.gameId == gameId && pid > 0) {
                activity = WeakReference(source); preparedForActivity = true; enterGameRequested = true
                launching.value = true; handoffAcknowledged = hallCoversReleased.value
                startPreparedActivity()
            }
            else message.value = "请先返回或结束当前游戏，再开始另一款游戏"
            return
        }
        val id = UUID.randomUUID().toString(); launchToken = id; cancelled = false
        attemptGameId = gameId; attemptReleaseId = ""
        cancellationEpoch.value = ++connectionEpoch
        enterGameRequested = true
        activity = WeakReference(source)
        launching.value = true; setPhase("checking_resources")
        phaseWatchdog?.cancel()
        phaseWatchdog = scope.launch {
            while (launchToken == id && !cancelled && !finishing && phase.value !in listOf("runtime_entered", "first_frame", "interactive")) {
                delay(1000)
                if (!stageTimedOut.value && SystemClock.elapsedRealtime() - phaseAt >= 120000) {
                    stageTimedOut.value = true
                    message.value = "此准备阶段等待较久。可以取消返回后重试；资源与存档继续受保护。"
                    sendWindowMessage(Protocol.LAUNCH_STATUS, message.value)
                }
            }
        }
        scope.launch { beginLaunch(id, gameId) }
    }
    private suspend fun beginLaunch(id: String, gameId: String) {
        try {
            val (selection, pendingSession) = withContext(Dispatchers.IO) { repository.operationLock.withLock {
                val active = repository.dao.game(gameId)?.activeRelease.orEmpty()
                attemptReleaseId = active.takeIf { it.isNotBlank() && repository.dao.install(gameId, it) != null }.orEmpty()
                repository.recordSessionDiagnostic(id, gameId, attemptReleaseId, "launch_requested")
                repository.recordSessionDiagnostic(id, gameId, attemptReleaseId, "checking_resources")
                SaveManager(repository).recoverUnderOperationLock(gameId)
                val selection = repository.preflightUnderOperationLock(gameId)
                if (cancelled || launchToken != id) throw CancellationException("Launch cancelled")
                repository.saveRoot(gameId).mkdirs()
                val created = repository.createSessionUnderOperationLock(id, gameId, selection.second.releaseId)
                selection to created
            } }
            if (cancelled || launchToken != id || finishing) return
            session = pendingSession
            val (record, install) = selection
            // Retain 8 MiB of old logs plus the native writer's 40 MiB active
            // budget, leaving 2 MiB for bounded structured session histories.
            withContext(Dispatchers.IO) { require(repository.trimSessionLogs(8L * 1024 * 1024).budgetSatisfied) { "旧日志空间尚未回收，请检查可用空间后重试；已有游戏与存档保留" } }
            if (cancelled || launchToken != id || finishing) return
            withContext(Dispatchers.IO) {
            val manifest = JSONObject(install.manifest); val slot = repository.trust.slot(manifest)
            nonce = UUID.randomUUID().toString() + UUID.randomUUID().toString()
            val generation = pendingSession.generation
            val gameSettings = JSONObject(record.settings)
            val nativeSettings = File(repository.settingRoot(gameId), "settings.txt")
            val retained = if (nativeSettings.isFile) nativeSettings.readLines().filter { it.startsWith("ui=") || it.startsWith("opacity=") || it.startsWith("grid=") } else emptyList()
            nativeSettings.writeText((retained + listOf("overlay=" + if (gameSettings.optBoolean("touch_controls", true)) "1" else "0", "rumble=" + if (gameSettings.optBoolean("haptics", true)) "1" else "0", "fps=" + if (gameSettings.optBoolean("show_performance", false)) "1" else "0")).joinToString("\n", postfix = "\n"))
            val packageRoot = repository.releaseRoot(gameId, install.releaseId)
            val sessionRoot = File(repository.context.filesDir, "sessions/$id").apply { mkdirs() }
            fun directory(name: String) = File(sessionRoot, name).apply { mkdirs() }.absolutePath
            pendingContext = JSONObject().put("session_id", id).put("generation", generation).put("nonce", nonce).put("game_id", gameId).put("game_name", JSONObject(record.summary).optString("name", gameId))
                .put("release_id", install.releaseId).put("local_player_id", "local").put("runtime_slot_id", slot.getString("runtime_slot_id"))
                .put("library_name", slot.getString("library_name")).put("library_sha256", slot.getString("library_sha256"))
                .put("cache_observations", slot.optBoolean("cache_observations", false)).put("live_settings", slot.optBoolean("live_settings", false)).put("touch_pad", slot.optBoolean("touch_pad", false)).put("performance_overlay", slot.optBoolean("performance_overlay", false))
                .put("core_revision", slot.getString("core_revision")).put("profile_digest", slot.getString("profile_digest")).put("shader_chain_id", slot.getString("shader_chain_id"))
                .put("module_build_ids", manifest.getJSONObject("runtime").getJSONArray("module_build_ids")).put("manifest_sha256", manifest.getString("_verified_sha256"))
                .put("package_root", packageRoot.absolutePath).put("romfs_root", File(packageRoot, "RomFS").absolutePath).put("shader_root", packageRoot.absolutePath)
                .put("save_root", repository.saveRoot(gameId).absolutePath).put("settings_root", repository.settingRoot(gameId).absolutePath)
                .put("cache_root", repository.cacheRoot(gameId, manifest).absolutePath).put("temp_root", directory("temp")).put("log_root", directory("logs")).put("settings_json", record.settings)
            repository.dao.putFact(Fact("runtime-context:$id", pendingContext.toString()))
            repository.recordSessionDiagnostic(id, gameId, install.releaseId, "runtime_prepared", pendingContext!!)
            }
            if (cancelled || launchToken != id || finishing) return
            setPhase("runtime_integrity"); connect(pendingContext!!, false)
        } catch (error: CancellationException) { finish("cancelled", "已取消启动", id) }
          catch (error: Exception) { finish("failed", error.message ?: "无法启动游戏", id) }
    }
    fun attach(source: Activity) { activity = WeakReference(source); startPreparedActivity() }
    fun completeHallHandoff(source: Activity) {
        if (!hallCoversReleased.value || source != activity.get()) return
        handoffAcknowledged = true
        startPreparedActivity()
    }
    private fun startPreparedActivity() {
        val source = activity.get() ?: return
        val active = session ?: return
        if (cancelled || finishing || !preparedForActivity || !launching.value || source.isFinishing || source.isDestroyed || (source as? LifecycleOwner)?.lifecycle?.currentState?.isAtLeast(Lifecycle.State.RESUMED) != true) return
        if (!hallCoversReleased.value) { hallCoversReleased.value = true; return }
        if (!handoffAcknowledged) return
        try { source.startActivity(Intent(source, GameActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP).putExtra("session_id", active.id).putExtra("nonce", nonce)) }
        catch (_: Exception) { scope.launch { finish("failed", "系统未能打开游戏窗口，请重试", active.id) }; return }
        preparedForActivity = false; enterGameRequested = false; launching.value = false; message.value = ""
    }
    private suspend fun prepared(bundle: Bundle) {
        val active = session ?: return
        val data = JSONObject(bundle.getString("json") ?: return)
        if (data.optString("session_id") != active.id || data.optInt("generation") != active.generation || data.optString("nonce") != nonce || !launching.value) return
        pid = bundle.getInt("pid")
        require(pid != Process.myPid() && pid > 0)
        protectedRuntime.value = true
        connectingExisting.value = false
        lastHeartbeat = SystemClock.elapsedRealtime()
        preparedForActivity = enterGameRequested
        if (enterGameRequested) startPreparedActivity()
        else { launching.value = false; message.value = "已连接到原游戏会话。可从游戏库点击继续游戏，或留在大厅。" }
    }
    private suspend fun acceptEvent(json: String) {
        if (json.toByteArray().size > 16384) return
        val event = runCatching { JSONObject(json) }.getOrNull() ?: return
        repository.operationLock.withLock {
        val active = session ?: return
        if (finishing || cancelled || launchToken != active.id) return
        if (event.optInt("event_schema") != 1 || event.optString("session_id") != active.id || event.optInt("generation") != active.generation || event.optLong("seq") <= active.seq) return
        val type = event.optString("event_type")
        if (type !in listOf("validating", "loading_modules", "preparing_graphics", "runtime_entered", "first_frame", "interactive", "save_committed", "exit_requested", "exit_complete", "fatal_error")) return
        if (active.state == "exit_requested" && type !in listOf("exit_complete", "fatal_error", "save_committed")) return
        val phases = listOf("validating", "loading_modules", "preparing_graphics", "runtime_entered", "first_frame", "interactive", "exit_requested", "exit_complete")
        if (type in phases && active.state in phases && phases.indexOf(type) < phases.indexOf(active.state)) return
        if (type == "save_committed") {
            val seq = event.optLong("save_commit_seq", -1); if (seq <= active.saveSeq) return
            repository.database.withTransaction {
                val old = repository.dao.fact("save-index:${active.gameId}")?.value?.let(::JSONObject)
                val install = repository.dao.install(active.gameId, active.releaseId) ?: error("运行版本记录缺失")
                val index = JSONObject().put("kind", "native").put("revision", Math.addExact(old?.optLong("revision") ?: 0, 1))
                    .put("native_commit_seq", seq).put("session_id", active.id).put("source_release_id", active.releaseId)
                    .put("compatibility_group", JSONObject(install.manifest).getJSONObject("save").getString("compatibility_group"))
                    .put("committed_at", java.time.Instant.now().toString())
                repository.dao.putFact(Fact("save-seq:${active.gameId}", seq.toString()))
                repository.dao.putFact(Fact("save-index:${active.gameId}", index.toString()))
                session = active.copy(seq = event.getLong("seq"), saveSeq = seq, updated = System.currentTimeMillis())
                repository.dao.putSession(session!!)
            }
        } else session = active.copy(seq = event.getLong("seq"), state = type, error = event.optString("error_code"), updated = System.currentTimeMillis())
        repository.dao.putSession(session!!)
        repository.recordSessionDiagnostic(active.id, active.gameId, active.releaseId, type, event = event)
        if (type in listOf("validating", "loading_modules", "preparing_graphics", "runtime_entered", "first_frame", "interactive")) setPhase(type)
        if (type in listOf("runtime_entered", "first_frame", "interactive")) { phaseWatchdog?.cancel(); sendWindowMessage(Protocol.WINDOW_TAKEOVER) }
        if (type == "interactive") repository.dao.gamePlayed(active.gameId, System.currentTimeMillis())
        }
        if (event.optString("event_type") == "fatal_error") finish("failed", "游戏运行中断 · ${event.optString("error_code")}", event.optString("session_id"))
        if (event.optString("event_type") == "exit_complete") finish("ended", expectedId = event.optString("session_id"))
    }
    fun cancel(expectedEpoch: Long, expectedReconnect: Boolean) {
        // A dialog may deliver its old callback after PREPARED or a new
        // connection. Its cancellation authority never transfers to that state.
        if (!launching.value || expectedEpoch != connectionEpoch || expectedReconnect != connectingExisting.value) return
        if (connectingExisting.value) {
            ++connectionEpoch; timeout?.cancel(); timeout = null
            connection?.let { runCatching { repository.context.unbindService(it) } }; connection = null; game = null
            preparedForActivity = false; enterGameRequested = false; connectingExisting.value = false; launching.value = false
            message.value = "已停止重新连接。原游戏和存档继续受保护；可稍后重试连接。"
            return
        }
        cancelled = true; launching.value = false; message.value = "已请求取消启动；确认结束前继续保护资源与存档"
        runCatching { game?.send(Message.obtain(null, Protocol.COMMAND).apply { arg1 = 4 }) }; val id = launchToken; scope.launch { finish("cancelled", "已取消启动", id) }
    }
    fun reconnect() { if (finishing) return; val config = pendingContext ?: run { message.value = "恢复信息不完整，请先结束游戏进程；当前存档仍受保护"; return }; connection?.let { runCatching { repository.context.unbindService(it) } }; cancelled = false; launching.value = true; connect(config, true) }
    fun forceExit() {
        scope.launch {
            if (launchToken.isEmpty()) {
                val old = repository.dao.unfinished().firstOrNull()
                launchToken = old?.id ?: UUID.randomUUID().toString(); session = old
            }
            finish("cancelled", "已结束游戏进程；没有额外生成存档", launchToken, terminateUnknown = true)
        }
    }
    private fun killOwnedGameProcess() {
        repository.context.getSystemService(ActivityManager::class.java).runningAppProcesses.orEmpty()
            .filter { it.uid == Process.myUid() && it.processName == repository.context.packageName + ":game" && it.pid != Process.myPid() }
            .forEach { Process.killProcess(it.pid) }
    }
    private suspend fun finish(state: String, error: String = "", expectedId: String = launchToken, terminateUnknown: Boolean = false) {
        if (finishing || expectedId.isEmpty() || expectedId != launchToken) return
        finishing = true; cancelled = true
        phaseWatchdog?.cancel(); phaseWatchdog = null; stageTimedOut.value = false; phase.value = "idle"
        ++connectionEpoch; connectingExisting.value = false
        val current = session
        val diagnosticContext = pendingContext ?: JSONObject()
        timeout?.cancel(); timeout = null
        connection?.let { runCatching { repository.context.unbindService(it) } }; connection = null
        repository.context.stopService(Intent(repository.context, GameProcessService::class.java))
        if (current != null || pendingContext != null || terminateUnknown) killOwnedGameProcess()
        repeat(50) { if (RuntimeLease.held(repository.context.filesDir)) delay(100) }
        if (RuntimeLease.held(repository.context.filesDir)) {
            protectedRuntime.value = true
            cancelled = false; finishing = false; launching.value = false
            message.value = "游戏进程尚未确认结束，继续保护资源与存档；请稍后重试结束"
            return
        }
        settingsAcknowledgement?.second?.completeExceptionally(IllegalStateException("游戏会话已结束")); settingsAcknowledgement = null
        runtimeSettings.value = null; runtimeCache.value = null
        session = null
        protectedRuntime.value = false
        game = null; pid = 0; pendingContext = null; activity.clear(); nonce = ""; preparedForActivity = false; enterGameRequested = false; lastHeartbeat = 0
        try {
            withContext(Dispatchers.IO) { repository.operationLock.withLock {
                val saved = repository.dao.session(expectedId) ?: current
                if (saved != null) repository.dao.putSession(saved.copy(state = state, error = error, updated = System.currentTimeMillis()))
                val phase = when (state) { "ended" -> "return_to_hall"; "cancelled" -> "cancelled"; "crashed" -> "crashed"; else -> if (saved?.state == "fatal_error") "crashed" else "launch_failed" }
                repository.recordSessionDiagnostic(expectedId, saved?.gameId ?: attemptGameId, saved?.releaseId ?: attemptReleaseId, phase, diagnosticContext)
                if (saved != null && state == "ended") org.nsa.hall.transfer.ContentHealth(repository).stageUnderOperationLock(saved.copy(state = state, error = error))
                repository.dao.deleteFact("runtime-context:$expectedId")
                repository.trimSessionLogs()
            } }
            repository.scheduleDownloads()
        } finally {
            launchToken = ""; attemptGameId = ""; attemptReleaseId = ""; handoffAcknowledged = false
            hallCoversReleased.value = false; launching.value = false; message.value = error; finishing = false
        }
    }
}
