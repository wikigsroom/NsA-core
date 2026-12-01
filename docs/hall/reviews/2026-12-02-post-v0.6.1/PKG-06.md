# PKG-06 独立源码复查

固定提交：`5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`。本报告只审查 PKG-06 的四条规则。完整可机读证据、已读范围与搜索记录见同目录 `PKG-06.json`。

未修改源码、未运行测试或构建、未连接手机或浏览器、未调用 Docker/WSL/虚拟化。独立反证尚待另一审查者完成。`PKG-06=not_accepted`、`AC-P05/CON-06=not_run` 保持原状。

## 逐条结论

| 规则 | 原文 | 源码判定 | 核心证据及限制 |
| --- | --- | --- | --- |
| PKG-06.01 | 候选安装经过创建、展开、验证、目录发布、DB 激活和清理的持久提交日志。 | implemented | `Installation.kt:119–140/171–180` 写 CREATED、EXTRACTED、VERIFIED；`InstallCommit.kt:22–24/44–57` 写 DIRECTORY_PUBLISHED、DB_ACTIVATED、CLEANED。`atomicJson:17–22` 对临时文件同步、rename、同步父目录。CREATED/EXTRACTED 在重试时可重建 staging；不是按展开字节继续。重试历史日志窗口见候选 O02。 |
| PKG-06.02 | READY 记录绑定清单摘要和校验结果，文件落盘后同卷 rename，再事务更新 active_release。 | implemented | `Installation.kt:47–56` 的 target/staging/replaced 同父目录；`145–180` 逐文件校验及同步、绑定 READY 与清单/数量；`valid` 调 `StorageReconciliation(full=true):18–47` 复核完整摘要和精确文件集合；`InstallCommit.kt:35–47` 发布并验证后，`Installation.kt:187–195` 才用一个 Room 事务登记安装与切换 activeRelease。未仅凭 READY 文件存在判断成功。 |
| PKG-06.03 | 文件系统与数据库不构成一个原子事务，重启按日志和目录对账完成或回滚。 | implemented，存在有界历史日志发现缺口 | `HallRepository.kt:96–147` 初始化先恢复，再标 ready；`Installation.kt:197–219` 每个日志独立验证任务身份和所有权；`InstallCommit.kt:27–57` 分别处理候选发布与已激活后的清理；DB_ACTIVATED 之后不重新激活旧版本。`reclaimDraft:221–238` 仅回收 CREATED/EXTRACTED；取消链 `253–281` 保留未知及唯一旧副本。O02 不能据此推断已经丢失有效旧版。 |
| PKG-06.04 | 旧版本到新版本健康与回退条件成立后才回收，不能凭 UI 显示完成就删唯一可用版。 | stronger-than-spec，仅指保留安全条件 | 正常旧 release 没有自动 GC；激活只加新记录并切指针，旧记录和目录均保留。只删除本次 staging、下载归档与经完整新目标验证可替换的同 release 修复副本。生产中唯一 `deleteInstall` 调用是显式删除资源。健康晋级与可用回退链尚不完整，不能把此判定理解成整个更新生命周期已实现。 |

四条均是源码控制流结论，不是实际断电、冷启动与真机验收通过。

## 实际调用链

1. `HallRepository.enqueue:223–240` 验签清单并保存带唯一 game 所有权的任务；Room `Database.kt:11–14/40/43–55` 将用户意图与工作进度分开更新。
2. `TransferRunner.run:30–36` 取得整个工作寿命的内核 `TransferLease`；`perform:229–238` 完整归档摘要通过后进入 `operationLock`，要求运行器空闲，再调用安装。
3. `Installation.install:119–180` 创建日志、受控展开、文件同步、READY/索引/目录同步、备份兼容性检查，才发布 VERIFIED。
4. `Installation.finish:93–109` → `InstallCommit.recover:27–57` → `valid:55–56` → `StorageReconciliation.installationProblem(full=true):18–47`；已有同 release 目录同样须完整校验。
5. 目标目录 rename 与同步完成后，`Installation.activate:187–195` 才短事务写 Room。DB_ACTIVATED 之后只完成任务和清理，清理失败保留日志与警告。
6. `HallRepository.initialize:135–143`、`TransferRunner.run:34–36`、`MaintenanceWorker:16–25` 触发同一恢复链。运行器未结束时保护安装与存档。
7. `HallRepository.preflight:321–339` 检查 ready 安装、清单身份、内置模块和运行条件；`deleteResources:341–359` 与 `rollback:391–400` 独立受运行/任务/日志状态约束。

