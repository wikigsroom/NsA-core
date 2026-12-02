# NsA 完整文档索引

正式源码与桌面配套工具 **[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)** 已发布，tag `858c7aa`。Windows/macOS/Linux 发行检查及 Android 源码工作流全部通过；四份公开工件已独立下载回验，哈希、CRC、精确 VERSION、依赖/SBOM 及每包 **752 份标签文档/媒体**一致。见[发行回验](hall/verification/release-v0.10.0.json)、[18 项完整实施](hall/completion-v0.10.0-2026-12-03.zh-CN.md)。Android 0.7.0/code 7 两份候选仍为私有，源码身份 `912ae84`；真机与部署继续按用户要求暂缓。

当前开发批次已补齐 **OPT-92～109 共 18 项源码工作**，目标 Android **0.7.0/code 7**、HTTP 扩展 **1.6.0**。包括暂存上传封存、暂停设置原会话返回、输入切换复位、真实缓存状态、终态通知、旧版本清理预览及反馈草稿修订保护。见[完整实施](hall/completion-v0.10.0-2026-12-03.zh-CN.md)、[中英使用与迁移](hall/operations-v0.10.0-2026-12-03.md)、[实际执行与候选身份](hall/verification/completion-v0.10.0-2026-12-03.json)。本批电脑检查通过：**服务 202、JVM 68、核心 149 项（5 项本机 POSIX 跳过由必需 Linux CI 执行）、契约 8 组、原生语法 9 个入口**；lint 0 错误/29 警告，instrumentation 仅编译。两份私有 Android 0.7.0/code 7 候选已从 `912ae84` 全新编译并完成 APK/实际 ELF 可选导出校验，内部 BotW 共享原生层 145 个源文件全部重编译。源码/桌面工具由 Windows/macOS/Linux 发行工作流及上传字节回验后发布。真机验收和部署继续按用户要求暂缓，下方旧版本及媒体记录保留历史范围。

上一正式源码/桌面配套工具版 **v0.9.1** 已发布并完成四工件回验；每份压缩包的 668 份标签文档/媒体一致。[Release](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1) · [Read-back / 回验](hall/verification/release-v0.9.1.json) · [RLS migration / 权限迁移](hall/operations-v0.9.1-2026-12-03.md). Android 0.6.0/code 6 candidates retain source 89ea2af; phone/deployment acceptance remains deferred.

最新系统复查：[中文](hall/post-release-review-v0.9.1-2026-12-03.zh-CN.md) · [English](hall/post-release-review-v0.9.1-2026-12-03.md) · [Records](hall/reviews/2026-12-03-post-v0.9.1/README.md).

当前源码已补齐 OPT-57～91 的 35 项开发。Android 0.6.0/code 6；投影 4、HTTP 扩展 1.5.0、Room 4、ABI 1。[Implementation / 实施对照](hall/completion-v0.9.0-2026-12-02.zh-CN.md) · [Operations / 中英操作](hall/operations-v0.9.0-2026-12-02.md) · [Verification / 实际记录](hall/verification/completion-v0.9.0-2026-12-02.json). Phone/deployment acceptance remains user-deferred; older release and media identities below remain historical.

前一版源码：[OPT-32～56 全部 25 项实施](hall/completion-v0.8.0-2026-12-02.zh-CN.md)、[中英操作手册](hall/operations-v0.8.0-2026-12-02.md)、[0.8.0 说明](releases/v0.8.0.md)、[准确执行记录](hall/verification/completion-v0.8.0-2026-12-02.json)。Android 0.5.0 / code 5；下列旧轮次保留原身份，真机与部署继续暂缓。

前一批实现：[OPT-14～31 补全开发批次](hall/completion-round-2026-12-02.zh-CN.md)、[中英运维／采集手册](hall/completion-operations-2026-12-02.md)、[0.7.0 版本说明](releases/v0.7.0.md)。真机与部署验收继续按用户安排暂缓。

历史实施与执行：[OPT-01～13 批次](hall/optimization-round-2026-12-02.zh-CN.md)、[12-01 执行记录](hall/development-round-2026-12-01.zh-CN.md)保留原身份。实际验收状态见[交付账本](hall/delivery-ledger.md)。

历史复查：[v0.7.0 后续系统复查](hall/post-release-review-v0.7.0-2026-12-02.zh-CN.md)，覆盖 13 项／52 条，后续工作从 OPT-32 续接，附独立反证。其余 77 项／308 条未在该快照完成同等深度复查。[上一轮复查](hall/post-release-review-2026-12-02.zh-CN.md)与[原始优化复查](hall/optimization-review-2026-12-02.zh-CN.md)保留旧范围；当前候选仍待验收。

[English](README.md) · [项目首页](../README.zh-CN.md) · [版本说明](releases/v0.8.0.md)

本体系围绕统一 Android 游戏大厅和原生内容制作流程，分别提供玩家操作、开发、部署、设计及实际验证入口。

| 读者 | 首先阅读 | 继续参考 |
|---|---|---|
| 玩家或体验评审 | [玩家手册](hall/README.zh-CN.md) | [页面与实机游戏](media/README.md)、[已知限制](hall/implementation-status.md) |
| Android/原生开发 | [开发手册](development.zh-CN.md) | [运行接入约束](engineering/03-runtime-integration.md)、[总体架构](engineering/01-architecture.md) |
| 服务开发 | [开发手册](development.zh-CN.md) | [机器契约](engineering/contracts/README.md)、[服务方案](engineering/06-services-api.md) |
| 运营与发行维护 | [部署手册](deployment.zh-CN.md) | [v0.8.0 说明](releases/v0.8.0.md)、[发布流程](releases/README.md) |
| 产品与设计 | [产品基线](product/README.md) | [360 条需求细则](product/产品需求细则.md)、[完整设计定稿](design/obsidian-portrait/README.md) |
| 测试 | [真机验证流程](hall/device-validation.md) | [需求对照](hall/requirement-coverage.md)、[当前电脑端验证](hall/verification/development-2026-12-01.json)、[历史真机记录](hall/session-recovery-round-2026-11-07.md) |
| 单游戏移植制作者 | [桌面工具安装](../packaging/INSTALL.md) | [原引擎架构](ARCHITECTURE.md)、[制作工具开发](DEVELOPMENT_GUIDE.md) |

中英操作文档对应同一实现。产品、设计与技术规范目前主要为中文。面向读者的日期与执行记录使用 Asia/Taipei；明确标记 UTC 的 JSON 时间继续保留 UTC。

源码反映实际实现；规范定义需要达到的行为；执行记录说明真正测过的范围。设计图、源码对照、游戏首帧或软件版本发布，均不能直接作为完整游戏验收。

## 文档分组

- `hall/`：玩家行为、空间实测、验收步骤与保留原身份的历史记录。
- `development*.md`：Windows 原生开发准备、准确命令、源码结构与扩展规则。
- `deployment*.md`：生产配置、内容与签名流程、服务部署和维护责任。
- `media/`：经过检查的真机与后台网页实拍，每份附来源。
- `releases/`：中英版本说明与自动发布规则。
- `product/`：稳定需求编号、细则、验收案例和离线手册。
- `engineering/`：开发约束、Schema、OpenAPI、状态机与 ADR。
- `design/obsidian-portrait/`：定稿暗色竖屏设计与原型，明确归为设计材料。

[English 项目 README](../README.md) · [中文项目说明](../README.zh-CN.md)


[v0.8.0 formal publication / 正式发行](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) · [Independent public read-back / 独立公开回验](hall/verification/release-v0.8.0.json). All platform workflows passed; actual Android phone/deployment gates remain deferred.
