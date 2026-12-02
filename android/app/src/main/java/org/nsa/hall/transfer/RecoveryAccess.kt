package org.nsa.hall.transfer

import android.content.Context
import android.net.Uri
import android.os.Build
import java.io.File
import java.nio.file.Files
import java.security.MessageDigest
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.BuildConfig
import org.nsa.hall.data.DeviceCapabilities
import org.nsa.hall.runtime.RuntimeLease

/** This path intentionally has no Room/DAO dependency and never repairs source data. */
class RecoveryAccess(private val context: Context) {
    private fun roots() = listOf("players/local/saves", "players/local/backups").map { File(context.filesDir, it) }
    fun diagnostic(): JSONObject = JSONObject().put("report_schema", 1).put("mode", "read_only_recovery")
        .put("app_version_code", BuildConfig.VERSION_CODE).put("api_level", Build.VERSION.SDK_INT)
        .put("probe_state", DeviceCapabilities.probeState.value)
        .put("capability", DeviceCapabilities.read(context))
        .put("data", JSONArray(roots().map { root ->
            val size = runCatching { requireOwnedChild(root, context.filesDir); measureOwnedTree(root) }.getOrNull()
            JSONObject().put("kind", if (root.name == "saves") "save_materials" else "backup_materials")
                .put("files", size?.files ?: JSONObject.NULL).put("bytes", size?.bytes?.toString() ?: JSONObject.NULL)
        }))
    fun export(uri: Uri) {
        val lease = RuntimeLease.acquire(context.filesDir) ?: error("游戏进程仍持有存档，请先退出游戏再导出保全副本")
        lease.use {
            val sources = roots(); sources.forEach { requireOwnedChild(it, context.filesDir) }
            val before = sources.map(::measureOwnedTree)
            require(before.sumOf { it.files } <= 100000) { "保全文件数量过多，请联系维护人员；源文件保持不变" }
            val entries = JSONArray()
            context.contentResolver.openOutputStream(uri, "w")!!.use { output -> ZipOutputStream(output).use { zip ->
                for (root in sources) {
                    if (!root.exists()) continue
                    Files.walkFileTree(root.toPath(), object : java.nio.file.SimpleFileVisitor<java.nio.file.Path>() {
                        override fun preVisitDirectory(dir: java.nio.file.Path, attrs: java.nio.file.attribute.BasicFileAttributes): java.nio.file.FileVisitResult {
                            require(!attrs.isSymbolicLink); return java.nio.file.FileVisitResult.CONTINUE
                        }
                        override fun visitFile(path: java.nio.file.Path, attrs: java.nio.file.attribute.BasicFileAttributes): java.nio.file.FileVisitResult {
                            require(attrs.isRegularFile && !attrs.isSymbolicLink)
                            val name = context.filesDir.toPath().relativize(path).joinToString("/")
                            val digest = MessageDigest.getInstance("SHA-256"); var bytes = 0L
                            zip.putNextEntry(ZipEntry("materials/$name"))
                            Files.newInputStream(path, java.nio.file.LinkOption.NOFOLLOW_LINKS).use { input ->
                                val buffer = ByteArray(65536)
                                while (true) { val count = input.read(buffer); if (count < 0) break; zip.write(buffer, 0, count); digest.update(buffer, 0, count); bytes = Math.addExact(bytes, count.toLong()) }
                            }
                            zip.closeEntry()
                            require(bytes == attrs.size() && Files.size(path) == attrs.size() && Files.getLastModifiedTime(path) == attrs.lastModifiedTime()) { "保全期间文件发生变化，导出未完成；源文件保持不变" }
                            entries.put(JSONObject().put("path", "materials/$name").put("bytes", bytes.toString()).put("sha256", digest.digest().joinToString("") { "%02x".format(it) }))
                            return java.nio.file.FileVisitResult.CONTINUE
                        }
                    })
                }
                require(sources.map(::measureOwnedTree) == before) { "保全期间目录发生变化，请重新导出" }
                val report = JSONObject().put("preservation_schema", 1).put("validation", "unvalidated_recovery_copy")
                    .put("ordinary_save_import", false).put("files", entries)
                zip.putNextEntry(ZipEntry("preservation.json")); zip.write(report.toString().toByteArray()); zip.closeEntry()
            } }
        }
    }
}
