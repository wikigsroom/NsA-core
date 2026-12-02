> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## APP-04 — 按动作授权、任务可见性与存档选择器

> 权限按用户动作申请；下载、通知、存档导出分别处理。拒绝通知后仍能在 App 内看到任务状态，并按系统允许的机制工作。默认应用目录不要求全部文件访问权限。
> — `docs/product/产品需求细则.md:75`；同文见 `docs/product/data/requirements.json:125`、`docs/product/游戏大厅二次开发需求说明书.md:138`

**Verdict:** partial · confidence: high

审查源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。本文件只审 APP-04 的四条规则；`implemented` 仅表示已读源码存在相应执行保护，不表示手机或部署验收。公开参考范围遵循 ADR 0013 的原创 MIT 2048/Fifteen；不把私有实验 BotW 或任意新游戏执行当成承诺。

| 规则 | 源码判定 | 结论 |
| --- | --- | --- |
| APP-04.01 | partial | 私有目录及无全部文件访问请求成立；发起下载时缺少通知用途说明。 |
| APP-04.02 | implemented | 拒绝运行时通知权限不移除任务中心；按 API 分流并保留失败、停止与恢复状态。 |
| APP-04.03 | implemented | 系统选择器、操作身份、私有草稿和受保护交换已接通；取消或 URI 访问失败不直接删除原提交档。 |
| APP-04.04 | partial | 系统设置入口及实际回调存在；S25 未读取完整通知可用状态，也无返回时的专用通知刷新。 |

运行时 `POST_NOTIFICATIONS` 授权、应用通知总开关、`downloads` 渠道开关是不同事实。本审查不把后两者关闭写成运行时权限被伪造，也不把通知可用状态错误扩大为绕过系统调度。

---

## APP-04.01 — 私有目录与发起时说明

> 私有目录下载和安装不申请全部文件访问权限；通知在用户发起任务时解释用途。
> — `docs/product/产品需求细则.md:81`；`requirements.json:129`

**Verdict:** partial · confidence: high

**What this demands of an implementation:** 默认资源目录及安装无需全部文件访问；在用户真正发起任务的上下文解释通知的用途。通知授权不是下载的强制前置。

**Where enforcement lives:** `HallRepository.kt:49-50,92-94` 把资源、下载、提交存档分别建在 `context.filesDir`。`TransferRunner.kt:176-188` 在该私有根下创建任务工作区；`Installation.kt:36-66,150-160` 使用私有 journal、releaseRoot 及归属明确的相邻 staging。应用源码 Manifest `:1-29` 没有存储或全部文件访问权限。

`HallApp.kt:152` 注册真实系统 RequestPermission 回调，只有 `:340` 下载偏好开关及 `:369` S25 操作发起通知权限请求。`HallApplication.kt:16-20` 仅创建通知渠道。正常下载确认 `HallApp.kt:416-422` 只显示游戏、大小、空间、移动网络及实验适配确认；`HallRepository.kt:293-310` 随后提交任务，没有通知用途说明。

**Paths walked:**

- 详情下载/更新按钮 `HallApp.kt:283-286` → `download` 对话框 `:416-422` → `HallViewModel.perform` (`MainActivity.kt:57`) → `HallRepository.enqueue:293-310` → 持久 TransferRecord → `TransferScheduling.submit:30-67`。该路径没有通知用途说明，也没有通知权限请求。
- 下载偏好 `HallApp.kt:338-342` / S25 `:367-372` → 显式系统请求 → `:152` 真实回调写用户通知偏好。这里已有“完成与异常通知”说明，但它不在发起任务上下文。
- 私有下载 → `Installation.paths/install` → 私有内容版本与暂存；不是系统外部存储导入权限。

**Searched:**

- `MANAGE_EXTERNAL_STORAGE|READ_EXTERNAL_STORAGE|WRITE_EXTERNAL_STORAGE|ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION`，范围 `android/app/src/main` 的 Kotlin/XML：0 hits，rg exit 1。
- `notifications\.launch|通知|notification|Notification`，范围 HallApp、HallRepository、MainActivity：仅 HallApp `:152,257,340,368,369`；两个 launcher 调用在设置路径。
- `fun |releaseRoot|transferRoot|saveRoot|filesDir|cancelled|completeTransfer|acknowledgeCancellation`，范围 Installation/MaintenanceWorker：找到并打开路径、安装、取消及恢复消费者。

