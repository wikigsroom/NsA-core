package org.nsa.hall

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.nsa.hall.data.ObservationUploadGate
import org.nsa.hall.runtime.PreparedNativeLibrary
import org.nsa.hall.security.sha256
import org.nsa.hall.transfer.collectSessionLogs
import org.nsa.hall.transfer.priorInstallations
import org.nsa.hall.data.InstallRecord
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class RecoveryResourceBoundaryTest {
    @get:Rule val temporary = TemporaryFolder()

    @Test fun repeatedRollbackNeverSelectsANewerInstallationAndTiesAreStable() {
        val a = InstallRecord("game", "A", "{}", installed = 1)
        val b = InstallRecord("game", "B", "{}", installed = 2)
        val c = InstallRecord("game", "C", "{}", installed = 2)
        val other = InstallRecord("other", "older", "{}", installed = 0)
        val all = listOf(c, a, other, b)
        assertEquals(listOf(b, a), priorInstallations(all, c))
        assertEquals(listOf(a), priorInstallations(all, b))
        assertTrue(priorInstallations(all, a).isEmpty())
    }

    @Test fun withdrawalCancelsRegisteredAndLateCallsWithoutWaitingForNetworkCompletion() {
        val gate = ObservationUploadGate(); val cancelled = AtomicInteger()
        gate.activate("first-consent")
        assertTrue(gate.register("sending", "first-consent") { cancelled.incrementAndGet() })
        val released = CountDownLatch(1)
        val thread = Thread { gate.withdraw(); released.countDown() }.apply { start() }
        assertTrue(released.await(2, TimeUnit.SECONDS)); thread.join()
        assertEquals(1, cancelled.get())
        assertFalse(gate.register("credential-refresh-finished", "first-consent") { cancelled.incrementAndGet() })
        gate.activate("second-consent")
        assertFalse(gate.register("old-worker", "first-consent") { cancelled.incrementAndGet() })
        assertTrue(gate.register("new-worker", "second-consent") { cancelled.incrementAndGet() })
        gate.finish("new-worker"); gate.withdraw()
        assertEquals(3, cancelled.get())
    }

    @Test fun replacingOneFlightsCallDoesNotCancelAnotherFlightOrResurrectItsOldEpoch() {
        val gate = ObservationUploadGate(); val old = AtomicInteger(); val current = AtomicInteger()
        gate.activate("a")
        gate.register("x", "a") { old.incrementAndGet() }
        gate.register("y", "a") { current.incrementAndGet() }
        gate.register("x", "a") { current.incrementAndGet() }
        assertEquals(1, old.get()); assertEquals(0, current.get())
        gate.activate("b")
        assertEquals(2, current.get())
        assertFalse(gate.register("late", "a") { old.incrementAndGet() })
        assertEquals(2, old.get())
    }

    @Test fun preparedLibraryRejectsChangedFilesAndOtherLaunchBindings() {
        val root = temporary.newFolder(); val library = File(root, "libnsa_test.so").apply { writeText("valid native fixture") }
        val hash = sha256(library)
        val prepared = PreparedNativeLibrary.prepare(root, library.name, hash)
        assertTrue(prepared.matches(root, library.name, hash))
        assertFalse(prepared.matches(root, library.name, "f".repeat(64)))
        library.appendText("changed")
        assertFalse(prepared.matches(root, library.name, hash))
        assertThrows(IllegalArgumentException::class.java) { PreparedNativeLibrary.prepare(root, "../libnsa_test.so", hash) }
        assertThrows(IllegalArgumentException::class.java) { PreparedNativeLibrary.prepare(root, library.name, hash) }
    }

    @Test fun failedDeletionRemainsInBudgetAndReceiptUntilItIsActuallyRemoved() {
        val root = temporary.newFolder(); val logs = File(root, "session/logs").apply { mkdirs() }
        val old = File(logs, "old.log").apply { writeBytes(ByteArray(80)); setLastModified(1) }
        val recent = File(logs, "recent.log").apply { writeBytes(ByteArray(60)) }
        val failed = collectSessionLogs(root, 70, delete = { it != old && it.delete() })
        assertFalse(failed.complete); assertFalse(failed.budgetSatisfied)
        assertEquals(1, failed.failedFiles); assertEquals(80L, failed.remainingBytes)
        assertEquals(60L, failed.deletedBytes); assertTrue(old.exists()); assertFalse(recent.exists())
        val retried = collectSessionLogs(root, 70)
        assertTrue(retried.complete); assertEquals(80L, retried.deletedBytes); assertEquals(0L, retried.remainingBytes)
    }
}
