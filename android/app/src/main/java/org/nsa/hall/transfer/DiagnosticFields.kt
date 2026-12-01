package org.nsa.hall.transfer

import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.data.TransferRecord

/** Only these references, never runtime context, paths, nonce or exception text. */
fun diagnosticTransfer(record: TransferRecord): JSONObject {
    val result = JSONObject().put("state", record.state).put("bytes", record.bytes.toString()).put("failures", record.failures)
    val id = Regex("[A-Za-z0-9][A-Za-z0-9._-]{0,159}"); val sha = Regex("[0-9a-f]{64}")
    listOf("task_id" to record.id, "game_id" to record.gameId, "release_id" to record.releaseId).forEach { (key, value) -> if (id.matches(value)) result.put(key, value) }
    if (record.errorCode.matches(Regex("[A-Z][A-Z0-9_]{0,63}"))) result.put("error_code", record.errorCode)
    if (record.errorPhase in listOf("preparing", "index", "downloading", "verifying", "installing", "cleanup")) result.put("error_phase", record.errorPhase)
    if (record.requestId.matches(id)) result.put("request_id", record.requestId)
    runCatching { JSONObject(record.manifest) }.getOrNull()?.let { manifest ->
        manifest.optString("_verified_sha256").takeIf(sha::matches)?.let { result.put("manifest_sha256", it) }
        manifest.optJSONObject("runtime")?.let { runtime ->
            runtime.optString("runtime_slot_id").takeIf(id::matches)?.let { result.put("runtime_slot_id", it) }
            runtime.optString("profile_digest").takeIf(sha::matches)?.let { result.put("profile_digest", it) }
            val modules = runtime.optJSONArray("module_build_ids")
            if (modules != null && modules.length() in 1..32) {
                val safe = (0 until modules.length()).map { modules.optString(it) }
                if (safe.all(sha::matches)) result.put("module_build_ids", JSONArray(safe))
            }
        }
    }
    return result
}
