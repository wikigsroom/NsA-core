package org.nsa.hall.data

import org.json.JSONObject

/** Empty HTTP-200 results violate the frozen response contract. Partial results
 * remain permitted; no one-result-per-request or atomic visibility is implied. */
fun compatibilityEvaluations(value: JSONObject): List<JSONObject> {
    val rows = value.getJSONArray("evaluations").objects()
    require(rows.isNotEmpty() && rows.size <= 50 && rows.map { it.getString("release_id") }.distinct().size == rows.size) {
        "本次适配结果暂不可用，请刷新目录后重试"
    }
    rows.forEach { require(it.getJSONObject("compatibility").getString("status") in setOf("verified", "experimental", "unverified", "unsupported", "app_update_required")) { "适配结果格式不完整，请刷新目录后重试" } }
    return rows
}
