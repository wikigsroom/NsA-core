# NsA Core

[English](README.md) · [完整文档](docs/README.zh-CN.md) · [玩家手册](docs/hall/README.zh-CN.md) · [v0.10.0 说明](docs/releases/v0.10.0.md) · [发行页面](https://github.com/wikigsroom/NsA-core/releases)

**一个 Android App：找到支持的游戏，下载资源，然后在本机游玩。** NsA 在 nx2android/nxnative 原生运行基础上构建游戏大厅、可信内容交付、安装、存档和运营服务。界面采用定稿的 **Obsidian · 曜黑极简**：大厅默认暗色竖屏，只有实际游戏窗口进入横屏，返回后恢复竖屏。

## 当前版本与下载

| 组成 | 当前身份 | 交付状态 |
| --- | --- | --- |
| 源码与桌面制作工具 | **[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)**，标签提交 `858c7aa` | 已正式公开，四份工件完成独立下载回验 |
| Android 大厅候选 | **0.7.0 / code 7**，源码 `912ae84` | 两份私有构建：双原创，以及双原创加内部 BotW |
| 技术契约 | HTTP 扩展 **1.6.0**，59 操作 / 52 路径；Room 4、投影 4、运行 ABI 1 | [契约说明](docs/engineering/contracts/README.md)与 [ADR 0017](docs/engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md) |
| 面向普通玩家的服务 | 尚未交付公开 APK 或公共目录 | 真机验收、实际部署按用户要求暂缓 |

以下下载提供**桌面制作工具**，不是 Android 安装包：

| 平台 / 工件 | 下载 |
| --- | --- |
| Windows x64 | [nx2android-v0.10.0-windows-x64.zip](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/nx2android-v0.10.0-windows-x64.zip) |
| macOS 15 / Intel x64 | [nx2android-v0.10.0-macos-x64.zip](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/nx2android-v0.10.0-macos-x64.zip) |
| SHA-256 校验清单 | [SHA256SUMS.txt](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/SHA256SUMS.txt) |
| 发行身份清单 | [release-manifest.json](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/release-manifest.json) |

[桌面安装说明](packaging/INSTALL.zh-CN.md)介绍校验与启动。Windows/macOS/Linux 发行检查及 Android 源码工作流已通过；[公开回验记录](docs/hall/verification/release-v0.10.0.json)核对哈希、CRC、精确 VERSION、依赖/SBOM，以及每个平台压缩包中的 **752 份标签文档与媒体**。压缩包保留发行标签时的文档，`main` 另包含后续文档修订。

## 实机截图与游玩

下列素材是 **2026-11-07 的真实手机历史证据**，不是 Android 0.7.0 的截图。每份素材保留各自 APK/源码身份；游玩片段来自恢复候选 APK `3bd6c8…3451d`，设备为 Motorola edge plus、Android 12、Snapdragon 865 / Adreno 650。[完整素材与来源](docs/media/README.md)。

![Android 手机上的旷野之息实际场景](docs/media/botw-gameplay.png)

![旷野之息实际触控移动，9 秒片段](docs/media/botw-input.gif)

[BotW MP4](docs/media/botw-input.mp4) · [来源记录](docs/media/botw-input.json) · [新进程重读画面](docs/media/botw-reloaded.png)

BotW 保持**实验性私有接入**。历史实测观察到场景加载、触控移动、新手动存档及新进程重读；早期神庙短测约 **7～13 FPS**，尚未通过代表性持续可玩验收。公开片段无声，不能据此判断声音质量。

<table>
<tr><td><img src="docs/media/session-library.png" width="240" alt="历史实机竖屏游戏库"></td><td><img src="docs/media/download-confirmation.png" width="240" alt="历史实机下载确认与空间说明"></td><td><img src="docs/media/settings.png" width="240" alt="历史实机竖屏设置"></td></tr>
<tr><td>游戏库</td><td>下载确认</td><td>设置</td></tr>
</table>

![原创原生 2048 的实际输入与返回大厅](docs/media/session-play.gif)

[2048 MP4](docs/media/session-play.mp4) · [来源记录](docs/media/session-play.json) · [重读棋盘](docs/media/session-reloaded.png) · [其他页面与运营后台截图](docs/media/README.md)

## 玩家使用流程

1. **安装运营方配置的 App。** 完成欢迎页，大厅保持竖屏；当前 App 界面为简体中文。
2. **找到游戏。** 在发现页浏览、搜索、筛选，或打开我的游戏。缓存说明来源与更新时间；兼容性按本机、APK 与内置运行组件评估。
3. **阅读详情。** 查看下载/准备空间、语言、限制、声明的操作方式及明确测过的模式。缺少原生模块时需更新 App；实验内容另需资格和确认。
4. **确认下载。** 持久任务依次经历下载、校验、安装。文件下载达到 100% 不等于准备完成；暂停、继续、重试和取消按真实阶段提供，允许时保留完成/失败通知。
5. **本机运行。** 资源激活后点继续游戏，新 `:game` 进程加载选中的内置模块，在同一 App 内接管横屏游戏窗口。
6. **调整支持的设置。** 统一暂停菜单进入竖屏控制与声音，原会话保持暂停；支持的设置收到组件确认后才返回。取消恢复进入页时的选项，超时继续暂停。
7. **保存并返回。** 先在游戏内保存，按系统返回并确认退出到大厅。再次启动以新进程读取已提交进度；首帧或截图不代表未保存进度已恢复。
8. **管理与恢复。** 导入导出备份、修复资源、明确选择本地可用的兼容旧版本，或先预览再清理旧版本。删除资源默认保留存档；不支持的备份可以重选，反馈离页保留带修订的加密草稿。

[完整玩家手册](docs/hall/README.zh-CN.md)覆盖权限、离线、失败与恢复。中英 README 对应同一实现，英文文档不表示 App 已完成英文界面本地化。

## 功能与技术方案

| 领域 | 已实现行为 |
| --- | --- |
| 大厅 | 欢迎、发现/搜索/筛选、详情、本地库、下载、设备/空间/帮助/隐私与游戏管理；累计搜索结果懒加载 |
| 交付 | 任务意图持久化、8 MiB 校验检查点、Range/ETag 核对、受控续签、按阶段操作与独立终态提醒 |
| 安装 | 签名清单、ZIP64/索引流式校验、危险路径/链接/冲突拒绝、日志驱动的激活恢复 |
| 运行 | APK 预编译组件、真实 ELF/注册表身份与独立 SONAME；session/generation/nonce/PID 关联校验 |
| 生命周期与控制 | 暂停/退出/焦点处理、受保护重连、输入源切换复位、按组件能力提供原会话设置 |
| 存档与版本 | 按游戏隔离已提交进度、摘要导入导出、替换前备份、明确兼容回退、清理预览与实测回执 |
| 本机图形缓存 | 不可变内容与可重建缓存分离，观测实际状态/字节，绑定内容/模块/GPU/驱动/系统并受控迁移旧缓存 |
| 服务与运营 | 目录、安装凭据、兼容评估、S3 暂存封存/回读、worker 校验、独立审核、隔离 signer、策略、反馈、角色与审计 |
| 隐私与质量 | 主动选择的过滤诊断/统计、加密反馈意图与草稿、稳定需求/契约及准确源码/工件证据 |

```mermaid
flowchart LR
    Staff[运营后台] --> API[HTTPS 目录 API]
    API --> DB[PostgreSQL]
    API --> Objects[私有对象存储]
    Worker[校验 worker] --> DB
    Worker --> Objects
    API --> Signer[隔离内容签名服务]
    Phone[竖屏 Android 大厅] --> API
    Objects --> Download[可信下载与安装]
    Phone --> Download
    Download --> Game[横屏原生游戏进程]
    Game --> Saves[按游戏隔离的已提交存档]
    Game --> Phone
```

主进程负责 Compose、Room、下载、安装与存档管理；内容包交付已经准备的资源，新增原生运行组件需要更新 APK。点击下载不会让手机自行解密、编译或适配任意 Switch 游戏，每款上架游戏都需运营方提前接入并验证。

生产方案使用 PostgreSQL、私有 S3 兼容存储、HTTPS/OIDC 和隔离签名边界；Windows 原生开发使用 SQLite/文件对象及开发凭据。公开演示范围是本项目**原创 MIT 2048 与 Fifteen**，不需要商业游戏或密钥。内部 BotW 准备单独说明，其程序、资源、APK、密钥与玩家存档不进入公开 Git 或发行附件。

## 构建双原创本地演示

使用 Windows 原生环境，准备 Git、Python 3.13、Java 21、Android SDK 36 / build-tools 36.0.0、NDK r27c（`27.2.12479018`）。`JAVA_HOME` 指向 Java 21；已有 SDK/NDK 时通过 `NSA_SDK_SOURCE` / `NSA_NDK_SOURCE` 指定来源，初始化会将所需组件复制到项目工具目录。仓库、下载、缓存和产物统一放在 `游戏移植/` 下，不使用 Docker、WSL、虚拟机或 Android 模拟器。

在选定的父目录执行：

```powershell
New-Item -ItemType Directory -Force 游戏移植 | Out-Null
Set-Location 游戏移植
git clone git@github.com:wikigsroom/NsA-core.git
Set-Location NsA-core
./devtools/hall_bootstrap.ps1
./devtools/hall.ps1 native
./devtools/hall.ps1 build
```

另开两个终端，在仓库根分别保持 API 和 worker 运行：

```powershell
# 终端 1
./devtools/hall.ps1 serve
```

```powershell
# 终端 2
./devtools/hall.ps1 worker
```

第三个终端准备两款原创游戏并发布到本地内测目录：

```powershell
./devtools/hall.ps1 content
./devtools/hall.ps1 publish-2048
./devtools/hall.ps1 publish-fifteen
```

实际做真机验收时，连接并解锁 arm64 Android 12+ 手机，授权 USB 调试，再执行 `./devtools/hall.ps1 install`。该工具覆盖安装 `org.nsa.hall.debug` 并配置 USB reverse 连接本地 API；下载时保持服务/USB 可用，选择有邀请资格的实验目录。本轮文档检查不执行手机安装或测试。

源码变化后不能重写已发布的不可变内容版本，也不能只重生成身份来冒充新编译；应实际构建匹配身份并使用新发布 ID。[开发手册](docs/development.zh-CN.md)说明重复构建、凭据更新、完整检查及可选私有输入。开发秘密和生成工件保持 Git 忽略。

## 空间与设备范围

| 项目 | 范围 |
| --- | --- |
| Android 0.7.0 私有候选 | 双原创 **71,049,914 字节**；双原创加内部 BotW **78,619,017 字节**；源码 `912ae84` |
| 原创游戏资源 | 独立小型内容包，不依赖 Switch 游戏或密钥 |
| 历史私有 BotW 内容 | 14.300 GiB 归档、14.292 GiB 索引展开；2026-11-07 首次准备实测约需 30.592 GiB 新增空间 |
| 开发占用 | 工具链、环境、原输入、解包资源、原生构建、服务对象和候选保留另计 |
| 设备基线 | Android API 31+、arm64-v8a；历史测试手机为 4096 字节内存页 |

当前空间准入包含：剩余归档、剩余展开、工作空间、`max(2 GiB, ceil(展开量 / 20))` 安全余量、剩余文件/分块索引、最终索引副本和 256 KiB 元数据。更新还保留前版与必要备份。App 按具体任务重新估算，历史 BotW 数字不是通用最低要求。[历史空间实测](docs/hall/storage.md) · [当前计算代码](android/app/src/main/java/org/nsa/hall/transfer/StorageBudget.kt)。

具体移植还受 GPU 特性、驱动和配置约束。本地记录未验收 Mali/PowerVR、16 KiB 页设备，也不代表所有上游支持的游戏/设备组合都可用。

## 验证与待验收内容

[v0.10.0 执行记录](docs/hall/verification/completion-v0.10.0-2026-12-03.json)将实际检查、候选哈希及成功 CI 绑定到准确源码版本。

| 检查 | 已记录结果 |
| --- | --- |
| 服务集成 | 202 项通过 |
| Android JVM | 68 项通过 |
| 核心 | 149 项；本机跳过的 5 项 POSIX 用例由必需 Linux CI 执行 |
| 契约 / 原生语法 | 8 组契约、9 个原生入口通过 |
| Android lint | 0 错误 / 29 警告 |
| 仪器测试 | 测试 APK 已编译，当前候选手机执行暂缓 |
| 私有候选 | 两份均从 `912ae84` 完整构建/校验；145 个 legacy 原生源文件全量重编译，0 缓存复用 |
| 正式源码/工具发行 | Windows/macOS/Linux 及 Android 源码工作流通过，四份公开工件独立回验通过 |

**OPT-92～109 共 18 项源码后续工作已实现**，逐项见[完整实施说明](docs/hall/completion-v0.10.0-2026-12-03.zh-CN.md)。75 项交付账本仍为 **2 accepted / 12 pending / 61 deferred**，三份分范围的 360 条规则账本仍未验收。新候选 G0、游戏/性能/声音/手柄/故障、新实机媒体和真实 HTTPS/OIDC/PostgreSQL/S3 部署，继续按用户要求暂缓；历史实拍不提升新版本验收。

## 文档与常见问题

| 需要 | 入口 |
| --- | --- |
| 全部文档 / 玩家操作 | [文档索引](docs/README.zh-CN.md) · [玩家手册](docs/hall/README.zh-CN.md) |
| 开发 / 生产上线 | [开发](docs/development.zh-CN.md) · [部署](docs/deployment.zh-CN.md) · [当前中英迁移手册](docs/hall/operations-v0.10.0-2026-12-03.md) |
| 产品 / 设计 / 技术 | [90 项需求与 360 条规则](docs/product/README.md) · [Obsidian 定稿](docs/design/obsidian-portrait/README.md) · [技术约束](docs/engineering/README.md) |
| 媒体 / 实际证据 | [截图、GIF 与 MP4](docs/media/README.md) · [实施证据](docs/hall/implementation-status.md) |
| 本版变更 / 历史版本 | [v0.10.0 说明](docs/releases/v0.10.0.md) · [发行历史与流程](docs/releases/README.md) |

| 现象 | 处理 |
| --- | --- |
| 本地目录为空 | 核对 API/worker、邀请、筛选和发布，缓存不代表当前准入 |
| localhost 无法访问 | 检查 USB 授权/reverse、配套 debug CA 和正在运行的服务 |
| 需要更新 App | 获取匹配内置模块的 App，继续下资源不能生成缺失组件 |
| 任务等待或失败 | 查看真实阶段、授权、运行中游戏和空间，保留准确版本/错误及可信进度 |
| 设置确认超时 | 游戏继续暂停，在控制页重试或取消 |
| 存档格式不支持 | 更新 App 或重选兼容备份，原存档保留 |
| 会话归属不确定 | 继续保护数据，按提示重试或明确确认结束进程 |
| 更新签名不同 | 使用正确签名的更新，卸载/清除数据可能删除进度 |
| 黑屏或低速 | 记录准确 APK/内容/驱动/设备及选择的诊断，保持实验状态 |

## 仓库与来源

更新同步到 **[wikigsroom/NsA-core](https://github.com/wikigsroom/NsA-core) 的 `main`**。`main` 的文档修订不改写已发布标签或压缩包；历史实施、复查和媒体身份保留在专用记录中。

原生基础来自 [nx2android](https://github.com/shirai91/nx2android) 与 [nxnative](https://github.com/seedds/nxnative)。保留[原生 MIT 许可](nxnative/LICENSE)、[2048 许可](android/native-games/2048/LICENSE)、[Fifteen 许可](android/native-games/fifteen/LICENSE)及第三方说明。桌面单游戏制作流程继续见[上游文档](https://github.com/shirai91/nx2android)和[桌面手册](packaging/INSTALL.zh-CN.md)，游戏名称及实拍画面归各自权利方所有。