**How the verdict was reached:** 第一半有实际目录和权限声明证据；第二半在真实用户入口缺失，不能用设置页已有说明补足发起时说明。因此为 partial。候选 **APP-04-F1**。

**Open questions:** 最终 APK 的合并 Manifest 及安装后的权限未检查；没有据此声称通知拒绝会使下载失效。

---

## APP-04.02 — 拒绝后的任务中心及合法执行

> 拒绝通知后保留 App 内任务中心；按平台允许的执行机制运行，不能伪造已获授权。
> — `docs/product/产品需求细则.md:82`；`requirements.json:133`

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 拒绝真实通知授权后，持久任务及用户操作仍可达；执行使用当前 Android 允许的机制，系统拒绝或终止有一致、可恢复的状态。它不要求无限后台常驻。

**Where enforcement lives:** `Database.kt:37-56` 是任务 Flow、命令代次及条件 SQL；`MainActivity.kt:35-36` → `HallApp.kt:87-91,187-194,253,589-655` 直接展示这些任务。没有通知授权导航门槛。

`TransferScheduling.kt:30-67` 对 API34+ 要求真实 RESUMED Activity 和 `canRunUserInitiatedJobs()`，提交 `setUserInitiated(true)`，系统不接受则以相同代次写 system_pause；`:68-75` 对 API31–33 用 WorkManager 持久任务，对 API34+ 不调用旧前台兜底。Manifest `:4-9,22-24`、values/values-v34 `bools.xml:1-3` 提供对应声明和版本启用条件。构建配置 `build.gradle.kts:21-25,93` 为 min31、target/compile36、WorkManager2.10.5。

**Paths walked:**

- 确认下载 → `HallRepository.enqueue:293-310` 持久行 → 每任务 UIDT Job ID/代次 `TransferScheduling.kt:34-45` → 前台可见资格检查/系统提交 → 提交失败写可继续状态；不存在假 Activity/后台接收器伪造 UIDT 资格。
- API34+ `TransferJobService.kt:17-59` → 立即登记系统通知 → 读取持久 task/generation/intent → 记录本代次已投递 → 共用 TransferRunner；通知/启动异常写 system_pause。`:61-71` 停止取消 coroutine，网络停止保持等待网络，其他停止保留系统暂停，停止后不再 jobFinished。
- API31–33 `TransferWorker.kt:15-38` → `scheduledTransferSnapshot` → `setForeground(dataSync)` → TransferRunner。前台启动异常或取消对已见代次写 system_pause；不把旧失败传递给新接续任务。
- `TransferRunner.kt:30-122` → 内核 TransferLease (`TransferQueue.kt:24-37`) → 初始化/恢复 → 每次检查命令代次、意图、网络/空间/游戏阻断 → 验证段及进度 (`:176-255`)。持久失败预算和新命令不被旧结果覆盖 (`Database.kt:43-55`)。
- 主入口冷恢复 `HallRepository.kt:70-105` → 消费用户结束进程历史/按 task+generation 匹配已投递证据 → `recoverColdStart` (`TransferScheduling.kt:76-84`) → system_pause 保留可信字节 → `StorageReconciliation.kt:52-88` 重验可信前缀、截掉不可信尾部 → `reconcileTransfer` 保留暂停状态。随后显式继续递增代次，再经过真实可见 Activity 重新提交。
- 通知与任务中心操作共用 `HallRepository.transferAction:322-337`。取消先有中心确认 (`HallApp.kt:413`) → 持久 cancel → cancelJob+MaintenanceWorker → TransferLease/operationLock/运行排除 → `Installation.cancel/abandon:266-316` → 所有权清理确认后 acknowledgeCancellation。未知恢复记录和唯一旧副本保留。

**Searched:**

- `minSdk|targetSdk|compileSdk|work-runtime` 在 build.gradle.kts 命中上述实际值。
- `transfer|systemPause|resumeTransfer|pauseTransfer|cancelTransfer` 在 Database.kt 找到 Flow、条件 SQL 与迁移；已读 `:37-56` 直接执行语句。
- `uidt_enabled|RUN_USER_INITIATED_JOBS|FOREGROUND_SERVICE|POST_NOTIFICATIONS` 在主源码 XML 命中权限、受 BIND_JOB_SERVICE 保护的非导出 service、API34 资源开关。
- 通知/UIDT/system_pause/cancel 相关测试搜索命中 TransferPersistenceTest 的孤儿、代次、取消用例；没有命中真实通知拒绝执行案例。确切搜索见 JSON。

