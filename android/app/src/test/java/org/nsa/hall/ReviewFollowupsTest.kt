package org.nsa.hall

import kotlinx.coroutines.runBlocking
import java.io.File
import java.nio.file.Files
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Assume.assumeNoException
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.nsa.hall.data.codePoints
import org.nsa.hall.data.limitCodePoints
import org.nsa.hall.data.feedbackDescriptionError
import org.nsa.hall.transfer.*

class ReviewFollowupsTest {
    @get:Rule val temporary = TemporaryFolder()
    @Test fun feedbackUsesUnicodeCodePointsAndNeverCutsASurrogatePair() {
        val text = "😀".repeat(2001)
        assertEquals(2001, codePoints(text)); assertEquals(2000, codePoints(limitCodePoints(text, 2000)))
        assertEquals("", feedbackDescriptionError("😀".repeat(10)))
        assertTrue(feedbackDescriptionError("😀".repeat(9)).isNotBlank())
        assertEquals(4000, limitCodePoints(text, 2000).length)
    }
    @Test fun metadataPreviewChangesWhenFilesChangeAndLogicalBytesMatchActualDeletion() {
        val root = temporary.newFolder(); File(root, "nested").mkdirs()
        val file = File(root, "nested/state.dat").apply { writeBytes(ByteArray(7)) }
        val before = measureOwnedTree(root); assertEquals(7L, before.bytes); assertEquals(1L, before.files)
        file.appendText("new"); assertNotEquals(before.fingerprint, measureOwnedTree(root).fingerprint)
        deletePrivateTree(root); assertEquals(0L, measureOwnedTree(root).bytes)
    }
    @Test fun noFollowRejectsALinkBeforeDeletingAnyOwnedFileOrExternalTarget() {
        val owned = temporary.newFolder(); val outside = temporary.newFolder()
        val state = File(outside, "keep.dat").apply { writeText("keep") }
        val ordinary = File(owned, "ordinary.dat").apply { writeText("ordinary") }
        try { Files.createSymbolicLink(File(owned, "linked").toPath(), outside.toPath()) } catch (error: Exception) { assumeNoException("OS account cannot create links", error) }
        assertThrows(IllegalArgumentException::class.java) { deletePrivateTree(owned) }
        assertTrue(state.exists()); assertTrue(ordinary.exists())
        Files.delete(File(owned, "linked").toPath())
    }
    @Test fun commitSpaceAdmissionCanFailAfterPublicationWithoutActivatingAndThenResume() = runBlocking {
        val parent = temporary.newFolder(); val target = File(parent, "version"); val stage = File(parent, ".stage").apply { mkdirs() }; val old = File(parent, ".old")
        File(stage, "ready").writeText("candidate")
        val journalFile = File(parent, "journal.json"); val journal = JSONObject().put("phase", "VERIFIED")
        var calls = 0; var activated = 0; var completed = 0; var block = true
        val commit = InstallCommit(journalFile, journal, target, stage, old, {}, { a,b -> Files.move(a.toPath(), b.toPath()) }, { f,j -> f.writeText(j.toString()) },
            { File(it, "ready").isFile }, { activated++ }, { completed++ }, {}, admit = { calls++; if (block && calls == 2) error("reserve consumed after directory publication") })
        assertTrue(runCatching { commit.recover() }.isFailure)
        assertEquals(0, activated); assertEquals(0, completed); assertTrue(File(target, "ready").exists()); assertEquals("DIRECTORY_PUBLISHED", journal.getString("phase"))
        block = false; assertTrue(commit.recover()); assertEquals(1, activated); assertEquals(1, completed); assertFalse(journalFile.exists())
    }
    @Test fun commitSpaceAdmissionBeforePublicationKeepsCandidateAndOldTarget() = runBlocking {
        val parent = temporary.newFolder(); val target = File(parent, "version").apply { mkdirs() }; File(target, "old").writeText("old")
        val stage = File(parent, ".stage").apply { mkdirs() }; File(stage, "ready").writeText("candidate")
        val journal = JSONObject().put("phase", "VERIFIED")
        val commit = InstallCommit(File(parent,"journal.json"), journal, target, stage, File(parent,".old"), {}, { a,b -> Files.move(a.toPath(),b.toPath()) }, { f,j -> f.writeText(j.toString()) }, { File(it,"ready").isFile }, { fail("must not activate") }, { fail("must not complete") }, {}, admit = { error("reserve unavailable") })
        assertTrue(runCatching { commit.recover() }.isFailure)
        assertTrue(File(target,"old").exists()); assertTrue(File(stage,"ready").exists()); assertEquals("VERIFIED",journal.getString("phase"))
    }
}
