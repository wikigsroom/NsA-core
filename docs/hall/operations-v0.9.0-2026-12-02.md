# v0.9.0 development operations · 开发与迁移说明

生产独立 signer 的新增 `game` 声明读取权限还需 [v0.9.1 增量迁移](operations-v0.9.1-2026-12-03.md)。The production isolated signer additionally requires the v0.9.1 game-declaration read-policy migration.

This manual describes implementation and operator actions, not a deployed service. 本批未操作手机或实际部署。Android 0.6.0/code 6, Room 4, projection 4, HTTP extensions 1.5.0, runtime ABI 1. See [ADR 0016](../engineering/decisions/0016-launch-maintenance-and-publishing-boundaries.md) and [the 35-item implementation map](completion-v0.9.0-2026-12-02.zh-CN.md).

## 玩家使用 / Player flow

1. 安装 App 后进入竖屏深色大厅，在“发现游戏”搜索全目录，或在“我的游戏”搜索本机安装、未完成任务和收藏。名称与别名支持全半角、大小写及两端空白规范化。筛选标签自动换行；无结果指当前筛选交集。搜索失败保留输入和已返回条目，游标失效时重新搜索。
   Install the App and browse the dark portrait hall. Discover searches the catalogue; My Games searches local installs, pending tasks and favorites. Name/alias matching normalizes width, case and surrounding whitespace. Filters wrap; an empty state reflects their intersection. Failed searches retain input/results; expired cursors start a fresh search.
2. 打开详情，查看适配证据、已知限制、已安装与目标版本、下载/展开空间及当前任务。确认下载后才建立任务；同目标重复进入会聚焦原任务，不会重复创建或自动恢复手动暂停。通知只是后台进度提醒，拒绝权限仍能在 App 查看。系统关闭通知或下载渠道时如实显示。
   Open details to inspect compatibility evidence, limitations, active/target versions, space and tasks. Confirming creates a task; identical reentry focuses the existing task without resuming a manual pause. Notification permission is optional for progress viewing, and actual App/channel status is shown.
3. 下载中心显示目标版本、实际字节、排队、暂停、失败及历史。允许移动网络只改变此任务的网络同意；原手动暂停须另外点击继续。下载、解包、校验、安装都完成后，才成为可启动安装。
   Downloads shows target versions, bytes, order, pause/failure and history. Cellular approval does not resume a manual pause. A game becomes launchable only after transfer, extraction, verification and installation.
4. 点击启动，竖屏显示资源/存档检查、组件完整性、游戏数据及图形准备。运行组件加载放在后台；实际窗口与运行循环接管并通过会话验证后才横屏。长时间停在同一阶段会提示，可等待、取消或取消后查看帮助。退出/取消回到竖屏；未提交的瞬时进度不承诺恢复。
   Launch remains portrait through resource/save checks, runtime integrity, data and graphics preparation. Background module loading precedes authenticated window/loop takeover and landscape. A stalled stage warns and offers waiting, cancellation and help. Exit/cancellation restores portrait; uncommitted progress is not recoverable by promise.
5. 管理页的清缓存、重置设置、删资源、删存档都先显示范围、文件大小、最近已知保存时间和影响。删除资源默认保留存档与本地备份。确认后范围变化则停止，避免删除未确认数据。存储页展示实际减少量、残留、受保护材料、未知量和独立重算的磁盘可用量。保留档重新装游戏仍核对兼容组。
   Maintenance previews scope, file bytes, last known save time and consequences. Resource removal defaults to retaining saves/backups; a changed plan stops confirmation. Storage reports actual removed/residual/protected/unknown file bytes and separately measured available space. Reinstallation still validates retained-save compatibility.
6. 回退页是轻量候选预览；确认后才完整校验目标资源与备份，并先备份当前进度。无匹配恢复点则保留当前进度并拒绝切换。能力页显示本次探测状态和最近完成记录的 App/系统归属；历史记录不代替本次准入。
   Rollback lists lightweight candidates; confirmation fully validates resources/backups and first backs up current progress. No eligible point means no switch. Device Support shows current probe state and dated App/OS provenance; historical capture is informational.
7. 反馈描述为 10–2000 个 Unicode 字符，联系方式可选。诊断默认不附加，先预览再明确同意。提交失败保留加密草稿和同一提交正文/标识/已确认诊断引用，直接重试即可。23 小时后不再自动重试不确定受理结果；明确“新建反馈”会提醒可能重复。
   Feedback accepts 10–2000 Unicode code points and optional contact. Diagnostics need preview and explicit consent. Failure preserves an encrypted draft and exact payload/key/confirmed attachment reference. Retry reuses them; after 23 hours an ambiguous result needs explicit new-intent action with a duplicate warning.
