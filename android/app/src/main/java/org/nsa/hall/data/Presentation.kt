package org.nsa.hall.data

/** Shared player actions. The final policy/integrity checks still run at use. */
data class InstalledAction(val action: String, val label: String)
fun installedAction(active: String, state: String?, blocked: Boolean, moduleAvailable: Boolean = true): InstalledAction = when {
    active.isBlank() -> InstalledAction("detail", "查看游戏")
    blocked -> InstalledAction("manage", "查看版本恢复方案")
    !moduleAvailable -> InstalledAction("app-update", "需要更新 App")
    state != "ready" -> InstalledAction("repair", "资源需要修复")
    else -> InstalledAction("play", "继续游戏")
}

data class TaskPresentation(val label: String, val pause: Boolean, val cancel: Boolean, val terminal: Boolean)
fun taskPresentation(state: String, intent: String = "run"): TaskPresentation {
    val terminal = state in setOf("completed", "cancelled", "failed")
    val label = when {
        intent == "cancel" && state != "cancelled" && state != "completed" -> "正在取消并清理"
        intent == "pause" && !terminal -> "已主动暂停"
        else -> when (state) {
            "queued" -> "排队中"; "downloading" -> "正在下载"; "verifying" -> "正在校验文件"
            "installing" -> "正在解包与安装"; "paused" -> "已暂停"; "system_paused" -> "等待手动继续"
            "waiting" -> "等待条件恢复"; "completed" -> "准备完成"; "failed" -> "准备失败"
            "cancelled" -> "已取消"; else -> "正在准备"
        }
    }
    return TaskPresentation(label, intent == "run" && state in setOf("queued", "downloading"), state !in setOf("completed", "cancelled") && intent != "cancel", terminal)
}

fun transferFailureCategory(phase: String, code: String): String = when (code) {
    "CHUNK_HASH_MISMATCH", "PACKAGE_HASH_MISMATCH", "FILE_HASH_MISMATCH", "MANIFEST_SIGNATURE_INVALID", "INDEX_INVALID" -> "hash"
    "STORAGE_INSUFFICIENT" -> "storage"
    else -> when (phase) { "verifying" -> "hash"; "installing" -> "install"; else -> "transfer" }
}
