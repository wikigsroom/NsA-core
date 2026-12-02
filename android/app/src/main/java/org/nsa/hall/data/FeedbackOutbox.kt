package org.nsa.hall.data

import android.content.Context
import org.json.JSONObject
import org.nsa.hall.security.sha256
import java.util.UUID

internal interface FeedbackStore { fun read(): JSONObject?; fun write(value: JSONObject) }
private class EncryptedFeedbackStore(context: Context) : FeedbackStore {
    private val vault = Vault(context, "feedback-outbox")
    override fun read() = vault.read()
    override fun write(value: JSONObject) = vault.write(value)
}

/** One confirmed request and one revision-owned draft. Late page writers cannot
 * resurrect acknowledged content or clear a newer/differently scoped draft. */
class FeedbackOutbox internal constructor(private val store: FeedbackStore) {
    constructor(context: Context) : this(EncryptedFeedbackStore(context))
    companion object { private val lock = Any() }
    fun scope(endpoint: String, game: String) = sha256((endpoint + "\u0000" + game).toByteArray())
    fun semantic(endpoint: String, draft: JSONObject): String = sha256((endpoint + "\u0000" + draft.toString()).toByteArray())
    fun open(scope: String, owner: String): JSONObject = synchronized(lock) {
        val state = store.read() ?: JSONObject()
        // The legacy single draft has no endpoint binding. Preserve it without
        // silently submitting it; the current page only adopts the same game.
        state.put("owner", owner).put("owner_scope", scope)
        store.write(state); JSONObject(state.toString())
    }
    fun saveDraft(owner: String, scope: String, revision: Long, draft: JSONObject): Boolean = synchronized(lock) {
        val state = store.read() ?: return@synchronized false
        if (state.optString("owner") != owner || state.optString("owner_scope") != scope) return@synchronized false
        if (state.optString("ack_scope") == scope && revision <= state.optLong("ack_revision", -1)) return@synchronized false
        if (state.optString("draft_scope") == scope && revision < state.optLong("draft_revision", -1)) return@synchronized false
        store.write(state.put("draft", JSONObject(draft.toString())).put("draft_scope", scope).put("draft_revision", revision)); true
    }
    fun discardDraft(owner: String, scope: String, revision: Long) = synchronized(lock) {
        val state = store.read() ?: return@synchronized
        if (state.optString("owner") != owner || state.optString("owner_scope") != scope) return@synchronized
        if (state.optString("draft_scope") == scope && state.optLong("draft_revision", -1) <= revision) state.remove("draft")
        if (state.optString("ack_scope") != scope) state.put("ack_revision", -1)
        state.put("ack_scope", scope).put("ack_revision", maxOf(revision, state.optLong("ack_revision", -1)))
        store.write(state)
    }
    fun pending(semantic: String): JSONObject? = synchronized(lock) { store.read()?.optJSONObject("pending")?.takeIf { it.optString("semantic") == semantic } }
    fun freeze(semantic: String, body: JSONObject, now: Long = System.currentTimeMillis()): JSONObject = synchronized(lock) {
        pending(semantic)?.let { return@synchronized it }
        val intent = JSONObject().put("semantic", semantic).put("key", UUID.randomUUID().toString()).put("body", JSONObject(body.toString())).put("created", now)
        val state = store.read() ?: JSONObject(); store.write(state.put("pending", intent)); intent
    }
    fun requireRetryWindow(intent: JSONObject, now: Long = System.currentTimeMillis()) {
        require(now - intent.getLong("created") in 0 until 23L * 3600000) { "上次提交结果仍不确定且已超过安全重试期限。请先核实是否已受理；选择“新建反馈”会创建新的提交，可能重复。" }
    }
    fun completed(intent: JSONObject, scope: String, revision: Long, draft: JSONObject) = synchronized(lock) {
        val state = store.read() ?: JSONObject()
        if (state.optJSONObject("pending")?.optString("key") == intent.getString("key")) state.remove("pending")
        if (state.optString("draft_scope") == scope && state.optLong("draft_revision", -1) <= revision && state.optJSONObject("draft")?.toString() == draft.toString()) state.remove("draft")
        if (state.optString("ack_scope") != scope) state.put("ack_revision", -1)
        state.put("ack_scope", scope).put("ack_revision", maxOf(revision, state.optLong("ack_revision", -1)))
        store.write(state)
    }
    fun newIntent() = synchronized(lock) { val state = store.read() ?: return@synchronized; state.remove("pending"); store.write(state) }
}
