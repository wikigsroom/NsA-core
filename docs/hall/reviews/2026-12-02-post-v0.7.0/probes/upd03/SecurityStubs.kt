package org.nsa.hall.security

import java.io.File
import java.io.InputStream
import java.security.MessageDigest
import org.json.JSONArray
import org.json.JSONObject

fun safeId(value: String) = value
fun sha256(bytes: ByteArray) = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }
suspend fun sha256Checked(file: File) = sha256(file.readBytes())
fun canonicalIndexBytes(files: JSONArray) = files.toString().toByteArray()
fun strictObject(bytes: ByteArray) = JSONObject(String(bytes))
fun InputStream.readBounded(limit: Int) = readNBytes(limit)
fun jsonEquivalent(a: Any?, b: Any?) = a.toString() == b.toString()
