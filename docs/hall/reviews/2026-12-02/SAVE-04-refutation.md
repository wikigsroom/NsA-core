> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# SAVE-04 独立反证

日期：2026-12-02。审阅基线：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。待反证报告：`output/review-20261202/SAVE-04.md`。本轮仅阅读源码、规范和测试体，未运行测试/构建/手机/USB/部署/虚拟化/浏览器，未新增代理；仅写本报告。

## 判定

| 被核对主张 | 独立判定 | 保留的最小结论 | 必须删除或收窄的推论 |
|---|---|---|---|
| D01：pre-journal 导入进程终止，重启恢复并取消后仍留下旧操作 staging。 | **保留，高置信，P2 空间清理缺口。** | `SaveSwap.recover()` 在无 journal 时不扫描 import-*；`SaveExchange.cancel/clear()` 只清交换 ZIP 与 pending。原游戏目录中的 import-旧id 可以残留。 | 不能声称原 committed 丢失、被半档替换或所有导入异常都泄漏。相同 ID 的重试在满足前置条件、再次确认且进入清理行后能删同名 staging；不是无条件永久不可清。 |
| R02：首次创建目录祖先未同步。 | **保留静态屏障缺口；将真实掉电后果降级为未验证风险/undecidable。** | 普通 mkdirs 创建后仅同步叶目录/游戏父目录，未看到新祖先条目的一致持久屏障。现有 durableMkdirs 不会补同步已经存在的祖先。 | 不能把缺少显式祖先 fsync 直接判成已经/必然丢档；不能据此单独判 SAVE-04.03 的已存在旧 committed 回滚失效。规范给出耐中断结果，未逐字强制某一种 ancestor-fsync 实现。 |
| committed_device 未被统一导出覆盖。 | **只保留待核实范围；推翻其作为当前已确认缺陷的使用。** | 条件挂载到 sibling 的实现存在；大厅只遍历 committed。 | 没有当前两款游戏实际走双挂载的证据，不能宣称 BotW/当前手机已漏备份，也不能把它计入当前交付缺陷数。 |

## 1. D01：逐个尝试推翻清理缺口

所有以下 Kotlin 文件相对 `android/app/src/main/java/org/nsa/hall/`。

**可达的 pre-journal 窗口。** `SaveExchange.kt:82-89` 核对原操作 UUID 和 ZIP 后，先将 pending 的 stage 持久设为 applying，再调用 `SaveManager.importVerified()`。后者 `SaveManager.kt:145-154` 先取得 operationLock、确认无运行者、恢复旧交换、inspect，创建 `<files>/players/local/saves/<game>/import-<operationId>`；`:156-167` 展开/校验/同步 staging。真正 journal 写入是 `:174` → `SaveSwap.kt:72-78`，在完整 treeMatches 后才调用 write(journal)。因此 kill 在展开或进入 publish 前是实存窗口，`before-import`、新 import 索引和 journal 都可尚不存在，旧 committed 也尚未被 rename。

**反证 A：普通 finally 会不会在重启补跑？→ 不会。** `SaveManager.kt:175-179` 的 catch/recover/finally 保护普通异常；进程终止不执行原栈 finally。重启会创建新的协调器，不会恢复旧 Kotlin 栈。这仅否定进程终止场景，正常抛异常通常会清 staging，原报告没有被推广为所有失败泄漏的依据。

**反证 B：初始化全局恢复会不会清旧目录？→ 没有相应分支。** `MainActivity.kt:44-45` 依次 repository.initialize、saveExchange.recover。`HallRepository.kt:133-141` 在空闲状态调用 `SaveManager.recoverAllUnderOperationLock()`；后者 `SaveManager.kt:27-28` 枚举游戏父目录并调用 swap.recover。`SaveSwap.kt:33-35` 若 journal 不存在且 before-import 不存在，直接返回 null，无 staging 枚举。pre-journal 条件恰好满足，故初始化不会清它。旧 committed 保留也解释了为何不能称作数据丢失。

**反证 C：SaveExchange 的 orphan 清理或 applying 恢复会不会清旧目录？→ 根不同。** `SaveExchange.kt:117-119` 仅枚举 `SaveManager.exchangeRoot`；`SaveManager.kt:20` 将其定义为 `<files>/save-exchange`，不是 `<files>/players/local/saves/<game>`。`:132-140` 查不到同 id 的 import 索引时将 applying 置 failed，而没有删除原游戏目录的 import-旧id。合法旧索引碰巧已有相同 UUID 的分支只适用于同操作已经成功登记，不属于这里的 pre-journal 前提。

