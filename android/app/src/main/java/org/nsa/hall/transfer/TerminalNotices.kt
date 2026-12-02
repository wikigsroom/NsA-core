package org.nsa.hall.transfer

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import org.json.JSONObject
import org.nsa.hall.data.Fact
import org.nsa.hall.data.HallRepository
import org.nsa.hall.data.TransferRecord

/** Terminal reminders have a different tagged identity from scheduler-owned
 * progress notifications, so UIDT/FGS teardown cannot remove the result. */
class TerminalNotices(private val repository: HallRepository) {
    companion object { private val lock = Mutex() }
    private fun key(id: String) = "terminal-notice:$id"
    suspend fun begin(row: TransferRecord) = lock.withLock {
        val old = repository.dao.fact(key(row.id))?.value?.let(::JSONObject)
        if (old?.optLong("generation") != row.commandGeneration) repository.dao.putFact(Fact(key(row.id),
            JSONObject().put("generation", row.commandGeneration).put("created_at", System.currentTimeMillis()).toString()))
    }
    suspend fun publish(id: String) = lock.withLock {
        val intent = repository.dao.fact(key(id))?.value?.let(::JSONObject) ?: return@withLock
        val row = repository.dao.transfer(id) ?: return@withLock
        if (intent.optLong("generation", -1) != row.commandGeneration || row.intent != "run") return@withLock
        if (row.state !in setOf("completed", "failed") || System.currentTimeMillis() - intent.getLong("created_at") !in 0..7L * 86400000) return@withLock
        if (intent.optString("delivered_state") == row.state && intent.optLong("delivered_generation") == row.commandGeneration) return@withLock
        val context = repository.context
        if (!repository.preferences.get().notifications || Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return@withLock
        val manager = NotificationManagerCompat.from(context)
        if (!manager.areNotificationsEnabled() || manager.getNotificationChannel("downloads")?.importance == android.app.NotificationManager.IMPORTANCE_NONE) return@withLock
        val name = repository.dao.game(row.gameId)?.summary?.let { JSONObject(it).optString("name") }.orEmpty()
        manager.notify("terminal:$id", 2001, transferNotification(context, transferNotice(row, name)))
        // If death occurs between notify and this receipt, the same tagged
        // identity is replaced, with onlyAlertOnce, rather than duplicated.
        repository.dao.putFact(Fact(key(id), intent.put("delivered_state", row.state).put("delivered_generation", row.commandGeneration).toString()))
    }
    suspend fun recover() {
        repository.dao.allTransfers().sortedByDescending { it.created }.take(32).forEach { runCatching { publish(it.id) } }
    }
}
