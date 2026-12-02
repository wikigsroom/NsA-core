# NsA · 技术开发约束基线 v2.0

[产品基线](../product/README.md) · [文档总索引](../README.zh-CN.md) · [当前中英操作与迁移](../hall/operations-v0.10.0-2026-12-03.md)

当前实现约束为源码/桌面 **v0.10.0**、Android **0.7.0/code 7**、Room **4**、服务投影 **4**、HTTP 扩展 **1.6.0（59 操作/52 路径）**、运行 ABI **1**。原 90 需求/360 细则、24 工作项及 32 页身份保持不变。[ADR 0017](decisions/0017-staged-uploads-and-paused-runtime-settings.md)固定 S3 暂存封存、暂停设置原会话返回、输入复位、反馈草稿修订、旧版本清理确认及本机缓存观测等 18 项补全约束。

[准确执行记录](../hall/verification/completion-v0.10.0-2026-12-03.json)登记主机检查、两个私有候选和成功 CI；[发行回验](../hall/verification/release-v0.10.0.json)登记正式源码/工具工件。用户暂缓真机/G0/性能/新媒体及生产部署，不能提升验收状态。历史执行与媒体保留各自源码/APK 身份。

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
5. 按 [ADR 0001](decisions/0001-integrated-development-round.md) 完成整批实现/回归/契约/文档后集中验证。G0 仍须证明同 APK 两款真实游戏、独立进程与存读档，才能提升对应验收。Kotlin/Compose + Room、预置运行组件、签名内容和 FastAPI/PostgreSQL/私有存储已有实现，具体源码与真实检查见执行记录。
6. 测试示例不是游戏包；文档校验不是实机验收。可玩状态与当前低帧率 BotW 实验分开。先处理真实依赖与失败，再记录证据。

## 版本与校验

文档基线 v2.0；HTTP `/v1`/OpenAPI 3.1.1；数据/manifest/save/registry schema v1；原生 bootstrap ABI v1。这些版本互不替代，破坏性修改须评估消费者、数据迁移和兼容窗口。精确工具链按 ADR 0001、Android 配置及依赖锁固定；缺锁不放行，不能用旧锁或旧构建冒充新候选。

执行方式见 [契约说明](contracts/README.md)。[校验器](verify_baseline.py) 只读源文件，报告可输出到任务根；[本次校验记录](data/baseline-review.json) 仅说明文档契约的静态检查结果。当前源码、服务/主机回归、候选与 CI 见[完整执行记录](../hall/verification/completion-v0.10.0-2026-12-03.json)；实际新候选真机与部署仍暂缓，不能用静态校验替代。

## 相关既有决定

| 主题 | 继续适用的约束 |
| --- | --- |
| 完整批次与工具链 | [ADR 0001](decisions/0001-integrated-development-round.md) |
| 策略/存档/进程租约与停止对账 | [ADR 0007](decisions/0007-policy-runtime-save-recovery.md)、[ADR 0010](decisions/0010-stopped-session-reconciliation.md) |
| 真实 ELF 身份与中文路径编译 | [ADR 0009](decisions/0009-compiled-slot-identity-and-unicode-builds.md) |
| 正式源码/工具与双原创公开边界 | [ADR 0011](decisions/0011-public-source-and-authoring-release.md)、[ADR 0013](decisions/0013-scoped-public-delivery-and-bounded-io.md) |
| 健康/签名/精确审核与恢复 | [ADR 0014](decisions/0014-health-admission-signing-and-operations.md)、[ADR 0015](decisions/0015-recovery-approval-and-evidence-consistency.md) |
| 启动、维护、受控图片与发布 | [ADR 0016](decisions/0016-launch-maintenance-and-publishing-boundaries.md) |
| 本轮 18 项补全 | [ADR 0017](decisions/0017-staged-uploads-and-paused-runtime-settings.md) |
