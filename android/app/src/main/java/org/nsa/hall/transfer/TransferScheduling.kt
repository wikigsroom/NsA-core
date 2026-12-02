package org.nsa.hall.transfer

import android.app.Notification
import android.app.PendingIntent
import android.app.job.JobInfo
import android.app.job.JobScheduler
import android.content.*
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.os.Build
import android.os.PersistableBundle
import androidx.activity.ComponentActivity
import androidx.annotation.RequiresApi
import androidx.core.app.NotificationCompat
import androidx.lifecycle.Lifecycle
import androidx.room.withTransaction
import androidx.work.*
import kotlinx.coroutines.*
import org.json.JSONObject
import org.nsa.hall.HallApplication
import org.nsa.hall.MainActivity
import org.nsa.hall.R
import org.nsa.hall.data.*
import java.time.Duration

/** A distinct persisted job per task prevents an A-finished/B-enqueued race. */
class TransferScheduling(private val repository: HallRepository) {
    @RequiresApi(34)
    private fun scheduler(): JobScheduler = repository.context.getSystemService(JobScheduler::class.java).forNamespace("nsa-content")
    suspend fun submit(id: String, source: ComponentActivity?) {
        if (Build.VERSION.SDK_INT < 34) { wakeLegacy(); return }
        val row = repository.dao.transfer(id) ?: return
        if (row.intent != "run" || row.state in setOf("completed", "cancelled", "failed")) return
        val jobId = repository.database.withTransaction {
            repository.dao.fact("uidt-job:$id")?.value?.toInt() ?: run {
                val next = Math.addExact(repository.dao.fact("uidt-counter")?.value?.toInt() ?: 10000, 1)
                require(next > 10000)
                repository.dao.putFact(Fact("uidt-counter", next.toString()))
                repository.dao.putFact(Fact("uidt-job:$id", next.toString()))
                next
            }
        }
        // Record the entire submitted sibling set. Task Manager can kill the
        // process without any onStopJob callback, including queued siblings.
        repository.dao.putFact(Fact("uidt-submission:$id", JSONObject().put("generation", row.commandGeneration).put("state", "submitted").toString()))
        val success = withContext(Dispatchers.Main) {
            try {
                val jobs = scheduler()
                if (source == null || !source.lifecycle.currentState.isAtLeast(Lifecycle.State.RESUMED) || !jobs.canRunUserInitiatedJobs()) false
                else {
                    val wifiOnly = repository.preferences.get().wifiOnly && !row.cellularApproved
                    val network = NetworkRequest.Builder().addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET).apply {
                        if (wifiOnly) addCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
                    }.build()
                    val extras = PersistableBundle().apply { putString("task_id", id); putLong("generation", row.commandGeneration) }
                    val manifest = JSONObject(row.manifest)
                    val total = listOf("archive", "file_index", "chunk_index").fold(0L) { value, key -> Math.addExact(value, manifest.getJSONObject(key).getString("bytes").toLong()) }
                    val info = JobInfo.Builder(jobId, ComponentName(repository.context, TransferJobService::class.java))
                        .setUserInitiated(true).setRequiredNetwork(network).setExtras(extras)
                        .setEstimatedNetworkBytes((total - row.bytes).coerceAtLeast(1), 0)
                        .setBackoffCriteria(10_000, JobInfo.BACKOFF_POLICY_EXPONENTIAL).build()
                    jobs.schedule(info) == JobScheduler.RESULT_SUCCESS
                }
            } catch (_: Exception) { false }
        }
        if (!success) repository.dao.systemPauseTransfer(id, row.commandGeneration, "系统暂未接受下载任务；请保持大厅可见后点击继续")
    }
    fun wakeLegacy() {
        if (Build.VERSION.SDK_INT >= 34) return
        val work = OneTimeWorkRequestBuilder<TransferWorker>().setBackoffCriteria(BackoffPolicy.EXPONENTIAL, Duration.ofSeconds(10)).build()
        WorkManager.getInstance(repository.context).enqueueUniqueWork("content-transfer", ExistingWorkPolicy.APPEND_OR_REPLACE, work)
    }
    suspend fun cancelJob(id: String) {
        if (Build.VERSION.SDK_INT >= 34) repository.dao.fact("uidt-job:$id")?.value?.toInt()?.let { scheduler().cancel(it) }
    }
    suspend fun recoverColdStart(delivered: Map<String, Long> = emptyMap()) {
        repository.dao.allTransfers().forEach { row ->
            // Proof belongs to this task/generation. Delivery of B cannot
            // conceal orphan A, or prove that a newer A generation was sent.
            if (delivered[row.id] == row.commandGeneration) return@forEach
            // Covers migrated WorkManager rows and a death between durable
            // enqueue and scheduler submission, not just rows with a marker.
            if (repository.dao.systemPauseTransfer(row.id, row.commandGeneration, "上次下载被系统中断；可信分块已保留，请点击继续") == 1) cancelJob(row.id)
        }
    }
    fun cleanup() {
        WorkManager.getInstance(repository.context).enqueueUniqueWork("transfer-cleanup", ExistingWorkPolicy.APPEND_OR_REPLACE, OneTimeWorkRequestBuilder<MaintenanceWorker>().build())
    }
}

