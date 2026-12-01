> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# NFR-10 — 日志、诊断、留存与运行可观测性

审查日期：2026-12-02。固定源码：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。范围为 NFR-10 全部四条规则及其生产调用链。仅阅读源码、规范与既有测试；未运行测试、构建、探针、设备/USB、部署、浏览器或虚拟环境。未修改程序、规范或验收状态。

> 有下载、准备、启动、运行和返回大厅各阶段的日志与指标；记录错误码和精确版本组合。设备本地日志默认滚动上限 50 MiB / 7 天，诊断服务默认保留 30 天；数据地区与最终保留由 DEC-09 冻结，实际删除需有记录。
>
> — `docs/product/data/requirements.json:L3537–L3555`；`docs/product/产品需求细则.md:L1473–L1484`

**总体判定：partial（源码，high）；不是部署或真机验收结论。** 有限量日志、白名单诊断、30 天到期对象删除和最小成功删除记录，也有 API/worker 基础健康摘要。仍缺少完整的留存维护失败可观测性及历史尝试审计；部分下载错误码在持久化时退化为显示文本。DEC-09 和最终地区尚未冻结属于用户已暂缓的部署输入，不计为程序缺陷。

## 逐条规则

| 规则 | 逐字要求 | 源码判定 | 证据与限制 |
|---|---|---|---|
| NFR-10.01 | 关键日志带 request/task/install/session 与精确版本信息，错误码稳定且可分阶段统计。 | partial，high | task/install/session 与 manifest/runtime context 真实存在；HTTP 有 request_id，原生事件有 session/generation/seq。D01 给出下载错误码经过 catch 后仅留文本的具体调用链。阶段历史/统计和上传诊断关联身份不完整，不能笼统声称全部阶段无日志。 |
| NFR-10.02 | 默认本地滚动上限 50MiB/7天，上传诊断30天；到期清理可配置并审计，不能永久无限增长。 | partial，high | 本地 10 MiB 旧日志 + 40 MiB 当前日志、7 天维护清理、诊断 30 天 TTL、独立 30 秒维护均已实现。删除成功保留 expired/updated/revision，属于最小完成记录。D02 是维护失败无记录/不可监测；完整历史审计与运维配置能力另列边界，不把“没有 Audit 行”误写成“成功没有任何记录”。 |
| NFR-10.03 | 诊断包默认≤10MiB，剔除敏感路径、签名查询、凭证、存档和原始程序。 | implemented，high（当前生成/接受路径） | Android 只生成 app_version、能力和有限任务状态白名单，预览同一 ZIP；不打包原始日志/目录。服务端 ≤10 MiB 声明与回读校验，内部诊断 JSON 再限 1 MiB 且 schema 禁额外字段。原始日志也有完整记录过滤。未做实际上传或恶意归档动态测试。 |
| NFR-10.04 | 日志策略及服务数据地区在部署前按 DEC-09 确定，运营默认值修改经变更记录。 | undecidable：部署前决策待完成；不计当前程序 bug | `defaults.json:L68–L73` 明示地区未决；PRD 决策表给出责任与“服务部署前”。ADR/CR 规则存在。没有进行实际部署，也没有证据可证明已冻结生产地区/最终保留或发生未记录修改；不能要求本轮虚构决策，也不能据此声称已通过生产门槛。 |

该需求在机器清单中仍是 `not_accepted`（`requirements.json:L3570`）。本审查不提升或降低任何验收记录。

## 已追读的完整链路

### 1. 本地日志默认限量与清理

