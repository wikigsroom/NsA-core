package org.nsa.hall.transfer

import java.io.File
import kotlinx.coroutines.runBlocking
import org.json.JSONArray
import org.json.JSONObject
import org.nsa.hall.data.*

fun main(args: Array<String>) = runBlocking {
    val root = File(args.single()).apply { mkdirs() }
    val r = HallRepository(root)
    val dao = r.dao
    val health = ContentHealth(r)
    dao.games["game"] = GameRecord("game", "C")
    for ((index, id) in listOf("A", "B", "C").withIndex()) {
        val manifest = JSONObject().put("_verified_sha256", id.repeat(64)).put("save", JSONObject().put("compatibility_group", "group"))
        dao.putInstall(InstallRecord("game", id, manifest.toString(), healthy = true, installed = index.toLong() + 1))
        dao.putFact(Fact("content-health:game:$id", JSONObject().put("player_confirmed_operable", true).put("manifest_sha256", id.repeat(64)).put("app_build_id", "app-A").put("registry_sha256", "registry-A").toString()))
    }
    val results = JSONObject()
    results.put("scope", "Compiles unchanged production ContentHealth.kt; Room, Android context, DAO and external validation are isolated stubs. Not a device test, durability test, policy/signature validation or save-compatibility certification.")
    results.put("initial_active", "C")
    val first = health.rollbackCandidate("game")!!.releaseId
    check(first == "B")
    results.put("first_rollback_candidate", first)
    dao.games["game"]!!.activeRelease = first
    val second = health.rollbackCandidate("game")!!.releaseId
    results.put("second_rollback_candidate", second)
    results.put("older_A_still_installed", dao.install("game", "A") != null)
    results.put("monotonic_older_expected", "A")
    results.put("monotonic_older_requirement_holds", second == "A")
    check(second == "C")
    dao.games["game"]!!.activeRelease = "C"
    r.invalid += "B"
    results.put("invalid_B_skipped_to", health.rollbackCandidate("game")!!.releaseId)
    check(health.rollbackCandidate("game")!!.releaseId == "A")
    r.invalid.clear()
    r.cancelValidation = true
    var cancellationPropagated = false
    try { health.rollbackCandidate("game") } catch (_: kotlinx.coroutines.CancellationException) { cancellationPropagated = true }
    check(cancellationPropagated)
    results.put("cancellation_propagated", cancellationPropagated)
    r.cancelValidation = false
    for (id in listOf("A", "B", "C")) { val directory = r.releaseRoot("game", id).apply { mkdirs() }; File(directory, "payload").writeText(id) }
    // A third older copy is referenced by the save index and must survive collection.
    dao.putFact(Fact("save-index:game", JSONObject().put("source_release_id", "A").put("compatibility_group", "group").toString()))
    check(health.collect("game") == 0L)
    results.put("all_save_and_rollback_references_retained", listOf("A", "B", "C").all { dao.install("game", it) != null && r.releaseRoot("game", it).isDirectory })
    dao.deleteFact("save-index:game")
    dao.trace.clear()
    check(health.collect("game") == 1L)
    results.put("unreferenced_A_collected", dao.install("game", "A") == null && !r.releaseRoot("game", "A").exists())
    results.put("active_C_and_rollback_B_retained", listOf("B", "C").all { dao.install("game", it) != null && r.releaseRoot("game", it).isDirectory })
    results.put("collection_trace", JSONArray(dao.trace))
    val out = File(root.parentFile, "result.json")
    out.writeText(results.toString(2))
    println(results.toString(2))
}
