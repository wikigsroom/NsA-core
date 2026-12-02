package org.nsa.hall.ui

import android.Manifest
import android.app.NotificationManager
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings as AndroidSettings
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import coil.compose.AsyncImage
import coil.imageLoader
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.withLock
import org.json.JSONObject
import org.nsa.hall.*
import org.nsa.hall.R
import org.nsa.hall.data.*
import org.nsa.hall.security.sha256
import org.nsa.hall.security.strings
import org.nsa.hall.transfer.*
import java.io.File
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

private val Bg = Color(0xFF101317)
private val Surface = Color(0xFF1B2128)
private val Raised = Color(0xFF242C35)
private val Accent = Color(0xFF81D8DF)
private val Secondary = Color(0xFF9EAAB5)
private val Border = Color(0xFF303943)
private val Warning = Color(0xFFE8C47E)
private val Error = Color(0xFFF0A6A6)
private val LocalCoversEnabled = staticCompositionLocalOf { true }
private val LocalBlockedVersions = staticCompositionLocalOf<Set<String>> { emptySet() }
@Composable private fun HallTheme(covers: Boolean, blocked: Set<String>, content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalCoversEnabled provides covers, LocalBlockedVersions provides blocked) {
        MaterialTheme(colorScheme = Palette, content = content)
    }
}
private val Palette = darkColorScheme(primary = Accent, onPrimary = Color(0xFF102226), primaryContainer = Color(0xFF28434A), onPrimaryContainer = Accent, secondary = Accent, onSecondary = Bg, secondaryContainer = Color(0xFF28434A), onSecondaryContainer = Accent, background = Bg, onBackground = Color(0xFFF0F4F7), surface = Surface, onSurface = Color(0xFFF0F4F7), surfaceVariant = Raised, onSurfaceVariant = Secondary, surfaceTint = Color.Transparent, surfaceDim = Bg, surfaceBright = Raised, surfaceContainerLowest = Bg, surfaceContainerLow = Surface, surfaceContainer = Surface, surfaceContainerHigh = Raised, surfaceContainerHighest = Raised, outline = Color(0xFF647888), outlineVariant = Border, error = Error)

