# Android 完整开发批次 · 2026-12-01

[English](development-round-2026-12-01.md) · [交付账本](delivery-ledger.md) · [工程决策](../engineering/decisions/0012-android-distribution-and-complete-development.md)

交付目标是 Android App 的“安装 → 发现游戏 → 下载 → 准备资源 → 本机游玩 → 保存 → 返回大厅”。Windows/macOS 制作工具是配套。用户本轮明确暂缓真机验收，并将在后续提供部署位置；因此本轮完成源码、构建、部署工具与电脑验证，实际部署和新包真机验收继续保留。

## 版本和输入

| 对象 | 约束 |
|---|---|
| Android | `version.properties`：code 2 / 0.2.0；仓库制作工具版本独立管理 |
| Debug | `org.nsa.hall.debug`；保留既有本地玩家路径；只使用生成的 debug 输入 |
| Candidate | `org.nsa.hall.candidate`；明确标为内部候选，独立于已安装 debug App |
| Production | `org.nsa.hall`；独立生产输入、真实 HTTPS 目录、生产内容信任、正式 APK 证书 |
| 原生 ABI | 保持 v1；原生实现变更必须重新编译，不能给旧二进制改写新提交号 |
| 本地数据库 | Room 3；1→2→3 顺序迁移，2→3 增加下载指令代号，不删除玩家记录 |
| 首个公开模块 | 原创 MIT 2048；BotW 继续是本机私有实验，不装入公开输入 |
| 手机支持 | 最低 API 31、arm64-v8a 是构建约束；实际设备支持范围须由对应包的测试确定 |

`src/main` 中曾生成的原生库和信任文件不再参与任何变体的资源合并。debug/candidate 从 `src/debug` 读取；release 只从 `NSA_ANDROID_RELEASE_INPUT` 读取。`hall_distribution.py` 检查公开范围、真实编译身份、实际库摘要、索引版本、生产 Ed25519 公钥以及完整文件集合，拒绝内测邀请、本地 CA、开发公钥和私有游戏模块。生产 APK 验证再检查包名、版本、实际证书及 APK 内实际目录地址。

本轮没有生成或代管生产签名密钥。运营方应将 APK keystore、密码和内容签名私钥分别保管；流水线只从受保护的 `android-production` 环境获取构建所需配置。生产地址未提供时，release 构建会明确失败，debug/candidate 仍可独立构建。

## 玩家流程与页面

继续采用 Obsidian 暗色竖屏设计。游戏库恢复主卡和次级网格的比例；窄屏或大字体自动减少列数、将操作纵向排列。目录可提供稳定 HTTPS 封面；原创 2048 使用数字方块视觉，其他内容缺图时显示已制作的深色占位图。

搜索草稿、游戏库本地筛选、已提交目录请求和成功结果分开保存。提交 Q2 后即使网络失败，主进程重建仍恢复 Q2，不能把 Q1 结果与游标拼到 Q2 下方；服务地址、关键词或类型改变也不能继续使用旧游标。成功缓存保留请求绑定和更新时间。

通知打开下载中心并定位任务。通知“取消”先回到大厅显示取消确认；暂停直接写入持久指令。反馈默认不附加诊断；勾选后先生成并显示这次附件的全部 JSON、压缩后大小和保留期，只有再次确认才上传同一份已校验附件。诊断仅含版本、设备能力以及最近 100 项任务的状态、字节和失败次数。

## 下载和空间

Android 14/API 34 及以上使用 UIDT JobScheduler，每个任务有持久、互不冲突的 job ID；Android 12–13 保留 foreground WorkManager。两者共用 `TransferRunner`、内核排他租约、分块摘要、落盘后记账、对象绑定和安装事务。API 34+ 不会在 UIDT 资格失败后偷偷改用长时间前台服务。

只有可见大厅中的主动下载、继续或移动网络授权会创建新的 UIDT 请求。初始化、维护和结束游戏不伪造新的用户发起资格。任务排队、资源被游戏占用或空间不足，由系统退避重试，不承诺精确唤醒时刻。长传输内容请求、凭证更新和授权请求使用系统分配的网络。