**How the verdict was reached:** 任务中心、平台分流、实际资格查询、失败处理、命令隔离和恢复均有可达源码链路。`.01` 的通知说明缺口及 `.04` 的完整通知状态显示缺口不证明运行时权限被伪造，因此不借两者把本规则降为源码调度缺陷。

**Open questions:** 这是源码判定；未读 Jetpack/Android 平台内部实现，未验证 API31–36 的实际调度、通知拒绝/永久拒绝、Task Manager 停止或物理生命周期。用户暂缓设备验收不构成新代码问题。

---

## APP-04.03 — 系统选择器及原档保护

> 导入/导出调用系统文件选择器；取消或权限撤回不删除原档。
> — `docs/product/产品需求细则.md:83`；`requirements.json:137`

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 文件通过系统选择器选取/创建；空回调、访问撤回和写入失败不能删当前提交档；导入的草稿、确认与提交恢复必须分开。

**Where enforcement lives:** `HallApp.kt:171-181,314-318` 用操作 ID 为 key 注册 `CreateDocument(application/zip)` / `OpenDocument`。`MainActivity.kt:58-65` 仅在 SaveExchange.result 返回 true 后显示成功。`SaveExchange.kt:55-73` 拒绝旧 ID/类型/阶段回调；空 URI 清理私有草稿并返回 false，异常记录 failed 再抛出。

**Paths walked:**

- 导出按钮 → `SaveExchange.begin:36-48` 先持久登记 → `SaveManager.createExport:85-128` 在 operationLock/requireIdle 下读取已提交档，生成另一个私有 ZIP → claimPicker 记录 awaiting-result → 系统 CreateDocument → `SaveExchange.result:61-66` 仅写外部目标。不可写、撤权和复制失败进入 failed，不调用原提交档删除。
- 导入按钮 → 系统 OpenDocument → 只读 URI → `SaveManager.copyImport:142-153` 有界复制至私有 `.partial`，完成才 rename → inspect/confirm (`SaveExchange.kt:67-92`)。撤回 URI 读取权限时失败发生在复制阶段；当前 committed 未进入交换路径。
- Null URI → clear (`SaveExchange.kt:30-34,59`) → import 的 discardImport 在 operationLock/运行排除后先恢复 swap，再清理归属草稿；export 只清私有快照；取消不显示成功。
- 显式确认 → 私有归档身份重验 → `SaveManager.importVerified/importUnderOperationLock:183-228` → 恢复旧交换/草稿 → 游戏/兼容组/空间检查 → 备份当前提交档 → `SaveImportDraft.begin:11-16` 在 mkdir 前持久登记 → 完整验证 staging → `SaveSwap.publish:72-85` 持久 journal/移动旧档/新档/登记索引。
- `SaveSwap.recover:32-69` 在未完成交换时恢复旧快照，只有已登记且完整的新快照可回收旧副本；无 journal 的唯一 before-import 会阻止覆盖。`SaveImportDraft.recover:18-33` 只在 journal/before-import 已解决后清归属 import-* 草稿。OPT-04 的修正已存在。
- 页面取消/失败/重试 `HallApp.kt:427-441` → `SaveExchange.cancel/retry/recover:94-141`。处理中禁取消；重启保留确认或转为明确失败/重试，不把中断写成导入成功。

**Searched:**

- `OpenDocument|CreateDocument|saveResult|beginSave|confirmSave|saveExchange\.(cancel|retry)`，范围 MainActivity/HallApp：命中并打开 begin/result/confirm、两种系统选择器、S15 按钮、取消/重试。
- `contentResolver\.(delete|update)|deleteDocument|DocumentsContract|delete.*[Uu]ri`，范围主 Kotlin 源码：0 hits。没有向选中原 URI 发删除命令。
- `fun |openInputStream|openOutputStream|delete|rename|SaveSwap|recover|journal|exchangeRoot`，范围 SaveManager/SaveImportDraft/SaveSwap：找到并读完这些直接交换/删除/恢复消费者。路径边界 `Trust.kt:52-66`、运行排除 `HallRepository.kt:375-376`/`RuntimeLease.kt:10-22` 和私有树删除 `DurableDirectories.kt:20-26` 已读。

