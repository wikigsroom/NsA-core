## UPD-03 — 更新失败后的旧版恢复与本地健康

> 新版准备失败仍可使用未撤回的旧版；安装和首启健康检查结束前保留已承诺的恢复条件，不因空间紧张偷偷删除唯一可运行版本。
> — docs/product/产品需求细则.md:L1069

**Verdict:** partial · confidence: high。四条规则中 UPD-03.01 / .03 / .04 的源码保护已落实，UPD-03.02 在连续回退选择上有一个 P2 缺口。源码身份：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`。本记录是源码首轮审查，不是设备验收，也尚未完成独立反证。

**规范优先级：**已读仓库 AGENTS.md / CLAUDE.md。按 `docs/engineering/README.md:L3`，本次采用 ADR 0014 与 completion-round 的新增实现约束，保留原需求编号。ADR 0014:L5 明确：

> A first frame alone never promotes health. Rollback rechecks the signed policy, current compiled slot and full resource integrity.

同段要求保留 active、当前/待执行会话与日志、一个健康兼容回退版本、存档/备份引用，并禁止当前健康前删除唯一可用旧副本。`docs/hall/completion-round-2026-12-02.zh-CN.md:L34-L36` 将本地恢复证据与正式 30 分钟适配验收分开，并规定“回退按安装时间寻找适合当前 App、当前存档组且本地确认过的旧版本”。英文版 L36 同时写明 `older versions` / `predecessor`。未将历史报告中的缺口或真机证据延后直接当作当前缺少实现。

---

### UPD-03.01

> 新包下载、校验、准备或首次运行失败时保留旧有效版及恢复引用。
> — docs/product/产品需求细则.md:L1075

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 新版准备失败不能覆盖/删除独立旧 release 及恢复归属；首启未建立本地健康前不能自动释放唯一旧副本。

**Where enforcement lives:**

- `HallRepository.kt:L245-L262` 只在新清单、空间和授权检查后创建独立传输，不切 active。`Installation.kt:L122-L150` 使用按 game/release/transfer 生成的 target/staging/replaced，重试保留历史日志及 previous_active_release_id。
- `Installation.kt:L153-L207` 在逐文件完整展开、摘要、索引、READY、同步与存档兼容/备份后才激活；activate 仅写入此 release 并切指针，不遍历删除其他 release。
- `InstallCommit.kt:L27-L57`：CREATED/EXTRACTED 不激活；VERIFIED/DIRECTORY_PUBLISHED 校验完整 target/staging/replaced 再发布；DB_ACTIVATED 不重新切指针。清理同 release replaced 前要求有效 target。
- `ContentHealth.kt:L90-L113` 禁止未健康当前版的 GC，且保留 active、一个有效候选和存档/备份引用。

**Paths walked:**

- 下载确认 → enqueue → TransferRunner.perform → archive 校验 → operationLock/requireIdle → Installation.install → prepareActivation → SaveManager.backupUnderOperationLock → InstallCommit.recover → activate。
- 下载/校验/展开失败 → TransferRunner.run catch / reclaimFailed → 仅回收 CREATED/EXTRACTED 的 staging，失败任务与旧 active 保留（`TransferRunner.kt:L51-L61`；`Installation.kt:L238-L255`）。
- 首次运行失败 → SessionController.finish(failed/crashed/cancelled) → 不 stage 健康；collect 被 healthy(current) 拒绝（`SessionController.kt:L315-L322`；`ContentHealth.kt:L96`）。
- 冷启动 → 会话租约对账 → Installation.recover → .previous/.json 归属验证 → finish / abandon / reclaimDraft → StorageReconciliation.reconcile（`HallRepository.kt:L145-L162`；`Installation.kt:L209-L276`）。

**中断边界核对：**重试复制并同步 .previous 时 current 仍存在；previous-only 会独立发现。发布未完成时完整旧版或候选及日志保留；DB_ACTIVATED 阶段只完成清理，不用延迟日志恢复旧 active；取消先持久写 abandoned，历史日志先退役。GC 先将非引用行标为 repair_required，再删除目录/行，保留根不进入删除循环（`Installation.kt:L39-L55,L135-L150,L257-L307`；`InstallCommit.kt:L31-L57`；`ContentHealth.kt:L115-L123`）。这些是源码顺序结论，未执行真实断电测试。

**Searched:** `releaseRoot\\(|versions/|deleteInstall|deleteResources|collect\\(|healthy\\s*=|content-health` → 已核对生产 release 的全部删除/健康入口；正常历史 release 只在显式 GC 或整个游戏删除中删除，没有低空间自动删除入口。`previous|recover|abandon|reclaimDraft|save_backup_for|previous_active_release_id` → 已读安装的恢复、重试、取消与备份分支。

**How the verdict was reached:** 失败更新和首次运行不删除独立旧版；自动清理只针对未验证草稿/临时，同 release 唯一旧副本另有完整性保护。后述回退方向缺陷限制旧版选择，但不等于旧文件或恢复引用被删除。

**Open questions:** 无未解决源码问题；物理 I/O 故障执行列在 unverified。

---

### UPD-03.02

> 旧版未阻断且当前模块/存档兼容时允许继续，不强迫完成失败更新才能用。
> — docs/product/产品需求细则.md:L1076

**Verdict:** partial · confidence: high

**What this demands of an implementation:** 失败任务不能强迫旧 active 完成新版准备；符合当前签名策略、模块及存档条件的旧版应有可用恢复路径，回退方向与 completion-round 的“旧版本”一致。

**Where enforcement lives:**

- `HallApp.kt:L263-L268` 为当前 active 提供独立继续入口。`HallRepository.kt:L355-L372` 启动使用 active 的本地 InstallRecord，只阻止 verifying/installing，失败/暂停任务不强制完成。
- `HallRepository.kt:L343-L352` 与 `Trust.kt:L114-L127` 保留完整资源、精确签名、已知 blocked、当前编译 slot/库摘要、驱动批准集合和设备能力检查；offline_permitted 内容可在刷新策略失败时使用已知策略。
- `ContentHealth.kt:L69-L86` 过滤当前 APK/registry 的本地健康、当前存档组与全量资源；无效候选跳过，取消重新抛出。
- `HallRepository.kt:L424-L436` 对选中候选再校验、恢复存档、先备份再事务切 active；但候选没有版本方向限制：

```kotlin
// ContentHealth.kt:L80-L84
for (record in dao.installs(game).sortedByDescending { it.installed }) {
    if (record.releaseId == active || !healthy(record) || JSONObject(record.manifest).getJSONObject("save").getString("compatibility_group") != group) continue
    try { repository.validateInstalledUnderOperationLock(record, full = true); return record }
    catch (error: CancellationException) { throw error }
    catch (_: Exception) { /* Try the next locally confirmed compatible version. */ }
}
```

**Paths walked:**

- 继续游戏 → startGame → SessionController.beginLaunch → preflightUnderOperationLock → 当前 active。失败下载不命中安装/校验临界区阻断。
- 回退按钮 → rollback(gameId) → rollbackCandidate → healthy / 同 save group / full validate → 候选再验证 → SaveManager.recover/backup → Room 事务切指针。
- A(t1)、B(t2)、C(t3) 均健康兼容：C → B；再次点回退为 B → C，A 仍有效却无法从这个入口到达。`Database.kt:L58-L59` 返回全部安装；`HallApp.kt:L284` 只有单参数回退按钮。

**Searched:** `rollbackCandidate|rollback\\(|sortedByDescending|installed|activeRelease` → 只有一个生产选择器/单参数回退入口，无按 release 选择器、回退游标或 older-than-active 条件。`compatib|save-index|requireLaunchPolicy|installedPayload` → 已读正常继续、组筛选与策略累计阻断，未将拒绝不兼容候选误报为缺陷。

**How the verdict was reached:** 通常的失败更新继续旧 active 和首次回退都有保护；连续回退没有按当前版本向前寻找旧安装，不能给出 implemented 全路径结论。对应 **F-UPD-03-01 / P2**，不是普遍禁止旧版启动。

**Open questions:** 如果存在另一个正式玩家可达的按 release 恢复入口，需由独立复核提供；当前源码搜索未发现。

---

### UPD-03.03

> 释放空间需用户明确选择且说明失去何种回退条件，不能静默删唯一可用版。
> — docs/product/产品需求细则.md:L1077

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 空间不足只能等待或让玩家显式管理；安全清理不得越过当前/回退/存档引用，整体删除须明确告知资源影响并默认保留存档。

**Where enforcement lives:**

- `TransferRunner.kt:L117-L123` 空间不足进入 storage 等待；`MaintenanceWorker.kt:L14-L28` 恢复/取消安装与清日志，没有调用旧版 GC。
- `HallApp.kt:L283` 玩家明确点击“清理不再引用的旧版本”；`ContentHealth.kt:L90-L113` 要求空闲、无传输/恢复/存档操作、当前健康与 full 校验，再保留 active、有效候选、save-index 来源及所有本地备份来源。备份不可读或无法确认旧候选时在删除前停止。
- `ContentHealth.kt:L115-L123` 仅删除 retained 外的安装，并先写待修复行；删除失败不会返回成功释放字节。
- `HallApp.kt:L403` 的“删除游戏资源”另有确认，告知资源被移除后需重新下载；keepSaves 默认 true，取消保留会提示不可撤销。`HallRepository.kt:L374-L392` 仅显式 keepSaves=false 才删除存档/备份。

**Paths walked:**

- 显式 collect → operationLock / requireIdle(含 RuntimeLease) → 无 activeTransfer / 安装日志 / pending-save → healthy(current) / full validation → retained → 仅非引用根删除。
- SaveManager.createExport → backup.json 写真实 source_release_id → 同卷 rename 到玩家备份目录 → collect 从每个 .nsa-save.zip 的 backup.json 取来源（`SaveManager.kt:L65-L108`）。
- 存档导入 → pending-save 阻断 → SaveManager.importVerified / SaveSwap.publish/recover → 原档或完整已索引新档保留 → GC 读最终 save-index（`SaveManager.kt:L151-L185`；`SaveSwap.kt:L31-L85`；`SaveExchange.kt:L75-L92,L114-L141`）。
- 整个游戏删除 → 独立明确确认 → deleteResources；默认保留存档，属于玩家放弃安装资源的操作。
- GC 中断在标记/删目录/删行之间只影响此前已判定无引用的安装；未声称真实断电持久性已验证。

**Searched:** `ContentHealth\\(|collect\\(|deleteResources|deleteRecursively|removeOwnedTree` → 已核对显式与后台删除入口。`source_release_id|before-rollback|before-upgrade|backup.json|pending-save|import-journal` → 已读备份来源、导入恢复和收集引用，未从文件名推断备份归属。

**How the verdict was reached:** 不能仅因没有额外 GC 确认弹窗就判缺陷：操作本身是明确选择，承诺的恢复引用受保护；真正放弃全部资源有单独说明与确认。F-UPD-03-01 会影响“较旧前驱”的候选方向，应同步修正，但不据此声称当前健康后回收其他副本必然造成存档丢失或删除唯一可用版本。

**Open questions:** “older predecessor”的方向缺口归入同一个 finding，不重复计数；当前本条的显式操作和唯一可用版保护已落实。

---

### UPD-03.04

> 健康结果绑定本次版本，不把旧版已可玩记录当作新版已验证。
> — docs/product/产品需求细则.md:L1078

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 新 release 不继承旧健康；本地候选及确认必须匹配版本/清单/会话/实际 APK/注册表和相容存档，不能单凭首帧或退出 UI 晋级。

**Where enforcement lives:**

- `Database.kt:L19-L22` 安装主键为 game/release，healthy 默认 false；SessionRecord 记精确 release。`Installation.kt:L199-L207` 只对相同 release 且同 manifest 保留原记录，新 release 仍默认不健康。
- `SessionController.kt:L239-L265` 按 session/generation/seq 接受事件，native save-index 写该运行 release、session、原生 seq 与组；L315-L322 只有 ended 会话 stage。
- `ContentHealth.kt:L21-L66` 候选必须有 first_frame、interactive、save_committed、exit_complete、return_to_hall，且和 native save-index 匹配；确认仍要求 active/session/release、manifest、APK、registry、save revision/group 一致，全量资源与非空存档文件摘要检查通过，再事务写该 release 健康。
- `ContentHealth.kt:L69-L74` 读取 exact release fact 并要求相同 manifest/APK/registry；`Trust.kt:L85-L89` 哈希实际安装 APK 与原始 registry assets。

**Paths walked:** native 保存事件 → 持久 save-index → 正常 finish/trace → stage(所有早退条件)；玩家确认 modal → confirm → idle/identity/full validation/save checks → Room 事务晋级此 release；rollbackCandidate/collect → healthy 精确身份。安装、修复、存储对账都没有把新 release 直接置 healthy=true。

**Searched:** `healthy\\s*=\\s*true|content-health-candidate|content-health:` → 唯一生产晋级点是 confirm。`saveSeq|save-index|stageUnderOperationLock|recordSessionDiagnostic` → 已核对事件、持久索引、trace、确认读链。已有仪器测试 `TransferPersistenceTest.kt:L47-L62` 只创建候选并验证未自动晋级，本次没有执行仪器测试。

**How the verdict was reached:** 健康绑定精确本地身份，不等于正式可玩性；缺少真机执行只列为验证边界，不判为缺少源码。

**Open questions:** 无未解决源码问题。

---

### F-UPD-03-01 · P2 · 连续回退重新选中较新版

**Trigger:** 安装时间 A < B < C，三者在当前 APK/registry 下本地健康、同存档组、内容/模块/策略有效；当前 C 回退 B 后再次点击回退。

**Consequence:** 实际返回 C，继续可在 B/C 之间切换，仍保留的更早 A 无法由该按钮选到。`HallApp.kt:L284` 仍提示已切换旧版本。较新的 C 可能仍安全可用，因此本 finding 是恢复方向/选择缺陷，不是已证实的存档丢失。

**Evidence:** `ContentHealth.kt:L76-L86`；`Database.kt:L58-L59`；`HallRepository.kt:L424-L436`；`HallApp.kt:L283-L284`。同一选择器还用于 collect 的候选保留（`ContentHealth.kt:L98-L103`）。

**Spec basis:** UPD-03.02（产品细则 L1076），completion 中文 L36 的“旧版本”，英文 L36 的 `older versions` / `predecessor`。不是从 rollback 方法名发明方向要求。

**Classification:** source_defect。**Validation:** 隔离电脑探针直接编译未修改的生产 `ContentHealth.kt`，外部 Android/Room/DAO/校验依赖用 stub。结果 C→B，active=B 后候选=C，A 仍安装；无效 B 跳至 A、取消传播及通常引用保留正控制通过。见 `../probes/upd03/Probe.kt` 与 `../probes/upd03/result.json`。它不验证真实签名、SQLite、设备文件系统或断电持久性。

**Possible refutation:** 若有正式的按 release 选择入口，应收窄不可达后果；若语义本就允许任意非 active 版本，应解释并修订两份明确写“更旧前驱”的实施文档。C 健康兼容这一点已经体现在 P2 严重度及有限后果中。独立 code/spec challenge 待父审查，不能标为已完成独立反证。

**Not checked / unverified:** 其他一级需求、APK 更新专项及实际部署不在本 agent 范围。未使用 USB、虚拟化或浏览器；未改产品源码、提交或推送。实际双版本游玩、保存重读、模块/策略变化及设备故障注入仍延后。未新增“缺少设备证据＝缺少源码”的 finding；未把容量/GC 交互建议混作缺陷。
