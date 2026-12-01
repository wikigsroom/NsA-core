package org.nsa.hall.transfer

import org.nsa.hall.data.ApiException
import java.io.IOException
import java.net.SocketTimeoutException
import java.net.UnknownHostException

data class TransferFailure(val code: String, val phase: String, val requestId: String, val message: String, val permanent: Boolean) {
    companion object {
        private val codes = setOf("AUTH_EXPIRED", "CAT_SCOPE_DENIED", "CATALOGUE_UNAVAILABLE", "CATALOGUE_CAPACITY", "CURSOR_EXPIRED", "APP_UPDATE_REQUIRED", "MODULE_MISSING", "MODULE_MISMATCH", "DEVICE_UNSUPPORTED", "DEVICE_UNVERIFIED", "RELEASE_UNAVAILABLE", "RELEASE_BLOCKED", "RIGHTS_REQUIRED", "NETWORK_UNAVAILABLE", "METERED_CONSENT_REQUIRED", "SYSTEM_STOPPED", "STORAGE_INSUFFICIENT", "IO_WRITE_FAILED", "OBJECT_EXPIRED", "OBJECT_CHANGED", "HTTP_RANGE_MISMATCH", "NETWORK_RETRY_EXHAUSTED", "MANIFEST_SIGNATURE_INVALID", "MANIFEST_INVALID", "INDEX_INVALID", "CHUNK_HASH_MISMATCH", "PACKAGE_HASH_MISMATCH", "ARCHIVE_UNSAFE", "FILE_HASH_MISMATCH", "DEPENDENCY_MISMATCH", "INSTALL_COMMIT_FAILED", "INSTALL_REPAIR_REQUIRED", "SESSION_BUSY", "SESSION_STALE", "LAUNCH_TIMEOUT", "RUNTIME_CRASHED", "RUNTIME_EXIT_TIMEOUT", "SAVE_BUSY", "SAVE_INCOMPATIBLE", "SAVE_INVALID", "SAVE_IMPORT_FAILED", "SAVE_EXPORT_FAILED", "APP_INSTALL_CANCELLED", "APP_SIGNATURE_MISMATCH", "FEEDBACK_INVALID", "RATE_LIMITED", "REVISION_CONFLICT", "INTERNAL_ERROR", "REQUEST_INVALID", "NOT_FOUND", "PERMISSION_DENIED")
        fun knownCode(value: String) = value in codes
        fun from(error: Exception, phase: String): TransferFailure {
            val raw = when (error) {
                is ApiException -> error.code
                is TransferProtocolException -> error.code
                is SocketTimeoutException, is UnknownHostException -> "NETWORK_UNAVAILABLE"
                is IOException -> "IO_WRITE_FAILED"
                else -> when (phase) { "index" -> "INDEX_INVALID"; "verifying" -> "PACKAGE_HASH_MISMATCH"; "installing" -> "ARCHIVE_UNSAFE"; else -> "INTERNAL_ERROR" }
            }
            val code = raw.takeIf { it in codes } ?: "INTERNAL_ERROR"
            val request = (error as? ApiException)?.requestId?.takeIf { it.matches(Regex("[A-Za-z0-9._-]{1,160}")) }.orEmpty()
            val copy = if (error is ApiException || error is TransferProtocolException) error.message ?: "资源操作失败，请重试" else when (phase) {
                "index" -> "资源清单未通过检查，请刷新版本后重试"
                "verifying" -> "下载文件未通过完整校验，可信分块已保留"
                "installing" -> "游戏资源准备失败，原有安装与存档保留"
                else -> "资源操作未完成，已有可信进度保留，可重试"
            }
            val permanent = error is TransferProtocolException && error.permanent || error is ApiException && error.status in listOf(400, 401, 403, 404, 409, 410, 422) || code in setOf("INDEX_INVALID", "ARCHIVE_UNSAFE", "CHUNK_HASH_MISMATCH", "PACKAGE_HASH_MISMATCH")
            return TransferFailure(code, phase, request, copy, permanent)
        }
    }
}
