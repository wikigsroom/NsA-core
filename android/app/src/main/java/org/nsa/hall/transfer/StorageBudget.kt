package org.nsa.hall.transfer

/** Remaining peak allocation, including both indexes and the final index copy. */
fun remainingStorageBudget(archive: Long, expanded: Long, working: Long, fileIndex: Long, chunkIndex: Long,
    downloaded: Long = 0, installed: Long = 0, allocatedFileIndex: Long = 0, allocatedChunkIndex: Long = 0, allocatedFinalIndex: Long = 0): Long {
    require(listOf(archive, expanded, working, fileIndex, chunkIndex, downloaded, installed, allocatedFileIndex, allocatedChunkIndex, allocatedFinalIndex).all { it >= 0 })
    val reserve = maxOf(2L * 1024 * 1024 * 1024, Math.addExact(expanded / 20, if (expanded % 20 > 0) 1L else 0L))
    return listOf((archive - downloaded).coerceAtLeast(0), (expanded - installed).coerceAtLeast(0), working, reserve,
        (fileIndex - allocatedFileIndex).coerceAtLeast(0), (chunkIndex - allocatedChunkIndex).coerceAtLeast(0),
        (fileIndex - allocatedFinalIndex).coerceAtLeast(0), 256L * 1024).fold(0L, Math::addExact)
}
