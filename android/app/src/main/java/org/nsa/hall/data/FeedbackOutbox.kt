package org.nsa.hall.data

import android.content.Context
import org.json.JSONObject
import org.nsa.hall.security.sha256
import java.util.UUID

/** One encrypted, user-confirmed intent. An ambiguous result never rotates its key. */
class FeedbackOutbox(context: Context) {
    companion object { private val lock = Any() }
    private val vault = Vault(context, "feedback-outbox")
    fun draft(): JSONObject? = synchronized(lock) { vault.read()?.optJSONObject("draft") }
    fun saveDraft(draft: JSONObject) = synchronized(lock) { vault.write((vault.read() ?: JSONObject()).put("draft", draft)) }
    fun semantic(endpoint: String, draft: JSONObject): String = sha256((endpoint + "\u0000" + draft.toString()).toByteArray())
    fun pending(semantic: String): JSONObject? = synchronized(lock) { vault.read()?.optJSONObject("pending")?.takeIf { it.optString("semantic") == semantic } }
    fun freeze(semantic: String, body: JSONObject, now: Long = System.currentTimeMillis()): JSONObject = synchronized(lock) {
        pending(semantic)?.let { return@synchronized it }
        val intent = JSONObject().put("semantic", semantic).put("key", UUID.randomUUID().toString()).put("body", body).put("created", now)
        val state = vault.read() ?: JSONObject(); vault.write(state.put("pending", intent)); intent
    }
    fun requireRetryWindow(intent: JSONObject, now: Long = System.currentTimeMillis()) {
        require(now - intent.getLong("created") in 0 until 23L * 3600000) { "上次提交结果仍不确定且已超过安全重试期限。请先核实是否已受理；选择“新建反馈”会创建新的提交，可能重复。" }
    }
    fun completed() = synchronized(lock) { vault.clear() }
    fun newIntent() = synchronized(lock) { val state = vault.read() ?: return@synchronized; state.remove("pending"); vault.write(state) }
}