8. 本地数据持续恢复失败时，可从恢复页查看不依赖数据库的只读诊断，或选择位置导出所有游戏存档/恢复材料与备份的保全副本。副本标记未校验，供人工恢复分析，不能直接作为普通存档导入。游戏运行时拒绝保全导出，源文件始终保留。导出内容属于私人进度，请自行保管。
   Persistent local recovery failure exposes a DAO-independent diagnostic and user-directed preservation export. The unvalidated copy contains save/recovery and backup materials for manual recovery, is not ordinary import input, is blocked while a game holds the lease, and never modifies originals. Treat the exported progress as private.

## 服务升级与兼容 / Service upgrade and compatibility

- 使用锁定依赖安装服务，新增 `pillow==13.0.0`。升级前备份数据库、对象清单与受控签名配置；保持 API/worker/signer 使用同一版本。使用现有 `services/migrate.py` 在目标环境执行加法迁移，将投影回填到 4；这不是本次已经执行的部署。迁移重建搜索字段并更新目录 generation，原始业务 payload、修订和验收账本不改写。
  Install locked dependencies including Pillow 13.0.0. Back up the DB/object inventory and controlled signer configuration, align API/worker/signer versions, and run the existing additive migration in the target environment. Projection 4 rebuilds search and advances generation without rewriting business facts or acceptance. This turn performs no deployment.
- 旧审批因新增限制声明绑定而不能直接用于签发。编辑游戏，明确 `limitations_declared:true` 与 `known_limitations`（可为明确确认的空数组），再独立审核。材料或限制变化后重新审核，不补造历史“通过”。发布客户端 metadata 同样要求这两个明确字段。
  Legacy approvals need an explicit limitations declaration/list and fresh independent review. An empty list is a deliberate none-known declaration; missing fields are not. Changes require review again. The publication client's metadata requires the same fields.
- 严重阻断不能用下架解除；已有历史绕过记录继续按阻断执行。缺少完整新身份的旧阻断需重新登记阻断，再提交与阻断后注册修订匹配的新适配证据、独立审核、明确恢复。审核人仍须不同于内容所有者和阻断操作人，官方渠道仍需 verified 证据。
  Unlisting cannot clear a serious block. Legacy bypasses remain effectively blocked. Re-record incomplete legacy blocks, register applicable post-block evidence, independently review and explicitly restore. Ownership/blocking-review separation and official verified evidence remain required.
- 不透明组织 subject 使用后台权限页或 `POST/PUT /admin/v1/role-assignments` 的 `subject_id` 请求体，避免路径编码损失。旧简单路径入口仍保留；不能修改自身权限，仍需当前修订和审计理由。
  Use the admin role page or body-based role-assignment routes for opaque subjects. Simple legacy routes remain compatible; self-change stays forbidden and current revision/audited reason remain mandatory.
- 封面/截图：先上传 `cover`/`screenshot` 对象，再完成真实字节验证，再把 `cover_object_id`/`screenshot_object_ids` 写入游戏。最多 16 截图；单图 ≤8 MiB、边长 ≤4096、≤16,777,216 像素、单帧 PNG/JPEG/WebP。远程 `cover_url` 不再接纳；旧 URL 退回内置占位。生产签名对象链接最迟在既有 900 秒窗口到期撤销。
  Upload and verify controlled cover/screenshot objects before assigning game references. At most 16 screenshots; the byte/format/pixel budgets above apply. Arbitrary remote cover URLs are rejected; legacy URLs use placeholders. Production signed image links retain the existing ≤900-second revocation window.
- Android 注册表新增可选 `touch_pad`、`critical_startup_paths`。它们属于精确注册表摘要；旧注册表默认无屏幕手柄，旧启动关键文件只有既有 configuration 角色校验。更新候选须重新构建并记录真实库与注册表身份，不把新声明嫁接到旧 APK。
  Optional registry flags are part of its exact hash. Old registries default to no screen pad and retain existing configuration-role quick hashes. Rebuild exact candidates and record real library/registry identities; do not relabel an old APK.
- 本地 Room 仍为 4，无破坏性升级；能力记录、清理回执、加密反馈草稿各自是可重建的附加记录，不清空数据库。暂存与恢复日志格式保持兼容；未知恢复材料保留，不以“临时文件”名义全删。
  Room stays at 4. Additional capability/cleanup/encrypted draft records do not reset the database. Existing journals remain compatible and unknown recovery materials remain protected.

## 验证 / Verification

See [execution record](verification/completion-v0.9.0-2026-12-02.json) for actual command outcomes, source and candidate identities. Until that record is completed, checks are pending. Host service/JVM/native/contracts/Android checks cannot replace exact-device G0, touch/insets, audio, lifecycle, performance or deployment tests. The original 75-item ledger and three 360-rule ledgers remain unchanged; old real-game media keeps its original package identity.