**反证 D：UI 无法取消 failed，或 cancel 会触发 swap 恢复？→ 两者均不成立。** `HallApp.kt:400-414` 把 failed 作为可点“重试”/“取消草稿”的非 processing 状态。`SaveExchange.kt:93-96` 接受 failed 并仅调用 clear。clear `:30-33` 释放 URI、删 `file(value)` 指向的交换 ZIP、删 pending；file `:23` 始终归属于 exchangeRoot，没有 swap 或 staging 回收。成功取消后旧操作所有权记录消失，目录仍存在。

**反证 E：retry 能否推翻残留？→ 只能收窄，不能推翻 cancel 场景。** `SaveExchange.retry:98-104` 保留原 UUID，导入有 ZIP 时只做 copyAndInspect，阶段回 confirm（`:74-80`）；它本身不清 staging。玩家再次确认 → importVerified，若 inspect、索引幂等判定和空间检查全部通过，`:154` 会删同名 staging 并重建。原报告关于“同操作重试并完成可回收”成立，但应保留两个前提：必须再次确认；且前置检查必须能通过。

尤其 `SaveManager.kt:151-154` 是先重新要求完整展开量+oldBytes+128 MiB 的 availableBytes，后删已有 staging；该校验在 try/finally（`:155-179`）之外。若已有部分展开消耗了临界可用空间，再次确认可能在 `:153` 就失败，尚未执行 `:154` 的清理。这里只能确认代码顺序及可构成的空间条件，没有实际制造 ENOSPC。说明“点重试总能自动回收”不是有效反证。取消后新建操作使用新 UUID（SaveExchange:38），也只清新 UUID 的同名目录，不覆盖旧目录。

**反证 F：维护或资源删除会不会自动回收？→ 正常维护没有；破坏性删除不是取消补偿。** `MaintenanceWorker.kt:19-25` 的恢复/下载取消/日志修剪，及 `StorageReconciliation.kt:50-81` 的安装/下载对账均不枚举 save import staging。`HallRepository.kt:379-387` 的 deleteSaves、`:351-356` 的不保留存档资源删除确实删除整个游戏 saves 父目录，能顺带带走 staging，但也删除玩家有效存档/备份，不能用此替代“取消草稿”的受控回收。保留存档的资源删除路径不会删除它。

**规范归属和影响收窄。** `docs/product/产品需求细则.md:962` 的 SAVE-04.03 核心是备份、离线交换、索引和原档恢复。此场景旧档未交换且仍在，D01 不单独证明这条核心数据恢复行为错误。缺口更准确落在 `docs/engineering/04-transfer-install-save.md:88` 的归属清理/残留记录要求以及同一导入流程的存储占用。保留总体流程 partial 可解释为这些关联工程约束尚未完备；不要用空间残留措辞替换成“原档恢复失败”。

`SaveFormat.MAXIMUM` 的展开上限及每次写入预算限制一次 staging 的数据内容约≤2 GiB；实际残留随中断位置变化，不能说每次必定2 GiB。重复“中断→取消→新 UUID”可以累积这类已确认未回收目录；对后续空间的确切影响未实测。

**现有测试是否足以否定 D01？→ 不足。** `RecoveryBoundaryTest.kt:89-104` 的最早故障点是 SaveSwap 的 journal-verified，已经不属于 pre-journal 展开期；其 sync 回调还是空实现，不能当作真实掉电。`SaveRecoveryTest.kt:69-80` 重建时处于 confirm，随后正常确认成功，未造 applying+无 journal+staging+cancel。没有执行这些测试，仅按测试体划分范围。

建议最小回归仍是独立临时根/Room 中建立 applying+合法 ZIP+部分旧 id staging、无 journal/before-import，经过生产 recover 与 cancel 确认旧 committed 不变且 staging 应被回收；另覆盖同 id retry/再次确认、空间预检失败、journal 引用保护、有效运行 lease。当前未运行。

## 2. R02：可证静态差异与不可证真实后果

