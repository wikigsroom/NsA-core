> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# C · 独立 CODE 反证

源码 `e0de62874c0b531a95901fbffb4ae9bc220d6264`；输入仅为 `candidate-group-c.json`、`CHALLENGE_TASK.md` 及实际源码/规范。未读其他反证，未修改 APP-08 报告；未运行测试、探针、签名、存档实验、网络、浏览器、设备或虚拟化环境。

| 候选 | 处置 | 保留边界 |
| --- | --- | --- |
| NFR-06-F1 | retain | 有权限且独立复核后的恢复证据新鲜度缺口；不是未鉴权签名 |
| NFR-06-F2 | narrow | 含斜线 subject 在通常已解码路径下的角色管理可达性；不是普遍拒绝 opaque subject |
| SAVE-05-F1 | narrow | 已初始化进程中残留特定交换状态、且本次补偿成功之后的旧选择；不是普通冷启动或已证实丢档 |
| SAVE-05-F2 | retain | S26 首次进入/显式重查的串行 I/O 优化；不是逐帧执行或实测 ANR |

## NFR-06-F1

**未能否定。** 创建证据确实自动追加至 release（`services/catalog/app.py:533–546`），但独立审核的非空 `evidence_ids` **替换**当前链接（`:621–626`）。因此可先记录 Eold/Eother，再以 `[Eother]` 审核发布，阻断时基线仅含 Eother（`:652–655`）；恢复审核重新选 `[Eold]`。`approvals.py:61–69` 的“新”只排除基线中的 ID，不比较证据创建次序或阻断代次。服务端已有 `Record.created`（`db.py:12–21`），该 resolver 未使用它。`signing/main.py:48–61` 重用相同 resolver，不能弥补此差异。

**有效反证与前提：**创建必须有 qa/admin 契约角色；阻断 oncall/admin、审核 reviewer/admin、恢复 publisher/admin，且全部先通过契约角色检查（OpenAPI:1795–1798,1862–1865,2066–2069,2133–2135；app:703–720）。对象范围也在创建/审核/恢复处校验；权限判定见 `record_access.py:20–39`。审核者仍必须不同于 owner/blocker，且精确 manifest、rights revision、evidence revision/hash、独立有效权利、运行身份及官方 verified 都保留（approvals:14–69）。玩家 manifest/download 仍复查批准及适用性（app:277–296）。因此只保留**旧记录被当成恢复新证据**，不声称任意证据、未修复内容或无权限人员均可发布。

规范直接依据是 ADR 0015:5 与操作手册:39–44 的“newly recorded / new record”，不是仅凭 NFR-06.01 的概括措辞。现有 `test_consistent_recovery_round.py:48–84` 使用阻断后新建记录，未覆盖旧记录先解除链接再选择。仅阅读，未执行恢复或签名。

**检索：**`blocked_revision|blocked_evidence_ids|evidence_ids|created`，`services/catalog/approvals.py`：命中链接收集、基线存在性和 ID 排除；无证据创建顺序检查。`blocked_evidence_ids|blocked_revision|blocked_at|require_release_approval|\.created`，app/approvals/signer：下游仍共用该 resolver。

## NFR-06-F2

**收窄后保留条件风险。** OIDC 使用准确 `claims['sub']` 查询角色并构造 Actor（`auth.py:73–80`）；UI 使用 encodeURIComponent（`admin/app.js:26,53`）。实际路由来自 OpenAPI/extension 合并（`contracts.py:9–13`），再原样注册（`app.py:793–796`）：`/roles/{subject_id}` 与 `/principals/{principal_id}/roles` 都是普通单段参数。以通常 ASGI 已解码路径为前提，`org/Staff-A` 中的斜线仍是分隔符，不能由这些路由表示；没有读取到 body subject 或可逆映射入口。RoleChange 还禁止额外属性（domain.schema:1353–1412）。

**否定过度表述：**endpoint 只验证 request body，未将声明的 path `Id` schema 应用于参数（app:703–710,761）；不能据旧 Id 正则宣称冒号/大写全部被拒。已有 opaque 测试只把登录 actor 换成 `urn:fixture:Staff-*`（test_consistent_recovery_round:52–56），并未通过角色路由管理斜线 subject。角色 handler 的 admin 权限、准确比较、禁改自身、revision 和审计仍完整（app:429–444；auth:41–44,82–85）。初次 host bootstrap 可写准确 subject，但已有 admin 时拒绝，不能用于日常撤销/调整（hall_ops.py:76–101）。

**前提与限度：**必须是实际 issuer 给出含斜线 subject，且管理员需经这些接口管理它；没有证明当前配置存在该格式。依赖锁为 FastAPI 0.121.0 / Starlette 0.49.3 / Uvicorn 0.38.0（requirements-windows.lock:13,39,44），但未读取其 router/URL decoder 源码或执行请求；具体状态码及代理编码行为未验证。将结论限定为**普通已解码路径前提下的表示能力缺口**，不报告现场失败或越权。StaffSubject 与角色 path Id 的规范取舍留给独立规范反证。

