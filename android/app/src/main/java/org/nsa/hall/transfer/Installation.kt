package org.nsa.hall.transfer

import android.system.Os
import android.system.OsConstants
import androidx.room.withTransaction
import org.json.JSONObject
import org.nsa.hall.data.*
import org.nsa.hall.security.*
import java.io.File
import java.io.RandomAccessFile
import java.nio.file.Files
import java.util.zip.ZipFile
import java.security.MessageDigest
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.sync.withLock

fun atomicJson(file: File, json: JSONObject) {
    durableMkdirs(file.parentFile!!, ::syncDirectory)
    val temporary = File(file.parentFile, file.name + ".new")
    temporary.outputStream().use { it.write(json.toString().toByteArray()); it.fd.sync() }
    Os.rename(temporary.absolutePath, file.absolutePath)
    syncDirectory(file.parentFile!!)
}
fun syncDirectory(directory: File) {
    require(directory.isDirectory && !Files.isSymbolicLink(directory.toPath()))
    val fd = Os.open(directory.absolutePath, OsConstants.O_RDONLY or OsConstants.O_NOFOLLOW, 0)
    try { require(OsConstants.S_ISDIR(Os.fstat(fd).st_mode)); Os.fsync(fd) } finally { Os.close(fd) }
}

/** Never traverses an external tree; the transfer lifetime owner has closed its writers. */
fun removeOwnedTree(file: File) {
    deletePrivateTree(file)
    syncDirectory(file.parentFile!!)
}

