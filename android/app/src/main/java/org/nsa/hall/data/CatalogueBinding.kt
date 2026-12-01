package org.nsa.hall.data

import org.json.JSONObject

/** A cursor and its cached results belong to one submitted request, never a draft. */
data class CatalogueBinding(val endpoint: String, val query: String, val genre: String) {
    fun json() = JSONObject().put("endpoint", endpoint).put("query", query).put("genre", genre)
    companion object {
        fun read(value: JSONObject) = CatalogueBinding(value.optString("endpoint"), value.optString("query"), value.optString("genre"))
    }
}

fun restoreCatalogueContext(endpoint: String, submitted: JSONObject?, snapshot: JSONObject?): JSONObject {
    val intent = (submitted ?: snapshot)?.takeIf { it.optString("endpoint") == endpoint }
        ?: return CatalogueBinding(endpoint, "", "").json()
    val binding = CatalogueBinding.read(intent)
    return if (snapshot != null && CatalogueBinding.read(snapshot) == binding) JSONObject(snapshot.toString()) else binding.json()
}
