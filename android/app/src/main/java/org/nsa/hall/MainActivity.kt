package org.nsa.hall

import android.os.Bundle
import android.content.Intent
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import androidx.lifecycle.viewModelScope
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.setValue
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.MotionDurationScale
import androidx.compose.ui.platform.compositionContext
import androidx.compose.ui.platform.createLifecycleAwareWindowRecomposer
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import org.nsa.hall.data.*
import org.nsa.hall.runtime.SessionController
import org.nsa.hall.transfer.AppUpdater
import org.nsa.hall.ui.HallApp

class HallViewModel(val repository: HallRepository, val controller: SessionController) : ViewModel() {
    private val actionLock = Mutex()
    private fun recordReadFailure() { repository.initializationError.value = "本地记录暂不可读。可重试恢复，或先查看只读诊断并导出存档保全副本；原始数据保持保留。" }
    val games = repository.dao.games().catch { recordReadFailure(); emit(emptyList()) }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())
    val transfers = repository.dao.transfers().catch { recordReadFailure(); emit(emptyList()) }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())
    val installs = repository.dao.installed().catch { recordReadFailure(); emit(emptyList()) }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())
    val pendingSave = repository.dao.observeFact("pending-save").map { it?.value?.let { raw -> org.json.JSONObject(raw) } }.catch { recordReadFailure(); emit(null) }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), null)
    val settings = repository.preferences.flow.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), Settings(false, true, true, false, BuildConfig.DEFAULT_ENDPOINT, "玩家", "zh-CN", false))
    val session = repository.dao.latestSession().catch { recordReadFailure(); emit(null) }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), null)
    val notice = MutableStateFlow("")
    val working = MutableStateFlow(false)
    init {
        initialize()
        viewModelScope.launch(Dispatchers.IO) {
            kotlinx.coroutines.flow.combine(repository.ready, DeviceCapabilities.probeState) { ready, probe -> ready && probe in setOf("complete", "failed") }
                .collect { completed -> if (completed && repository.refreshCapabilityPresentation()) {
                    val binding = repository.catalogueContext.value
                    repository.refresh(binding.optString("query"), binding.optString("genre"))
                } }
        }
    }
    fun initialize() = perform {
        repository.initialize(); repository.saveExchange.recover()
        val recoveredStoppedSession = withContext(Dispatchers.Main) { controller.recover() }
        repository.dao.fact("session-interruption")?.let {
            notice.value = "上次游戏已中断。重新进入会读取已提交的存档，不会恢复未写入的即时进度。"
            repository.dao.deleteFact("session-interruption")
        }
        if (recoveredStoppedSession) repository.scheduleDownloads()
        if (repository.preferences.get().welcomed) withContext(Dispatchers.Main) {
            if (!repository.hasCatalogueCache.value) refresh(repository.catalogueContext.value.optString("query"), repository.catalogueContext.value.optString("genre"))
            else viewModelScope.launch(Dispatchers.IO) { runCatching { repository.updatePolicies() } }
        }
    }
    fun perform(action: suspend () -> Unit) { viewModelScope.launch { actionLock.withLock { working.value = true; try { withContext(Dispatchers.IO) { action() } } catch (error: CancellationException) { throw error } catch (error: Exception) { notice.value = error.message ?: "操作失败，请重试" } finally { working.value = false } } } }
    fun beginSave(game: String, kind: String, source: String) = perform { repository.saveExchange.begin(game, kind, source) }
    fun saveResult(kind: String, uri: android.net.Uri?, operationId: String) = perform {
        if (repository.saveExchange.result(kind, uri, operationId)) notice.value = if (kind == "export") "存档快照已导出，请妥善保存备份文件" else "备份已准备好，请确认是否导入"
    }
    fun openSavePicker(id: String, launch: (String) -> Unit) = perform {
        repository.saveExchange.claimPicker(id)?.let { kind -> withContext(Dispatchers.Main) { launch(kind) } }
    }
    fun confirmSave(id: String) = perform { repository.saveExchange.confirm(id); notice.value = "存档已导入；重新启动游戏后读取" }
    // Read-only catalogue I/O has its own revision/commit lock. It must not
    // queue a new submitted search behind unrelated long business operations.
    fun refresh(query: String = "", genre: String = "", more: Boolean = false) = viewModelScope.launch { repository.refresh(query, genre, more) }
    fun launch(activity: ComponentActivity, id: String) {
        if (!repository.ready.value || actionLock.isLocked) { notice.value = "请等待当前数据操作完成，再开始游戏"; return }
        viewModelScope.launch { actionLock.withLock { controller.launch(activity, id) } }
    }
    fun dismissNotice() { notice.value = "" }
}
class MainActivity : ComponentActivity() {
    val transferNavigation = MutableStateFlow(0L to "")
    val transferCancelRequest = MutableStateFlow("")
    private fun readNavigation(intent: Intent?) {
        if (intent?.action != "org.nsa.hall.OPEN_TRANSFER") return
        val id = intent.getStringExtra("transfer_id")?.takeIf { it.matches(Regex("[A-Za-z0-9._-]{1,128}")) } ?: return
        transferNavigation.value = (transferNavigation.value.first + 1) to id
        transferCancelRequest.value = if (intent.getStringExtra("transfer_action") == "cancel") id else ""
    }
    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); setIntent(intent); readNavigation(intent) }
    private class HallMotionScale : MotionDurationScale {
        override var scaleFactor: Float by mutableFloatStateOf(1f)
    }
    @OptIn(ExperimentalComposeUiApi::class)
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (savedInstanceState == null) readNavigation(intent)
        enableEdgeToEdge()
        val app = application as HallApplication
        val repository = app.repository
        val motionScale = HallMotionScale()
        window.decorView.compositionContext = window.decorView.createLifecycleAwareWindowRecomposer(motionScale, lifecycle)
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                repository.preferences.flow.collect { preference ->
                    motionScale.scaleFactor = if (preference.reduceMotion) 0f else android.provider.Settings.Global.getFloat(contentResolver, android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f)
                }
            }
        }
        val model = ViewModelProvider(this, object : ViewModelProvider.Factory {
            @Suppress("UNCHECKED_CAST") override fun <T : ViewModel> create(modelClass: Class<T>): T = HallViewModel(repository, app.sessionController) as T
        })[HallViewModel::class.java]
        setContent { HallApp(model, this) }
    }
    override fun onResume() {
        super.onResume()
        val app = application as HallApplication
        app.sessionController.attach(this)
        lifecycleScope.launch { runCatching { AppUpdater(app.repository).reconcile() }.getOrNull()?.let { message ->
            // Persist the return result for the update page, including a cold restart.
            app.repository.dao.putFact(Fact("app-update-result", message))
        } }
    }
}
