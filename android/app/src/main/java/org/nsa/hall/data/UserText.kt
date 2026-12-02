package org.nsa.hall.data

import java.text.Normalizer

fun searchKey(text: String): String = android.icu.lang.UCharacter.foldCase(Normalizer.normalize(text, Normalizer.Form.NFKC).trim(), true)
fun codePoints(text: String): Int = text.codePointCount(0, text.length)
fun limitCodePoints(text: String, maximum: Int): String = if (codePoints(text) <= maximum) text else text.substring(0, text.offsetByCodePoints(0, maximum))

fun feedbackDescriptionError(text: String): String = if (codePoints(text.trim()) in 10..2000) "" else "请填写 10–2000 个字符的问题描述"
