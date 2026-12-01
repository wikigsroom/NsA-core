> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# SAVE-04 — 存档导出、校验导入与可恢复交换

审查日期：2026-12-02。固定源码：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。仅进行源码与既有文档阅读；没有运行构建、测试、USB/手机、部署、浏览器或虚拟环境，也没有修改程序、规范或验收状态。

> 提供导出已提交存档至系统选择的持久位置，以及导入相应游戏存档。导入前验证格式、大小与游戏标识，并备份旧档；不在游戏运行中直接替换存档。
>
> — `docs/product/data/requirements.json:L2258–L2276`；`docs/product/产品需求细则.md:L952–L963`

**总体判定：partial，源码证据置信度 high；不等同验收通过。** 导出、校验、备份、交换日志、索引、进程租约和持久草稿的正常链路均已实现。发现一个可从源码确定的中断后空间清理缺口；另记录一个首次目录创建的耐断电静态风险，未断言已经发生丢档。历史 F1–F8 不作为本轮新增缺陷复报。

| 细则 | 逐字要求 | 判定 | 证据和边界 |
|---|---|---|---|
| SAVE-04.01 | 导出只读取已提交快照，经系统选择器写到玩家选定位置；取消无副作用。 | implemented，high（源码） | `SaveManager.kt:L38–L90`、`SaveExchange.kt:L35–L71`、`HallApp.kt:L151–L159`。统一大厅要求运行结束再生成固定 ZIP；选择器取消只清自有草稿，不改 committed。实际 SAF 提供方成功/失败行为未执行。 |
| SAVE-04.02 | 导入校验格式、游戏、兼容组、大小、清单与每文件摘要，拒绝越界和非法链接。 | implemented，high（源码） | `SaveFormat.kt:L37–L61`、`SaveManager.kt:L104–L142,L148–L166`、`Trust.kt:L53–L65,L107–L138`、`Installation.kt:L290–L316`。每文件 SHA-256 在确认后展开期间、目录交换之前验证；确认页预检不等于每文件内容已完整验证。 |
| SAVE-04.03 | 导入前自动保留当前有效档，离线事务替换后更新索引，失败恢复原档。 | partial，high（源码） | 备份和日志交换实现见 `SaveManager.kt:L145–L179`、`SaveSwap.kt:L32–L85`。D01：交换日志之前的进程终止可遗留无主展开目录，重启/取消未回收。R02：首次创建父目录的持久屏障不足，仅列静态风险。原档恢复和索引幂等路径均存在，不能据此声称通常导入会丢档。 |
| SAVE-04.04 | 游戏运行中不开放覆盖，明确先结束游戏；导入完成不直接启动或旋转。 | implemented，high（源码） | `HallRepository.kt:L302–L303`、`RuntimeLease.kt:L13–L22`、`SessionController.kt:L166–L175,L291–L319`、`HallApp.kt:L293,L409–L414`、`MainActivity.kt:L58–L65`。按钮可点击但进入覆盖流程前即明确拒绝活动会话；持有内核租约时也拒绝。成功只清草稿和提示，没有启动/旋转调用。实际 Binder/进程重建时序未执行。 |

`partial` 的边界是完整的中断恢复/清理保证，不是缺少导入或失败回滚实现；没有 `absent` 判定。若只把 SAVE-04.03 限于 committed 数据内容，核心替换路径已经实现，D01 属于同一恢复流程的空间与清理缺陷。工程约束 `docs/engineering/04-transfer-install-save.md:L82–L88` 另要求边界恢复及归属清理，所以不能将整个流程记为已经完全满足。

---

## 实际走过的调用与约束

下列短文件名均为 `android/app/src/main/java/org/nsa/hall/` 下文件；原生路径单独列出。

### 导出与取消

