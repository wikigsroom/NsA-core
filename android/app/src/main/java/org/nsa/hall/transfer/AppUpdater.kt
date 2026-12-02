package org.nsa.hall.transfer

import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.provider.Settings
import androidx.room.withTransaction
import androidx.core.content.FileProvider
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.sync.Mutex
import kotlin.coroutines.coroutineContext
import java.nio.file.Files
import org.json.JSONObject
import org.nsa.hall.BuildConfig
import org.nsa.hall.MainActivity
import org.nsa.hall.data.HallRepository
import org.nsa.hall.data.Fact
import org.nsa.hall.security.checkedBytes
import org.nsa.hall.security.sha256
import java.io.File

class AppUpdater(private val repository: HallRepository) {
    companion object { private val filesLock = Mutex(); private const val DAY = 86400000L }
    private fun verify(envelope: JSONObject) = repository.trust.verify(envelope.toString().toByteArray(), "app_update").also {
        require(it.getString("application_id") == repository.context.packageName && it.getLong("version_code") > BuildConfig.VERSION_CODE) { "此更新不适用于当前应用" }
    }
    private suspend fun retainedEnvelope(attempt: JSONObject): JSONObject {
        val envelope = attempt.optJSONObject("envelope") ?: repository.api.request("/v1/app-update" + query(attempt.getJSONObject("metadata").getLong("version_code")))
        require(org.nsa.hall.security.jsonEquivalent(verify(envelope), attempt.getJSONObject("metadata"))) { "待安装更新的授权已变化，请重新检查更新" }
        return envelope
    }
    private suspend fun backupChangedSavesUnderOperationLock(attempt: JSONObject) {
        val saves = SaveManager(repository)
        saves.recoverAllUnderOperationLock()
        val backedUp = attempt.optJSONObject("save_revisions") ?: JSONObject()
        repository.dao.allGames().filter { it.activeRelease.isNotEmpty() }.forEach { game ->
            val revision = saves.snapshotIdentityUnderOperationLock(game.id)
            if (backedUp.optString(game.id) != revision && repository.saveRoot(game.id).walkTopDown().any { it.isFile }) {
                saves.backupUnderOperationLock(game.id, "before-app-update")
                backedUp.put(game.id, saves.snapshotIdentityUnderOperationLock(game.id))
            }
        }
        attempt.put("save_revisions", backedUp)
    }
    fun query(version: Long? = null): String = buildString {
        append("?app_version_code=${BuildConfig.VERSION_CODE}&application_id=${repository.context.packageName}")
        append("&channel=${if (BuildConfig.DEBUG) "internal" else "official"}&abi=arm64-v8a&api_level=${Build.VERSION.SDK_INT}")
        if (version != null) append("&version_code=$version")
    }
    suspend fun prepare(envelope: JSONObject): File = filesLock.withLock {
        val metadata = verify(envelope)
        require(metadata.getString("application_id") == repository.context.packageName && metadata.getLong("version_code") > BuildConfig.VERSION_CODE) { "此更新不适用于当前应用" }
        require(metadata.getInt("min_api") <= Build.VERSION.SDK_INT)
        val artifact = metadata.getJSONObject("apk")
        val directory = File(repository.context.filesDir, "updates").apply { mkdirs() }
        val file = File(directory, artifact.getString("sha256") + ".apk")
        require(artifact.getString("sha256").matches(Regex("[0-9a-f]{64}")) && !Files.isSymbolicLink(file.toPath()))
        val attempt = JSONObject().put("metadata", metadata).put("envelope", envelope).put("stage", "downloading").put("updated", System.currentTimeMillis())
        val previous = repository.dao.fact("app-update-attempt")?.value?.let(::JSONObject)
        if (previous?.optJSONObject("metadata")?.optJSONObject("apk")?.optString("sha256") == artifact.getString("sha256"))
            previous?.optJSONObject("save_revisions")?.let { attempt.put("save_revisions", it) }
        attempt.put("attempt_id", java.util.UUID.randomUUID().toString())
        repository.database.withTransaction {
            repository.dao.deleteFact("app-update-result")
            repository.dao.putFact(Fact("app-update-attempt", attempt.toString()))
        }
        collectUnderLock()
        val total = checkedBytes(artifact.getString("bytes"))
        require(total in 1..(2L * 1024 * 1024 * 1024))
        if (!file.isFile || file.length() != total || sha256(file) != artifact.getString("sha256")) {
            require(repository.availableBytes() >= total) { "应用更新下载空间不足" }
            val access = repository.api.request("/v1/app-update/download" + query(metadata.getLong("version_code")))
            require(access.getString("object_id") == artifact.getString("object_id") && access.getString("sha256") == artifact.getString("sha256"))
            val temporary = File(directory, file.name + ".partial")
            require(!Files.isSymbolicLink(temporary.toPath()))
            repository.api.open(access.getString("download_url")).use { response ->
                require(response.isSuccessful)
                var bytes = 0L
                response.body!!.byteStream().use { input -> temporary.outputStream().use { output -> val buffer = ByteArray(65536); while (true) { coroutineContext.ensureActive(); val n = input.read(buffer); if (n < 0) break; bytes = Math.addExact(bytes, n.toLong()); require(bytes <= total); output.write(buffer, 0, n) }; output.fd.sync() } }
                require(bytes == total && sha256(temporary) == artifact.getString("sha256")) { "应用更新包校验失败" }
                require(temporary.renameTo(file))
            }
        }
        verify(envelope)
        val manager = repository.context.packageManager
        @Suppress("DEPRECATION") val current = manager.getPackageInfo(repository.context.packageName, PackageManager.GET_SIGNING_CERTIFICATES)
        @Suppress("DEPRECATION") val next = manager.getPackageArchiveInfo(file.absolutePath, PackageManager.GET_SIGNING_CERTIFICATES) ?: error("无效的应用更新包")
        val approved = metadata.getString("signing_certificate_sha256")
        require(current.signingInfo!!.apkContentsSigners.any { sha256(it.toByteArray()) == approved } && next.signingInfo!!.apkContentsSigners.any { sha256(it.toByteArray()) == approved }) { "应用更新签名与已安装版本不一致" }
        require(next.packageName == repository.context.packageName && next.longVersionCode == metadata.getLong("version_code"))
        repository.operationLock.withLock {
            repository.requireIdle()
            backupChangedSavesUnderOperationLock(attempt)
        }
        repository.dao.putFact(Fact("app-update-attempt", attempt.put("stage", "ready").put("updated", System.currentTimeMillis()).toString()))
        file
    }
    suspend fun install(activity: MainActivity, file: File) = filesLock.withLock {
        val attempt = repository.dao.fact("app-update-attempt")?.value?.let(::JSONObject) ?: error("应用更新准备记录缺失")
        val metadata = attempt.getJSONObject("metadata")
        val envelope = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
            val retained = retainedEnvelope(attempt)
            require(file.canonicalFile.parentFile == File(repository.context.filesDir, "updates").canonicalFile && !Files.isSymbolicLink(file.toPath()))
            require(file.name == metadata.getJSONObject("apk").getString("sha256") + ".apk" && sha256(file) == metadata.getJSONObject("apk").getString("sha256"))
            @Suppress("DEPRECATION") val next = activity.packageManager.getPackageArchiveInfo(file.absolutePath, PackageManager.GET_SIGNING_CERTIFICATES) ?: error("无效的应用更新包")
            @Suppress("DEPRECATION") val current = activity.packageManager.getPackageInfo(activity.packageName, PackageManager.GET_SIGNING_CERTIFICATES)
            val approved = metadata.getString("signing_certificate_sha256")
            require(next.packageName == activity.packageName && next.longVersionCode == metadata.getLong("version_code") && next.signingInfo!!.apkContentsSigners.any { sha256(it.toByteArray()) == approved } && current.signingInfo!!.apkContentsSigners.any { sha256(it.toByteArray()) == approved })
            retained
        }
        repository.operationLock.withLock {
        repository.requireIdle()
        kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) { backupChangedSavesUnderOperationLock(attempt) }
        verify(envelope)
        val permission = activity.packageManager.canRequestPackageInstalls()
        attempt.put("stage", if (permission) "installer_opened" else "permission_requested")
        repository.dao.putFact(Fact("app-update-attempt", attempt.toString()))
        repository.dao.putFact(Fact("app-update-lease:${file.name}", (System.currentTimeMillis() + DAY).toString()))
        try {
            if (!permission) activity.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, android.net.Uri.parse("package:" + activity.packageName)))
            else {
                val uri = FileProvider.getUriForFile(activity, activity.packageName + ".files", file)
                activity.startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(uri, "application/vnd.android.package-archive").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION))
            }
        } catch (error: Exception) {
            repository.dao.putFact(Fact("app-update-attempt", attempt.put("stage", "not_installed").toString()))
            throw error
        }
        }
    }
    suspend fun reconcile(): String? = filesLock.withLock {
        val attempt = repository.dao.fact("app-update-attempt")?.value?.let(::JSONObject) ?: return@withLock null
        val stage = attempt.optString("stage")
        if (stage == "installed") return@withLock null
        val metadata = attempt.getJSONObject("metadata")
        @Suppress("DEPRECATION") val installed = repository.context.packageManager.getPackageInfo(repository.context.packageName, PackageManager.GET_SIGNING_CERTIFICATES)
        val accepted = installed.longVersionCode >= metadata.getLong("version_code") && installed.signingInfo!!.apkContentsSigners.any { sha256(it.toByteArray()) == metadata.getString("signing_certificate_sha256") }
        if (!accepted && stage !in setOf("permission_requested", "installer_opened")) return@withLock null
        val next = when {
            accepted -> "installed"
            stage == "permission_requested" && repository.context.packageManager.canRequestPackageInstalls() -> "ready"
            stage == "permission_requested" -> "permission_denied"
            else -> "not_installed"
        }
        repository.dao.putFact(Fact("app-update-attempt", attempt.put("stage", next).toString()))
        val result = when (next) { "installed" -> "应用更新已由系统安装"; "ready" -> "安装权限已开启，请返回 App 更新页继续安装"; "permission_denied" -> "尚未允许安装；现有应用、游戏与存档保留"; else -> "系统尚未安装新版本；可在 App 更新页重试" }
        "${metadata.getString("version_name")} · code ${metadata.getLong("version_code")}：$result"
    }
    suspend fun retry(activity: MainActivity) {
        val attempt = repository.dao.fact("app-update-attempt")?.value?.let(::JSONObject) ?: error("没有待安装更新")
        val file = prepare(retainedEnvelope(attempt))
        kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.Main) { install(activity, file) }
    }
    private suspend fun collectUnderLock(): Long {
        val now = System.currentTimeMillis()
        val active = repository.dao.fact("app-update-attempt")?.value?.let(::JSONObject)?.takeIf { it.optString("stage") != "installed" }?.getJSONObject("metadata")?.getJSONObject("apk")?.getString("sha256")
        val leases = repository.dao.facts("app-update-lease:%", 512)
        val protected = leases.filter { (it.value.toLongOrNull() ?: Long.MAX_VALUE) > now }.map { it.key.removePrefix("app-update-lease:") }.toSet()
        leases.filter { (it.value.toLongOrNull() ?: Long.MAX_VALUE) <= now }.forEach { repository.dao.deleteFact(it.key) }
        var retainedBytes = 0L; var retainedCount = 0; var freed = 0L
        for (file in File(repository.context.filesDir, "updates").listFiles().orEmpty().sortedByDescending { it.lastModified() }) {
            require(!Files.isSymbolicLink(file.toPath()))
            if (!file.isFile || !file.name.matches(Regex("[0-9a-f]{64}\\.apk(\\.partial)?"))) continue
            val lease = repository.dao.fact("app-update-lease:${file.name}")?.value?.toLongOrNull()
            if (file.name.startsWith(active ?: "!none") || file.name in protected || (lease != null && lease > now)) continue
            val keep = if (file.name.endsWith(".partial")) now - file.lastModified() < DAY else retainedCount < 2 && retainedBytes + file.length() <= 256L * 1024 * 1024
            if (keep) { retainedCount++; retainedBytes += file.length() }
            else { val size = file.length(); require(file.delete()) { "部分更新缓存待清理" }; freed += size }
        }
        return freed
    }
    suspend fun collect(): Long = filesLock.withLock { collectUnderLock() }
}
