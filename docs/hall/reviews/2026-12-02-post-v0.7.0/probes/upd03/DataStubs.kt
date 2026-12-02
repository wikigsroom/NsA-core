package org.nsa.hall.data

import java.io.File
import kotlinx.coroutines.sync.Mutex
import org.json.JSONArray

data class Fact(val key: String, val value: String)
data class GameRecord(val id: String, var activeRelease: String)
data class InstallRecord(val gameId: String, val releaseId: String, val manifest: String, val state: String = "ready", val healthy: Boolean = false, val installed: Long = 0)
data class SessionRecord(val id: String, val gameId: String, val releaseId: String, val state: String, val error: String = "", val saveSeq: Long = 0)
data class Diagnostic(val payload: String)
class DatabaseStub
class ContextStub(val filesDir: File)
class TrustStub(val appBuildId: String = "app-A", val registryHash: String = "registry-A")

class DaoStub {
    val games = mutableMapOf<String, GameRecord>()
    val records = mutableMapOf<String, InstallRecord>()
    val facts = mutableMapOf<String, Fact>()
    val trace = mutableListOf<String>()
    suspend fun game(id: String) = games[id]
    suspend fun install(game: String, release: String) = records["$game:$release"]
    suspend fun installs(game: String) = records.values.filter { it.gameId == game }
    suspend fun fact(key: String) = facts[key]
    suspend fun putFact(fact: Fact) { facts[fact.key] = fact }
    suspend fun deleteFact(key: String) { facts.remove(key) }
    suspend fun putInstall(record: InstallRecord) { records["${record.gameId}:${record.releaseId}"] = record; trace += "put:${record.releaseId}:${record.state}:${record.healthy}" }
    suspend fun deleteInstall(game: String, release: String) { records.remove("$game:$release"); trace += "delete:$release" }
    suspend fun activeTransfer(game: String): Any? = null
    suspend fun session(id: String): SessionRecord? = null
    suspend fun sessionDiagnostic(id: String): Diagnostic? = null
}

class HallRepository(root: File) {
    val dao = DaoStub()
    val trust = TrustStub()
    val context = ContextStub(root)
    val database = DatabaseStub()
    val operationLock = Mutex()
    val invalid = mutableSetOf<String>()
    var cancelValidation = false
    suspend fun requireIdle() {}
    suspend fun validateInstalledUnderOperationLock(record: InstallRecord, full: Boolean = false) {
        if (cancelValidation) throw kotlinx.coroutines.CancellationException("probe-cancel")
        require(record.releaseId !in invalid) { "probe-invalid" }
        dao.trace += "validate:${record.releaseId}:$full"
    }
    fun saveRoot(game: String) = File(context.filesDir, "players/local/saves/$game/committed")
    fun releaseRoot(game: String, release: String) = File(context.filesDir, "content/$game/versions/$release")
}

fun JSONArray.objects() = (0 until length()).map { getJSONObject(it) }