@OptIn(ExperimentalMaterial3Api::class)
@Composable fun HallApp(model: HallViewModel, activity: MainActivity) {
    val repository = model.repository
    val games by model.games.collectAsStateWithLifecycle()
    val installs by model.installs.collectAsStateWithLifecycle()
    val pendingSave by model.pendingSave.collectAsStateWithLifecycle()
    val transfers by model.transfers.collectAsStateWithLifecycle()
    val settings by model.settings.collectAsStateWithLifecycle()
    val catalogue by repository.catalog.collectAsStateWithLifecycle()
    val networkError by repository.catalogueError.collectAsStateWithLifecycle()
    val catalogueErrorCode by repository.catalogueErrorCode.collectAsStateWithLifecycle()
    val cleanupReceipt by repository.cleanupReceipt.collectAsStateWithLifecycle()
    val probeState by DeviceCapabilities.probeState.collectAsStateWithLifecycle()
    val compatibilityRevision by repository.compatibilityRevision.collectAsStateWithLifecycle()
    var notificationRevision by remember { mutableIntStateOf(0) }
    val notificationStatus = rememberNotificationStatus(activity, notificationRevision)
    val catalogueUpdated by repository.catalogueUpdated.collectAsStateWithLifecycle()
    val hasCache by repository.hasCatalogueCache.collectAsStateWithLifecycle()
    val restoredCache by repository.restoredCatalogue.collectAsStateWithLifecycle()
    val catalogueContext by repository.catalogueContext.collectAsStateWithLifecycle()
    val ready by repository.ready.collectAsStateWithLifecycle()
    val initializationError by repository.initializationError.collectAsStateWithLifecycle()
    val recoveryWarning by repository.recoveryWarning.collectAsStateWithLifecycle()
    val loading by repository.busy.collectAsStateWithLifecycle()
    val working by model.working.collectAsStateWithLifecycle()
    val notice by model.notice.collectAsStateWithLifecycle()
    val launchMessage by model.controller.message.collectAsStateWithLifecycle()
    val launching by model.controller.launching.collectAsStateWithLifecycle()
    val stageTimedOut by model.controller.stageTimedOut.collectAsStateWithLifecycle()
    val runtimeSettingsRequest by model.controller.runtimeSettings.collectAsStateWithLifecycle()
    val runtimeCacheObservation by model.controller.runtimeCache.collectAsStateWithLifecycle()
    val connectingExisting by model.controller.connectingExisting.collectAsStateWithLifecycle()
    val cancellationEpoch by model.controller.cancellationEpoch.collectAsStateWithLifecycle()
    val protectedRuntime by model.controller.protectedRuntime.collectAsStateWithLifecycle()
    val coversReleased by model.controller.hallCoversReleased.collectAsStateWithLifecycle()
    val blockedVersions by repository.blockedVersions.collectAsStateWithLifecycle()
    LaunchedEffect(coversReleased, activity) {
        if (coversReleased) {
            withFrameNanos { }
            activity.imageLoader.memoryCache?.clear()
            model.controller.completeHallHandoff(activity)
        }
    }
    val latest by model.session.collectAsStateWithLifecycle()
    val transferNavigation by activity.transferNavigation.collectAsStateWithLifecycle()
    val transferCancelRequest by activity.transferCancelRequest.collectAsStateWithLifecycle()
    var tab by rememberSaveable { mutableStateOf("discover") }
    var route by rememberSaveable { mutableStateOf("root") }
    var backStack by rememberSaveable { mutableStateOf(arrayListOf<String>()) }
    val pageStates = rememberSaveableStateHolder()
    var selected by rememberSaveable { mutableStateOf("") }
    var query by rememberSaveable { mutableStateOf("") }
    var libraryQuery by rememberSaveable { mutableStateOf("") }
    var genre by rememberSaveable { mutableStateOf("") }
    var catalogueFilter by rememberSaveable { mutableStateOf("verified") }
    var cancelTransfer by rememberSaveable { mutableStateOf("") }
    var detail by remember { mutableStateOf<JSONObject?>(null) }
    var detailRequest by remember { mutableIntStateOf(0) }
    LaunchedEffect(compatibilityRevision) { if (compatibilityRevision > 0) { detail = null; detailRequest++ } }
    var dialog by rememberSaveable { mutableStateOf("") }
    var cellular by rememberSaveable { mutableStateOf(false) }
    var experimental by rememberSaveable { mutableStateOf(false) }
    var maintenance by remember { mutableStateOf<MaintenancePlan?>(null) }
    var catalogueUiEndpoint by rememberSaveable { mutableStateOf("") }
    var resultText by rememberSaveable { mutableStateOf("") }
    val scope = rememberCoroutineScope()
    val selectedRecord = games.firstOrNull { it.id == selected }
    val selectedInstall = installs.firstOrNull { it.gameId == selected && it.releaseId == selectedRecord?.activeRelease }
    val selectedTransfer = transfers.firstOrNull { it.gameId == selected && it.state !in listOf("completed", "cancelled") }
    val visibleCatalogue = catalogue.filter { summary ->
        val state = summary.optJSONObject("compatibility")?.optString("status")
        when (catalogueFilter) {
            "installed" -> games.any { it.id == summary.optString("game_id") && it.activeRelease.isNotEmpty() }
            "experimental" -> state in setOf("experimental", "unverified")
            "all" -> true
            else -> state == "verified"
        }
    }
    val notifications = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { enabled -> notificationRevision++; model.perform { repository.preferences.boolean("notifications", enabled) } }
    var feedbackGuard by remember { mutableStateOf<FeedbackLeaveGuard?>(null) }
    var feedbackNavigation by remember { mutableStateOf<(() -> Unit)?>(null) }
    var savingFeedback by remember { mutableStateOf(false) }
    var settingsNavigation by remember { mutableStateOf<(() -> Unit)?>(null) }
    val feedbackScope = rememberCoroutineScope()
    fun navigate(action: () -> Unit) { if (route == "runtime-settings" && runtimeSettingsRequest != null) settingsNavigation = action else if (route == "feedback" && feedbackGuard?.dirty?.invoke() == true) feedbackNavigation = action else action() }
    fun goDirect(next: String) { if (next != route) { backStack = ArrayList(if (route == "root") listOf("root") else (backStack + route).takeLast(16)); route = next } }
    fun go(next: String) = navigate { goDirect(next) }
    fun back() { if (route == "runtime-settings" && runtimeSettingsRequest != null) dialog = "runtime-settings-back" else navigate { route = backStack.lastOrNull() ?: "root"; backStack = ArrayList(backStack.dropLast(1)) } }
    fun openGame(id: String, next: String = "detail") = navigate { selected = id; detail = null; goDirect(next); detailRequest++ }
    fun startGame() {
        val game = games.firstOrNull { it.id == selected }
        if (installs.none { it.gameId == selected && it.releaseId == game?.activeRelease && it.state == "ready" }) go("repair") else model.launch(activity, selected)
    }
    LaunchedEffect(runtimeSettingsRequest) {
        runtimeSettingsRequest?.let { request -> if (route != "runtime-settings") navigate { selected = request.gameId; detail = null; goDirect("runtime-settings") } }
        if (runtimeSettingsRequest == null && route == "runtime-settings") { settingsNavigation = null; if (dialog == "runtime-settings-back") dialog = ""; route = backStack.lastOrNull() ?: "root"; backStack = ArrayList(backStack.dropLast(1)) }
    }
    fun transferAction(id: String, action: String) { if (action == "cancel") { cancelTransfer = id; dialog = "cancel-transfer" } else model.perform { repository.transferAction(id, action, activity) } }
    fun previewMaintenance(action: String, game: String = selected, keep: Boolean = true) { model.perform {
        val plan = repository.maintenancePlan(action, game, keep)
        withContext(Dispatchers.Main) { maintenance = plan }
    } }
    LaunchedEffect(transferNavigation.first, ready) { if (ready && transferNavigation.first > 0) navigate { tab = "downloads"; route = "root"; backStack = arrayListOf() } }
    LaunchedEffect(transferCancelRequest, transfers) {
        if (transferCancelRequest.isNotEmpty() && transfers.isNotEmpty()) {
            if (transfers.any { it.id == transferCancelRequest && it.state !in setOf("completed", "cancelled") }) navigate {
                tab = "downloads"; route = "root"; backStack = arrayListOf(); cancelTransfer = transferCancelRequest; dialog = "cancel-transfer"
                activity.transferCancelRequest.value = ""
            } else activity.transferCancelRequest.value = ""
        }
    }
    LaunchedEffect(ready, catalogueContext.optString("endpoint")) {
        if (ready && catalogueUiEndpoint != catalogueContext.optString("endpoint")) { query = catalogueContext.optString("query"); genre = catalogueContext.optString("genre"); catalogueUiEndpoint = catalogueContext.optString("endpoint") }
    }
    pendingSave?.let { pending -> key(pending.getString("id")) {
        val id = pending.getString("id")
        val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri -> model.saveResult("export", uri, id) }
        val import = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> model.saveResult("import", uri, id) }
        LaunchedEffect(ready, pending.optString("stage")) {
            if (ready && route == "root" && selected.isEmpty() && pending.optString("source") == "saves") { selected = pending.getString("game_id"); tab = "library"; go("saves") }
            if (ready && pending.optString("stage") == "picker") model.openSavePicker(id) { kind ->
                if (kind == "export") export.launch("${pending.getString("game_id")}-${System.currentTimeMillis()}.nsa-save.zip") else import.launch(arrayOf("application/zip", "application/octet-stream"))
            }
        }
    } }
    LaunchedEffect(ready, route, selected, detailRequest) {
        if (ready && route in listOf("detail", "game-update") && selected.isNotEmpty() && detail == null) {
            model.perform { val restored = repository.detail(selected); withContext(Dispatchers.Main) { if (selected == restored.getJSONObject("game").getString("game_id")) detail = restored } }
        }
    }
    val roots = listOf("discover", "library", "downloads", "settings")
    HallTheme(covers = !coversReleased, blocked = blockedVersions) {
        BackHandler(enabled = route != "root" || tab != "discover") { if (route != "root") back() else tab = "discover" }
        Scaffold(containerColor = Bg, bottomBar = {
            if (ready && settings.welcomed && route == "root") NavigationBar(containerColor = Bg, tonalElevation = 0.dp, modifier = Modifier.border(BorderStroke(1.dp, Border))) {
                listOf(Triple("discover", "发现游戏", Icons.Outlined.Explore), Triple("library", "我的游戏", Icons.Outlined.SportsEsports), Triple("downloads", "下载", Icons.Outlined.Download), Triple("settings", "设置", Icons.Outlined.Settings)).forEach { (key, label, icon) ->
                    NavigationBarItem(selected = tab == key, onClick = { tab = key }, icon = { BadgedBox(badge = { if (key == "downloads" && transfers.any { it.state !in listOf("completed", "cancelled") }) Badge(containerColor = Accent, contentColor = Bg) { Text(transfers.count { it.state !in listOf("completed", "cancelled") }.toString()) } }) { Icon(icon, label) } }, label = { Text(label, maxLines = 2) }, colors = NavigationBarItemDefaults.colors(selectedIconColor = Accent, selectedTextColor = Accent, indicatorColor = Accent.copy(alpha = .12f), unselectedIconColor = Secondary, unselectedTextColor = Secondary))
                }
            }
        }) { padding ->
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.TopCenter) {
                Column(Modifier.widthIn(max = 520.dp).fillMaxWidth().padding(horizontal = if (LocalConfiguration.current.screenWidthDp >= 600) 24.dp else 16.dp)) {
                    if (settings.welcomed) Row(Modifier.fillMaxWidth().heightIn(min = 64.dp), verticalAlignment = Alignment.CenterVertically) {
                        if (route != "root") IconButton(onClick = { back() }) { Icon(Icons.Outlined.ArrowBack, "返回") }
                        Text("NsA", fontSize = 29.sp, fontWeight = FontWeight.Black, letterSpacing = (-1).sp)
                        Box(Modifier.padding(horizontal = 16.dp).height(22.dp).width(1.dp).background(Border))
                        Surface(shape = RoundedCornerShape(24.dp), color = Accent.copy(alpha = .16f)) { Icon(Icons.Outlined.Person, "本地玩家", Modifier.padding(8.dp), tint = Accent) }
                        Text(settings.player, Modifier.weight(1f).padding(start = 10.dp), fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        Spacer(Modifier.weight(1f))
                        if (loading || working) CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)
                    }
                    if (ready && settings.welcomed && recoveryWarning.isNotBlank()) MessageCard("资源操作待处理", recoveryWarning, Icons.Outlined.Restore, "查看任务") { tab = "downloads"; route = "root" }
                    if (!ready) {
                        PageHeading("正在恢复本地数据", "核对安装、下载任务与存档，完成后显示游戏大厅。")
                        if (initializationError.isBlank()) LinearProgressIndicator(Modifier.fillMaxWidth())
                        else {
                            MessageCard("恢复尚未完成", initializationError, Icons.Outlined.Restore, "重试恢复") { model.initialize() }
                            RecoveryPanel(repository, model)
                        }
                    }
                    else if (!settings.welcomed) Welcome { model.perform { repository.preferences.boolean("welcome", true); repository.refresh() } }
                    else pageStates.SaveableStateProvider(if (route == "root") tab else "$tab/$route/$selected") { when (route) {
                        "root" -> when (tab) {
                            "discover" -> LazyColumn(verticalArrangement = Arrangement.spacedBy(16.dp), contentPadding = PaddingValues(bottom = 24.dp)) {
                                item { PageHeading("发现游戏", "找到下一段属于你的旅程") }
                                if (restoredCache) item { Text("目录缓存 · " + catalogueUpdated.ifBlank { "时间未知" }, color = Secondary, fontSize = 13.sp); TextButton({ model.refresh(query, genre) }) { Text("刷新目录") } }
                                item { SearchField(query, { query = it }, { go("search"); model.refresh(query, genre) }) }
                                if (networkError.isNotEmpty()) item { MessageCard("暂时无法更新目录", if (hasCache) "正在展示缓存资料（" + catalogueUpdated.ifBlank { "时间未知" } + "）。已安装游戏仍可按离线策略运行。" else "此设备尚无目录缓存，请联网获取游戏列表。可在我的游戏中查看本地安装。", Icons.Outlined.CloudOff, "重试") { model.refresh(query, genre) } }
                                item { CatalogueFilters(catalogueFilter) { catalogueFilter = it } }
                                if (catalogue.isEmpty() && !loading) item { Empty("等待新的旅程", if (networkError.isNotBlank()) "目录连接失败，可前往网络恢复页面检查。" else "当前目录暂无可用游戏。发布后的游戏会显示在这里。", Icons.Outlined.Explore, "刷新目录") { model.refresh() } }
                                if (catalogue.isNotEmpty() && visibleCatalogue.isEmpty()) item { Empty("当前筛选暂无游戏", "本机已验证与实验适配分别展示。也可以加载更多目录内容。", Icons.Outlined.FilterList, "查看实验游戏") { catalogueFilter = "experimental" } }
                                visibleCatalogue.firstOrNull()?.let { featured -> item { Text(if (catalogueFilter == "experimental") "实验游戏 · 仅限受邀测试" else "本期精选", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold); Spacer(Modifier.height(12.dp)); Featured(featured, games.firstOrNull { it.id == featured.optString("game_id") }, { openGame(featured.getString("game_id")) }, null) } }
                                item { GenreChips(genre) { genre = it; model.refresh(query, it) } }
                                items(visibleCatalogue.drop(1), key = { it.getString("game_id") }) { summary -> GameRow(summary, games.firstOrNull { it.id == summary.getString("game_id") }, onClick = { openGame(summary.getString("game_id")) }) }
                                if (catalogue.isNotEmpty()) item { SecondaryButton("加载更多") { model.refresh(query, genre, true) } }
                                if (networkError.isNotEmpty()) item { TextButton(onClick = { go("network-error") }) { Text("检查连接与恢复") } }
                            }
                            "library" -> {
                                val unfinished = transfers.filter { it.state !in setOf("completed", "cancelled") }.associateBy { it.gameId }
                                val pendingGames = games.filter { it.activeRelease.isEmpty() && it.id in unfinished && localMatches(JSONObject(it.summary), libraryQuery) }
                                val installed = games.filter { it.activeRelease.isNotEmpty() && localMatches(JSONObject(it.summary), libraryQuery) }.map { game ->
                                    val version = installs.firstOrNull { it.gameId == game.id && it.releaseId == game.activeRelease }?.manifest?.let { runCatching { JSONObject(it).optString("game_version") }.getOrNull() }.orEmpty().ifBlank { game.activeRelease }
                                    game.copy(summary = JSONObject(game.summary).put("_installed_version", version).toString())
                                }
                                val fontScale = LocalDensity.current.fontScale
                                val columns = when { fontScale > 1.6f -> 1; LocalConfiguration.current.screenWidthDp >= 360 && fontScale <= 1.3f -> 3; else -> 2 }
                                LazyColumn(verticalArrangement = Arrangement.spacedBy(16.dp), contentPadding = PaddingValues(bottom = 24.dp)) {
                                    item { PageHeading("我的游戏", "搜索本机安装、准备任务与收藏") }
                                    item { SearchField(libraryQuery, { libraryQuery = it }, {}) }
                                    if (installed.isEmpty() && pendingGames.isEmpty()) item { Empty(if (libraryQuery.isBlank()) "游戏库等待你的第一款游戏" else "没有找到相关游戏", "前往发现游戏，选择内容并完成下载，便可在这里继续游玩。", Icons.Outlined.SportsEsports, "发现游戏") { tab = "discover" } }
                                    installed.firstOrNull()?.let { game -> item { val installed = installs.firstOrNull { it.gameId == game.id && it.releaseId == game.activeRelease }; val action = installedAction(game.activeRelease, installed?.state, game.activeRelease in blockedVersions, moduleAvailable(repository, installed)); Featured(JSONObject(game.summary), game, { selected = game.id; if (action.action == "play") startGame() else openGame(game.id, action.action) }, { openGame(game.id, "manage") }, { openGame(game.id) }, action.label) } }
                                    items(installed.drop(1).chunked(columns)) { row ->
                                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                            row.forEach { game ->
                                                Box(Modifier.weight(1f)) { CompactGame(JSONObject(game.summary), game) { openGame(game.id) } }
                                            }
                                            repeat(columns - row.size) { Spacer(Modifier.weight(1f)) }
                                        }
                                    }
                                    if (pendingGames.isNotEmpty()) item { Text("下载与准备中", style = MaterialTheme.typography.titleLarge) }
                                    items(pendingGames, key = { "pending-${it.id}" }) { game -> TransferCard(unfinished.getValue(game.id), JSONObject(game.summary).optString("name"), { action -> transferAction(unfinished.getValue(game.id).id, action) }, { openGame(game.id) }) }
                                    val favorites = games.filter { it.favorite && it.activeRelease.isEmpty() && it.id !in unfinished && localMatches(JSONObject(it.summary), libraryQuery) }
                                    if (favorites.isNotEmpty()) item { Text("已收藏", style = MaterialTheme.typography.titleLarge) }
                                    items(favorites) { game -> GameRow(JSONObject(game.summary), game) { openGame(game.id) } }
                                }
                            }
                            "downloads" -> Downloads(transfers, games, ::transferAction, { selected = it; go("install") }, { tab = "discover" }, transferNavigation.second)
                            "settings" -> ScrollPage {
                                PageHeading("设置", "让每一次打开都更加顺手")
                                Group("常用") { SettingRow("下载偏好", if (settings.wifiOnly) "仅在 Wi-Fi 下自动下载" else "允许移动网络下载", Icons.Outlined.Download) { go("download-settings") }; SettingRow("存储空间", formatBytes(repository.availableBytes()) + " 可用", Icons.Outlined.Storage) { go("storage") }; SettingRow("设备支持", "查看设备信息与适配说明", Icons.Outlined.PhoneAndroid) { go("device") } }
                                Group("体验") { SettingRow("玩家资料", settings.player, Icons.Outlined.Person) { dialog = "player" }; SwitchRow("减少动态效果", "减少页面与弹层动画", settings.reduceMotion) { model.perform { repository.preferences.boolean("reduceMotion", it) } }; SettingRow("权限与通知", "按需授权，不影响浏览游戏", Icons.Outlined.NotificationsNone) { go("permissions") } }
                                Group("支持与说明") { SettingRow("帮助与反馈", "遇到问题时获取帮助", Icons.Outlined.HelpOutline) { go("feedback") }; SettingRow("App 更新", "当前版本 " + BuildConfig.VERSION_NAME, Icons.Outlined.SystemUpdate) { go("app-update") }; SettingRow("隐私与诊断", "由你选择是否上传诊断", Icons.Outlined.PrivacyTip) { go("privacy") }; SettingRow("关于与协议", "NsA 与开源许可", Icons.Outlined.Info) { go("about") } }
                            }
                        }
                        "search" -> LazyColumn(verticalArrangement = Arrangement.spacedBy(16.dp), contentPadding = PaddingValues(bottom = 24.dp)) {
                            item {
                                PageHeading("搜索游戏", "搜索全目录 · 名称、别名与类型")
                            SearchField(query, { query = it }, { model.refresh(query, genre) })
                            GenreChips(genre) { genre = it; model.refresh(query, it) }
                            CatalogueFilters(catalogueFilter) { catalogueFilter = it }
                            if (networkError.isNotBlank()) MessageCard(if (catalogueErrorCode == "CURSOR_EXPIRED") "搜索列表已更新" else "搜索暂未完成", if (catalogueErrorCode == "CURSOR_EXPIRED") "游标已失效，已显示的条目和输入仍保留。请重新获取本次搜索。" else networkError, Icons.Outlined.CloudOff, if (catalogueErrorCode == "CURSOR_EXPIRED") "重新搜索" else "重试") { model.refresh(query, genre, catalogueErrorCode != "CURSOR_EXPIRED" && catalogueContext.optString("next_cursor").isNotBlank()) }
                            if (visibleCatalogue.isEmpty() && !loading && networkError.isBlank()) Empty("当前筛选暂无结果", "试试其他名称，或清除类型与状态筛选。", Icons.Outlined.Search, "清除筛选") { genre = ""; query = ""; catalogueFilter = "all"; model.refresh() }
                            if (hasCache && (restoredCache || networkError.isNotBlank())) Notice("当前显示缓存结果 · 更新于 " + catalogueUpdated.ifBlank { "时间未记录" })
                            }
                            items(visibleCatalogue, key = { it.getString("game_id") }, contentType = { "game" }) { summary -> GameRow(summary, games.firstOrNull { it.id == summary.getString("game_id") }) { openGame(summary.getString("game_id")) } }
                            if (catalogue.isNotEmpty() && catalogueContext.optString("next_cursor").let { it.isNotBlank() && it != "null" }) item { SecondaryButton("加载更多") { model.refresh(query, genre, true) } }
                        }
                        "detail", "game-update" -> {
                            val currentDetail = detail
                            if (currentDetail == null) Empty("正在读取游戏资料", "如果连接失败，可返回已安装的游戏库。", Icons.Outlined.SportsEsports, "重试") { openGame(selected, route) }
                            else ScrollPage {
                                val summary = currentDetail.getJSONObject("game")
                                Cover(summary, 212)
                                PageHeading(summary.getString("name"), currentDetail.optString("game_version") + " · " + genreLabel(summary.optString("genre")))
                                Compatibility(summary.optJSONObject("compatibility"))
                                Text(currentDetail.getString("description"), color = Secondary, lineHeight = 26.sp)
                                if (currentDetail.optBoolean("cached")) Notice("当前显示缓存资料；下载与更新需要重新连接目录。")
                                Group("游戏信息") { InfoRow("下载大小", formatBytes(currentDetail.getString("download_bytes").toLong())); InfoRow("展开大小", formatBytes(currentDetail.getString("unpacked_bytes").toLong())); InfoRow("语言", currentDetail.getJSONArray("languages").strings().joinToString("、") { languageLabel(it) }); InfoRow("声明的操作方式", currentDetail.getJSONArray("input_modes").strings().joinToString("、") { inputLabel(it) }); InfoRow("离线游玩", if (currentDetail.getBoolean("offline_permitted")) "首次准备完成后支持" else "需要联网验证") }
                                InputEvidence(currentDetail, summary.optJSONObject("compatibility"))
                                VersionFacts(selectedRecord, selectedInstall, selectedTransfer, currentDetail)
                                CacheFacts(repository, selected, selectedRecord?.activeRelease.orEmpty(), cleanupReceipt)
                                currentDetail.optJSONArray("screenshots")?.let { screenshots -> screenshots.strings().forEach { url -> AsyncImage(url, "游戏截图", modifier = Modifier.fillMaxWidth().heightIn(min = 160.dp, max = 260.dp).clip(RoundedCornerShape(12.dp)), contentScale = ContentScale.Fit) } }
                                Notice("本次完整准备至少需要 " + formatBytes(detailSpace(repository, currentDetail)) + " 可用空间（包含下载、展开、索引、工作空间与安全预留）。已有下载任务以任务中的实际进度为准。")
                                if (selectedRecord?.activeRelease?.isNotEmpty() == true) { val action = installedAction(selectedRecord.activeRelease, selectedInstall?.state, selectedRecord.activeRelease in blockedVersions, moduleAvailable(repository, selectedInstall)); PrimaryButton(action.label, Icons.Outlined.PlayArrow) { if (action.action == "play") startGame() else go(action.action) }; SecondaryButton("管理游戏") { go("manage") } }
                                if (selectedRecord?.activeRelease != summary.getString("release_id")) when (summary.optJSONObject("compatibility")?.optString("status")) {
                                    "app_update_required" -> PrimaryButton("需要更新 App", Icons.Outlined.SystemUpdate) { go("app-update") }
                                    "unsupported", "blocked" -> Notice("当前设备或版本暂不支持下载，请查看适配说明。")
                                    else -> PrimaryButton(if (route == "game-update") "下载游戏更新" else if (selectedTransfer != null) "查看下载任务" else "下载游戏", Icons.Outlined.Download) { if (selectedTransfer != null) { tab = "downloads"; route = "root" } else { cellular = false; experimental = false; dialog = "download" } }
                                }
                                TextButton(onClick = { model.perform { repository.favorite(selected) } }) { Icon(if (selectedRecord?.favorite == true) Icons.Outlined.Favorite else Icons.Outlined.FavoriteBorder, null); Spacer(Modifier.width(8.dp)); Text(if (selectedRecord?.favorite == true) "已收藏" else "收藏游戏") }
                            }
                        }
                        "install" -> ScrollPage {
                            PageHeading("准备游戏", "下载、校验与安装进度")
                            val task = transfers.lastOrNull { it.gameId == selected }
                            if (task != null) TransferCard(task, selectedRecord?.let { JSONObject(it.summary).optString("name") } ?: "游戏资源", { action -> transferAction(task.id, action) }, {}) else Notice("当前没有进行中的安装任务。")
                            if (task?.state == "completed") PrimaryButton("开始游戏", Icons.Outlined.PlayArrow) { startGame() }
                            SecondaryButton("前往下载中心") { tab = "downloads"; route = "root" }
                        }
                        "manage" -> ScrollPage {
                            PageHeading("管理游戏", selectedRecord?.let { JSONObject(it.summary).optString("name") } ?: selected)
                            Group("游戏与数据") { SettingRow("存档与备份", "导出、导入与查看本地备份", Icons.Outlined.Save) { go("saves") }; SettingRow("操作与画面", "此游戏独立的操作偏好", Icons.Outlined.Tune) { go("game-settings") }; SettingRow("检查游戏更新", "保留存档并检查目录版本", Icons.Outlined.Update) { openGame(selected, "game-update") }; SettingRow("校验与修复", "检查文件完整性", Icons.Outlined.Build) { go("repair") } }
                            SecondaryButton("确认当前版本在本机可用") { dialog = "confirm-local-health" }
                            SecondaryButton("清理不再引用的旧版本") { previewMaintenance("old-versions") }
                            SecondaryButton("选择旧版本与存档恢复方案") { go("rollback") }
                            TextButton(onClick = { previewMaintenance("resources") }, colors = ButtonDefaults.textButtonColors(contentColor = Error)) { Icon(Icons.Outlined.DeleteOutline, null); Text("删除游戏资源", Modifier.padding(start = 8.dp)) }
                        }
                        "rollback" -> RollbackPage(repository, model, selected) { back() }
                        "storage" -> ScrollPage {
                            PageHeading("存储空间", "保留进度，合理安排下载空间")
                            Group("设备空间") { InfoRow("当前可用", formatBytes(repository.availableBytes())); InfoRow("下载安全预留", "至少 2 GB，或展开大小的 5%") }
                            Notice("空间估算包含尚未下载的文件、尚未展开的文件与工作空间；已实际占用的数据不会重复计算。")
                            games.filter { it.activeRelease.isNotEmpty() }.forEach { game -> GameRow(JSONObject(game.summary), game, showInstalledVersion = true) { openGame(game.id, "manage") } }
                            SecondaryButton("清理可重建的临时文件") { previewMaintenance("temporary", "") }
                            cleanupReceipt?.let { CleanupResult(it) }
                        }
                        "saves" -> ScrollPage {
                            PageHeading("存档与备份", "游戏真实保存后，进度才会更新")
                            Notice("退出游戏后再操作备份。自动备份会在更新与导入前保留原有存档；卸载 App 会删除未导出的本地数据。")
                            PrimaryButton("导出游戏存档", Icons.Outlined.Upload) { model.beginSave(selected, "export", route) }
                            SecondaryButton("导入存档备份") { model.beginSave(selected, "import", route) }
                            Group("本地备份") {
                                val backups = File(activity.filesDir, "players/local/backups/$selected").listFiles()?.filter { it.isFile && it.name.endsWith(".nsa-save.zip") }?.sortedByDescending { it.lastModified() }.orEmpty()
                                if (backups.isEmpty()) Text("暂无自动备份", color = Secondary)
                                backups.forEach { file -> SettingRow(file.name.substringBefore(".nsa-save"), formatBytes(file.length()), Icons.Outlined.FolderZip) {
                                    val uri = FileProvider.getUriForFile(activity, activity.packageName + ".files", file)
                                    runCatching { activity.startActivity(Intent(Intent.ACTION_SEND).setType("application/zip").putExtra(Intent.EXTRA_STREAM, uri).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)) }.onFailure { model.notice.value = "无法分享备份，请使用导出功能" }
                                } }
                            }
                            TextButton(onClick = { previewMaintenance("saves") }, colors = ButtonDefaults.textButtonColors(contentColor = Error)) { Text("删除此游戏的存档与本地备份") }
                        }
                        "runtime-settings" -> runtimeSettingsRequest?.let { request -> RuntimeSettingsPage(request, working) { value -> model.perform { model.controller.finishRuntimeSettings(activity, request.id, value) } } }
                        "game-settings" -> ScrollPage {
                            PageHeading("操作与画面", "仅应用到此游戏，下次启动生效")
                            val gameSettings = selectedRecord?.settings?.let(::JSONObject) ?: JSONObject()
                            fun save(key: String, value: Any) = model.perform { val game = repository.dao.game(selected) ?: return@perform; repository.dao.gameSettings(selected, JSONObject(game.settings).put(key, value).toString()) }
                            val padSupported = remember(selectedInstall?.manifest) { selectedInstall?.manifest?.let { runCatching { repository.trust.slot(JSONObject(it), verifyFile = false).optBoolean("touch_pad", false) }.getOrDefault(false) } ?: false }
                            if (padSupported) Group("操作") { SwitchRow("触屏手柄", "显示屏幕上的操作按钮", gameSettings.optBoolean("touch_controls", true)) { save("touch_controls", it) }; SwitchRow("操作震动", "按系统许可提供轻量反馈", gameSettings.optBoolean("haptics", true)) { save("haptics", it) } }
                            else Notice("此游戏直接使用画面触控操作，没有屏幕手柄或布局选项。")
                            SecondaryButton("重置此游戏的设置与布局") { previewMaintenance("settings") }
                            Group("画面与声音") { if (selectedInstall?.manifest?.let { runCatching { repository.trust.slot(JSONObject(it), verifyFile = false).optBoolean("performance_overlay", false) }.getOrDefault(false) } == true) SwitchRow("显示性能信息", "实际运行时显示可用的性能数据", gameSettings.optBoolean("show_performance", false)) { save("show_performance", it) }; SwitchRow("游戏声音", "关闭后下次启动保持静音", gameSettings.optBoolean("audio", true)) { save("audio", it) } }
                            Notice("当前使用 App 内置的已登记系统驱动。高级画面参数只会在运行组件明确支持时开放。")
                        }
                        "download-settings" -> ScrollPage {
                            PageHeading("下载偏好", "大文件下载，由你决定")
                            Group("网络与提醒") { SwitchRow("仅在 Wi-Fi 下自动下载", "移动网络需要对任务单独确认", settings.wifiOnly) { model.perform { repository.preferences.boolean("wifi", it); repository.scheduleDownloads() } }; SwitchRow("完成与异常通知", "下载仍会受系统通知权限控制", settings.notifications) { enabled -> if (enabled && Build.VERSION.SDK_INT >= 33) notifications.launch(Manifest.permission.POST_NOTIFICATIONS) else model.perform { repository.preferences.boolean("notifications", enabled) } } }
                            Notice("一次下载一个游戏。主动暂停的任务不会因网络恢复而自动继续；可在下载中心手动恢复。")
                        }
                        "device" -> ScrollPage {
                            PageHeading("设备支持", "适配结论以真实设备证据为准")
                            val cap = repository.capability()
                            Group("当前设备") { InfoRow("设备型号", Build.MANUFACTURER + " " + Build.MODEL); InfoRow("Android", Build.VERSION.RELEASE + " · API " + Build.VERSION.SDK_INT); InfoRow("处理器架构", cap.optString("abi")); InfoRow("内存", formatBytes(cap.optString("ram_bytes", "0").toLong())); InfoRow("系统页大小", cap.optString("page_size_bytes") + " bytes") }
                            CapabilityCapture(repository, probeState)
                            Notice("实验适配不代表已验证可玩。完整验证需要实际输入、声音、存档与重新读取，以及对应场景的性能记录。")
                            Group("适配状态说明") { InfoRow("已验证", "当前设备组合有完整试玩证据"); InfoRow("实验适配", "仅限受邀测试，并需主动确认"); InfoRow("暂不支持", "设备能力或内置组件不满足条件"); InfoRow("需要更新 App", "当前 App 缺少对应运行组件") }
                        }
                        "feedback" -> FeedbackForm(repository, model, selected, { go("privacy") }, { feedbackGuard = it }) { ticket -> feedbackNavigation = null; feedbackGuard = null; pageStates.removeState("feedback"); resultText = ticket; goDirect("feedback-done") }
                        "feedback-done" -> ScrollPage { Empty("反馈已提交", "我们已收到你的描述。保留编号以便跟进。", Icons.Outlined.CheckCircle, "完成") { route = "root" }; Group("反馈编号") { Text(resultText, color = Accent) } }
                        "app-update" -> UpdatePage(repository, model, activity)
                        "privacy" -> ScrollPage {
                            PageHeading("隐私与诊断", "让数据的使用清楚可见")
                            Group("本地保存") { Text("游戏库、下载进度、偏好与游戏存档保存在此设备。浏览目录使用匿名安装凭据；无需创建玩家账号。", color = Secondary) }
                            Group("可选诊断") { SwitchRow("允许附加诊断", "默认关闭；反馈提交时仍需本次勾选", settings.diagnostics) { model.perform { repository.preferences.boolean("diagnostics", it) } }; Text("诊断仅包含设备能力、版本与经过筛选的状态，不包含密钥、存档内容、原始游戏文件或访问凭据。上传上限 10 MB，服务保留 30 天。", color = Secondary) }
                            Group("可选运行统计") { SwitchRow("发送下载与运行阶段统计", "默认关闭；可随时关闭并清除待上传记录", settings.usageMetrics) { model.perform { UsageObservations(repository).consent(it) } }; Text("仅统计下载、校验、安装、启动、首帧、退出、失败和取消等阶段，包含游戏版本、App 文件摘要与粗分设备类型。离线队列最多 128 条 / 256 KiB；服务器保留 7 天。仅代表主动参与者，不用于推算全体用户成功率。此选项与反馈诊断独立。", color = Secondary) }
                            Group("内容与备份") { Text("目录仅展示当前渠道可分发的内容。导出的存档由你自行保管。删除游戏资源默认保留存档；卸载 App 由系统清除本地数据。", color = Secondary) }
                        }
                        "permissions" -> ScrollPage {
                            PageHeading("权限与通知", "仅在需要时向你申请")
                            SettingRow("系统通知", notificationStatus, Icons.Outlined.NotificationsNone) { if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(activity, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) notifications.launch(Manifest.permission.POST_NOTIFICATIONS) else activity.startActivity(Intent(AndroidSettings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(AndroidSettings.EXTRA_APP_PACKAGE, activity.packageName)) }
                            InfoRow("App 内提醒偏好", if (settings.notifications) "开启" else "关闭")
                            Notice("游戏资源保存在 App 私有目录，不申请所有文件访问。导入与导出使用系统文件选择器，取消后不会修改数据。")
                            SecondaryButton("打开系统应用设置") { activity.startActivity(Intent(AndroidSettings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + activity.packageName))) }
                        }
                        "licenses" -> OfflineNotices()
                        "about" -> ScrollPage {
                            PageHeading("关于 NsA", "发现 · 下载 · 游玩")
                            Group("应用信息") { InfoRow("版本", BuildConfig.VERSION_NAME); InfoRow("核心来源", "nx2android / nxnative"); InfoRow("运行方式", "本机原生运行，独立游戏进程") }
                            Text("此项目基于 nx2android 与 nxnative 开发，新增统一游戏大厅、内容分发和管理能力。开源组件保留各自许可。游戏内容不随源码分发。", color = Secondary)
                            SecondaryButton("离线查看开源许可") { go("licenses") }
                            SecondaryButton("查看项目源码") { activity.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/wikigsroom/NsA-core"))) }
                            if (BuildConfig.DEBUG) Group("开发连接") { var endpoint by remember(settings.endpoint) { mutableStateOf(settings.endpoint) }; OutlinedTextField(endpoint, { endpoint = it }, label = { Text("HTTPS 服务地址") }, modifier = Modifier.fillMaxWidth(), singleLine = true); SecondaryButton("保存连接地址") { model.perform { val url = java.net.URI(endpoint); require(url.scheme == "https" && url.host != null && url.userInfo == null); repository.preferences.string("endpoint", endpoint.trimEnd('/')); repository.refresh() } } }
                        }
                        "network-error" -> ScrollPage {
                            PageHeading("恢复目录连接", "已安装内容与存档仍保留在本机")
                            Notice(networkError.ifBlank { "请确认网络连接正常，或稍后重试。" })
                            Notice(if (hasCache) "目录缓存更新时间：${catalogueUpdated.ifBlank { "时间未知" }}。当前缓存包含 ${catalogue.size} 款游戏。" else "尚无可用目录缓存。联网获取目录后，游戏列表才会显示内容。")
                            PrimaryButton("重新连接", Icons.Outlined.Refresh) { model.refresh(query, genre); back() }
                            SecondaryButton("打开系统网络设置") { activity.startActivity(Intent(AndroidSettings.ACTION_WIRELESS_SETTINGS)) }
                            SecondaryButton("前往我的游戏") { tab = "library"; route = "root" }
                        }
                        "repair" -> ScrollPage {
                            PageHeading("校验与修复", "先检查完整性，再按需重新下载")
                            Notice("校验只读取资源文件，不会修改存档。检测到损坏后，可重新下载对应完整版本。")
                            PrimaryButton("开始完整性校验", Icons.Outlined.Verified) { model.perform { val bad = Installation(repository).repair(selected); withContext(Dispatchers.Main) { resultText = if (bad.isEmpty()) "资源文件完整，无需修复" else "发现 ${bad.size} 个缺失或损坏的文件。重新下载当前版本可修复。" } } }
                            if (resultText.isNotEmpty()) Group("校验结果") { Text(resultText) }
                            SecondaryButton("清理此游戏的图形缓存") { previewMaintenance("cache") }
                            SecondaryButton("重新下载资源") { openGame(selected); dialog = "download" }
                        }
                    } }
                }
            }
        }
        if (notice.isNotEmpty()) AlertDialog(onDismissRequest = model::dismissNotice, title = { Text("操作提示") }, text = { Text(notice) }, confirmButton = { TextButton(onClick = model::dismissNotice) { Text("知道了") } })
        if (launching) {
            // Freeze the displayed attempt, rather than read delegated state
            // again when an old click is delivered after the next composition.
            val shownEpoch = cancellationEpoch
            val shownReconnect = connectingExisting
            AlertDialog(onDismissRequest = {}, title = { Text(if (connectingExisting) "正在连接原游戏" else "正在启动游戏") }, text = { Column(verticalArrangement = Arrangement.spacedBy(16.dp)) { LinearProgressIndicator(Modifier.fillMaxWidth()); CacheObservation(runtimeCacheObservation); Text(launchMessage.ifEmpty { if (connectingExisting) "连接原游戏会话，存档继续受保护。" else "检查组件、资源与存档，准备进入横屏。" }) } }, confirmButton = { TextButton(onClick = { model.controller.cancel(shownEpoch, shownReconnect) }) { Text(if (connectingExisting) "停止连接" else "取消启动") } }, dismissButton = { if (stageTimedOut && !shownReconnect) TextButton({ model.controller.cancel(shownEpoch, false); model.controller.message.value = ""; go("feedback") }) { Text("取消并查看帮助") } })
        }
        if (!launching && launchMessage.isNotEmpty()) AlertDialog(onDismissRequest = { model.controller.message.value = "" }, title = { Text("游戏运行提示") }, text = { Text(launchMessage) }, confirmButton = { TextButton(onClick = { model.controller.message.value = "" }) { Text("返回大厅") } }, dismissButton = { Row { if (protectedRuntime) TextButton(onClick = { model.controller.reconnect() }) { Text("重试连接") }; if (protectedRuntime || latest?.state !in listOf(null, "ended", "failed", "cancelled", "crashed")) TextButton(onClick = { dialog = "force-exit" }) { Text("结束游戏进程") } } })
        settingsNavigation?.let { next ->
            val request = runtimeSettingsRequest
            if (request != null) AlertDialog(onDismissRequest = { if (!working) settingsNavigation = null }, title = { Text("离开本次控制设置？") }, text = { Text("本次未应用的调整将取消，游戏继续暂停。已保存的进度不变，稍后可从游戏库继续。") }, confirmButton = { TextButton({ model.perform { model.controller.finishRuntimeSettings(activity, request.id, null, resume = false); withContext(Dispatchers.Main) { settingsNavigation = null; next() } } }, enabled = !working) { Text("取消调整并离开") } }, dismissButton = { TextButton({ settingsNavigation = null }, enabled = !working) { Text("继续设置") } })
        }
        feedbackNavigation?.let { next ->
            fun leave(discard: Boolean) {
                val guard = feedbackGuard ?: return
                savingFeedback = true
                feedbackScope.launch {
                    try { if (discard) guard.discard() else guard.save()
                        if (feedbackNavigation === next) { feedbackNavigation = null; if (discard) pageStates.removeState("feedback"); next() }
                    } catch (error: Exception) { model.notice.value = error.message ?: "草稿尚未保存，请重试" }
                    finally { savingFeedback = false }
                }
            }
            AlertDialog(onDismissRequest = { if (!savingFeedback) feedbackNavigation = null }, title = { Text("离开反馈页面？") }, text = { Column {
                Text(if (feedbackGuard?.pending?.invoke() == true) "提交结果可能仍待确认。保留草稿和原提交标识后可以离开，已受理回执不会把你强制带回此页。" else "可保留草稿后离开，稍后继续编辑。")
                if (feedbackGuard?.pending?.invoke() != true) TextButton({ leave(true) }, enabled = !savingFeedback) { Text("放弃未提交草稿并离开", color = Error) }
            } }, confirmButton = { TextButton({ leave(false) }, enabled = !savingFeedback) { Text(if (savingFeedback) "正在保留…" else "保留草稿并离开") } }, dismissButton = { TextButton({ feedbackNavigation = null }, enabled = !savingFeedback) { Text("留在此页") } })
        }
        maintenance?.let { plan -> MaintenanceConfirmation(plan, working, { maintenance = null }, { keep -> if (!working) previewMaintenance("resources", plan.gameId, keep) }) {
            model.perform {
                try { repository.executeMaintenance(plan) }
                finally { withContext(Dispatchers.Main) { maintenance = null; tab = "settings"; route = "storage" } }
            }
        } }
        when (dialog) {
            "confirm-local-health" -> AlertDialog(onDismissRequest = { dialog = "" }, title = { Text("确认当前版本在本机可用？") }, text = { Text("请确认刚才已实际操作游戏、完成保存并正常退出，且没有阻止继续游玩的异常。确认后还会校验资源和存档，作为本机回退依据；正式适配结论仍以完整试玩验收为准。") }, confirmButton = { TextButton(onClick = { model.perform { ContentHealth(repository).confirm(selected); withContext(Dispatchers.Main) { dialog = ""; model.notice.value = "已记录本地可用版本" } } }) { Text("已操作并保存，确认可用") } }, dismissButton = { TextButton(onClick = { dialog = "" }) { Text("稍后") } })
            "cancel-transfer" -> AlertDialog(onDismissRequest = { dialog = "" }, title = { Text("取消此下载任务？") }, text = { Text("此任务尚未完成的下载文件会被删除。已安装的资源与存档会保留；需要保留下载进度时请选择暂停。") }, confirmButton = { TextButton(onClick = { model.perform { repository.transferAction(cancelTransfer, "cancel", activity); withContext(Dispatchers.Main) { dialog = ""; cancelTransfer = "" } } }) { Text("取消任务", color = Error) } }, dismissButton = { TextButton(onClick = { dialog = "" }) { Text("保留任务") } })
            "download" -> detail?.let { value -> AlertDialog(onDismissRequest = { dialog = "" }, title = { Text("下载游戏") }, text = { Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(value.getJSONObject("game").getString("name"), fontWeight = FontWeight.Bold)
                Text("下载 " + formatBytes(value.getString("download_bytes").toLong()) + " · 展开 " + formatBytes(value.getString("unpacked_bytes").toLong()))
                Text("本次完整准备至少需 " + formatBytes(detailSpace(repository, value)) + " 可用空间，含工作空间与安全预留。当前可用 " + formatBytes(repository.availableBytes()), color = Secondary)
                Text("通知用于在离开 App 后提示下载完成或异常；拒绝通知仍可在下载中心查看进度。", color = Secondary)
                Text(notificationStatus, color = Secondary)
                if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(activity, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) TextButton({ notifications.launch(Manifest.permission.POST_NOTIFICATIONS) }) { Text("允许下载通知（可选）") }
                CheckRow("允许此任务使用移动网络", cellular) { cellular = it }
                InputEvidence(value, value.getJSONObject("game").optJSONObject("compatibility"))
                if (value.getJSONObject("game").getJSONObject("compatibility").optString("status") != "verified") { Text("此设备组合属于实验适配，可能无法启动或完整游玩。", color = Warning); CheckRow("我了解实验适配的限制，继续内部测试", experimental) { experimental = it } }
            } }, confirmButton = { TextButton(enabled = !working && (value.getJSONObject("game").getJSONObject("compatibility").optString("status") == "verified" || experimental), onClick = { model.perform { val taskId = repository.enqueue(value, cellular, experimental, activity); withContext(Dispatchers.Main) { activity.transferNavigation.value = (activity.transferNavigation.value.first + 1) to taskId; dialog = ""; tab = "downloads"; route = "root" } } }) { Text("确认下载") } }, dismissButton = { TextButton(onClick = { dialog = "" }) { Text("取消") } }) }
            "runtime-settings-back" -> runtimeSettingsRequest?.let { request -> AlertDialog(onDismissRequest = { if (!working) dialog = "" }, title = { Text("取消调整并返回游戏？") }, text = { Text("恢复打开设置时的运行选项，回到原会话。已经提交的游戏存档不变。") }, confirmButton = { TextButton({ model.perform { model.controller.finishRuntimeSettings(activity, request.id, null); withContext(Dispatchers.Main) { dialog = "" } } }, enabled = !working) { Text("取消调整并返回") } }, dismissButton = { TextButton({ dialog = "" }, enabled = !working) { Text("留在设置") } }) }
            "force-exit" -> AlertDialog(onDismissRequest = { dialog = "" }, title = { Text("强制结束游戏？") }, text = { Text("尚未保存的进度可能丢失，此操作不会生成存档成功记录。") }, confirmButton = { TextButton(onClick = { model.controller.forceExit(); dialog = "" }) { Text("结束进程", color = Error) } }, dismissButton = { TextButton(onClick = { dialog = "" }) { Text("继续等待") } })
            "player" -> { var name by remember { mutableStateOf(settings.player) }; AlertDialog(onDismissRequest = { dialog = "" }, title = { Text("本地玩家") }, text = { OutlinedTextField(name, { name = it.take(24) }, label = { Text("玩家称呼") }, singleLine = true) }, confirmButton = { TextButton(enabled = name.isNotBlank(), onClick = { model.perform { repository.preferences.string("player", name.trim()); withContext(Dispatchers.Main) { dialog = "" } } }) { Text("保存") } }, dismissButton = { TextButton(onClick = { dialog = "" }) { Text("取消") } }) }
        }
        pendingSave?.let { pending ->
            val stage = pending.getString("stage"); val id = pending.getString("id")
            val processing = working || stage in listOf("preparing", "copying", "applying", "writing")
            if (stage !in listOf("picker", "awaiting-result")) AlertDialog(
                onDismissRequest = { if (!processing) model.perform { repository.saveExchange.cancel(id) } },
                title = { Text(if (stage == "failed") "存档操作尚未完成" else if (processing) "正在处理存档" else "导入此存档备份？") },
                text = { Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    val game = games.firstOrNull { it.id == pending.getString("game_id") }
                    Text(game?.let { JSONObject(it.summary).optString("name", it.id) } ?: pending.getString("game_id"))
                    if (processing) { LinearProgressIndicator(Modifier.fillMaxWidth()); Text("正在校验、备份或写入存档。请等待完成，处理中无法取消。") }
                    else if (stage == "failed") Text(pending.optString("error", "可重试或取消备份草稿。"))
                    else { Text("备份版本：${pending.optString("source_release_id")}\n展开大小：${formatBytes(pending.optString("expanded_bytes", "0").toLong())}"); Text("确认后将重新校验全部文件、备份当前有效存档，再完成导入。导入后由你手动启动游戏。") }
                } },
                confirmButton = { TextButton(enabled = !processing, onClick = { if (!processing) { if (stage == "confirm") model.confirmSave(id) else model.perform { if (pending.getString("kind") == "import") repository.saveExchange.reselect(id) else repository.saveExchange.retry(id) } } }) { Text(if (stage == "confirm") "确认导入" else if (pending.getString("kind") == "import") "重新选择备份" else "重试") } },
                dismissButton = { TextButton(enabled = !processing, onClick = { if (!processing) model.perform { repository.saveExchange.cancel(id) } }) { Text("取消草稿") } }
            )
        }
    }
}