1. `ui/HallApp.kt:L291–L295` → `MainActivity.kt:L58` 的 `HallViewModel.beginSave` → `transfer/SaveExchange.begin:L35–L47`。先持久保存原游戏、操作 UUID、来源、阶段及预分配导出文件名；同一时间只允许一个 pending-save。
2. `SaveManager.createExport:L47–L49` 取得统一 `operationLock`，要求目标游戏会话与全局 runtime lease 都空闲，再先恢复旧交换。`HallRepository.saveRoot:L90` 是只返回路径的函数，不会抢先创建空 committed。
3. `SaveManager.files:L38–L45` 只遍历 committed，并拒绝目录/文件符号链接。2048 仅认 `state.dat`。非 2048 运行器的工作树在 committed 的同级 `.work`/`.new`，见 `nxnative/dm/host/hle_fs.c:L34–L37,L97`；它们不在遍历根内。2048 暂存文件位于 `../.2048-state.tmp`，成功 fsync、rename、同步目录后才发保存事件，见 `android/native-games/2048/game.c:L61–L82`。
4. `SaveManager:L52–L77` 检查文件数量、总量、空间，逐文件 SHA-256，形成并验证完整 save_schema 元数据；`L80–L90` 生成 ZIP、同步文件与 exchangeRoot，失败删本次不完整 ZIP。已经导入的 revision 和观测变更与来源信息通过 `L59–L74` 登记，未伪造原生保存事件。
5. `SaveExchange:L43–L46` 固定 ZIP 字节数与摘要后才进入 picker。`HallApp:L151–L159` 为每个操作 UUID 独立注册 CreateDocument；`claimPicker:L49–L52` 先存 awaiting-result。结果 `L54–L64` 核对 kind、UUID、阶段和固定 ZIP 摘要，然后流式写入玩家选定 URI，flush/close 成功后清草稿。
6. 取消选择器 `SaveExchange:L58` → `clear:L30–L33`；不读取或改写源 committed。陈旧结果在 `L55–L57` 被丢弃。写入异常在 `L71` 记 failed，保留 ZIP 供重试；不会删原存档。外部目标在写入中失败可能留下部分文件，代码没有把这种失败报成导出成功；源数据仍保留。

### 导入、校验、交换和索引

1. `HallApp:L295,L154–L159` → `MainActivity:L58–L63` → `SaveExchange.begin/claimPicker/result`。导入所选 URI 及本次文件名归属于原 UUID，`SaveExchange:L67–L80` 在可用时获取持久读取权限，完成私有复制和预检后释放权限。
2. `SaveManager.copyImport:L104–L115` 先写 `.partial`；每次写前独立限制归档 2 GiB，检查剩余空间，fsync 后改名。异常只清本次 partial。`SaveFormat:L33–L34` 单独定义展开 2 GiB、清单 8 MiB 上限。
3. `SaveManager.inspect:L117–L142`：归档大小 → 中央目录的链接/特殊项拒绝 → 有界读取 backup.json → 严格 UTF-8/重复字段 JSON → 结构和元数据验证 → 游戏和 local 玩家 → 当前安装兼容组 → 2048 权威文件限定 → ZIP 文件数/完整名称集合/重复项/方法/声明大小。备份无需平台签名，符合 `docs/product/页面与交互验收规格.md:L248`。
4. `SaveFormat.validate:L38–L60`：精确顶层和文件字段集合、数值序列、来源身份、UTC 时间、规范十进制字节数、文件数、逐项总量合计、SHA-256 文本格式、忽略大小写的重复和文件/目录冲突。`Trust.safeRelativePath/safeChild:L53–L65` 拒绝绝对路径、反斜线、冒号、控制字符、`.`/`..`、空路径段、尾随点/空格、过深/过长、非 NFC 和 canonical 越界。
5. `HallApp:L400–L414` 按持久 stage 展示确认/处理中/失败。`SaveExchange.confirm:L82–L91` 再核对私有 ZIP 字节数和摘要，写 applying 后进入 `SaveManager.importVerified`。全程由 SaveExchange mutex、ViewModel actionLock 和 UI working/stage 禁止取消/重复确认；取消确认前只清草稿。
6. `SaveManager.importVerified:L145–L168` 持有同一 operationLock，重新 requireIdle/recover/inspect；检查展开+旧档+安全余量，逐文件写入 staging。`SaveExpansionBudget.copy:L19–L27` 在每次 output.write 前检查该文件剩余和总预算；`SaveManager:L164` 验证实际大小及 SHA-256，全部目录同步后才继续。坏哈希不会进入交换。
7. `SaveManager:L168` 通过 `backupUnderOperationLock:L93–L102` 先生成旧有效档的独立 ZIP，再复制至本地 backups 的 partial、fsync、rename、同步备份目录。失败停在交换之前。随后 `L169–L174` 构造本地 import revision、原生 origin_commit_seq、来源发行和摘要，交给 SaveSwap。它不声称导入就是新的游戏原生保存成功。
8. `SaveSwap.publish:L72–L85` 再完整核对 staging，日志记录 old/new、metadata、previous_index；依次 journal → old 移到 before-import → new 移为 committed → Room 索引 → recovery 收尾。每次目录改名同步父目录。`atomicJson` 在 `Installation.kt:L18–L28` 执行文件 fsync、rename、目录 fsync；索引通过 `Database.kt:L63–L67` 的 Room Fact 持久操作写入。并未把目录 rename 与 Room 当作单一原子事务。
9. `SaveSwap.recover:L32–L69` 在 import_id 已登记且完整树吻合时保留新档；未完成登记则恢复 before-import 并回退 previous_index。无旧档的首次导入恢复为空或已登记新档。旧格式日志走隔离/恢复分支 `L41–L49`。`SaveManager:L175–L179` 当场补偿普通异常、保留需要恢复的日志；当前操作已完成时可幂等识别。

