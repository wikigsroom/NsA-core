package org.nsa.hall.transfer

import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.nsa.hall.HallApplication
import org.nsa.hall.runtime.RuntimeLease

/** Local retention runs when Android schedules it; it never uploads log files. */
class MaintenanceWorker(context: Context, parameters: WorkerParameters) : CoroutineWorker(context, parameters) {
    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        val repository = (applicationContext as HallApplication).repository
        val lease = TransferLease.acquire(repository.context.filesDir) ?: return@withContext Result.retry()
        var logsComplete = true
        lease.use {
            // A periodic maintenance wake-up is not a user reopening the hall.
            repository.initialize(transferDelivery = true)
            repository.operationLock.withLock {
                if (repository.dao.unfinished().isEmpty() && !RuntimeLease.held(repository.context.filesDir)) {
                    Installation(repository).recover()
                    repository.dao.allTransfers().filter { it.intent == "cancel" && it.state !in listOf("completed", "cancelled") }.forEach { Installation(repository).cancel(it.id) }
                    logsComplete = repository.trimSessionLogs().complete
                }
            }
        }
        if (!logsComplete || repository.dao.allTransfers().any { it.intent == "cancel" && it.state !in listOf("completed", "cancelled") }) Result.retry() else Result.success()
    }
}
