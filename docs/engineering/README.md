# NsA · 技术开发约束基线 v2.0

2026-12-03 实施约束：[ADR 0017](decisions/0017-staged-uploads-and-paused-runtime-settings.md) 补齐 OPT-92～109：S17 竖屏运行中设置与原会话返回、任务/通知真实阶段、旧版本清理确认、反馈草稿修订、逐输入模式证据、能力探测重评与独立本机缓存观测。沿用 Obsidian 定稿、32 页及所有需求/规则编号。Android 0.7.0/code 7，HTTP 扩展 1.6.0（59 操作/52 路径），Room 4 / 投影 4 / ABI 1 不变。源码和主机检查不提升暂缓的真机/部署验收。

2026-12-02 本批实施：[ADR 0016](decisions/0016-launch-maintenance-and-publishing-boundaries.md)、[OPT-57～91 全部 35 项](../hall/completion-v0.9.0-2026-12-02.zh-CN.md)、[中英操作/迁移](../hall/operations-v0.9.0-2026-12-02.md)。Android 0.6.0/code 6，Room 4，服务投影 4，接口扩展 1.5.0（59 操作/52 路径），ABI 1。源码与集中电脑检查不提升用户暂缓的真机、G0、性能或实际部署验收。下方记录保留各自历史范围。
2026-12-02 最新实施约束：[ADR 0015](../engineering/decisions/0015-recovery-approval-and-evidence-consistency.md)、[OPT-32～56 完整补全](../hall/completion-v0.8.0-2026-12-02.zh-CN.md)、[操作迁移手册](../hall/operations-v0.8.0-2026-12-02.md)。Android 0.5.0 / code 5、Room 4、服务投影 3、扩展 1.4.0。以下旧轮次保留原身份；代码与电脑检查不提升用户暂缓的真机/部署验收。

2026-12-02 补全批次优先约束：[ADR 0014](decisions/0014-health-admission-signing-and-operations.md)、[OPT-14～31 实施说明](../hall/completion-round-2026-12-02.zh-CN.md)、[操作手册](../hall/completion-operations-2026-12-02.md)。当前 Android 0.4.0 / code 4、Room 4、投影 schema 3、接口扩展 1.3.0；旧轮次文字保留其历史范围，不提升验收状态。


[2026-12-02 当前实施约束：双原创公开范围、按工件验收、流式索引/哈希、存档归属、Room 4 与投影 schema 2；不变更原需求编号，不提升验收](decisions/0013-scoped-public-delivery-and-bounded-io.md).

[v0.6.1 后续系统复查](../hall/post-release-review-2026-12-02.zh-CN.md)追查 9 项需求／36 条规则，列出 OPT-14～31 和独立反证；本次仅文档与人工数据探针，不改程序或验收状态。

2026-12-01 开发约束补充：[ADR 0012](decisions/0012-android-distribution-and-complete-development.md)、[完整实现说明](../hall/development-round-2026-12-01.zh-CN.md)和[验收账本](../hall/delivery-ledger.md)。新包真机与实际部署按用户指示暂缓。

大厅被系统回收后的无主会话处理见 [ADR 0010](decisions/0010-stopped-session-reconciliation.md) 与[完整修正批次](../hall/session-recovery-round-2026-11-07.md)：拿到实际内核排他锁后才关闭遗留会话；仍有占用或无法确认时继续保护。Android `5c1bff0` / APK `3bd6c8…3451d` 已通过集中构建、26 项 JVM 与 22 项真机仪器测试，含九项新增 Room/内核锁用例。实拍中自然低内存回收后直接启动并重读成功；受控存活游戏重连和完整 G0 仍未验收。

公开源码、桌面工具和双语实拍文档发行边界见 [ADR 0011](decisions/0011-public-source-and-authoring-release.md) 与 [v0.4.0 说明](../releases/v0.4.0.md)。GitHub 正式版本不等于生产服务或公开签名 APK 已上线。

原生编译依赖与产物身份新增 [ADR 0009](decisions/0009-compiled-slot-identity-and-unicode-builds.md)：中文路径按 UTF-8 读取依赖，缺失依赖强制重建；收集运行库和打包后均核对实际 ELF 的编译身份与 SONAME。[构建修正轮次](../hall/native-build-round-2026-11-07.md)已完成集中电脑检查及新候选限定真机实测；低内存回收后的会话恢复、完整 G0 与正式可玩性仍待修正和验收。

下载、队列与安装的后续实现约束、Room 1→2 迁移及 Android 私有日志适配见 [ADR 0008](decisions/0008-transfer-ownership-and-install-recovery.md) 与[修正轮次](../hall/transfer-round-2026-11-07.md)。历史审查报告的源码身份和原始结论保持不变。

2026-11-06 · 对应已选 **D · 曜黑极简**、默认竖屏大厅。本文档包固定下一步开发的行为、契约、架构和验收；它不表示统一 Android App、在线服务或多游戏运行已经完成。

