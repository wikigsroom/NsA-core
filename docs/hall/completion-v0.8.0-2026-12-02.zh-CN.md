# 0.8.0 完整补全批次：审批、恢复、统计与证据一致性

[English](completion-v0.8.0-2026-12-02.md) · [中英操作手册](operations-v0.8.0-2026-12-02.md) · [开发约束 ADR 0015](../engineering/decisions/0015-recovery-approval-and-evidence-consistency.md) · [原始复查](post-release-review-v0.7.0-2026-12-02.zh-CN.md)

本批实施 **OPT-32～56 全部 25 项**，目标 Android **0.5.0／code 5**、源码／桌面配套工具 **0.8.0**。Room 4、内容 schema 1、原生 ABI 1 保持；HTTP 扩展升为 1.4.0，仍为 57 操作／51 路径。新增数据采用可恢复 JSON／事实记录，未变更需求、页面和验收编号。

完整实现、契约、回归定义和文档先成批写入，再集中测试与构建。此文的实现说明不是验收通过；准确结果、源码、实际候选与失败记录在本轮验证记录另记。真机与实际部署仍按用户指示暂缓，不执行 USB、模拟器、Docker、WSL 或虚拟机，不生成冒充新包实拍的素材。

## 逐项实施

| 编号 | 本批行为 | 主要实现 |
|---|---|---|
| OPT-32 | 批准绑定精确内容、清单、权利修订和证据；阻断清除批准，保持 blocked 完成新的独立审核与适用证据后才能解除 | `services/catalog/approvals.py`、API、独立 signer |
| OPT-33 | 提交失败不再以正常返回穿过 runner；保存 INSTALL_COMMIT_FAILED／installing；只有实际完成才计成功，已激活待清理单列 | Installation／TransferRunner |
| OPT-34 | 按安装时间／发行身份稳定选择前驱；连续回退不切回较新版，清理共用同一定义 | ContentHealth |
| OPT-35 | 激活前比较实际已提交文件与索引快照；暂停期间保存变化会刷新备份；App 重试可重用未变化的备份 | SaveManager／Installation／AppUpdater |
| OPT-36 | S26 提供旧版本、保留当前兼容进度或恢复匹配备份的选择；确认后再次全校验，先备份当前档 | ContentRollback／SaveManager／SaveSwap／RollbackPage |
| OPT-37 | 精确适用实验记录返回 experimental，未记录仍 unverified；不放宽 verified 物理证据门槛 | compatibility.py |
| OPT-38 | 默认明确绑定记录的 API／ABI／GPU／驱动／页大小／RAM／Vulkan／特性；特性按集合规范化，未知值不是通配 | 服务匹配与 CompatibilityCache |
| OPT-39 | 列表、详情应用 slot／profile／module／shader／批准驱动和最低能力覆写；完整文件哈希仍在下载／启动前检查 | Trust.slot、HallRepository |
| OPT-40 | 已知严重阻断立即影响卡片与继续动作；历史适配独立保留，权威拒绝不伪装正常缓存成功 | policy 投影、卡片、详情 |
| OPT-41 | 适配说明可展开日期、时长、场景描述、输入与重读范围；不提供原始 QA 附件及私有散列 | EvidenceSummary、Compatibility UI |
| OPT-42 | 更新预览在后台验签并观察已知撤销变化；错误成为重新检查提示，绘制中不直接抛验签异常 | UpdatePage／Trust |
| OPT-43 | 结果明确标为上次系统历史记录并包含目标版本；新尝试清旧提示，系统事实对账不变 | AppUpdater／UpdatePage |
| OPT-44 | 每次重新同意产生新代次，冻结事件 ID／内容；服务器只丢弃冲突事件，其他有效事件照常提交 | UsageObservations／metrics.py |
| OPT-45 | 206／416 结果通过实际 Range、ETag 或完整本地文件检查后才记成功；异常按 Range 失败统计 | TransferRunner |
| OPT-46 | 已知安装的启动尝试在预检前绑定发行，空间／资源预检失败也可归属；未知内容不虚构身份 | SessionController／SessionDiagnostics |
| OPT-47 | 本人下载会话的续签错误在拒绝前取得可信发行维度；他人／未知请求不据输入伪造归属 | API boundary |
| OPT-48 | 审计保存适用的创建／变更修订；App 发布关联候选前后，策略签名关联策略序列；只读签名记录观察修订 | API audit／signer audit |
| OPT-49 | 本地清理保存完成时间、实际删除／残余字节及失败数量，最多 100 条／7 天；失败重试，旧日志超预算不启动新 writer | SessionLogRetention／维护／启动 |
| OPT-50 | 游戏服务后台完成实际库哈希，进程内保存校验身份；Activity 仅核对认证上下文和未变化文件身份 | PreparedNativeLibrary／游戏服务 |
| OPT-51 | 游戏前先移除封面 composition，下一帧清大厅图像内存缓存，再确认切换；返回／失败恢复原页面 | SessionController／HallTheme |
| OPT-52 | 同意／队列只持短锁；网络在锁外；撤回取消在途登记，迟到请求在发送前取消，旧代次不确认新队列 | ObservationUploadGate／Api |
| OPT-53 | 先复制有界普通输入并检测复制期间变化，再从同一副本计算／哈希／归档；临时目录完整后原子发布 | hall_perf.py |
| OPT-54 | 搜索框持续显示字段标签，填入／恢复查询后仍有用途说明，并提供搜索键盘动作 | SearchField |
| OPT-55 | 明确 Android 三字段 READY 的规范映射与 schema；完整 manifest／index／文件验证继续负责实际激活 | local-records.schema.json、契约说明 |
| OPT-56 | 工程表与 AC-N01 统一至少 30 次独立缓存冷启动／首屏采样；没有实测不宣称时延通过 | 质量规范、生成手册 |