- `android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:L177–L202`：启动前 `trimSessionLogs(10 MiB)`，按 session UUID 建独立 logs 目录，持久 runtime context 包含 App 运行所需的 game/release/slot、library SHA、core revision、profile、module Build IDs 和 manifest SHA。它没有把整段私有 context 直接上传。
- `nxnative/dm/android/hall_adapter.c:L31–L78`：原生 stderr 经有界管道和日志过滤器流式排出。每个文件最多 10 MiB，`log.txt` 到 `log.3.txt` 最多四个；轮转先移除最旧项。旧日志先缩到 10 MiB 与当前最多 40 MiB 共同构成 50 MiB 的正常路径预算。
- `android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:L364–L372`：按修改时间排序，在总量超过默认 50 MiB 或超过 7 天时删普通日志文件；排除 symlink。调用点为初始化 `L130`、启动前 `SessionController:L181`、会话确认结束后 `SessionController:L311–L315`，以及 `MaintenanceWorker.kt:L14–L28`。
- `HallRepository.kt:L131` 注册 12 小时周期维护。`MaintenanceWorker` 取得 TransferLease，初始化后在 operationLock 内，确认无运行 session/RuntimeLease 才清日志，避免与活跃写入混用。Android 实际执行时机由系统决定。
- `docs/engineering/decisions/0005-client-guardrails-and-cache.md:L15` 明确：7 天删除发生在维护机会，不是到期时刻唤醒/强删活日志。不能将手机休眠超过七天但没有维护机会直接报告为当前实现违反即时删除承诺。
- **边界：** `trimSessionLogs:L371` 删除返回 false 时只不扣减 total，没有持久化该次失败或告警；普通清理能限量不等于在文件系统长期拒绝删除时也已完成限量。没有在本轮制造失败，也不声称手机已超过 50 MiB。该观察并入 D02 的清理结果可观测性，不另造一个已发生磁盘增长缺陷。

### 2. 诊断选择、白名单、上传与只读访问

1. `ui/HallApp.kt:L579–L604`：本次附加诊断默认 false，玩家选择后先 `prepareDiagnostic`，完整预览本次附件，再确认；取消只删该临时文件。普通纯文字反馈不会自动附日志。
2. `HallApp.kt:L608–L614`：仅生成一个 `diagnostic.json`，含 `BuildConfig.VERSION_NAME`、`repository.capability()`，以及最多 100 个任务的 state/bytes/failures。没有读取 `sessions/logs`、save、游戏程序或自由目录；不是先搜集敏感原文再用字符串替换。
3. `data/DeviceCapabilities.kt:L19–L31`：API/ABI/page size/RAM/GPU family/Vulkan/features，以及对 driver marker+Build.FINGERPRINT 做 SHA-256 的摘要。原始 fingerprint、路径、URL、token 不进入 report。当前输出是受控的能力摘要，不包含用户输入的任意诊断字段。
4. `HallApp.kt:L617–L625`：上传前重验附件 SHA，保证与玩家预览的文件一致；请求 upload grant → 上传该 ZIP → complete → 返回真实 upload_id，finally 删除本地已提交附件。`HallApp:L327–L334` 再将 upload_id 附到真实 feedback 请求，成功后显示工单。
5. `services/catalog/app.py:L279–L295`：分配前要求声明 ≤10 MiB；pending 上传 15 分钟过期。complete 检查 owner、state、expiry、实际对象 size/hash 与声明相等，再验证归档内容，登记 verified 和从首次成功 complete 起算的 30 天 retention_until。重复 complete 返回原 retention_until，不延长留存。
6. `services/catalog/diagnostics.py:L9–L25`：支持当前 ZIP 与旧 gzip，但都只允许一个 ≤1 MiB 的 strict JSON report；ZIP 必须仅有名为 diagnostic.json 的项、非加密。`operations-extension.schema.json:L37–L92` 对顶层和 transfers 项都禁额外字段，任务最多 100 条，不允许加入 token、日志、save 或原始程序字段。10 MiB 是接受的压缩包上限，1 MiB 是其中 report 的更严格边界。
7. 本地开发对象传输 `app.py:L656–L683` 按 grant 身份和声明最大字节流式接收；生产对象传输交 S3 presigned URL。这里不把 complete 的 ≤10 MiB 接受检查夸大为已验证所有 S3 接收端都配置了上传前物理流量限制，后者属于对象服务部署约束。
8. `app.py:L296–L303` 仅允许同安装已 verified 的诊断关联工单；`L339–L349` 再按 support/项目范围、verified 与 retention_until 限制访问。即使物理清理暂未完成，留存已结束的普通管理读取入口仍拒绝访问；不能把“对象字节尚未清理”扩大成“过期后任意人仍可经 API 读取”。

### 3. 日志脱敏

`nxnative/dm/android/log_privacy.h:L6–L40` 以完整有界记录缓冲，识别 token/authorization/password/keys/URL/绝对路径/UNC 等敏感标记；敏感或超长记录整体替换，不输出部分原文。跨 pipe.read 拆开的敏感标记仍在同一记录中处理。`hall_adapter.c:L57–L63` 和 `android/app/src/main/cpp/bootstrap.c:L67–L77` 共用该过滤器。

这是本地原生日志的防护；当前诊断生成器根本不上传这些原文。不能因为过滤器采用有限标记就断言当前 diagnostic.zip 已泄露任意未列出的凭证，也不能因为它通过源码检查就宣称所有未来新增日志/字段都已被覆盖。

