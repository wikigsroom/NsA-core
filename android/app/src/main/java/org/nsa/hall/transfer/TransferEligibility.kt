package org.nsa.hall.transfer

import org.nsa.hall.data.TransferRecord

/** Used for execution and FIFO admission; a label alone is not eligibility. */
fun transferBlockers(row: TransferRecord, wifiOnly: Boolean, validatedNetwork: Boolean, freeWifiOrEthernet: Boolean,
    gameRunning: Boolean, now: Long, enoughSpace: Boolean = true): List<String> = buildList {
    if (!validatedNetwork) add("network")
    if (wifiOnly && !freeWifiOrEthernet && !row.cellularApproved) add("cellular_consent")
    if (gameRunning) add("game_running")
    if (row.retryAt > now) add("retry_after")
    if (!enoughSpace) add("storage")
}