### 启动恢复、互斥和原生旁路

1. `MainActivity:L44–L46` → `HallRepository.initialize:L96–L144`：初始化和操作锁 → `SessionRecovery.kt:L14–L31` 用真实内核 lease 对账 → 只有 Idle 才恢复安装/SaveSwap → 开放 ready → `SaveExchange.recover:L113–L140` 恢复选择器/草稿归属与阶段。无法确认进程时继续保护存档；不是把旧 session 行简单标 ended。
2. `HallRepository.requireIdle:L302–L303` 同时检查未结束 session 和 `RuntimeLease.held`。`RuntimeLease.kt:L13–L22` 通过 FileLock，异常按仍被占用处理。`GameProcessService.kt:L37–L44` 在原生使用前取得进程租约，`L72–L76` 不在仍运行时随 Service 销毁释放它。
3. 启动 `SessionController.beginLaunch:L168–L175` 与导入共用 operationLock，先 requireIdle、恢复 save，然后登记 session；两个方向不能在检查后无保护地交叉覆盖。保存事件 `SessionController:L230–L255` 也持有 operationLock，验证 session/generation/seq，事务更新 save index 和 native seq。结束会话 `L291–L319` 等进程 lease 确认释放再关闭 session；延迟保存事件受 active/finishing/cancelled 身份限制。
4. 统一原生构建 `DM_HALL_BINDING` 下的旧菜单导入/导出动作在 `nxnative/dm/android/front_android.c:L465–L468` 被排除，旧请求消费在 `L1218–L1220` 被排除。独立旧 App 保留原行为，不误算为统一大厅仍存在的可达旁路。
5. 导入成功 `MainActivity:L65` 仅设置成功提示；`SaveExchange:L89–L90` 仅完成和清草稿；没有调用 controller.launch 或方向设置。`HallApp:L411` 明示玩家手动开始。

---

## D01 — 交换日志之前进程终止，取消后遗留展开存档目录

**级别：P2。源码路径置信度：high。分类：新增确认的空间/恢复清理缺口，不是已证实丢档。**

**触发与实际结果：**

1. 玩家确认导入，`SaveExchange.kt:L88` 已持久保存 applying。`SaveManager.kt:L150,L154–L167` 创建 `players/local/saves/<game>/import-<id>` 并逐文件展开；真正交换日志直到 `L174` → `SaveSwap.kt:L78` 才出现。
2. 在展开过程中，或展开完成至写入 journal 之前，App 主进程被系统终止。进程终止不会执行 Kotlin `finally`。旧 committed 未交换，所以原有效档仍在。
3. 冷启动 `SaveManager.recoverAll:L27–L28` 会访问该游戏，但 `SaveSwap.recover:L33–L35` 在没有 journal 和 before-import 时直接返回；不会扫描 `import-*`。
4. `SaveExchange.recover:L132–L140` 把未登记 import_id 的 applying 置为 failed。玩家点“取消草稿”时，`clear:L30–L33` 仅删除 save-exchange 中的 ZIP 和 pending-save。游戏目录里的 staging 没有被删除或登记待清理。
5. 新导入使用新 UUID（`SaveExchange:L38`），因此 `SaveManager:L154` 的同名重试清理也无法碰到旧 staging。每次中断后取消可遗留最多约 2 GiB 的展开文件，重复累积会让后续导入/下载/保存遭遇空间不足。删除整个游戏存档可带走它，但这是破坏性动作，不能视为正常取消的补偿。

**已主动反证：**

- `SaveManager:L178–L179` 的 finally 能清普通异常，但不能清被杀进程；不是声称所有失败都会泄漏。
- 同一个操作选择重试并完成时，`L154` 会删同名 staging；缺口明确限于中断后取消、丢失原操作归属后另建操作。
- `SaveExchange.recover:L117–L119` 有无主草稿清理，但根只限 `save-exchange`，不覆盖 saves 游戏父目录。
- `MaintenanceWorker.kt:L19–L25` 恢复安装和下载取消、修剪日志；`StorageReconciliation.kt:L50–L81` 对账安装和下载；两者没有 save import staging 的回收分支。
- committed 原档仍完整，未观察到数据越权、被删或启动半档；不升级成 P1 丢档问题。

