package org.nsa.hall

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.nsa.hall.data.*
import org.nsa.hall.runtime.*
import org.nsa.hall.transfer.*

/** Exercises production draft transitions/projections, not Android framework mocks. */
class CompletionV0100Test {
    private class MemoryStore : FeedbackStore {
        var value: String? = null
        override fun read() = value?.let(::JSONObject)
        override fun write(value: JSONObject) { this.value = value.toString() }
    }
    private fun draft(text: String) = JSONObject().put("game_id", "original-demo").put("description", text)

    @Test fun feedbackReceiptAndLateWritersCannotResurrectAcknowledgedContent() {
        val store = MemoryStore(); val outbox = FeedbackOutbox(store)
        val scope = outbox.scope("https://example.invalid", "original-demo"); val value = draft("old submitted draft")
        outbox.open(scope, "page-a"); assertTrue(outbox.saveDraft("page-a", scope, 4, value))
        val intent = outbox.freeze(outbox.semantic("https://example.invalid", value), JSONObject().put("description", "exact submitted body"), 100)
        outbox.completed(intent, scope, 4, value)
        assertFalse(outbox.saveDraft("page-a", scope, 4, value))
        assertFalse(store.read()!!.has("draft")); assertFalse(store.read()!!.has("pending"))
        assertTrue(outbox.saveDraft("page-a", scope, 5, draft("new text")))
        outbox.completed(intent, scope, 4, value)
        assertEquals("new text", store.read()!!.getJSONObject("draft").getString("description"))
    }
    @Test fun feedbackOwnerAndRevisionRejectStaleDebounceAcrossPageReentry() {
        val store = MemoryStore(); val outbox = FeedbackOutbox(store); val scope = outbox.scope("https://one.invalid", "original-demo")
        outbox.open(scope, "a"); outbox.saveDraft("a", scope, 1, draft("one"))
        outbox.open(scope, "b"); assertTrue(outbox.saveDraft("b", scope, 3, draft("three")))
        assertFalse(outbox.saveDraft("a", scope, 4, draft("late page a")))
        assertFalse(outbox.saveDraft("b", scope, 2, draft("late debounce")))
        outbox.discardDraft("a", scope, 100)
        assertEquals("three", store.read()!!.getJSONObject("draft").getString("description"))
        outbox.discardDraft("b", scope, 3); assertFalse(outbox.saveDraft("b", scope, 3, draft("resurrection")))
        assertFalse(store.read()!!.has("draft"))
    }
    @Test fun lateFeedbackReceiptKeepsNewerDraftAndDifferentScope() {
        val store = MemoryStore(); val outbox = FeedbackOutbox(store)
        val a = outbox.scope("https://one.invalid", "original-demo"); val b = outbox.scope("https://two.invalid", "original-demo")
        val submitted = draft("submitted")
        outbox.open(a, "a"); outbox.saveDraft("a", a, 1, submitted)
        val intent = outbox.freeze("semantic-a", JSONObject().put("description", "submitted"), 100)
        outbox.open(b, "b"); outbox.saveDraft("b", b, 1, draft("second service"))
        outbox.completed(intent, a, 1, submitted)
        assertEquals(b, store.read()!!.getString("draft_scope"))
        assertEquals("second service", store.read()!!.getJSONObject("draft").getString("description"))
        assertTrue(outbox.saveDraft("b", b, 2, draft("new second-service text")))
    }
    @Test fun uncertainFeedbackRetryKeepsExactBodyKeyAndWindow() {
        val store = MemoryStore(); val outbox = FeedbackOutbox(store)
        val body = JSONObject().put("description", "same request").put("diagnostic_upload_id", "already-uploaded")
        val first = outbox.freeze("same", body, 100)
        body.put("description", "mutated caller")
        val retry = outbox.freeze("same", JSONObject().put("description", "must not replace"), 200)
        assertEquals(first.getString("key"), retry.getString("key"))
        assertEquals("same request", retry.getJSONObject("body").getString("description"))
        outbox.requireRetryWindow(retry, 100 + 22 * 3600000L)
        assertThrows(IllegalArgumentException::class.java) { outbox.requireRetryWindow(retry, 100 + 23 * 3600000L) }
        outbox.newIntent(); assertNotEquals(first.getString("key"), outbox.freeze("same", body, 300).getString("key"))
    }
    @Test fun phasesAndActionsKeepVerificationInstallationAndTerminalDistinct() {
        assertTrue(taskPresentation("downloading").pause)
        listOf("verifying", "installing").forEach { state ->
            val phase = taskPresentation(state); assertFalse(phase.pause); assertTrue(phase.cancel); assertFalse(phase.terminal)
            val row = TransferRecord("task", "demo", "release", "{\"game_version\":\"1.0\"}", state = state, bytes = 100, total = 100)
            val notice = transferNotice(row, "Original")
            assertTrue(notice.title.contains("Original")); assertTrue(notice.title.contains("1.0"))
            assertEquals(phase.label, notice.text); assertFalse(notice.text.contains("100%"))
        }
        assertTrue(taskPresentation("completed").terminal); assertFalse(taskPresentation("completed").cancel)
        assertTrue(taskPresentation("failed").terminal); assertFalse(taskPresentation("failed").pause)
        assertFalse(taskPresentation("installing", "cancel").cancel)
        assertEquals("storage", transferFailureCategory("installing", "STORAGE_INSUFFICIENT"))
        assertEquals("hash", transferFailureCategory("downloading", "CHUNK_HASH_MISMATCH"))
        assertEquals("transfer", transferFailureCategory("downloading", "NETWORK_UNAVAILABLE"))
    }
    @Test fun installedPrimaryActionDoesNotInviteBlockedOrUnavailableRuntime() {
        assertEquals("manage", installedAction("r", "ready", true).action)
        assertEquals("app-update", installedAction("r", "ready", false, false).action)
        assertEquals("repair", installedAction("r", "repair_required", false).action)
        assertEquals("play", installedAction("r", "ready", false).action)
    }
    @Test fun capabilityResponseRejectsEmptyDuplicatesAndInvalidStateButAllowsPartial() {
        fun row(id: String, state: String) = JSONObject().put("release_id", id).put("compatibility", JSONObject().put("status", state))
        assertThrows(IllegalArgumentException::class.java) { compatibilityEvaluations(JSONObject().put("evaluations", JSONArray())) }
        val one = row("r", "unverified")
        assertEquals(1, compatibilityEvaluations(JSONObject().put("evaluations", JSONArray().put(one))).size)
        assertThrows(IllegalArgumentException::class.java) { compatibilityEvaluations(JSONObject().put("evaluations", JSONArray().put(one).put(one))) }
        assertThrows(IllegalArgumentException::class.java) { compatibilityEvaluations(JSONObject().put("evaluations", JSONArray().put(row("r", "made-up")))) }
    }
    @Test fun runtimeSettingsStripUndeclaredControlsAndExecutionIdentities() {
        val raw = JSONObject().put("audio", false).put("show_performance", true).put("touch_controls", false).put("resource_root", "/untrusted")
        val original = normalizeRuntimeSettings(raw, false, false)
        assertEquals(setOf("audio"), original.keys().asSequence().toSet()); assertFalse(original.getBoolean("audio"))
        val capable = normalizeRuntimeSettings(raw, true, true)
        assertFalse(capable.getBoolean("touch_controls")); assertTrue(capable.getBoolean("show_performance")); assertFalse(capable.has("resource_root"))
        assertThrows(IllegalArgumentException::class.java) { normalizeRuntimeSettings(JSONObject().put("audio", "false"), true, true) }
    }
    @Test fun cacheObservationsAreBoundedAndNeverExposeArbitraryNativeFields() {
        val value = cacheObservation("{\"state\":\"reused\",\"bytes\":\"8192\",\"path\":\"private\"}")
        assertEquals(setOf("state", "bytes"), value.keys().asSequence().toSet())
        for (raw in listOf("{\"state\":\"100%\",\"bytes\":\"0\"}", "{\"state\":\"reused\",\"bytes\":\"-1\"}", "{\"state\":\"reused\",\"bytes\":\"1099511627777\"}"))
            assertThrows(IllegalArgumentException::class.java) { cacheObservation(raw) }
    }
    @Test fun unsupportedSaveSchemaExplainsRecoveryBeforeAnyImportWrite() {
        val value = JSONObject().put("save_schema", 2).put("game_id", "demo").put("local_player_id", "local")
            .put("source_release_id", "r").put("compatibility_group", "g").put("commit_seq", 0)
            .put("created_at", "2026-12-03T00:00:00Z").put("total_bytes", "0").put("files", JSONArray())
        val failure = assertThrows(IllegalArgumentException::class.java) { SaveFormat.validate(value) }
        assertTrue(failure.message!!.contains("重新选择兼容备份")); assertTrue(failure.message!!.contains("原存档未修改"))
    }
}
