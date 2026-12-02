# v0.10.0 完整开发批次 · OPT-92～109

[English](completion-v0.10.0-2026-12-03.md) · [中英使用/迁移手册](operations-v0.10.0-2026-12-03.md) · [ADR 0017](../engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md) · [执行记录](verification/completion-v0.10.0-2026-12-03.json)

本轮针对 [v0.9.1 复查](post-release-review-v0.9.1-2026-12-03.zh-CN.md)确认的 **18 项开发后续项**整批实现，目标为 Android **0.7.0/code 7** 与源码/桌面工具 **v0.10.0**。原产品目标保持：用户安装一个 App，在竖屏深色大厅查找支持的游戏，下载可信内容，在同 App 内启动独立横屏运行会话并安全返回。公开内容仍限原创 2048 与 Fifteen；内部 BotW 仍为私人材料和实验范围。并非任意 Switch 游戏下载器，也未自动获得商业游戏分发内容。

以下是实现映射，**不是 18 项真机验收通过记录**。先完成整批源码、契约、回归与文档，再集中验证（ADR 0001）；实际执行数字、commit、候选哈希及发行回验只写入链接中的执行记录，不用计划值代替。没有调用 Docker、WSL、虚拟机、模拟器、ADB 或实际部署。

| 编号 | 交付行为 | 主要源码 | 回归/进一步验证 |
| --- | --- | --- | --- |
| OPT-92 | S3 上传授权只写暂存，修订锁后复制 final，完整回读才封存；旧链接重放不改 final | `services/catalog/storage.py`、`app.py` | `test_completion_v0100.py` 实际 HTTP/事务+内存 S3；生产提供商、并发、>5 GiB 与迁移排空仍待验 |
| OPT-93 | 生成管线文件归属本机缓存；静止恢复时仅迁移识别且未索引旧缓存 | `gfx_vk_exec.c`、`LegacyPipelineCache.kt`、`StorageReconciliation.kt` | `LegacyCacheTest.kt` 实际文件移动、未知/签名保留、已有缓存和越界拒绝；驱动真机待验 |
| OPT-94 | 手柄拔出、焦点/暂停和物理/触屏切换重置旧按钮/轴/指针 | `front_android.c` | 原生构建及既有输入/布局主机检查；实际控制器/多设备测试待验 |
| OPT-95 | 统一暂停菜单进入竖屏 S17，受支持选项确认后回原会话；取消可恢复 | `GameActivity.kt`、`SessionController.kt`、`GameProcessService.kt`、`bootstrap.c`、原生模块 | Boolean 白名单、声明开关 JVM；IPC/主进程重连/音频/原会话真机待验 |
| OPT-96 | 任务卡、版本事实与通知共用阶段/操作；下载字节不冒充全流程完成 | `Presentation.kt`、`TransferScheduling.kt`、`HallApp.kt` | `CompletionV0100Test.kt` 阶段/通知投影；系统 UIDT/FGS 操作待验 |
| OPT-97 | 独立标识的完成/失败通知、代号去重与近期恢复，遵守 App/系统/渠道许可 | `TerminalNotices.kt`、`TransferRunner.kt`、`HallRepository.kt` | 主机编译、共同终态投影；通知关闭/死亡窗口/调度结束真机待验 |
| OPT-98 | 清理旧版本前预览范围与回退损失；确认复核引用与指纹，输出实际回执 | `ContentHealth.kt`、`OwnedCleanup.kt`、`HallApp.kt` | 既有清理指纹/不跟随链接用例、契约；完整版本/备份组合与部分失败真机待验 |
| OPT-99 | 反馈按服务/游戏/页面所有者/修订保存；离页保护、冻结编辑、旧回执不清新草稿 | `FeedbackOutbox.kt`、`HallApp.kt` | JVM 实际 outbox 的旧写入/回执/不同范围/幂等；加密与离页 UI 真机待验 |
| OPT-100 | 摘要失败与晚期空间不足按实际原因归类，不被外围阶段误算 | `Presentation.kt`、`TransferRunner.kt` | JVM 原因优先级及既有提交空间恢复用例；用户自愿统计边界不变 |
| OPT-101 | 搜索已累计分页使用惰性列表逐项构建，保留筛选/游标/错误路径 | `HallApp.kt` | 编译与既有目录查询回归；长列表内存/滚动真机待验 |
| OPT-102 | 声明输入与逐模式证据分开；明确子集和通过条件，不追认旧证据 | 域 schema、服务证据、管理模板、`HallApp.kt` | 服务合法/空/未声明/未通过组合、旧证据不提升；模式实际验证待验 |
| OPT-103 | 游戏库和详情共用已安装主动作：阻断恢复、组件更新、修复或继续 | `Presentation.kt`、`HallApp.kt` | JVM 主动作决策；仍保留启动时全部准入保护 |
| OPT-104 | 不支持的备份 schema 给出更新/重选路径；重选使用新选择器身份 | `SaveFormat.kt`、`SaveExchange.kt`、`HallApp.kt` | JVM 错误文案与 instrumentation 重选/旧回调/存档保留（仅编译） |
| OPT-105 | 异步能力探测完成后使旧兼容结果失效并重取；旧请求不覆盖新事实 | `HallRepository.kt`、`MainActivity.kt`、`HallApp.kt` | 既有兼容缓存身份用例、编译；实际异步探测刷新真机待验 |
| OPT-106 | 客户端拒绝空/重复/非法状态评估；全部不可见服务返回 404，不建空上下文 | `CompatibilityResponse.kt`、`app.py` | JVM 空/非法/部分结果、服务真实作用域 HTTP；不新增逐 ID 完备承诺 |
| OPT-107 | 性能开关只对声明且有消费者的运行组件显示 | 注册表 schema/生成器、运行设置页 | JVM 不支持字段被剔除、两候选实际注册表/ELF 验证；真实覆盖层待验 |
| OPT-108 | 独立记录实际本机缓存状态/字节与绑定身份；清理后失效 | Vulkan、适配器、bootstrap、会话、`CacheFacts` | 有界白名单 JVM、原生完整编译；缓存接受/坏缓存/清理真机待验 |
| OPT-109 | 搜索缓存说明包含来源、条目数和更新时间 | `HallApp.kt` | 编译、既有缓存/查询回归；恢复/离线展示真机待验 |