**修复约束建议：** 在 operationLock 与无运行 lease 下，将展开 staging 的归属/阶段记录提前到创建前；恢复时保留仍被 pending-save/journal 引用的目录，对已经取消或失去归属的目录做受控、可重试的私有树清理。取消先检查是否已有交换日志或登记完成，不可直接通配删除所有 `import-*`。

**最小安全验证建议（本轮未执行）：** 使用独立 ContextWrapper/Room/files 临时根，填入少量人工构造存档；持久造出 applying 与无 journal 的同 UUID staging，重建 repository 并走 initialize/recover/cancel，断言 committed 字节不变、pending 和草稿消失、staging 也应回收。另保留被 journal 引用和运行 lease 占用的反例。无需真实玩家存档或手机。若要验证真实进程终止，后续再在独立测试包中加解包屏障，不能用真实玩家目录。

---

## R02 — 首次创建存档/备份目录的祖先持久屏障不足

**级别：待验证的静态风险（非已确认真实丢档）。缺少显式祖先同步的源码证据 high；断电后产生丢失的结论 medium，依赖文件系统。**

工程约束要求“每边界中断重启都能取回原档或已验证新档”，并保留旧备份（`docs/engineering/04-transfer-install-save.md:L82–L84`）。现有交换对已存在父目录的改名、日志和文件确实执行 fsync，不复报旧 F1。

**具体缺失：**

- `SaveManager.kt:L95` 用普通 `mkdirs()` 创建 `players/local/backups/<game>`，`L99–L100` 同步 ZIP 文件和这个叶目录，未同步首次创建的叶目录在其父目录中的条目，亦未逐级同步新建祖先。
- 首次存档导入 `SaveManager.kt:L149,L154` 普通 mkdirs 创建游戏父路径及 staging。`L167` 只同步 staging 子树；`SaveSwap.kt:L22,L55,L68` 同步游戏父目录，没有覆盖此前新建的 `saves/<game>` 在 saves 中的条目及更上层首次目录链。
- `Installation.atomicJson:L19` 确实调用 `durableMkdirs`，但 `DurableDirectories.kt:L9–L17` 只对当次发现尚不存在的目录执行同步。调用时游戏目录已经由普通 mkdirs 创建，missing 为空，不能反向弥补原先父目录条目的持久屏障。

**影响边界：** 这是第一次建立相关目录后遇到真实掉电/存储中断的保证缺口；普通进程重启不等于掉电。源码没有足够屏障来保证新目录在断电后保留，可能导致新备份或首次导入路径不可达；未验证 Android ext4/f2fs 是否通过额外日志行为碰巧持久化它们，不把“未 fsync 祖先”直接写成“必然丢档”。如果相关目录早已持久存在，普通交换的父目录同步可以成立。

**最小安全验证建议（未执行）：** 在临时根中追踪真实生产函数调用的目录同步集合，验证新目录从创建到发布是否覆盖到已持久 anchor；这能确认屏障缺失，不能证明真机掉电丢失。修正应在创建时使用受控 durableMkdirs，必要时显式同步至 filesDir 的祖先链。真实断电耐久结论需后续独立文件系统/设备故障验收；不操作现有玩家数据。

---

## 被推翻/收窄的怀疑与未核实范围

