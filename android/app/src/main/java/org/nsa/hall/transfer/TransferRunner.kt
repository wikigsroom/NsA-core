package org.nsa.hall.transfer

import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.withLock
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.data.*
import org.nsa.hall.security.*
import org.nsa.hall.runtime.RuntimeLease
import java.io.File
import java.io.RandomAccessFile
import java.security.MessageDigest

/** Both schedulers use the same verified byte/install engine and kernel lease. */
class TransferRunner(
    private val repository: HallRepository,
    private val stopped: () -> Boolean,
    private val notify: suspend (String, Long, TransferNotice) -> Unit,
    private val network: Network? = null
) {
    private class Interrupted : Exception()
    private var expectedGeneration = -1L
    private var phase = "preparing"
    private val indexAllocations = mutableMapOf<String, Long>()
    suspend fun run(taskId: String? = null, generation: Long? = null): Boolean = withContext(Dispatchers.IO) {
        val lease = TransferLease.acquire(repository.context.filesDir) ?: return@withContext true
        lease.use {
            repository.initialize(transferDelivery = true)
            repository.operationLock.withLock {
                if (repository.dao.unfinished().isEmpty() && !RuntimeLease.held(repository.context.filesDir)) Installation(repository).recover()
            }
            var retry = false
            val execute: suspend (TransferRecord) -> Unit = { candidate ->
                expectedGeneration = generation ?: candidate.commandGeneration
                phase = "preparing"
                if (stopped()) throw CancellationException()
                try {
                    if (candidate.commandGeneration == expectedGeneration) {
                        if (candidate.intent == "cancel") cancel(candidate.id)
                        else { UsageObservations(repository).transfer(candidate.id, "transfer", "started"); TerminalNotices(repository).begin(candidate); postNotice(candidate.id); perform(candidate.id); UsageObservations(repository).transfer(candidate.id, "transfer", "succeeded") }
                    }
                } catch (_: Interrupted) {
                    val row = repository.dao.transfer(candidate.id)
                    retry = row?.let { it.commandGeneration == expectedGeneration && it.intent == "run" && it.state != "failed" } == true || retry
                } catch (error: CancellationException) { throw error }
                catch (error: Exception) {
                    val failure = TransferFailure.from(error, phase)
                    UsageObservations(repository).transfer(candidate.id, transferFailureCategory(phase, failure.code), "failed", failure.code)
                    UsageObservations(repository).transfer(candidate.id, "retry", "waiting", failure.code)
                    val wait = (error as? TransferProtocolException)?.retryAfter ?: (error as? ApiException)?.retryAfter ?: 0
                    val reclaimed = try { Installation(repository).reclaimFailed(candidate.id) } catch (cancelled: CancellationException) { throw cancelled }
                        catch (_: Exception) { repository.dao.putFact(Fact("install-cleanup:${candidate.id}", "{\"pending\":true,\"code\":\"IO_WRITE_FAILED\"}")); 0L }
                    repository.dao.transferFailure(candidate.id, failure.message + if (reclaimed > 0) "；已释放未验证展开空间 ${formatBytes(reclaimed)}" else "", failure.permanent,
                        if (wait > 0) System.currentTimeMillis() + wait.coerceAtMost(3600) * 1000 else 0, expectedGeneration, failure.code, failure.phase, failure.requestId)
                    val row = repository.dao.transfer(candidate.id)
                    if (row?.let { it.commandGeneration == expectedGeneration && it.intent == "run" && it.state !in listOf("failed", "completed", "cancelled") } == true) retry = true
                } finally {
                    withContext(NonCancellable) { runCatching { postNotice(candidate.id) }; runCatching { TerminalNotices(repository).publish(candidate.id) } }
                }
                if (repository.dao.transfer(candidate.id)?.let { it.intent == "cancel" && it.state !in listOf("completed", "cancelled") } == true) {
                    try { cancel(candidate.id) } catch (error: CancellationException) { throw error }
                    catch (_: Exception) { repository.dao.transferNotice(candidate.id, "取消后的清理待完成，将重试"); retry = true }
                }
            }
            if (taskId == null) drainTransferQueue(repository.dao::allTransfers, execute)
            else {
                val rows = orderedTransfers(repository.dao.allTransfers())
                val selected = rows.firstOrNull { it.id == taskId }
                if (selected != null && selected.commandGeneration == generation && selected.intent == "run" && selected.state !in listOf("failed", "completed", "cancelled")) {
                    val earlier = rows.takeWhile { it.id != taskId }.any { earlier ->
                        earlier.intent == "run" && earlier.ownerGameId == earlier.gameId && earlier.state !in setOf("failed", "completed", "cancelled") && eligibleAhead(earlier)
                    }
                    if (earlier) retry = true else execute(selected)
                }
            }
            retry
        }
    }
    private suspend fun postNotice(id: String) {
        val row = repository.dao.transfer(id) ?: return
        if (row.commandGeneration != expectedGeneration && row.state !in setOf("completed", "failed")) return
        val name = repository.dao.game(row.gameId)?.summary?.let { JSONObject(it).optString("name") }.orEmpty()
        notify(id, row.commandGeneration, transferNotice(row, name))
    }
    private suspend fun eligibleAhead(row: TransferRecord): Boolean {
        val manager = repository.context.getSystemService(ConnectivityManager::class.java)
        @Suppress("DEPRECATION") val networks = manager.allNetworks.mapNotNull { manager.getNetworkCapabilities(it) }
        val validated = networks.filter { it.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED) }
        val free = validated.any { it.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED) && (it.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) || it.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)) }
        val enough = runCatching {
            val manifest = JSONObject(row.manifest); val allocated = Installation(repository).candidateAllocation(row)
            repository.availableBytes() >= repository.additionalBytes(manifest, row.bytes, allocated.first, allocatedIndex(row.id, manifest, "file_index"), allocatedIndex(row.id, manifest, "chunk_index"), allocated.second)
        }.getOrDefault(false)
        return transferBlockers(row, repository.preferences.get().wifiOnly, validated.isNotEmpty(), free,
            repository.dao.unfinished().isNotEmpty() || RuntimeLease.held(repository.context.filesDir), System.currentTimeMillis(), enough).isEmpty()
    }
    private suspend fun allocatedIndex(id: String, manifest: JSONObject, key: String): Long {
        return indexAllocations.getOrPut("$id:$key") {
            val file = File(File(repository.transferRoot, safeId(id)), "$key.json")
            val expected = manifest.getJSONObject(key)
            if (file.isFile && file.length() == checkedBytes(expected.getString("bytes")) && sha256Checked(file) == expected.getString("sha256")) file.length() else 0L
        }
    }
    private suspend fun cancel(id: String) = repository.operationLock.withLock {
        repository.requireIdle()
        Installation(repository).cancel(id)
        UsageObservations(repository).transfer(id, "cancel", "cancelled")
    }
    private suspend fun checkpoint(id: String): TransferRecord {
        val row = repository.dao.transfer(id) ?: throw Interrupted()
        if (stopped() || row.commandGeneration != expectedGeneration || row.intent != "run" || row.ownerGameId != row.gameId || row.state in listOf("completed", "cancelled", "failed")) throw Interrupted()
        val manager = repository.context.getSystemService(ConnectivityManager::class.java)
        val caps = manager.getNetworkCapabilities(network ?: manager.activeNetwork)
        val freeNetwork = caps?.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED) == true && (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) || caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET))
        val blockers = transferBlockers(row, repository.preferences.get().wifiOnly, caps?.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED) == true, freeNetwork,
            repository.dao.unfinished().isNotEmpty() || RuntimeLease.held(repository.context.filesDir), System.currentTimeMillis())
        if (blockers.isNotEmpty()) {
            repository.dao.transferProgress(id, "waiting", row.bytes, JSONArray(blockers).toString(), row.error, expectedGeneration)
            throw Interrupted()
        }
        return row
    }
    private suspend fun space(id: String, manifest: JSONObject, downloaded: Long, installed: Long = 0) {
        val allocated = repository.dao.transfer(id)?.let { Installation(repository).candidateAllocation(it) } ?: (0L to 0L)
        if (repository.availableBytes() < repository.additionalBytes(manifest, downloaded, maxOf(installed, allocated.first), allocatedIndex(id, manifest, "file_index"), allocatedIndex(id, manifest, "chunk_index"), allocated.second)) {
            val row = repository.dao.transfer(id) ?: throw Interrupted()
            repository.dao.transferProgress(id, "waiting", row.bytes, "[\"storage\"]", "可用空间不足，释放空间后可继续", expectedGeneration)
            UsageObservations(repository).transfer(id, "storage", "waiting", "STORAGE_INSUFFICIENT")
            throw Interrupted()
        }
    }
    private suspend fun bind(id: String, manifest: JSONObject, key: String, grant: JSONObject): JSONObject {
        val fact = "transfer-object:$id:$key"
        val previous = repository.dao.fact(fact)?.value?.let(::JSONObject)
        val identity = TransferProtocol.identity(manifest, key, grant, previous)
        if (previous == null) repository.dao.putFact(Fact(fact, identity.toString()))
        return grant
    }
    private suspend fun grant(id: String, manifest: JSONObject, key: String) = bind(id, manifest, key, repository.grant(manifest, key, checkpoint(id).experimentalApproved, network))
    private suspend fun response(id: String, manifest: JSONObject, key: String, initial: JSONObject, range: String? = null): Pair<okhttp3.Response, JSONObject> {
        var grant = initial
        var result = repository.api.open(grant.getString("url"), range, if (range != null) grant.getString("etag") else null, network)
        if (TransferProtocol.expiredUrl(result, grant)) {
            UsageObservations(repository).transfer(id, "renewal", "started")
            result.close(); checkpoint(id)
            grant = bind(id, manifest, key, repository.api.request("/v1/download-sessions/${grant.getString("download_session_id")}/renew", JSONObject().put("object_id", grant.getString("object_id")).put("manifest_sha256", grant.getString("manifest_sha256")), network))
            result = repository.api.open(grant.getString("url"), range, if (range != null) grant.getString("etag") else null, network)
        }
        if (result.code in listOf(404, 410)) {
            try { repository.updatePolicies(network) } catch (error: CancellationException) { result.close(); throw error } catch (_: Exception) { }
        }
        return result to grant
    }
    private suspend fun auxiliary(id: String, manifest: JSONObject, key: String, limit: Long, root: File): File {
        val objectInfo = manifest.getJSONObject(key)
        val bytes = checkedBytes(objectInfo.getString("bytes")); require(bytes <= limit)
        val file = File(root, "$key.json")
        if (!file.isFile || file.length() != bytes || sha256Checked(file) { checkpoint(id) } != objectInfo.getString("sha256")) {
            val grant = grant(id, manifest, key)
            val (response, current) = response(id, manifest, key, grant)
            response.use {
                if (it.code != 200) throw TransferProtocol.failure(it)
                TransferProtocol.identityEncoding(it)
                require(it.header("ETag") == current.getString("etag")) { "索引版本标识不匹配" }
                val temporary = File(root, "$key.partial")
                var count = 0L; var checked = 0L
                it.body!!.byteStream().use { input -> temporary.outputStream().use { output ->
                    val buffer = ByteArray(65536)
                    while (true) {
                        if (count - checked >= 1024 * 1024) { checkpoint(id); checked = count }
                        val n = input.read(buffer); if (n < 0) break
                        count = Math.addExact(count, n.toLong()); require(count <= bytes); output.write(buffer, 0, n)
                    }
                    output.fd.sync()
                } }
                require(count == bytes && sha256Checked(temporary) { checkpoint(id) } == objectInfo.getString("sha256")) { "索引校验失败" }
                checkpoint(id); check(temporary.renameTo(file)); syncDirectory(root)
            }
        }
        indexAllocations["$id:$key"] = bytes
        return file
    }
    private suspend fun perform(id: String) {
        var row = checkpoint(id)
        val manifest = JSONObject(row.manifest); repository.trust.slot(manifest)
        val root = File(repository.transferRoot, safeId(id)); durableMkdirs(root, ::syncDirectory)
        space(id, manifest, row.bytes)
        phase = "index"
        val fileIndex = auxiliary(id, manifest, "file_index", 64 * 1024 * 1024L, root)
        val chunkIndex = auxiliary(id, manifest, "chunk_index", 16 * 1024 * 1024L, root)
        val cache = File(repository.context.cacheDir, "indexes")
        IndexStore.open(fileIndex, "files", cache, manifest.getJSONObject("file_index"), checkpoint = { checkpoint(id) }).use { files ->
        IndexStore.open(chunkIndex, "chunks", cache, manifest.getJSONObject("chunk_index"), checkpoint = { checkpoint(id) }).use { chunks ->
        files.checkFiles(manifest); chunks.checkChunks(manifest)
        val archive = File(root, "archive.zip.partial")
        var grant = grant(id, manifest, "archive")
        var offset = 0L
        RandomAccessFile(archive, "rw").use { output ->
            chunks.forEachWhile { chunk ->
                row = checkpoint(id)
                phase = "downloading"
                val bytes = chunk.bytes
                require(Math.addExact(offset, bytes) <= row.total)
                var correct = false
                if (output.length() >= Math.addExact(offset, bytes)) {
                    correct = segmentHash(output, offset, bytes) { checkpoint(id) } == chunk.sha256
                }
                if (!correct) {
                    space(id, manifest, offset)
                    val opened = response(id, manifest, "archive", grant, "bytes=$offset-${offset + bytes - 1}")
                    grant = opened.second
                    var complete = false
                    opened.first.use {
                        if (it.code == 416) {
                            if (!TransferProtocol.completeAfter416Checked(it, archive, manifest.getJSONObject("archive"), grant.getString("etag")) { checkpoint(id) }) {
                                UsageObservations(repository).transfer(id, "range", "failed", "HTTP_RANGE_MISMATCH")
                                throw TransferProtocolException("范围不可满足，本地文件尚未通过完整校验；已保留可信分块", code = "HTTP_RANGE_MISMATCH")
                            }
                            UsageObservations(repository).transfer(id, "range", "succeeded")
                            complete = true
                        } else {
                            try {
                                if (it.code != 206) throw TransferProtocol.failure(it)
                                TransferProtocol.range(it, offset, bytes, row.total, grant.getString("etag"))
                            } catch (error: Exception) {
                                UsageObservations(repository).transfer(id, "range", "failed", TransferFailure.from(error, "downloading").code)
                                throw error
                            }
                            UsageObservations(repository).transfer(id, "range", "succeeded")
                            val temporary = File(root, "chunk.partial")
                            try {
                                val digest = MessageDigest.getInstance("SHA-256"); var received = 0L
                                it.body!!.byteStream().use { input -> temporary.outputStream().use { sink ->
                                    val buffer = ByteArray(65536)
                                    while (true) { checkpoint(id); val n = input.read(buffer); if (n < 0) break; received = Math.addExact(received, n.toLong()); require(received <= bytes); digest.update(buffer, 0, n); sink.write(buffer, 0, n) }
                                } }
                                if (received != bytes || digest.digest().joinToString("") { "%02x".format(it) } != chunk.sha256) throw TransferProtocolException("下载分块校验失败，可信进度保留", code = "CHUNK_HASH_MISMATCH")
                                checkpoint(id); output.seek(offset)
                                temporary.inputStream().use { input -> val buffer = ByteArray(65536); while (true) { checkpoint(id); val n = input.read(buffer); if (n < 0) break; output.write(buffer, 0, n) } }
                                output.fd.sync()
                            } finally { temporary.delete() }
                        }
                    }
                    if (complete) { offset = row.total; return@forEachWhile false }
                }
                offset = Math.addExact(offset, bytes)
                if (repository.dao.transferProgress(id, "downloading", offset, generation = expectedGeneration) != 1) throw Interrupted()
                postNotice(id)
                true
            }
            require(offset == row.total); output.setLength(offset); output.fd.sync()
        }
        row = checkpoint(id)
        if (repository.dao.transferProgress(id, "verifying", row.total, generation = expectedGeneration) != 1) throw Interrupted()
        phase = "verifying"; postNotice(id)
        if (sha256Checked(archive) { checkpoint(id) } != manifest.getJSONObject("archive").getString("sha256")) throw TransferProtocolException("完整文件校验失败，可信分块保留", code = "PACKAGE_HASH_MISMATCH")
        repository.operationLock.withLock {
            repository.requireIdle(); checkpoint(id)
            UsageObservations(repository).transfer(id, "hash", "succeeded")
            UsageObservations(repository).transfer(id, "install", "started")
            phase = "installing"; repository.dao.transferProgress(id, "installing", row.total, generation = expectedGeneration); postNotice(id); Installation(repository).install(row, archive, files) { checkpoint(id) }
            UsageObservations(repository).transfer(id, "install", "succeeded")
        }
        } }
    }
}
