package org.nsa.hall.transfer

import android.app.job.JobParameters
import android.app.job.JobService
import android.os.Build
import androidx.annotation.RequiresApi
import kotlinx.coroutines.*
import org.nsa.hall.HallApplication

/** Never perform I/O on the JobService main-thread callbacks. */
@RequiresApi(34)
class TransferJobService : JobService() {
    private data class Running(val parameters: JobParameters, val task: String, val generation: Long, @Volatile var stopped: Boolean = false, @Volatile var reason: Int = 0, var job: Job? = null)
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val active = mutableMapOf<Int, Running>()
    private val repository get() = (application as HallApplication).repository
    override fun onStartJob(params: JobParameters): Boolean {
        if (!params.isUserInitiatedJob) return false
        val task = params.extras.getString("task_id") ?: return false
        val generation = params.extras.getLong("generation", -1)
        if (generation <= 0) return false
        val running = Running(params, task, generation)
        active[params.jobId] = running
        // Required even while the database/lease is being opened; each job has
        // its own notification identity, removed by JobScheduler at completion.
        try { setNotification(params, params.jobId, transferNotification(this, task, "正在恢复这项下载"), JOB_END_NOTIFICATION_POLICY_REMOVE) }
        catch (_: Exception) {
            running.stopped = true
            running.job = scope.launch(Dispatchers.IO) { repository.dao.systemPauseTransfer(task, generation, "下载通知暂不可用，请检查通知设置后继续") }
            active.remove(params.jobId)
            return false
        }
        running.job = scope.launch {
            var retry = false
            try {
                val row = withContext(Dispatchers.IO) { repository.dao.transfer(task) }
                if (row == null || row.commandGeneration != generation || row.intent != "run") return@launch
                repository.observeScheduledTransfer(task, generation)
                retry = TransferRunner(repository, { running.stopped }, { id, expectedGeneration, text ->
                    withContext(Dispatchers.Main) {
                        if (!running.stopped && expectedGeneration == running.generation && active[params.jobId] === running) setNotification(params, params.jobId, transferNotification(this@TransferJobService, id, text), JOB_END_NOTIFICATION_POLICY_REMOVE)
                    }
                }, params.network).run(task, generation)
            } catch (error: CancellationException) { throw error }
            catch (_: Exception) { withContext(Dispatchers.IO) { repository.dao.systemPauseTransfer(task, generation, "系统无法继续下载，请点击继续") } }
            finally {
                if (running.stopped) withContext(NonCancellable + Dispatchers.IO) { withTimeoutOrNull(2000) {
                    if (running.reason == JobParameters.STOP_REASON_CONSTRAINT_CONNECTIVITY) {
                        val row = repository.dao.transfer(task)
                        if (row != null) repository.dao.transferProgress(task, "waiting", row.bytes, "[\"network\"]", "系统等待网络恢复", generation)
                    } else repository.dao.systemPauseTransfer(task, generation, "系统已停止下载（${running.reason}）；可信分块已保留，请点击继续")
                } }
                if (active[params.jobId] === running) {
                    active.remove(params.jobId)
                    if (!running.stopped) jobFinished(params, retry)
                }
            }
        }
        return true
    }
    override fun onStopJob(params: JobParameters): Boolean {
        val running = active[params.jobId] ?: return false
        if (running.generation != params.extras.getLong("generation", -1)) return false
        running.stopped = true; running.reason = params.stopReason
        running.job?.cancel()
        return params.stopReason == JobParameters.STOP_REASON_CONSTRAINT_CONNECTIVITY
    }
    override fun onDestroy() {
        active.values.forEach { it.stopped = true }
        scope.cancel()
        super.onDestroy()
    }
}