private fun localMatches(summary: JSONObject, query: String): Boolean {
    val key = searchKey(query)
    return key.isEmpty() || (listOf(summary.optString("name"), summary.optString("game_id")) + summary.optJSONArray("aliases")?.strings().orEmpty()).any { searchKey(it).contains(key) }
}

@Composable private fun rememberNotificationStatus(activity: MainActivity, revision: Int): String {
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    fun read(): String {
        val manager = activity.getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(activity, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return "系统权限未允许；仍可在 App 内查看进度"
        if (!manager.areNotificationsEnabled()) return "系统已关闭此 App 的通知；仍可查看任务"
        if (manager.getNotificationChannel("downloads")?.importance == NotificationManager.IMPORTANCE_NONE) return "游戏下载渠道已被系统关闭；仍可查看任务"
        return "系统允许游戏下载通知"
    }
    var status by remember { mutableStateOf(read()) }
    DisposableEffect(lifecycle, revision) {
        status = read()
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_RESUME) status = read() }
        lifecycle.addObserver(observer); onDispose { lifecycle.removeObserver(observer) }
    }
    return status
}

@Composable private fun CapabilityCapture(repository: HallRepository, state: String) {
    val capture = remember(state) { DeviceCapabilities.record(repository.context) }
    val attempt = remember(state) { DeviceCapabilities.attempt(repository.context) }
    Group("能力探测") {
        InfoRow("本次状态", mapOf("not_started" to "尚未开始", "running" to "探测中，可返回其他页面", "complete" to "已完成", "failed" to "未完成，图形能力未知")[state] ?: "未知")
        if (state == "running") Text("图形驱动长时间无响应时可直接返回。为避免并发占用，本进程仅运行一次探测。", color = Secondary)
        InfoRow("最近尝试", attempt?.optString("started_at").orEmpty().ifBlank { "尚无记录" })
        InfoRow("最近完成时间", capture?.optString("captured_at").orEmpty().ifBlank { "尚无完成记录" })
        capture?.let {
            InfoRow("记录对应 App", it.optString("app_version_name") + " / " + it.optInt("app_version_code"))
            InfoRow("记录对应系统", it.optString("os_build").take(160))
            InfoRow("记录状态", it.optString("probe_state"))
            InfoRow("图形能力", it.optJSONObject("capability")?.optString("gpu_family").orEmpty().ifBlank { "未知" })
            Text("历史记录只供说明；运行准入使用本次实际测量，不用旧记录替代。", color = Secondary)
        }
        if (state != "running") SecondaryButton("重新探测设备能力") { DeviceCapabilities.start(repository.context, repository.trust.appBuildId, retry = true) }
    }
}

