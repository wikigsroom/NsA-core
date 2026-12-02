package org.nsa.hall.runtime

import java.io.File
import java.nio.file.Files
import java.nio.file.LinkOption
import java.nio.file.attribute.BasicFileAttributes
import java.security.MessageDigest

/** Process-local proof for an OS-owned immutable APK extraction, not caller JSON. */
class PreparedNativeLibrary private constructor(private val path: File, private val expectedHash: String,
    private val identity: List<String>) {
    fun matches(directory: File, name: String, hash: String): Boolean = runCatching {
        hash == expectedHash && library(directory, name) == path && metadata(path) == identity
    }.getOrDefault(false)

    companion object {
        private fun library(directory: File, name: String): File {
            require(name.matches(Regex("libnsa_[a-z0-9_]+\\.so")))
            val root = directory.canonicalFile
            val file = File(root, name)
            require(!Files.isSymbolicLink(file.toPath()) && file.canonicalFile.parentFile == root)
            return file.canonicalFile
        }
        private fun metadata(file: File): List<String> {
            val value = Files.readAttributes(file.toPath(), BasicFileAttributes::class.java, LinkOption.NOFOLLOW_LINKS)
            require(value.isRegularFile)
            return listOf(value.fileKey()?.toString().orEmpty(), value.size().toString(), value.lastModifiedTime().toString(), value.creationTime().toString())
        }
        fun prepare(directory: File, name: String, hash: String): PreparedNativeLibrary {
            require(hash.matches(Regex("[0-9a-f]{64}")))
            val file = library(directory, name); val before = metadata(file)
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    check(!Thread.currentThread().isInterrupted)
                    val count = input.read(buffer); if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            require(digest.digest().joinToString("") { "%02x".format(it) } == hash && metadata(file) == before)
            return PreparedNativeLibrary(file, hash, before)
        }
    }
}
