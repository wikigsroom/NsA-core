# v0.10.0 operations · 使用、迁移与后续验收

This is a bilingual implementation/operations manual, not a record of deployment or physical acceptance. 本手册说明本轮已实现的流程与后续操作，不表示已经部署或通过真机验收。Android **0.7.0/code 7**；Room 4、投影 4、ABI 1、存档 schema 1；HTTP 扩展 **1.6.0，59 操作 / 52 路径**。完整约束见 [ADR 0017](../engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md)。

## 玩家路径 / Player flow

1. 安装后进入定稿的 Obsidian 深色竖屏大厅。发现页与搜索页支持全目录查询、条件筛选及分页；累计结果逐项加载渲染，缓存会显示来源、数量与更新时间。缓存说明不等于当前联网授权，下载和启动仍重新核对策略。
   Enter the finalized dark portrait hall. Discover/search support catalogue queries, filters and paged lazy rows. Cached results show provenance, count and update time; download/launch still check current admission.
2. 详情展示已安装版本、目录目标版本、资源空间、限制及适配证据。操作方式分“声明”和“本机逐项验证”；没有逐模式证据时不会声称手柄已验证。未声明触屏的内容在详情和下载确认中提醒准备外接操作设备。
   Details separate installed/target versions, space, limitations, declared controls and explicitly verified control modes. A passing legacy input field alone does not verify every mode. A no-touch declaration warns before download.
3. 点击下载并确认网络/空间条件后建立任务。下载、校验、解包安装、暂停、失败与准备完成分别展示；文件 100% 只是下载字节完成。校验/安装期间仍可确认取消，但不能伪装成可随时暂停。重复点击同一目标定位原任务。通知使用同一阶段名称，并在允许时保留完成/异常结果；关闭权限可继续在 App 查看任务。
   Confirm download, network and space. File-byte completion does not mean verification/installation is done. Cancellation is explicit; pause appears only in queue/download. Duplicate target requests focus the existing task. Permitted completion/failure reminders survive progress-notification teardown.
4. 已安装游戏的主按钮按实际条件显示恢复方案、更新 App、修复资源或继续游戏。只有资源、签名、运行组件和能力检查通过，游戏窗口接管后才横屏。返回大厅恢复竖屏；未写入的即时进度不会被描述成已保存。
   Installed actions reflect block recovery, required App update, repair or continue. The game alone becomes landscape after admission/window takeover. Returning restores portrait; unsaved progress is never claimed saved.
5. 游戏中打开统一暂停菜单，进入“控制与声音”。S17 为竖屏，同一游戏进程继续持有暂停会话。只显示当前组件支持的声音、触屏控制、震动或性能开关；“应用并返回”收到组件确认后保存并回到原会话。取消恢复进入页面时的设置。离开到其他大厅页则取消调整，游戏继续暂停。若组件暂未确认，保留页面供重试/取消。旧组件未声明运行中设置时，只能返回，并在管理页修改下次启动选项。
   The common pause menu opens portrait controls/sound while the same game session remains paused. Only declared switches appear. Apply waits for native acknowledgement, persists settings and returns to that session. Cancel restores the entry snapshot; leaving elsewhere keeps the game paused. An acknowledgement timeout retains the page for retry/cancel. Older undeclaring modules expose next-launch settings only.
6. 图形准备说明区分随内容准备的资源和可重建本机缓存。只显示实际观测的等待、创建、复用、重建或无需缓存及字节量。它不是帧率、命中率或可玩性证明。清理本机缓存不删除游戏存档。
   Graphics preparation distinguishes prepared content from rebuildable local cache. Actual state/bytes are not FPS, cache hit ratio or gameplay acceptance. Cache cleanup preserves saves.
7. 管理页清理旧版本先预览版本、文件量及将失去的回退选项，确认时再次核对。当前版本、保留回退版本、存档与备份引用受保护；引用不明确时停止清理。回执如实记录部分失败、残留未知和重新测得的可用空间。导入不支持的存档格式时保留原存档，可更新 App 或重新选择；新的选择操作不接受旧选择器回调。
   Old-version cleanup previews versions, bytes and lost rollback options, then rechecks. Active/fallback/save/backup origins are protected. Ambiguity stops cleanup; partial failure/unknown residuals remain visible. Unsupported save schemas preserve saves and offer App update/reselection using a fresh picker identity.
8. 反馈按服务地址和游戏保存加密草稿。提交中冻结编辑；离开、返回、隐私页或通知跳转前可保留草稿。已经提交但结果不明时保留原请求标识和附件引用重试；超过安全重试窗口先核实受理结果。离开后返回的回执仅提醒，不强制跳回，也不会清掉较新草稿。
   Encrypted feedback drafts bind endpoint/game and revision. Submission freezes editing. Leave/back/privacy/notification navigation protects drafts. Uncertain retries retain the exact original body/key/attachment; the 23-hour safe window remains. Late receipts cannot redirect a departed page or erase newer text.

