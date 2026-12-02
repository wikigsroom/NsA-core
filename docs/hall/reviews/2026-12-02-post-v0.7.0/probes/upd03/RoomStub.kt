package androidx.room

import org.nsa.hall.data.DatabaseStub

suspend fun <T> DatabaseStub.withTransaction(block: suspend () -> T): T = block()
