package org.nsa.hall.runtime

import android.app.AlertDialog
import android.app.NativeActivity
import android.annotation.SuppressLint
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.*
import android.os.Process
import android.view.KeyEvent
import android.view.WindowManager
import android.widget.Toast
import androidx.core.content.ContextCompat
import org.json.JSONObject
import org.nsa.hall.security.safeId
import java.io.File

class GameActivity : NativeActivity() {
    private lateinit var config: JSONObject
    private val handler = Handler(Looper.getMainLooper())
    private var closed = false
    private var settingsOpen = false
    private var resumeAfterSettings = false
    private var lastCacheSnapshot = ""
    private var observingCache = false
    private var menu: AlertDialog? = null
    private var preparationPanel: android.widget.LinearLayout? = null
    private var preparationText: android.widget.TextView? = null
    private val playback = PlaybackGate()
    private var receiverRegistered = false
    private val audioManager by lazy { getSystemService(AudioManager::class.java) }
    private val audioFocus by lazy {
        AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
            .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
            .setWillPauseWhenDucked(true)
            .setOnAudioFocusChangeListener({ change ->
                playback.focus(change == AudioManager.AUDIOFOCUS_GAIN)
                reconcilePlayback()
                if (change != AudioManager.AUDIOFOCUS_GAIN) interruptPlayback()
            }, handler)
            .build()
    }
    private val noisyOutput = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) { if (intent?.action == AudioManager.ACTION_AUDIO_BECOMING_NOISY) interruptPlayback() }
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        val pending = GameProcess.context
        if (pending == null || GameProcess.lease == null || GameProcess.consumed || intent.getStringExtra("nonce") != pending.optString("nonce") || intent.getStringExtra("session_id") != pending.optString("session_id")) {
            // NativeActivity must never load code for an unauthenticated or replayed launch.
            finish(); Process.killProcess(Process.myPid()); return
        }
        config = pending
        GameProcess.consumed = true
        val own = filesDir.canonicalFile
        for (key in listOf("package_root", "romfs_root", "shader_root", "save_root", "settings_root", "cache_root", "temp_root", "log_root")) {
            val path = File(config.getString(key)).canonicalFile
            require(path.path.startsWith(own.path + File.separator))
        }
        val library = config.getString("library_name")
        require(library.matches(Regex("libnsa_[a-z0-9_]+\\.so")))
        require(GameProcess.verifiedLibrary?.matches(File(applicationInfo.nativeLibraryDir), library, config.getString("library_sha256")) == true)
        // Register JNI commands with this class loader before NativeActivity's dlopen.
        System.loadLibrary("nsa_bootstrap")
        GameProcess.activity = this
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        super.onCreate(savedInstanceState)
        val content = findViewById<android.view.View>(android.R.id.content)
        content.setOnApplyWindowInsetsListener { view, insets ->
            val safe = insets.getInsets(android.view.WindowInsets.Type.systemBars() or android.view.WindowInsets.Type.displayCutout() or android.view.WindowInsets.Type.systemGestures())
            val position = IntArray(2); view.getLocationInWindow(position)
            val decor = window.decorView
            nativeSafeInsets((safe.left - position[0]).coerceAtLeast(0), (safe.top - position[1]).coerceAtLeast(0),
                (position[0] + view.width - decor.width + safe.right).coerceAtLeast(0),
                (position[1] + view.height - decor.height + safe.bottom).coerceAtLeast(0), view.width, view.height)
            insets
        }
        content.requestApplyInsets()
        content.addOnLayoutChangeListener { view, _, _, _, _, _, _, _, _ -> view.requestApplyInsets() }
        preparationPanel = android.widget.LinearLayout(this).apply {
            orientation = android.widget.LinearLayout.VERTICAL; gravity = android.view.Gravity.CENTER; setBackgroundColor(0xff101214.toInt())
            preparationText = android.widget.TextView(this@GameActivity).apply { setTextColor(0xffeeeeee.toInt()); text = "正在加载运行组件"; setPadding(32, 32, 32, 32) }; addView(preparationText)
            addView(android.widget.Button(this@GameActivity).apply { text = "取消并返回大厅"; setOnClickListener { GameProcess.send(Protocol.CLOSED, "cancelled"); finish() } })
        }.also { addContentView(it, android.view.ViewGroup.LayoutParams(-1, -1)) }
        Thread({
            val result = runCatching { nativePrepareModule() }.getOrDefault(-1)
            handler.post {
                if (!closed && !isFinishing) {
                    preparationText?.text = "正在准备游戏窗口"
                    if (result != 0 || nativeStartPrepared() != 0) {
                        preparationText?.text = "运行组件准备失败，请返回大厅重试或更新 App"
                        GameProcess.send(Protocol.UNAVAILABLE, JSONObject(config.toString()).put("preparation_failed", true).toString())
                    }
                }
            }
        }, "nsa-runtime-load").start()
        ContextCompat.registerReceiver(this, noisyOutput, IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY), ContextCompat.RECEIVER_NOT_EXPORTED)
        receiverRegistered = true
        if (Build.VERSION.SDK_INT >= 33) onBackInvokedDispatcher.registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT) { pauseMenu() }
    }
    @Suppress("unused") fun getRuntimeField(key: String): String = when (key) { "library_path" -> File(applicationInfo.nativeLibraryDir, config.getString("library_name")).absolutePath; else -> config.opt(key)?.toString() ?: "" }
    @Suppress("unused") fun onRuntimeEvent(json: String) { if (!closed && json.toByteArray().size <= 16384) GameProcess.send(Protocol.EVENT, json) }
    external fun nativeRequest(command: Int): Int
    external fun nativeDestroy()
    private external fun nativeSafeInsets(left: Int, top: Int, right: Int, bottom: Int, width: Int, height: Int)
    private external fun nativePrepareModule(): Int
    private external fun nativeStartPrepared(): Int
    private external fun nativeApplySettings(value: String): Int
    private external fun nativeSettingsSnapshot(): String
    private external fun nativeCacheSnapshot(): String
    private val cacheObserver = object : Runnable {
        override fun run() {
            if (closed || !observingCache) return
            val value = if (config.optBoolean("cache_observations", false)) runCatching { nativeCacheSnapshot() }.getOrDefault("{}") else "{\"state\":\"unavailable\",\"bytes\":\"0\"}"
            if (value != lastCacheSnapshot && value.length <= 2048) { lastCacheSnapshot = value; GameProcess.send(Protocol.CACHE_STATUS, value) }
            handler.postDelayed(this, 1000)
        }
    }
    fun settingsSnapshot(): String = runCatching { nativeSettingsSnapshot() }.getOrDefault("{}")
    private fun openSettings() {
        playback.pause(); reconcilePlayback(); settingsOpen = true; GameProcess.settingsOpen = true
        val snapshot = runCatching { JSONObject(settingsSnapshot()) }.getOrDefault(JSONObject())
        GameProcess.send(Protocol.OPEN_SETTINGS, snapshot.toString())
        startActivity(Intent(this, org.nsa.hall.MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or Intent.FLAG_ACTIVITY_SINGLE_TOP))
    }
    fun applySettings(request: String, raw: String) {
        if (closed || !settingsOpen || raw.toByteArray().size > 2048) return
        val result = runCatching {
            val value = JSONObject(raw)
            require(value.keys().asSequence().all { it in setOf("audio", "show_performance", "touch_controls", "haptics") && value.get(it) is Boolean })
            nativeApplySettings(value.toString()).also { if (it == 0) config.put("settings_json", value.toString()) }
        }.getOrDefault(-1)
        GameProcess.send(Protocol.SETTINGS_APPLIED, JSONObject().put("request_id", request).put("success", result == 0).toString())
    }
    fun returnFromSettings(resume: Boolean) {
        settingsOpen = false; GameProcess.settingsOpen = false; resumeAfterSettings = resume
        if (resume && hasWindowFocus() && !isFinishing && !closed) { resumeAfterSettings = false; menu?.dismiss(); resumeGame() }
    }
    fun launchStatus(text: String) { if (!closed) preparationText?.text = text }
    fun authorizeLandscape() {
        if (!closed) {
            preparationPanel?.let { (it.parent as? android.view.ViewGroup)?.removeView(it) }; preparationPanel = null; preparationText = null
            requestedOrientation = android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
            handler.removeCallbacks(cacheObserver); if (observingCache) handler.post(cacheObserver)
        }
    }
    private fun reconcilePlayback() { if (!closed) runCatching { nativeRequest(if (playback.canRun) 2 else 1) } }
    fun requestCommand(command: Int) {
        if (closed) return
        when (command) { 1 -> { playback.pause(); reconcilePlayback() }; 2 -> resumeGame(); else -> { playback.pause(); reconcilePlayback(); runCatching { nativeRequest(command) } } }
    }
    private fun interruptPlayback() {
        if (closed) return
        playback.interrupt(); reconcilePlayback()
        if (!settingsOpen && hasWindowFocus() && !isFinishing) handler.post { pauseMenu() }
    }
    private fun resumeGame() {
        playback.continueByUser()
        if (audioManager.requestAudioFocus(audioFocus) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED) {
            playback.focus(true); reconcilePlayback()
        } else {
            playback.focus(false); reconcilePlayback()
            Toast.makeText(this, "请结束通话或声音占用后，再继续游戏", Toast.LENGTH_LONG).show()
            handler.postDelayed({ pauseMenu() }, 250)
        }
    }
    override fun onPause() { observingCache = false; handler.removeCallbacks(cacheObserver); playback.lifecycle(false); reconcilePlayback(); super.onPause() }
    override fun onStop() { playback.focus(false); audioManager.abandonAudioFocusRequest(audioFocus); super.onStop() }
    override fun onResume() {
        super.onResume()
        observingCache = true; handler.removeCallbacks(cacheObserver); handler.post(cacheObserver)
        playback.lifecycle(true)
        if (settingsOpen) { reconcilePlayback(); return }
        if (resumeAfterSettings) { resumeAfterSettings = false; resumeGame(); return }
        if (playback.interrupted || playback.userPaused) { reconcilePlayback(); handler.post { if (!isFinishing && !closed) pauseMenu() } }
        else { playback.focus(audioManager.requestAudioFocus(audioFocus) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED); reconcilePlayback(); if (!playback.canRun) interruptPlayback() }
    }
    private fun pauseMenu() {
        if (closed || settingsOpen || menu?.isShowing == true) return
        if (preparationPanel != null) {
            menu = AlertDialog.Builder(this).setTitle("取消游戏准备？").setMessage("当前仍在准备运行组件。取消后返回竖屏大厅，已安装资源和已提交存档保留。")
                .setPositiveButton("取消并返回") { _, _ -> GameProcess.send(Protocol.CLOSED, "cancelled"); finish() }
                .setNegativeButton("继续等待", null).show()
            return
        }
        playback.pause(); reconcilePlayback()
        menu = AlertDialog.Builder(this).setTitle(config.optString("game_name", "游戏已暂停")).setMessage("请确认当前进度已保存。未保存的进度可能丢失。")
            .setItems(arrayOf("继续游戏", "控制与声音", "返回游戏大厅")) { _, item -> when (item) { 0 -> resumeGame(); 1 -> openSettings(); else -> exitConfirmation() } }
            .setOnCancelListener { resumeGame() }.show()
    }
    private fun exitConfirmation() {
        AlertDialog.Builder(this).setTitle("退出本次游戏？").setMessage("将返回竖屏大厅。未保存的游戏进度可能丢失。")
            .setNegativeButton("继续游戏") { _, _ -> resumeGame() }
            .setPositiveButton("退出游戏") { _, _ ->
                requestCommand(3)
                handler.postDelayed({ if (!isFinishing && !closed) AlertDialog.Builder(this).setTitle("游戏仍在结束").setMessage("可以继续等待，或结束游戏进程。强制结束不会生成保存成功记录。")
                    .setNegativeButton("继续等待") { _, _ -> requestCommand(3) }
                    .setPositiveButton("强制结束") { _, _ -> GameProcess.send(Protocol.CLOSED, "forced"); finish() }.setCancelable(false).show() }, 10000)
            }.setOnCancelListener { resumeGame() }.show()
    }
    // API 33+ uses the registered platform callback above; NativeActivity needs
    // the legacy route for the two supported versions without that dispatcher.
    @SuppressLint("GestureBackNavigation")
    @Suppress("DEPRECATION") override fun onBackPressed() { if (Build.VERSION.SDK_INT < 33) pauseMenu() }
    @SuppressLint("GestureBackNavigation")
    override fun onKeyDown(keyCode: Int, event: KeyEvent): Boolean = if (Build.VERSION.SDK_INT < 33 && keyCode == KeyEvent.KEYCODE_BACK) { pauseMenu(); true } else super.onKeyDown(keyCode, event)
    override fun onDestroy() {
        playback.close(); reconcilePlayback(); closed = true; handler.removeCallbacksAndMessages(null); menu?.dismiss()
        if (receiverRegistered) unregisterReceiver(noisyOutput)
        audioManager.abandonAudioFocusRequest(audioFocus)
        runCatching { nativeDestroy() }
        GameProcess.activity = null
        GameProcess.send(Protocol.CLOSED)
        super.onDestroy()
        Process.killProcess(Process.myPid())
    }
}
