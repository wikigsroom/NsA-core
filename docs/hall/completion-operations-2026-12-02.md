# Operations and evidence guide / 运维与证据操作手册

[English implementation](completion-round-2026-12-02.md) · [中文实施说明](completion-round-2026-12-02.zh-CN.md) · [ADR 0014](../engineering/decisions/0014-health-admission-signing-and-operations.md)

These are operator procedures for source 0.7.0 / Android 0.4.0. Actual deployment and phone acceptance remain deferred; the commands below have not been executed against production or the user's phone. All private environments, keys, captures and output stay under `.gamedump/Hall/` in the user-selected 游戏移植 workspace. Use native host tools; no Docker, WSL, emulator or VM is required.

以下为后续操作步骤，不能视为已经部署或完成手机验收。示例中的身份、域名、SHA 和时间必须替换为实物记录。源码/桌面配套工具版本、Android versionCode、内容发行、ABI 与签名 key_id 是不同身份，不能互相替代。

## 1. Independent signer / 独立签名进程

Copy `services/signer.env.example` into a private deployment directory and fill it under the signer OS identity. The key must already exist at an absolute path; production never generates it. `NSA_SIGNER_DATABASE_URL` belongs to a separate restricted PostgreSQL role. `NSA_SIGNER_CLIENTS_JSON` maps SHA-256 hashes of service tokens to explicit purposes: `public_key`, `release`, `app_update`, `policy:official`, `policy:internal`. Generate long random tokens privately; never put raw credentials into tracked configuration or command arguments.

签名身份应独立于 API/worker，并独占私钥文件读取权限。数据库迁移使用迁移账户；运行签名进程使用受限账户。DBA 需根据真实角色审阅 [RLS/权限示例](../../services/signing/postgresql-boundary.sql)，确认非超级用户、非表所有者、没有 BYPASSRLS；该文件是部署示例，不会被程序自动执行。业务数据库审批事实本身仍需保护，不能因为私钥隔离就免除数据库与审核身份的保护。

```powershell
services/.venv/Scripts/python.exe devtools/hall_signer.py identity --env-file .gamedump/Hall/deployment/signer.env
services/.venv/Scripts/python.exe devtools/hall_signer.py serve --env-file .gamedump/Hall/deployment/signer.env
```

`identity` outputs only the public document and SHA-256 of its DER public key. Copy the key ID and public-key pin into the API/worker environment. `serve` runs in the foreground, bound to `127.0.0.1:8090` by default; use the operator's native service manager and private HTTPS reverse proxy. Disable public access, enforce network restrictions and inject separate service tokens. The API refuses redirects, mismatched public-key pins, different signed payloads and unavailable providers.

`identity` 不输出私钥。API/worker 填写独立的 `NSA_SIGNER_ENDPOINT`、`NSA_SIGNER_TOKEN`、`NSA_SIGNER_PUBLIC_KEY_SHA256`、`NSA_KEY_ID`，并移除旧 `NSA_SIGNING_KEY`，否则生产启动拒绝。生产 API 只提交用途、已审核对象标识、摘要和请求号，签名进程独立读取已提交事实。worker 校验未审核候选时不请求签名。开发/测试模式继续使用本地开发密钥，与生产隔离。

Production backups use schema 2 and include the signer identity pin, not a private key. Escrow and restore the signer key separately under its OS identity; then verify the same public pin before bringing API/workers back. Legacy local schema 1 backups still require their included local key and can only be extracted into a new isolated directory.

## 2. Schema migration and service start / 迁移与启动顺序

1. Preserve database backups, S3 object versions, old APK identities and media. Stop API/workers for the planned maintenance window.
2. Run the explicit migration under the migration identity. Projection schema **3** adds region projections, catalogue generation and operational counters; it does not invent missing evidence identity fields or rewrite immutable payloads/revisions.
3. Apply reviewed database access boundaries and start the signer behind HTTPS. Check its pin and readiness.
4. Start API/worker with their production environment; run the online preflight only when actual services exist.
5. Confirm real region authority, probe object, alert owners/routes, backup/restore and exact-APK acceptance before opening distribution gates.

```powershell
services/.venv/Scripts/python.exe devtools/hall_ops.py --env-file .gamedump/Hall/deployment/api.env migrate
services/.venv/Scripts/python.exe devtools/hall_ops.py --env-file .gamedump/Hall/deployment/api.env preflight --online
services/.venv/Scripts/python.exe devtools/hall_ops.py --env-file .gamedump/Hall/deployment/api.env start --kind api
services/.venv/Scripts/python.exe devtools/hall_ops.py --env-file .gamedump/Hall/deployment/api.env start --kind worker
```

Android Room remains **4**. Existing installs are not automatically locally healthy, old compatibility evidence is not automatically current evidence, pending bare App-update metadata must refetch the exact authorized envelope, and old `.previous` journals are recovered only after ownership validation. Retain all actual source/APK identities across migration.

## 3. Trusted region boundary / 可信地区边界