### 4. 到期删除、最小成功记录与工作循环

- `services/worker/main.py:L153–L162` 遍历 diagnostic，使用 retention_until，未完成上传则退回 expires。到期且未 expired 才删除；先 S3 delete_object 或 local unlink(missing_ok)，后 `change(...,'expired')`，最后 `L176` 提交。
- **成功存在持久记录：** `catalog/db.py:L56–L64` 的 change 写 state、revision+1、updated。diagnostic 行没有被删除，因此对象 ID、owner、原 TTL、原摘要/大小和 expired 状态仍在；updated 可作为本次成功登记的完成时间。没有依据把该路径写成“成功实际删除无任何记录”。本地对象已不存在的幂等 unlink 也能正常登记 expired。
- **不是跨存储原子提交：** 若对象删除成功而 DB 随后失败，当前行仍可重试；unlink(missing_ok)/按 key 删除具备正常幂等方向。源码不能保证 S3 版本化桶的历史版本字节也已被物理销毁；具体 versioning/lifecycle/对象锁策略未获部署信息，不以未知配置构造已发生删除失败。
- `MaintenanceLoop:L186–L197` 每 30 秒独立执行 maintenance，避免验证大任务长期占用主循环使清理饥饿。它捕获全部 Exception 后重试。旧“只有无任务才清理”的问题没有在当前分支复报。
- `main.py:L200–L211` 的主 worker 循环单独 record_heartbeat，然后 run_once；正在处理长任务时 `Lease:L20–L45` 为 operation 续租。二者证明主 worker/验证作业存活，不证明 retention 线程成功。

### 5. health/metrics 的真实能力

| 入口 | 实际检查 | 不能据此推断的能力 |
|---|---|---|
| `/healthz`，`catalog/app.py:L715–L720` | 打开 DB 连接并 SELECT 1，返回 API mode/status | 没检查清理成功、到期对象、队列、签名或对象读取。不能拿健康返回当 30 天删除已经履行的证明。 |
| `readHealthSummary`，`app.py:L404–L413` | 最近 300 秒目录请求 5xx 比例、failed/pending operation 数、主 worker 心跳或运行验证 lease、签名文件存在、Objects.available | 没有 retention last_success、last_error、失败次数、过期待删除数量/最老逾期时长。failed_jobs 统计的是 verification/admin operation，不会自动包含 MaintenanceLoop 异常。 |
| `Objects.available`，`storage.py:L24–L31` | S3 head_bucket 或本地对象根存在 | bucket 可达/存在不等于允许 DeleteObject，也不证明读回或删除成功；没有读/写/删延迟指标。 |
| `worker_heartbeat`，`worker/main.py:L178–L183` | observed_at 和 active；主循环更新 | 不含 maintenance 状态。heartbeat 为真而清理失败是源码允许的状态。 |
| 日志/运行状态 | 原生有 session/generation/seq/monotonic elapsed，Room 有 task/install/session 和 manifest/context | 当前记录状态和身份不能自动替代完整阶段时长、成功率、错误码分布。未发现全阶段统计管线，但本报告仅以 D01 具体错误持久化缺口作确认项，不把泛化指标愿望另列新 bug。 |

管理摘要有鉴权（`app.py:L405`），并非全部指标匿名公开。运行监控/告警最终如何接入生产，需要部署方案补证，源码未部署不能自动算产品故障。

## D01 — 下载错误码在持久化及诊断中失去结构化分类

**P2；源码链置信度 high。** 对应 NFR-10.01。范围限定为下面实际调用，不泛指所有日志或全部原生阶段没有错误码。

**可核实调用链：**