**How the verdict was reached:** 系统选择器是实际可达 UI 入口；取消及 URI 访问失败与原档交换分离，交换另有备份、所有权、journal、运行排除及恢复。不是仅凭 SAF 类名或测试名判定。没有新增候选。

**Open questions:** 未运行实际 SAF provider、撤权、外部写失败或手机中断案例。外部新导出文件写失败可能留下不完整目标，源码不保证 provider 的原子写；这不等于原提交档删除。归档安全、索引、加密及原生存档协议的全部实现不在此次 APP-04 核对中；详见 JSON 未读边界。

---

## APP-04.04 — 实际通知事实与设置返回

> 权限永久拒绝显示前往系统设置的操作，返回后重新读取实际权限，不靠按钮点击自改状态。
> — `docs/product/产品需求细则.md:84`；`requirements.json:141`

**Verdict:** partial · confidence: high

**What this demands of an implementation:** 永久拒绝后仍有实际系统设置入口；返回重读 OS 事实，不能用打开按钮代替授权。关联 S25 契约明确事实来源含 Android 权限及通知渠道 (`页面与交互验收规格.md:372-375`)。

**Where enforcement lives:** `HallApp.kt:254-258,367-372` 的 S25 始终有实际 package 的 `ACTION_APPLICATION_DETAILS_SETTINGS` 按钮。`:152` 回调存 OS 结果；打开设置的按钮不改授权。请求只在显式点击发生，没有自动循环索权。

`HallApp.kt:369` 的状态表达式为 `SDK_INT < 33 || checkSelfPermission(POST_NOTIFICATIONS) == GRANTED`。因此 API31/32 根本不读取应用通知总开关；API33+也只反映运行时权限，未读取 `downloads` 渠道。此确定的完整通知状态显示问题为 **APP-04-F2**。

**Paths walked:**

- 设置 → S25 → 系统通知请求/系统应用设置；永久拒绝仍可到设置。缺少 `shouldShowRequestPermissionRationale` 本身不是缺陷，规范没有指定必须用该 API。
- RequestPermission → OS Boolean 回调 → 通知用户偏好，未发现点击按钮自授予；用户偏好默认 true (`Preferences.kt:11-18`) 也没有作为 UIDT 资格。
- 设置返回 → `MainActivity.onResume:109-117` → `SessionController.attach/startPreparedActivity:224-238`、`AppUpdater.reconcile:132-148`。前者是游戏交接，后者重读 App 安装状态和来源安装许可；均不刷新通知权限/渠道。
- HallApp 在真正重组时会再读 POST_NOTIFICATIONS，但没有前台返回时的专用通知状态。API33+要观察陈旧文案，还须旧 Activity 保留、未因其他状态重组/重建等条件。这是待验证的刷新风险，未写成普遍已复现事实，也未独立新增候选。

**Searched:**

- `areNotificationsEnabled|getNotificationChannel|shouldShowRequestPermissionRationale|ON_RESUME|LifecycleEventObserver|LifecycleResumeEffect`，主 Kotlin 源码：0 hits。
- 初始权限/选择器/生命周期查询定位 HallApp `:152,173-174,340,369,371`、MainActivity `:109`、SaveExchange `:69` 等；已逐行读取相关厅入口和回调。
- `POST_NOTIFICATIONS|RequestPermission|checkSelfPermission|areNotificationsEnabled|getNotificationChannel|shouldShowRequestPermissionRationale|ON_RESUME|LifecycleEventObserver|LifecycleResumeEffect`，`src/test` 与 `src/androidTest`：0 hits，rg exit 1。

**How the verdict was reached:** 系统设置入口、实际授权回调及不伪造状态成立；关联页面所需的完整通知事实未实现，返回刷新也没有明确来源，因此 partial。候选只锚定确定的显示数据不足，真实生命周期结果保留未验证。

**Open questions:** 某次系统授权变更是否导致进程重建/其他重组、永久拒绝系统交互及各 OEM 行为均需后续授权的设备检查；没有利用未测状态提高结论。

---

## 候选发现与反证边界

