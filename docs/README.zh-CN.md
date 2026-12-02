# NsA 完整文档索引

[English](README.md) · [项目首页](../README.zh-CN.md) · [当前发行](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)

NsA 提供竖屏 Android 大厅、预先准备的内容和隔离的原生游戏运行。当前实现按下表阅读；历史版本、复查与实测保留其原有身份，集中列在后方历史索引。

## 当前实现与证据

| 主题 | 准确入口 |
| --- | --- |
| 源码/桌面工具 v0.10.0，标签 `858c7aa` | [双语版本说明](releases/v0.10.0.md) · [四工件公开回验](hall/verification/release-v0.10.0.json) |
| OPT-92～109 全部 18 项源码补全 | [中文逐项说明](hall/completion-v0.10.0-2026-12-03.zh-CN.md) · [English map](hall/completion-v0.10.0-2026-12-03.md) |
| Android 0.7.0/code 7 私有候选，源码 `912ae84` | [准确候选、电脑检查与成功 CI](hall/verification/completion-v0.10.0-2026-12-03.json) |
| 玩家变更与运营迁移 | [当前中英操作手册](hall/operations-v0.10.0-2026-12-03.md) · [ADR 0017](engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md) |
| 产品验收 | [75 项交付账本](hall/delivery-ledger.md) · [需求代码对照](hall/requirement-coverage.md) · [实际实施证据](hall/implementation-status.md) |
| 实机素材 | [截图/GIF/MP4 与逐份来源](media/README.md)，保留 2026-11-07 的历史身份 |
| Git 与 README 一致性 | [2026-12-03 文档/同步核对](hall/verification/git-readme-sync-2026-12-03.json) |

已记录电脑检查：**服务 202、JVM 68、核心 149 项**（本机跳过的 5 项 POSIX 用例由必需 Linux CI 执行）、契约 8 组、原生语法 9 入口；lint 0 错误/29 警告。仪器测试仅编译；两份私有候选已全新构建并校验，145 个 legacy 原生源文件全部重编译。源码/工具发行与公开回验完成。真机/G0/性能/新媒体及实际生产部署继续按用户要求暂缓，实现记录不提升验收账本。

## 按角色阅读

| 读者 | 首先阅读 | 后续入口 |
| --- | --- | --- |
| 玩家 / 评审 | [玩家手册](hall/README.zh-CN.md) | [媒体](media/README.md)、[限制与证据](hall/implementation-status.md)、[空间](hall/storage.md) |
| Android / 原生开发 | [开发手册](development.zh-CN.md) | [客户端](engineering/02-android-client.md)、[运行 ABI/IPC](engineering/03-runtime-integration.md)、[下载/安装/存档](engineering/04-transfer-install-save.md) |
| 服务开发 | [开发手册](development.zh-CN.md) | [服务架构](engineering/06-services-api.md)、[可执行契约](engineering/contracts/README.md)、[当前迁移](hall/operations-v0.10.0-2026-12-03.md) |
| 运营 / 发行维护 | [部署手册](deployment.zh-CN.md) | [发行流程与历史](releases/README.md)、[v0.10.0 说明](releases/v0.10.0.md)、[signer 权限迁移](hall/operations-v0.9.1-2026-12-03.md) |
| 产品 / 设计 | [产品基线](product/README.md) | [90 项需求 / 360 条规则](product/产品需求细则.md)、[交互验收](product/页面与交互验收规格.md)、[Obsidian 定稿](design/obsidian-portrait/README.md) |
| 测试 | [真机操作规程](hall/device-validation.md) | [当前主机/候选记录](hall/verification/completion-v0.10.0-2026-12-03.json)、[交付账本](hall/delivery-ledger.md)、[历史真机结果](hall/session-recovery-round-2026-11-07.md) |
| 单游戏制作 | [桌面安装](../packaging/INSTALL.zh-CN.md) | [原引擎架构](ARCHITECTURE.md)、[porter 开发](DEVELOPMENT_GUIDE.md) |

中英操作手册对应同一实现，产品/设计/技术规范目前以中文为主。面向读者的日期使用 Asia/Taipei，明确标注 UTC 的 JSON 时间继续保留 UTC。当前 App 界面为简体中文。

## 文档分组

| 位置 | 内容 |
| --- | --- |
| `hall/` | 玩家操作、实施对照、空间、验收流程及绑定源码的执行/复查记录 |
| `development*.md` | Windows 原生准备、构建/内容命令、检查及游戏接入 |
| `deployment*.md` | 生产提供商、授权、隔离签名、内容交付与运营 |
| `media/` | 经过检查的手机实拍与单独标记的后台网页截图，每份保留来源 |
| `releases/` | 版本说明、不可变公开回验记录与自动发行流程 |
| `product/` | 稳定需求、逐项细则、验收案例及生成的离线手册 |
| `engineering/` | 架构、机器契约、状态/恢复约束及已接受 ADR |
| `design/obsidian-portrait/` | 已选深色竖屏设计、页面、组件与原型，设计素材不作为运行证据 |

## 历史版本与复查

| 快照 | 保留记录 |
| --- | --- |
| v0.9.1 signer 声明读取权限修正 | [说明](releases/v0.9.1.md) · [执行](hall/verification/completion-v0.9.1-2026-12-03.json) |
| v0.9.0 / Android 0.6.0，OPT-57～91 | [实施](hall/completion-v0.9.0-2026-12-02.zh-CN.md) · [执行](hall/verification/completion-v0.9.0-2026-12-02.json) |
| v0.8.0 / Android 0.5.0，OPT-32～56 | [实施](hall/completion-v0.8.0-2026-12-02.zh-CN.md) · [执行](hall/verification/completion-v0.8.0-2026-12-02.json) |
| 更早版本 | [完整发行索引](releases/README.md) |
| OPT-92～109 所依据的复查 | [v0.9.1 后续源码复查](hall/post-release-review-v0.9.1-2026-12-03.zh-CN.md)，其 18 项后续工作已落实到本轮实施对照 |
| 2026-11-07 手机快照 | [恢复轮次](hall/session-recovery-round-2026-11-07.md) · [媒体身份](media/README.md) |

源码说明实际实现，规范定义目标，执行记录说明真正测过的范围。设计、首帧或源码/工具正式发行不代表持续游戏体验或生产部署已验收。
