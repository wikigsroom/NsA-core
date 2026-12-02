# PKG-06 安装提交与恢复核对

源码身份：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`（父任务指定；未运行 Git）。2026-12-02，只读核对。详细逐条证据、检索和调用链见同目录 `PKG-06.json`。

| 规则 | 结论 | 范围 |
| --- | --- | --- |
| PKG-06.01 | implemented / high | 创建、展开、验证、发布、DB 激活与清理均有持久日志 |
| PKG-06.02 | implemented / high | 已验文件和 READY 落盘、同卷发布、再事务切换 |
| PKG-06.03 | implemented / high | 日志/磁盘恢复、两代日志发现、取消归属及延迟清理 |
| PKG-06.04 | implemented / high | 安装不自动删旧版；显式健康、回退与引用保护后清理 |

**本轮未确认新的 PKG-06 行为缺口，findings 为空。** 这是源码实施结论，不是实机断电或产品验收通过。

## 规范

- `docs/product/产品需求细则.md:644,650–655` 固定四条规则和 AC-P05 / T-12。
- `docs/engineering/04-transfer-install-save.md:59–76` 固定六阶段、跨文件系统/DB 对账、取消临界区、健康与回退条件。
- ADR 0008 的 `23–33` 行固定 Android 日志适配、任务身份、逐目录同步、完整候选验证、激活后仅清理及保留唯一旧副本。
- ADR 0014 的 `5,13` 行补充当前健康/回收和两代日志要求；`completion-round-2026-12-02.zh-CN.md:17–18,73,81` 明确 OPT-20/21 已修正，但仪器测试尚未在设备执行。

## PKG-06.01

`HallRepository.enqueue:245–262 → TransferScheduling.submit/wakeLegacy → TransferJobService/TransferWorker → TransferRunner.run/perform → Installation.install:122–197 → finish/InstallCommit.recover:27–58` 是正常安装链。运行器持有内核 TransferLease；安装、恢复、取消和维护受同一 operationLock 串行化，并检查活游戏进程。

`Installation.kt:17–27` 对日志临时文件先同步，再 rename 并同步父目录。`122–192` 依次写 CREATED、EXTRACTED、VERIFIED；`InstallCommit.kt:22–57` 写 DIRECTORY_PUBLISHED、DB_ACTIVATED、CLEANED 后退役日志。新祖先/嵌套目录同步在 `DurableDirectories.kt:7–38`，并未重复历史“只同步根目录”的问题。

## PKG-06.02

`TransferRunner.kt:177–188,237–245` 检查运行组件、签名索引和整包；`Installation.kt:153–192` 核对每文件长度/SHA、同步数据、复制签名索引、写 READY、同步所有目录后才写 VERIFIED。`StorageReconciliation.kt:18–47 → IndexStore.open:118–190` 根据 READY、清单摘要、签名索引、逐文件摘要和精确文件集合验证候选；READY 三个字段的存在本身不能直接激活。

`InstallCommit.kt:31–48` 在同一私有根的兄弟目录间 rename、复检并同步新目录后调用 `Installation.activate:199–207`；后者在一个 Room 事务内登记 ready 安装和 activeRelease。

有一项**格式映射疑问**：实际 `.ready.json` 仅写 `release_id/manifest_sha256/file_count`（`Installation.kt:188`），规范 `ReadyMarker` 要求十一项字段（`local-records.schema.json:44–57`）。当前 ADR 0008 和契约 README 明确映射的是 journal 适配器，未找到 READY 的同类明确映射。建议澄清私有格式的规范映射；完整消费者校验存在，不能据字段差异推导可启动半包，本轮不列为产品失败。

## PKG-06.03

冷启动链：`HallViewModel.initialize:43–46 → HallRepository.initialize:97–164 → 活会话归属对账 → Installation.recover:209–236 → StorageReconciliation.reconcile:52–79 → ready`。恢复先扫描 `.previous`，再扫描 `.json`；`restorePrevious:39–55` 在复制前校验持久任务、游戏、发行及清单身份，路径从固定根派生，并保留旧版命名适配。

**OPT-20 已在当前路径修正。** 重试 `Installation.kt:128–149` 复制并同步历史日志，同时保留当前文件，然后原子写新 CREATED。取消 `257–307` 先持久化 abandoned，清自己的下载和 staging；唯一 replaced 副本须有完整目标才移除；先同步退役 history，最后退役 current。已发布且仍有归属的完整候选允许完成提交。损坏日志保留诊断；失败任务和待恢复记录不被半包替换。

`HallRepository.transferAction:274–287 → cancelTransfer → scheduler cleanup → MaintenanceWorker:16–28 → Installation.cancel → acknowledgeCancellation` 先记取消意图，后清理确认；正常完成在 DB_ACTIVATED 后才 `completeTransfer`（`InstallCommit.kt:47–52`、`Database.kt:53–54`）。DB_ACTIVATED/CLEANED 恢复只做完成与清理，不把旧版重新激活。单个坏日志有独立异常处理。

**OPT-21 已修正。** `TransferPersistenceTest.kt:193–213` 包含索引 schema、release_id、resource role、计数和总字节及匹配摘要；`227–240` 首先断言有效完整候选，再施加额外文件和同长损坏。未将该合成夹具当作完整生产发行或设备测试。

## PKG-06.04

安装清理 `InstallCommit.kt:50–57` 只涉及本操作下载、staging 与同发行 replaced 副本，完整不同发行的旧安装保留。`Installation.prepareActivation:90–100 → SaveManager.backupUnderOperationLock:99–108` 检查存档兼容并生成同步过的升级前备份。

`SessionController.finish:315–324 → ContentHealth.stageUnderOperationLock:26–37 → 玩家明确确认 → ContentHealth.confirm:40–66` 才能建立本机健康：正常退出、首帧/交互/原生提交/返回事件、精确清单/App/注册表、完整资源与兼容的真实非空存档均有检查；首帧和安装完成均不直接设 healthy。

`HallApp.kt:282–285,392 → ContentHealth.collect:90–124 / HallRepository.rollback:424–436` 是显式管理链。回收要求当前健康与完整资源，拒绝活会话、任务、journal、pending save；保留当前、一个健康兼容回退、save-index 来源及全部 backup 来源。备份不可读或历史健康回退条件无法确认时停止回收。整体删除是另外确认的动作（`HallApp.kt:403 → HallRepository.deleteResources:374–391`），不是安装完成回调。

## 本轮验证边界

已读 `TransferBoundaryTest.kt:86–150` 的发布/清理故障、延迟清理不重激活和目录同步负控制，以及 `TransferPersistenceTest.kt:26–62,107–123,193–249` 的两代日志、归属、健康候选、完整候选和旧档案清理定义。它们未在本轮执行；Error 故障注入定义不能证明设备物理断电。

未运行全套测试、构建、探针、真机/USB、模拟器、Docker/WSL/虚拟机、浏览器、部署或 Git；仅新增本条只读审查产物。实际文件系统耐断电、精确 APK 的双版本游玩/健康确认/回退/清理仍待用户恢复设备验收。其他需求和正式生产门禁不在本条结论内。
