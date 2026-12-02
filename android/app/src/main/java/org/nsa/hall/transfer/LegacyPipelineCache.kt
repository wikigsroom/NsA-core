package org.nsa.hall.transfer

import org.nsa.hall.data.HallRepository
import org.nsa.hall.data.InstallRecord
import org.nsa.hall.runtime.RuntimeLease
import org.json.JSONObject
import java.io.DataInputStream
import java.io.File
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.util.UUID

/** Called under the operation lock with an already authenticated file index.
 * A signed resource with the same name is never treated as generated cache. */
fun migrateLegacyPipelineCache(repository: HallRepository, record: InstallRecord, root: File, signed: Boolean) {
    if (RuntimeLease.held(repository.context.filesDir)) return
    migrateLegacyPipelineCacheFile(root, repository.context.filesDir, signed) { repository.cacheRoot(record.gameId, JSONObject(record.manifest)) }
}
internal fun migrateLegacyPipelineCacheFile(root: File, anchor: File, signed: Boolean, sync: (File) -> Unit = ::syncDirectory, cacheRoot: () -> File) {
    val source = File(root, "vk_pipelines.bin")
    if (signed || !source.exists()) return
    requireOwnedChild(source, anchor)
    if (!source.isFile || source.length() !in 8..64L * 1024 * 1024) return
    val identified = DataInputStream(source.inputStream()).use { input ->
        val magic = Integer.reverseBytes(input.readInt()); val stride = Integer.reverseBytes(input.readInt())
        magic == 0x31455050 && stride in 1..8192
    }
    if (!identified) return
    val cache = cacheRoot()
    requireOwnedChild(cache, anchor)
    require(cache.isDirectory)
    val primary = File(cache, "vk_pipelines.bin")
    val target = if (!primary.exists()) primary else File(cache, "legacy-${UUID.randomUUID()}.bin")
    Files.move(source.toPath(), target.toPath(), StandardCopyOption.ATOMIC_MOVE)
    sync(cache); sync(root)
}
