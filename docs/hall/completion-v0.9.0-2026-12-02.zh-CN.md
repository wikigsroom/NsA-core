# OPT-57–91 · 完整开发批次

2026-12-02。本批按 v0.8.0 系统复查的 **35 项**完整推进，覆盖 2 项 P1、27 项 P2、6 项 P3。原审查中 24 项需求／96 条细则具有深入源码检查，其余 66 项／264 条只有总览；本轮不将未核对内容说成全部验收。

当前源码面向 Android **0.6.0/code 6**，服务投影 **4**、接口扩展 **1.5.0（59 操作／52 路径）**；Room **4**、运行 ABI **1**保持。公开参考模块仍仅原创 MIT 2048 + Fifteen。商业游戏、密钥、玩家存档和私有 APK 不公开。

[ADR 0016](../engineering/decisions/0016-launch-maintenance-and-publishing-boundaries.md) · [Operations / 操作迁移](operations-v0.9.0-2026-12-02.md) · [Verification / 执行记录](verification/completion-v0.9.0-2026-12-02.json)

| ID | 实现内容 | 主要源码 | 验证边界 |
| --- | --- | --- | --- |
| OPT-57 | 阻断后新证据以服务注册修订判定 | [approvals.py](../../services/catalog/approvals.py) | HTTP + shared API/signer resolver |
| OPT-58 | 普通下架不能解除严重阻断；旧绕过记录继续阻断 | [app.py](../../services/catalog/app.py) | HTTP + signed policy |
| OPT-59 | 能力探测与原生装载离开大厅主线程 | [DeviceCapabilities.kt](../../android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt) | Android/native build; phone responsiveness deferred |
| OPT-60 | 保存探测状态、时间及 App/系统归属 | [DeviceCapabilities.kt](../../android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt) | Android build; hung-driver phone case deferred |
| OPT-61 | 任务处说明通知用途；读取系统与渠道真实状态 | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build; permission device cases deferred |
| OPT-62 | 全目录与本地名称/别名统一规范化，回填旧投影 | [db.py](../../services/catalog/db.py) | HTTP migration + compiled Android ICU test |
| OPT-63 | 本地库展示未完成任务及当前/目标版本 | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build; visual device check deferred |
| OPT-64 | 搜索错误就地重试；失效游标重开；交集空态 | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | HTTP existing cursor regressions + Android build |
| OPT-65 | 以请求体管理不透明身份，保留审核与修订保护 | [app.py](../../services/catalog/app.py) | HTTP opaque subject / CAS / self-change |
| OPT-66 | 启动选择前恢复回退事务并检查最终活动版 | [SessionController.kt](../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) | Existing recovery tests + Android build |
| OPT-67 | 同目标重入返回原任务并聚焦，不自动恢复暂停 | [HallRepository.kt](../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) | Compiled isolated Room regression |
| OPT-68 | 清理范围预览及实际删除/残留/未知量回执 | [OwnedCleanup.kt](../../android/app/src/main/java/org/nsa/hall/transfer/OwnedCleanup.kt) | JVM no-follow/measurement + compiled Room stale-plan regression |
| OPT-69 | 旧共享暂存/替换目录按其他日志引用保护 | [Installation.kt](../../android/app/src/main/java/org/nsa/hall/transfer/Installation.kt) | Android build; legacy fault case deferred |
| OPT-70 | 移动网络同意保留手动暂停意图 | [Database.kt](../../android/app/src/main/java/org/nsa/hall/data/Database.kt) | Compiled isolated Room regression |
| OPT-71 | 安装提交分阶段复核剩余空间并保留候选 | [InstallCommit.kt](../../android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt) | JVM pre/post-publication admission failure and resume |
| OPT-72 | 快速启动也校验注册表声明的关键数据摘要 | [StorageReconciliation.kt](../../android/app/src/main/java/org/nsa/hall/transfer/StorageReconciliation.kt) | Contracts/native/Android builds; corruption phone case deferred |
| OPT-73 | 完整性失败持久标记需要修复 | [HallRepository.kt](../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) | Android build + compiled storage reconciliation regression |
| OPT-74 | 真实阶段、运行窗口接管、阶段超时与取消帮助 | [SessionController.kt](../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) | Native/Android builds; stage/orientation device acceptance deferred |
| OPT-75 | 按 pointer ID 保持手势所有权 | [touch_owner.h](../../android/native-games/touch_owner.h) | Actual C helper event-sequence regression |
| OPT-76 | 窗口变化重算命中几何并应用实际安全区 | [game.c](../../android/native-games/2048/game.c) | Native builds/geometry regression; conditional device check deferred |
| OPT-77 | 旧布局编辑器保存失败保留草稿并提示 | [front_android.c](../../nxnative/dm/android/front_android.c) | Native compile; injected device IO failure deferred |
| OPT-78 | 删除/清理前显示大小、范围、保存时间与保留选择 | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build + compiled stale-plan regression |
| OPT-79 | 删资源保留档后重装仍检查来源与兼容组 | [SaveManager.kt](../../android/app/src/main/java/org/nsa/hall/transfer/SaveManager.kt) | Compiled isolated retained-save regression |
| OPT-80 | 封面/截图受控对象及真实格式/像素/字节预算 | [media.py](../../services/catalog/media.py) | HTTP delivery + invalid raster/budget regressions |
| OPT-81 | 限制说明或明确暂无限制后才审核，变化使审批失效 | [approvals.py](../../services/catalog/approvals.py) | HTTP approval and shared resolver regression |
| OPT-82 | 持久保留同一反馈正文/诊断引用/幂等键重试 | [FeedbackOutbox.kt](../../android/app/src/main/java/org/nsa/hall/data/FeedbackOutbox.kt) | HTTP receipt/Unicode regression + Android build |
| OPT-83 | 描述按 Unicode 码点计数并就地显示字段错误 | [UserText.kt](../../android/app/src/main/java/org/nsa/hall/data/UserText.kt) | JVM surrogate/code-point boundaries + HTTP limits |
| OPT-84 | 修正存档恢复正例夹具，不放宽索引消费校验 | [SaveRecoveryTest.kt](../../android/app/src/androidTest/java/org/nsa/hall/SaveRecoveryTest.kt) | Instrumentation compiled only, execution deferred |
| OPT-85 | 数据库恢复失败仍可只读诊断与导出保全副本 | [RecoveryAccess.kt](../../android/app/src/main/java/org/nsa/hall/transfer/RecoveryAccess.kt) | Android build; persistent migration fault device case deferred |
| OPT-86 | 筛选标签按定稿换行 | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build; font/width device screenshots deferred |
| OPT-87 | 回退仅缓存轻量备份预览，确认保留完整校验 | [ContentRollback.kt](../../android/app/src/main/java/org/nsa/hall/transfer/ContentRollback.kt) | Android build; large-backup device timing deferred |
| OPT-88 | 原生直接触控游戏隐藏无效屏幕手柄设置 | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Registry contract + Android build |
| OPT-89 | 暂停等待事件唤醒，音频由控制线程关闭/恢复 | [game.c](../../android/native-games/fifteen/game.c) | Native compile; no power/performance measurement claimed |
| OPT-90 | 共用不跟随链接的应用自有目录删除 | [DurableDirectories.kt](../../android/app/src/main/java/org/nsa/hall/transfer/DurableDirectories.kt) | JVM link rejection; OS-specific execution scope recorded |
| OPT-91 | 健康探针只记录安全失败阶段 | [operations_health.py](../../services/catalog/operations_health.py) | DNS/TLS/timeout redaction regressions |