每个暂停、继续、取消或移动网络指令更新 `commandGeneration`。旧网络、停止和失败回调不能修改新代号的任务。网络约束停止可由系统重新交付；其他未知停止持久标为 `system_paused`。系统任务管理器可能直接杀死进程且不发停止回调：下次用户打开大厅时，对未被合法 UIDT 交付接管的旧提交保留可信分块，要求手动继续，并覆盖当时已排队的兄弟任务。

空间预算包含：剩余 archive、剩余展开数据、声明工作空间、两个下载索引、安装目录中的最终文件索引副本、元数据预留，以及至少 2 GiB/展开量 5% 中的较大值。索引下载之前就做预算，已校验并实际占用的索引不重复计费。旧详情缓存缺少索引大小时显示保守估算；真正入队使用签名 manifest 的精确数值。

## 运行、恢复与隐私

Java 统一维护可见状态、音频焦点、用户暂停、中断确认和关闭状态。焦点恢复不能清除用户暂停。`setWillPauseWhenDucked(true)` 让需要暂停的失焦路径进入协调器。Bootstrap 的系统 onResume 只记录生命周期，必须收到新的 Java 运行授权才允许原生恢复；初始默认暂停。原创 2048 和 Switch 运行模块共用此 ABI1 边界。

Android 原生前端通过输入线程的重置代次清理按钮、轴、触点、短按锁存和手势历史；旧事件按时间边界丢弃，触控须重新按下，摇杆须回中后重新启用。可能等待图形 API 的暂停工作放在输入侧，Java 不等待输入线程完成。此实现仍需要用户暂缓的真实后台/锁屏/声音场景验证。

大厅只读重连现存会话后留在大厅，用户点击继续才带回游戏窗口。60 秒单调时钟看门狗从连接开始计时，也覆盖未收到 PREPARED 的情况。无响应不代表租约已经释放，存档和资源继续受保护。发现死会话时显示中断说明，只承诺读取已真实提交的存档，不恢复未写入的内存快照。

原生 stderr 在写入私有日志之前按完整有界记录过滤；管道分段不会把被拆开的敏感标记直接写出。绝对路径、授权/令牌、密钥文件和带地址的私有记录整体脱敏；过长记录整体舍弃。Bootstrap 日志也使用同一过滤逻辑。诊断上传不包含这些原始日志。

## 服务、权限与更新

服务实际合并规范 OpenAPI 和实现扩展。全部管理接口先执行契约角色限制，再处理幂等回执；`/admin/v1/principals/{principal_id}/roles` 接通同一个带审计的权限修改流程。规范角色为 builder/editor/qa/reviewer/publisher/oncall/admin；兼容旧 rights_reviewer/support/administrator 别名。未分配的 viewer 不能获取管理资料或私有产物。

原始产物读取同时检查用途角色以及所有者、明确 object 授权或已关联游戏范围。独立审核员可以跨所有者审核被分配的材料；编辑时也检查已有引用权限，防止通过挂接猜到的 object ID 获得访问。诊断下载必须关联可见工单并具备支持范围，保留到期后不可读取。后台按角色展示菜单，构建人员不再被只允许运维访问的健康页挡在登录入口。

持久 HTTP 回执使用 AES-256-GCM，加密键由服务 secret 域隔离派生，并绑定回执标识。重试仍返回同一响应；bootstrap 保持 10 分钟，refresh 保持 24 小时。`services/migrate.py` 批量迁移旧明文回执，保留原请求摘要、失效时间和响应；读取旧回执也可原地升级。服务 secret 必须随加密备份保留，否则旧回执无法解密。

生产配置检查公开 API、OIDC issuer/JWKS/授权/token 地址与可选 S3 endpoint，拒绝明文、内嵌账号、query/fragment、非法端口、本地或元数据地址。生产路径和内容 key ID 必须明确提供。密钥撤销为审计后的永久记录，进入单调签名策略；当前签名者不能撤销自己，服务也拒绝回退到已撤销签名者。先部署替换信任和新签名者，再撤销旧根。