## 审批与数据迁移

1. 备份服务数据库、对象版本与独立签名环境；维护窗口同步升级 API、worker 和 signer。数据库表结构／投影仍为 3，无新列；JSON 中新增 approval、block 身份及审计修订字段。
2. 已发布旧记录不补造批准。读取与历史记录保留，新的清单签名／新下载要求当前 affirmative approval。由不同 reviewer 明确审核当前资料，再由 publisher 发布；现有手机存量资源仍按已有安装签名／策略与编译组件规则检查，不因此删除。
3. 旧 blocked 记录先由有权值班人员重新登记阻断，建立当前阻断人与证据快照；新适用证据上传后，其他 reviewer 审核，状态保持 blocked；publisher/admin 最后提交解除。审核人不能是制作者或阻断人。官方需新 verified，内部可使用新的实验或正式记录；失败记录不能清除阻断。
4. 新证据或权利修订会使原精确批准失配，需重新审核。旧实验记录缺少精确执行身份时仍不扩大适用范围。缺少 RAM／Vulkan／特性的记录只匹配同样未声明的组合，不自动成为通配。
5. DBA 更新 signer 的只读 RLS 范围以包含 `evidence`。权限示例须按真实角色审阅，不能直接重复创建已有 policy；业务身份仍不得取得私钥或写签名策略缓存。真实 DB/OS 权限与轮换演练另待部署验收。
6. 私有 READY 保持可读，旧安装日志缺少新存档指纹时会补备份。旧存档导入日志继续按原协议恢复。新回退把来源／目标及清单身份写进 import index；存档索引与 active_release 在一个 Room 事务中变化，重启按日志恢复。损坏或归属不符时保护文件，不猜测删除。

## 玩家使用与恢复

发现 → 详情 → 下载与准备 → 手动开始的主流程保持。卡片提前说明本机限制，适配标记可展开记录范围。已知阻断不会伪装“可继续”，普通下架、离线缓存和历史技术适配分别处理。下载／启动仍执行签名、策略、完整资源和内置模块检查。