## 验证与交付边界

源代码、契约、回归定义和本说明先完整落地，再执行集中检查；实际结果及发生的修正写入执行记录，不提前标记通过。编译仪器测试不等于在手机执行。

手机及实际部署按用户指示暂缓；不调用 USB、模拟器、Docker、WSL 或虚拟机。原 75 项交付账本和三份 360 条候选验收记录保持原字节与状态。新候选的 G0、声音、输入、保存/重读、横竖屏、故障、性能和上线仍需精确工件证据。旧实拍截图/GIF/MP4维持 2026-11-07 的包身份，不替代本次候选素材。


实际集中结果 / Consolidated host results: **186 service; 55 JVM (0 skipped); 149 core (5 local POSIX skips); 8 contract groups; lint 0 errors/29 warnings; instrumentation compiled only.** 原始日志和两项初次修正均留存。Ledger hashes unchanged; no phone/deployment acceptance. Exact-source native/APK build and remote workflow results are recorded separately as completed.


Final layout boundary: cancellation after an uncertain rename now restores/syncs the committed layout; a failed restoration retains the draft and reports failure. Six native sources and the actual geometry regression passed again. 保存替换结果不确定时，取消须先恢复并确认原布局；恢复失败继续保留草稿。私有候选将按这次修正后的提交重新构建，不沿用初次候选身份。


Both current private 0.6.0-candidate/code 6 APKs compiled and verified at source `89ea2afb`: originals 70926530 bytes (`7c8eda5be0c6…`), with experimental BotW 78396901 bytes (`5641d7ec5a3b…`). All 145 legacy native sources rebuilt, zero cached/failed. Exact identities/paths are in the execution record; neither APK was uploaded or run on a phone. 初次 `50b6f26` 候选已被本次布局取消边界修正后的候选取代；源码/桌面工具标签与 Android 编译提交分别记录。
