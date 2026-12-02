package org.nsa.hall.data

import android.content.Context
import android.os.Build
import androidx.room.withTransaction
import androidx.work.*
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.BuildConfig
import org.nsa.hall.security.sha256
import java.time.Instant
import java.util.concurrent.TimeUnit
import java.util.UUID

/** Separate, explicit opt-in. Errors in optional observations never fail gameplay. */
class UsageObservations(private val repository: HallRepository) {
    companion object {
        private val consentLock = Mutex()
        private val uploads = ObservationUploadGate()
    }
    private suspend fun epoch(): String = repository.dao.fact("usage-generation")?.value ?: UUID.randomUUID().toString().also {
        repository.dao.putFact(Fact("usage-generation", it))
    }
    suspend fun consent(enabled: Boolean) = consentLock.withLock {
        repository.preferences.boolean("usageMetrics", enabled)
        if (!enabled) {
            uploads.withdraw()
            WorkManager.getInstance(repository.context).cancelUniqueWork("usage-observations")
            WorkManager.getInstance(repository.context).cancelUniqueWork("usage-observations-periodic")
            repository.dao.deleteFacts("usage-%")
        } else { uploads.activate(epoch()); schedule() }
    }
    suspend fun resume() = consentLock.withLock {
        if (repository.preferences.get().usageMetrics) { uploads.activate(epoch()); schedule() }
    }
    private fun schedule() {
        val request = OneTimeWorkRequestBuilder<UsageObservationWorker>().setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
            .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS).build()
        WorkManager.getInstance(repository.context).enqueueUniqueWork("usage-observations", ExistingWorkPolicy.KEEP, request)
        // A final event can arrive while an existing one-time worker completes.
        // The opt-in periodic fallback prevents that bounded outbox being stranded.
        val periodic = PeriodicWorkRequestBuilder<UsageObservationWorker>(15, TimeUnit.MINUTES)
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()).build()
        WorkManager.getInstance(repository.context).enqueueUniquePeriodicWork("usage-observations-periodic", ExistingPeriodicWorkPolicy.KEEP, periodic)
    }
    suspend fun record(attempt: String, game: String, release: String, category: String, outcome: String, code: String = "") {
        try { consentLock.withLock {
            if (!repository.preferences.get().usageMetrics || release.isBlank()) return
            val generation = epoch()
            val id = sha256("usage-v2:$generation:$attempt:$category:$outcome:$code".toByteArray()).take(32)
            if (repository.dao.fact("usage-seen:$id") != null) return
            val capability = repository.capability()
            val gpu = capability.optString("gpu_family").lowercase().let { when { "adreno" in it -> "adreno"; "mali" in it -> "mali"; it.isBlank() -> "unknown"; else -> "other" } }
            val ram = capability.optString("ram_bytes").toLongOrNull()?.let { when { it < 6L * 1024 * 1024 * 1024 -> "under6"; it <= 8L * 1024 * 1024 * 1024 -> "6to8"; else -> "8plus" } } ?: "unknown"
            val page = when (capability.optString("page_size_bytes")) { "4096" -> "4k"; "16384" -> "16k"; "" -> "unknown"; else -> "other" }
            val api = when (Build.VERSION.SDK_INT) { in 31..32 -> "31-32"; in 33..34 -> "33-34"; else -> "35plus" }
            val event = JSONObject().put("event_id", id).put("attempt_id", sha256("$generation:$attempt".toByteArray()).take(32))
                .put("game_id", game).put("release_id", release).put("category", category).put("outcome", outcome)
                .put("app_version_code", BuildConfig.VERSION_CODE).put("app_build_id", repository.trust.appBuildId)
                .put("device_bucket", "$api:$gpu:$ram:$page").put("occurred_at", Instant.now().toString())
            if (org.nsa.hall.transfer.TransferFailure.knownCode(code)) event.put("code", code)
            repository.database.withTransaction {
                val now = System.currentTimeMillis()
                repository.dao.facts("usage-seen:%", 4096).filter { (it.value.toLongOrNull() ?: 0) < now - 7L * 86400000 }.forEach { repository.dao.deleteFact(it.key) }
                val queue = repository.dao.facts("usage-outbox:%", 129)
                if (queue.size < 128 && queue.sumOf { it.value.toByteArray().size } + event.toString().toByteArray().size <= 256 * 1024 && repository.dao.facts("usage-seen:%", 4096).size < 4096) {
                    repository.dao.putFact(Fact("usage-outbox:$id", event.toString()))
                    repository.dao.putFact(Fact("usage-seen:$id", now.toString()))
                }
            }
            schedule()
        } } catch (error: CancellationException) { throw error } catch (_: Exception) { /* Optional, bounded sample loss. */ }
    }
    suspend fun transfer(id: String, category: String, outcome: String, code: String = "") {
        try {
            val row = repository.dao.transfer(id) ?: return
            record("${row.id}:${row.commandGeneration}:${row.failures}", row.gameId, row.releaseId, category, outcome, code)
        } catch (error: CancellationException) { throw error } catch (_: Exception) { /* Optional observation only. */ }
    }
    suspend fun flush(): Boolean {
        val batch = consentLock.withLock {
            if (!repository.preferences.get().usageMetrics) return true
            val generation = epoch()
            val queue = repository.dao.facts("usage-outbox:%", 50)
            val events = queue.filter { Instant.parse(JSONObject(it.value).getString("occurred_at")).toEpochMilli() >= System.currentTimeMillis() - 7L * 86400000 }
            (queue - events.toSet()).forEach { repository.dao.deleteFact(it.key) }
            if (events.isEmpty()) return true
            uploads.activate(generation)
            generation to events
        }
        val (generation, events) = batch
        val flight = UUID.randomUUID().toString()
        try {
            val response = repository.api.request("/v1/observations", JSONObject().put("consent", true).put("consent_version", "usage-v1")
                .put("events", JSONArray(events.map { JSONObject(it.value) })), beforeCall = { call ->
                    uploads.register(flight, generation, call::cancel)
                })
            require(response.getInt("accepted") + response.getInt("duplicates") + response.getInt("discarded") == events.size)
            return consentLock.withLock {
                if (!repository.preferences.get().usageMetrics || repository.dao.fact("usage-generation")?.value != generation) return@withLock true
                events.forEach { if (repository.dao.fact(it.key)?.value == it.value) repository.dao.deleteFact(it.key) }
                repository.dao.facts("usage-outbox:%", 1).isEmpty()
            }
        } finally { uploads.finish(flight) }
    }
}

class UsageObservationWorker(context: Context, parameters: WorkerParameters) : CoroutineWorker(context, parameters) {
    override suspend fun doWork(): Result = try {
        val repository = HallRepository(applicationContext)
        try { if (UsageObservations(repository).flush()) Result.success() else Result.retry() } finally { repository.database.close() }
    } catch (error: CancellationException) { throw error } catch (_: Exception) { if (runAttemptCount >= 5) Result.failure() else Result.retry() }
}
