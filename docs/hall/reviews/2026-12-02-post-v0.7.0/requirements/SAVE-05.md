# SAVE-05 — 更新前快照、兼容回退与恢复引用

源码身份：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`（本轮指定身份；未运行 Git 命令）。只读审查应用源码、规范与已有测试；仅新增本记录及对应 JSON。未读取玩家实际存档，未运行测试、手机、部署、浏览器、虚拟化环境或应用。

| 规则 | 原文（`docs/product/产品需求细则.md`） | 源码判断 |
|---|---|---|
| SAVE-05.01 | L976：App/内容升级前按兼容规则保留可恢复的旧存档快照及来源版本。 | partial，medium：正常 App/内容入口已实现；内容恢复按 release 去重，不能覆盖暂停期间新增的保存修订。 |
| SAVE-05.02 | L977：回退同时要求旧资源、旧模块和兼容保存组，不能只检查旧包还在。 | implemented，high：当前索引组匹配、精确本地健康、完整资源及可信编译组件均需通过。 |
| SAVE-05.03 | L978：不兼容的新版存档不静默降级；显示可选备份与影响，由用户明确选择。 | partial，high：有安全拒绝和普通导入确认，缺少不兼容回退所需的目标版本/备份选择。 |
| SAVE-05.04 | L979：清理旧版前检查是否仍承担回退或唯一备份引用，禁止自动删掉唯一恢复点。 | implemented，high：显式回收保护当前、一个可回退版本、存档来源和所有本地备份引用；任务/会话/已知待恢复日志阻断清理。 |

这些是源码判断，不是四条规则的设备验收。发现项仍须独立代码与规范反证；未将源码候选写成已发生的数据丢失。

## .01：备份生成与激活顺序

内容链：`TransferRunner.kt:241–245` 在操作锁和空闲检查下进入 `Installation.install`。`Installation.kt:90–100` 在有旧版及保存文件时检查相同保存组，或新版明确列出旧 release；通过后才创建 `before-upgrade` 备份并持久写 `save_backup_for`。正常路径在 `Installation.kt:191–197` 先备份、再 VERIFIED、再进入提交器；恢复在 `Installation.kt:108–109` 再走该检查。`InstallCommit.kt:31–48` 在完整候选验证和目录发布之后才调用 Room 激活，因此备份不是 UI 完成后的补做动作。

App 链：`HallApp.kt:673,678` 的继续/新下载入口分别走 `retry → prepare → install` 与 `prepare → install`，整个用户动作由 `MainActivity.kt:57,69–71` 的动作锁阻断新游戏启动。`AppUpdater.kt:84–88,104–110` 在准备结束和交系统安装之前取得操作锁、确认空闲、恢复保存交换、按 `save-index` JSON 的哈希判断变化并备份。正常原生提交递增本地 revision（`SessionController.kt:245–257`）；导入也递增 revision（`SaveManager.kt:174–179`）。`SaveManager.kt:55–81,87–107` 从恢复后的 committed 文件生成含逐文件摘要、大小、来源 release、本地序号的 ZIP，文件同步后再 rename 到私有备份目录；失败上抛而不继续相应激活。

**SAVE-05-F01 · P2 · 内容恢复只按旧 release 记备份，暂停后新增进度没有重新快照（源码候选）。**

1. A 是有效版；安装 B 时开始备份 A。用户暂停通过独立的传输命令锁写 `paused`，不等待安装操作锁（`HallRepository.kt:274–286`；`Database.kt:45`）。
2. 备份完成后写入 `save_backup_for=A`、VERIFIED；随后的 checkpoint 发现暂停/代次变化而停下（`Installation.kt:97–99,191–193`；`TransferRunner.kt:103–105`）。
3. 暂停的 VERIFIED 日志在恢复中被保留（`Installation.kt:223`）。A 仍可运行：启动只因该游戏任务处于 installing/verifying 而拒绝，paused 不命中（`HallRepository.kt:355–357`）。A 再保存会产生新 revision。
4. 恢复任务后，`finish → prepareActivation` 看见的有效版仍是 A；`save_backup_for == activeRelease` 因而跳过新备份，随后可以激活 B（`Installation.kt:97–109,225–226`）。没有比较本地保存 revision、文件摘要或备份身份。

后果是保留的升级前 ZIP 可能只覆盖较早进度，而非最终切换前的已提交进度。当前 committed 数据仍在；必须再发生新版改写/恢复需求才会影响玩家，**未证明实际数据丢失**。本项对 .01 的解释是“升级前保留当前已提交快照”；若规范允许任一更早的旧快照即可，需由独立规范审查收窄结论。反证还应查是否存在另一条禁止在此 paused 状态游玩 A、或在恢复前强制新快照的调用链；本次未找到。

App 分支没有另报“索引未变导致 UI 重试漏备份”：当前重试重建 attempt（`AppUpdater.kt:58–59,141–144`），会再次从真实文件生成快照。它可能形成重复 ZIP，是 UPD-05 所记录的容量优化，不能据此推导丢档。App 升级备份仅遍历 `activeRelease` 非空游戏（`AppUpdater.kt:36`）；卸载资源但保留存档后的升级策略仍需明确，未单独定为缺陷。

## .02：旧资源、旧模块、当前保存组

`HallApp.kt:284 → HallRepository.rollback:424–436`：先取得操作锁，拒绝运行会话/内核租约、活动传输、当前/previous 安装日志及待处理保存操作。候选链 `ContentHealth.kt:69–86` 要求本机可用事实绑定当前 APK/注册表/清单、ready 状态和当前索引的兼容组（无索引时使用当前有效版声明）；不匹配的组被跳过。

随后 `validateInstalledUnderOperationLock(full=true)`（`HallRepository.kt:343–352`）同时核对完整资源、原签名清单、当前可信阻断策略、运行 slot 和最低能力。资源检查不是只看目录存在：`StorageReconciliation.kt:18–45` 核对 READY/索引、每文件大小与摘要以及准确文件集合。`Trust.kt:114–126` 核对 slot、profile、模块 build ID、shader、批准驱动集合和实际内置库摘要。调用方再次验证候选、恢复保存交换、备份当前档，然后事务切有效版（`HallRepository.kt:430–435`）。

不兼容的当前组不会被这条正常回退链直接交给旧版。保存组来自持久索引和签名声明，本次未验证真实游戏格式语义或漏事件后的设备行为。`rollbackCandidate` 按安装时间选择非 active release 的版本顺序问题由 **UPD-03** 独立报告；本项只核对资源/组件/保存组门禁，不重复立项。

## .03：安全拒绝存在，恢复选择不完整

**SAVE-05-F02 · P2 · 不兼容回退没有“旧版本＋匹配备份”选择路径（源码候选）。**

触发：同一 App 内，A/g1 已本地确认可用；B/g2 明确声明能升级读取 A 并完成安装，已有 A/g1 自动备份；B 保存后当前索引为 g2。玩家要恢复 A/g1。A 的旧资源与内置模块、g1 备份都仍可存在。

`ContentHealth.kt:78–86` 只用当前 g2 搜索候选，A/g1 被过滤；`HallRepository.kt:429` 只返回“没有适用于当前 App 与存档的本地可用旧版本”。该失败分支不读取备份并展示可恢复组合。存档页的备份列表只分享 ZIP（`HallApp.kt:299–305`），普通导入又必须与**当前有效版**保存组相同（`SaveManager.kt:136–138`），所以先手动选择 A/g1 的 ZIP 也无法通过 B/g2 的预检。`SaveExchange.kt:75–90` 和 `HallApp.kt:407–421` 有普通导入的来源、大小、覆盖影响及明确确认，但没有目标旧 release 参数或协调回退操作。

这是恢复选项缺口，当前档和备份被保留，未声称存在静默降级。`.03` 不是 absent，因为拒绝不兼容与普通导入确认已实现。规范张力须保留：页面规格 `docs/product/页面与交互验收规格.md:389` 允许“不兼容回退明确拒绝或选择恢复点”，而本次要求的精确 `.03` 明定显示备份与影响；ADR 0014 没有明确豁免 `.03`。独立规范反证应决定这是实现补齐还是需要显式修改细则，不能默默用较宽页面句子覆盖它。

## .04：清理引用与唯一副本

`HallApp.kt:283 → ContentHealth.collect:90–124` 是显式旧版回收入口；`MaintenanceWorker.kt:20–25` 自动维护只恢复安装/清传输及日志，没有调用这项旧版回收。回收前有以下完整链：

- `HallRepository.requireIdle:326–327` 同时看持久未结束会话和真实内核租约；`ContentHealth.kt:92–93` 再拒绝活动传输、待安装日志和本游戏 pending-save。
- `Installation.hasPending:309–310` 将当前 `.json` 与 `.previous` 计入已知待恢复集合，解析不明时保守阻断；previous-only 日志先验证归属再原子恢复（`Installation.kt:39–46,209–226`）。
- 当前版必须已本地确认健康且完整验证；保留 active 和一个有效、兼容、健康的回退版。存在 healthy 标记的其他旧版却无法确认候选时直接停止清理（`ContentHealth.kt:94–103`）。
- 保留当前索引 `source_release_id` 和**每个**本地备份的来源版本；备份元数据不可读/缺来源时抛错停止，未猜测来源（`ContentHealth.kt:104–113`）。只删除其余安装行对应的版本目录，先标待修复、删除成功后才删索引（L115–122）。
- 安装临时清理与历史版本回收不同：`InstallCommit.kt:50–57` 不再激活历史版本；replaced 只有已验证 target 存在才删。取消时同样保留唯一旧副本或未知目录（`Installation.kt:262–265,283–288`）。保存交换只在已索引且完整新快照成立时清理 before-import，否则恢复旧档（`SaveSwap.kt:53–68`）。

未找到自动删除唯一可恢复旧版/备份的路径。所有备份引用都被保留可能使旧资源长期占空间，但没有冻结的备份数量/时限门槛；安全淘汰策略、去重及容量预算属于可选后续决策，不作为 .04 缺陷。玩家明确选择“删除整个游戏资源/存档”的独立流程不等同于该旧版自动回收，源码和页面均区分（`HallRepository.kt:374–392,414–422`；`HallApp.kt:403`）。

## 检查记录与边界

检索覆盖 `android/app/src/main`、两类测试及相关机器契约：`before-upgrade|save_backup_for|save_revisions|save-index:|save-seq:` 找到上述唯一备份标记/索引写链；`compatibility_group|compatible_previous_releases|rollbackCandidate` 找到内容升级、回退、普通导入三个组门禁，没有备份驱动的目标回退入口；`ContentHealth.*collect|hasPending|source_release_id|backups` 找到显式回收及引用集合。进一步逐一追读调用方，未以函数名代替调用链证据。

已有测试只读：`SaveRecoveryTest.kt:39–60` 覆盖导入前备份、重复导入修订与来源；`RecoveryBoundaryTest.kt:89–124` 覆盖保存交换各边界及唯一旧副本；`TransferBoundaryTest.kt:115–149` 覆盖安装发布/清理边界及保留副本；`TransferPersistenceTest.kt:47–62` 只验证健康候选不会自动晋级。检索 `save_backup_for|save_revisions|rollbackCandidate` 在测试中无直接用例；本轮没有执行这些测试或新增探针。

未检查/未验证：完整需求集、原生格式迁移语义、实际暂停时序和进度恢复、真实 kill/断电/重启、文件系统耐久性、系统 APK 安装、真机与生产部署、真实玩家保存文件。两个源码候选保留给独立代码/规范反证；UPD-03 版本选择与 UPD-05 重试重复备份保持各自归属。没有更改验收状态。
