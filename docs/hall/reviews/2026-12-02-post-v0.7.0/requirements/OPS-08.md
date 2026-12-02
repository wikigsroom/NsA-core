# OPS-08：v0.7.0 后四条规则复核

审查源码 `138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`；产品源码 `2cd581af9156dd66da65caad1b9d604884c65725`。2026-12-02。只读程序与规范，不修改验收状态。完整逐规则证据、调用链、搜索范围、反证条件见同目录 `OPS-08.json`。以下四项是待独立反证的 P2 候选。

| 规则 | 源码判断 | 已有实现与剩余问题 |
| --- | --- | --- |
| OPS-08.01 六类结果分别统计 | partial | 独立默认关闭开关；transfer/hash/install/launch/runtime/cancel 的真实事件、受控上报和面板已接通；重新同意时事件冲突可能阻断批次（F01），已知安装的启动预检失败被丢弃（F03）。 |
| OPS-08.02 续签、Range、可用性、重试、空间和负责人 | partial | 服务授权/续签 HTTP 计数独立于客户端样本；Range/retry/storage 事件、源站 GET/Range 探针、持久告警和 oncall 后台路由存在；错误 206 可留下 Range 成功统计（F02）。真实 CDN 路径和外部通知待部署。 |
| OPS-08.03 精确版本和支持设备分组 | partial | 按 release、已登记 App versionCode、受控设备桶和来源分组，精确 APK 哈希留受限原始记录；已识别发行的服务续签失败却丢失 release 分组（F04）。 |
| OPS-08.04 样本和窗口，不提前宣称月达标 | implemented（源码展示范围） | 配置 300 秒与实际覆盖、样本数、当前进程身份、容量截断分开显示；自愿样本和授权请求分母有明确说明；没有月度达标断言。 |

规范依据：`docs/product/产品需求细则.md:1286–1289`；ADR 0014 `:19` 明确独立同意、去重、分母分离、受控分组和部署告警边界；完整批次 `docs/hall/completion-round-2026-12-02.zh-CN.md:48–56` 固定当前口径。设备和部署按用户指示暂缓，不将这些暂缓记成代码遗漏。

## F01 · P2 · 关闭再开启统计可生成与服务器冲突的旧事件

前提是开启统计时，某次任务的 `transfer/started` 已上传；随后关闭再开启，同一安装身份的同一个任务因网络/空间条件等待而自动重跑，`commandGeneration/failures` 保持不变。关闭操作删除 `usage-%`，包括 `usage-seen`；重新记录会产生相同事件 ID，却带新的 `Instant.now()`。见 `UsageObservations.kt:20–26、41–60、66–81`。`TransferRunner.kt:45–49` 的 Interrupted 路径和 `TransferWorker.kt:24–28` 允许这种同次重跑。

服务 `metrics.py:62–67` 正确要求同 ID 内容不变，因此拒绝该事件；`app.py:721–748` 使整批不提交并返回 422。客户端仅在成功收据后删除记录，冲突行会继续占据上传批次，连累同批有效记录。

最小探针执行真实 `catalog.metrics.accept`，只用原生 Python 和内存 SQLite：首次 accepted=1；原样重发 duplicates=1；只改变 `occurred_at` 则拒绝；“新事件 + 冲突事件”整批回滚，原始记录和累计计数仍均为 1；单独上传新事件成功。记录见 `../probes/ops08_dedup_probe.json:8–39`，脚本在同目录。Android 开关与调度只是源码推导，未在手机执行。普通原样离线重传、默认未同意和无权访问后被丢弃的事件均不属于此问题。

## F02 · P2 · 错误 206 先被统计为 Range 成功

`TransferRunner.response:133–146` 只看状态码就记 `range/succeeded`。实际下载稍后在 `perform:204–213 → TransferProtocol.range:38–45` 检查 Content-Range；错误偏移/总长度会抛 `HTTP_RANGE_MISMATCH`，随后 catch `:51–59` 记录 `transfer/failed`，没有更正 `range/failed`。服务聚合 `metrics.py:80–102` 和面板 `admin/app.js:33–36` 不按错误码还原 Range 分类。

