# C · 独立代码反证

源码身份：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`；角色：`independent_code`。身份来自本轮指定快照与原始记录，未执行 Git 核验。

独立核对恰好 11 项：保留 5 项，收窄 6 项。所有结论是源码/证据可复现性边界判断，不提高当前 APK、真机或生产部署验收状态。只读原始初查与相关源码、既有测试、原始无害探针记录和缓存依赖；未读取其他反证记录，未重跑测试或探针。

| 候选 | 结论 | 保留的范围 |
| --- | --- | --- |
| CAT-05-F01 | 保留 / high | 实验结果不能映射为独立 experimental 服务状态。 |
| CAT-05-F02 | 收窄 / medium | 仅保留相关能力维度的适用性表达缺口；不要求所有能力严格相等。 |
| CAT-05-F03 | 收窄 / high | 列表/详情提前解释不完整；后续入队及启动保护存在。 |
| CAT-05-F04 | 收窄 / high | 条件成立时缓存推荐可能陈旧；严重阻断仍拒绝启动及新授予。 |
| CAT-05-F05 | 保留 / high | 玩家缺少关联证据的脱敏范围/日期入口。 |
| NFR-01-F01 | 收窄 / high | :game 的 UI 线程同步完整校验运行库；无卡顿或 p95 测量。 |
| NFR-01-F02 | 收窄 / high | 交接前没有移除当前封面组合；大小、OOM、持续泄漏均未证实。 |
| NFR-01-OPT01 | 保留 / high | 仅保留可选统计网络进入协调等待链的优化。 |
| NFR-05-F01 | 保留 / high | 并发写入可使计算输入与有效哈希归档不一致；仍待人工审核。 |
| APP-06-F01 | 保留 / high | C05 要求的持续搜索用途字段标签缺口；非已观察 TalkBack 故障。 |
| OPS10-F01 | 收窄 / high | 事件缺具体修订关联；摘要、对象身份、独立 signer 均存在。 |

## CAT-05-F01 · 保留

A recorded experimental result is accepted but the only evidence-selection return requires verified. The evaluator's complete status-producing branches never emit experimental. The UI's experimental filter and null-value fallback are not a service mapping from experimental evidence.

**保留结论：** Exact experimental evidence cannot currently produce the required distinct experimental service result; it falls through to unverified unless a matching verified row also exists.

**前提及反例：** A visible release, authorized evidence creation and a matching complete combination are needed; a lower App version or failed minimum takes an earlier branch. Unverified/experimental downloads require internal_content and explicit consent; public content access is not granted by the display label.

**排除的扩大结论：** Experimental content cannot be shown or internally tried at all. The presence of a schema/UI label proves the evaluator implements it. This causes content authorization bypass.

**仍未验证：** No new HTTP execution or device rendering was performed. Precedence between multiple experimental/failed/verified rows is a separate policy question and is outside this candidate.

**代码与原始记录：** [services/catalog/compatibility.py:25–44](../../../../../services/catalog/compatibility.py) — Requires exact identity/binding, then returns only a matching verified row.；[services/catalog/app.py:138–153](../../../../../services/catalog/app.py) — Complete evaluator returns app_update_required, unsupported, verified or unverified.；[services/catalog/app.py:513–526](../../../../../services/catalog/app.py) — Evidence creation accepts the result; verified-only admission checks do not manufacture an experimental evaluator branch.；[docs/engineering/contracts/domain.schema.json:1172–1178](../../../../engineering/contracts/domain.schema.json) — Evidence result explicitly permits experimental.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:124–130](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Experimental filter also contains unverified, which explains visibility without a distinct experimental evaluation.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json:6–27](../probes/cat05-probe-result.json) — Existing normal-endpoint synthetic record distinguishes experimental submission from verified submission; not rerun.。

## CAT-05-F02 · 收窄

The five-field projection is definite, but it does not follow that every change in RAM, Vulkan version or a feature set invalidates a particular test. The fixture changes declarations under an API/ABI-only minimum and does not establish that shaderInt64 or the changed capacity/version is material to that release. Retain the missing means to express narrower evidence applicability, conditional on a relevant dimension.

**保留结论：** Matcher and cache unconditionally omit RAM/Vulkan/features. If tested applicability depends on one of those dimensions beyond the manifest minimum, this path cannot bind or reconsider that narrower scope.

**前提及反例：** Release/APK/versionCode/registry/runtime fingerprint/effective slot-driver and all five keys must still match. All declared minimums must still pass. A physical capability change may also change the driver marker or Build.FINGERPRINT and then no longer match. A relevant omitted dimension must narrow the reviewed test's applicability; no reviewed per-evidence applicability mechanism was found in the matching path. Higher RAM, an unused feature, feature-list reordering or an immaterial Vulkan patch difference need not represent a different playable condition.

**排除的扩大结论：** All eight measured fields must always be byte-for-byte equal. Each of the three synthetic changes proves a materially different real device or a game regression. A minimum-capability failure remains verified. Missing applicability is an authorization exploit.

**仍未验证：** Which omitted dimensions are material for each current release and whether the fixed-key physical combinations exist. Whether a reviewed equivalence policy could legitimately cover a concrete case; absence of such a record is not proof that all capability differences matter.

**代码与原始记录：** [services/catalog/compatibility.py:8](../../../../../services/catalog/compatibility.py) — Exact capability comparison uses only five keys.；[services/catalog/compatibility.py:34–43](../../../../../services/catalog/compatibility.py) — Other measured capability fields do not constrain evidence reuse.；[android/app/src/main/java/org/nsa/hall/security/CompatibilityCache.kt:7–10](../../../../../android/app/src/main/java/org/nsa/hall/security/CompatibilityCache.kt) — Persistent cache uses the same reduced capability projection.；[services/catalog/capability.py:5–22](../../../../../services/catalog/capability.py) — Declared RAM/Vulkan/features minimums are independently enforced; being below a declared minimum is a counterexample to unconditional reuse.；[android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt:19–29](../../../../../android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt) — RAM and Vulkan/features are measured; GPU digest incorporates the driver marker plus Build.FINGERPRINT.；[android/app/src/main/cpp/bootstrap.c:148–158](../../../../../android/app/src/main/cpp/bootstrap.c) — Driver marker includes vendor/device/driverVersion/pipelineCacheUUID, providing correlated invalidation for many real driver changes.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json:69–104](../probes/cat05-probe-result.json) — Existing synthetic declaration changes preserve verified, while a failed declared minimum is unsupported.。

## CAT-05-F03 · 收窄

Refresh copies service evaluations and detail checks only slot-ID membership, so complete local classification is absent at presentation time. However, the complete slot check runs before a durable task is created, and launch independently rechecks slot/minimum/policy. The defensible defect is delayed local explanation/reclassification, not an absent enforcement boundary.

**保留结论：** Catalogue lacks the local missing-slot classification and detail lacks complete same-slot classification; some incompatibilities are explained only when enqueue/preflight rejects them.

**前提及反例：** Catalogue state must be visible under all/experimental filtering when it is unverified; the default verified filter may hide it. For same-slot profile/module/shader mismatch, the detail contract does not carry complete manifest facts; actual enqueue fetches and validates them. An honest exact verified QA record for an incompatible compiled profile is not established; no manipulated-server/device scenario was executed.

**排除的扩大结论：** Incompatible resources necessarily enter the queue or runtime. No local check or authorization recheck exists. All normal verified service results can conflict with the current compiled profile. A measured unsupported-device UI failure has been observed.

**仍未验证：** The independent specification review must decide exactly which presentation stages require the full override, given the existing before-task guard. No physical mismatch, resource transfer or UI execution was performed.

**代码与原始记录：** [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:187–204](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Catalogue evaluation is merged directly and persisted without local slot/profile/minimum resolution.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:216–224](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Detail applies a missing-slot override, refuting a blanket claim of no local override.；[android/app/src/main/java/org/nsa/hall/security/Trust.kt:114–126](../../../../../android/app/src/main/java/org/nsa/hall/security/Trust.kt) — Full App/profile/module/shader/approved-driver/library checks exist.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:245–261](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Signed manifest and full slot validation precede grant and durable task creation.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:355–369](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Installed launch verifies signed facts, current policy, full slot and measured minimum.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:264–267](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Presentation chooses update/unsupported/download actions from the detail compatibility status.；[docs/engineering/decisions/0005-client-guardrails-and-cache.md:5](../../../../engineering/decisions/0005-client-guardrails-and-cache.md) — Before-task authorization and missing-slot App-update behavior are explicit; later guards already satisfy part of this boundary.。

## CAT-05-F04 · 收窄

Accepted serious-block policy is not reconciled into stored compatibility labels, and an authoritative detail exception can return the old verified detail. Yet launch and new grants are independently denied. The claim also needs a prior same-release verified cache, unchanged execution identity and a fetch that actually refuses rather than returning another visible release.

**保留结论：** A known serious block or authoritative detail refusal can leave a stale verified recommendation in a qualifying cache even though execution/new delivery is denied.

**前提及反例：** Cache was verified for the same installed/catalogue release and the APK/registry/driver cache identity is unchanged. A serious block is accepted locally, or an authoritative refusal reaches detail after caching. If another allowed release is returned, this refusal path does not occur. Offline descriptive cache retention and ordinary unlisting with an unexpired held grant are permitted counterexamples to a blanket cache purge rule.

**排除的扩大结论：** Blocked games remain authorized to launch/download. All offline or unlisted cached information must be erased. Every installed predecessor or every denied game necessarily shows verified. The Android UI result was dynamically observed.

**仍未验证：** No Android restart/cache/UI scenario was executed. Frequency and duration of this stale display, including subsequent manual catalogue refresh, remain unmeasured.

**代码与原始记录：** [android/app/src/main/java/org/nsa/hall/MainActivity.kt:43–55](../../../../../android/app/src/main/java/org/nsa/hall/MainActivity.kt) — A cache-backed restart schedules policy refresh instead of a fresh catalogue.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:114–128](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Startup invalidation covers changed execution identity, not policy/evidence freshness alone.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:232–233](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Non-cancellation exceptions return existing detail unchanged except cached=true.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:304–324](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Policy state/revocations are persisted without updating game/catalogue compatibility.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:329–340](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Known serious block is checked again when creating a launch session.；[services/catalog/app.py:240–258](../../../../../services/catalog/app.py) — Detail can return another visible release, or 404 if none; evaluations omit invisible releases.；[services/catalog/app.py:265–277](../../../../../services/catalog/app.py) — Current visibility/rights/compatibility are rechecked before a new download grant.；[android/app/src/main/java/org/nsa/hall/security/CompatibilityCache.kt:19–22](../../../../../android/app/src/main/java/org/nsa/hall/security/CompatibilityCache.kt) — Installed predecessors are conservatively unverified, so the same-release precondition matters.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:258–267](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Cached support chip and continue action can coexist; cached warning does not reclassify the status.。

## CAT-05-F05 · 保留

The evaluator returns evidence_id but no test date/range and an empty verified limitations array; player detail/UI contains no evidence action. An operator-only raw evidence endpoint and manually written description do not provide a player summary linked to the selected evidence.

**保留结论：** Players cannot inspect a test date/range linked to the evidence behind verified in the implemented detail flow.

**前提及反例：** Player has a visible release with matched verified evidence. Private QA artifacts may legitimately remain restricted; a reviewed redacted summary/action could satisfy the player requirement.

**排除的扩大结论：** Raw private QA evidence must become public. Operator evidence UI is absent. An empty known-limitations list by itself proves a game has undisclosed faults.

**仍未验证：** No device interaction was executed. The exact redactable summary contents and disclosure policy require product/QA agreement; the missing player flow is statically established.

**代码与原始记录：** [services/catalog/app.py:147–152](../../../../../services/catalog/app.py) — Verified response contains ID but no date/range and uses an empty limitations list.；[services/catalog/app.py:240–248](../../../../../services/catalog/app.py) — Player detail projection has no evidence summary.；[services/catalog/app.py:381–386](../../../../../services/catalog/app.py) — Raw evidence read is correctly restricted to operational read privilege and record scope.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:251–269](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Actual player detail renders compatibility/description/information/actions without an evidence-range action.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:539](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Compatibility chip has an empty onClick and renders only the label and limitations.；[docs/engineering/06-services-api.md:61](../../../../engineering/06-services-api.md) — Verified explanation requires readable range, ID, date and limitations.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json:112–127](../probes/cat05-probe-result.json) — Original synthetic player read records 403 and no summary fields; not rerun.。

## NFR-01-F01 · 收窄

The final GameActivity onCreate calls the full file-hash helper synchronously before super.onCreate. Background preflight checks the same class of facts but does not remove this call, and :game is a process boundary rather than a background thread. Restrict the finding to runtime-component integrity work on that activity's UI thread.

**保留结论：** Each valid GameActivity creation performs a complete selected-library integrity hash on the :game UI thread before super.onCreate completes.

**前提及反例：** A valid unconsumed context, held runtime lease, matching nonce/session and valid local paths are needed; invalid/replayed intents exit first. Hashing is integrity protection and should be preserved if rescheduled. The file is a bundled runtime library, not the downloaded archive or a rehash of the whole APK at this call.

**排除的扩大结论：** The hall process's cached cold start is proven over 3 seconds. A stall, ANR or p95 violation was measured. The existing background preflight or process isolation makes this final hash asynchronous. This call is downloaded-archive validation.

**仍未验证：** Library size, wall-clock cost and device responsiveness are unmeasured. Whether the normative term package validation includes this bundled-runtime integrity check is for independent specification review; if restricted to downloaded archives, retain as an optimization.

**代码与原始记录：** [android/app/src/main/java/org/nsa/hall/runtime/GameActivity.kt:46–66](../../../../../android/app/src/main/java/org/nsa/hall/runtime/GameActivity.kt) — Authenticated launch path synchronously hashes the selected native library before finishing UI creation.；[android/app/src/main/java/org/nsa/hall/security/Trust.kt:13](../../../../../android/app/src/main/java/org/nsa/hall/security/Trust.kt) — File helper reads through the entire file without dispatch or hash-cache reuse.；[android/app/src/main/AndroidManifest.xml:16–21](../../../../../android/app/src/main/AndroidManifest.xml) — Activity/service use :game; no separate worker thread is declared by this.；[android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:169–208](../../../../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) — Preflight/context preparation use IO before connect.；[android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:213–218](../../../../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) — Prepared handoff starts GameActivity normally.；[android/app/src/main/java/org/nsa/hall/runtime/GameProcessService.kt:35–44](../../../../../android/app/src/main/java/org/nsa/hall/runtime/GameProcessService.kt) — PREPARE installs context/lease and sends PREPARED, enabling the final onCreate guard.。

## NFR-01-F02 · 收窄

Launching adds a dialog over the existing hall branch, then starts GameActivity without first removing its cover composition. Cached Coil 2.7 cancels remembered work when forgotten; that does not establish an application handoff that forgets the covers. Its bounded decoding and lifecycle behavior defeat a blanket original-resolution, continuous-animation or persistent-leak claim.

**保留结论：** The code has no explicit pre-game boundary that removes currently composed hall covers before starting the runtime; those composition references are still present at the handoff call.

**前提及反例：** A remote cover must already have loaded and its hall item remain composed; empty lists, offscreen-disposed items and vector/local placeholders do not establish large retained bitmap data. Cached Coil BaseRequestDelegate bytecode was inspected: lifecycle destruction disposes the request; request completion removes the observer. This is a real cleanup path, not proof of pre-startActivity image release. Lifecycle recomposition may suspend hall animations and later destruction/cache eviction may free data.

**排除的扩大结论：** Coil lacks default sizing or lifecycle cleanup. All source images decode at original resolution. Stopped hall animations necessarily continue. A measured amount of large-image memory persists indefinitely, leaks or causes OOM. Every current public-original cover is a remote bitmap.

**仍未验证：** Actual bitmap ownership/retained bytes before and after onStop, low-memory callbacks and process death require the exact APK and device. Whether the retained covers are materially large/unnecessary under the requirement remains a measurement/product question.

**代码与原始记录：** [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:196–231](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Library/discovery retain cover-bearing list composition; the installed Featured button can launch directly.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:383–390](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Launching toggles an overlay, not the underlying page/cover branch.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:458–486](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — HTTPS Cover uses AsyncImage in constrained dimensions; Featured calls Cover.；[android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:213–218](../../../../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) — No cover-release boundary precedes startActivity.；[android/app/src/main/java/org/nsa/hall/MainActivity.kt:89–107](../../../../../android/app/src/main/java/org/nsa/hall/MainActivity.kt) — MainActivity retains setContent and uses a lifecycle-aware recomposer.；[android/app/build.gradle.kts:95](../../../../../android/app/build.gradle.kts) — Coil version is pinned to 2.7.0.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr01-coil/bytecode.txt:1382–1410](../probes/nfr01-coil/bytecode.txt) — Cached dependency's default ConstraintsSizeResolver contradicts an original-size decoding allegation.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr01-coil/bytecode.txt:2421–2478](../probes/nfr01-coil/bytecode.txt) — Coil onForgotten/onAbandoned cancel rememberScope; composition removal/lifecycle cancellation must be distinguished from a pre-entry drop.。

## NFR-01-OPT01 · 保留

The companion consentLock is shared across repository instances and flush holds it through authenticated IO. Resume/record wait for that same lock, and identified callers do so while holding operationLock or before serial runtime dispatch advances. This establishes conditional coupling, not a numerical performance failure or deadlock.

**保留结论：** Retain solely as an optional performance optimization: consent serialization can place observation-network completion on readiness, selected runtime-event and transfer coordination paths.

**前提及反例：** Metrics must be enabled, the outbox nonempty and a flush overlap a relevant caller in the same process. Default opt-out, empty outbox or non-overlap removes this trigger; the periodic worker need not be running during a given startup. No reverse operationLock acquisition was found in flush. Exceptions being swallowed does not skip mutex waiting. Some diagnostic phases do not emit an observation; heartbeat is delayed only when a preceding emitting event holds the serial consumer.

**排除的扩大结论：** Main-thread network work. A demonstrated deadlock. Every event or every startup waits on statistics. A proven startup/catalogue p95 regression or observed frequency. Removing consent serialization without preserving withdrawal correctness is safe.

**仍未验证：** Overlap frequency, actual request duration and effect on device latency/heartbeat behavior were not measured. Connect/read/write timeouts exist; they are not an observed end-to-end delay bound.

**代码与原始记录：** [android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:19–28](../../../../../android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt) — Process-wide consent mutex also guards resume and consent changes.；[android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:39–64](../../../../../android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt) — Record acquires consentLock before opt-in/release checks and local outbox work.；[android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:72–89](../../../../../android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt) — Worker's separate repository still uses the same mutex, held across API request.；[android/app/src/main/java/org/nsa/hall/data/Api.kt:106–110](../../../../../android/app/src/main/java/org/nsa/hall/data/Api.kt) — Observation request may authenticate or refresh credentials.；[android/app/src/main/java/org/nsa/hall/data/Api.kt:130–136](../../../../../android/app/src/main/java/org/nsa/hall/data/Api.kt) — Blocking network execution is dispatched to IO.；[android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:114–161](../../../../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) — Initialization holds operationLock and awaits observation resume before ready.；[android/app/src/main/java/org/nsa/hall/runtime/SessionDiagnostics.kt:69–89](../../../../../android/app/src/main/java/org/nsa/hall/runtime/SessionDiagnostics.kt) — Applicable phases await UsageObservations.record after local trace transaction finishes.；[android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:233–263](../../../../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) — Serial runtime event handling awaits diagnostics while holding operationLock.；[android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:237–246](../../../../../android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt) — Installation sequence records observations under operationLock.；[android/app/src/main/java/org/nsa/hall/data/Preferences.kt:13–18](../../../../../android/app/src/main/java/org/nsa/hall/data/Preferences.kt) — Usage metrics default to off.。

## NFR-05-F01 · 保留

Assemble parses/calculates from ordinary input paths, then reopens them for copy/hash without comparing consumed and archived bytes. Exclusive output creation protects only the destination. The benign retained probe schedules a separate writer at exactly this boundary and replays the retained inputs with the hook removed.

**保留结论：** A concurrent input replacement can produce a numerically passing report whose correctly hashed retained raw inputs reproduce a failing result; this is a conditional evidence-reproducibility defect.

**前提及反例：** An operator/exporter or other writer must rewrite/replace an input after its relevant read and before archival; stable input paths avoid the issue. The documented new private run directory and frozen-plan hash lower risk but do not enforce stable frame/logic/thermal/capture bytes throughout assemble. Independent replay can detect disagreement. No mandatory replay or immutable-input enforcement was found in the CLI/procedure. No malicious party, untrusted remote input or security exploitation is assumed.

**排除的扩大结论：** The normative FPS/p95/1%low formulas are wrong. This automatically grants verified compatibility or formal playable status. The synthetic figures are real game/device performance. A production occurrence or attacker capability has been observed.

**仍未验证：** Original benign probe and results were read, not rerun; production inputs were not inspected. Real workflow occurrence/frequency and whether human review catches every discrepancy remain unmeasured.

**代码与原始记录：** [devtools/hall_perf.py:154–202](../../../../../devtools/hall_perf.py) — All metadata/CSV reads and metrics complete before archival.；[devtools/hall_perf.py:203–217](../../../../../devtools/hall_perf.py) — Copies current paths and hashes destination bytes, but constructs report from earlier in-memory values; acceptance stays pending_human_review.；[devtools/hall_perf.py:221–230](../../../../../devtools/hall_perf.py) — CLI passes ordinary paths directly to assemble; no immutable-input wrapper.；[docs/hall/completion-operations-2026-12-02.md:116–124](../../../completion-operations-2026-12-02.md) — Workflow promises original-input archive/hash and still requires independent human QA.；[services/tests/test_isolated_signer_and_evidence_tools.py:98–106](../../../../../services/tests/test_isolated_signer_and_evidence_tools.py) — Stable-input test verifies hashes/pending status, not replay equality across a concurrent writer.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr05-input-snapshot-race.py:54–95](../probes/nfr05-input-snapshot-race.py) — Existing probe pauses first copy only for scheduling, completes separate writer, restores copyfile, then replays ordinary assembler.；[docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr05-input-snapshot-race-verified/result.json:4–17](../probes/nfr05-input-snapshot-race-verified/result.json) — Retained result records differing consumed/archive hashes, valid archive hash, pass versus fail, and both reports pending human review.。

## APP-06-F01 · 保留

All three actual callers reach the same placeholder-only OutlinedTextField, with no app-supplied persistent field label or parent association. Material supplies normal editing semantics and the submit IconButton has its own name; neither observation establishes a stable search-purpose field label once the placeholder is absent. The explicit C05 contract is narrower and source-checkable without claiming a TalkBack failure.

**保留结论：** The app's common search control lacks the persistent field-purpose label/association explicitly required by C05; the source does not compensate at its callers.

**前提及反例：** Filled or restored nonempty queries are the material field-label case; an empty placeholder may contribute text to default semantics. Normal Material text editing/value/selection semantics and a named submit action are present; no claim that the field has no semantics at all. Cached Material3 1.4.0 OutlinedTextField signatures were inspected; exact filled-field accessibility-node merging/announcement was not executed.

**排除的扩大结论：** TalkBack was observed to announce nothing or become unusable. All search/input semantics are absent. A nearby heading or named submit action can never aid a user. This proves the whole APP-06 requirement fails on a device.

**仍未验证：** Exact APK accessibility tree, focus and TalkBack announcement in filled/restored states. If a dependency/runtime path can demonstrate a stable field-purpose name on the actual editable node, that would narrow the user consequence; no such dynamic evidence was obtained.

**代码与原始记录：** [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:455](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — No label/field-purpose semantics; leading icon is decorative and separately named trailing button submits.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:198–218](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Discovery/library call the shared field; page heading does not explicitly associate a field label.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:242–249](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Search page also uses the same field directly.；[android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:169–177](../../../../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) — Root theme/scaffold has no global search field label provider or explicit semantic association.；[docs/design/obsidian-portrait/05-components-copy.md:13](../../../../design/obsidian-portrait/05-components-copy.md) — C05 explicitly requires an accessible label beyond placeholder.；[docs/design/obsidian-portrait/06-accessibility.md:27–33](../../../../design/obsidian-portrait/06-accessibility.md) — Forms associate labels; actual TalkBack validation is a separate physical-device check.；[docs/engineering/decisions/0014-health-admission-signing-and-operations.md:15](../../../../engineering/decisions/0014-health-admission-signing-and-operations.md) — Frozen design remains authoritative.。

## OPS10-F01 · 收窄

Update publication mutates a candidate and creates an update but records only request expected_revision, which its contract cannot supply. Isolated signer audits deliberately store a null revision while preserving digest/key_id. Those are real byte/object identities and may aid reconstruction; the narrower gap is missing explicit committed revision association in the durable audit event.

**保留结论：** Successful App-update publication/signing audit entries omit recorded concrete object/candidate/policy revision association required by the data baseline, despite preserving useful byte/target identity.

**前提及反例：** Operation must complete under existing role, scope, independent candidate review, exact digest and artifact checks. An immutable newly created update has a reconstructible initial revision 1. Digest, immutable target ID and policy epoch are useful identity counters, not missing evidence. Generic audit page returns stored payload as-is; it does not join a per-event permanent revision journal. Production signer implementation/configuration exists; actual OS/DB separation is a deferred deployment fact.

**排除的扩大结论：** There is no signing audit or no isolated signing service. Signed bytes or target IDs are unidentified. Reconstructing every operation is universally impossible. This demonstrates unauthorized signing, publication bypass, leaked private keys or broken production isolation. A 24-hour expiry by itself proves the stored receipt is physically deleted at that moment.

**仍未验证：** Any deployed external permanent revision journal or accepted immutable-signing exception was not checked; none appears in these source paths. Actual signer permissions/deployment and authorization experiments remain outside scope. Mapping read-only signing to before/after versus observed source revisions is a specification detail; no concrete revision is recorded either way.

**代码与原始记录：** [services/catalog/app.py:104–113](../../../../../services/catalog/app.py) — Audit copies input expected_revision; response separately contains resulting row.revision.；[services/catalog/app.py:426–446](../../../../../services/catalog/app.py) — Authorized exact-candidate publication creates update and advances candidate, then audits the reason/metadata request.；[docs/engineering/contracts/operations-extension.schema.json:5–21](../../../../engineering/contracts/operations-extension.schema.json) — Publish request only permits reason/metadata, so expected_revision is absent.；[services/signing/main.py:96–99](../../../../../services/signing/main.py) — Signer audit records digest/key_id and explicit expected_revision:null.；[services/signing/main.py:119–146](../../../../../services/signing/main.py) — Independent signer resolves committed facts and signs/audits within a transaction, including policy snapshot.；[services/catalog/db.py:89–106](../../../../../services/catalog/db.py) — Concrete creation and CAS revisions exist.；[services/catalog/policy.py:50–61](../../../../../services/catalog/policy.py) — Policy snapshots may be reused or updated, with real sequence/snapshot revisions available.；[services/catalog/app.py:709–712](../../../../../services/catalog/app.py) — HTTP replay is conditional on receipt expiry and is separate from audit readback.；[services/catalog/app.py:727–732](../../../../../services/catalog/app.py) — Non-public replay window is 86400 seconds, not an event revision journal.；[docs/engineering/05-data-state.md:79](../../../../engineering/05-data-state.md) — Baseline explicitly names before/after revision.；[services/catalog/crypto.py:49–53](../../../../../services/catalog/crypto.py) — Production selects the independent remote signer; a missing-isolation allegation is refuted.。

## 搜索及未检查范围

结构化搜索模式、路径及结果完整列于 [C-code.json](C-code.json) 的 searched；覆盖兼容性调用与缓存、入队/启动保护、玩家证据入口、UI/Coil 生命周期、统计锁等待、性能归档、搜索字段父层与审计/签名/回执。

- No other refutation records were read; no new subagents were dispatched.
- No tests, original probes, builds or application runs were executed. Existing tests and original benign probe results were read only; javap/jar were used solely for static inspection of cached dependencies.
- No network requests, browser, USB/ADB/device, emulator, Docker, WSL, VM or other virtualization action.
- No Git command, source/app edit, commit, push, deployment, publication, security experiment, signing request or database mutation.
- Source commit/tree identity was not independently verified through Git; the stated revision is the assigned review snapshot.
- Actual APK UI/accessibility, frame timings, latency distributions, bitmap heap retention, physical capability variants, playability and acceptance remain unmeasured.
- Actual production ACLs/PostgreSQL ownership/roles/network/TLS/key custody and any external durable audit journal were not inspected.
- Only C-code.md and C-code.json review artifacts were written; application/specification/acceptance state was not changed. No scope expansion beyond these 11 candidates.