class Installation(private val repository: HallRepository) {
    private val journals = File(repository.context.filesDir, "install-journals").also { durableMkdirs(it, ::syncDirectory) }
    private fun journalFile(id: String) = File(journals, safeId(id) + ".json")
    private suspend fun restorePrevious(id: String) {
        val current = journalFile(id)
        val previous = File(journals, safeId(id) + ".previous")
        if (current.exists() || !previous.exists()) return
        val recovered = strictObject(previous.readBytes())
        validateJournal(recovered, id)
        // Copy atomically: every interruption retains a discoverable owner.
        atomicJson(current, recovered)
    }
    private suspend fun validateJournal(journal: JSONObject, id: String) {
        require(journal.getString("transfer_id") == id)
        require(journal.getString("phase") in listOf("CREATED", "EXTRACTED", "VERIFIED", "DIRECTORY_PUBLISHED", "DB_ACTIVATED", "CLEANED"))
        val row = repository.dao.transfer(id) ?: error("缺少资源任务，已保留恢复记录")
        require(journal.getString("game_id") == row.gameId && journal.getString("release_id") == row.releaseId)
        require(journal.getJSONObject("manifest").getString("_verified_sha256") == JSONObject(row.manifest).getString("_verified_sha256"))
        paths(journal)
    }
    private fun paths(journal: JSONObject): Triple<File, File, File> {
        val target = repository.releaseRoot(journal.getString("game_id"), journal.getString("release_id"))
        val release = safeId(journal.getString("release_id")); val id = safeId(journal.getString("transfer_id"))
        val suffix = sha256(id.toByteArray()).take(16)
        val stageName = if (journal.optInt("journal_schema") == 2) ".$release.staging-$suffix" else ".$release.staging"
        val oldName = if (journal.optInt("journal_schema") == 2) ".$release.replaced-$suffix" else ".$release.replaced"
        return Triple(target, File(target.parentFile, stageName), File(target.parentFile, oldName))
    }
    private suspend fun referencedElsewhere(candidate: File, journal: JSONObject): Boolean {
        if (journal.optInt("journal_schema", 1) != 1) return false
        val own = journal.getString("transfer_id")
        for (file in journals.listFiles().orEmpty().filter { it.extension in listOf("json", "previous") }) {
            if (file.nameWithoutExtension == own) continue
            val other = runCatching {
                require(file.length() in 1..(2L * 1024 * 1024))
                strictObject(file.readBytes()).also { validateJournal(it, safeId(it.getString("transfer_id"))) }
            }.getOrNull() ?: return true
            if (other.optBoolean("abandoned") || other.optString("phase") == "CLEANED") continue
            val id = other.getString("transfer_id"); val row = repository.dao.transfer(id)
            if (row != null && (row.intent == "cancel" || row.state in listOf("completed", "cancelled"))) continue
            val (_, stage, old) = paths(other)
            if (candidate.absoluteFile == stage.absoluteFile || candidate.absoluteFile == old.absoluteFile) return true
        }
        return false
    }
    private suspend fun valid(root: File, journal: JSONObject) = StorageReconciliation(repository).installationProblem(
        InstallRecord(journal.getString("game_id"), journal.getString("release_id"), journal.getJSONObject("manifest").toString()), root, true) == null
    private fun cleanupDownload(id: String) = removeOwnedTree(File(repository.transferRoot, safeId(id)))
    private suspend fun warning(id: String, error: String) {
        repository.dao.putFact(Fact("install-recovery:$id", error))
        repository.dao.transferNotice(id, error)
        refreshWarning()
    }
    private suspend fun clearWarning(id: String) { repository.dao.deleteFact("install-recovery:$id"); refreshWarning() }
    private suspend fun refreshWarning() {
        val count = repository.dao.installRecoveryFacts().size
        repository.recoveryWarning.value = if (count == 0) "" else "$count 项资源操作待恢复或清理；其他完整游戏仍可使用，请到下载中心重试。"
    }
    private fun committer(file: File, journal: JSONObject): InstallCommit {
        val (target, staging, replaced) = paths(journal)
        return InstallCommit(file, journal, target, staging, replaced, ::syncDirectory,
            { from, to -> Os.rename(from.absolutePath, to.absolutePath) }, ::atomicJson,
            { valid(it, journal) },
            { activate(journal.getString("game_id"), journal.getString("release_id"), journal.getJSONObject("manifest")) },
            { repository.dao.completeTransfer(journal.getString("transfer_id")) },
            {
                cleanupDownload(journal.getString("transfer_id"))
                val previous = File(journals, safeId(journal.getString("transfer_id")) + ".previous")
                if (previous.exists()) { require(previous.delete()); syncDirectory(journals) }
            }, admit = { admitCommit(journal.getJSONObject("manifest")) })
    }
    private fun admitCommit(manifest: JSONObject) {
        val fileIndex = checkedBytes(manifest.getJSONObject("file_index").getString("bytes"))
        val chunkIndex = checkedBytes(manifest.getJSONObject("chunk_index").getString("bytes"))
        val remaining = repository.additionalBytes(manifest, checkedBytes(manifest.getJSONObject("archive").getString("bytes")),
            checkedBytes(manifest.getString("unpacked_bytes")), fileIndex, chunkIndex, fileIndex)
        if (repository.availableBytes() < remaining) throw TransferProtocolException("提交所需的剩余空间与安全余量不足；已校验候选保留，可清理缓存后重试", permanent = false, code = "STORAGE_INSUFFICIENT")
    }
    suspend fun candidateAllocation(record: TransferRecord): Pair<Long, Long> = runCatching {
        val file = journalFile(record.id)
        if (!file.isFile) return@runCatching 0L to 0L
        require(file.length() in 1..(2L * 1024 * 1024))
        val journal = strictObject(file.readBytes()); validateJournal(journal, record.id)
        require(journal.getJSONObject("manifest").getString("_verified_sha256") == JSONObject(record.manifest).getString("_verified_sha256"))
        require(journal.getString("phase") in listOf("VERIFIED", "DIRECTORY_PUBLISHED") && !journal.optBoolean("abandoned"))
        val (target, stage, _) = paths(journal)
        val root = if (stage.isDirectory) stage else target
        require(!Files.isSymbolicLink(root.toPath()) && root.isDirectory)
        val marker = File(root, ".ready.json"); require(marker.length() in 1..16384)
        val ready = strictObject(marker.readBytes())
        require(ready.getString("manifest_sha256") == JSONObject(record.manifest).getString("_verified_sha256"))
        checkedBytes(JSONObject(record.manifest).getString("unpacked_bytes")) to checkedBytes(JSONObject(record.manifest).getJSONObject("file_index").getString("bytes"))
    }.getOrDefault(0L to 0L)
    private suspend fun prepareActivation(file: File, journal: JSONObject) {
        val gameId = journal.getString("game_id"); val releaseId = journal.getString("release_id")
        SaveManager(repository).recoverUnderOperationLock(gameId)
        SaveManager(repository).requireCompatibleRetainedSave(gameId, journal.getJSONObject("manifest"))
        val current = repository.dao.game(gameId) ?: error("游戏资料不存在")
        if (current.activeRelease.isEmpty() || current.activeRelease == releaseId || !repository.saveRoot(gameId).walkTopDown().any { it.isFile }) return
        val old = repository.dao.install(gameId, current.activeRelease) ?: error("旧版本记录不完整")
        val oldSave = JSONObject(old.manifest).getJSONObject("save"); val newSave = journal.getJSONObject("manifest").getJSONObject("save")
        require(oldSave.getString("compatibility_group") == newSave.getString("compatibility_group") || current.activeRelease in newSave.getJSONArray("compatible_previous_releases").strings()) { "更新未声明存档兼容，请保留原版本" }
        val saves = SaveManager(repository)
        val snapshot = saves.snapshotIdentityUnderOperationLock(gameId)
        if (journal.optString("save_backup_for") != current.activeRelease || journal.optString("save_backup_fingerprint") != snapshot) {
            saves.backupUnderOperationLock(gameId, "before-upgrade")
            atomicJson(file, journal.put("save_backup_for", current.activeRelease)
                .put("save_backup_fingerprint", saves.snapshotIdentityUnderOperationLock(gameId)))
        }
    }
    private suspend fun finish(file: File, journal: JSONObject, allowActivation: Boolean, recordFailure: Boolean = true): Boolean = try {
        if (journal.getString("phase") in listOf("VERIFIED", "DIRECTORY_PUBLISHED")) {
            repository.dao.install(journal.getString("game_id"), journal.getString("release_id"))?.let { old ->
                require(JSONObject(old.manifest).getString("_verified_sha256") == journal.getJSONObject("manifest").getString("_verified_sha256")) { "同版本资源身份不一致，已保留旧版" }
            }
        }
        if (allowActivation && journal.getString("phase") in listOf("VERIFIED", "DIRECTORY_PUBLISHED")) {
            admitCommit(journal.getJSONObject("manifest")); prepareActivation(file, journal)
        }
        val completed = committer(file, journal).recover(allowActivation)
        if (completed) clearWarning(journal.getString("transfer_id"))
        completed
    } catch (error: CancellationException) { throw error }
    catch (error: Exception) {
        val id = journal.getString("transfer_id")
        val message = if (journal.getString("phase") in listOf("DB_ACTIVATED", "CLEANED")) "已安装；临时文件待清理，请重试" else error.message ?: "此游戏资源待恢复，请重试"
        warning(id, message)
        if (error is TransferProtocolException && error.code == "STORAGE_INSUFFICIENT") throw error
        if (recordFailure && journal.getString("phase") !in listOf("DB_ACTIVATED", "CLEANED"))
            repository.dao.transferFailure(id, message, true, code = "INSTALL_COMMIT_FAILED", phase = "installing")
        false
    }

