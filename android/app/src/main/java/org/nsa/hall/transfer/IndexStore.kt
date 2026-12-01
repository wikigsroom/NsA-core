package org.nsa.hall.transfer

import android.database.sqlite.SQLiteDatabase
import android.util.JsonReader
import android.util.JsonToken
import kotlinx.coroutines.ensureActive
import org.json.JSONObject
import org.nsa.hall.security.*
import java.io.File
import java.io.FilterInputStream
import java.io.InputStreamReader
import java.io.FilterReader
import java.io.RandomAccessFile
import java.nio.charset.CodingErrorAction
import java.security.DigestInputStream
import java.security.MessageDigest
import java.util.Locale
import java.util.UUID
import kotlin.coroutines.coroutineContext

data class IndexEntry(val ordinal: Int, val path: String, val bytes: Long, val sha256: String, val role: String)

/** Disposable disk lookup, never an authoritative installation or trusted cache. */
class IndexStore private constructor(private val cache: File, val kind: String) : AutoCloseable {
    private val path = File(cache, "nsa-index-${UUID.randomUUID()}.sqlite")
    private val guardFile = File(cache, path.name + ".lock")
    private val guard = RandomAccessFile(guardFile, "rw")
    private val lease = try { guard.channel.lock() } catch (error: Throwable) { guard.close(); guardFile.delete(); throw error }
    private val db = run {
        var opened: SQLiteDatabase? = null
        try {
            SQLiteDatabase.openOrCreateDatabase(path, null).also { database ->
                opened = database
                database.execSQL("PRAGMA cache_size=-2048")
                database.execSQL("PRAGMA temp_store=FILE")
                database.execSQL("PRAGMA journal_mode=OFF")
                database.execSQL("PRAGMA synchronous=OFF")
                database.execSQL("CREATE TABLE entries (ordinal INTEGER PRIMARY KEY, path TEXT UNIQUE, folded TEXT UNIQUE, bytes INTEGER NOT NULL, sha TEXT NOT NULL, role TEXT, seen INTEGER NOT NULL DEFAULT 0)")
            }
        } catch (error: Throwable) {
            try { opened?.close() } finally { try { lease.release() } finally { guard.close(); path.delete(); guardFile.delete() } }
            throw error
        }
    }
    val header = JSONObject()
    var count = 0; private set
    var total = 0L; private set
    override fun close() {
        try { db.close() } finally { try { lease.release() } finally { guard.close(); path.delete(); guardFile.delete() } }
    }
    private fun exists(sql: String, vararg args: String) = db.rawQuery(sql, args).use { it.moveToFirst() }
    private fun add(entry: IndexEntry) {
        require(count < if (kind == "files") 250000 else 1048576)
        if (kind == "files") {
            val folded = entry.path.uppercase(Locale.ROOT).lowercase(Locale.ROOT)
            val parts = folded.split('/')
            for (i in 1 until parts.size) require(!exists("SELECT 1 FROM entries WHERE folded=?", parts.take(i).joinToString("/"))) { "文件与父目录冲突" }
            require(!exists("SELECT 1 FROM entries WHERE folded>=? AND folded<? LIMIT 1", "$folded/", "${folded}0")) { "目录与文件冲突" }
            require(entry.path !in listOf(".ready.json", ".file-index.json") && !entry.path.endsWith(".so", true) && !entry.path.endsWith(".apk", true)) { "资源不可携带运行组件" }
            db.execSQL("INSERT INTO entries(ordinal,path,folded,bytes,sha,role) VALUES(?,?,?,?,?,?)", arrayOf<Any>(count, entry.path, folded, entry.bytes, entry.sha256, entry.role))
        } else db.execSQL("INSERT INTO entries(ordinal,bytes,sha) VALUES(?,?,?)", arrayOf<Any>(count, entry.bytes, entry.sha256))
        total = Math.addExact(total, entry.bytes); count++
    }
    fun find(name: String): IndexEntry? = db.rawQuery("SELECT ordinal,path,bytes,sha,role FROM entries WHERE path=?", arrayOf(name)).use { cursor ->
        if (!cursor.moveToFirst()) null else IndexEntry(cursor.getInt(0), cursor.getString(1), cursor.getLong(2), cursor.getString(3), cursor.getString(4))
    }
    fun markSeen(name: String) {
        db.compileStatement("UPDATE entries SET seen=1 WHERE path=? AND seen=0").use { statement -> statement.bindString(1, name); require(statement.executeUpdateDelete() == 1) { "归档存在重复路径" } }
    }
    fun completeSeen() = db.rawQuery("SELECT count(*) FROM entries WHERE seen=1", null).use { it.moveToFirst(); it.getInt(0) == count }
    suspend fun forEach(block: suspend (IndexEntry) -> Unit) {
        forEachWhile { block(it); true }
    }
    suspend fun forEachWhile(block: suspend (IndexEntry) -> Boolean) {
        db.rawQuery("SELECT ordinal,path,bytes,sha,role FROM entries ORDER BY ordinal", null).use { cursor ->
            while (cursor.moveToNext()) { coroutineContext.ensureActive(); if (!block(IndexEntry(cursor.getInt(0), cursor.getString(1) ?: "", cursor.getLong(2), cursor.getString(3), cursor.getString(4) ?: ""))) break }
        }
    }
    fun checkFiles(manifest: JSONObject) {
        require(kind == "files" && header.getString("release_id") == manifest.getString("release_id") && count == manifest.getInt("file_count") && total == checkedBytes(manifest.getString("unpacked_bytes")))
    }
    fun checkChunks(manifest: JSONObject) {
        require(kind == "chunks" && header.getString("object_id") == manifest.getJSONObject("archive").getString("object_id") && total == checkedBytes(manifest.getJSONObject("archive").getString("bytes")))
    }
    private fun finish() {
        require(count > 0 && header.getInt("index_schema") == 1)
        if (kind == "files") {
            safeId(header.getString("release_id"))
            require(header.getInt("file_count") == count && checkedBytes(header.getString("unpacked_bytes")) == total)
        } else {
            safeId(header.getString("object_id")); val size = checkedBytes(header.getString("bytes"))
            require(size > 0 && total == size && header.getString("chunk_size_bytes") == "8388608" && count.toLong() == (size - 1) / 8388608 + 1)
            require(!exists("SELECT 1 FROM entries WHERE ordinal<? AND bytes!=8388608 LIMIT 1", (count - 1).toString()))
            db.rawQuery("SELECT bytes FROM entries WHERE ordinal=?", arrayOf((count - 1).toString())).use { require(it.moveToFirst() && it.getLong(0) == size - (count - 1L) * 8388608) }
        }
    }
    private suspend fun canonicalIdentity(): Pair<Long, String> {
        val digest = MessageDigest.getInstance("SHA-256"); var bytes = 0L
        fun put(raw: ByteArray) { bytes = Math.addExact(bytes, raw.size.toLong()); digest.update(raw) }
        fun text(value: String) = put(value.toByteArray(Charsets.UTF_8))
        text("{")
        (header.keys().asSequence().toList() + kind).sorted().forEachIndexed { n, key ->
            if (n > 0) text(","); put(canonicalIndexBytes(key)); text(":")
            if (key == kind) {
                text("[")
                forEach { entry ->
                    if (entry.ordinal > 0) text(",")
                    val item = if (kind == "files") JSONObject().put("path", entry.path).put("bytes", entry.bytes.toString()).put("sha256", entry.sha256).put("role", entry.role)
                        else JSONObject().put("index", entry.ordinal).put("offset_bytes", (entry.ordinal * 8388608L).toString()).put("length_bytes", entry.bytes.toString()).put("sha256", entry.sha256)
                    put(canonicalIndexBytes(item))
                }
                text("]")
            } else put(canonicalIndexBytes(header.get(key)))
        }
        text("}"); return bytes to digest.digest().joinToString("") { "%02x".format(it) }
    }
    companion object {
        suspend fun open(source: File, kind: String, cache: File, expected: JSONObject, legacyCanonical: Boolean = false, checkpoint: suspend () -> Unit = {}): IndexStore {
            require(kind in listOf("files", "chunks")); require(cache.isDirectory || cache.mkdirs())
            val maximum = if (kind == "files") 64L * 1024 * 1024 else 16L * 1024 * 1024
            require(source.isFile && source.length() in 1..maximum)
            val store = IndexStore(cache, kind)
            try {
                val digest = MessageDigest.getInstance("SHA-256"); var bytes = 0L
                val bounded = object : FilterInputStream(DigestInputStream(source.inputStream(), digest)) {
                    override fun read(): Int { val value = super.read(); if (value >= 0) { bytes++; require(bytes <= maximum) }; return value }
                    override fun read(buffer: ByteArray, offset: Int, length: Int): Int { val n = `in`.read(buffer, offset, length); if (n > 0) { bytes += n; require(bytes <= maximum) }; return n }
                }
                val decoder = Charsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT).onUnmappableCharacter(CodingErrorAction.REPORT)
                val tokens = object : FilterReader(InputStreamReader(bounded, decoder)) {
                    var quoted = false; var escaped = false; var length = 0; var depth = 0
                    override fun read(buffer: CharArray, offset: Int, count: Int): Int {
                        val n = super.read(buffer, offset, count)
                        for (i in offset until offset + maxOf(0, n)) {
                            val c = buffer[i]
                            if (quoted) { length++; require(length <= 8192); if (escaped) escaped = false else if (c == '\\') escaped = true else if (c == '"') { quoted = false; length = 0 } }
                            else if (c == '"') { quoted = true; length = 0 }
                            else if (c == '{' || c == '[') { depth++; require(depth <= 32); length = 0 }
                            else if (c == '}' || c == ']') { depth--; require(depth >= 0); length = 0 }
                            else if (c in ",: \t\r\n") length = 0 else { length++; require(length <= 8192) }
                        }
                        return n
                    }
                }
                JsonReader(tokens).use { reader ->
                    reader.isLenient = false
                    val seen = mutableSetOf<String>()
                    val allowed = if (kind == "files") setOf("index_schema", "release_id", "file_count", "unpacked_bytes", "files") else setOf("index_schema", "object_id", "bytes", "chunk_size_bytes", "chunks")
                    var transaction = false
                    fun begin() { store.db.beginTransaction(); transaction = true }
                    fun commit() { store.db.setTransactionSuccessful(); store.db.endTransaction(); transaction = false }
                    begin()
                    try {
                        reader.beginObject()
                        while (reader.hasNext()) {
                            val key = reader.nextName(); require(key in allowed && seen.add(key)) { "索引含未知或重复字段" }
                            if (key == kind) {
                                reader.beginArray()
                                while (reader.hasNext()) {
                                    if (store.count % 128 == 0) { commit(); coroutineContext.ensureActive(); checkpoint(); begin() }
                                    val item = JSONObject(); val keys = mutableSetOf<String>(); reader.beginObject()
                                    val fields = if (kind == "files") setOf("path", "bytes", "sha256", "role") else setOf("index", "offset_bytes", "length_bytes", "sha256")
                                    while (reader.hasNext()) {
                                        val name = reader.nextName(); require(name in fields && keys.add(name))
                                        if (name == "index") { require(reader.peek() == JsonToken.NUMBER); item.put(name, reader.nextString().toBigDecimal().intValueExact()) }
                                        else { require(reader.peek() == JsonToken.STRING); val value = reader.nextString(); require(value.length <= 1024); item.put(name, value) }
                                    }
                                    reader.endObject(); require(keys == fields)
                                    val sha = item.getString("sha256"); require(sha.matches(Regex("[0-9a-f]{64}")))
                                    if (kind == "files") {
                                        val role = item.getString("role"); require(role in listOf("program", "resource", "shader", "configuration"))
                                        store.add(IndexEntry(store.count, safeRelativePath(item.getString("path")), checkedBytes(item.getString("bytes")), sha, role))
                                    } else {
                                        val length = checkedBytes(item.getString("length_bytes"))
                                        require(item.getInt("index") == store.count && checkedBytes(item.getString("offset_bytes")) == store.count * 8388608L && length in 1..8388608)
                                        store.add(IndexEntry(store.count, "", length, sha, ""))
                                    }
                                }
                                reader.endArray()
                            } else if (key in setOf("index_schema", "file_count")) {
                                require(reader.peek() == JsonToken.NUMBER); store.header.put(key, reader.nextString().toBigDecimal().intValueExact())
                            } else { require(reader.peek() == JsonToken.STRING); val value = reader.nextString(); require(value.length <= 160); store.header.put(key, value) }
                        }
                        reader.endObject(); require(reader.peek() == JsonToken.END_DOCUMENT && seen == allowed)
                        store.finish(); commit()
                    } finally { if (transaction) store.db.endTransaction() }
                }
                val rawSha = digest.digest().joinToString("") { "%02x".format(it) }
                val identity = checkedBytes(expected.getString("bytes")) to expected.getString("sha256")
                if ((bytes to rawSha) != identity) require(legacyCanonical && store.canonicalIdentity() == identity) { "索引与签名清单不匹配" }
                return store
            } catch (error: Throwable) { store.close(); throw error }
        }
        fun reap(cache: File, now: Long = System.currentTimeMillis()) {
            cache.listFiles { f -> f.name.startsWith("nsa-index-") && f.name.endsWith(".sqlite.lock") && now - f.lastModified() > 86400000 }.orEmpty().forEach { guard ->
                runCatching { RandomAccessFile(guard, "rw").use { file -> file.channel.tryLock()?.use { File(cache, guard.name.removeSuffix(".lock")).delete(); guard.delete() } } }
            }
        }
    }
}