## 服务升级 / Service migration

本轮没有操作生产服务器。部署位置仍由用户后续提供。以下步骤由部署负责人在批准的维护窗口执行，不在开发机自动运行。
No production server was operated. The deployment destination remains user-deferred; these are operator steps for a later maintenance window.

1. 保留数据库、对象、签名/撤销及审计的正常备份；继续应用 v0.9.1 signer 只读游戏声明权限迁移。扩展 1.6.0 仅增加可选逐输入模式证据和客户端可选能力，不变更已有操作编号。旧证据无 `input_modes_tested` 时保持“未逐项验证”。
   Preserve normal data/key/audit backups and the v0.9.1 signer read-policy migration. The additive extension retains operation identities; legacy evidence is not retrospectively promoted.
2. **S3 切换必须停发旧上传授权。** 排空旧实例、正在进行的完成请求及对象复制；确认最后一条旧授权已到期，并留足时钟误差。原授权最长 900 秒，不能只切换代码后马上把旧 final key 当成不可变。检查旧已验证对象的完整大小/哈希；任何不匹配内容暂停引用与分发并重新上传/验证。未完成旧上传中止后重传。
   **Quiesce old S3 grant issuance and drain old completion/copy requests.** Wait for the last old grant to expire plus clock-skew allowance (up to 900 seconds from issuance). Recheck old verified final-object size/hash; withhold mismatches and re-upload/reverify. Abort/re-upload legacy pending sessions. A code deployment does not revoke old grants.
3. 新上传 URL 只能写 `uploads/<object_id>`，分片也相同；API 完成接口持有修订号后复制到最终 object ID，完整回读通过才允许后续发布。对象服务验收至少包含旧 PUT 重放不改 final、错误回读拒绝、分片完成回包丢失后重试、并发完成只允许正确修订、超过 5 GiB 的提供商复制与中断恢复。主机内存替身用例不代替这些实际提供商验收。
   New client grants write staging only; the service claims the revision, copies to final and reads it back before verification. Actual provider acceptance must cover replay, corruption, response-loss retry, competing completion, >5 GiB copy and interrupted recovery. In-memory host tests do not accept the provider.
4. 对象生命周期只覆盖 `uploads/` 暂存前缀及过期未完成分片；清理期限须超过 24 小时上传会话并留出活跃复制/回读/重试余量。不得将相同过期策略套到 final 对象。确认生产凭据拥有暂存读写、final 复制写与回读权限，客户端保持短效、单对象授权。
   Lifecycle cleanup covers only expired staging/incomplete multipart data, after the 24-hour session and copy/readback/retry margin. Never expire final objects with that rule. Validate service-side staging/copy/readback permissions; client grants remain short-lived and object-scoped.
5. Android 无 Room 迁移。静止会话恢复时，仅识别且未被签名索引声明的旧 PPE1 缓存移出安装包目录；不识别的残留保留并进入原有修复流程。GPU/驱动/系统/内容或组件变化会建立新的缓存键。不存在缓存丢失导致玩家存档被替换的路径。
   No Room migration. Reconciliation moves only recognized unsigned legacy cache records while stopped; unknown residues remain for existing repair handling. GPU/driver/OS/content/module changes create a new cache binding and do not replace player saves.

## 暂缓验收清单 / Deferred acceptance

真机仍需逐候选执行：双原创同 APK 的 G0、独立进程/数据/存档回读、暂停竖屏 S17 应用/取消/同会话返回、主进程重连、音频焦点与静音、手柄拔插/触屏切换/多设备、通知权限及 UIDT/FGS 结束后的结果、长列表性能与设备能力探测重评、真实旧缓存/坏缓存/驱动变化、旧版本保护/过期确认/部分清理、坏备份重新选择和反馈离开后的回执。内部 BotW 单独记录，不能用原创游戏结果替代。新的截图、录屏、GIF 只能来自标明 APK/commit/设备/日期的实际测试。现有 2026-11-07 素材保持历史身份。

Physical acceptance must cover scoped two-original G0, process/data/save isolation, paused portrait S17 apply/cancel/same-session return, main-process reconnect, audio focus/mute, controller detach/touch/multiple devices, notification permission and scheduler teardown, list performance/probe refresh, real corrupt/legacy/driver cache handling, old-version preservation/stale confirmation/partial cleanup, invalid save reselection and late feedback receipts. Private BotW has separate acceptance. New media requires actual candidate/commit/device/date attribution; 2026-11-07 captures remain historical.

公网部署另验 HTTPS/OIDC、PostgreSQL 角色与并发、S3 提供商及分发、签名服务、备份恢复、监控与运维；本轮不声称其完成。75 项账本及三套规则验收原样保留。
Public deployment separately requires HTTPS/OIDC, PostgreSQL roles/concurrency, actual S3/delivery, signer, backup/recovery and operations acceptance. All existing delivery/rule ledgers retain their statuses.