@Composable private fun RuntimeSettingsPage(request: org.nsa.hall.runtime.RuntimeSettingsRequest, working: Boolean, finish: (JSONObject?) -> Unit) {
    var draft by rememberSaveable(request.id) { mutableStateOf(request.original) }
    val value = JSONObject(draft)
    fun update(key: String, state: Boolean) { if (!working) draft = JSONObject(draft).put(key, state).toString() }
    ScrollPage {
        PageHeading("控制与声音", "游戏保持暂停，应用后回到原会话")
        if (request.live) {
            if (request.pad) Group("操作") {
                SwitchRow("触屏手柄", "显示组件支持的屏幕控制", value.optBoolean("touch_controls", true), enabled = !working) { update("touch_controls", it) }
                SwitchRow("操作震动", "按系统和组件能力提供反馈", value.optBoolean("haptics", true), enabled = !working) { update("haptics", it) }
            }
            Group("画面与声音") {
                if (request.performance) SwitchRow("显示性能信息", "使用当前运行组件的性能显示", value.optBoolean("show_performance"), enabled = !working) { update("show_performance", it) }
                SwitchRow("游戏声音", "本次应用后立即生效", value.optBoolean("audio", true), enabled = !working) { update("audio", it) }
            }
            Button({ finish(JSONObject(draft)) }, Modifier.fillMaxWidth().heightIn(min = 56.dp), enabled = !working) { Text(if (working) "正在确认运行设置…" else "应用并返回游戏") }
        } else Notice("此运行组件没有声明运行中设置能力，可返回游戏；下次启动的设置仍可在管理页修改。")
        TextButton({ finish(null) }, enabled = !working) { Text("取消调整并返回原会话") }
        Notice("只修改此组件实际支持的选项。布局编辑仍使用游戏内现有编辑器；不改变内容版本或清理存档。")
    }
}
@Composable private fun CacheObservation(value: JSONObject?) {
    if (value == null) return
    val label = when (value.optString("state")) { "created" -> "本机缓存已创建"; "reused" -> "已复用本机缓存"; "rebuilt" -> "缓存已失效，已重新创建"; "not_required" -> "此组件无需图形管线缓存"; "disabled" -> "当前组件配置关闭缓存"; "unavailable" -> "此组件未提供缓存观测"; else -> "等待本机图形初始化" }
    Text(label + if (value.optString("state") in setOf("reused", "created", "rebuilt")) " · 已观测 " + formatBytes(value.optString("bytes", "0").toLongOrNull() ?: 0) else "", color = Secondary, fontSize = 13.sp)
}
@Composable private fun CacheFacts(repository: HallRepository, game: String, release: String, cleanup: JSONObject?) {
    var observation by remember(game, release) { mutableStateOf<JSONObject?>(null) }
    val fact by remember(repository, game) { repository.dao.observeFact("runtime-cache:$game") }.collectAsStateWithLifecycle(initialValue = null)
    val probe by DeviceCapabilities.probeState.collectAsStateWithLifecycle()
    LaunchedEffect(game, release, cleanup, fact?.value, probe) { observation = withContext(Dispatchers.IO) {
        try {
            val install = repository.dao.install(game, release)
            val binding = install?.let { org.nsa.hall.security.sha256(repository.cachePath(game, JSONObject(it.manifest)).absolutePath.toByteArray()) }
            fact?.value?.let(::JSONObject)?.takeIf { it.optString("release_id") == release && it.optString("binding") == binding }
        } catch (error: kotlinx.coroutines.CancellationException) { throw error } catch (_: Exception) { null }
    } }
    Group("图形准备") { Text("画面资源已随内容包准备；此处仅显示本机可重建的图形缓存。", color = Secondary); CacheObservation(observation); if (observation == null) Text("尚无本版本的本机缓存观测，首次准备不使用虚构百分比。", color = Secondary) }
}