基线描述保留制定时点；后续实现与测试以[实施手册](../hall/README.zh-CN.md)、[验证记录](../hall/implementation-status.md)、[代码对照](../hall/requirement-coverage.md)和[实施决策](decisions/0005-client-guardrails-and-cache.md)为准。基线未验收状态不会由新增代码自动提升。

[后续下载与安装核对](../hall/transfer-install-review-2026-11-07.md)固定 `189169f` 的范围续传、队列与安装恢复检查，补充下一整批代码、迁移及故障验证约束。该文档轮次不改程序，也不表示新增修正已实现；规范和机器验收编号保持不变。

[定向源码核对](../hall/source-review.md)记录 APP-05、APP-08、SAVE-04 的开放问题、独立反证及下一整批修正/验证约束。该报告没有修改规范编号、降低 P0 要求或提升验收状态；已安装与通常路径存在不等于异常边界已可靠实现。

后续[修正轮次](../hall/recovery-round-2026-11-07.md)与 [ADR 0007](decisions/0007-policy-runtime-save-recovery.md)已补充策略序列、初始化对账、进程归属及可恢复存档交换的具体实现约束。新候选的集中电脑检查、本地服务更新与内容发布单独记录，真机及正式发布仍待验收；历史报告和机器验收状态不改写。

先读 [产品主需求](../product/游戏大厅二次开发需求说明书.md)、[90 项需求的 360 条实施规则](../product/产品需求细则.md) 和 [32 页交互规格](../product/页面与交互验收规格.md)，再按本目录约束实现。视觉依据 [设计定稿](../design/obsidian-portrait/README.md)，工作拆分与真实验收依据 [开发计划](../product/开发计划与验收矩阵.md)。离线通读可打开 [完整手册](../product/产品与技术开发基线.html)。

| 章节 | 解决的问题 |
| --- | --- |
| [01 总体架构与选型](01-architecture.md) | 现有仓库边界、统一 APK、多模块、独立游戏进程、工程结构和版本锁 |
| [02 Android 客户端](02-android-client.md) | 32 页、事实来源、动作解析、导航/方向、权限、无障碍 |
| [03 原生运行接入](03-runtime-integration.md) | bootstrap ABI、模块注册、会话 IPC、Surface/输入、正常/异常退出 |
| [04 传输安装与存档](04-transfer-install-save.md) | Range/续签、检查点、空间、安全解包、激活/回退、存档交换 |
| [05 数据与状态](05-data-state.md) | Room/PostgreSQL、身份/字节、独立状态机、约束、幂等、迁移与对账 |
| [06 服务与 API](06-services-api.md) | 公开/管理接口、游客与内测、OIDC/RBAC、发布审核、反馈诊断 |
| [07 制作发行与运行保障](07-build-release-operations.md) | 构建溯源、签名、对象交付、更新、渠道、系统适配、容量与恢复 |
| [08 质量与治理](08-quality-governance.md) | 故障矩阵、可玩性测量、门槛、PR/变更、证据与开发约束 |
| [机器契约说明](contracts/README.md) | OpenAPI、JSON Schema、状态、错误、C ABI 和可验证示例 |

## 执行规则

1. 用户指示与适用 AGENTS 优先；新增内容与缓存在 `E:\dev\sandbox\游戏移植`，不调用 Docker/WSL/VM/模拟器；浏览器操作结束关闭不用的 tab。
2. 保留原有 90 需求、24 工作项、58 验收编号，细则用 `.01` 等扩展；补充交互 INT 与契约案例 CON 不冒充新一级页面或已测结果。
3. 产品/页面定义行为，机器契约固定线上/本地格式和状态，技术章固定实现约束，设计源固定视觉。冲突需同步修订，不选一个旧稿绕过另一规范。
4. [工程默认参数](../product/data/defaults.json) 可直接作为当前研发默认，变更走 ADR/CR；DEC-01～09 的商业/发行事项在对应阶段前确定，不能伪造已批准。
5. G0 先验证同 APK 两款真实游戏、独立进程和存读档。工程方向为 Kotlin/Compose + Room、预置运行模块、签名版本内容、FastAPI/PostgreSQL/私有对象存储；当前没有完成这些新增模块。
6. 测试示例不是游戏包；文档校验不是实机验收。可玩状态与当前低帧率 BotW 实验分开。先处理真实依赖与失败，再记录证据。

## 版本与校验

文档基线 v2.0；HTTP `/v1`/OpenAPI 3.1.1；数据/manifest/save/registry schema v1；原生 bootstrap ABI v1。这些版本互不替代，破坏性修改须评估消费者、数据迁移和兼容窗口。精确工具链版本在 G0 首次可重现构建时锁定，缺锁不放行。

执行方式见 [契约说明](contracts/README.md)。[校验器](verify_baseline.py) 只读源文件，报告可输出到任务根；[本次校验记录](data/baseline-review.json) 仅说明文档契约的静态检查结果。所有实际 App/服务/游戏案例仍待实现及执行。
