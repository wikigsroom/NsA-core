package org.nsa.hall

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.nsa.hall.data.CatalogueBinding
import org.nsa.hall.data.restoreCatalogueContext
import org.nsa.hall.runtime.PlaybackGate
import org.nsa.hall.runtime.sessionUnresponsive
import org.nsa.hall.transfer.remainingStorageBudget
import org.nsa.hall.transfer.transferBlockers
import org.nsa.hall.data.TransferRecord

class DevelopmentRoundTest {
    @Test fun queuedWifiTaskCannotBlockAnEligibleCellularTask() {
        val first = TransferRecord("first", "a", "r", "{}", state = "queued")
        val second = TransferRecord("second", "b", "r", "{}", cellularApproved = true)
        assertEquals(listOf("cellular_consent"), transferBlockers(first, true, true, false, false, 100))
        assertTrue(transferBlockers(second, true, true, false, false, 100).isEmpty())
        assertTrue(transferBlockers(first, true, true, true, false, 100).isEmpty())
        assertEquals(listOf("retry_after"), transferBlockers(first.copy(retryAt = 200), true, true, true, false, 100))
        assertTrue("game_running" in transferBlockers(second, false, true, false, true, 100))
        assertTrue("storage" in transferBlockers(first, true, true, true, false, 100, false))
    }
    @Test fun failedSubmittedSearchSurvivesMainProcessReconstructionWithoutOldResults() {
        val endpoint = "https://catalogue.test"
        val old = CatalogueBinding(endpoint, "first", "puzzle").json().put("items", JSONArray().put(JSONObject().put("game_id", "old"))).put("next_cursor", "old-cursor")
        val submitted = CatalogueBinding(endpoint, "second", "adventure").json()
        val restored = restoreCatalogueContext(endpoint, submitted, old)
        assertEquals("second", restored.getString("query")); assertEquals("adventure", restored.getString("genre"))
        assertFalse(restored.has("items")); assertFalse(restored.has("next_cursor"))
        val endpointChanged = restoreCatalogueContext("https://other.test", submitted, old)
        assertEquals("", endpointChanged.getString("query")); assertFalse(endpointChanged.has("items"))
        assertEquals("old-cursor", restoreCatalogueContext(endpoint, null, old).getString("next_cursor"))
    }
    @Test fun watchdogCoversNoPreparedAndNoHeartbeatWithinSixtySeconds() {
        assertFalse(sessionUnresponsive(59_999, 0, 0)); assertTrue(sessionUnresponsive(60_000, 0, 0))
        assertFalse(sessionUnresponsive(70_000, 5_000, 20_000)); assertTrue(sessionUnresponsive(80_000, 5_000, 20_000))
    }
    @Test fun focusGainCannotClearUserPauseOrBackgroundInterruption() {
        val gate = PlaybackGate()
        gate.focus(true); assertFalse(gate.canRun)
        gate.lifecycle(true); assertTrue(gate.canRun)
        gate.pause(); gate.focus(false); gate.focus(true); assertFalse(gate.canRun)
        gate.continueByUser(); assertTrue(gate.canRun)
        gate.lifecycle(false); gate.focus(true); gate.continueByUser(); assertFalse(gate.canRun)
        gate.lifecycle(true); assertFalse(gate.canRun)
        gate.continueByUser(); assertTrue(gate.canRun)
        gate.close(); gate.focus(true); gate.continueByUser(); assertFalse(gate.canRun)
    }
    @Test fun zeroWorkingBudgetStillIncludesBothIndexesAndFinalCopyWithoutDoubleCharging() {
        val base = remainingStorageBudget(1000, 2000, 0, 400, 100)
        val afterIndexes = remainingStorageBudget(1000, 2000, 0, 400, 100, allocatedFileIndex = 400, allocatedChunkIndex = 100)
        assertEquals(500L, base - afterIndexes)
        val afterArchive = remainingStorageBudget(1000, 2000, 0, 400, 100, downloaded = 1000, allocatedFileIndex = 400, allocatedChunkIndex = 100)
        assertEquals(1000L, afterIndexes - afterArchive)
        val afterFinalIndex = remainingStorageBudget(1000, 2000, 0, 400, 100, downloaded = 1000, allocatedFileIndex = 400, allocatedChunkIndex = 100, allocatedFinalIndex = 400)
        assertEquals(400L, afterArchive - afterFinalIndex)
        assertTrue(afterArchive > 2L * 1024 * 1024 * 1024 + 2000 + 399)
        assertTrue(runCatching { remainingStorageBudget(Long.MAX_VALUE, Long.MAX_VALUE, 1, 1, 1) }.isFailure)
    }
}