App 更新按包名、渠道、已安装版本、API 和 ABI 筛选；同包同渠道发布版本只增不减。下载授权绑定选定版本，避免更新发布竞争换错 APK。页面显示包大小和更新说明。客户端复核摘要、包名、证书和版本并备份存档；系统权限页/安装器前持久记录尝试，返回后读取实际安装版本及权限。未安装时提供继续入口，不把打开系统页面当成安装成功。

## 原生主机部署和备份

复制 `services/production.env.example` 到 `.gamedump/Hall/deployment/` 下的私有配置文件，填写后保留在版本控制之外。真实 PostgreSQL、版本化 S3、组织 OIDC 与公网 TLS 由后续部署位置决定。

```powershell
services/.venv/Scripts/python.exe -X utf8 devtools/hall_ops.py --env-file .gamedump/Hall/deployment/production.env plan
services/.venv/Scripts/python.exe -X utf8 devtools/hall_ops.py --env-file .gamedump/Hall/deployment/production.env migrate
services/.venv/Scripts/python.exe -X utf8 devtools/hall_ops.py --env-file .gamedump/Hall/deployment/production.env preflight --online
services/.venv/Scripts/python.exe -X utf8 devtools/hall_ops.py --env-file .gamedump/Hall/deployment/production.env start --kind api
services/.venv/Scripts/python.exe -X utf8 devtools/hall_ops.py --env-file .gamedump/Hall/deployment/production.env start --kind worker
```

迁移入口加载相同私有环境，保留既有数据并升级旧回执。`plan` 只检查本地配置，不算部署通过；`--online` 才检查 DB、OIDC、对象版本化和已部署公开健康地址。API 仅绑定 localhost，由运营方真实反向代理提供公网 TLS。`status` 查看自有实例心跳，`stop` 通过实例专属文件协作退出，不按可复用 PID 杀进程；当前校验事务完成后结束。

备份使用单独的 32 字节密钥文件，必须离线另存。`hall_backup.py backup` 生成分块认证加密文件，包含一致数据库快照、服务 secret、内容私钥及对象恢复清单。PostgreSQL 使用共享导出快照；生产 S3 必须开启版本化并保留清单中的版本。开发 SQLite 采用在线 backup 并复制实际验证的本地对象。`restore-extract` 只恢复到全新隔离目录，拒绝篡改、截断、重复/越界条目和已有目录，先验证数据库摘要与 SQLite 完整性，不连接或覆盖生产 DB。PostgreSQL 恢复、S3 逐项摘要和恢复后完整业务演练仍需在后续部署环境执行。

```powershell
services/.venv/Scripts/python.exe -X utf8 devtools/hall_backup.py backup --env-file .gamedump/Hall/deployment/production.env --key-file .gamedump/Hall/signing/backup-key.bin --output .gamedump/Hall/backups/catalogue-YYYYMMDD.nsa-backup
services/.venv/Scripts/python.exe -X utf8 devtools/hall_backup.py restore-extract --backup-file .gamedump/Hall/backups/catalogue-YYYYMMDD.nsa-backup --key-file .gamedump/Hall/signing/backup-key.bin --output .gamedump/Hall/restore/drill-YYYYMMDD
```

## 构建、CI 与发布

先提交完整代码批次，再执行 native identities/build，保证编入的 core revision 有真实来源。新原生输出在 `.gamedump/Hall/build/<revision>/`；旧构建和原始输入保留。2048 新源码使用派生的不可变资源版本；BotW 已有相同内容绑定可复用，不重新复制整个游戏目录。

Windows Python 完整版本锁在 `services/requirements*-windows.lock`；原始 requirements 保留直接依赖和平台条件。Android 启用依赖锁，实际锁文件由集中构建生成并审核。锁定版本不替代漏洞维护；也不声称所有平台字节级可重现。

`Android hall build` 构建原创演示候选、运行服务回归/JVM/lint并检查实际 APK。`Signed Android distribution` 要求真实生产配置，只生成受保护的正式签名候选和验证记录。`Publish accepted Android APK` 下载已测的原 CI 产物，不重编或重签；先检查稳定账本、每份证据摘要和精确 APK，再附到已完成的普通核心 Release，并下载回验。

