package org.nsa.hall.security

import org.json.JSONArray
import org.json.JSONObject

/** Cache validity includes execution identity; content visibility is checked separately. */
fun compatibilityCacheIdentity(app: String, registry: String, capability: JSONObject, bindings: JSONArray): String {
    val measured = JSONObject()
    for (key in listOf("api_level", "abi", "gpu_family", "gpu_driver_digest", "page_size_bytes")) if (capability.has(key)) measured.put(key, capability.get(key))
    return sha256(canonicalIndexBytes(JSONObject().put("app_build_id", app).put("runtime_registry_sha256", registry).put("capability", measured).put("runtime_bindings", bindings)))
}

fun invalidateCachedCompatibility(summary: JSONObject): JSONObject = JSONObject(summary.toString()).apply {
    if (has("compatibility")) put("compatibility", JSONObject().put("status", "unverified").put("reason_code", "cached_execution_identity_changed")
        .put("evaluated_at", java.time.Instant.now().toString())
        .put("known_limitations", JSONArray().put("Actual gameplay and save/reload are not verified for this device.")))
}

fun cardSupportState(summary: JSONObject, activeRelease: String = ""): String {
    // An installed predecessor cannot borrow a newer catalogue release's proof.
    if (activeRelease.isNotBlank() && activeRelease != summary.optString("release_id")) return "unverified"
    return summary.optJSONObject("compatibility")?.optString("status").orEmpty()
}