**静态缺口保留。** `SaveManager.kt:95,99-100` 首次 mkdirs 建立 backups/<game>，仅对 ZIP 文件和 `<game>` 叶目录同步；没有同步新建目录在其父目录中的条目。首次导入 `:149,154,158,167` 建立 saves/<game>/import-id 及子目录，仅同步 staging 子树；`SaveSwap.kt:22,55,68` 同步的是游戏父目录，不能从源码看到 saves/<game> 这一新条目在 saves 及新 ancestors 上的同步。`SessionController.kt:172` 启动前也用普通 mkdirs，不能用它作为已持久祖先的通用证明。

**尝试以 atomicJson 推翻 → 失败。** `Installation.kt:18-23` 的 atomicJson 确有 durableMkdirs(parent)、journal 文件 fsync、rename、sync(parent)。但 `DurableDirectories.kt:9-16` 只对当次不存在的目录及其父目录执行 sync。上述普通 mkdirs 已经使路径存在，missing 为空，所以这次调用不能补原先新建 ancestors 的同步。对已存在且确实已持久的父目录，普通 rename + parent fsync 的路径并未因此被否定。

**规范判定降级。** 工程规范 `04-transfer-install-save.md:82-84` 要求同步、交换日志和每边界中断可恢复；`:66` 也禁止仅凭 rename 宣称耐断电，但没有逐字写成“必须采用 helper X/必须逐级 fsync 至 filesDir”。因此源码可确认“没有统一显式持久屏障/本实现无法据此证明新 ancestors 耐断电”，不能无试验直接确认 Android ext4/f2fs、OEM 存储栈在某次掉电必然遗失路径。

原报告 R02 标题和“非已确认真实丢档”应保留；其中“断电后产生丢失的结论 medium”宜统一降为 **未验证/undecidable**，避免将条件性风险量化成已确认事件。它不是已证普通进程 kill 的丢档路径，也不单独推翻已存在旧 committed 的备份/回滚。后续可先在临时根记录真实函数请求的同步集合，验证代码屏障改进；该结果仍不能替代真机断电/文件系统故障验收。

## 3. committed_device：仅作为后续内容接入范围

读取了真实分支：`nxnative/dm/host/hle_fs.c:506-512`。若 `dm_main_imports("_ZN2nn2fs13MountSaveData")` 为假，device mount 直接委托 account save 根；为真且执行该 device mount 时，才把 DM_SAVE 追加 `_device`，创建独立事务根。注释列举其他游戏不能替代当前商业游戏的可达调用证据。

大厅 `SaveManager.kt:38-45,51` 的源根由 `HallRepository.kt:90` 固定为 committed；`SessionController.kt:199-201` 传入这个 save_root，故 sibling 不在这次遍历内。这是**条件成立时**应覆盖什么内容的设计提醒。只读 main/debug `runtime-registry.json` 确认当前 slots 是 `nsa-2048-v1` 与 `botw-190-arm64-v1`；没有检查商业游戏程序 imports、实际文件树、挂载日志或当前存档内容。registry 列出 BotW 不能证明它执行上述条件双挂载。

因此维持原报告 `SAVE-04.md:108` 的“范围待核实、不计确认缺陷”。若另一个评审摘要曾将它写成“当前 BotW 存档导出遗漏/已损坏”，本反证明确推翻该推广。未来加入会执行双挂载的内容前，应明确游戏 save identity 包含哪些根、格式如何表达以及导出/回滚如何一致快照；这不是本次已经确认的当前设备问题。

## 反证范围与 notChecked

完整阅读本次 SaveManager、SaveExchange、SaveSwap，追读真实启动恢复、失败/取消/重试 UI、MaintenanceWorker、资源/存档删除、atomicJson/durableMkdirs、当前 HLE 账户/设备挂载条件；读取与 pre/post journal 边界相关测试体。搜索 `import- / import-journal / before-import / save-exchange / recoverAllUnderOperationLock / saveRoot / deleteSaves / syncAncestors / durableMkdirs / committed_device` 的当前 Android/HLE 路径，未找到另一个旧 staging 自动回收入口。

notChecked：未执行真实 kill/断电/ENOSPC/SAF/OEM 生命周期；未验证实际文件系统持久化语义；未读私有游戏 imports 或玩家数据；未修改来源报告、规范或验收账本。保留 D01 是源码路径结论，R02 和 committed_device 的实际后果继续作为待验证范围，不能写成真机复现通过。