@Composable private fun VersionFacts(game: GameRecord?, installed: InstallRecord?, task: TransferRecord?, detail: JSONObject) {
    if (game?.activeRelease.isNullOrBlank() && task == null) return
    Group("当前版本与准备任务") {
        val active = installed?.manifest?.let { runCatching { JSONObject(it) }.getOrNull() }
        InfoRow("已安装版本", active?.optString("game_version").orEmpty().ifBlank { game?.activeRelease.orEmpty().ifBlank { "尚未安装" } })
        InfoRow("目录目标版本", detail.optString("game_version"))
        if (task != null) {
            val target = runCatching { JSONObject(task.manifest) }.getOrNull()
            InfoRow("任务目标版本", target?.optString("game_version").orEmpty().ifBlank { task.releaseId })
            InfoRow("目标下载大小", formatBytes(task.total)); InfoRow("已下载", formatBytes(task.bytes))
            InfoRow("任务状态", taskPresentation(task.state, task.intent).label)
            Text("新版完整准备并切换前，仍保留当前有效版本；已阻断的版本按阻断策略处理。", color = Secondary)
        }
    }
}

@Composable private fun MaintenanceConfirmation(plan: MaintenancePlan, working: Boolean, dismiss: () -> Unit, keep: (Boolean) -> Unit, execute: () -> Unit) {
    val title = mapOf("resources" to "删除游戏资源", "saves" to "删除存档与本地备份", "settings" to "重置此游戏设置", "temporary" to "清理临时文件", "cache" to "清理图形缓存", "old-versions" to "回收旧版本")[plan.action].orEmpty()
    AlertDialog(onDismissRequest = { if (!working) dismiss() }, title = { Text("确认$title？") }, text = {
        Column(Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("本次范围：" + plan.labels.distinct().joinToString("、"))
            Text("文件合计 " + formatBytes(plan.bytes) + " · ${plan.files} 个文件。实际磁盘可用空间以清理后重算为准。")
            Text("最近有效保存时间：" + plan.latestCommit.ifBlank { "无可确认记录；不表示没有存档文件" })
            if (plan.action == "resources") {
                if (!working) CheckRow("保留游戏存档与本地备份（默认）", plan.keepSaves, onChange = keep)
                if (plan.keepSaves) Text("删除后可重新下载。存档和本地备份保留，重新安装仍会核对兼容组。")
            }
            if (plan.action == "saves" || plan.action == "resources" && !plan.keepSaves) Text("将删除此游戏的本地存档和 App 内备份，无法撤销。外部已导出的文件保留。建议先导出重要进度。", color = Error)
            if (plan.action == "old-versions") Text("只回收上方列出的版本。当前有效版、合格回退版和存档引用保留；存档、设置及外部备份不删除。", color = Warning)
            if (plan.action == "cache") Text("缓存会在下次启动时重建，资源、存档与备份保留。")
            if (plan.action == "settings") Text("操作布局、画面和声音偏好恢复默认，下次启动生效；资源、存档与备份保留。")
            if (plan.action == "temporary") Text("只清理已识别的无引用临时文件；未知材料和待处理存档草稿保留。")
            Text("若范围在确认前发生变化，会停止并要求重新检查。", color = Secondary)
        }
    }, confirmButton = { TextButton(enabled = !working, onClick = execute) { Text(if (working) "正在处理…" else "确认$title", color = if (plan.action in setOf("saves", "resources")) Error else Accent) } }, dismissButton = { TextButton(enabled = !working, onClick = dismiss) { Text("取消") } })
}

@Composable private fun CleanupResult(receipt: JSONObject) {
    Group("最近一次清理结果") {
        Text(if (receipt.optBoolean("complete")) "已完成已确认范围的清理" else "清理未全部完成，请查看保留项后重试", color = if (receipt.optBoolean("complete")) Accent else Warning)
        InfoRow("实际减少的文件大小", formatBytes(receipt.optString("deleted_bytes", "0").toLongOrNull() ?: 0))
        InfoRow("仍保留的文件大小", if (receipt.isNull("remaining_bytes")) "暂无法确认，不能按 0 计算" else formatBytes(receipt.optString("remaining_bytes", "0").toLongOrNull() ?: 0))
        InfoRow("当前磁盘可用", formatBytes(receipt.optString("available_bytes", "0").toLongOrNull() ?: 0))
        receipt.optJSONArray("entries")?.let { values -> repeat(values.length()) { i -> val item = values.getJSONObject(i); Text(item.optString("label") + if (item.optBoolean("protected")) " · 仍有引用，已保留" else " · 剩余 " + if (item.isNull("remaining_bytes")) "未知" else formatBytes(item.getString("remaining_bytes").toLong()), color = Secondary, fontSize = 12.sp) } }
        receipt.optJSONArray("notes")?.strings()?.forEach { Text(it, color = Secondary, fontSize = 12.sp) }
    }
}

@Composable private fun RecoveryPanel(repository: HallRepository, model: HallViewModel) {
    var report by remember { mutableStateOf("") }; var confirm by remember { mutableStateOf(false) }
    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        if (uri != null) model.perform {
            try { repository.operationLock.withLock { RecoveryAccess(repository.context).export(uri) }; model.notice.value = "已导出未校验的存档保全副本。此文件供恢复分析，不能直接作为普通存档导入。" }
            catch (_: Exception) {
                runCatching { android.provider.DocumentsContract.deleteDocument(repository.context.contentResolver, uri) }
                throw IllegalStateException("保全导出未完成，源文件保持保留。请检查目标位置是否留下不完整文件，再选择其他位置重试。")
            }
        }
    }
    SecondaryButton("查看只读恢复诊断") { model.perform { val value = RecoveryAccess(repository.context).diagnostic().toString(2); withContext(Dispatchers.Main) { report = value } } }
    SecondaryButton("导出存档保全副本") { confirm = true }
    if (report.isNotEmpty()) AlertDialog(onDismissRequest = { report = "" }, title = { Text("只读恢复诊断") }, text = { Text(report, Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()), fontSize = 12.sp) }, confirmButton = { TextButton({ report = "" }) { Text("关闭") } })
    if (confirm) AlertDialog(onDismissRequest = { confirm = false }, title = { Text("导出存档保全副本？") }, text = { Text("将复制本机所有游戏的存档目录及本地备份（包含未完成的恢复材料）到你选择的位置。文件可能包含私人游戏进度，请自行妥善保管。此入口不读取数据库，不修复或删除原数据；副本标记为未校验，不能直接作为普通备份导入。运行中的游戏会阻止导出。") }, confirmButton = { TextButton({ confirm = false; export.launch("NsA-${System.currentTimeMillis()}.nsa-preservation.zip") }) { Text("选择保存位置") } }, dismissButton = { TextButton({ confirm = false }) { Text("取消") } })
}

