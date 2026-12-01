package org.nsa.hall.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import org.nsa.hall.data.objects
import org.nsa.hall.security.readBounded
import org.nsa.hall.security.sha256

@Composable
fun OfflineNotices() {
    val context = LocalContext.current
    val catalogue by produceState<JSONObject?>(null) { value = withContext(Dispatchers.IO) { runCatching { JSONObject(context.assets.open("notices/index.json").use { String(it.readBounded(1024 * 1024), Charsets.UTF_8) }) }.getOrNull() } }
    var selected by remember { mutableStateOf<JSONObject?>(null) }
    val component = selected
    if (component == null) LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item { Text("开源组件许可", style = MaterialTheme.typography.headlineSmall); Text("以下内容随 App 保存，可离线查看。游戏内容具有各自的授权。") }
        if (catalogue == null) item { Text("正在读取本地许可清单；若持续不可用，请检查应用安装是否完整。") }
        items(catalogue?.getJSONArray("components")?.objects().orEmpty()) { item ->
            OutlinedButton(onClick = { selected = item }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(item.getString("name")) }
        }
    } else {
        val content by produceState("正在读取许可…", component) {
            value = withContext(Dispatchers.IO) { runCatching {
                component.getJSONArray("texts").objects().joinToString("\n\n────────\n\n") { text ->
                    val path = text.getString("path"); require(path.startsWith("texts/") && ".." !in path.split('/'))
                    val raw = context.assets.open("notices/$path").use { it.readBounded(1024 * 1024 + 1) }
                    require(raw.size <= 1024 * 1024 && sha256(raw) == text.getString("sha256"))
                    text.getString("source") + "\n\n" + String(raw, Charsets.UTF_8)
                }
            }.getOrElse { "许可文本缺失或校验失败，请修复应用安装。" } }
        }
        Column(Modifier.fillMaxSize().padding(16.dp)) {
            TextButton(onClick = { selected = null }, modifier = Modifier.heightIn(min = 48.dp)) { Text("返回组件列表") }
            Text(component.getString("name"), style = MaterialTheme.typography.titleMedium)
            SelectionContainer { Text(content, modifier = Modifier.fillMaxWidth().verticalScroll(rememberScrollState())) }
        }
    }
}