An empty rights-region list is unrestricted. A nonempty list requires a trusted edge decision; player locale, ordinary region headers and UI language are never authoritative. Configure a random independent `NSA_REGION_ASSERTION_SECRET` of at least 32 bytes on the trusted edge and API. Strip client-supplied `X-NSA-Region-Assertion` before calculating the server-side result.

受信边缘节点从经过运营方确认的地区来源取得两位大写地区码，按完整 `Authorization` 请求头的摘要签发 120 秒断言，最长 300 秒。断言只对该凭据有效，不能复制给另一安装凭据；凭据刷新后需要新断言。地区来源尚未接入时，非空地区列表隐藏，不使用 locale 猜测。断言秘密不得进入 APK、前端网页或用户配置。

For an edge integration, call `catalog.regions.assertion(secret, authorization, region, seconds=120)` and forward its result in `X-NSA-Region-Assertion`. The API validates purpose, HMAC, credential binding and time bounds. The stdin CLI is available for private integration checks; pipe Authorization from the edge process rather than placing it in shell arguments or logs:

```powershell
# The trusted edge supplies stdin and the independent environment secret.
services/.venv/Scripts/python.exe devtools/hall_region_assertion.py --region TW --seconds 120
```

The API applies rights/region to catalogue, detail, manifest, new downloads and renewals. Development local-object URLs also recheck current authorization. S3 presigned URLs retain their stated short lifetime; an already issued origin URL cannot be recalled instantaneously by a database change. Renewal and new grants fail closed. Cache/proxy configuration must preserve authorization and must not publicly cache these responses.

## 4. App update review / App 更新审核

The builder/editor uploads an `app_apk`, verifies read-back and creates `/admin/v1/app-update-candidates` with immutable metadata. A different reviewer checks APK, certificate, package, version, notes and scope, then approves `/admin/v1/app-update-candidates/{id}/reviews`. The publisher publishes exactly those approved bytes/metadata through `/admin/v1/app-updates`. The operations UI exposes these three actions with server-side role/scope enforcement.

先完成真实 APK 检查，再登记候选；不得把假 APK、测试证书摘要或未经验证的素材当作发布输入。元数据变更需要新候选。旧已发布数据不会自动补一个伪造的独立审核。APK 正式放行仍需保护工作流、同一精确 APK 的双游戏 G0、实际存读档/音画/性能与部署验收。当前不会自动向公开 Release 附加本地候选 APK。

The player updater retains signed envelopes and verifies known revocations at prepare, retry and final installer handoff. If saves changed after preparation, it makes a fresh backup before installation. The system confirms installation; the app reconciles system result/version/certificate on return, including an update installed externally. File collection protects active attempts and 24-hour installer leases; old APK history is limited to two / 256 MiB, with inactive partials eligible after 24 hours.

## 5. Observations, probe and alerts / 统计、探测与告警

Enable usage reporting only through the separate explicit player switch; it defaults off. Local work has a bounded outbox and an opt-in periodic fallback for final events arriving while a one-time uploader finishes. Opt-out cancels both jobs and deletes pending/dedup records; already transmitted requests age out under retention. Feedback diagnostics remains a separate choice.

后台分组表区分 consented-client 与 server，不把开始/结束计数不齐的自愿样本推算成所有玩家的成功率。目录 p95/错误率旁展示当前进程、实际覆盖时长和截断状态。部署监控应另行汇总多进程并验证时间窗口，不能拿本地短样本宣称月度可用性。

Create a small 2–65536 byte `health_probe` artifact through normal verified upload, then configure its exact object ID in `NSA_DELIVERY_PROBE_OBJECT_ID`. The worker checks generated signed origin URL GET/hash and Range/ETag about once a minute. It never probes an arbitrary submitted URL. Unconfigured is explicit, not success. Checked-in alert rules persist open/resolved states in the operations dashboard; real oncall identities and external notification routes/drills are deployment work.

## 6. Freeze and capture performance evidence / 冻结并采集性能证据

Create a new private directory for each exact APK/game/scene run. Start from the [scene-plan template](examples/performance-scene-plan.json), replace IDs, route, actual render settings, power/charging/cooling conditions, target FPS, cold/hot windows and loading exclusions **before capture**. Retain the frozen hash independently in the QA work item before starting. A local timestamp/hash is a reproducibility aid, not a trusted timestamp attestation.

```powershell
services/.venv/Scripts/python.exe devtools/hall_perf.py freeze --input .gamedump/Hall/evidence/run-001/scene.json --output .gamedump/Hall/evidence/run-001/frozen-plan.json
```

Keep actual installed APK SHA-256, App code, registry SHA-256, slot, profile, manifest digest, effective driver ID/digest, process ID and surface/layer identity. Do not rename an older run to a new source/APK. Record wall-clock UTC start/end and monotonic start/end nanoseconds. Physical tests must last at least the frozen duration, 1800–7200 seconds; each frozen cold/hot measurement requires at least 60 seconds of usable frame and logic observations.

