package org.nsa.hall.runtime

import android.app.Service
import android.content.Intent
import android.os.*
import android.os.Process
import org.json.JSONObject
import java.util.concurrent.atomic.AtomicLong

object GameProcess {
    var context: JSONObject? = null
    var host: Messenger? = null
    var activity: GameActivity? = null
    var consumed = false
    var settingsOpen = false
    var lease: RuntimeLease? = null
    var verifiedLibrary: PreparedNativeLibrary? = null
    private var lastPhase: String? = null
    private var lastSave: String? = null
    @Synchronized fun send(what: Int, json: String = "") {
        if (what == Protocol.EVENT) runCatching {
            if (JSONObject(json).optString("event_type") == "save_committed") lastSave = json else lastPhase = json
        }
        runCatching { host?.send(Message.obtain(null, what).apply { data = Bundle().apply { putString("json", json); putInt("pid", Process.myPid()); putString("session_id", context?.optString("session_id")); putInt("generation", context?.optInt("generation") ?: -1); putString("nonce", context?.optString("nonce")) } }) }
    }
    @Synchronized fun replay() { listOfNotNull(lastPhase, lastSave).distinct().sortedBy { JSONObject(it).getLong("seq") }.forEach { send(Protocol.EVENT, it) }; if (settingsOpen) send(Protocol.OPEN_SETTINGS, activity?.settingsSnapshot() ?: "{}") }
}
object Protocol { const val PREPARE = 1; const val PREPARED = 2; const val EVENT = 3; const val COMMAND = 4; const val HEARTBEAT = 5; const val CLOSED = 6; const val RECONNECT = 7; const val UNAVAILABLE = 8; const val WINDOW_TAKEOVER = 9; const val LAUNCH_STATUS = 10; const val OPEN_SETTINGS = 11; const val APPLY_SETTINGS = 12; const val SETTINGS_APPLIED = 13; const val RETURN_FROM_SETTINGS = 14; const val CACHE_STATUS = 15 }

class GameProcessService : Service() {
    private var preparing = false
    @Volatile private var destroyed = false
    private var preparation: Thread? = null
    private var hostBinder: IBinder? = null
    private val hostDeath = IBinder.DeathRecipient { Handler(Looper.getMainLooper()).post { GameProcess.activity?.requestCommand(1) } }
    private fun attach(host: Messenger) {
        runCatching { hostBinder?.unlinkToDeath(hostDeath, 0) }
        hostBinder = host.binder; host.binder.linkToDeath(hostDeath, 0); GameProcess.host = host
    }
    private val handler: Handler = Handler(Looper.getMainLooper()) { message ->
        when (message.what) {
            Protocol.PREPARE -> {
                if (GameProcess.context != null || GameProcess.consumed || preparing) return@Handler true
                if (message.replyTo?.binder?.isBinderAlive != true) return@Handler true
                val json = JSONObject(message.data.getString("json") ?: return@Handler true)
                GameProcess.lease = RuntimeLease.acquire(filesDir) ?: return@Handler true
                val host = message.replyTo
                preparing = true
                preparation = Thread({
                    val verified = runCatching { PreparedNativeLibrary.prepare(java.io.File(applicationInfo.nativeLibraryDir), json.getString("library_name"), json.getString("library_sha256")) }
                    handler.post {
                        preparing = false
                        if (!destroyed) {
                            verified.mapCatching { library ->
                                check(host.binder.isBinderAlive) { "Runtime host is unavailable" }
                                attach(host)
                                GameProcess.verifiedLibrary = library; GameProcess.context = json
                                GameProcess.send(Protocol.PREPARED, JSONObject().put("session_id", json.getString("session_id")).put("generation", json.getInt("generation")).put("nonce", json.getString("nonce")).toString())
                            }.onFailure {
                                GameProcess.context = null; GameProcess.verifiedLibrary = null
                                GameProcess.host = null
                                runCatching { hostBinder?.unlinkToDeath(hostDeath, 0) }; hostBinder = null
                                GameProcess.lease?.close(); GameProcess.lease = null
                                runCatching { host.send(Message.obtain(null, Protocol.UNAVAILABLE).apply { data = Bundle().apply {
                                    putString("session_id", json.getString("session_id")); putInt("generation", json.getInt("generation"))
                                    putString("nonce", json.getString("nonce")); putInt("pid", Process.myPid()); putBoolean("preparation_failed", true)
                                } }) }
                            }
                        }
                    }
                }, "nsa-runtime-integrity").also { it.start() }
            }
            Protocol.RECONNECT -> {
                val expected = JSONObject(message.data.getString("json") ?: return@Handler true)
                val current = GameProcess.context
                if (current == null) {
                    message.replyTo?.send(Message.obtain(null, Protocol.UNAVAILABLE).apply { data = Bundle().apply { putString("session_id", expected.getString("session_id")); putInt("generation", expected.getInt("generation")); putString("nonce", expected.getString("nonce")); putInt("pid", Process.myPid()) } })
                    return@Handler true
                }
                if (listOf("session_id", "generation", "nonce").any { current.opt(it) != expected.opt(it) } || message.replyTo?.binder?.isBinderAlive != true) return@Handler true
                attach(message.replyTo)
                if (GameProcess.consumed && GameProcess.activity == null) {
                    GameProcess.send(Protocol.UNAVAILABLE, current.toString())
                } else {
                    GameProcess.send(Protocol.PREPARED, JSONObject().put("session_id", current.getString("session_id")).put("generation", current.getInt("generation")).put("nonce", current.getString("nonce")).toString())
                    GameProcess.replay()
                }
            }
            Protocol.COMMAND -> GameProcess.activity?.requestCommand(message.arg1)
            Protocol.WINDOW_TAKEOVER, Protocol.LAUNCH_STATUS, Protocol.APPLY_SETTINGS, Protocol.RETURN_FROM_SETTINGS -> {
                val current = GameProcess.context
                if (current != null && message.data.getString("session_id") == current.optString("session_id") && message.data.getInt("generation", -1) == current.optInt("generation") && message.data.getString("nonce") == current.optString("nonce")) {
                    when (message.what) {
                        Protocol.WINDOW_TAKEOVER -> GameProcess.activity?.authorizeLandscape()
                        Protocol.APPLY_SETTINGS -> GameProcess.activity?.applySettings(message.data.getString("request_id").orEmpty(), message.data.getString("json").orEmpty())
                        Protocol.RETURN_FROM_SETTINGS -> GameProcess.activity?.returnFromSettings(message.data.getBoolean("resume", true))
                        else -> GameProcess.activity?.launchStatus(message.data.getString("message").orEmpty())
                    }
                }
            }
        }
        true
    }
    private val messenger = Messenger(handler)
    private val heartbeat = object : Runnable {
        override fun run() { if (GameProcess.context != null) GameProcess.send(Protocol.HEARTBEAT); handler.postDelayed(this, 10000) }
    }
    override fun onCreate() { super.onCreate(); handler.post(heartbeat) }
    override fun onBind(intent: Intent?): IBinder = messenger.binder
    override fun onDestroy() {
        destroyed = true; preparation?.interrupt()
        handler.removeCallbacksAndMessages(null); runCatching { hostBinder?.unlinkToDeath(hostDeath, 0) }; super.onDestroy()
        // A still-running NativeActivity retains the process lease across an
        // unbind/main-process death. An unused prepared process owns no save.
        if (!GameProcess.consumed && GameProcess.activity == null) { GameProcess.lease?.close(); GameProcess.lease = null; Process.killProcess(Process.myPid()) }
    }
}
