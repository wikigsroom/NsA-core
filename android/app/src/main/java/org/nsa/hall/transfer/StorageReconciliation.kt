package org.nsa.hall.transfer

import org.json.JSONObject
import org.nsa.hall.data.HallRepository
import org.nsa.hall.data.InstallRecord
import org.nsa.hall.data.objects
import org.nsa.hall.security.*
import java.io.File
import java.io.RandomAccessFile
import java.nio.file.Files
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.ensureActive
import java.security.MessageDigest
import kotlin.coroutines.coroutineContext

/** Runs once behind the same operation lock as extraction and activation. */
class StorageReconciliation(private val repository: HallRepository) {
    suspend fun installationProblem(record: InstallRecord, root: File = repository.releaseRoot(record.gameId, record.releaseId), full: Boolean = false): String? = try {
        val manifest = JSONObject(record.manifest)
        require(root.isDirectory && !Files.isSymbolicLink(root.toPath()))
        require(File(root, ".ready.json").length() in 1..16384)
        val marker = strictObject(File(root, ".ready.json").readBytes())
        require(!Files.isSymbolicLink(File(root, ".ready.json").toPath()))
        require(marker.getString("release_id") == record.releaseId && marker.getString("manifest_sha256") == manifest.getString("_verified_sha256"))
        val indexFile = File(root, ".file-index.json")
        val expected = manifest.getJSONObject("file_index")
        require(indexFile.isFile && !Files.isSymbolicLink(indexFile.toPath()) && indexFile.length() in 1..(64L * 1024 * 1024))
        IndexStore.open(indexFile, "files", File(repository.context.cacheDir, "indexes"), expected, legacyCanonical = true).use { index ->
            index.checkFiles(manifest); require(marker.getInt("file_count") == index.count)
            migrateLegacyPipelineCache(repository, record, root, index.find("vk_pipelines.bin") != null)
            val slotId = manifest.getJSONObject("runtime").getString("runtime_slot_id")
            val slots = repository.trust.registry.getJSONArray("slots").objects()
            val critical = slots.singleOrNull { it.getString("runtime_slot_id") == slotId }?.optJSONArray("critical_startup_paths")?.strings().orEmpty().toSet()
            require(critical.all { index.find(it) != null })
            index.forEach { entry ->
                val file = safeChild(root, entry.path)
                require(file.isFile && !Files.isSymbolicLink(file.toPath()) && file.length() == entry.bytes)
                if (full || entry.role == "configuration" || entry.path in critical) require(sha256Checked(file) == entry.sha256)
            }
            if (full) {
                var count = 0
                root.walkTopDown().onEnter { require(!Files.isSymbolicLink(it.toPath())); true }.forEach { item ->
                    coroutineContext.ensureActive(); require(!Files.isSymbolicLink(item.toPath()))
                    if (item.isFile) {
                        require(++count <= index.count + 2)
                        val relative = item.relativeTo(root).invariantSeparatorsPath
                        require(relative in listOf(".ready.json", ".file-index.json") || index.find(relative) != null)
                    }
                }
                require(count == index.count + 2)
            }
        }
        null
    } catch (error: CancellationException) { throw error }
      catch (_: Exception) { "资源目录、清单或文件记录不完整，请校验并修复" }

    suspend fun reconcile() {
        repository.dao.allInstalls().forEach { record ->
            if (record.state == "ready" && installationProblem(record) != null) repository.dao.putInstall(record.copy(state = "repair_required", healthy = false))
        }
        repository.dao.allTransfers().filter { it.state !in listOf("completed", "cancelled") }.forEach { record ->
            val root = File(repository.transferRoot, safeId(record.id))
            val archive = File(root, "archive.zip.partial")
            val verified = runCatching {
                val manifest = JSONObject(record.manifest)
                val expected = manifest.getJSONObject("chunk_index")
                val index = File(root, "chunk_index.json")
                if (!archive.isFile) return@runCatching 0L
                var offset = 0L
                IndexStore.open(index, "chunks", File(repository.context.cacheDir, "indexes"), expected).use { chunks ->
                    chunks.checkChunks(manifest)
                    RandomAccessFile(archive, "rw").use { input ->
                        chunks.forEachWhile { chunk ->
                            if (input.length() < Math.addExact(offset, chunk.bytes)) false
                            else if (segmentHash(input, offset, chunk.bytes) != chunk.sha256) false
                            else { offset = Math.addExact(offset, chunk.bytes); true }
                        }
                        if (input.length() != offset) { input.setLength(offset); input.fd.sync() }
                    }
                }
                offset.coerceAtMost(record.total)
            }.getOrElse { if (it is CancellationException) throw it; 0L }
            repository.dao.reconcileTransfer(record.id, verified)
        }
    }
}

suspend fun segmentHash(input: RandomAccessFile, offset: Long, count: Long, checkpoint: suspend () -> Unit = {}): String {
    require(offset >= 0 && count in 1..8388608)
    val digest = MessageDigest.getInstance("SHA-256"); val buffer = ByteArray(65536); var remaining = count
    input.seek(offset)
    while (remaining > 0) { coroutineContext.ensureActive(); checkpoint(); val n = input.read(buffer, 0, minOf(buffer.size.toLong(), remaining).toInt()); require(n > 0); digest.update(buffer, 0, n); remaining -= n }
    return digest.digest().joinToString("") { "%02x".format(it) }
}