在“管理游戏 → 选择旧版本与存档恢复方案”查看合格目标。存档组相同时可保留当前进度切换，也可明确恢复旧备份；组不兼容时必须选匹配备份，没有则拒绝。确认中说明旧备份之后的进度不会自动合并；当前档先保留可恢复副本。恢复不自动启动游戏。资源回收继续保护活动版本、适合的前驱、任务／日志／存档与全部备份引用。

更新 App 仍经过系统安装确认。下载／重试／交系统前分别重验信封、当前已知撤销、目标 APK、包名、递增 code 与签名；预览错误只取消该预览，不放宽安装校验。结果有目标版本和历史标签，不把打开安装器当成功。

统计仍默认关闭。重新同意是新的观察代次；撤回会删除本地待传样本并取消已登记请求，已送达服务器的数据无法倒退撤回。API 等待不占用同意锁或游戏操作锁；关闭、慢网络和统计失败不应阻断本地恢复。样本、服务器请求和全用户率继续分开，不能由自愿样本声称月可用率。

## 性能证据与验收边界

`hall_perf assemble` 不修改原采样文件，冻结普通输入后才校验计算。读取预算为计划／capture 各 1 MiB，frames 256 MiB，logic／thermal 各 128 MiB；输入不应由采集器继续写入。副本、结果和归档摘要来自同一字节集；失败不留下完整输出目录。相同目标的合作发布由临时发布锁串行；异常终止留下锁时先确认无运行发布进程再处理，原始输入始终保留。人工复核、实际呈现来源、逻辑速度、冷热与真实试玩仍必需。

后台哈希、封面释放与短锁是已实现的性能改进，不表示已测得启动 p95、帧率、内存或音频达标。正式公开 APK 仍必须由受控 CI 构建并通过同一精确工件的真机／部署门槛。两原创游戏 2048／Fifteen 与 BotW 实验目标分别留存身份；不继承 2026-11-07 旧 APK 的截图、GIF、录屏或短测结果。

75 项既有账本及三份既有需求验收账本保持原记录；不因源码／电脑测试自动改为通过。新的当前源码、实际私有候选与验证结果另行记录，用户暂缓的真机／生产项目继续开放。

## 集中电脑检查

[准确执行记录](verification/completion-v0.8.0-2026-12-02.json)保留 174 项服务测试、50 项 JVM、148 项核心工具检查（5 项 POSIX 用例交原生 Linux CI）、8 组文档／契约，以及 lint 0 错误／23 警告。仪器测试只编译，未在手机执行。初次失败与修正全部保留，包含 Windows 快照元数据／锁文件和可空原生文件标识；原生候选构建与公开配套工具发行完成后另记真实身份。四份验收账本摘要均未变化。


Both private candidate APKs were freshly built and fully verified at source `4dc837cc`: originals 70,657,066 bytes (`943cd404…07cf722`); with experimental BotW 78,223,341 bytes (`a4b9d96d…d685642`). Both are `org.nsa.hall.candidate`, 0.5.0-candidate / code 5. All 145 BotW sources recompiled, zero cached/failed. Native/API/registry/resource/certificate identities remain separate from the forthcoming source/tool release commit. No phone execution or APK upload occurred.

两份私有候选已完成真实编译和完整身份核验，分别约 67.4 MiB、74.6 MiB；准确 SHA 与路径见执行记录。源码／桌面工具版本在后续独立提交递增至 0.8.0，不冒充原生编译提交。真机、部署与新媒体继续按用户安排暂缓。


Final contract compatibility: authenticated staff/OIDC subjects are opaque, distinct from lower-case content IDs. The full blocked → fresh evidence → independent review → restoration path also passes with uppercase/punctuation subjects. 完整恢复流程已覆盖真实身份服务常见的大写／标点账户标识，服务测试最终为 174 项通过。


[v0.8.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) source/companion publication and [independent public read-back](verification/release-v0.8.0.json) completed: four assets, 561 exact tagged docs/media per archive, dependency/SBOM/version/hash checks passed. All final-source Windows/macOS/POSIX/Android workflows succeeded. 正式源码／桌面配套工具发行与公开回验已完成；精确候选、真机／部署暂缓及历史媒体身份继续分别保留。
