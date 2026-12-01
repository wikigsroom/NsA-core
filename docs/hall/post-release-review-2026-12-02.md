# System review after v0.6.1

[简体中文](post-release-review-2026-12-02.zh-CN.md) · [Analyses and independent challenges](reviews/2026-12-02-post-v0.6.1/README.md) · [Machine record](verification/post-release-review-2026-12-02.json) · [Previous implementation batch](optimization-round-2026-12-02.md)

**Further development is warranted. Prioritize usable health/rollback, exact compatibility evidence, visibility policy and the production signing boundary.** Existing transfer, installation and process-isolation protections remain relevant. This review does not reopen every historical OPT-01–13 finding.

Reviewed application source: `5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`, 2026-12-02, Asia/Taipei. This round adds review documentation, synthetic host probes and navigation corrections. It changes no application source, builds no APK and publishes no new release. Physical acceptance and actual deployment remain user-deferred.

## Coverage and evidence

Nine requirements were examined separately: **APP-06, CAT-01, DL-06, PKG-06, RUN-08, UPD-05, OPS-08, OPS-10 and NFR-05 — 36 rules**. Different authors challenged candidate findings from source and specification. The other **81 requirements / 324 rules** did not receive the same individual review at this revision. Reviews of earlier snapshots cannot be added together as current acceptance of all 360 rules.

| Evidence | Executed this round | Does not establish |
|---|---|---|
| Source paths | Entry points, guards, callers, persistence and execution; recorded searches and counterevidence | Actual phone failures, complete UI usability or physical power-loss durability |
| Catalogue probe | SQLite/TestClient, 100 synthetic records, ten sequential first-page requests | Production load, out-of-region delivery, PostgreSQL capacity or latency p95 |
| Audit probe | One synthetic audit fact, actual HTTP response, normative schema validation | Lost production audits, real publication recovery or complete response coverage |
| Existing publication records | Original v0.6.1 CI/public read-back receipts | Fresh downloads this round or an accepted Android release |
| Phone, deployment and media | Not executed | Current G0, audio, 30-minute playability, production service or new gameplay captures |

An `implemented` verdict describes substantive source control flow. It does not accept the corresponding physical scenario. The consolidated classifications and challenges take precedence over stronger wording in initial analyses.

## Numbered work list

IDs continue after OPT-13. P1 means priority before releasing the corresponding capability; P2 covers reliability, experience or capacity; P3 covers consistency and maintenance. These priorities do not change normative requirement IDs, product P0/P1 or acceptance states.

| ID | Priority / scope | Concern | Required result |
|---|---|---|---|
| OPT-14 | P1 / content updates | No reachable health promotion for new installs | Persist version-specific health, enable eligible rollback, then reclaim by references |
| OPT-15 | P1 / compatibility | A new App/relevant runtime combination can inherit old verified evidence | Bind evidence to the current exact build/runtime/driver; explicitly review reusable scope |
| OPT-16 | P1 / region-limited content | Configured regions have no authorization consumer | Trusted region and unknown-region policy across visibility and grants |
| OPT-17 | P1 / public catalogue | Unpublished candidate manifests readable by ID | Apply publication/scope or an explicitly owned valid grant at manifest reads |
| OPT-18 | P1 / production service | API/worker directly load the private key | Separate signing boundary, approved-digest authorization and receipts |
| OPT-19 | P2 / internal BotW | Custom-driver failure falls back to system Vulkan | Fail the fixed combination or select an approved fallback before pinning it |
| OPT-20 | P2 / install recovery | Retry journal rotation has a discovery window | Verifiable ownership and recovery at every current/previous interruption |
| OPT-21 | P1 / regression confidence | Recovery fixtures violate current contracts | Complete valid index/manifest controls before injecting faults |
| OPT-22 | P2 / admin API | Audit timestamp differs from the contract | Compatible field semantics and validation of actual nonempty responses |
| OPT-23 | P1 / release APK | Offline component-license view absent | Generate and package actual component notices/texts; expose them offline |
| OPT-24 | P2 / discovery | Cards omit per-item type/support information | Distinguish verified, unverified, experimental, unsupported and App-update states |
| OPT-25 | P2 / first use | Welcome lacks a constrained-height scroll path | Reach all content and the CTA with large fonts and short windows |
| OPT-26 | P3 / design | Wide-window frame differs from frozen tokens | Resolve frame/content interpretation and apply the 520dp/24dp rules where applicable |
| OPT-27 | P2 / update hardening | Pending update lacks recheckable signing identity | Define revocation policy for pending installs and retain/recheck the envelope |
| OPT-28 | P2 / update storage | Historical APK/partial files lack collection | Track active/installer references and enforce safe storage budgets |
| OPT-29 | P1 / live operations | Results, dimensions and alerts are disconnected | Defined attempts/outcomes, grouped metrics, minimal events and alert routing |
| OPT-30 | P2 / catalogue capacity | Each first page materializes all matches again | Preserve snapshot/scope semantics while bounding reuse, counts, bytes and retention |
| OPT-31 | P2 / acceptance tooling | Performance proof needs manual assembly | Reproducible frozen scenarios, raw presentation data, speed and thermal records |

