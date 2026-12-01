package org.nsa.hall

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.nsa.hall.security.*
import java.security.KeyPairGenerator
import java.security.Signature
import java.util.Base64

class PendingEnvelopeTest {
    private val pair = KeyPairGenerator.getInstance("Ed25519").generateKeyPair()
    private val keys = JSONArray().put(JSONObject().put("key_id", "test-content-key").put("public_key_base64", Base64.getEncoder().encodeToString(pair.public.encoded)).put("purposes", JSONArray(listOf("release", "app_update", "policy"))))
    private fun envelope(purpose: String): ByteArray {
        val payload = "{\"controlled\":true}".toByteArray()
        val signature = Signature.getInstance("Ed25519").apply { initSign(pair.private); update("NSA/$purpose/v1\u0000".toByteArray() + payload) }.sign()
        return JSONObject().put("envelope_schema", 1).put("purpose", purpose).put("algorithm", "Ed25519").put("key_id", "test-content-key")
            .put("payload_sha256", sha256(payload)).put("payload_base64", Base64.getEncoder().encodeToString(payload))
            .put("signature_base64", Base64.getEncoder().encodeToString(signature)).toString().toByteArray()
    }
    @Test fun retainedUpdateCannotReuseTheInstalledReleaseRevocationException() {
        val raw = envelope("app_update")
        assertTrue(verifySignedPayload(raw, keys, emptySet(), "app_update").getBoolean("controlled"))
        assertThrows(IllegalArgumentException::class.java) { verifySignedPayload(raw, keys, setOf("test-content-key"), "app_update") }
        assertThrows(IllegalArgumentException::class.java) { verifySignedPayload(raw, keys, setOf("test-content-key"), "app_update", sha256("{\"controlled\":true}".toByteArray()), true) }
        val release = envelope("release")
        assertTrue(verifySignedPayload(release, keys, setOf("test-content-key"), "release", sha256("{\"controlled\":true}".toByteArray()), true).getBoolean("controlled"))
    }
    @Test fun changedPendingPayloadAndPurposeAreRejectedBeforeUse() {
        val raw = envelope("app_update")
        val changed = JSONObject(String(raw)).put("payload_base64", Base64.getEncoder().encodeToString("{}".toByteArray())).toString().toByteArray()
        assertThrows(IllegalArgumentException::class.java) { verifySignedPayload(changed, keys, emptySet(), "app_update") }
        assertThrows(IllegalArgumentException::class.java) { verifySignedPayload(raw, keys, emptySet(), "release") }
        assertThrows(IllegalArgumentException::class.java) { verifySignedPayload(raw, keys, emptySet(), "app_update", "f".repeat(64)) }
    }
}
