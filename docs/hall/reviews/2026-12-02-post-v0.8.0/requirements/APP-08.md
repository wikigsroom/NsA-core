> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## APP-08 — 页面、任务与运行会话恢复

> "前后台切换、来电和系统重建后恢复最近页面与实际任务状态；不因重开页面重复创建下载或错误宣称游戏仍在运行。"
> — docs/product/data/requirements.json:288；docs/product/产品需求细则.md:139

**Verdict:** implemented · confidence: medium（四条规则的源码判断；不代表验收通过）。

源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。仅审 APP-08，仅读取代码/文档/测试；未运行测试、构建、探针、网络、浏览器、真机或虚拟化环境。公开范围按 ADR 0013 为原创 MIT 2048/Fifteen，BotW 是独立私有实验范围。

**共享入口与既有控制：**`HallApplication.kt:12–15` 持有同一 repository/controller；`MainActivity.kt:43–57` 先 initialize，再恢复会话；`HallRepository.kt:99–168` 串行恢复本地事实，完成后发布 ready；`HallApp.kt:209–215` 在此之前只显示恢复/重试页。已读取 ADR 0007/0010、0013–0015；历史查询错配、未对账即渲染、活安装被初始化干扰、盲目关闭活会话的缺口均已有对应控制，不作为本轮新发现。OPT-33 的提交错误传播、OPT-50/51 的后台准备与封面交接也已计入本轮路径。

---

## APP-08.01 — 保存页面来源及已提交查询

> "保存根标签、路由、游戏选择、滚动锚点和已提交查询；重建后先读取本地事实再渲染。"
> — requirements.json:292；产品需求细则.md:145

**Verdict:** implemented · confidence: medium。

**要求与执行位置：**恢复同一 Android 任务的页面来源，并以对应已提交查询和已对账本地事实渲染。`HallApp.kt:121–138,153–155` 用 rememberSaveable 保存标签、路由、栈、游戏、输入/筛选；`:215` 的逐页 SaveableStateProvider 包含 LazyColumn/ScrollPage 的保存状态（`:217–235,447,589–600`），任务行有稳定 ID（`:604,610`）。`HallRepository.kt:175–188` 在 HTTP 前保存 catalogue-intent；`:202–213` 保存绑定查询的结果/游标；`CatalogueBinding.kt:13–17` 只恢复同 endpoint/查询/类型的结果。`:131–145,154–164` 先还原查询及本地事实再开放页面。

**Paths walked：**Activity 重建 → 保存状态/逐页 holder → 原标签、路由、选择与位置；进程恢复 → initialize → catalogue-intent/context → restoreCatalogueContext → ready → 查询字段/列表；缺缓存 → `MainActivity.kt:52–54` 用恢复后的 query/genre 请求，不再无条件请求空查询。失败恢复页只提供显式重试（HallApp:209–212）。

**Searched：**

- `navigation|rootTab|returnOrigin|scrollAnchor|scroll.*(key|offset)|SavedStateHandle|save.*route`，`android/app/src/main -g '*.kt'`：0 命中；没有据此忽略实际 rememberSaveable/holder。
- `rememberLazyListState|rememberScrollState|SaveableStateProvider|LazyColumn|LazyVerticalGrid|scrollTo`，`ui/HallApp.kt`：找到逐页 holder、列表/滚动状态及通知任务定位；未找到独立的 item-key 持久化协议。

**判断与反证：**提交意图与旧结果的身份分离、渲染门禁已修复历史缺口；不是只恢复一段屏幕文字。导航依赖 Android saved-state，不能从源码宣称它在系统丢弃整个 task/Bundle 后仍保存。框架滚动恢复、重排后的同一项目锚点及进程重建首帧未执行验证；不额外推导缺陷。

---

## APP-08.02 — 持久记录与文件对账

> "任务和安装状态来自持久记录及文件对账，不能仅恢复上一次屏幕上的百分比。"
> — requirements.json:296；产品需求细则.md:146

**Verdict:** implemented · confidence: high。

