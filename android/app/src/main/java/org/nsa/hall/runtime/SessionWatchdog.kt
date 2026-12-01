package org.nsa.hall.runtime

/** Monotonic time only; startup without PREPARED has the same bounded watchdog. */
internal fun sessionUnresponsive(now: Long, connectedAt: Long, lastAccepted: Long): Boolean =
    now - maxOf(connectedAt, lastAccepted) >= 60_000L