用户本轮暂缓的真机/部署字段会让 `hall_acceptance.py check-release` 明确失败，不能靠把主机测试改名为真机证据通过。U-074/U-075 为发布和发布后步骤，不作为发布前的循环依赖。Windows/macOS 核心工具发布仍由原有双平台流程构建和回读；标签、草稿和 CI 配置本身都不表示已公开提供可用附件。

## 验证记录与后续条件

新增回归覆盖搜索提交恢复、看门狗、暂停所有权、索引空间峰值、下载指令代号、私有产物范围、角色入口、回执密文/迁移/篡改、更新单调性、端点边界、实际 C 日志过滤、原生暂停状态机、SQLite 加密备份与隔离恢复，以及交付闸门。完成本批源码和文档之后集中执行，结果与实际 APK 身份另记，不提前声称通过。

目前公开截图、GIF、MP4 是 2026-11-07 的真实旧包证据；新包尚未采集。BotW 仍缺代表场景、声音、逻辑速度、帧时间、连续 30 分钟和最终双游戏切换等验收。没有本轮真机观察时，不宣称帧率提升、G0 完成或正式可玩。

## 集中检查后的整批修正

首轮集中检查真实结果：两款原生模块编译完成；核心配套测试共 135 项，其中 39 项因平台条件跳过；文档 8 组与后台脚本语法通过。服务回归为 60 通过、18 失败：诊断 ZIP 与仅允许 gzip 的请求契约不一致，SQLite 连接在 Windows 上未关闭，以及新增测试中的断言和路由写错。Android 首轮在 Kotlin DNS 接口构造与生成资源导入处编译失败。原始失败日志保留，不改写为成功。

第二批统一补齐：目录搜索提交不再排在其他业务操作之后；恢复多页缓存后等待明确刷新，保留滚动基础。重连清除上次进入游戏请求，忽略旧连接回调；界面区分“停止连接”和“取消启动”。停止重连不发送结束游戏命令，继续保护资源与存档。

下载冷恢复覆盖没有 UIDT 标记的旧数据库任务及入队后尚未提交系统任务的死亡窗口，适用于两类调度器。任何后台执行前检查本应用主进程 ApplicationExitInfo 用户停止记录，以退出身份摘要耐久去重；已知用户停止优先于系统交付标记。队首判断使用实际网络、移动流量许可、游戏占用、退避与空间条件。旧版前台工作在启动前固定指令代号；启动拒绝只影响原代号，且不使后来追加的继续任务继承失败。

管理资料读写补查项目范围，包含反馈修改、发行关联前对构建全部产物引用的检查，避免先挂接外部构建再借关联读取其资料。角色别名同时作用于契约与动作权限。加密 HTTP 回执按自身到期时间清理；独立 30 秒维护循环避免连续大任务饿死清理，但不承诺到期瞬间物理删除。诊断 ZIP 与旧 gzip 共用 ≤1 MiB 的白名单报告，后台按实际类型保存文件名。SQLite 备份和恢复显式关闭连接后再清理/移动目录。

原生前端保存真实窗口焦点，并让恢复末尾的焦点回放与系统焦点回调同步。原创 2048 拒绝物理按下时间早于重置边界的重复键；旧/fallback Pad 使用持续保存的重置代次，覆盖 poll 内回调先消费重置的条件竞态。这条旧分支不属于 OriginalPad 或公开 2048；没有把条件时序当成真机必现故障。修正后必须真实重编原生模块。

迁移后可从受信主机执行 `hall_ops.py ... provision-admin --subject 实际OIDC主体 --reason "首次管理员初始化说明"`。首次授权串行化并写审计，不生成登录口令；已有管理员时拒绝再次初始化，后续走登录后的权限管理。本轮仅编写并用合成环境验证此能力，不操作真实生产授权。