**要求与执行位置：**Room 保存任务字节/意图/代次与安装记录（`Database.kt:11–22,37–62`）；UI 从流中的记录计算进度（`MainActivity.kt:35–37`，`HallApp.kt:616–644`）。初始化在 operationLock 内调用 `StorageReconciliation.reconcile`（HallRepository:116–164）：逐个 ready 安装核对 READY/清单索引/文件长度，缺失转 repair_required；逐个非终态任务重验连续分块，截去不可信尾部并 fsync，再更新字节（`StorageReconciliation.kt:18–79`）。DAO 对账保留 pause、system_paused、failed（Database:55）。这不要求启动时为每个正常安装重新计算全部资源哈希；工程 §05:105 也允许必要元数据检查。

**Paths walked：**首次 UI/两种后台传输入口 → initialize → 运行归属判定 → 安装日志恢复 → 文件对账 → ready；`TransferRunner.kt:30–36` 也等待同一初始化，并持有 TransferLease。安装恢复读取 current/previous 日志，验证归属，按取消/暂停/失败/可激活分支处理（`Installation.kt:39–65,218–245`）；`InstallCommit.kt:27–58` 校验候选/目标后事务激活，再完成任务和清理。异常保留 warning/恢复记录；提交前失败不会通过 wrapper 冒充成功（Installation:106–123,205–215）。

**Searched：**

- `reconcil|recover|lease|generation|activeTransfer`，TransferScheduling/Worker/Runner/Queue/Installation：找到统一初始化、文件锁、代次检查、日志恢复及冷启动系统暂停分支。
- `StorageReconciliation`，`android/app/src/test android/app/src/androidTest -g '*.kt'`：找到安装完整性及启动对账测试源；其中一个旧正向夹具不能当作当前成功覆盖，见末尾限制。

**判断与反证：**既有百分比是已对账 Room 字节的显示，不是 UI 保存的唯一事实。错误/缺块分支实际降低可信字节或进入修复；旧版本、取消意图和恢复记录有保护。未核验真实存储介质断电耐久性、完整 IndexStore/安全路径实现或所有安装故障排列。

---

## APP-08.03 — 活进程与认证会话恢复

> "运行会话只有活进程及有效会话握手才能标记运行中；失联会话转恢复状态。"
> — requirements.json:300；产品需求细则.md:147

**Verdict:** implemented · confidence: high。

**要求与执行位置：**持久会话行不是活进程证明。`SessionRecovery.kt:14–33` 在 operationLock 下取得内核排他租约，持有至 Room 原子关闭无主会话/删除对应 context；无法取得保持 Owned，I/O 不明返回 Unknown。`RuntimeLease.kt:13–22` 区分被占用与可取得。`SessionController.kt:62–103` 对 Owned 路径读取原 session/generation/非空字符串 nonce；缺失/损坏继续保护，不盲目 attach。`GameProcessService.kt:72–85` 对比三项身份并检查活 Binder 后答复；controller `:240–251` 再验身份、合法独立 PID，才完成连接。

**Paths walked：**新主进程 → repo 对账 → controller 再次对账（覆盖初始化观察到活游戏、随后退出的时序）→ Idle/Owned/Unknown；Owned → RECONNECT → PREPARED → 同一旧会话；Binder 死亡/失联 → `SessionController.kt:139–152`，无租约则关闭，有占用则恢复提示并继续保护；无 PREPARED/心跳 → `:124–136` 与 `SessionWatchdog.kt:3–5` 的 60 秒恢复提示。UI 提供重试连接/确认结束（HallApp:408–410,424），不把旧行直接展示成活游戏成功。

**Searched：**

- `first_frame|native_ready|running|latest|session|alive|protectedRuntime|Session`，`ui/HallApp.kt` 及 `data -g '*.kt'`：latestSession 只供保护/结束操作判断；未找到仅靠旧行输出“运行中”的玩家状态。
- `Protocol\.|session_id|generation|nonce|heartbeat|prepared`，GameProcessService/SessionController：找到认证准备、重连、心跳、死亡、取消和单调事件代次/序列控制（controller:253–285,287–348）。

**判断与反证：**保留旧运行阶段行是受保护的历史事实，恢复结果由租约与握手决定；失联提示没有伪造 exit/save 成功。`finish` 在未确认租约释放时继续保护（controller:315–348）。实际跨进程 Binder 重新附着、设备进程回收与 60 秒时序未验证；主观可玩性、即时未提交进度不在源码结论内。

---

## APP-08.04 — 生命周期重入不重复创建工作

> "旋转、来电、锁屏及再次点击图标都不能重复建立下载或第二个游戏会话。"
> — requirements.json:304；产品需求细则.md:148

