package org.nsa.hall

import android.content.Context
import android.content.ContextWrapper
import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.runBlocking
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.nsa.hall.data.*
import org.nsa.hall.transfer.SaveManager
import org.nsa.hall.transfer.StorageReconciliation
import org.nsa.hall.security.canonicalIndexBytes
import org.nsa.hall.security.sha256
import org.json.JSONArray
import java.io.File
import java.util.UUID
import java.util.zip.ZipFile

/** Isolated Room/files; never deletes the player's installed game or saves. */
@RunWith(AndroidJUnit4::class)
class SaveRecoveryTest {
    private class IsolatedContext(base: Context, private val root: File) : ContextWrapper(base) {
        override fun getFilesDir() = File(root, "files").apply { mkdirs() }
        override fun getCacheDir() = File(root, "cache").apply { mkdirs() }
        override fun getDatabasePath(name: String) = File(root, "db/$name").apply { parentFile!!.mkdirs() }
        override fun getSharedPreferences(name: String, mode: Int) = super.getSharedPreferences(root.name + "-" + name, mode)
    }
    private suspend fun seed(repository: HallRepository, demo: Boolean = false) {
        val manifest = JSONObject().put("runtime", JSONObject().put("runtime_slot_id", if (demo) "nsa-2048-v1" else "test-slot"))
            .put("save", JSONObject().put("compatibility_group", "test-save-v1"))
        repository.dao.putGame(GameRecord("save-test", "{}", activeRelease = "release-1"))
        repository.dao.putInstall(InstallRecord("save-test", "release-1", manifest.toString()))
        repository.saveRoot("save-test").mkdirs()
        File(repository.saveRoot("save-test"), "state.dat").writeText("first-save")
    }
    @Test fun importedSnapshotRegistersOnceAndReexportUsesItsLocalRevision() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            seed(repository)
            val saves = SaveManager(repository); val archive = saves.createExport("save-test")
            File(repository.saveRoot("save-test"), "state.dat").writeText("second-save")
            saves.importVerified("save-test", archive, "import-test-1")
            assertEquals("first-save", File(repository.saveRoot("save-test"), "state.dat").readText())
            val index = JSONObject(repository.dao.fact("save-index:save-test")!!.value)
            assertEquals("import", index.getString("kind")); assertEquals(1L, index.getLong("revision")); assertEquals(0L, index.getLong("origin_commit_seq"))
            saves.importVerified("save-test", archive, "import-test-1")
            assertEquals(index.toString(), repository.dao.fact("save-index:save-test")!!.value)
            val exported = saves.createExport("save-test")
            ZipFile(exported).use { zip ->
                val metadata = JSONObject(zip.getInputStream(zip.getEntry("backup.json")).bufferedReader().readText())
                assertEquals(1L, metadata.getLong("commit_seq")); assertEquals("release-1", metadata.getString("source_release_id"))
            }
            val backups = File(repository.context.filesDir, "players/local/backups/save-test").listFiles().orEmpty()
            assertEquals(1, backups.size)
            ZipFile(backups.single()).use { zip -> assertEquals("second-save", zip.getInputStream(zip.getEntry("files/state.dat")).bufferedReader().readText()) }
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun importConfirmationSurvivesNewRepositoryAndKeepsItsOriginalGame() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val context = IsolatedContext(base, root)
        var repository = HallRepository(context)
        try {
            seed(repository)
            val archive = SaveManager(repository).createExport("save-test")
            repository.saveExchange.begin("save-test", "import", "saves")
            val id = JSONObject(repository.dao.fact("pending-save")!!.value).getString("id")
            assertEquals("import", repository.saveExchange.claimPicker(id))
            assertTrue(repository.saveExchange.result("import", Uri.fromFile(archive), id))
            repository.database.close(); repository = HallRepository(context)
            repository.saveExchange.recover()
            val pending = JSONObject(repository.dao.fact("pending-save")!!.value)
            assertEquals("save-test", pending.getString("game_id")); assertEquals("confirm", pending.getString("stage")); assertEquals(id, pending.getString("id"))
            repository.saveExchange.confirm(id)
            assertNull(repository.dao.fact("pending-save")); assertEquals(id, JSONObject(repository.dao.fact("save-index:save-test")!!.value).getString("import_id"))
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun demoExportIncludesOnlyItsAuthoritativeCommittedFile() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            seed(repository, true)
            File(repository.saveRoot("save-test"), "state.new").writeText("uncommitted")
            ZipFile(SaveManager(repository).createExport("save-test")).use { zip -> assertEquals(setOf("backup.json", "files/state.dat"), zip.entries().asSequence().map { it.name }.toSet()) }
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun startupReconcilesReadyFilesAndPausedChunksButKeepsCompletedHistory() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            val index = JSONObject().put("index_schema", 1).put("release_id", "release-1").put("file_count", 1).put("unpacked_bytes", "3")
                .put("files", JSONArray().put(JSONObject().put("path", "RomFS/data.bin").put("role", "resource").put("bytes", "3").put("sha256", sha256("abc".toByteArray()))))
            val rawIndex = canonicalIndexBytes(index)
            val manifest = JSONObject().put("release_id", "release-1").put("runtime", JSONObject().put("runtime_slot_id", "test-slot")).put("_verified_sha256", "a".repeat(64)).put("file_count", 1).put("unpacked_bytes", "3")
                .put("file_index", JSONObject().put("bytes", rawIndex.size.toString()).put("sha256", sha256(rawIndex)))
            val release = repository.releaseRoot("save-test", "release-1")
            File(release, "RomFS").mkdirs(); File(release, "RomFS/data.bin").writeText("abc")
            // Exercise the old installer's reserialized index representation.
            File(release, ".file-index.json").writeText(index.toString())
            File(release, ".ready.json").writeText(JSONObject().put("release_id", "release-1").put("manifest_sha256", "a".repeat(64)).put("file_count", 1).toString())
            val installed = InstallRecord("save-test", "release-1", manifest.toString())
            repository.dao.putInstall(installed)
            assertNull(StorageReconciliation(repository).installationProblem(installed))
            File(release, "RomFS/data.bin").delete()
            val firstChunk = ByteArray(8388608) { 97 }; val secondChunk = "def".toByteArray()
            val chunks = JSONObject().put("index_schema", 1).put("object_id", "archive-1").put("bytes", "8388611").put("chunk_size_bytes", "8388608").put("chunks", JSONArray().apply {
                listOf(firstChunk, secondChunk).forEachIndexed { number, bytes -> put(JSONObject().put("index", number).put("offset_bytes", (number * 8388608L).toString()).put("length_bytes", bytes.size.toString()).put("sha256", sha256(bytes))) }
            })
            val rawChunks = canonicalIndexBytes(chunks)
            val transferManifest = JSONObject().put("archive", JSONObject().put("object_id", "archive-1").put("bytes", "8388611")).put("chunk_index", JSONObject().put("bytes", rawChunks.size.toString()).put("sha256", sha256(rawChunks)))
            val task = File(repository.transferRoot, "transfer-1").apply { mkdirs() }
            File(task, "chunk_index.json").writeBytes(rawChunks); File(task, "archive.zip.partial").outputStream().use { it.write(firstChunk); it.write("XXXtail".toByteArray()) }
            repository.dao.putTransfer(TransferRecord("transfer-1", "save-test", "release-1", transferManifest.toString(), state = "paused", intent = "pause", bytes = 8388611, total = 8388611))
            repository.dao.putTransfer(TransferRecord("completed-1", "save-test", "release-old", "{}", state = "completed", bytes = 9, total = 9))
            StorageReconciliation(repository).reconcile()
            assertEquals("repair_required", repository.dao.install("save-test", "release-1")!!.state)
            val paused = repository.dao.transfer("transfer-1")!!
            assertEquals("paused", paused.state); assertEquals(8388608L, paused.bytes); assertEquals(8388608L, File(task, "archive.zip.partial").length())
            assertEquals(9L, repository.dao.transfer("completed-1")!!.bytes)
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun stalePickerResultCannotBecomeAnotherOperationsImport() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            seed(repository)
            val archive = SaveManager(repository).createExport("save-test")
            // A test input outside the private exchange workspace, like SAF.
            val chosen = File(root, "chosen.zip"); archive.copyTo(chosen)
            repository.saveExchange.begin("save-test", "import", "saves")
            val first = JSONObject(repository.dao.fact("pending-save")!!.value).getString("id")
            repository.saveExchange.claimPicker(first); repository.saveExchange.cancel(first)
            repository.saveExchange.begin("save-test", "import", "saves")
            val second = JSONObject(repository.dao.fact("pending-save")!!.value).getString("id")
            repository.saveExchange.claimPicker(second)
            assertFalse(repository.saveExchange.result("import", Uri.fromFile(chosen), first))
            assertEquals("awaiting-result", JSONObject(repository.dao.fact("pending-save")!!.value).getString("stage"))
            assertTrue(repository.saveExchange.result("import", Uri.fromFile(chosen), second))
            repository.saveExchange.cancel(second)
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun cellularConsentDoesNotResumeManualPauseAndSameTargetReturnsExistingTask() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            val manifest = JSONObject().put("_verified_sha256", "a".repeat(64))
            repository.dao.putTransfer(TransferRecord("same-task", "save-test", "release-1", manifest.toString(), state = "paused", intent = "pause"))
            repository.dao.approveCellular("same-task")
            val row = repository.dao.transfer("same-task")!!; assertEquals("pause", row.intent); assertEquals("paused", row.state); assertTrue(row.cellularApproved)
            val detail = JSONObject().put("game", JSONObject().put("game_id", "save-test").put("release_id", "release-1")).put("manifest_sha256", "a".repeat(64))
            assertEquals("same-task", repository.enqueue(detail, true, false)); assertEquals("paused", repository.dao.transfer("same-task")!!.state)
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun retainedSaveNeedsACompatibleSourceWhenResourcesHaveBeenRemoved() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            seed(repository); repository.dao.gameRelease("save-test", "")
            val manager = SaveManager(repository)
            val manifest = JSONObject().put("save", JSONObject().put("compatibility_group", "test-save-v1").put("compatible_previous_releases", JSONArray()))
            assertTrue(runCatching { manager.requireCompatibleRetainedSave("save-test", manifest) }.isFailure)
            repository.dao.putFact(Fact("save-index:save-test", JSONObject().put("source_release_id", "release-1").put("compatibility_group", "test-save-v1").toString()))
            manager.requireCompatibleRetainedSave("save-test", manifest)
            manifest.getJSONObject("save").put("compatibility_group", "different")
            assertTrue(runCatching { manager.requireCompatibleRetainedSave("save-test", manifest) }.isFailure)
            assertEquals("first-save", File(repository.saveRoot("save-test"), "state.dat").readText())
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun cleanupPlanRejectsChangedScopeAndReturnsMeasuredReceipt() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            val cache = File(repository.context.filesDir, "runtime-cache/save-test").apply { mkdirs() }; val file = File(cache,"cache.dat").apply { writeText("abc") }
            val stale = repository.maintenancePlan("cache", "save-test"); file.appendText("new")
            assertTrue(runCatching { repository.executeMaintenance(stale) }.isFailure); assertTrue(file.exists())
            val receipt = repository.executeMaintenance(repository.maintenancePlan("cache", "save-test"))
            assertEquals("6", receipt.getString("deleted_bytes")); assertEquals("0", receipt.getString("remaining_bytes")); assertTrue(receipt.getBoolean("complete"))
        } finally { repository.database.close(); root.deleteRecursively() }
    }
    @Test fun localSearchMatchesNfkcAliasesAndCaseFold() {
        assertEquals(searchKey("ＦＩＦＴＥＥＮ"), searchKey(" fifteen "))
        assertEquals(searchKey("Straße"), searchKey("STRASSE"))
    }

    @Test fun encryptedFeedbackRetainsExactBodyKeyAndDiagnosticReferenceAcrossRecreation() {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-feedback-${UUID.randomUUID()}").apply { mkdirs() }
        val context = IsolatedContext(base, root)
        try {
            val outbox = FeedbackOutbox(context)
            val body = JSONObject().put("description", "A confirmed synthetic feedback description").put("category", "other").put("diagnostic_upload_id", "diagnostic-fixed")
            val first = outbox.freeze("semantic", body, 1000)
            val recreated = FeedbackOutbox(context).freeze("semantic", JSONObject().put("diagnostic_upload_id", "must-not-replace"), 2000)
            assertEquals(first.getString("key"), recreated.getString("key")); assertEquals(body.toString(), recreated.getJSONObject("body").toString())
            assertTrue(runCatching { outbox.requireRetryWindow(first, 1000 + 23L * 3600000) }.isFailure)
            outbox.newIntent(); assertNotEquals(first.getString("key"), outbox.freeze("semantic", body).getString("key"))
            outbox.completed(first, outbox.scope("https://example.invalid", "save-test"), 1, JSONObject())
            assertNotNull(outbox.pending("semantic")) // An old receipt cannot delete a new submission.
        } finally { base.deleteSharedPreferences(root.name + "-feedback-outbox"); root.deleteRecursively() }
    }

    @Test fun failedImportReselectionUsesFreshIdentityAndIgnoresOldPickerResult() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            seed(repository)
            repository.dao.putFact(Fact("pending-save", JSONObject().put("id", "failed-pick").put("kind", "import")
                .put("game_id", "save-test").put("source", "saves").put("stage", "failed").put("error", "unsupported schema").toString()))
            repository.saveExchange.reselect("failed-pick")
            val fresh = JSONObject(repository.dao.fact("pending-save")!!.value)
            assertNotEquals("failed-pick", fresh.getString("id")); assertEquals("picker", fresh.getString("stage"))
            assertEquals("save-test", fresh.getString("game_id")); assertFalse(fresh.has("error"))
            assertFalse(repository.saveExchange.result("import", null, "failed-pick"))
            assertEquals(fresh.getString("id"), JSONObject(repository.dao.fact("pending-save")!!.value).getString("id"))
            assertEquals("first-save", File(repository.saveRoot("save-test"), "state.dat").readText())
        } finally { repository.database.close(); root.deleteRecursively() }
    }

    @Test fun legacySharedStageIsNotReclaimedWhileAnotherTaskReferencesIt() = runBlocking {
        val base = InstrumentationRegistry.getInstrumentation().targetContext
        val root = File(base.cacheDir, "isolated-save-${UUID.randomUUID()}").apply { mkdirs() }
        val repository = HallRepository(IsolatedContext(base, root))
        try {
            val manifest = JSONObject().put("_verified_sha256", "a".repeat(64))
            repository.dao.putTransfer(TransferRecord("old-task", "save-test", "release-1", manifest.toString(), state = "cancelled", intent = "cancel"))
            repository.dao.putTransfer(TransferRecord("live-task", "save-test", "release-1", manifest.toString(), state = "paused", intent = "pause"))
            val stage = File(repository.releaseRoot("save-test", "release-1").parentFile, ".release-1.staging").apply { mkdirs() }; val file = File(stage, "candidate").apply { writeText("preserve") }
            val journals = File(repository.context.filesDir, "install-journals").apply { mkdirs() }
            for (id in listOf("old-task", "live-task")) File(journals, "$id.json").writeText(JSONObject().put("journal_schema", 1).put("transfer_id", id).put("game_id", "save-test").put("release_id", "release-1").put("manifest", manifest).put("phase", "EXTRACTED").toString())
            assertEquals(0L, org.nsa.hall.transfer.Installation(repository).reclaimFailed("old-task")); assertTrue(file.exists())
            repository.database.close()
            val diagnostic = org.nsa.hall.transfer.RecoveryAccess(repository.context).diagnostic()
            assertEquals("read_only_recovery", diagnostic.getString("mode")); assertFalse(diagnostic.toString().contains("preserve"))
        } finally { repository.database.close(); root.deleteRecursively() }
    }

}
