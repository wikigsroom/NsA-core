package org.nsa.hall

import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.runBlocking
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.nsa.hall.security.sha256
import org.nsa.hall.transfer.IndexStore
import java.io.File
import java.util.UUID

/** Compiled with the candidate; execution requires a separately authorized phone run. */
class BoundedIndexTest {
    private fun index(paths: List<String>) = JSONObject().put("index_schema", 1).put("release_id", "release")
        .put("file_count", paths.size).put("unpacked_bytes", paths.size.toString()).put("files", JSONArray(paths.map { path ->
            JSONObject().put("path", path).put("bytes", "1").put("sha256", "a".repeat(64)).put("role", "resource")
        }))
    private suspend fun isolated(test: suspend (File, File) -> Unit) {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(context.cacheDir, "bounded-index-${UUID.randomUUID()}").apply { mkdirs() }
        try { test(root, File(root, "lookup").apply { mkdir() }) } finally { root.deleteRecursively() }
    }
    @Test fun largeIndexLookupAndCancellationCleanTheDisposableDatabase() = runBlocking { isolated { root, cache ->
        val source = File(root, "files.json").apply { writeText(index((0 until 40000).map { "RomFS/$it.bin" }).toString()) }
        val expected = JSONObject().put("bytes", source.length().toString()).put("sha256", sha256(source))
        IndexStore.open(source, "files", cache, expected).use { store -> assertEquals(40000, store.count); assertNotNull(store.find("RomFS/39999.bin")) }
        assertEquals(0, cache.listFiles()!!.size)
        try { IndexStore.open(source, "files", cache, expected, checkpoint = { throw CancellationException("stop") }); fail() } catch (_: CancellationException) { }
        assertEquals(0, cache.listFiles()!!.size)
    } }
    @Test fun prefixCollisionsAndByteSummaryMismatchCannotReachInstallation() = runBlocking { isolated { root, cache ->
        listOf(index(listOf("a", "a/b")), index(listOf("a/b", "a")), index(listOf("a")).put("unpacked_bytes", "2"), index(listOf("RomFS/I", "RomFS/ı"))).forEach { value ->
            val source = File(root, "files.json").apply { writeText(value.toString()) }
            val expected = JSONObject().put("bytes", source.length().toString()).put("sha256", sha256(source))
            assertTrue(runCatching { IndexStore.open(source, "files", cache, expected).close() }.isFailure)
            assertEquals(0, cache.listFiles()!!.size)
        }
    } }
}