对 NVN/Vulkan 测试，已有 `DM_NVN_TSV` 可输出逐帧原始数据；测试应明确是否关闭调用计数（`DM_NVN_TSV_CALLS=0`），记录诊断开销。新 Android 构建额外写 `@pres_monotonic_ns` 和 `@pres_source`：2 表示 Vulkan 实际呈现回调；1 表示提交时刻替代值。原有 `@pres_at_ms`／平均 FPS 本身不能证明来源。没有真实回调的设备只能使用明确标注的近似方案，不能满足实际呈现验收。

```powershell
services/.venv/Scripts/python.exe devtools/hall_perf.py import-nvn --input .gamedump/Hall/evidence/run-001/native.tsv --output .gamedump/Hall/evidence/run-001/frames.csv
```

The default import rejects hand-over samples, unknown sources, duplicate/reversed frames and missing source/time pairs. `--allow-handover` deliberately downgrades the complete normalized file to `software-buffer-handover`; its report cannot pass the actual-presentation gate. Legacy TSV without provenance cannot be upgraded automatically. The two original software-rendered games require independently attributed Android frame-timeline observations; the NVN collector does not cover them. Export normalized observations on the same monotonic clock and retain the profiler trace for reviewer inspection.

Required CSV headers and example row shapes (illustrations only, **not recorded evidence**):

```text
frames.csv:  timestamp_ns,presented,source
             123456789000,1,vulkan-display-timing
logic.csv:   wall_ns,game_seconds
             123456789000,0.0
thermal.csv: wall_ns,status,battery_celsius,cpu_khz,gpu_khz
             123456789000,0,27.0,1000000,500000
```

All timestamps are integer nanoseconds from the same monotonic clock. `presented` is 1/0; frame source is `vulkan-display-timing`, `android-frame-timeline` or the declared approximate `software-buffer-handover`. Logic observations use measured game-clock/event progression rather than inferred rendered-frame counts. Record initial and final thermal state within 30 seconds of capture boundaries, plus intermediate samples to identify sustained heating; status 3 or greater prevents passing the tool's thermal condition. Document unavailable frequency measurements and inspect throttling manually.

`capture.json` contains the following fields; all values below must be supplied from the actual run, not copied as placeholders:

```text
game_id, release_id, app_version_code,
app_build_id, runtime_registry_sha256, manifest_sha256, profile_digest,
runtime_slot_id, driver_id, driver_digest,
process_id, layer_name, present_source,
conditions (exactly the frozen plan's conditions),
started_at, ended_at (UTC), monotonic_start_ns, monotonic_end_ns
```

```powershell
services/.venv/Scripts/python.exe devtools/hall_perf.py assemble --plan .gamedump/Hall/evidence/run-001/frozen-plan.json --capture .gamedump/Hall/evidence/run-001/capture.json --frames .gamedump/Hall/evidence/run-001/frames.csv --logic .gamedump/Hall/evidence/run-001/logic.csv --thermal .gamedump/Hall/evidence/run-001/thermal.csv --output .gamedump/Hall/evidence/run-001/bundle
```

The output is immutable: original inputs, byte counts/hashes, cold/hot average FPS, nearest-rank p95, `1000 / mean(slowest ceil(N*1%) frame intervals in ms)`, game-speed ratio, thermal summary and a bilingual readme. Frozen loading exclusions apply to frame and logic intervals, with denominators retained. 30 FPS thresholds are 27 / 50 ms / 20 FPS, 60 FPS thresholds 54 / 25 ms / 40 FPS; game speed must be 0.95–1.05. Approximate presentation never passes the actual-presentation condition.

Frame and logic observations must cover the full frozen window after its declared exclusions; only `max(1 second, 1% of expected duration)` of boundary/sample alignment loss is allowed. Missing tails or sparse partial windows produce a controlled missing-evidence failure. 固定窗口的帧与逻辑数据必须完整覆盖预声明的有效区间，不能以其中短短一段替代完整窗口；报告保留预计时长、实际时长与覆盖比例。

输出始终为 `pending_human_review`，不会自动登记“已验证”。QA 还要检查源轨迹对进程/图层的归属、场景路线、热状态、真实输入、音画、保存与新进程读档、返回、同包双游戏 G0，并上传已审核附件，再填入正式证据接口。不得附带游戏本体、prod.keys、私钥、访问凭据或玩家存档；公开媒体仍走既有审核与来源记录。

## 7. Offline notices / 离线许可维护

`android/notices/catalog.json` is the reviewed catalogue for exact locked runtime coordinates and selected native inputs. Updating the dependency lock requires reviewing new license/NOTICE text and provenance; unknown components fail the notice build. The generator verifies text hashes, generates `assets/notices/index.json` plus referenced full texts, and records native binary hashes. Public distribution validates the complete generated asset set byte for byte and still allows only the two reviewed original native slots.

```powershell
services/.venv/Scripts/python.exe devtools/hall_notices.py --input android/app/src/debug
```

正常原生收集流程会自动生成许可；单独命令用于维护。私有 Turnip 修改版绑定已知二进制与来源，附上游 Mesa 许可目录，仍需独立分发审核。许可清单不授权公开商业游戏内容。手机离线可在“关于 → 离线查看开源许可”选择组件、校验并查看全文。
