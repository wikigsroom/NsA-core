package org.nsa.hall.runtime

/** Focus gain cannot clear a user pause or an interruption acknowledgement. */
internal class PlaybackGate {
    var resumed = false; private set
    var audioGranted = false; private set
    var interrupted = false; private set
    var userPaused = false; private set
    var closed = false; private set
    val canRun get() = resumed && audioGranted && !interrupted && !userPaused && !closed
    fun lifecycle(value: Boolean) { resumed = value; if (!value) interrupted = true }
    fun focus(value: Boolean) { audioGranted = value; if (!value) interrupted = true }
    fun pause() { userPaused = true }
    fun interrupt() { interrupted = true }
    fun continueByUser() { if (resumed && !closed) { userPaused = false; interrupted = false } }
    fun close() { closed = true }
}