- **旧 F1–F8 不复报。** 当前存在先恢复后访问 committed、lease 保护、持久 pending、禁取消/重复提交、逐写预算、严格元数据、导入索引和 2048 权威文件过滤。`docs/hall/recovery-round-2026-11-07.md:L17–L25` 已把这些列为实现修正并保留设备边界；`docs/hall/source-review-2026-12-01.md` 没有宣称 SAVE-04 全部重新验收。D01 针对的是修正后仍无归属的**展开目录**，不是旧“确认档案只存在内存”或“失败直接删除可重试 ZIP”。
- **确认页尚未验证所有文件内容，不等于绕过校验。** 真正替换之前 `SaveManager:L164,L174` 会逐文件校验；坏文件不能因为确认页出现就被激活。
- **导入前先展开后生成备份，不等于先覆盖原档。** staging 是隔离目录，旧档备份成功后才 publish；不按规范示意顺序的字面差别虚报数据破坏。
- **保存事件与导入索引互相覆盖的竞态未成立。** `SessionController:L233` 事件持有同一 operationLock，requireIdle 同时保护会话及内核租约。
- **主进程重建立即放弃游戏保护的旧判断未成立。** `SessionRecovery.kt:L15–L29` 真实取得 lease 才关闭旧 session；无法确认时保持保护。
- **committed_device 范围待核实，不计确认缺陷。** `nxnative/dm/host/hle_fs.c:L506–L512` 在同时导入账号与设备存档 API 的游戏中可使用 `<DM_SAVE>_device`；大厅 `SaveManager:L38–L45` 只归档 committed，没有该 sibling。当前 main/debug registry 只列 2048 与 BotW，未读取商业游戏程序去证明当前 BotW 实际走双目录，也未运行游戏。下一款触发双存档挂载的运行器接入时应明确格式/备份/导入如何包括两部分，不能据此声称当前手机存档已经遗漏。
- **SAF、真正的进程杀死、ENOSPC、Android 文件系统 fsync、OEM 生命周期未实际测试。** 已阅读 `RecoveryBoundaryTest.kt:L27–L42,L59–L66,L80–L136` 与 `SaveRecoveryTest.kt:L39–L91,L128–L147` 的覆盖意图；没有执行它们，不能将测试存在当成通过。现有 publication-boundary 测试从 journal 发布开始，不能反证 D01 的 pre-journal 中断清理缺口。

---

## 搜索记录与未检查事项

有效搜索范围为仓库当前 Android 生产/测试 Kotlin、native 2048 和 nxnative 存档/Hall 接入源码；没有检查 ignored 私有游戏文件或真实存档。

| 模式与范围 | 实际找到的执行点/结果 |
|---|---|
| `SaveManager|SaveExchange|SaveSwap`，`android/app/src/main/java` | 唯一协调器由 HallRepository lazy 创建；ViewModel、SaveExchange、SessionController、Installation/AppUpdater 及 deleteSaves/deleteResources 调用均追读。没有第二个大厅导入入口。 |
| `import-|before-import|save-exchange|players/local/saves|recoverAllUnder`，同上 | staging 创建/普通 finally 位于 SaveManager；有日志恢复位于 SaveSwap；无主 ZIP 清理位于 SaveExchange。未发现无 journal 的旧 import staging 遍历清理。 |
| `Save|save|Import|Export|pendingSave`，HallApp/MainActivity | SAF 注册、操作 UUID、确认/处理/失败 UI、取消和重试均追读；成功没有启动/旋转。 |
| `requireIdle|operationLock|RuntimeLease|save-index|save-seq`，HallRepository/SessionController/GameProcessService/SessionRecovery/Database | 运行前登记、lease 持有与释放、重建对账、原生事件索引均追读。 |
| `safeRelativePath|safeChild|strictObject|checkedBytes|rejectLinksAndSpecialEntries`，security/transfer | 路径、重复 JSON、元数据边界、中央目录 Unix 链接/特殊文件拒绝及有界读取实现均追读。 |
| `syncAncestors|durableMkdirs|syncDirectory`，transfer 的 `-g 'Save*.kt'` | SaveManager 只有叶目录/子树同步调用，未调用 durableMkdirs/syncAncestors；atomicJson 下的通用 helper 已追读，未补既存目录祖先同步。 |
| `staging|import-.*orphan|存档.*孤|备份.*同步|committed_device`，`docs/hall -g '*.md'` | 找到旧审查/修正记录，未找到针对当前 pre-journal 孤儿 staging 或首次 saves/backup 祖先同步的后续已完成修正。 |
| `DM_SAVE|.work|dm_fs_commit|DM_HALL_BINDING|dm_saves_start|state.new|state.dat`，native 相关文件 | 已提交树/工作树边界、2048 外置暂存、原生旁路编译保护、设备存档 sibling 均定位；没有把独立旧 App 的保留实现当作当前大厅旁路。 |

早期用 Windows 文件通配作 rg 路径的调用出现语法错误；随后以目录加 `-g 'Save*.kt'` 或明确文件路径重新搜索，以上结论只依赖成功结果。一次编号读取越过 HallRepository 文件末尾报 IndexError，但所需 L40–L400 已输出；没有把报错当成文件内容缺失证据。

未检查的范围：全部其他 89 项需求、二进制与源码逐项一致性、全部 ZIP 库实现内部、第三方 DocumentsProvider、当前手机行为与任何实际断电结果。所有规则仍保持仓库原有 `not_accepted` 状态；本审查只供后续修正和独立反证。