所以这是 OPS-08.02 的统计错误，实际资源仍被严格拒绝；独立源站探针也会校验 Content-Range 后才判 healthy。既有 `TransferBoundaryTest.kt:25–32` 已将错误 206 定义为协议拒绝；本轮只读该测试，没有新做网络故障注入。

## F03 · P2 · 已知安装的启动预检失败不进入启动失败统计

选择已有 activeRelease、资源和策略有效但运行空间不足的安装时，`HallRepository.preflightUnderOperationLock:355–372` 已解析精确 install，随后可在空间检查失败。`SessionController.beginLaunch:166–180` 此时尚未创建/赋值 session；异常 `:209–210 → finish:315–320` 因无 session 传空 release。`SessionDiagnostics.kt:79–89` 虽映射为 launch/failed，`UsageObservations.kt:41` 又因空 release 返回。

即使玩家已同意且联网，该已知版本的启动失败仍不可能上报。未知游戏、尚无安装或坏 ID 不列为此发现。局部诊断持久化确实存在，但没有后台消费者把这次缺失的 release 补回聚合。全链是源码证据，未运行低空间手机场景。

## F04 · P2 · 已知发行的续签失败落入空发行分组

`app.py:287–291` 可对本人已有的下载会话读出精确 release，然后因阻断/权利失效拒绝续签。`request.state.metric_release` 唯一赋值却在 dispatch 成功之后 `:721–723`；失败返回不会经过它。middleware `:656–662` 因而记 `server/url_renewal/failed/release_id=''`。

`metrics.summary:90–102` 将空 release 视为全局；精确 release 行缺少这些失败，受游戏范围约束的运营还看不到空发行行。全局授权告警仍可计入它们，但不能恢复故障版本归属。此项只讨论经过认证、可信 download/release 已建立的错误路径，不要求为未知/恶意请求猜版本，也不要求服务请求获得客户端设备标签。未执行线上授权请求或计算生产故障率。

## 已走通的共同链和边界

隐私页 `HallApp.kt:343–344 → UsageObservations.consent/resume/schedule:20–37`；下载 Worker/JobService `→ TransferRunner → transfer/record → Room Fact`；会话 `SessionController → SessionDiagnostics → record`；上传 `UsageObservationWorker → flush → Api.request/send → /v1/observations → endpoint 的契约/身份/限流/幂等/事务 → metrics.accept → OperationalCounter → readHealthSummary → metrics.summary → admin.metricTable`。本地队列 128 条/256 KiB，去重 4096 条/7 天；服务原始记录 100000 条/7 天，维护调用实际删除。

可用性链是 `worker MaintenanceLoop:241–252 → operations_health.maintain → probe:23–58 → Platform.signed_url:95–102 → Objects.presign:85–86 / 本地封装 URL → urllib transport:16–20 → GET/hash/Range/ETag → durable probe → alerts → health-summary`。这是实际 HTTP 传输实现，不只检查 bucket HEAD；本轮没有运行公网传输。对象限 2～65536 字节，不接受任意探测地址，未配置显示 unconfigured；它不能代表 CDN 边缘、手机网络或大包完整交付已验证。

`alert-rules.json:2–10` 定义 300 秒至少 20 次授权/续签、失败比例≥5%，连续两次探针失败、心跳超过 120 秒、连续三次清理失败；owner_role=oncall，notification_mode=operations_dashboard，external_route_status=deployment_required。`operations_health.py:61–91` 保存 open/resolved 状态。阈值适用性、实际接收人、外部通知和演练未验收。

目录 `app.py:82–85、457–475、647–655` 只统计当前进程最多 10000 次请求的短窗 HTTP 结果；实际覆盖是留存样本跨度。`metrics.summary:100–103` 明确 server_received_minute、自愿来源和不能估计全体用户成功率。固定设备桶与受限 APK 明细是 ADR 明定的控制，不把低基数设计本身报为缺口。默认未同意、离线延迟或有界丢样也不被当作分母错误。

没有运行 USB/adb、浏览器、Docker/WSL/VM/模拟器、部署、外部消息或完整测试套件，没有改程序或执行 Git 操作。只新增此审查与一个隔离探针。没有真实月度观察、生产 p95、CDN 可用性或当前 APK 验收结论。可选上报持锁等待网络的性能问题由 NFR-01 复核负责，此处不重复立项。
