package org.nsa.hall

import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.nsa.hall.data.ApiException
import org.nsa.hall.data.TransferRecord
import org.nsa.hall.security.*
import org.nsa.hall.transfer.*
import java.io.File
import java.io.InputStream
import java.io.RandomAccessFile
import java.nio.file.Files
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.nsa.hall.runtime.appendSessionDiagnostic
import org.nsa.hall.runtime.diagnosticSession

class BoundedDeliveryTest {
    @get:Rule val temporary = TemporaryFolder()
    private fun draft(root: File, sync: (File) -> Unit = {}) = SaveImportDraft(root, sync) { file, value -> file.writeText(value.toString()) }

    @Test fun ownedPreJournalImportIsReclaimedBeforeSameOperationRetries() {
        val root = temporary.newFolder(); File(root, "committed").mkdir(); File(root, "committed/state.dat").writeText("old")
        val stage = draft(root).begin("same-operation"); File(stage, "partial").writeText("unfinished")
        assertTrue(File(root, "import-owner.json").exists())
        draft(root).recover(); draft(root).recover()
        assertEquals("old", File(root, "committed/state.dat").readText())
        assertFalse(stage.exists()); assertTrue(draft(root).begin("same-operation").isDirectory)
    }
    @Test fun ownerIsDurableBeforeMkdirSyncAndRecoveryNeverDeletesUniqueOldCopy() {
        val root = temporary.newFolder()
        val interrupted = draft(root) { throw java.io.IOException("injected sync failure") }
        assertTrue(runCatching { interrupted.begin("crash") }.isFailure)
        assertTrue(File(root, "import-owner.json").exists())
        File(root, "before-import").mkdir(); File(root, "before-import/progress").writeText("unique")
        assertTrue(runCatching { draft(root).recover() }.isFailure)
        assertEquals("unique", File(root, "before-import/progress").readText())
        File(root, "before-import/progress").delete(); File(root, "before-import").delete()
        draft(root).recover(); assertFalse(File(root, "import-owner.json").exists())
    }
    @Test fun incompleteCleanupKeepsOwnershipForRetry() {
        val root = temporary.newFolder(); val stage = draft(root).begin("retry"); File(stage, "partial").writeText("part")
        assertTrue(runCatching { draft(root) { throw java.io.IOException("injected cleanup sync failure") }.recover() }.isFailure)
        assertTrue(File(root, "import-owner.json").exists())
        draft(root).recover(); assertFalse(File(root, "import-owner.json").exists())
    }
    @Test fun fullHashUsesBoundedReadsAndStopsAtTheNextCheckpoint() = runBlocking {
        var reads = 0; var largest = 0
        val input = object : InputStream() {
            override fun read(): Int = error("Expected bounded bulk reads")
            override fun read(buffer: ByteArray, offset: Int, length: Int): Int { largest = maxOf(largest, length); reads++; buffer.fill(1, offset, offset + length); return length }
        }
        var checkpoints = 0
        try { sha256Checked(input) { if (++checkpoints == 3) throw CancellationException("intent changed") }; fail() } catch (_: CancellationException) { }
        assertEquals(2, reads); assertEquals(1024 * 1024, largest)
    }
    @Test fun chunkHashDoesNotReadOutsideItsSignedSegment() = runBlocking {
        val file = temporary.newFile(); file.writeBytes("prefix-selected-suffix".toByteArray())
        RandomAccessFile(file, "r").use { input ->
            assertEquals(sha256("selected".toByteArray()), segmentHash(input, 7, 8))
            assertTrue(runCatching { segmentHash(input, 0, 8388609) }.isFailure)
            assertTrue(runCatching { segmentHash(input, 10, 100) }.isFailure)
        }
    }
    @Test fun structuredFailuresAndDiagnosticsNeverCopyPathsOrRuntimeSecrets() {
        val failure = TransferFailure.from(ApiException("OBJECT_CHANGED", "资源已更新", status = 409, requestId = "request-17"), "downloading")
        assertEquals("OBJECT_CHANGED", failure.code); assertEquals("request-17", failure.requestId)
        val generic = TransferFailure.from(java.io.IOException("/private/sensitive/path"), "installing")
        assertFalse(generic.message.contains("sensitive"))
        val manifest = JSONObject().put("nonce", "secret").put("save_root", "/private/save").put("_verified_sha256", "a".repeat(64))
            .put("runtime", JSONObject().put("runtime_slot_id", "slot").put("profile_digest", "b".repeat(64)))
        val record = TransferRecord("task", "game", "release", manifest.toString(), error = "/private/message", errorCode = failure.code, errorPhase = failure.phase, requestId = failure.requestId)
        val report = diagnosticTransfer(record)
        assertEquals("request-17", report.getString("request_id")); assertEquals("slot", report.getString("runtime_slot_id"))
        assertFalse(report.toString().contains("private")); assertFalse(report.toString().contains("secret")); assertFalse(report.has("error"))
    }
    @Test fun portablePathRulesRejectControlReservedNamesAndNormalizationChanges() {
        listOf("RomFS/\u0085bad", "RomFS/NUL.txt", "RomFS/name?", "RomFS/e\u0301", "RomFS/unpaired\ud800").forEach { path ->
            assertTrue(path, runCatching { safeRelativePath(path) }.isFailure)
        }
        assertEquals("RomFS/中文.bin", safeRelativePath("RomFS/中文.bin"))
    }
    @Test fun classic65535DirectoryWorksAndMetadataBudgetsFailBeforeZipAllocation() {
        val file = temporary.newFile()
        file.outputStream().use { output ->
            repeat(65535) { number ->
                val name = number.toString().toByteArray(); val header = ByteBuffer.allocate(46).order(ByteOrder.LITTLE_ENDIAN)
                header.putInt(0, 0x02014b50); header.putShort(28, name.size.toShort()); output.write(header.array()); output.write(name)
            }
        }
        val size = file.length(); val end = ByteBuffer.allocate(22).order(ByteOrder.LITTLE_ENDIAN)
        end.putInt(0, 0x06054b50); end.putShort(8, 65535.toShort()); end.putShort(10, 65535.toShort()); end.putInt(12, size.toInt())
        file.appendBytes(end.array())
        rejectLinksAndSpecialEntries(file)
        assertTrue(runCatching { rejectLinksAndSpecialEntries(file, maximumEntries = 100) }.isFailure)
        assertTrue(runCatching { rejectLinksAndSpecialEntries(file, maximumDirectory = 100) }.isFailure)
        RandomAccessFile(file, "rw").use { it.seek(28); it.write(byteArrayOf(0xff.toByte(), 0x7f)) }
        assertTrue(runCatching { rejectLinksAndSpecialEntries(file) }.isFailure)
    }
    @Test fun sessionHistoryRetainsIdentityAndLaunchAcrossManySavesWithoutPrivateContext() {
        val config = JSONObject().put("runtime_slot_id", "slot").put("core_revision", "a".repeat(40)).put("profile_digest", "b".repeat(64))
            .put("nonce", "secret").put("save_root", "/private/save")
        var trace = appendSessionDiagnostic(null, "session", "game", "release", "launch_requested", config, JSONObject(), 1000, 10, 3)
        repeat(1000) { n -> trace = appendSessionDiagnostic(trace, "session", "game", "release", "save_committed", JSONObject(), JSONObject().put("seq", n + 1).put("monotonic_elapsed_ms", (n * 10).toString()), 1000L + n, 10L + n, 3) }
        trace = appendSessionDiagnostic(trace, "session", "game", "release", "return_to_hall", JSONObject(), JSONObject(), 3000, 2010, 3)
        val upload = diagnosticSession(trace)
        assertEquals(3, upload.getJSONArray("phases").length()); assertEquals("launch_requested", upload.getJSONArray("phases").getJSONObject(0).getString("phase"))
        assertEquals("9990", upload.getJSONArray("phases").getJSONObject(1).getString("runtime_elapsed_ms"))
        assertEquals("a".repeat(40), upload.getString("core_revision"))
        assertFalse(upload.toString().contains("secret")); assertFalse(upload.toString().contains("private")); assertFalse(upload.has("_host_origin_ms"))
        val upgraded = diagnosticSession(appendSessionDiagnostic(trace, "session", "game", "release", "orphan_reconciled", JSONObject(), JSONObject(), 4000, 3000, 4))
        assertEquals(3, upgraded.getInt("app_version_code")); assertEquals(4, upgraded.getInt("observer_app_version_code"))
        assertFalse(appendSessionDiagnostic(null, "old-session", "game", "release", "orphan_reconciled", JSONObject(), JSONObject(), 4000, 3000, 4).has("app_version_code"))
    }
}