    /** Extraction and publication are called under operationLock and TransferLease. */
    suspend fun install(record: TransferRecord, archive: File, index: IndexStore, checkpoint: suspend () -> Unit) {
        checkpoint()
        val manifest = JSONObject(record.manifest)
        repository.dao.install(record.gameId, record.releaseId)?.let { old ->
            require(JSONObject(old.manifest).getString("_verified_sha256") == manifest.getString("_verified_sha256")) { "禁止覆盖同版本的不同资源" }
        }
        restorePrevious(record.id)
        val file = journalFile(record.id)
        var previous: JSONObject? = null
        if (file.exists()) {
            previous = runCatching { strictObject(file.readBytes()).also { validateJournal(it, record.id) } }.getOrNull()
            if (previous != null && !previous.optBoolean("abandoned") && finish(file, previous, true, false)) return
            if (previous?.getString("phase") in listOf("DB_ACTIVATED", "CLEANED")) {
                if (repository.dao.transfer(record.id)?.state == "completed") return
                throw TransferProtocolException("已安装；提交记录或清理仍待恢复，请重试", code = "INSTALL_COMMIT_FAILED")
            }
            // An explicit retry may replace its own unfinished draft, retaining
            // the previous recovery record and all target/replaced directories.
            val history = File(journals, safeId(record.id) + ".previous")
            val historyNew = File(journals, history.name + ".new")
            historyNew.outputStream().use { output -> file.inputStream().use { it.copyTo(output, 65536) }; output.fd.sync() }
            Os.rename(historyNew.absolutePath, history.absolutePath); syncDirectory(journals)
        }
        val current = repository.dao.game(record.gameId)
        val journal = JSONObject().put("journal_schema", if (previous != null) previous.optInt("journal_schema", 1) else 2).put("game_id", record.gameId).put("release_id", record.releaseId)
            .put("transfer_id", record.id).put("manifest", manifest).put("phase", "CREATED")
            .put("previous_active_release_id", previous?.optString("previous_active_release_id")?.takeIf { it.isNotEmpty() } ?: current?.activeRelease.orEmpty())
        val (target, staging, _) = paths(journal)
        durableMkdirs(target.parentFile!!, ::syncDirectory)
        syncAncestors(target.parentFile!!, repository.context.filesDir, ::syncDirectory)
        atomicJson(file, journal)
        require(!referencedElsewhere(staging, journal)) { "历史暂存仍被其他任务引用，已保留，请先处理原任务" }
        if (staging.exists()) removeOwnedTree(staging)
        durableMkdirs(staging, ::syncDirectory)
        require(repository.dao.transferProgress(record.id, "installing", record.total, generation = record.commandGeneration) == 1) { "下载意图已改变" }
        rejectLinksAndSpecialEntries(archive)
        index.checkFiles(manifest)
        var total = 0L
        ZipFile(archive).use { zip ->
            require(zip.size() == index.count); val iterator = zip.entries()
            while (iterator.hasMoreElements()) {
                checkpoint()
                val entry = iterator.nextElement(); val expected = index.find(entry.name) ?: error("发现未登记的文件")
                index.markSeen(entry.name); require(!entry.isDirectory && entry.method in listOf(0, 8))
                val bytes = expected.bytes; require(bytes == entry.size)
                require(repository.availableBytes() >= repository.additionalBytes(manifest, record.total, total, checkedBytes(manifest.getJSONObject("file_index").getString("bytes")), checkedBytes(manifest.getJSONObject("chunk_index").getString("bytes")))) { "安装空间不足" }
                val outputFile = safeChild(staging, entry.name); outputFile.parentFile!!.mkdirs()
                var count = 0L; val digest = MessageDigest.getInstance("SHA-256")
                zip.getInputStream(entry).use { input -> outputFile.outputStream().use { output ->
                    val buffer = ByteArray(1024 * 1024)
                    while (true) {
                        checkpoint()
                        val n = input.read(buffer); if (n < 0) break
                        count = Math.addExact(count, n.toLong()); require(count <= bytes)
                        require(Math.addExact(total, count) <= checkedBytes(manifest.getString("unpacked_bytes")))
                        digest.update(buffer, 0, n); output.write(buffer, 0, n)
                    }
                    output.fd.sync()
                } }
                require(count == bytes && digest.digest().joinToString("") { "%02x".format(it) } == expected.sha256) { "展开文件校验失败" }
                total = Math.addExact(total, count)
            }
            require(index.completeSeen())
        }
        require(total == checkedBytes(manifest.getString("unpacked_bytes")) && total == index.total)
        atomicJson(file, journal.put("phase", "EXTRACTED"))
        val rawIndex = File(File(repository.transferRoot, safeId(record.id)), "file_index.json")
        val expectedIndex = manifest.getJSONObject("file_index")
        require(rawIndex.length() == checkedBytes(expectedIndex.getString("bytes")) && sha256Checked(rawIndex, checkpoint) == expectedIndex.getString("sha256"))
        rawIndex.inputStream().use { input -> File(staging, ".file-index.json").outputStream().use { output -> input.copyTo(output); output.fd.sync() } }
        atomicJson(File(staging, ".ready.json"), JSONObject().put("release_id", record.releaseId).put("manifest_sha256", manifest.getString("_verified_sha256")).put("file_count", index.count))
        syncDirectoryTree(staging, ::syncDirectory)
        syncAncestors(staging.parentFile!!, repository.context.filesDir, ::syncDirectory)
        prepareActivation(file, journal)
        atomicJson(file, journal.put("phase", "VERIFIED"))
        checkpoint()
        repository.dao.install(record.gameId, record.releaseId)?.let { old ->
            require(JSONObject(old.manifest).getString("_verified_sha256") == manifest.getString("_verified_sha256")) { "禁止覆盖同版本的不同资源" }
        }
        if (!finish(file, journal, true) && repository.dao.transfer(record.id)?.state != "completed")
            throw TransferProtocolException("安装提交未完成，原有资源与存档已保留，请重试", code = "INSTALL_COMMIT_FAILED")
    }
    private suspend fun activate(gameId: String, releaseId: String, manifest: JSONObject) {
        require(StorageReconciliation(repository).installationProblem(InstallRecord(gameId, releaseId, manifest.toString())) == null)
        repository.database.withTransaction {
            val existing = repository.dao.install(gameId, releaseId)
            if (existing != null) require(JSONObject(existing.manifest).getString("_verified_sha256") == manifest.getString("_verified_sha256"))
            repository.dao.putInstall(existing?.copy(state = "ready", manifest = manifest.toString()) ?: InstallRecord(gameId, releaseId, manifest.toString()))
            val game = repository.dao.game(gameId) ?: error("游戏资料不存在")
            repository.dao.putGame(game.copy(activeRelease = releaseId))
        }
    }
    suspend fun recover() {
        journals.listFiles { it.extension == "previous" }?.sortedBy { it.name }?.forEach { previous ->
            try { restorePrevious(safeId(previous.nameWithoutExtension)) }
            catch (error: CancellationException) { throw error }
            catch (_: Exception) { warning(previous.nameWithoutExtension, "历史资源恢复记录待处理；原文件仍保留") }
        }
        journals.listFiles { file -> file.extension == "json" }?.sortedBy { it.name }?.forEach { file ->
            try {
                val journal = strictObject(file.readBytes())
                val id = safeId(journal.getString("transfer_id")); require(file.nameWithoutExtension == id)
                validateJournal(journal, id)
                val row = repository.dao.transfer(id)
                if (journal.optBoolean("abandoned")) { cancel(id); return@forEach }
                if (row?.intent == "cancel") { cancel(id); return@forEach }
                if (row?.intent == "pause" && journal.getString("phase") in listOf("CREATED", "EXTRACTED", "VERIFIED")) return@forEach
                if (row?.state == "failed" && journal.getString("phase") !in listOf("DB_ACTIVATED", "CLEANED")) { reclaimDraft(file, journal); return@forEach }
                val allowed = row?.ownerGameId == row?.gameId && row != null || repository.dao.game(journal.getString("game_id"))?.activeRelease == journal.getString("release_id")
                finish(file, journal, allowed)
            } catch (error: CancellationException) { throw error }
            catch (_: Exception) { warning(runCatching { safeId(file.nameWithoutExtension) }.getOrElse { "invalid-" + sha256(file.name.toByteArray()).take(16) }, "此资源恢复记录待处理；其他完整游戏可继续使用") }
        }
        // Backfill cleanup lost by the legacy completed/cancelled paths.
        val journalIds = journals.listFiles { f -> f.extension in listOf("json", "invalid", "previous") }.orEmpty().map { it.nameWithoutExtension }.toSet()
        repository.dao.allTransfers().filter { it.state in listOf("completed", "cancelled") && it.id !in journalIds }.forEach { row ->
            try { cleanupDownload(row.id); clearWarning(row.id); if (row.error.contains("待清理")) repository.dao.transferNotice(row.id, "") }
            catch (_: Exception) { warning(row.id, "临时文件待清理，请重试") }
        }
        refreshWarning()
    }
    private suspend fun reclaimDraft(file: File, journal: JSONObject): Long {
        if (journal.getString("phase") !in listOf("CREATED", "EXTRACTED")) return 0
        val (_, staging, _) = paths(journal)
        if (referencedElsewhere(staging, journal)) return 0
        var bytes = 0L
        if (staging.exists()) {
            staging.walkTopDown().onEnter { require(!Files.isSymbolicLink(it.toPath())); true }.filter { it.isFile }.forEach { bytes = Math.addExact(bytes, it.length()) }
            removeOwnedTree(staging)
        }
        atomicJson(file, journal.put("draft_reclaimed", true))
        repository.dao.putFact(Fact("install-cleanup:${journal.getString("transfer_id")}", JSONObject().put("reclaimed_bytes", bytes.toString()).put("at", System.currentTimeMillis()).toString()))
        return bytes
    }
    suspend fun reclaimFailed(id: String): Long = repository.operationLock.withLock {
        repository.requireIdle()
        val file = journalFile(id)
        if (!file.isFile) return@withLock 0L
        val journal = strictObject(file.readBytes()); validateJournal(journal, id)
        reclaimDraft(file, journal)
    }
    private suspend fun abandon(file: File, journal: JSONObject, receipt: CleanupRecorder? = null) {
        val (target, staging, replaced) = paths(journal)
        atomicJson(file, journal.put("abandoned", true))
        cleanupDownload(journal.getString("transfer_id"))
        if (referencedElsewhere(staging, journal)) receipt?.protect(staging) else if (staging.exists()) removeOwnedTree(staging)
        // A sole old copy is kept until a verified target exists, even after cancel.
        if (replaced.exists()) {
            receipt?.protect(replaced)
            require(!referencedElsewhere(replaced, journal)) { "旧资源仍被其他恢复记录引用，已保留" }
            require(valid(target, journal)) { "旧资源副本仍保留，等待修复后清理" }
            removeOwnedTree(replaced)
        }
        // Retire history first: a crash leaves the durable abandoned current
        // journal, never a recoverable copy of a cancelled attempt.
        val history = File(journals, safeId(journal.getString("transfer_id")) + ".previous")
        if (history.exists()) {
            val old = strictObject(history.readBytes()); validateJournal(old, journal.getString("transfer_id"))
            require(old.getString("game_id") == journal.getString("game_id") && old.getString("release_id") == journal.getString("release_id"))
            require(history.delete()); syncDirectory(journals)
        }
        require(file.delete()); syncDirectory(journals)
        clearWarning(journal.getString("transfer_id"))
    }
    suspend fun cancel(id: String) {
        restorePrevious(id)
        val roots = mutableListOf(File(repository.transferRoot, safeId(id)))
        val labels = mutableListOf("下载临时文件")
        val file = journalFile(id)
        runCatching {
            require(file.length() in 1..(2L * 1024 * 1024))
            val journal = strictObject(file.readBytes()); validateJournal(journal, id)
            val (_, stage, old) = paths(journal); roots += stage; roots += old
            labels += "游戏暂存候选"; labels += "受保护的旧资源替换副本"
        }
        val receipt = CleanupRecorder(repository, "cancel-download", repository.dao.transfer(id)?.gameId.orEmpty(), roots, labels)
        var failure: Throwable? = null
        try { cancelOwned(id, receipt) } catch (error: Throwable) { failure = error; throw error } finally { receipt.finish(failure) }
    }
    private suspend fun cancelOwned(id: String, receipt: CleanupRecorder) {
        val file = journalFile(id)
        if (file.exists()) {
            val journal = runCatching { strictObject(file.readBytes()).also { validateJournal(it, id) } }.getOrNull()
            if (journal == null) {
                receipt.note("无法确认的历史恢复材料仍保留，未计为已释放空间", unknown = true)
                // Unknown old directories may be the only surviving copy. Keep
                // the damaged record, clean only this known transfer workspace.
                cleanupDownload(id)
                Os.rename(file.absolutePath, File(journals, safeId(id) + ".invalid").absolutePath); syncDirectory(journals)
                warning(id, "已取消；损坏的恢复记录与可能的旧资源副本仍保留，可重新下载修复")
                repository.dao.acknowledgeCancellation(id)
                return
            }
            val (target, staging, _) = paths(journal)
            val phase = journal.getString("phase")
            val row = repository.dao.transfer(id)
            val ownsPublication = row?.ownerGameId == row?.gameId && row != null || repository.dao.game(journal.getString("game_id"))?.activeRelease == journal.getString("release_id")
            if (ownsPublication && !journal.optBoolean("abandoned") && (phase in listOf("DIRECTORY_PUBLISHED", "DB_ACTIVATED", "CLEANED") || phase == "VERIFIED" && !staging.exists() && valid(target, journal))) {
                if (finish(file, journal, true) || repository.dao.transfer(id)?.state == "completed") return
            }
            try { abandon(file, journal, receipt) }
            catch (error: Exception) {
                receipt.failed(error)
                // Mark abandonment durably before releasing this game's ownership.
                atomicJson(file, journal.put("abandoned", true))
                warning(id, error.message ?: "取消后的临时文件待清理")
                if (File(repository.transferRoot, safeId(id)).exists() || staging.exists()) return
            }
        } else cleanupDownload(id)
        repository.dao.acknowledgeCancellation(id)
    }
    fun hasPending(game: String): Boolean = journals.listFiles { f -> f.extension in listOf("json", "previous") }.orEmpty().any { file ->
        runCatching { strictObject(file.readBytes()).getString("game_id") == game }.getOrDefault(true)
    }
    suspend fun repair(gameId: String): List<String> = repository.operationLock.withLock {
        repository.requireIdle(gameId)
        val game = repository.dao.game(gameId) ?: error("游戏不存在")
        val install = repository.dao.install(gameId, game.activeRelease) ?: error("安装记录缺失")
        val root = repository.releaseRoot(gameId, game.activeRelease)
        val problem = StorageReconciliation(repository).installationProblem(install)
        if (problem != null) { repository.dao.putInstall(install.copy(state = "repair_required", healthy = false)); return@withLock listOf(problem) }
        val bad = mutableListOf<String>()
        IndexStore.open(File(root, ".file-index.json"), "files", File(repository.context.cacheDir, "indexes"), JSONObject(install.manifest).getJSONObject("file_index"), legacyCanonical = true).use { index ->
            index.forEach { entry -> val path = safeChild(root, entry.path); if (!path.isFile || path.length() != entry.bytes || sha256Checked(path) != entry.sha256) bad += entry.path }
        }
        repository.dao.putInstall(install.copy(state = if (bad.isEmpty()) "ready" else "repair_required", healthy = install.healthy && bad.isEmpty()))
        bad
    }
}