**检索：**`subject_id|principal_id|/roles|unquote|:path`，`services/catalog services/admin devtools -g '*.py' -g '*.js'`：找到当前 actor 返回、path-only role handler、两处 UI URL；无 body-based target、二次解码或 catch-all role route。契约实际路径另读 extensions-v1.1:183–274、openapi:2139–2184。

## SAVE-05-F1

**显著收窄；不能以通常中断证明触发。** 首次初始化在 ready 前恢复全部存档（`HallRepository.kt:154–164`）；普通导入异常也立即尝试交换恢复，恢复再失败才向调用者传播（`SaveManager.kt:221–227`）。有效 indexed 新树会保留已选目标，恢复失败本身会阻止 session 创建（`SaveSwap.kt:51–69`；`SessionController.kt:183–188,221–222`）。这些反证排除了“普通冷启动必然选错”“任何导入错误都会错配”等表述。

**剩余源码条件：**同一已初始化进程中，先前错误处理仍留下 indexed rollback journal；其新树不匹配，旧树/恢复阶段可用，且本次 `recoverUnderOperationLock` **成功**。`SaveManager.kt:23–43` 会把 active release 和 previous save index 在同一 Room 事务补偿到 B；但启动已在恢复之前完成 A 的 preflight（controller:178–188），随后仍用 `selection.second.releaseId` 创建 session，用旧 install 建 package/context，而 save_root 是同游戏共享路径（:198–215）。这是锁内先后顺序导致的旧快照，不需要假设并发竞争。

**下游未找到补救，但保护仍在：**最终 `createSessionUnderOperationLock` 检查 idle/policy/代次，不复读 active/group（repository:375–389）；preflight 的 A 必须已通过 ready、签名、slot、最低能力及策略（:404–421）。Game service/Activity 继续核对租约、session/nonce、路径和库身份（GameProcessService:41–67；GameActivity:45–65），并不核对补偿后的 Room active/group。save_committed 守卫核对当前 session/generation/序列，保存组取 session 的 install（controller:253–275），同样不能否定上述旧选择；没有收到真实 native 提交就不会伪造写档。

**不能升格的部分：**未证明正式 UI/真实介质故障能留下所需残留状态，也未证明当前公开双原创发行具备跨组旧版本组合；更未执行 native 读取/覆盖或看到丢档。ViewModel actionLock 阻止正在恢复时开始游戏，但错误返回后锁释放且 ready 未因此撤销（MainActivity:57,69–71）。已初始化 initialize 快路不再执行全局恢复（repository:107–114）；SaveExchange.recover 处理草稿/外部结果，不是全部 rollback swap 的再次全局恢复（:114–141）。因此仅保留**特定残留故障状态下、成功补偿后 active/session 身份可不一致**的条件风险；需要后续隔离故障用例确认可达性，不能登记成已发生静默降级。

**检索：**`preflightUnderOperationLock\(|createSessionUnderOperationLock\(|recoverUnderOperationLock\(`，runtime/data/SaveManager：启动顺序为 preflight→recover→按旧 selection 创建。`compatibility_group|save-index|rollback|activeRelease`，runtime/HallRepository：组读写在 save event/其他操作；最终 session claim 无恢复后 active/group 重验。

## SAVE-05-F2

**保留为优化。** `ContentRollback.kt:26–50` 在 operationLock 内对目录完整 list/filter/sort 后才 take(200)，随后对每个通过本机健康和资源校验的旧版本遍历这些归档。`SaveManager.inspect:155–181` 每对目标/归档重做 ZIP 目录/metadata/SaveFormat/条目集合检查；故 N 个候选归档、T 个通过目标检查的版本可有 `T×min(N,200)` 次 metadata 检查。take(200) 限制选中归档，不能将前置目录扫描/排序说成最多 200 个目录项。

**已排除的夸大：**完整 ZIP 哈希在 source_release_id 匹配之后才算（rollback:45–47），唯一目标 release 不会使同一归档每个目标都重哈希；资源 full check 是每目标一次。UI remember options，只在进入页面/显式重查时加载（HallApp:772–795），并用 IO worker 和 loading UI（MainActivity:57；HallApp:785），不是每次重组或 UI 线程同步执行。已有 2 GiB 归档/展开、8 MiB metadata、10000 文件、中央目录预算与取消感知 hash（SaveFormat:32–60；ZipMetadata:9–45；StreamingHash:9–14）。

前提是本地归档/健康旧版本累积；未测 N/T、耗时、内存、ANR 或原创新游戏的实际规模，不作任意游戏可扩展性承诺。确认阶段完整复验/备份/交换仍必要（ContentRollback:54–80），不能因优化削弱。可评估一次有界 metadata 目录、分页与较短预览锁占用；保留确认时 under-lock 重验。规范的最近 200 个搜索边界见操作手册:48–52，不把 200 本身当缺陷。

**检索：**`listFiles\(\)|nsa-save.zip|take\(200\)|options\(game|olderInstallations|operationLock|sha256Checked`，ContentRollback/SaveManager/HallApp：找到单次 options 调用、目录排序、嵌套检查和匹配后的 hash，无跨目标 metadata 缓存。未运行性能实验。

全部结论均不提升用户暂缓的设备/部署验收；未展开 native 游戏的格式兼容语义、真实 OIDC 配置、代理/ASGI 解码实现或所有文件系统故障序列。