1. 下载任务 `TransferRunner.kt:L123,L171–L173` → `HallRepository.grant:L217–L219` 请求 compatibility 与 `/v1/download-sessions`。
2. 若发行在该时点已阻断，服务 `services/catalog/app.py:L250` 抛出稳定 `RELEASE_BLOCKED`；统一错误响应 `L648` 保留 code/message/request_id。`Api.send:L138–L141` 正确解析 code，形成 `ApiException(code, 本地化文字 + request_id, status, retryAfter)`。这是已实现的稳定协议码和请求关联，不能声称服务端未定义错误码。
3. `TransferRunner.run:L48–L54` 捕获 Exception 后，仅将 `error.message` 传给 `dao.transferFailure`；虽通过 type/status 判断 retry/permanent，但没有保存 `ApiException.code`、稳定 phase 或独立 request_id。
4. `Database.kt:L12–L15,L44–L45` 的 TransferRecord/SQL 仅保存 error 字符串。对 RELEASE_BLOCKED，message 来自 `Api.kt:L140` 的中文显示文案，原 protocol code 没有独立字段。请求 ID 在文字里保留，是部分关联保护，不等于可按稳定错误码统计。
5. 本地协议错误也只有文本：`TransferProtocolException:L12` 不含 code；range/identity 等分支 `L23–L44` 直接给显示文字。最终走同一持久化路径。`prepareDiagnostic` (`HallApp:L611`) 又只取 state/bytes/failures，连这段错误文字/请求 ID、task/game/release ID 和版本引用都不进入附件；schema 同样不允许额外这些字段。

**影响：** 任务失败后的支持排查不能从当前诊断附件识别确切任务、内容/模块组合和协议错误类别；现有健康摘要也没有这些客户端阶段的稳定错误分布。保存在本机 Room 的 task/manifest 可以在本机调试关联，不能替代用户主动提交的可分析报告。没有证明下载行为或玩家存档因此损坏。

**已尝试反证：** HTTP code/request_id、native fatal_error、Room manifest/runtime context 均真实存在；据此收窄发现为“跨 catch/持久化/诊断的分类信息丢失”，而非错误码全无。不能通过把本地化字符串当 enum、或假定事后人工查询私有数据库，宣称已经满足可分阶段统计。

**最小后续验证建议（未执行）：** 独立临时 Room/API fixture 返回 RELEASE_BLOCKED 和另一稳定错误码，走实际 TransferRunner catch，核对事件/记录中 phase、task/release/manifest、request_id 和 code 能保留且诊断白名单按已同意范围可携带。不要将 token、路径或原始日志作为补救字段。新增字段须同步 schema、迁移与旧消费者。

## D02 — 留存维护失败没有独立的可观察结果

**P2；源码链置信度 high。** 对应 NFR-10.02，补充工程约束为 `docs/engineering/06-services-api.md:L105–L107`：后台作业有明确状态/attempt/error，诊断清理逾期可告警；`05-data-state.md:L121` 要求删除结果对账。本项没有断言实际部署已经发生删除失败或任何数据确实超期。

**条件与结果：**

- 若过期对象的 local unlink 或 S3 delete_object 在 `worker/main.py:L160–L161` 抛异常，执行不会到该对象的 expired change 或本轮 commit；普通 session 退出回滚尚未提交变更。下一轮会继续重试，但 `MaintenanceLoop:L194` 完全吞掉异常，没有安全错误类别、attempt/last_attempt/last_success 或 cleanup operation 记录。
- `record_heartbeat` 位于主循环而非维护成功路径；只要主验证循环正常更新，`readHealthSummary.worker_ready` 可以为 true。存储 bucket 即使可 head，也可以拒绝删除，health summary 不含相应指标。`/healthz` 也只 SELECT 1。
- 因此 API 操作者无法从当前健康摘要区分“无待清对象”“正在成功清理”“不断失败重试”；已有 failed_jobs 和目录 5xx 不能补偿。过期诊断行虽然仍带到期时间，可离线查询发现 overdue，但当前没有把它作为摘要/告警或失败尝试历史输出。
- 若一个到期对象持续失败，当前单次 maintenance 函数会在该异常处退出，后续 diagnostic 和后面的其他 TTL 清理本轮也不执行；独立 30 秒循环修复了与验证任务竞争的饥饿，却没有隔离单对象删除失败。仅作为条件性影响记录，不声称本轮观测到任何实际阻塞。

**成功记录与历史审计必须分开：**

| 证据层次 | 当前情况 | 结论 |
|---|---|---|
| 最新一次成功登记 | diagnostic.expired + updated + revision + 保留 payload/object_id | 已实现最小持久完成记录，不能报告为“没有删除记录”。 |
| 各次尝试/失败/恢复的历史 | `maintenance` 无 operation/Audit/专属记录；`change` 无自动审计 hook，`db.py:L56–L64` 仅改 Record | 没有完整尝试历史，无法回答曾失败多久/几次/何时恢复。与成功记录缺失是两种判断。 |
| 运营可见告警数据 | summary 只读验证 operation 和主心跳，无 cleanup overdue/failure | 失败可观测性缺口成立；实际告警供应商/通知目标仍留待部署，不默认发送外部消息。 |

