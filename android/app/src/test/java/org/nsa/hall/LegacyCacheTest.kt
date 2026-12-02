package org.nsa.hall

import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.nsa.hall.transfer.migrateLegacyPipelineCacheFile

class LegacyCacheTest {
    @get:Rule val temporary = TemporaryFolder()
    private fun cache() = ByteBuffer.allocate(11).order(ByteOrder.LITTLE_ENDIAN).putInt(0x31455050).putInt(16).put(byteArrayOf(1, 2, 3)).array()
    @Test fun recognizedGeneratedRecordIncludingTornTailMovesOutOfImmutablePackage() {
        val anchor = temporary.newFolder(); val root = File(anchor, "versions/r").apply { mkdirs() }; val target = File(anchor, "cache/binding").apply { mkdirs() }
        val old = File(root, "vk_pipelines.bin").apply { writeBytes(cache()) }
        val synced = mutableListOf<File>()
        migrateLegacyPipelineCacheFile(root, anchor, false, sync = { synced.add(it) }) { target }
        assertFalse(old.exists()); assertArrayEquals(cache(), File(target, "vk_pipelines.bin").readBytes())
        assertEquals(setOf(root, target), synced.toSet())
    }
    @Test fun signedOrUnknownFilesArePreservedAndNeverConstructCacheDestination() {
        val anchor = temporary.newFolder(); val root = File(anchor, "release").apply { mkdirs() }; val old = File(root, "vk_pipelines.bin")
        old.writeBytes(cache()); migrateLegacyPipelineCacheFile(root, anchor, true) { error("signed resource must stay") }
        assertArrayEquals(cache(), old.readBytes())
        old.writeText("unknown contents")
        migrateLegacyPipelineCacheFile(root, anchor, false) { error("unrecognized file must stay") }
        assertEquals("unknown contents", old.readText())
    }
    @Test fun existingNewCacheIsNotOverwrittenAndOwnershipCannotEscapeAnchor() {
        val anchor = temporary.newFolder(); val root = File(anchor, "release").apply { mkdirs() }; val target = File(anchor, "cache").apply { mkdirs() }
        val current = File(target, "vk_pipelines.bin").apply { writeText("current") }
        File(root, "vk_pipelines.bin").writeBytes(cache())
        migrateLegacyPipelineCacheFile(root, anchor, false, sync = {}) { target }
        assertEquals("current", current.readText()); assertEquals(1, target.listFiles()!!.count { it.name.startsWith("legacy-") })
        val outside = temporary.newFolder(); val external = File(outside, "vk_pipelines.bin").apply { writeBytes(cache()) }
        assertThrows(IllegalArgumentException::class.java) { migrateLegacyPipelineCacheFile(outside, anchor, false) { target } }
        assertArrayEquals(cache(), external.readBytes())
    }
}
