package org.nsa.hall.runtime

import android.os.SystemClock
import androidx.room.withTransaction
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.BuildConfig
import org.nsa.hall.data.HallRepository
import org.nsa.hall.data.SessionDiagnosticRecord
import java.time.Instant

private val diagnosticPhases = setOf("launch_requested", "checking_resources", "runtime_prepared", "validating", "loading_modules", "preparing_graphics", "runtime_entered", "first_frame", "interactive", "save_committed", "exit_requested", "exit_complete", "fatal_error", "return_to_hall", "launch_failed", "cancelled", "crashed", "orphan_reconciled")
private val diagnosticId = Regex("[A-Za-z0-9][A-Za-z0-9._-]{0,159}")
private val diagnosticSha = Regex("[0-9a-f]{64}")
private fun decimal(value: String) = value.takeIf { it.matches(Regex("0|[1-9][0-9]{0,18}")) && it.toLongOrNull() != null }

/** Rebuild from a whitelist even when reading existing local history. */
fun diagnosticSession(source: JSONObject): JSONObject {
    val result = JSONObject().put("trace_schema", 1)
    listOf("session_id", "game_id", "release_id", "runtime_slot_id").forEach { key -> source.optString(key).takeIf(diagnosticId::matches)?.let { result.put(key, it) } }
    listOf("profile_digest", "manifest_sha256", "library_sha256").forEach { key -> source.optString(key).takeIf(diagnosticSha::matches)?.let { result.put(key, it) } }
    source.optString("core_revision").takeIf { it.matches(Regex("[0-9a-f]{40}|[0-9a-f]{64}")) }?.let { result.put("core_revision", it) }
    val modules = source.optJSONArray("module_build_ids")
    if (modules != null && modules.length() in 1..32 && (0 until modules.length()).all { diagnosticSha.matches(modules.optString(it)) }) result.put("module_build_ids", JSONArray(modules.toString()))
    for (key in listOf("app_version_code", "observer_app_version_code")) if (source.optInt(key) > 0) result.put(key, source.getInt(key))
    val phases = JSONArray(); val history = source.optJSONArray("phases") ?: JSONArray()
    for (n in maxOf(0, history.length() - 24) until history.length()) {
        val item = history.optJSONObject(n) ?: continue; val phase = item.optString("phase")
        if (phase !in diagnosticPhases) continue
        val at = item.optString("observed_at"); if (runCatching { Instant.parse(at) }.isFailure) continue
        val safe = JSONObject().put("phase", phase).put("observed_at", at)
        listOf("host_elapsed_ms", "runtime_elapsed_ms", "seq").forEach { key -> decimal(item.optString(key))?.let { safe.put(key, it) } }
        item.optString("error_code").takeIf { org.nsa.hall.transfer.TransferFailure.knownCode(it) }?.let { safe.put("error_code", it) }
        phases.put(safe)
    }
    return result.put("phases", phases)
}

fun appendSessionDiagnostic(previous: JSONObject?, id: String, game: String, release: String, phase: String, config: JSONObject,
    event: JSONObject, now: Long, elapsed: Long, version: Int): JSONObject {
    require(diagnosticId.matches(id) && phase in diagnosticPhases)
    val result = diagnosticSession(previous ?: JSONObject()).put("session_id", id).put("observer_app_version_code", version)
    if (!result.has("app_version_code") && phase != "orphan_reconciled") result.put("app_version_code", version)
    if (diagnosticId.matches(game)) result.put("game_id", game)
    if (diagnosticId.matches(release)) result.put("release_id", release)
    val identity = diagnosticSession(config)
    for (key in listOf("runtime_slot_id", "profile_digest", "manifest_sha256", "library_sha256", "core_revision", "module_build_ids")) if (identity.has(key)) result.put(key, identity.get(key))
    val origin = previous?.optLong("_host_origin_ms", elapsed) ?: elapsed
    result.put("_host_origin_ms", if (elapsed >= origin) origin else elapsed)
    val history = result.getJSONArray("phases"); val kept = JSONArray()
    // Keep one observation per named phase, including the latest save. This
    // preserves launch/return history even across thousands of save events.
    for (n in 0 until history.length()) if (history.getJSONObject(n).getString("phase") != phase) kept.put(history.get(n))
    val point = JSONObject().put("phase", phase).put("observed_at", Instant.ofEpochMilli(now).toString())
        .put("host_elapsed_ms", maxOf(0, elapsed - result.getLong("_host_origin_ms")).toString())
    decimal(event.optString("monotonic_elapsed_ms"))?.let { point.put("runtime_elapsed_ms", it) }
    event.optLong("seq", -1).takeIf { it >= 0 }?.let { point.put("seq", it.toString()) }
    when (phase) {
        "fatal_error", "crashed", "orphan_reconciled" -> point.put("error_code", "RUNTIME_CRASHED")
        "launch_failed" -> point.put("error_code", "INTERNAL_ERROR")
        "cancelled" -> point.put("error_code", "SYSTEM_STOPPED")
    }
    event.optString("error_code").takeIf { org.nsa.hall.transfer.TransferFailure.knownCode(it) }?.let { point.put("error_code", it) }
    return result.put("phases", kept.put(point))
}

suspend fun HallRepository.recordSessionDiagnostic(id: String, game: String = "", release: String = "", phase: String,
    config: JSONObject = JSONObject(), event: JSONObject = JSONObject()) = withContext(Dispatchers.IO) {
    database.withTransaction {
        val previous = dao.sessionDiagnostic(id)?.payload?.let { runCatching { JSONObject(it) }.getOrNull() }
        val now = System.currentTimeMillis()
        val trace = appendSessionDiagnostic(previous, id, game, release, phase, config, event, now, SystemClock.elapsedRealtime(), BuildConfig.VERSION_CODE)
        require(trace.toString().toByteArray(Charsets.UTF_8).size <= 16384)
        dao.putSessionDiagnostic(SessionDiagnosticRecord(id, now, trace.toString()))
        dao.expireSessionDiagnostics(now - 7L * 86400000); dao.trimSessionDiagnostics()
    }
    val observation = when (phase) {
        "launch_requested" -> "launch" to "started"
        "first_frame" -> "launch" to "succeeded"
        "runtime_entered" -> "runtime" to "started"
        "return_to_hall" -> "runtime" to "succeeded"
        "launch_failed" -> "launch" to "failed"
        "fatal_error", "crashed" -> "runtime" to "failed"
        "cancelled" -> "cancel" to "cancelled"
        else -> null
    }
    if (observation != null) org.nsa.hall.data.UsageObservations(this@recordSessionDiagnostic).record(id, game, release, observation.first, observation.second)
}