流水线从统一版本文件读取 versionCode；提交 Room 3 schema；离线契约校验覆盖合并后全部 API 和扩展引用。完整修正源码、测试和文档落齐后再集中验证，实际结果单独记录。用户暂缓的真机/部署项与 360 条细则验收不自动变为通过。

## 最终并发收敛批次

第二轮集中结果：服务 88 项通过；两款原生模块重编完成；JVM 31 项通过；debug、candidate 和测试 APK 均已组装。Lint 仍因一个 UIDT 服务声明的 API 等级错误失败（22 警告）；文档扩展的内部组件引用需按合并后 API 解析，结果 7/8 组。失败保留，按实际约束修正，不新增整项忽略或 lint baseline。

UIDT 服务默认资源关闭，API 34 资源才启用，并声明其 API 适用范围；代码仍保留系统版本检查。调度交付证明改为任务/指令代号映射：B 的真实交付不能掩盖 A 孤儿任务，也不能证明 A 的更新代号已提交。取消按钮固定显示时的连接代次和模式，控制器先拒绝已完成、过期或不匹配的回调。维护删除使用读取时的记录 revision，避免过期请求键被合法复用后误删新回执；新增真实第二 SQLite 事务交叠回归。Android 兄弟任务/新代号持久化案例只编译，不冒充真机执行。

