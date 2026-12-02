package org.nsa.hall.runtime

import org.json.JSONObject

data class RuntimeSettingsRequest(val id: String, val sessionId: String, val gameId: String, val generation: Int,
    val original: String, val live: Boolean, val pad: Boolean, val performance: Boolean, val visit: Int = 0)

/** Only declared Boolean controls cross the runtime boundary; paths and
 * execution identities never come from the settings page. */
fun normalizeRuntimeSettings(value: JSONObject, pad: Boolean, performance: Boolean): JSONObject {
    val allowed = buildList { add("audio"); if (pad) { add("touch_controls"); add("haptics") }; if (performance) add("show_performance") }
    return JSONObject().apply { allowed.forEach { key ->
        require(!value.has(key) || value.get(key) is Boolean) { "设置值格式不正确，请重新打开控制设置" }
        put(key, value.optBoolean(key, key != "show_performance"))
    } }
}

fun cacheObservation(raw: String): JSONObject {
    require(raw.toByteArray().size <= 2048)
    val value = JSONObject(raw)
    require(value.getString("state") in setOf("pending", "created", "reused", "rebuilt", "disabled", "not_required", "unavailable"))
    val bytes = value.getString("bytes"); require(bytes.matches(Regex("0|[1-9][0-9]{0,15}")) && bytes.toLong() <= 1024L * 1024 * 1024 * 1024)
    return JSONObject().put("state", value.getString("state")).put("bytes", bytes)
}