**Verdict:** implemented · confidence: high。

**要求与执行位置：**重入可恢复已有对象，创建仍需显式命令并去重。唯一下载确认调用在 `HallApp.kt:416–422`；`HallRepository.kt:293–310` 持 operationLock 查 activeTransfer 后创建，`Database.kt:11–14,40` 的唯一 ownerGameId 保留至终态，重试更新原 ID/代次（:45–55）。调度使用持久 task→job ID 或唯一串行 work，实际 writer 受 TransferLease 限制（`TransferScheduling.kt:30–84`，`TransferQueue.kt:25–35`）。

**Paths walked：**重复确认 → mutex/活任务/唯一 owner 防第二任务；重复调度 → 同任务 ID/代次 → 全局 writer lease。重复开始 → `MainActivity.kt:69–71` → Application-owned controller 的同步 launching/recovering/session 分支（`SessionController.kt:157–174`）→ operationLock 下 preflight/最终事务 requireIdle（`HallRepository.kt:375–389,404–421`）。重建/图标入口只 initialize/attach/readNavigation，不 enqueue/start；通知只导航任务。来电/失焦/锁屏走 `GameActivity.kt:31–43,74–100` 的暂停/恢复命令，不建新会话。`AndroidManifest.xml:16–21` 的 :game/singleTask/configChanges、service prepare guard（GameProcessService:41–45）和 Activity 一次消费/身份 guard（GameActivity:45–65）提供后续保护。

**Searched：**

- `enqueue\(|controller\.launch\(|model\.launch\(|createSessionUnderOperationLock\(`，`android/app/src/main -g '*.kt'`：只有下载确认、用户 startGame、ViewModel→controller、controller→事务创建链；无生命周期新建下载/会话调用。
- `on(Create|Resume|Pause|Stop|NewIntent|ConfigurationChanged)|Protocol.PREPARE|RuntimeLease.acquire`，MainActivity/runtime：创建入口、恢复入口及暂停入口与上述链一致。

**判断与反证：**去重不只依赖禁用按钮；持久 owner、操作锁、租约和一次消费都存在。取消/迟到 ready 绑定连接 epoch，取消重连不会结束原游戏（controller:287–298）。OPT-51 交接只释放封面，保留导航后等恢复 Activity 再派发（HallApp:111–115；controller:224–238）。未深入 native 模块内部的 start/pause 实现，未执行真实旋转/电话/锁屏/重复图标或计数断言。

---

**候选发现：0。** 未发现本范围内可提交的新增产品缺陷。

**测试覆盖与边界：**读过 `NavigationRecoveryTest.kt:17–29`（仅设置页 Activity recreate/同 controller）；`DevelopmentRoundTest.kt:26–48`（提交查询绑定、watchdog、暂停门禁）；`SessionRecoveryTest.kt:58–193`（无主/被占用/Unknown、损坏 context、恢复竞争及数据库异常）；`TransferPersistenceTest.kt:26–45,63–122,216–251`（日志、代次/owner、候选损坏）；`TransferBoundaryTest.kt:80–83`（writer 互斥）。均未执行，也不据测试名断言手机通过。

另有明确覆盖限制：`SaveRecoveryTest.kt:93–125` 的旧启动正向夹具缺 file-index 的 `index_schema`、entry `role`；chunk-index 缺 `index_schema/bytes/chunk_size_bytes`，采用非当前 8 MiB 非末块几何，manifest.archive 也缺 bytes。`IndexStore.kt:79–94,148–185` 要求这些字段/几何；`:168` 的字段集合检查就会拒绝缺 role 的文件项，`:184` 要求完整顶层字段。这条源码夹具不能证明有效连续前缀被保留；本轮没有执行它，不能登记成手机用例已失败。当前 Installation/TransferPersistence 的完整候选夹具与该旧夹具分开记录。

外部/未展开边界：Compose/Android saved-state 与 JobScheduler/WorkManager 实际行为；Trust/Api 的完整授权校验；SaveExchange/SaveManager 全部恢复分支；IndexStore 的完整解析/路径/SQLite 生命周期；native 模块与 Surface/音频内部实现。未读取任何私有游戏、密钥、玩家数据或旧忽略探针。上述限制不被转换为新的代码缺陷或替代用户暂缓的设备/部署验收。
