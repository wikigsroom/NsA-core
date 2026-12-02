package org.nsa.hall

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.nsa.hall.security.*

class CompatibilityCacheTest {
    private fun summary() = JSONObject().put("game_id", "same-game").put("release_id", "new-release").put("name", "Preserved title")
        .put("compatibility", JSONObject().put("status", "verified").put("evidence_id", "proof-for-new-release"))
    @Test fun installedPredecessorCannotBorrowLatestReleaseProof() {
        assertEquals("verified", cardSupportState(summary(), "new-release"))
        assertEquals("unverified", cardSupportState(summary(), "old-release"))
        val stale = summary(); val refreshed = invalidateCachedCompatibility(stale)
        assertEquals("Preserved title", refreshed.getString("name"))
        assertEquals("unverified", refreshed.getJSONObject("compatibility").getString("status"))
        assertFalse(refreshed.getJSONObject("compatibility").has("evidence_id"))
        assertEquals("verified", stale.getJSONObject("compatibility").getString("status"))
    }
    @Test fun cacheFingerprintChangesWithActualAppOrDriverAndIgnoresJsonKeyOrder() {
        val cap = JSONObject().put("api_level", 31).put("abi", "arm64-v8a").put("gpu_driver_digest", "d".repeat(64)).put("page_size_bytes", 4096)
        val binding = JSONArray().put(JSONObject().put("runtime_slot_id", "slot").put("driver_id", "system").put("driver_digest", "d".repeat(64)))
        val original = compatibilityCacheIdentity("a".repeat(64), "b".repeat(64), cap, binding)
        val reordered = JSONObject().put("page_size_bytes", 4096).put("gpu_driver_digest", "d".repeat(64)).put("abi", "arm64-v8a").put("api_level", 31)
        assertEquals(original, compatibilityCacheIdentity("a".repeat(64), "b".repeat(64), reordered, binding))
        assertNotEquals(original, compatibilityCacheIdentity("c".repeat(64), "b".repeat(64), cap, binding))
        assertNotEquals(original, compatibilityCacheIdentity("a".repeat(64), "c".repeat(64), cap, binding))
        assertNotEquals(original, compatibilityCacheIdentity("a".repeat(64), "b".repeat(64), JSONObject(cap.toString()).put("gpu_driver_digest", "e".repeat(64)), binding))
        assertNotEquals(original, compatibilityCacheIdentity("a".repeat(64), "b".repeat(64), cap, JSONArray()))
    }
    @Test fun applicabilityIncludesMeasurementsButNotFeatureOrderAndBlockingDoesNotRewriteOtherReleases() {
        val cap = JSONObject().put("api_level", 31).put("abi", "arm64-v8a").put("ram_bytes", "8589934592")
            .put("vulkan_api", "1.3.0").put("features", JSONArray(listOf("a", "b")))
        val original = compatibilityCacheIdentity("app", "registry", cap, JSONArray())
        assertEquals(original, compatibilityCacheIdentity("app", "registry", JSONObject(cap.toString()).put("features", JSONArray(listOf("b", "a"))), JSONArray()))
        for (change in listOf(JSONObject(cap.toString()).put("ram_bytes", "4294967296"), JSONObject(cap.toString()).put("vulkan_api", "1.2.0"), JSONObject(cap.toString()).put("features", JSONArray())))
            assertNotEquals(original, compatibilityCacheIdentity("app", "registry", change, JSONArray()))
        val blocked = summary().put("known_blocked", true)
        assertEquals("blocked", cardSupportState(blocked, "new-release"))
        assertEquals("unverified", cardSupportState(blocked, "old-release"))
    }
}
