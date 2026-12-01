package org.nsa.hall.security

import kotlinx.coroutines.ensureActive
import java.io.File
import java.io.InputStream
import java.security.MessageDigest
import kotlin.coroutines.coroutineContext

/** A cancellation/intent checkpoint is reached before every bounded read. */
suspend fun sha256Checked(file: File, checkpoint: suspend () -> Unit = {}): String = file.inputStream().use { sha256Checked(it, checkpoint) }
suspend fun sha256Checked(input: InputStream, checkpoint: suspend () -> Unit = {}): String {
    val hash = MessageDigest.getInstance("SHA-256"); val buffer = ByteArray(1024 * 1024)
    while (true) { coroutineContext.ensureActive(); checkpoint(); val n = input.read(buffer); if (n < 0) break; hash.update(buffer, 0, n) }
    return hash.digest().joinToString("") { "%02x".format(it) }
}
