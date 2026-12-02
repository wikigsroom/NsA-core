package org.nsa.hall.data

import android.app.ActivityManager
import android.content.Context
import android.os.Build
import android.system.Os
import android.system.OsConstants
import org.json.JSONObject
import org.nsa.hall.security.sha256
import org.nsa.hall.BuildConfig
import kotlinx.coroutines.flow.MutableStateFlow
import java.time.Instant

object DeviceCapabilities {
    private external fun nativeProbe(): String
    private val lock = Any()
    @Volatile private var running = false
    @Volatile private var graphics = "{}"
    val probeState = MutableStateFlow("not_started")
    private fun base(context: Context): JSONObject {
        val result = JSONObject().put("api_level", Build.VERSION.SDK_INT)
            .put("abi", Build.SUPPORTED_ABIS.firstOrNull() ?: "unknown")
            .put("page_size_bytes", Os.sysconf(OsConstants._SC_PAGESIZE).toInt())
            .put("ram_bytes", ActivityManager.MemoryInfo().also { context.getSystemService(ActivityManager::class.java).getMemoryInfo(it) }.totalMem.toString())
        return result
    }
    /** One native probe at a time; a hung driver never holds local recovery. */
    fun start(context: Context, appBuildId: String = "", retry: Boolean = false) = synchronized(lock) {
        if (running || !retry && probeState.value in setOf("complete", "failed")) return@synchronized
        val app = context.applicationContext
        running = true
        Thread({
            val capture = JSONObject().put("app_version_code", BuildConfig.VERSION_CODE).put("app_version_name", BuildConfig.VERSION_NAME)
                .put("app_build_id", appBuildId).put("os_build", Build.FINGERPRINT).put("started_at", Instant.now().toString())
                .put("probe_state", "running").put("capability", base(app))
            val preferences = app.getSharedPreferences("capability-capture", Context.MODE_PRIVATE)
            preferences.edit().putString("attempt", capture.toString()).commit()
            probeState.value = "running"
            val result = runCatching { System.loadLibrary("nsa_bootstrap"); JSONObject(nativeProbe()) }
            graphics = result.getOrNull()?.toString() ?: "{}"
            val state = if (result.getOrNull()?.has("gpu_family") == true) "complete" else "failed"
            capture.put("probe_state", state).put("capability", read(app)).put("captured_at", Instant.now().toString())
            preferences.edit().putString("latest", capture.toString()).putString("attempt", capture.toString()).commit()
            synchronized(lock) { running = false; probeState.value = state }
        }, "nsa-capability-probe").apply { isDaemon = true }.start()
    }
    fun record(context: Context): JSONObject? = context.getSharedPreferences("capability-capture", Context.MODE_PRIVATE)
        .getString("latest", null)?.let { runCatching { JSONObject(it) }.getOrNull() }
    fun attempt(context: Context): JSONObject? = context.getSharedPreferences("capability-capture", Context.MODE_PRIVATE)
        .getString("attempt", null)?.let { runCatching { JSONObject(it) }.getOrNull() }
    fun read(context: Context): JSONObject {
        val result = base(context)
        val gpu = JSONObject(graphics)
        if (gpu.has("gpu_family")) {
            result.put("gpu_family", gpu.getString("gpu_family").take(80))
                .put("gpu_driver_digest", sha256((gpu.getString("driver_marker") + ":" + Build.FINGERPRINT).toByteArray()))
                .put("vulkan_api", gpu.getString("vulkan_api"))
                .put("features", gpu.getJSONArray("features"))
        }
        return result
    }
}