These are **18 follow-up work items**, including conditional hardening, capacity and workflow improvements. They are not 18 reproduced application failures. They overlap existing delivery items and must not be added to the unaccepted-item count.

## Correctness, authorization and recovery

**OPT-14 — health and rollback.** New `InstallRecord` rows start with `healthy=false`. Production writes initialize, preserve or downgrade it; none promote it to true. `HallRepository.rollback:391–400` requires a healthy ready previous installation. A newly installed A therefore cannot satisfy that predicate after updating to B merely because the user played A. Existing legacy true values can survive; this is not a claim about every database.

Normal old releases are retained, satisfying PKG-06.04's preservation condition. No automatic deletion of the sole usable release was found. The usability gap relates to UPD-03/04, whose remaining rules were not added to this review's coverage. No hard GC count/deadline was frozen. Define version-bound health and recovery references, retain module/policy/save compatibility and runtime leases, then add reference-aware collection. Do not fix this by deleting the health guard. Validate promotion, first-launch failure, restart/rollback, incompatible saves and sole-copy protection. [Analysis](reviews/2026-12-02-post-v0.6.1/PKG-06.md)

**OPT-15 — evidence applicability.** Numeric admission already checks 30/60 FPS thresholds and logic speed; verified declarations require duration/input/reload fields. The matcher mainly uses release plus five capability fields, rather than the stored `app_build_id/runtime_slot_id/driver_digest` as a current exact combination. Registry hash binds the current capability request, not its evidence.

Evidence for release R on App A/device D can consequently label another App B/relevant runtime combination as verified without reviewed applicability when minimum-version and capability checks still match. Android calls and consumes that evaluation. Local profile/module/library checks remain useful but do not establish B's measured performance. Bind evidence to a verifiable build/runtime/driver combination; require an explicit reviewed applicability record for reuse. **A registry hash change alone does not establish mismatch**: adding an unrelated game need not change the tested combination. Preserve historical evidence without widening it during migration. The public exact-APK acceptance gate remains effective. No actual false publication or content-authorization bypass was observed. [Analysis](reviews/2026-12-02-post-v0.6.1/NFR-05.md)

**OPT-16–18 — visibility and signing.** Approved `rights.regions` values are stored, but catalogue SQL, `visible`, actors and download grants have no trusted region consumer. Nonempty restrictions therefore do not alter the current decision. Define a trustworthy source and unknown-region policy; locale is not location. Existing unrestricted originals and an undeployed service are not evidence of unlawful or actual out-of-region distribution.

`getReleaseManifest` checks internal scope and blocked state, but not full visibility. A normal reachable verified official candidate has a manifest before independent review/publication. An installation knowing its ID can request signed metadata. Catalogue/detail and new-download guards still protect their own paths; this does not demonstrate downloadable game bytes. Any continued manifest access for a legitimate existing grant after ordinary unlisting needs explicit ownership/policy checks. [Catalogue analysis](reviews/2026-12-02-post-v0.6.1/CAT-01.md)