受保护流水线仅为三个明确已审核文件允许隐藏路径，保证 `.gamedump` 下两份公开 JSON 进入产物；不包含签名目录或目录通配。参考 [GitHub Action 隐藏文件规则](https://github.com/actions/upload-artifact#uploading-hidden-files)。后续真实结果和安装包身份单独记录，不将本轮修正前的失败改写为通过。

最后一项服务端修正：维护删除同时匹配读取的 revision 与完整持久内容。另一清理者可能先删除旧行，API 再以相同身份、revision 1 建立新有效回执；只比 revision 不足以排除此交叠。更新与删除重建两种交叠均使用真实独立 SQLite 事务回归。此项不改 Android 或原生源码，原生库保留实际 `0f783fe` 编译身份，不改写为后续服务提交。

## 安装包框架依赖溯源

最终 APK 清单包含两份正常 AndroidX 原生依赖：graphics-path 1.0.1、datastore-core-android 1.1.7。已从 Google Maven 官方仓库读回 AAR，归档和 arm64 库的 SHA-256 与实际缓存、安装包完全一致；精确坐标、地址、摘要及 Apache-2.0 标识记录于 `android/native-dependencies.json`。安装包验证将这两份精确框架组件与游戏模块分开核对，仍拒绝其他原生库、其他 ABI、重名遮蔽，以及缺失/篡改/多余资源。没有用通配放行未知库；以后依赖升级需要重新审核摘要。验证工具的修正不改写或重新标记既有游戏模块。

## 首次远端构建与干净主机前置

已回读确认 main 同步到 `187b2b4`，GitHub 已登记 6 条工作流并实际启动 Android 构建 `46646359484`。该次在原生工具准备阶段失败，未进入构建/测试；公开注释只有 exit code 1，未登录日志下载返回 403，因此不编造更具体的原始报错。

源码检查发现干净环境前置缺口：脚本依赖预装 API 36、build-tools 36.0.0 和 NDK r27c，且未读取常见 ANDROID_HOME。两条 Android 流水线现用主机原生 sdkmanager 明确安装固定组件到仓库内，再提供实际路径；不启动模拟器、容器或虚拟机。已完整准备的私有 SDK 可以复用，不再因外部 SDK 被移动而失败；缺少组件时生成明确 CI 注释。两个文件系统回归覆盖 ANDROID_HOME 与私有缓存复用，不在测试中下载 SDK。后续重跑结果单独记录。

打包明确保留全部已收集 ELF 的原始字节，即使主机具备原生库裁剪工具也不改写。注册表绑定的是收集后文件摘要，再裁剪会使身份校验失效。验证工具现核对每份原生库（包括 bootstrap/支持库）、精确 AndroidX 清单及全部资源；增加已选库篡改与依赖重名遮蔽反例。原生实际编译仍为 `0f783fe`；打包配置变化重新核对 APK，不给旧库换身份。

## 配套发行失败与主机测试修正

注释标签 `v0.5.0` 指向 `4045add`。发行构建 `46659633801` 在 Windows 核心测试步骤失败，尚未制作工具包；检查时 macOS 仍排队。公开日志需要登录，当前浏览器接口不可用，公开注释只有 exit code 1，因此没有臆测原始详细报错。保留该标签与失败尝试，后续修正使用新补丁标签。

原生 Windows 的 Python 3.14.10 安装全部根依赖后，135 项测试通过，其中 39 项因编译器/平台条件跳过。将 NDK 的 GNU 目标 Clang 加入环境后，五个 C 测试因缺少主机标准头文件失败；这是单独的本地复现，不冒充远端原始错误。远端 Windows 镜像同时提供 GNU GCC 和 MSVC 目标 Clang，带数学/pthread 依赖的可移植测试现优先选可用 GNU 编译器，不依赖 Clang 不匹配的默认目标。没有把失败案例改成跳过。

配套工作流新增 main 相关变更预检，再创建版本标签；明确 JDK 21 和 UTF-8。完整核心测试仍按同一发现规则运行，新增结果工具在测试更改环境前固定源提交/工具身份，留存实际数量、跳过原因和完整失败堆栈，失败时仍上传 JSON 并给出公开错误注释，退出状态不会放行。后续真实 C 编译、分支构建和公开下载回读分别记录，不混作真机结果；不使用手机、模拟器、本地容器或生产部署。

追加的 WinLibs GCC 16.2 本地验证暴露其汇编器对当前中文路径的限制，失败日志保留；编译诊断遇到无效编码时现保留可见替代字符，不再让读取线程异常掩盖真实错误。本机可用忽略目录中的适配器，将实际 NDK Clang 编译器明确指向已核对摘要的 WinLibs GNU Windows 头文件/库及 LLVM 链接器，全部输入输出仍在 `游戏移植/` 内。这是本地测试工具，不把 Clang 冒称 GCC，也不是两款游戏模块的编译身份。

修正批次本地集中检查：Python 3.14.10 发现 142 项，执行通过 108 项，明确跳过 34 项平台/编译器案例；GNU 目标 Clang 适配器实际执行此前五条额外 C 测试路径及七项 one-lane 案例。文档/契约 8 组通过。以上属于修正工作树的主机结果，不代替 Windows/macOS CI、公开发行或真机验收。

## 已确认的远端原生测试失败与完整平台覆盖

分支构建 `46664842878`（`0066069`）经新增公开注释明确暴露：Windows 执行了依赖 POSIX 映射/套接字/信号的测试；BC 解码 DLL 在删除临时目录时仍被加载；缓存池测试仍查找旧的池索引递增位置。这些是本次分支真实失败，不冒称无法访问的 v0.5.0 原始堆栈。

修正批次释放真实 Windows 测试库、更新缓存池测试片段，并提供 Windows 环境变量适配。主机 Vulkan 测试改用仓库已提交头文件，不再依赖构建机不相关的 NDK；缺少本机私有 NDK 时，裁剪改写测试可用实际 GNU 主机编译器构建。依赖 POSIX 的 mmap/socket/signal 案例明确路由至必须通过的原生 Ubuntu 工作流，并按案例身份检查七项关键读取/内存/分配案例确实执行，跳过或缺失均阻止发布。完整 Linux 核心套件、真实 Windows/macOS 工具包与其命令行检查全部通过后才能公开，不使用本地虚拟化。

追加执行的失败路径测试还暴露一项运行时资源缺陷：Vulkan 导入内存分配成功、随后绑定缓冲区失败时，回退分支销毁缓冲区却没有释放这次分配。现仅对实际分配成功的句柄，在销毁缓冲区后释放内存并清空失败句柄。提取真实 C 实现的回归同时覆盖扩展不支持时提前拒绝、全部分配/绑定失败阶段，并核对绑定失败恰好释放一次内存。此原生变化要求真实重编模块并重新核对资源绑定，兼容且未改变的数据可继续复用，无需重新复制；旧 `0f783fe` 产物保留为历史记录，不改写身份。

首个必须通过的 Ubuntu 构建 `46667675500`（`8acfaa5`）再暴露两项前置缺口：已提交的最小 Vulkan 头文件缺少 `vulkan_android.h`；GCC 将裁剪改写中的一行缩进视为歧义。补充头文件来自 Khronos 官方 `v1.4.363` 同标签，先比对既有核心文件的 Git blob，再记录新文件和既有文件摘要、上游 blob 身份；C 语句拆行，不改变算法，不关闭警告。本地 `8acfaa5` 已真实编译 BotW 145 个源文件及两模块，后续源码使用新的真实编译身份。

macOS arm64 多次分配失败，GitHub 明确报告其容量不足。配套流水线现选择官方支持的 `macos-15-intel` 主机，安装手册明确为 x64，不宣称提供 arm64 包。Windows/macOS 的真实构建、命令行检查及回读要求继续保留。

## 最终重编产物与跨平台发行预检

实际原生提交 `89df92b` 编译 BotW 全部 145 个源文件（无缓存/失败）、原创 2048 与 bootstrap。内部 debug/candidate 重新组装 4 分 56 秒，131 任务中 15 执行、116 复用；未改变输入的 JVM 31 项和 lint 0 错误/22 警告复用，不冒称新执行。回读检查两包签名、两模块真实编译身份、9 份选定原生库、两项精确 AndroidX 依赖及全部资源。debug 摘要前缀 `a2a0c2e9`，candidate 为 `06050f68`；旧私有 APK 字节及失败保留。既有游戏清单与未改变的资源绑定完全一致，继续复用，不复制或重打数据。

`f01f57a` 的 [Windows](https://github.com/wikigsroom/NsA-core/actions/runs/46669995200)、[macOS Intel](https://github.com/wikigsroom/NsA-core/actions/runs/46669995163) 和[必须通过的原生 Linux](https://github.com/wikigsroom/NsA-core/actions/runs/46669994920) 已真实成功，包含两款实际制作工具命令行检查和七项必须真实执行的 Linux 案例。[干净环境原创演示 Android CI](https://github.com/wikigsroom/NsA-core/actions/runs/46668883720) 在 `89df92b` 通过；Mac 主机选择参照[官方镜像清单](https://github.com/actions/runner-images#available-images)。精确标签打包、公开和公开下载回验仍单独执行。以上不验收正式 Android 安装包，不代替暂缓的真机与生产部署。

## v0.5.1 公开回读与 Mac 文件名修正

`b3a058f` 的发行工作流 `46671973176` 已成功公开普通正式 v0.5.1，并在未登录情况下独立下载 4 份附件，SHA-256、CRC、VERSION 与必备文件检查通过。额外穷举检查发现范围明确的 Mac ZIP 元数据缺陷：ditto 将中文路径以 UTF-8 写入，但没有设置第 11 位，默认读取器会乱码；显式按 UTF-8 读取时，394 份标签文档/媒体字节均与 Git blob 完全一致，Windows 包已有标准标志。已公开的标签及附件保留不变。

v0.5.2 以流式重写规范化 ditto 元数据，保留 Unix 链接、权限、压缩和文件字节。标签公开和公开回读新增硬性检查：默认 ZIP 读取器下，全部根 README、安装源文档、文档与实拍文件都必须逐项匹配标签。回归真实重现缺失编码标志，核对中文路径及 Qt 链接目标/权限，并拒绝标签内容变化。此批仅改打包，继续使用实际 `89df92b` 原生输出及已核对 APK，不重编或改写手机产物身份。

压缩包修正完整核心套件为 144 项，执行通过 139 项，5 项 Linux 专用案例由必选 Linux CI 执行。本机对已公开的 164 MB Mac 包另建副本验证：全部 Unix 属性和 84 处符号链接保留，CRC 通过，默认 ZIP 读取器可正确读取 394 份标签文档/媒体的路径及精确字节；原始公开下载文件未改变。文档/契约 8 组通过。新补丁继续要求精确标签 CI 新产物及再次公开回读。