`catalog/db.py:L25–L33` 确有 Audit 表，`Platform.audit:L95–L98` 记录管理动作；没有任何数据库更新 hook 自动把 expired change 转成 Audit。维护函数没有调用它。此处按源码区分“存在 Audit 基础设施”与“留存删除完整历史已接入”，不因表存在就推定已覆盖，也不强制实现必须恰好使用这张表。

**最小后续验证建议（未执行）：** 在独立临时库和虚假对象适配器中注入一次删除失败、随后成功，核对 failure/attempt/result 安全记录、overdue/last_success 指标和 expired 完成时间；验证原始异常中的 endpoint/credential 不会写入日志。另造第一个对象失败、第二个可删的样例，检验批次是否可按对象隔离。无需真实诊断或玩家数据。

## 配置、审计与 DEC-09 的边界

- 默认值有真实实现：`defaults.json:L68–L73` 为 50 MiB/7 天/30 天；代码采用同样默认。当前服务 `app.py:L294` 写死 30 天，本地 days 写在 `HallRepository:L368`，`Settings` 和 `production.env.example` 没有单独留存参数；trimSessionLogs 的 maximum 是方法参数。按部署配置在线调整留存尚无入口，但可以经过 ADR/CR、同步消费者后改变工程默认。**不把待冻结的最终数值或地区算成当前程序 bug，也不把它假报成已支持运营热配置。** 生产冻结前应明确配置方式和已上传对象使用旧/新策略的迁移规则。
- PRD `游戏大厅二次开发需求说明书.md:L398` 将 DEC-09 定义为云预算、日志保留、地区和服务目标，期限为服务部署前；开发计划 `L206,L214,L218` 给责任人与变更记录字段。`08-quality-governance.md:L9,L14` 要求默认值变更通过 ADR/CR 并同步消费者/测试/说明。
- 用户已明确暂缓实际部署并后续提供位置。本轮没有读取或推断真实云区域、对象版本化策略、外部日志平台保留，也没有写任何“已批准/已部署/已超期”的判断。`.04` 是未到/未证实的部署放行条件，不用于阻止无依赖开发。

## 搜索、反证和未执行范围

成功检索并追读：

- `trimSessionLogs|50.*1024|retention|7.*24`：本地 trim、四文件 native writer、初始化/启动/结束/周期调用者；ADR0005 的维护机会边界。
- `diagnostic|prepareDiagnostic|uploadDiagnostic|DiagnosticReport`：UI 选择/预览、附件 digest、API grant/complete/feedback/access、白名单 schema、ZIP/gzip validator、Object read/size_hash/传输。
- `maintenance|MaintenanceLoop|retention_until|worker_heartbeat|worker_ready|readHealthSummary|healthz`：独立线程、主循环 heartbeat、verification lease、TTL 删除、摘要、管理员显示入口。没有找到留存 last_success/last_error/overdue 或失败 operation 的补偿记录。
- `Audit\(|logging|logger|@event|after_update|after_delete`：Audit 只由管理动作显式写；db 的 event 是 SQLite 连接配置，没有 Record change 自动审计。维护异常未被其他 logger 接收。
- `error_code|request_id|ApiException|TransferProtocolException|transferFailure`：服务 code/ID、Android 解析、catch 落文本、SQL/diagnostic 丢失分类的完整路径。
- `DEC-09|data_region|uploaded_diagnostic_days|CR-|变更记录`：默认、责任/期限、配置模板、ADR/CR 约束。未发现可据以宣布生产地区已冻结的记录，也不要求在用户暂缓部署时补造。

既有测试只读：`services/tests/test_diagnostic_boundary.py:L14–L59` 覆盖未知字段/额外文件/路径、ZIP/gzip、大小、owner/scope、重复 complete 不延期；`test_security_distribution_round.py:L201–L233` 是回执 TTL/并发删除，不能替代 diagnostic 失败审计验证。本轮没有执行它们。一般 rg 输出截断或猜测目录不存在的调用随后以明确文件/较小编号范围补读；不把搜索错误当不存在证据。

未核实：全部其他需求、精确 APK 与源码一致性、真实手机 50 MiB/7 天执行、真实 S3 删除/版本/lifecycle、云日志/备份保留、生产地区、外部监控与告警实发、真实故障/恢复结果。只读审查不证明正式服务可用或实际删除已经成功/失败。