@Composable private fun ScrollPage(content: @Composable ColumnScope.() -> Unit) { Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(20.dp), content = content) }
@Composable private fun PageHeading(title: String, subtitle: String) { Column(Modifier.padding(top = 8.dp, bottom = 4.dp)) { Text(title, fontSize = 28.sp, lineHeight = 36.sp, fontWeight = FontWeight.Bold); if (subtitle.isNotBlank()) Text(subtitle, Modifier.padding(top = 8.dp), fontSize = 14.sp, color = Secondary) } }
@Composable private fun Welcome(continueAction: () -> Unit) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(vertical = 32.dp), verticalArrangement = Arrangement.spacedBy(32.dp)) {
        Column {
            Text("NsA", fontSize = 52.sp, fontWeight = FontWeight.Black)
            Text("你的游戏\n随时出发", Modifier.padding(top = 24.dp), fontSize = 38.sp, lineHeight = 52.sp, fontWeight = FontWeight.Bold)
            Text("一个熟悉的入口，连接你的下一段旅程。", Modifier.padding(top = 20.dp), color = Secondary, lineHeight = 26.sp)
        }
        Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
            listOf(Icons.Outlined.Explore to "发现喜欢的游戏", Icons.Outlined.Download to "下载、校验并准备好资源", Icons.Outlined.SportsEsports to "进入横屏游戏，退出回到这里").forEach { (icon, label) ->
                Row(verticalAlignment = Alignment.CenterVertically) { Icon(icon, null, tint = Accent); Text(label, Modifier.padding(start = 16.dp)) }
            }
            Text("使用前可查看隐私说明与组件许可。需要联网的操作会在相应页面提示。", color = Secondary, fontSize = 12.sp)
            PrimaryButton("进入游戏大厅", Icons.Outlined.ArrowForward, continueAction)
        }
    }
}
@Composable private fun PrimaryButton(label: String, icon: ImageVector = Icons.Outlined.ArrowForward, onClick: () -> Unit) { Button(onClick, Modifier.fillMaxWidth().heightIn(min = 56.dp), shape = RoundedCornerShape(14.dp)) { Icon(icon, null); Spacer(Modifier.width(10.dp)); Text(label, fontSize = 16.sp, fontWeight = FontWeight.SemiBold) } }
@Composable private fun SecondaryButton(label: String, onClick: () -> Unit) { OutlinedButton(onClick, Modifier.fillMaxWidth().heightIn(min = 48.dp), shape = RoundedCornerShape(14.dp)) { Text(label) } }
@Composable private fun Group(title: String, content: @Composable ColumnScope.() -> Unit) { Column(verticalArrangement = Arrangement.spacedBy(12.dp)) { Text(title, fontSize = 18.sp, fontWeight = FontWeight.SemiBold); Surface(shape = RoundedCornerShape(16.dp), color = Surface, border = BorderStroke(1.dp, Border)) { Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp), content = content) } } }
@Composable private fun SettingRow(title: String, description: String, icon: ImageVector, onClick: () -> Unit) { Row(Modifier.fillMaxWidth().heightIn(min = 64.dp).clip(RoundedCornerShape(12.dp)).clickable(onClick = onClick).padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) { Icon(icon, null, tint = Secondary); Column(Modifier.weight(1f).padding(horizontal = 14.dp)) { Text(title, fontSize = 16.sp); Text(description, fontSize = 12.sp, color = Secondary, modifier = Modifier.padding(top = 4.dp)) }; Icon(Icons.Outlined.ChevronRight, null, tint = Secondary) } }
@Composable private fun SwitchRow(title: String, description: String, checked: Boolean, enabled: Boolean = true, onChange: (Boolean) -> Unit) { Row(Modifier.fillMaxWidth().heightIn(min = 64.dp), verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f).padding(end = 12.dp)) { Text(title); Text(description, fontSize = 12.sp, color = Secondary) }; Switch(checked, onChange, enabled = enabled, modifier = Modifier.semantics { contentDescription = title }) } }
@Composable private fun CheckRow(label: String, checked: Boolean, enabled: Boolean = true, onChange: (Boolean) -> Unit) { Row(Modifier.fillMaxWidth().heightIn(min = 48.dp).clickable(enabled = enabled) { onChange(!checked) }, verticalAlignment = Alignment.CenterVertically) { Checkbox(checked, onChange, enabled = enabled); Text(label, fontSize = 14.sp) } }
@Composable private fun InfoRow(label: String, value: String) { Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp)) { Text(label, color = Secondary, fontSize = 14.sp, modifier = Modifier.weight(1f)); Text(value, fontSize = 14.sp, modifier = Modifier.weight(1.3f)) } }
@Composable private fun Notice(text: String) { Surface(shape = RoundedCornerShape(14.dp), color = Accent.copy(alpha = .07f)) { Text(text, Modifier.padding(16.dp), fontSize = 14.sp, color = Secondary, lineHeight = 23.sp) } }
@Composable private fun Empty(title: String, message: String, icon: ImageVector, action: String, onClick: () -> Unit) { Column(Modifier.fillMaxWidth().padding(vertical = 32.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(16.dp)) { Surface(shape = RoundedCornerShape(24.dp), color = Raised) { Icon(icon, null, Modifier.padding(22.dp).size(40.dp), tint = Accent) }; Text(title, fontSize = 20.sp, fontWeight = FontWeight.SemiBold); Text(message, color = Secondary, fontSize = 14.sp, lineHeight = 24.sp); OutlinedButton(onClick, shape = RoundedCornerShape(14.dp)) { Text(action) } } }
@Composable private fun MessageCard(title: String, description: String, icon: ImageVector, action: String, onClick: () -> Unit) { Surface(shape = RoundedCornerShape(16.dp), color = Raised) { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { Row { Icon(icon, null, tint = Warning); Text(title, Modifier.padding(start = 10.dp), fontWeight = FontWeight.SemiBold) }; Text(description, color = Secondary, fontSize = 14.sp); TextButton(onClick) { Text(action) } } } }
@Composable private fun SearchField(query: String, onChange: (String) -> Unit, onSearch: () -> Unit) { OutlinedTextField(query, { onChange(limitCodePoints(it, 64)) }, Modifier.fillMaxWidth().heightIn(min = 56.dp), label = { Text("搜索游戏") }, placeholder = { Text("输入名称或别名") }, keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search), keyboardActions = KeyboardActions(onSearch = { onSearch() }), leadingIcon = { Icon(Icons.Outlined.Search, null) }, trailingIcon = { IconButton(onSearch) { Icon(Icons.Outlined.ArrowForward, "搜索") } }, shape = RoundedCornerShape(12.dp), singleLine = true) }
@OptIn(ExperimentalLayoutApi::class)
@Composable private fun GenreChips(selected: String, onSelect: (String) -> Unit) { FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) { listOf("" to "全部类型", "adventure" to "冒险", "action" to "动作", "puzzle" to "益智", "role_playing" to "角色扮演").forEach { (key, label) -> FilterChip(selected == key, { onSelect(key) }, label = { Text(label) }, modifier = Modifier.heightIn(min = 48.dp)) } } }
@OptIn(ExperimentalLayoutApi::class)
@Composable private fun CatalogueFilters(selected: String, onSelect: (String) -> Unit) { FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) { listOf("verified" to "本机可玩", "installed" to "已安装", "experimental" to "待验证", "all" to "全部状态").forEach { (key, label) -> FilterChip(selected == key, { onSelect(key) }, label = { Text(label) }, modifier = Modifier.heightIn(min = 48.dp)) } } }
@Composable private fun Cover(summary: JSONObject, height: Int) {
    val url = summary.optString("cover_url")
    Box(Modifier.fillMaxWidth().height(height.dp).clip(RoundedCornerShape(12.dp)).background(Raised), contentAlignment = Alignment.Center) {
        if (!LocalCoversEnabled.current) {
            Icon(Icons.Outlined.SportsEsports, null, tint = Secondary, modifier = Modifier.size(32.dp))
        } else if (url.startsWith("https://")) {
            val fallback = painterResource(R.drawable.cover_placeholder)
            AsyncImage(url, summary.optString("name"), Modifier.fillMaxSize(), placeholder = fallback, error = fallback, contentScale = ContentScale.Crop)
        } else if (summary.optString("game_id") == "nsa-2048") {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    listOf("2", "4", "8").forEachIndexed { index, value ->
                        Surface(modifier = Modifier.weight(1f), shape = RoundedCornerShape(6.dp), color = listOf(Accent, Color(0xFFB1DDE0), Color(0xFFE8C47E))[index]) {
                            Box(Modifier.padding(vertical = 4.dp), contentAlignment = Alignment.Center) { Text(value, color = Bg, fontWeight = FontWeight.Bold, fontSize = 12.sp, maxLines = 1) }
                        }
                    }
                }
                Text("2048", fontSize = if (height >= 140) 42.sp else 28.sp, fontWeight = FontWeight.Black, color = Accent)
            }
        } else {
            Image(painterResource(R.drawable.cover_placeholder), summary.optString("name"), Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
        }
    }
}

@Composable private fun Featured(summary: JSONObject, game: GameRecord?, onPlay: () -> Unit, onManage: (() -> Unit)?, onOpen: () -> Unit = onPlay, playLabel: String? = null) {
    val fontScale = LocalDensity.current.fontScale
    Surface(shape = RoundedCornerShape(16.dp), border = BorderStroke(1.dp, Border), color = Surface) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Column(Modifier.clip(RoundedCornerShape(12.dp)).clickable(onClick = onOpen), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Cover(summary, 156)
                CardSupport(summary, if (onManage != null) game?.activeRelease.orEmpty() else "")
                Text(summary.optString("name"), fontSize = 20.sp, lineHeight = 28.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
            }
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Icon(if (game?.activeRelease?.isNotEmpty() == true) Icons.Outlined.CheckCircle else Icons.Outlined.Explore, null, tint = Accent, modifier = Modifier.size(16.dp))
                Text(if (playLabel == "资源需要修复") "待修复" else if (game?.activeRelease?.isNotEmpty() == true) "已安装" else "等待探索", color = Accent, fontSize = 12.sp)
                if (game != null && game.lastPlayed > 0) Text("· " + DateTimeFormatter.ofPattern("MM-dd HH:mm").withZone(ZoneId.systemDefault()).format(Instant.ofEpochMilli(game.lastPlayed)), color = Secondary, fontSize = 12.sp)
            }
            val label = playLabel ?: if (game?.activeRelease?.isNotEmpty() == true && onManage != null) "继续游戏" else "查看游戏"
            BoxWithConstraints {
                if (onManage != null && maxWidth >= 300.dp && fontScale <= 1.3f) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.weight(1.2f)) { PrimaryButton(label, Icons.Outlined.PlayArrow, onPlay) }
                        OutlinedButton(onManage, Modifier.weight(1f).heightIn(min = 56.dp), shape = RoundedCornerShape(14.dp)) {
                            Icon(Icons.Outlined.Settings, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("管理游戏", fontSize = 14.sp)
                        }
                    }
                } else Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    PrimaryButton(label, Icons.Outlined.PlayArrow, onPlay)
                    if (onManage != null) SecondaryButton("管理游戏", onManage)
                }
            }
        }
    }
}

