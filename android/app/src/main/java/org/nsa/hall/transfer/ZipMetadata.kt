package org.nsa.hall.transfer

import java.io.File
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Bound central-directory allocation before Java ZipFile reads its entries. */
fun rejectLinksAndSpecialEntries(archive: File, maximumEntries: Long = 250000, maximumDirectory: Long = 64L * 1024 * 1024) {
    RandomAccessFile(archive, "r").use { file ->
        fun buffer(bytes: ByteArray) = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        fun unsigned(value: Int) = value.toLong() and 0xffffffffL
        val tailSize = minOf(file.length(), 65557L).toInt(); val tail = ByteArray(tailSize)
        file.seek(file.length() - tailSize); file.readFully(tail); val end = buffer(tail)
        val eocd = (tailSize - 22 downTo 0).firstOrNull { end.getInt(it) == 0x06054b50 && it + 22 + (end.getShort(it + 20).toInt() and 65535) == tailSize } ?: error("ZIP 目录缺失")
        require(end.getShort(eocd + 4).toInt() == 0 && end.getShort(eocd + 6).toInt() == 0)
        val absoluteEnd = file.length() - tailSize + eocd
        var entries = end.getShort(eocd + 10).toLong() and 65535L
        var size = unsigned(end.getInt(eocd + 12)); var offset = unsigned(end.getInt(eocd + 16)); var centralEnd = absoluteEnd
        val locator = ByteArray(20)
        if (absoluteEnd >= 20) { file.seek(absoluteEnd - 20); file.readFully(locator) }
        val l = buffer(locator); val zip64 = l.getInt(0) == 0x07064b50
        if (zip64 || size == 0xffffffffL || offset == 0xffffffffL) {
            require(absoluteEnd >= 20 && zip64 && l.getInt(4) == 0 && l.getInt(16) == 1)
            val position = l.getLong(8); require(position >= 0 && position <= absoluteEnd - 76)
            val record = ByteArray(56); file.seek(position); file.readFully(record); val z = buffer(record)
            val recordSize = z.getLong(4)
            require(z.getInt(0) == 0x06064b50 && recordSize in 44..1048576 && position + 12 + recordSize == absoluteEnd - 20)
            require(z.getInt(16) == 0 && z.getInt(20) == 0 && z.getLong(24) == z.getLong(32))
            entries = z.getLong(32); size = z.getLong(40); offset = z.getLong(48); centralEnd = position
        } else require((end.getShort(eocd + 8).toLong() and 65535L) == entries)
        require(entries in 1..maximumEntries && size in 1..maximumDirectory) { "ZIP 目录超过容量限制" }
        require(offset >= 0 && Math.addExact(offset, size) == centralEnd) { "ZIP 目录边界不一致" }
        file.seek(offset); var consumed = 0L; val header = ByteArray(46)
        repeat(entries.toInt()) {
            require(consumed + 46 <= size); file.readFully(header); val h = buffer(header)
            require(h.getInt(0) == 0x02014b50 && h.getShort(8).toInt() and 1 == 0)
            val mode = (h.getInt(38) ushr 16) and 0xf000
            require(mode == 0 || mode == 0x8000) { "ZIP 包含链接或特殊文件" }
            val name = h.getShort(28).toInt() and 65535; val extra = h.getShort(30).toInt() and 65535; val comment = h.getShort(32).toInt() and 65535
            require(name in 1..1024 && extra <= 4096 && comment <= 1024 && h.getShort(34).toInt() == 0) { "ZIP 条目元数据超过容量限制" }
            consumed += 46L + name + extra + comment; require(consumed <= size)
            file.seek(offset + consumed)
        }
        require(consumed == size) { "ZIP 目录数量不一致" }
    }
}
