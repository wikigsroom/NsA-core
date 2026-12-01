package org.nsa.hall.transfer

import android.content.Context
import android.content.pm.ServiceInfo
import android.os.Build
import androidx.work.CoroutineWorker
import androidx.work.ForegroundInfo
import androidx.work.WorkerParameters
import kotlinx.coroutines.*
import org.nsa.hall.HallApplication

/** API 31-33 only. API 34+ long transfers are never silently sent to an FGS. */
class TransferWorker(context: Context, parameters: WorkerParameters) : CoroutineWorker(context, parameters) {
    private val repository = (context.applicationContext as HallApplication).repository
    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        if (Build.VERSION.SDK_INT >= 34) return@withContext Result.success()
        val generations = mutableMapOf<String, Long>()
        try {
            val snapshot = repository.scheduledTransferSnapshot()
            if (snapshot.isEmpty()) return@withContext Result.success()
            snapshot.forEach { generations[it.id] = it.commandGeneration }
            setForeground(ForegroundInfo(1001, transferNotification(applicationContext, "", "准备游戏下载"), ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC))
            snapshot.forEach { repository.observeScheduledTransfer(it.id, it.commandGeneration) }
            val retry = TransferRunner(repository, { isStopped }, { id, generation, text ->
                generations[id] = generation
                setForeground(ForegroundInfo(1001, transferNotification(applicationContext, id, text), ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC))
            }).run()
            if (retry) Result.retry() else Result.success()
        } catch (error: CancellationException) {
            withContext(NonCancellable) { withTimeoutOrNull(2000) {
                generations.forEach { (id, generation) -> repository.dao.systemPauseTransfer(id, generation, "系统已停止下载（$stopReason），请点击继续") }
            } }
            throw error
        } catch (_: Exception) {
            generations.forEach { (id, generation) -> repository.dao.systemPauseTransfer(id, generation, "系统暂时无法启动下载，请点击继续") }
            // A newer explicit successor appended while this worker ran must
            // not inherit an old foreground-start rejection as chain failure.
            Result.success()
        }
    }
}

fun formatBytes(bytes: Long): String = when {
    bytes >= 1024L * 1024 * 1024 -> "%.1f GB".format(bytes.toDouble() / (1024 * 1024 * 1024))
    bytes >= 1024L * 1024 -> "%.1f MB".format(bytes.toDouble() / (1024 * 1024))
    bytes >= 1024 -> "%.1f KB".format(bytes.toDouble() / 1024)
    else -> "$bytes B"
}