## 待独立反证的优化候选

| 编号 | 候选 | 确切证据与可达路径 | 影响及边界 |
| --- | --- | --- | --- |
| PKG06-O01 | 健康晋级与回退闭环缺失，保留空间没有界限 | `Database.kt:20` 默认 healthy=false；`Installation.kt:192` 不设 true；`292/297` 和 `StorageReconciliation.kt:54` 只保留或降级。全 android 生产源码搜索 `healthy` 没有晋级或 SQL healthy=1 写入，而 `HallRepository.kt:395` 回退必须 healthy。新 DB 安装 A → 玩过 A → 更新 B → 回退时，A 始终不能满足该条件。 | 已保留旧版本无法为新安装记录提供预期的回退能力；反复更新累计完整旧版。不能靠删掉健康检查解决。须定义真实可操作场景、阻断错误、存档兼容的持久证据，再补健康晋级与引用感知 GC。属于生命周期缺口，未证明保留安全规则被违反。 |
| PKG06-O02 | retry 旋转后只剩 `.previous` 的退出窗口未被恢复发现 | `Installation.kt:123` 先尝试完成旧日志；失败或未验证草稿走 `127–128` 将 task.json rename 为 task.previous 并同步，`137` 才写新 CREATED。若两者之间退出，`recover:198`、`hasPending:283` 只识别 `.json`；`214` 终态清理只计 `.json/.invalid`。生产 `.previous` 搜索只找到旋转和最终删除。 | 旧阶段/候选不会按该日志自动对账，可能重建候选或遗留空间；任务/归档仍可重试，旧 active 未由此删除。未证实半包激活或不可恢复丢失，先保留为恢复可见性优化。可让旋转全程保有可识别当前日志，或在 current 缺失时以完整身份/归属验证恢复 previous。 |
| PKG06-O03 | Android 恢复正例夹具缺少当前必需 release 身份 | `TransferPersistenceTest.seedCandidate:156–176` 中 `160–161` 的 manifest 无 release_id；索引有 release-1。`StorageReconciliation:28–29` 调 `IndexStore.checkFiles:79–80`，其 manifest.getString(release_id) 会抛异常，再被 installationProblem 作为无效目录处理。`179–187` 正例期望恢复成功，`190–195` 期望初始候选有效，与此不符。 | 测试文件存在不能当作成功覆盖。应补齐 fixture 的实际必需身份字段，保留生产校验强度，并先确认正控制。只做静态阅读，未执行 instrumentation，最终结论待反证。 |

## 搜索与已读范围

- 规范：`requirements.json:1503–1543`；`acceptance.json:275–287/682–696`；安装技术章；ADR 0008 全文与 ADR 0013 全文；本地记录 schema 的 InstallJournal/Android adapter 与 READY 示例。
- 完整读取生产文件：`Installation.kt:1–300`、`InstallCommit.kt:1–60`、`StorageReconciliation.kt:1–89`、`TransferRunner.kt:1–241`、`DurableDirectories.kt:1–39`、`TransferQueue.kt:1–38`、`MaintenanceWorker.kt:1–30`、`Database.kt:1–110`、`HallApplication.kt:1–22`。
- 定向读取：`HallRepository.kt:1–149/220–270/302–403`；`IndexStore.kt:75–84/118–138/183–200`。
- 只读测试来源：`TransferBoundaryTest.kt:74–152`、`RecoveryBoundaryTest.kt:1–138`、`TransferPersistenceTest.kt:137–214`。没有执行任何测试。
- 搜索覆盖实际调用者/被调用者及 `READY/EXTRACTED/VERIFIED/DB_ACTIVATED`、`activeRelease/gameRelease`、`cancel/abandon/reclaimDraft/reclaimFailed`、`healthy/putInstall/deleteInstall`、`.previous/previous_active_release_id`、版本目录和完整文件验证。未根据函数名或单个 helper 下结论。

## 验收边界

未执行当前候选 APK 的六阶段退出/重启矩阵或真实设备断电；未证明手机实际双游戏 G0、可听声音、长时游玩、存档重载、升级回退及真实部署。用户当前暂缓真机与实际部署的约束不变。报告不修改历史媒体、规范身份或验收状态，也不宣称全部 90 条需求已审查。