data class TransferNotice(val taskId: String, val state: String, val intent: String, val title: String, val text: String)
fun transferNotice(row: TransferRecord, gameName: String): TransferNotice {
    val phase = taskPresentation(row.state, row.intent)
    val version = runCatching { JSONObject(row.manifest).optString("game_version") }.getOrDefault("")
    val identity = listOf(gameName, version).filter(String::isNotBlank).joinToString(" · ")
    val bytes = if (row.state == "downloading") " · ${formatBytes(row.bytes)} / ${formatBytes(row.total)}" else ""
    return TransferNotice(row.id, row.state, row.intent, identity.ifBlank { "游戏资源" }, phase.label + bytes)
}
fun transferNotification(context: Context, taskId: String, text: String): Notification = transferNotification(context, TransferNotice(taskId, "queued", "run", "游戏资源", text))
fun transferNotification(context: Context, notice: TransferNotice): Notification {
    val taskId = notice.taskId
    val phase = taskPresentation(notice.state, notice.intent)
    val open = Intent(context, MainActivity::class.java).setAction("org.nsa.hall.OPEN_TRANSFER").setData(android.net.Uri.parse("nsa://transfer/$taskId"))
        .putExtra("transfer_id", taskId).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT)
    val content = PendingIntent.getActivity(context, 0, open, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
    val builder = NotificationCompat.Builder(context, "downloads").setSmallIcon(R.drawable.ic_launcher)
        .setContentTitle("NsA · " + notice.title).setContentText(notice.text).setStyle(NotificationCompat.BigTextStyle().bigText(notice.text)).setContentIntent(content).setOngoing(!phase.terminal).setAutoCancel(phase.terminal).setOnlyAlertOnce(true)
    if (taskId.isNotEmpty()) buildList { if (phase.pause) add("pause" to "暂停"); if (phase.cancel) add("cancel" to "取消") }.forEach { (command, title) ->
        val pending = if (command == "cancel") {
            val confirmation = Intent(open).setData(android.net.Uri.parse("nsa://transfer/$taskId/cancel")).putExtra("transfer_action", "cancel")
            PendingIntent.getActivity(context, 0, confirmation, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        } else {
            val intent = Intent(context, TransferActionReceiver::class.java).setAction(command).setData(android.net.Uri.parse("nsa://transfer/$taskId/$command")).putExtra("transfer_id", taskId)
            PendingIntent.getBroadcast(context, 0, intent, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        }
        builder.addAction(0, title, pending)
    }
    return builder.build()
}

/** A resume always opens the hall first; a receiver never fabricates UIDT eligibility. */
class TransferActionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val id = intent.getStringExtra("transfer_id") ?: return
        val action = intent.action?.takeIf { it == "pause" } ?: return
        val result = goAsync()
        CoroutineScope(SupervisorJob() + Dispatchers.IO).launch {
            try { withTimeout(8000) { (context.applicationContext as HallApplication).repository.transferAction(id, action) } }
            catch (_: Exception) { /* The durable command is reconciled on the next hall entry. */ }
            finally { result.finish() }
        }
    }
}
