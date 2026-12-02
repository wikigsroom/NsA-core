package org.nsa.hall.transfer

import java.io.File
import java.nio.file.*
import java.nio.file.attribute.BasicFileAttributes
import java.security.MessageDigest
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.data.HallRepository
import org.nsa.hall.security.sha256

data class TreeMeasure(val bytes: Long, val files: Long, val fingerprint: String)

/** No-follow metadata walk; bounded memory regardless of archive/file count. */
fun measureOwnedTree(root: File): TreeMeasure {
    require(!Files.isSymbolicLink(root.toPath())) { "目录归属异常，已保留文件" }
    if (!root.exists()) return TreeMeasure(0, 0, "absent")
    var bytes = 0L; var files = 0L
    val fingerprint = ByteArray(32)
    Files.walkFileTree(root.toPath(), object : SimpleFileVisitor<Path>() {
        private fun inspect(path: Path, attrs: BasicFileAttributes) {
            require(!attrs.isSymbolicLink && (attrs.isDirectory || attrs.isRegularFile)) { "发现非常规文件，已保留目录" }
            if (attrs.isRegularFile) { bytes = Math.addExact(bytes, attrs.size()); files = Math.addExact(files, 1) }
            val text = root.toPath().relativize(path).toString() + ":${attrs.size()}:${attrs.lastModifiedTime().toMillis()}:${attrs.isDirectory}"
            val hash = MessageDigest.getInstance("SHA-256").digest(text.toByteArray())
            for (i in fingerprint.indices) fingerprint[i] = (fingerprint[i].toInt() xor hash[i].toInt()).toByte()
        }
        override fun preVisitDirectory(dir: Path, attrs: BasicFileAttributes): FileVisitResult { inspect(dir, attrs); return FileVisitResult.CONTINUE }
        override fun visitFile(file: Path, attrs: BasicFileAttributes): FileVisitResult { inspect(file, attrs); return FileVisitResult.CONTINUE }
    })
    return TreeMeasure(bytes, files, sha256(fingerprint))
}

fun requireOwnedChild(root: File, anchor: File) {
    val base = anchor.absoluteFile.toPath().normalize(); val target = root.absoluteFile.toPath().normalize()
    require(target != base && target.startsWith(base)) { "清理范围不属于应用数据" }
    var cursor: Path? = target
    while (cursor != null && cursor.startsWith(base)) {
        require(!Files.isSymbolicLink(cursor)) { "目录包含链接，已保留文件" }
        if (cursor == base) break
        cursor = cursor.parent
    }
}

data class MaintenancePlan(val action: String, val gameId: String, val keepSaves: Boolean, val identity: String,
    val bytes: Long, val files: Long, val latestCommit: String, val targets: List<File>, val labels: List<String>)

class CleanupRecorder(private val repository: HallRepository, private val action: String, private val game: String,
    private val roots: List<File>, private val labels: List<String>) {
    private val before = roots.map { runCatching { measureOwnedTree(it) }.getOrNull() }
    private val protected = mutableSetOf<File>()
    private val notes = JSONArray()
    private var recordedFailure: Throwable? = null
    private var unknownMaterials = false
    fun protect(file: File) { protected += file.absoluteFile }
    fun failed(error: Throwable) { recordedFailure = error }
    fun note(text: String, unknown: Boolean = false) { if (notes.length() < 8) notes.put(text.take(160)); unknownMaterials = unknownMaterials || unknown }
    fun finish(error: Throwable? = null): JSONObject {
        var deleted = 0L; var remaining = 0L; var unknown = unknownMaterials; var incomplete = false
        val entries = JSONArray()
        roots.forEachIndexed { index, root ->
            val after = runCatching { measureOwnedTree(root) }.getOrNull()
            if (after == null) unknown = true else remaining = Math.addExact(remaining, after.bytes)
            if (root.exists() && root.absoluteFile !in protected) incomplete = true
            val removed = if (before[index] != null && after != null) (before[index]!!.bytes - after.bytes).coerceAtLeast(0) else null
            if (removed != null) deleted = Math.addExact(deleted, removed)
            if (index < 64) entries.put(JSONObject().put("label", labels.getOrElse(index) { "临时数据" }.take(80))
                .put("remaining_bytes", after?.bytes?.toString() ?: JSONObject.NULL)
                .put("deleted_bytes", removed?.toString() ?: JSONObject.NULL).put("protected", root.absoluteFile in protected))
        }
        val value = JSONObject().put("cleanup_schema", 1).put("operation", action).put("game_id", game)
            .put("completed_at", System.currentTimeMillis()).put("complete", error == null && recordedFailure == null && !unknown && !incomplete)
            .put("deleted_bytes", deleted.toString()).put("remaining_bytes", if (unknown) JSONObject.NULL else remaining.toString())
            .put("measurement", "file_bytes; filesystem availability is reported separately")
            .put("available_bytes", repository.availableBytes().toString()).put("entries", entries)
            .put("entry_count", roots.size).put("entries_truncated", roots.size > 64)
            .put("notes", notes)
            .put("error_code", if (error == null && recordedFailure == null && !unknown && !incomplete) "" else "IO_WRITE_FAILED")
        atomicJson(File(repository.context.filesDir, "maintenance/cleanup-latest.json"), value)
        repository.cleanupReceipt.value = value
        return value
    }
}
