package org.nsa.hall.transfer

import org.nsa.hall.data.HallRepository

class Installation(private val repository: HallRepository) { fun hasPending(game: String) = false }