### APP-04-F1 · code_gap · high

**规则：** APP-04.01。**触发/结果：** 用户在正常详情页首次确认下载，`HallApp.kt:416-422` 直接经 `HallRepository.kt:293-310` 提交；该上下文没有任务通知用途说明。

**反证：** 设置页确有“完成与异常通知”说明、真实系统回调，默认目录无全部文件访问要求；拒绝通知仍有任务中心。缺口仅是发起时解释，不能写成权限拒绝必然导致下载中断。

**建议：** 在用户确认任务时说明通知的任务进度/异常用途，并给可选的真实系统授权或权限页入口；保持拒绝后的任务可达与合法暂停/恢复。静态缺口无需新探针即可送独立反证。

### APP-04-F2 · code_gap · high

**规则：** APP-04.04 及其 S25 事实契约。**确定触发/结果：** API31/32 用户在系统关闭 App 通知后再进入 S25，`:369` 仍无条件显示“已允许”。API33+已授予 POST_NOTIFICATIONS 但关闭 downloads 渠道时，页面也没有渠道事实。

**反证：** API31/32没有 POST_NOTIFICATIONS 运行时申请；本发现针对系统通知可用状态，不把缺少运行时申请写成拒绝。API33+真实重组时读取 OS 权限，设置按钮和请求回调不自授予。任务中心及调度的保护不能被这个显示问题否定。

**建议：** 以实际 OS 状态区分运行时权限、应用总开关及下载渠道，回到前台刷新；用户通知偏好单独展示，永久拒绝继续保留系统设置入口。API33+特定返回时陈旧 UI 的重现需要额外生命周期前提，留作后续验证。确定分支无需新探针即可送独立反证。

---

## 已有修正、覆盖证据与限制

已阅读 ADR 0013–0015 全文及 OPT-01～56 的实施对照，不沿用旧基线“尚未实现”措辞。与本规则直接相关的 OPT-04 import-owner、OPT-06 检查点、OPT-07 无效暂存清理、OPT-08 稳定失败信息、OPT-20/21 历史 journal 恢复/有效夹具、OPT-33 提交失败上报、OPT-35 原档指纹备份均有本轮读取的实现。没有重报这些已修复的历史缺口；OPT-36/43 的当前边界与 ADR 恢复/实际系统结果约束也已参考。

测试仅作为覆盖证据阅读，**全部未重跑**：

- `TransferPersistenceTest.kt:63-93,107-122` 覆盖 task/generation 孤儿暂停、旧回调隔离、取消所有权；没有实际通知拒绝或 UIDT 启动证据。
- `TransferBoundaryTest.kt:68-83` 覆盖队列晚到、稳定排序和同一写者生命期锁。
- `SaveRecoveryTest.kt:39-81,128-146` 覆盖提交/导出、确认重建和旧选择器 ID；输入为 file URI，不是实际可撤权 provider。
- `BoundedDeliveryTest.kt:25-50` 及 `RecoveryBoundaryTest.kt:89-141` 覆盖导入所有权、唯一旧副本、注入式交换/同步失败恢复；不能证明手机断电耐久。

规范及上下文：已读祖先/仓库 AGENTS、CLAUDE、产品/工程 README、APP-04 JSON/细则/原始需求行、S05/S15/S19/S25 交互契约、S25 设计及状态、工程 02 的系统交互、04 全章、07 的系统适配、ADR 0013–0015 和三批 OPT 实施表。逐文档读取范围与每条规则的精确代码行见 `APP-04.json`。

未完整审计 Api.request/open、Trust 验签/slot、IndexStore、TransferProtocol、所有归档/哈希实现、原生保存协议及无关游戏/更新链路；这些是已走编排链的外部被调边界，不被拿来证明 OS 权限或完整包安全。只读了 SessionController 的 attach/交接和 AppUpdater 的系统返回对账，不展开其他需求。

无网络、浏览器、虚拟化、模拟器、USB/adb、私密输入、签名/状态试验；未构建、未运行测试、未做探针，仅写本规则两份报告。HEAD 在读取结束时仍是指定 revision，相关源码/规范无工作区 diff。没有 FPS、内存、ANR、声音、物理耐久、G0 或部署结论。用户暂缓的手机/部署门槛继续保留；两候选等待父任务安排的独立代码/规范反证。
