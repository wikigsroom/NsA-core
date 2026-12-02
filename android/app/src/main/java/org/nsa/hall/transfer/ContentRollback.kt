package org.nsa.hall.transfer

import androidx.room.withTransaction
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.withLock
import org.json.JSONObject
import org.nsa.hall.data.*
import org.nsa.hall.security.*
import java.io.File
import java.nio.file.Files
import java.util.UUID

data class RollbackBackup(val name: String, val metadataSha256: String, val createdAt: String, val bytes: Long, val archiveBytes: Long, val modified: Long)
data class RollbackOption(val releaseId: String, val version: String, val manifestSha256: String,
    val fromRelease: String, val useCurrentSave: Boolean, val backups: List<RollbackBackup>)

/** Explicit S26 recovery selection; every choice is checked again at confirmation. */
class ContentRollback(private val repository: HallRepository) {
    private fun directory(game: String) = File(repository.context.filesDir, "players/local/backups/${safeId(game)}")
    private suspend fun checkIdle(game: String) {
        repository.requireIdle()
        require(repository.dao.activeTransfer(game) == null && !Installation(repository).hasPending(game)) { "请先完成下载任务与资源清理" }
        require(repository.dao.fact("pending-save")?.value?.let(::JSONObject)?.optString("game_id") != game) { "请先完成存档操作" }
        SaveManager(repository).recoverUnderOperationLock(game)
    }
    private data class Preview(val active: String, val group: String?, val hasSave: Boolean, val targets: List<InstallRecord>, val files: List<File>)
    suspend fun options(game: String): List<RollbackOption> = withContext(Dispatchers.IO) {
        val health = ContentHealth(repository); val saves = SaveManager(repository)
        val preview = repository.operationLock.withLock {
            checkIdle(game)
            val current = repository.dao.game(game) ?: error("游戏不存在")
            val active = repository.dao.install(game, current.activeRelease) ?: error("安装记录缺失")
            val group = repository.dao.fact("save-index:$game")?.value?.let(::JSONObject)?.optString("compatibility_group")
                ?: JSONObject(active.manifest).getJSONObject("save").getString("compatibility_group")
            val root = directory(game); require(!Files.isSymbolicLink(root.toPath()))
            val files = root.listFiles().orEmpty().filter { it.isFile && it.name.endsWith(".nsa-save.zip") && !Files.isSymbolicLink(it.toPath()) }.sortedByDescending { it.lastModified() }.take(200)
            Preview(current.activeRelease, group, measureOwnedTree(repository.saveRoot(game)).files > 0,
                health.olderInstallations(game).filter { health.healthy(it) }, files)
        }
        // Inspect each bounded header once, outside the global operation lock.
        // These are candidates; restore retains full resource/backup validation.
        val headers = preview.files.mapNotNull { file ->
            try { file to saves.previewBackup(game, file) } catch (error: CancellationException) { throw error } catch (_: Exception) { null }
        }
        preview.targets.mapNotNull { target ->
            try {
                val manifest = JSONObject(target.manifest)
                if (target.releaseId in repository.blockedVersions.value) return@mapNotNull null
                repository.trust.slot(manifest, verifyFile = false)
                val group = manifest.getJSONObject("save").getString("compatibility_group")
                val backups = headers.filter { (_, metadata) -> metadata.getString("source_release_id") == target.releaseId && metadata.getString("compatibility_group") == group }
                    .map { (file, metadata) -> RollbackBackup(file.name, metadata.getString("metadata_sha256"), metadata.getString("created_at"), checkedBytes(metadata.getString("total_bytes")), file.length(), file.lastModified()) }
                RollbackOption(target.releaseId, manifest.getString("game_version"), manifest.getString("_verified_sha256"), preview.active, !preview.hasSave || preview.group == group, backups)
            } catch (error: CancellationException) { throw error } catch (_: Exception) { null }
        }
    }
    suspend fun restore(game: String, option: RollbackOption, backup: RollbackBackup? = null) = repository.operationLock.withLock {
        checkIdle(game)
        val current = repository.dao.game(game) ?: error("游戏不存在")
        require(current.activeRelease == option.fromRelease) { "当前版本已变化，请重新选择回退方案" }
        val health = ContentHealth(repository)
        val target = health.olderInstallations(game).singleOrNull { it.releaseId == option.releaseId } ?: error("目标不再是较早安装的版本")
        require(health.healthy(target) && JSONObject(target.manifest).getString("_verified_sha256") == option.manifestSha256)
        repository.validateInstalledUnderOperationLock(target, full = true)
        val saves = SaveManager(repository)
        if (backup != null) {
            require(backup.name == File(backup.name).name && backup.name.endsWith(".nsa-save.zip"))
            val root = directory(game); val file = File(root, backup.name)
            require(!Files.isSymbolicLink(root.toPath()) && !Files.isSymbolicLink(file.toPath()) && file.canonicalFile.parentFile == root.canonicalFile && file.length() == backup.archiveBytes && file.lastModified() == backup.modified && saves.previewBackup(game, file, cached = false).getString("metadata_sha256") == backup.metadataSha256)
            val metadata = saves.inspect(game, file, JSONObject(target.manifest))
            require(metadata.getString("source_release_id") == target.releaseId)
            saves.importUnderOperationLock(game, file, UUID.randomUUID().toString(), target)
        } else {
            val hasSave = repository.saveRoot(game).walkTopDown().any { it.isFile }
            val group = repository.dao.fact("save-index:$game")?.value?.let(::JSONObject)?.optString("compatibility_group")
                ?: repository.dao.install(game, current.activeRelease)?.manifest?.let(::JSONObject)?.getJSONObject("save")?.getString("compatibility_group")
            require(!hasSave || group == JSONObject(target.manifest).getJSONObject("save").getString("compatibility_group")) { "当前进度不兼容，请明确选择匹配备份；当前进度仍保留" }
            if (hasSave) saves.backupUnderOperationLock(game, "before-rollback")
            repository.database.withTransaction {
                if (!hasSave) repository.dao.deleteFact("save-index:$game")
                repository.dao.gameRelease(game, target.releaseId)
            }
        }
        repository.dao.putFact(Fact("rollback:$game", JSONObject().put("from_release_id", current.activeRelease)
            .put("to_release_id", target.releaseId).put("backup_restored", backup != null).put("at", java.time.Instant.now().toString()).toString()))
    }
}