## 兼容与恢复边界

HTTP 扩展升至 **1.6.0**，合并 **59 操作 / 52 路径**；原操作编号不变。`input_modes_tested` 为可选字段；旧证据仅保留原已知范围。注册表新增可选的 `live_settings`、`performance_overlay`、`cache_observations`，缺省 false；原 ABI 1 的三个可选设置/观测导出不改变结构体或命令枚举。原版客户端/旧组件不因缺字段伪装支持新能力。

Room 4、服务投影 4、存档 schema 1 保持不变。新反馈草稿元数据仍在加密 outbox 内，旧草稿保留供手动确认；已提交请求保持原键/原附件，23 小时安全重试不延长。旧缓存仅在已验证索引后、无运行租约时按白名单识别迁移；未知文件不删除。清理和设置都不绕过存档所有权或实时运行锁。

S3 的新封存机制不能撤销升级前已签发的 final-key PUT。实际部署必须停发/排空旧授权并等其过期，复核旧对象，旧 pending 中止重传，再开放发布。生产权限、生命周期和提供商大对象复制需要额外验收。具体步骤见操作手册。

## 验收、媒体与公开发行

用户此前明确暂不做真机验收，部署位置后续提供。本轮源码与电脑验证不提升 G0、性能、商业游戏可玩性、手柄/音频、真实 S3/PostgreSQL/OIDC 或公网交付状态。75 项交付账本保持 2 accepted / 12 pending / 61 deferred；三份逐规则验收仍各 360 未验收。原先评审中已剔除的两项非强制建议不重新算成缺陷。

公开 README 的实拍/录屏/GIF 沿用各自 **2026-11-07** 的候选与 commit 身份；没有制造或重新标注为 Android 0.7.0 真机画面。候选编译与源码/桌面工具的正式发行分开；任何 APK 对外发布仍受原真机/内容准入门槛约束。新的完整执行结果、CI 和公开工件回验以机器记录为准。
