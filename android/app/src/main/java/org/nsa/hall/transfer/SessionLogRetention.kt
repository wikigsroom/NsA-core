package org.nsa.hall.transfer

import java.io.File
import java.nio.file.Files

data class LogCollectionResult(val completedAt: Long, val deletedFiles: Int, val deletedBytes: Long,
    val remainingBytes: Long, val expiredFiles: Int, val failedFiles: Int, val maximumBytes: Long) {
    val budgetSatisfied get() = remainingBytes <= maximumBytes
    val complete get() = budgetSatisfied && expiredFiles == 0 && failedFiles == 0
}

/** No session paths or log contents enter the collection receipt. */
fun collectSessionLogs(root: File, maximum: Long, now: Long = System.currentTimeMillis(),
    delete: (File) -> Boolean = { it.delete() }): LogCollectionResult {
    require(maximum >= 0 && !Files.isSymbolicLink(root.toPath()))
    val files = root.listFiles().orEmpty().filter { it.isDirectory && !Files.isSymbolicLink(it.toPath()) }
        .flatMap { session -> File(session, "logs").let { logs ->
            require(!Files.isSymbolicLink(logs.toPath()))
            logs.listFiles().orEmpty().filter { it.isFile && !Files.isSymbolicLink(it.toPath()) }
        } }.sortedWith(compareBy<File> { it.lastModified() }.thenBy { it.name })
    var total = files.fold(0L) { sum, file -> Math.addExact(sum, file.length()) }
    var removed = 0L; var deleted = 0; var failed = 0
    val oldest = now - 7L * 86400000
    for (file in files) if (file.lastModified() < oldest || total > maximum) {
        val size = file.length()
        if (runCatching { delete(file) }.getOrDefault(false) && !file.exists()) {
            total -= size; removed = Math.addExact(removed, size); deleted++
        } else failed++
    }
    val residual = files.filter { it.isFile }
    return LogCollectionResult(now, deleted, removed, residual.fold(0L) { sum, file -> Math.addExact(sum, file.length()) },
        residual.count { it.lastModified() < oldest }, failed, maximum)
}