Production settings require a local PEM; both API and worker construct `Signer` and retain the private key. The normative architecture specifies an independent signer/minimal service identity and business code independent of key files. Domain separation, schema/size limits, RBAC and public-key export exist. No private-key download endpoint or actual key leak was found. Keep local signing for dev/test; use a controlled production provider with approved immutable payload/digest, purpose, authorization, idempotence and result audit. No particular HSM/vendor is required. Manifest visibility and signing authorization are separate boundaries. [Signing analysis](reviews/2026-12-02-post-v0.6.1/OPS-10.md)

**OPT-19 — actual driver identity.** The internal BotW profile approves Turnip only. Custom-driver initialization failures in `gfx_vk_core.c:147–156` fall back to system Vulkan. If the system driver subsequently initializes, the actual combination differs from the pinned declaration. Logs report the fallback; structured runtime identity does not bind the actual change. Fail strictly or select and pin an approved fallback first. Public 2048/Fifteen do not use this path; no current-phone fallback or definite rendering failure was observed. [Analysis](reviews/2026-12-02-post-v0.6.1/RUN-08.md)

**OPT-20–21 — journal discovery and valid controls.** Retry renames current JSON to `.previous` before writing replacement CREATED. Recovery, pending checks and terminal discovery do not cover previous-only records. `finish` converts some commit exceptions to false, so the rotation window is not limited to CREATED/EXTRACTED. Activated stages have separate guards. The task/archive remain retryable and old resources are not thereby automatically deleted. Preserve verifiable ownership throughout rotation, including unknown and sole-copy protection.

`seedCandidate` is invalid in several ways: file entries lack `role`, the index lacks `index_schema`, and the manifest lacks `release_id`. Direct resource verification fails in index parsing before reaching the later manifest check. Fix the complete current fixture contract and prove a valid control before injecting corrupt journals, extra files, same-length corruption and commit interruptions. Instrumentation was not executed this round. The initial single-field explanation was narrowed by [independent code challenge](reviews/2026-12-02-post-v0.6.1/refute-A-code.md).

## Experience and operations

**OPT-22–23 — responses and offline notices.** Audit GET returns `occurred_at` while `AuditPage` requires `created_at`. The actual HTTP 200 response for one synthetic fact fails normative validation at `items/0`. The timestamp/fact exist: this is not lost auditing. Resolve full-row field compatibility and test nonempty create/change/worker responses. [Probe](reviews/2026-12-02-post-v0.6.1/audit-contract-synthetic/result.json)

S23 requires offline bundled notices. The current About page has generic attribution and a repository link; the release asset input lacks a local readable-notice chain. Original MIT sources, native component records, desktop dependencies/SBOM and engine license trees already exist. Generate actual final component attribution/texts, expose them offline, and update exact APK asset validation. No legal-compliance conclusion is made. [Analysis](reviews/2026-12-02-post-v0.6.1/OPS-10.md)

**OPT-24–26 — useful cards and constrained windows.** Metadata and actual Android compatibility evaluation exist; the default verified filter also gives some pages support context. Cards still omit per-item genre/support labels that details show. Different non-verified reasons can share the experimental grouping. Reuse localized labels without exposing internal identifiers.

First-use Welcome is a non-scrollable full-size Column without a fallback when content exceeds available height. Many other pages scroll, touch targets have minimum heights, and system font scaling remains enabled. Add a constrained-height/large-font path. Actual clipping, TalkBack and IME outcomes remain unmeasured. The global 640dp/16dp wide frame also differs from frozen 520dp content/24dp tablet tokens. Existing centering and finite width are protections; clarify frame-versus-content semantics or an explicit design change rather than claiming every tablet flow fails. [UI analysis](reviews/2026-12-02-post-v0.6.1/APP-06.md)

**OPT-27–28 — pending update hardening and storage.** Fresh updates verify their envelope and known revocation, then APK bytes, developer certificate, package and increasing version before system/user confirmation. Rejection and actual installation states are separate.

Pending records persist only bare metadata. Cached retry has no original envelope/key identity to reconsider after a later known revocation. Retain this as conditional policy/hardening work, not an arbitrary-APK installation finding. Define the rule for previously trusted but not installed updates, retain/recheck the envelope, and distinguish URL expiry from metadata lifetime. Existing APK signature/version safeguards remain mandatory. Legitimate future certificate rotation is a separate conditional capability requiring a lineage/platform policy.

