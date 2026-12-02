> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## NFR-07 — 持久化、恢复与提交事实

> 用户界面、下载、安装、版本与会话数据有统一事实来源和可恢复事务记录；进程退出、设备重启与存储中断不会把半成品标成可玩。
> — `docs/product/产品需求细则.md:1427`

**Verdict:** partial · confidence: high。源码身份 `e0de62874c0b531a95901fbffb4ae9bc220d6264`。两项候选；本轮未执行测试。ADR0013–0015 的增量迁移、归属保护、安装错误传播与回退交换均已计入，不重复历史缺失结论。精确路径、搜索和对象形式引用见同名 JSON。

---

### NFR-07.01

> 下载、安装、版本切换、存档导入和会话都有可恢复事务/租约记录。

**Verdict:** implemented · high。

**要求与落实：**任务身份、文件提交与会话所有权须可在重建后对账。已走 `TransferRunner.run → initialize → StorageReconciliation`；安装 journal 在 staging 前持久化，`InstallCommit` 对照候选磁盘事实推进；`SaveExchange → SaveManager → import-owner/SaveSwap` 可恢复目录及索引。带备份回退把 save-index/active_release 放入同一 Room 事务；兼容存档切版使用短事务。会话先写 generation/SessionRecord/runtime-context，再交给持内核租约的游戏进程；无主会话只有实际取得该锁后才关闭。

**依据：**`Database.kt:11–55`、`Installation.kt:143–160`、`SaveSwap.kt:31–85`、`SaveManager.kt:23–48`、`ContentRollback.kt:54–82`、`SessionRecovery.kt:13–33`。文件均在 `android/app/src/main/java/org/nsa/hall/` 下对应 data/transfer/runtime 目录。未据此宣称实际断电耐久性。

---

### NFR-07.02

> 模拟每个持久化边界断电/杀进程，重启按记录及磁盘证据恢复，不靠 UI 最后画面。

**Verdict:** partial · high；候选 **NFR-07-F1**。

**已有覆盖：**`RecoveryBoundaryTest.kt:89–120` 与 `TransferBoundaryTest.kt:115–150` 在交换/发布/DB/清理边界注入异常并重复恢复。启动依据 READY、完整索引及分块哈希恢复，最后才发布 ready；另有 Room、内核租约及迁移测试定义。JVM 注入的同步回调不代表真实断电。

**F1：恢复正例夹具失效。**独立读取当前 `androidTest/.../SaveRecoveryTest.kt:98–110`，文件条目缺 `role`，在 `transfer/IndexStore.kt:162–168` 的字段集合检查失败。`StorageReconciliation.kt:28–50` 将异常转为非 null 问题字符串，故第110行正例断言失败，第111–125行目标恢复断言均不可达。`legacyCanonical=true` 只在解析和 finish 成功后的188–190行处理摘要兼容，不能绕过 schema。

后续还有独立夹具缺口：文件索引缺 `index_schema`、安装 manifest 缺 `release_id`；分块索引缺 schema/bytes/chunk_size，两个3字节段不符合8MiB几何，传输 manifest 缺 archive.bytes。这些不会同时在最早拒绝行触发。应补齐完整正例，用8MiB首段加小末段验证截尾，并独立保留非法索引负例；不放宽消费者。反证是 `TransferPersistenceTest.kt:193–243` 已有当前格式的有效安装正负例，不能将本项扩大为全部恢复测试无效。

**CI与门槛：**`.github/workflows/android.yml:47–65` 执行 JVM 测试，`assembleDebugAndroidTest` 仅编译。公开发布经 `packaging/android_release.py:16–26 → devtools/hall_acceptance.py:62–86` 拒绝未验收P0或缺精确工件/真机/部署证据。用户暂缓执行不是本项缺陷；缺陷是已提交测试定义不能到达目标。

---

### NFR-07.03

> 所有完成和成功事件在实际提交后发出，失败保留可恢复旧状态。

**Verdict:** implemented · high。

**路径与反证：**分块写入及同步先于进度/通知；安装按目录验证发布→Room激活→任务完成推进。`Installation.kt:205–216` 已将未提交失败转抛，`TransferRunner.kt:250–255` 的成功事件在其返回后；不能重复旧的“捕获异常后误报成功”结论。`DB_ACTIVATED` 后清理失败有独立待清理记录，符合 ADR0015:7。存档导入在树/索引提交后确认，异常只在同一operation已提交时接受成功；回退提示在 restore 后。

公开两游戏 `android/native-games/2048/game.c:64–85`、`fifteen/game.c:66–87` 均在完整临时写入、fsync、rename及目录同步后发出 save_committed；会话消费者检查身份/序号后落库。未扩大到私有BotW，也未推导手机存储语义。

---

### NFR-07.04

> 数据库迁移失败不静默删除用户库与存档，进入只读恢复并提供诊断/备份入口。

**Verdict:** partial · high；候选 **NFR-07-F2**。

**已有保护：**`data/Database.kt:82–110` 注册1→2→3→4增量迁移，无破坏性回退；初始化失败不发布ready，且有旧库保留数据的测试定义（`TransferPersistenceTest.kt:135–190`）。因此不能报成“无迁移”或“静默清库”。

**F2：缺少库不可用时的独立恢复出口。**持续迁移/schema验证失败时，`ui/HallApp.kt:209–215` 只提供“重试恢复”；普通存档、反馈页在ready分支内。`prepareDiagnostic:691–700` 依赖DAO，`SaveManager.createExport:85–98` 也依赖库。`MainActivity.kt:35–40` 的普通DAO流在ready前即订阅，未隔离为独立恢复模型。确认的差距是缺诊断/备份动作，未证明数据丢失或必然闪退。

应提供不要求成功打开玩家库的恢复状态、脱敏故障诊断和受控保全导出，隔离常规DAO写入/订阅；后续用隔离失败迁移夹具验证。规范依据另见 `05-data-state.md:117`、验收矩阵 `CON-15:261`。

---

**搜索与限制：**已追踪 journal/recover/reconcile/commit/success，以及 Android 的 readonly/readOnly/destructive fallback/database export 相关模式；具体范围与结果列在JSON。只写本需求的两个结果文件；未运行测试、网络、浏览器、CI状态、设备/USB、签名或虚拟化。未证明每个边界的实机结果，不改变暂缓的验收状态。安全策略、私有运行器和无关模块仅记录边界，不继续全仓审计。