@Composable private fun CompactGame(summary: JSONObject, game: GameRecord?, onClick: () -> Unit) {
    Surface(onClick, shape = RoundedCornerShape(12.dp), color = Surface, border = BorderStroke(1.dp, Border)) {
        Column(Modifier.padding(6.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Cover(summary, 96)
            CardSupport(summary, game?.activeRelease.orEmpty())
            Text(summary.optString("name"), fontSize = 14.sp, lineHeight = 20.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis)
            Text(if (game?.activeRelease?.isNotEmpty() == true) "已安装 " + summary.optString("_installed_version", game.activeRelease) else "查看详情", color = Accent, fontSize = 12.sp)
        }
    }
}
@Composable private fun GameRow(summary: JSONObject, game: GameRecord?, showInstalledVersion: Boolean = false, onClick: () -> Unit) { Surface(onClick, shape = RoundedCornerShape(16.dp), color = Surface, border = BorderStroke(1.dp, Border)) { Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) { Box(Modifier.width(82.dp)) { Cover(summary, 82) }; Column(Modifier.weight(1f).padding(start = 14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { Text(summary.optString("name"), fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis); CardSupport(summary, if (showInstalledVersion) game?.activeRelease.orEmpty() else ""); Text(if (game?.activeRelease?.isNotEmpty() == true) "已安装" else summary.optString("download_bytes").toLongOrNull()?.let(::formatBytes) ?: "查看游戏", color = Accent, fontSize = 12.sp) }; Icon(Icons.Outlined.ChevronRight, null, tint = Secondary) } } }
@Composable private fun CardSupport(summary: JSONObject, activeRelease: String = "") {
    if (activeRelease.isNotBlank() && summary.optString("_installed_version").isNotBlank()) Text("已安装 " + summary.getString("_installed_version"), color = Secondary, fontSize = 12.sp)
    val target = activeRelease.ifBlank { summary.optString("release_id") }
    val state = if (target in LocalBlockedVersions.current) "blocked" else org.nsa.hall.security.cardSupportState(summary, activeRelease)
    val label = if (state == "blocked") supportLabel(state) else if (activeRelease.isNotBlank() && activeRelease != summary.optString("release_id")) "已安装版本尚未验证" else supportLabel(state)
    Text(listOf(genreLabel(summary.optString("genre")), label).filter { it.isNotBlank() }.joinToString(" · "),
        color = if (state == "verified") Accent else Secondary, fontSize = 12.sp, lineHeight = 18.sp)
}
private fun supportLabel(state: String) = when (state) {
    "verified" -> "已验证适配"; "experimental" -> "实验适配"; "unsupported" -> "设备暂不支持"
    "app_update_required" -> "需要更新 App"; "blocked" -> "版本已暂停"; else -> "尚未验证"
}
private fun genreLabel(value: String) = mapOf("adventure" to "冒险", "action" to "动作", "puzzle" to "益智", "role_playing" to "角色扮演", "simulation" to "模拟", "strategy" to "策略", "sports" to "体育", "racing" to "竞速", "other" to "其他")[value] ?: value
private fun languageLabel(value: String) = when (value) { "zh-CN", "zh-Hans" -> "简体中文"; "zh-TW", "zh-Hant" -> "繁体中文"; else -> java.util.Locale.forLanguageTag(value).getDisplayName(java.util.Locale.SIMPLIFIED_CHINESE).ifBlank { value } }
private fun moduleAvailable(repository: HallRepository, install: InstallRecord?): Boolean = install?.let { runCatching { repository.trust.slot(JSONObject(it.manifest), verifyFile = false) }.isSuccess } ?: false
@Composable private fun InputEvidence(detail: JSONObject, compatibility: JSONObject?) {
    val declared = detail.getJSONArray("input_modes").strings()
    val proof = compatibility?.optJSONObject("evidence_summary")
    val tested = proof?.optJSONArray("input_modes_tested")?.strings().orEmpty().filter { it in declared }
    if (compatibility?.optString("status") == "verified" && proof?.optBoolean("input_passed") == true && tested.isNotEmpty())
        InfoRow("本机已验证操作", tested.joinToString("、") { inputLabel(it) })
    else Notice("操作方式为开发者声明；当前设备尚无逐项操作验证记录。")
    if (declared.isNotEmpty() && "touch" !in declared) Notice("此内容未声明触屏操作，请在下载前准备 " + declared.joinToString("、") { inputLabel(it) } + "；以本机验证范围为准。")
}
private fun inputLabel(value: String) = mapOf("touch" to "触屏", "gamepad" to "手柄", "controller" to "手柄", "keyboard" to "键盘", "keyboard_mouse" to "键鼠")[value] ?: value
private fun detailSpace(repository: HallRepository, value: JSONObject) = repository.additionalBytes(JSONObject().put("archive", JSONObject().put("bytes", value.getString("download_bytes"))).put("unpacked_bytes", value.getString("unpacked_bytes")).put("working_bytes", value.getString("working_bytes"))
    .put("file_index", JSONObject().put("bytes", value.optString("file_index_bytes", "67108864"))).put("chunk_index", JSONObject().put("bytes", value.optString("chunk_index_bytes", "16777216"))), 0, 0)
@Composable private fun Compatibility(value: JSONObject?) {
    val evidence = value?.optJSONObject("evidence_summary")
    var expanded by rememberSaveable(value?.optString("evidence_id")) { mutableStateOf(false) }
    val status = value?.optString("status") ?: "unverified"
    AssistChip(onClick = { expanded = !expanded }, label = { Text(supportLabel(status)) }, leadingIcon = { Icon(Icons.Outlined.Info, "查看适配说明", Modifier.size(16.dp)) })
    value?.optJSONArray("known_limitations")?.let { array -> repeat(array.length()) {
        val text = array.getString(it)
        Text(if (text.startsWith("Actual gameplay and save/reload are not ")) "此设备尚未完成正式试玩及存档重读验收。" else text, color = Warning, fontSize = 13.sp)
    } }
    if (expanded) Group("验证范围") {
        if (evidence == null) Text("当前组合没有可查看的适用验证记录。实验结果与正式可玩验收分别标注。", color = Secondary)
        else {
            val recorded = runCatching { java.time.Instant.parse(evidence.getString("recorded_at")).atZone(java.time.ZoneId.systemDefault()).format(java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm")) }.getOrDefault(evidence.optString("recorded_at"))
            InfoRow("记录时间（本地）", recorded)
            val seconds = evidence.optLong("duration_seconds")
            InfoRow("测试时长", "${seconds / 60} 分 ${seconds % 60} 秒")
            Text(evidence.optString("scene_description").ifBlank { "只覆盖记录中的测试场景，不代表全部关卡或所有游玩情况。" }, color = Secondary)
            evidence.optJSONObject("capability")?.optString("gpu_family")?.takeIf { it.isNotBlank() }?.let { InfoRow("测试图形设备", it) }
            if (evidence.has("average_fps")) InfoRow("平均帧率", "%.1f FPS".format(evidence.getDouble("average_fps")))
            InfoRow("输入操作", if (evidence.optBoolean("input_passed")) "已通过" else "尚未通过")
            InfoRow("存档重读", if (evidence.optBoolean("save_reload_passed")) "已通过" else "尚未通过")
            Text("记录适用于对应的 App、运行组件、驱动与设备条件；条件变化后需要重新判断。", color = Secondary, fontSize = 13.sp)
            Text("验证记录：" + evidence.getString("evidence_id"), color = Secondary, fontSize = 12.sp)
        }
    }
}

@Composable private fun Downloads(tasks: List<TransferRecord>, games: List<GameRecord>, action: (String, String) -> Unit, open: (String) -> Unit, discover: () -> Unit, target: String = "") {
    val active = orderedTransfers(tasks.filter { it.state !in listOf("completed", "cancelled") })
    val runnable = active.filter { it.intent == "run" && it.ownerGameId == it.gameId && it.state != "failed" }
    val history = orderedTransfers(tasks.filter { it.state in listOf("completed", "cancelled") }).reversed()
    val listState = rememberLazyListState()
    LaunchedEffect(target, active.size, history.size) {
        val index = active.indexOfFirst { it.id == target }
        val oldIndex = history.indexOfFirst { it.id == target }
        if (index >= 0) listState.scrollToItem(index + 2)
        else if (oldIndex >= 0) listState.scrollToItem(1 + (if (active.isNotEmpty()) active.size + 1 else 0) + 1 + oldIndex)
    }
    LazyColumn(state = listState, verticalArrangement = Arrangement.spacedBy(16.dp), contentPadding = PaddingValues(bottom = 24.dp)) {
        item { PageHeading("下载中心", "每一步进度，都有迹可循") }
        if (tasks.isEmpty()) item { Empty("下载列表空空的", "去发现喜欢的游戏，确认下载后可在这里管理任务。", Icons.Outlined.Download, "发现游戏", discover) }
        if (active.isNotEmpty()) item { Text("准备中的游戏 · 按加入顺序处理", color = Secondary, fontSize = 13.sp) }
        items(active, key = { it.id }) { task ->
            val name = games.firstOrNull { it.id == task.gameId }?.let { JSONObject(it.summary).optString("name") } ?: "游戏资源"
            val rank = runnable.indexOfFirst { it.id == task.id }
            TransferCard(task, name, { action(task.id, it) }, { open(task.gameId) }, if (rank >= 0) "处理顺序 ${rank + 1} · 暂停或条件未满足时继续下一项" else "暂停、失败与取消清理不占用下载顺序")
        }
        if (history.isNotEmpty()) item { Text("最近完成与取消", style = MaterialTheme.typography.titleMedium) }
        items(history, key = { it.id }) { task ->
            val name = games.firstOrNull { it.id == task.gameId }?.let { JSONObject(it.summary).optString("name") } ?: "游戏资源"
            TransferCard(task, name, { action(task.id, it) }, { open(task.gameId) })
        }
    }
}
@Composable private fun TransferCard(task: TransferRecord, name: String, action: (String) -> Unit, open: () -> Unit, order: String = "") {
    val currentBytes by rememberUpdatedState(task.bytes)
    var speed by remember(task.id, task.state) { mutableDoubleStateOf(0.0) }
    LaunchedEffect(task.id, task.state) {
        if (task.state == "downloading") {
            var previous = currentBytes
            var sampled = android.os.SystemClock.elapsedRealtime()
            while (true) {
                delay(3000)
                val now = android.os.SystemClock.elapsedRealtime()
                val delta = currentBytes - previous
                val next = if (delta > 0) delta.toDouble() * 1000 / (now - sampled).coerceAtLeast(1) else 0.0
                speed = if (next == 0.0 || speed == 0.0) next else speed * .4 + next * .6
                previous = currentBytes; sampled = now
            }
        }
    }
    Surface(shape = RoundedCornerShape(16.dp), color = Surface, border = BorderStroke(1.dp, Border)) {
        Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(name, fontWeight = FontWeight.SemiBold)
            val target = remember(task.manifest) { runCatching { JSONObject(task.manifest) }.getOrNull() }
            Text("目标版本 " + (target?.optString("game_version")?.ifBlank { task.releaseId } ?: task.releaseId) + " · 下载 " + formatBytes(task.total), color = Secondary, fontSize = 12.sp)
            val presentation = taskPresentation(task.state, task.intent)
            Text(presentation.label, color = if (task.state == "failed") Error else Accent)
            if (order.isNotEmpty()) Text(order, color = Secondary, fontSize = 12.sp)
            val progress = if (task.total <= 0L) 0f else (task.bytes.toDouble() / task.total).toFloat().coerceIn(0f, 1f)
            if (task.state in setOf("verifying", "installing")) LinearProgressIndicator(modifier = Modifier.fillMaxWidth().height(6.dp))
            else LinearProgressIndicator(progress = { progress }, modifier = Modifier.fillMaxWidth().height(6.dp).clip(RoundedCornerShape(3.dp)))
            Text("文件下载：" + formatBytes(task.bytes) + if (task.total > 0L) " / " + formatBytes(task.total) + " · " + (progress * 100).toInt() + "%" else " · 总量待确认", color = Secondary, fontSize = 12.sp)
            if (task.state == "downloading") Text(if (speed > 0) {
                val seconds = ((task.total - task.bytes).coerceAtLeast(0) / speed).toLong()
                formatBytes(speed.toLong()) + "/s · " + if (task.total <= 0L) "剩余时间待确认" else if (seconds < 60) "预计不足 1 分钟" else "预计约 ${(seconds + 59) / 60} 分钟"
            } else "正在估算速度与剩余时间…", color = Secondary, fontSize = 12.sp)
            if (task.error.isNotBlank()) Text(task.error, color = Error, fontSize = 12.sp)
            if (task.blockers.contains("game_running")) Text("游玩期间暂停资源准备，退出游戏后按网络条件恢复。", color = Secondary, fontSize = 12.sp)
            if (task.intent != "cancel" && task.blockers.contains("cellular_consent")) TextButton(onClick = { action("cellular") }) { Text("允许此任务使用移动网络") }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (task.intent != "cancel" && task.state in listOf("paused", "system_paused", "failed", "waiting")) TextButton(onClick = { action(if (task.state == "failed") "retry" else "resume") }) { Text("继续") }
                else if (presentation.pause) TextButton(onClick = { action("pause") }) { Text("暂停") }
                if (presentation.cancel) TextButton(onClick = { action("cancel") }) { Text("取消任务") }
                if (task.state in listOf("completed", "cancelled") && task.error.isNotBlank()) TextButton(onClick = { action("cleanup") }) { Text("重试清理") }
                if (task.state in listOf("installing", "verifying", "completed")) TextButton(onClick = open) { Text("查看准备进度") }
            }
        }
    }
}

private data class DiagnosticAttachment(val file: File, val report: String, val digest: String)

private data class FeedbackLeaveGuard(val dirty: () -> Boolean, val pending: () -> Boolean, val save: suspend () -> Unit, val discard: suspend () -> Unit)

@OptIn(ExperimentalLayoutApi::class)
@Composable private fun FeedbackForm(repository: HallRepository, model: HallViewModel, game: String, privacy: () -> Unit, guardChanged: (FeedbackLeaveGuard?) -> Unit, submitted: (String) -> Unit) {
    val outbox = remember { FeedbackOutbox(repository.context) }
    val endpoint = model.settings.collectAsStateWithLifecycle().value.endpoint.trimEnd('/')
    val scopeKey = remember(endpoint, game) { outbox.scope(endpoint, game) }
    val owner = remember(scopeKey) { java.util.UUID.randomUUID().toString() }
    var revision by rememberSaveable(scopeKey) { mutableLongStateOf(0L) }
    var description by rememberSaveable(scopeKey) { mutableStateOf("") }; var contact by rememberSaveable(scopeKey) { mutableStateOf("") }
    var diagnostics by rememberSaveable(scopeKey) { mutableStateOf(false) }; var category by rememberSaveable(scopeKey) { mutableStateOf("other") }
    var loaded by remember(scopeKey) { mutableStateOf(false) }; var active by remember(scopeKey) { mutableStateOf(true) }
    var fieldError by rememberSaveable { mutableStateOf("") }; var contactError by rememberSaveable { mutableStateOf("") }
    var hasPending by remember(scopeKey) { mutableStateOf(false) }; var newConfirmation by remember(scopeKey) { mutableStateOf(false) }
    var preview by remember(scopeKey) { mutableStateOf<DiagnosticAttachment?>(null) }
    val working by model.working.collectAsStateWithLifecycle()
    fun draft() = JSONObject().put("category", category).put("description", description).put("contact", contact).put("diagnostics", diagnostics).put("game_id", game)
    DisposableEffect(scopeKey) {
        active = true
        guardChanged(FeedbackLeaveGuard(
            { loaded && (description.isNotBlank() || contact.isNotBlank() || diagnostics || category != "other") },
            { working || hasPending },
            { val value = draft(); val number = revision; withContext(Dispatchers.IO) { outbox.saveDraft(owner, scopeKey, number, value) }; Unit },
            { val number = revision; withContext(Dispatchers.IO) { outbox.discardDraft(owner, scopeKey, number) }; Unit }))
        onDispose { active = false; guardChanged(null); preview?.file?.delete() }
    }
    LaunchedEffect(scopeKey) {
        val state = withContext(Dispatchers.IO) { outbox.open(scopeKey, owner) }
        val saved = state.optJSONObject("draft")?.takeIf { state.optString("draft_scope", scopeKey) == scopeKey && it.optString("game_id") == game }
        val savedRevision = state.optLong("draft_revision", 0)
        val acknowledged = if (state.optString("ack_scope") == scopeKey) state.optLong("ack_revision", -1) else -1
        if (revision <= acknowledged) {
            description = ""; contact = ""; diagnostics = false; category = "other"; revision = acknowledged + 1
        }
        if (saved != null && (description.isEmpty() || revision <= savedRevision)) {
            description = saved.optString("description"); contact = saved.optString("contact"); category = saved.optString("category", "other"); diagnostics = saved.optBoolean("diagnostics")
            revision = maxOf(savedRevision, acknowledged + 1)
        }
        loaded = true
    }
    LaunchedEffect(revision, loaded) {
        if (loaded) {
            val value = draft(); val number = revision; delay(250)
            hasPending = withContext(Dispatchers.IO) { outbox.saveDraft(owner, scopeKey, number, value); outbox.pending(outbox.semantic(endpoint, value)) != null }
        }
    }
    fun submit(attachment: DiagnosticAttachment?, value: JSONObject, number: Long) { model.perform {
        require(repository.api.endpoint() == endpoint) { "服务地址已变化，草稿仍保留；请重新打开反馈后提交" }
        outbox.saveDraft(owner, scopeKey, number, value)
        val semantic = outbox.semantic(endpoint, value)
        val prior = outbox.pending(semantic)
        if (value.getBoolean("diagnostics") && prior == null && attachment == null) {
            val prepared = prepareDiagnostic(repository)
            withContext(Dispatchers.Main) { if (active) preview = prepared else prepared.file.delete() }
            return@perform
        }
        val intent = prior ?: run {
            val body = JSONObject().put("category", value.getString("category")).put("description", value.getString("description").trim())
            if (value.getString("contact").isNotBlank()) body.put("contact", value.getString("contact").trim())
            if (game.isNotBlank()) body.put("game_id", game)
            if (value.getBoolean("diagnostics")) body.put("diagnostic_upload_id", uploadDiagnostic(repository, attachment ?: error("请先预览并确认诊断附件")))
            outbox.freeze(semantic, body)
        }
        attachment?.file?.delete()
        withContext(Dispatchers.Main) { if (active) hasPending = true }
        outbox.requireRetryWindow(intent)
        try {
            val receipt = repository.api.request("/v1/feedback", JSONObject(intent.getJSONObject("body").toString()), idempotencyKey = intent.getString("key"))
            outbox.completed(intent, scopeKey, number, value)
            withContext(Dispatchers.Main) {
                if (active) {
                    if (revision == number) { description = ""; contact = ""; diagnostics = false; category = "other"; revision++ }
                    submitted(receipt.getString("ticket_id"))
                } else model.notice.value = "反馈已受理，编号：" + receipt.getString("ticket_id")
            }
        } catch (error: ApiException) {
            if (error.code == "FEEDBACK_INVALID" || error.code == "REQUEST_INVALID" && error.status == 422) withContext(Dispatchers.Main) { if (active) fieldError = "服务未接受此描述，请检查字符数量及内容后重试；草稿已保留" }
            else throw error
        }
    } }
    ScrollPage {
        PageHeading("帮助与反馈", "把问题描述清楚，帮助我们定位")
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) { listOf("download" to "下载", "game_runtime" to "运行", "save" to "存档", "other" to "其他").forEach { (key, label) -> FilterChip(category == key, { category = key; revision++ }, enabled = loaded && !working, label = { Text(label) }) } }
        OutlinedTextField(description, { description = limitCodePoints(it, 2000); fieldError = ""; revision++ }, enabled = loaded && !working, label = { Text("问题描述（至少 10 个字符）") }, minLines = 6, modifier = Modifier.fillMaxWidth(), isError = fieldError.isNotBlank(), supportingText = { Text(fieldError.ifBlank { "${codePoints(description)} / 2000" }) })
        OutlinedTextField(contact, { contact = limitCodePoints(it, 254); contactError = ""; revision++ }, enabled = loaded && !working, label = { Text("联系方式（可选）") }, singleLine = true, modifier = Modifier.fillMaxWidth(), isError = contactError.isNotBlank(), supportingText = { if (contactError.isNotBlank()) Text(contactError) })
        CheckRow("本次附加经过筛选的诊断信息", diagnostics, enabled = loaded && !working) { diagnostics = it; revision++ }
        TextButton(privacy) { Text("查看诊断内容与保留期限") }
        if (hasPending) Notice("上次受理结果尚未确认。重试沿用原内容、诊断附件和提交标识；修改内容或撤回附件同意会构成新的反馈。")
        Button({
            fieldError = feedbackDescriptionError(description); contactError = if (codePoints(contact.trim()) <= 254) "" else "联系方式最多 254 个字符"
            if (fieldError.isBlank() && contactError.isBlank()) submit(null, draft(), revision)
        }, Modifier.fillMaxWidth().heightIn(min = 56.dp), enabled = loaded && !working && preview == null) { Text(if (hasPending) "重试上次提交" else if (diagnostics) "预览诊断并提交" else "提交反馈") }
        if (hasPending) TextButton({ newConfirmation = true }, enabled = !working) { Text("新建反馈") }
    }
    if (newConfirmation) AlertDialog(onDismissRequest = { newConfirmation = false }, title = { Text("另行新建反馈？") }, text = { Text("上次请求可能已被受理。新建后会使用新的提交标识，可能形成重复工单，请先核实。") }, confirmButton = { TextButton({ model.perform { outbox.newIntent(); withContext(Dispatchers.Main) { if (active) { hasPending = false; newConfirmation = false } } } }) { Text("确认新建") } }, dismissButton = { TextButton({ newConfirmation = false }) { Text("保留原提交") } })
    preview?.let { attachment ->
        fun discard() { attachment.file.delete(); preview = null }
        AlertDialog(onDismissRequest = ::discard, title = { Text("确认本次诊断附件") }, text = {
            Column(Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("压缩后 ${formatBytes(attachment.file.length())} · diagnostic.json · 保留 30 天")
                Text("以下为将要上传的完整诊断内容。确认后上传这份附件。", color = Secondary); Text(attachment.report, fontSize = 12.sp)
            }
        }, confirmButton = { TextButton({ preview = null; submit(attachment, draft(), revision) }) { Text("确认附件并提交") } }, dismissButton = { TextButton(::discard) { Text("取消") } })
    }
}

private suspend fun prepareDiagnostic(repository: HallRepository): DiagnosticAttachment {
    val directory = File(repository.context.cacheDir, "diagnostics").apply { mkdirs() }; val archive = File(directory, "diagnostic-${System.currentTimeMillis()}.zip")
    directory.listFiles()?.filter { System.currentTimeMillis() - it.lastModified() > 86400000L }?.forEach { it.delete() }
    val report = JSONObject().put("report_schema", 2).put("app_version", BuildConfig.VERSION_NAME).put("app_version_code", BuildConfig.VERSION_CODE).put("capability", repository.capability()).put("transfers", org.json.JSONArray(repository.dao.allTransfers().takeLast(100).map { org.nsa.hall.transfer.diagnosticTransfer(it) }))
    repository.api.catalogueTiming?.let { report.put("catalogue_timing", JSONObject(it.toString())) }
    report.put("sessions", org.json.JSONArray(repository.dao.recentSessionDiagnostics().map { org.nsa.hall.runtime.diagnosticSession(JSONObject(it.payload)) }))
    val readable = report.toString(2)
    require(readable.toByteArray(Charsets.UTF_8).size <= 1024 * 1024) { "诊断报告超过大小上限，请减少任务记录后重试" }
    ZipOutputStream(archive.outputStream()).use { zip -> zip.putNextEntry(ZipEntry("diagnostic.json")); zip.write(readable.toByteArray(Charsets.UTF_8)); zip.closeEntry() }
    return DiagnosticAttachment(archive, readable, sha256(archive))
}

private suspend fun uploadDiagnostic(repository: HallRepository, attachment: DiagnosticAttachment): String {
    val archive = attachment.file
    try {
        require(archive.isFile && sha256(archive) == attachment.digest) { "诊断附件已改变，请重新预览" }
        val grant = repository.api.request("/v1/diagnostic-uploads", JSONObject().put("bytes", archive.length().toString()).put("sha256", attachment.digest).put("content_type", "application/zip").put("consent_version", "1").put("consented_at", Instant.now().toString()))
        repository.api.upload(grant.getString("upload_url"), archive)
        repository.api.request("/v1/diagnostic-uploads/${grant.getString("upload_id")}/complete", JSONObject().put("sha256", attachment.digest))
        return grant.getString("upload_id")
    } finally { archive.delete() }
}

@Composable private fun UpdatePage(repository: HallRepository, model: HallViewModel, activity: MainActivity) {
    var update by remember { mutableStateOf<JSONObject?>(null) }
    var preview by remember { mutableStateOf<JSONObject?>(null) }
    var previewError by remember { mutableStateOf("") }
    var checked by remember { mutableStateOf(false) }
    val revocation by repository.trust.revocationRevision.collectAsStateWithLifecycle()
    val attempt by repository.dao.observeFact("app-update-attempt").collectAsStateWithLifecycle(null)
    val returnResult by repository.dao.observeFact("app-update-result").collectAsStateWithLifecycle(null)
    LaunchedEffect(update, revocation) {
        preview = null; previewError = ""
        val envelope = update ?: return@LaunchedEffect
        try {
            preview = withContext(Dispatchers.IO) {
                repository.trust.verify(envelope.toString().toByteArray(), "app_update").also {
                    require(it.getLong("version_code") > BuildConfig.VERSION_CODE && it.getString("application_id") == activity.packageName)
                }
            }
        } catch (error: kotlinx.coroutines.CancellationException) { throw error }
          catch (_: Exception) { previewError = "更新说明已失效或未通过校验，请重新检查更新。当前 App、游戏与进度保留。" }
    }
    ScrollPage {
        PageHeading("App 更新", "更新会保留游戏与本地进度")
        Group("当前版本") {
            Text(BuildConfig.VERSION_NAME, fontSize = 24.sp, fontWeight = FontWeight.Bold)
            Text(if (BuildConfig.DEBUG) "内部开发构建" else "正式应用构建", color = Secondary)
        }
        returnResult?.let { Notice("上次系统安装结果（历史记录）：" + it.value) }
        attempt?.value?.let(::JSONObject)?.takeIf { it.optString("stage") in setOf("ready", "permission_denied", "not_installed", "downloading") }?.let { pending ->
            Group("待安装更新") {
                Text(pending.getJSONObject("metadata").getString("version_name"))
                PrimaryButton("继续安装", Icons.Outlined.SystemUpdate) { model.perform { AppUpdater(repository).retry(activity) } }
            }
        }
        PrimaryButton("检查更新", Icons.Outlined.Refresh) { model.perform {
            withContext(Dispatchers.Main) { update = null; checked = false; previewError = "" }
            val envelope = repository.api.request("/v1/app-update" + AppUpdater(repository).query())
            withContext(Dispatchers.Main) { update = envelope.takeIf { it.length() > 0 }; checked = true }
        } }
        if (checked && update == null) Notice("当前服务没有可用的新版本。")
        if (previewError.isNotBlank()) Notice(previewError)
        else if (update != null && preview == null) Notice("正在核对更新说明，请稍候。")
        SecondaryButton("清理旧应用更新缓存") { model.perform {
            model.notice.value = "已清理 " + formatBytes(AppUpdater(repository).collect()) + "；待安装与系统正在使用的文件已保留"
        } }
        val envelope = update
        preview?.let { value -> if (envelope != null) Group("可用版本") {
            Text(value.getString("version_name"), fontWeight = FontWeight.Bold)
            Text(formatBytes(value.getJSONObject("apk").getString("bytes").toLong()), color = Secondary)
            Text(value.getString("release_notes"), color = Secondary)
            Notice("下载后会重新核对授权、摘要、包名、版本与安装签名，再交由系统确认。游戏资源与存档保留。")
            PrimaryButton("下载并安装更新", Icons.Outlined.SystemUpdate) { model.perform {
                val updater = AppUpdater(repository); val file = updater.prepare(envelope)
                withContext(Dispatchers.Main) { updater.install(activity, file) }
            } }
        } }
    }
}

@Composable private fun RollbackPage(repository: HallRepository, model: HallViewModel, game: String, done: () -> Unit) {
    var options by remember(game) { mutableStateOf<List<RollbackOption>?>(null) }
    var choice by remember(game) { mutableStateOf<Pair<RollbackOption, RollbackBackup?>?>(null) }
    val working by model.working.collectAsStateWithLifecycle()
    fun load() { model.perform {
        val available = ContentRollback(repository).options(game)
        withContext(Dispatchers.Main) { options = available }
    } }
    LaunchedEffect(game) { load() }
    ScrollPage {
        PageHeading("回退游戏版本", "选择本地版本和要保留的进度")
        Notice("以下是候选预览，只读取本地记录和备份清单；不代表文件已重新完整校验。确认恢复时会校验全部目标资源和备份内容，当前进度会先备份。")
        val available = options
        if (available == null) Text("正在查找可恢复版本与备份…", color = Secondary)
        else if (available.isEmpty()) Notice("没有符合条件的本地旧版本。当前资源与进度保留，可稍后重试或前往存档页导出。")
        else available.forEach { option -> Group("版本 " + option.version) {
            if (option.useCurrentSave) SecondaryButton("保留当前进度并切换") { choice = option to null }
            else Text("当前进度格式不兼容；请选择此版本的匹配备份，或保留当前版本。", color = Warning)
            option.backups.forEach { backup ->
                SecondaryButton("使用备份：" + backup.createdAt + " · " + formatBytes(backup.bytes)) { choice = option to backup }
            }
            if (!option.useCurrentSave && option.backups.isEmpty()) Text("暂无匹配备份，已停止切换。", color = Secondary)
        } }
        SecondaryButton("重新检查可用方案") { load() }
        SecondaryButton("保留当前版本并返回") { done() }
    }
    choice?.let { selected -> AlertDialog(
        onDismissRequest = { if (!working) choice = null },
        title = { Text("确认回退到版本 " + selected.first.version + "？") },
        text = { Text(if (selected.second == null) "将备份当前进度，再切换到兼容的较早版本。启动游戏仍由你手动操作。"
            else "将先备份当前进度，再恢复所选备份并切换版本。备份之后的新进度不会自动合并；当前进度的恢复副本会保留。") },
        confirmButton = { TextButton(enabled = !working, onClick = { model.perform {
            ContentRollback(repository).restore(game, selected.first, selected.second)
            withContext(Dispatchers.Main) { choice = null; model.notice.value = "已切换版本并保留恢复备份，请手动启动游戏"; done() }
        } }) { Text(if (working) "正在恢复…" else "确认恢复") } },
        dismissButton = { TextButton(enabled = !working, onClick = { choice = null }) { Text("保留当前版本") } }
    ) }
}