SHA-named APK/partial files in `files/updates` are not included in current cleanup. Distinct versions can accumulate; same-SHA retry overwrites its own partial, with single-file size/space guards already present. Track references and bound count/bytes/age without deleting files still needed by the installer. [Analysis](reviews/2026-12-02-post-v0.6.1/UPD-05.md)

**OPT-29 — operational results.** Structured local transfer/session diagnostics and explicitly consented attachments exist, alongside catalogue, jobs, worker, bucket HEAD and retention health. Complete the following without treating voluntary reports as all-user denominators:

| Subtask | Required improvement |
|---|---|
| OPT-29.a | Separate transfer/hash/install/launch/crash/cancel outcomes with attempt IDs, denominators and deduplication; `failed_jobs` measures server jobs |
| OPT-29.b | Group by game/release/App/runtime/device capability and identify insufficient samples |
| OPT-29.c | Renewal, Range, retry, space-wait and safe content GET/Range signals with thresholds, owners and escalation |
| OPT-29.d | Actual coverage start, truncation and process/instance scope alongside the existing bounded 300-second/10000-sample window |

Freeze minimal data, consent and retention first. Use controlled release/device buckets for bounded-cardinality aggregation; keep exact profile/core/module hashes in restricted drill-down rather than requiring every hash as a metric label. Actual people, channels and alert drills depend on the later deployment; no production outage or monthly uptime claim is made. [Analysis](reviews/2026-12-02-post-v0.6.1/OPS-08.md)

**OPT-30 — snapshot budgets.** SQL materialization/pagination and per-page withdrawal checks already replaced the historical full Python list. Each new first page still copies all matching payloads without same-binding reuse. With 100 synthetic records, ten requests returning 24 each produced ten snapshots/1000 entries; final SQLite logical allocation was 696320 bytes. This is not phone memory or production capacity measurement. [Observation](reviews/2026-12-02-post-v0.6.1/catalogue-synthetic-complete/result.json)

Cursor expiry is 15 minutes, but current maintenance retains snapshot rows until roughly 24 hours after expiry, then purges in batches subject to scheduling/backlog. Define count/byte/retention budgets and safe reuse, and measure complete HTTP/database costs. Preserve refresh visibility of new publications, scope separation and current withdrawal checks. No permanent leak, OOM or latency breach was established.

**OPT-31 — reproducible performance packages.** Actual-presentation sampling, raw TSV, rolling summaries and numeric gates exist. Human attachments can carry valid complete evidence. The NVN/Vulkan collectors do not establish coverage of both software-rendered originals; determine collection per game. Connect frozen scenes/exclusions, raw data/source, normative formulas, verifiable logic timing, before/after thermal conditions and exact artifact identity into repeatable tooling. This reduces omissions; absence of automated video parsing does not invalidate every human report. Actual capture remains deferred with phone acceptance. [Analysis](reviews/2026-12-02-post-v0.6.1/NFR-05.md)

## Next complete implementation batch

1. Finish admission/signing/visibility, health/rollback, recovery discovery and valid regression fixtures, updating affected contracts, migrations and failure states together.
2. Include card/Welcome improvements, offline notices, App-update collection, operations events and snapshot budgets. Keep the selected D Obsidian direction.
3. After the complete implementation batch, run appropriate consolidated host/service/contract/recovery/build checks. Prove positive controls first and retain failures and exact artifact identities.
4. When the user resumes physical acceptance and supplies deployment details, execute same-APK two-game G0, real reload/audio/performance, faults, hosted delivery and restore drills. Then capture the current APK's screenshots/GIF/video and complete production APK gates.

Acceptance is unchanged: **2 accepted, 12 pending, 61 deferred_by_user** across 75 delivery items; the two accepted items cover their actual companion-tool/publication scope. Each current requirement ledger retains 360 unverified rules. These are evidence states, not a development completion percentage.

v0.6.1 remains the published source/desktop companion version; current Android source is 0.3.0/code 3. Review documentation does not change existing tags, assets, APKs or historical media identities.
