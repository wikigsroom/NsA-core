package org.nsa.hall.data

/** Short synchronous consent boundary; never owns a network wait. */
class ObservationUploadGate {
    private var generation: String? = null
    private val flights = mutableMapOf<String, () -> Unit>()
    @Synchronized fun activate(value: String) {
        if (generation != value) { flights.values.forEach { it() }; flights.clear() }
        generation = value
    }
    @Synchronized fun withdraw() {
        generation = null
        flights.values.forEach { it() }; flights.clear()
    }
    @Synchronized fun register(id: String, epoch: String, cancel: () -> Unit): Boolean {
        if (generation != epoch) { cancel(); return false }
        flights.put(id, cancel)?.invoke()
        return true
    }
    @Synchronized fun finish(id: String) { flights.remove(id) }
}
