# Systematic review after v0.9.1

[简体中文](post-release-review-v0.9.1-2026-12-03.zh-CN.md) · [Evidence records](reviews/2026-12-03-post-v0.9.1/README.md) · [JSON](verification/post-release-review-v0.9.1-2026-12-03.json) · [Record checks](verification/post-release-review-v0.9.1-2026-12-03-record-checks.json) · [Contract checks](verification/post-release-review-v0.9.1-2026-12-03-checks.json)

**There is actionable room to improve: 18 consolidated follow-ups, OPT-92–OPT-109.** Priorities: P2 10, P3 8. Address object sealing, native cache ownership and input/session boundaries before state and presentation.

Reviewed source `98f2921d03681ce39f196d0c61ed43a18104cd3e`, 2026-12-03 Asia/Taipei. All 90 requirements/360 rules were inventoried. Two requirements in each of nine areas received deep source review: **18 requirements/72 rules**. The other **72/288 are inventory-only**. Historical deep-review counts are not added to imply current full coverage.

Each selected requirement used a separate context to trace entrypoints, callers, persisted consumers and failure branches. Different authors challenged 23 registered candidates from code and specification perspectives. 2 were dropped; related feedback/observation work was consolidated, and stale README navigation was corrected during this review. Original verdicts and final adjudication are retained.

This round updates review records and documentation navigation. Program, normative baseline, APK, release tags, historical media and acceptance ledgers retain their identities. Source/desktop v0.9.1 remains tag commit `4ec747f`; private Android 0.6.0/code 6 candidates retain compilation source `89ea2af`.

## Priority and evidence boundaries

Report P1/P2/P3 means remediation order. Baseline requirement P1 means deferred functionality; these are separate concepts. A source gap is an omission in a traced path; a conditional risk needs its stated preconditions; an optimization does not imply an observed failure. Implemented source controls do not accept the current device/deployment candidate.

Raw rule verdicts include absent/partial future P1 work and undecidable unmeasured conditions. They are not all current defects. This report and the machine record carry adjudicated claims, priorities and limits. Structural checks validate identities, complete-path citation bounds and paired challenge coverage, not the semantic quality of judgment.

## Coverage across nine areas

| Area | All requirements | Deep | Deep rules | Selected IDs |
|---|---:|---:|---:|---|
| APP | 8 | 2 | 8 | APP-05, APP-07 |
| CAT | 10 | 2 | 8 | CAT-05, CAT-08 |
| DL | 15 | 2 | 8 | DL-06, DL-15 |
| PKG | 9 | 2 | 8 | PKG-06, PKG-08 |
| RUN | 12 | 2 | 8 | RUN-05, RUN-06 |
| SAVE | 8 | 2 | 8 | SAVE-04, SAVE-07 |
| UPD | 8 | 2 | 8 | UPD-03, UPD-04 |
| OPS | 10 | 2 | 8 | OPS-04, OPS-08 |
| NFR | 10 | 2 | 8 | NFR-01, NFR-10 |

## Numbered follow-ups

| ID | Priority/type | Work |
|---|---|---|
| OPT-92 | P2 · conditional_risk | Seal verified S3 objects |
| OPT-93 | P2 · code_gap | Move generated Vulkan cache out of immutable content |
| OPT-94 | P2 · code_gap | Release physical input on detach and source changes |
| OPT-95 | P2 · code_gap | Complete paused settings and same-session return |
| OPT-96 | P2 · code_gap | Unify preparation phases and notification actions |
| OPT-97 | P2 · code_gap | Send a terminal completion notification |
| OPT-98 | P2 · code_gap | Preview lost rollback choices before collection |
| OPT-99 | P2 · code_gap | Coordinate feedback revision, completion and leaving |
| OPT-100 | P2 · code_gap | Distinguish hash failure and late commit-space rejection in operations |
| OPT-101 | P2 · code_gap | Use lazy rendering for accumulated search pages |
| OPT-102 | P3 · code_gap | Associate input declarations with verification scope |
| OPT-103 | P3 · code_gap | Unify library and detail primary actions |
| OPT-104 | P3 · code_gap | Make invalid save-import errors actionable |
| OPT-105 | P3 · code_gap | Coordinate compatibility freshness after probing |
| OPT-106 | P3 · code_gap | Reject an empty compatibility response that violates the contract |
| OPT-107 | P3 · code_gap | Gate the performance switch by actual consumers |
| OPT-108 | P3 · code_gap | Present native cache observations separately |
| OPT-109 | P3 · code_gap | Label cached search results with source and time |

## Triggers, changes and validation

### OPT-92 · Seal verified S3 objects

**Trigger and effect:** An authorized uploader may reuse an unexpired single-PUT grant when the provider permits overwrites. Archive/APK digests still reject changed bytes; images and review material also need a fixed read identity.

**Change:** Upload to staging, then seal under an identity the uploader cannot rewrite, or consistently bind reads to the verified version/digest and enforced write-once conditions.

**Later validation:** Replay the old PUT and prove delivery still returns verified bytes; cover images, archives, review material and local/multipart controls.

**Existing protection/limits:** No live S3 experiment; provider and deployment conditions apply. This is not anonymous publication or a client-code-execution finding.

**Evidence:** [OPS-04](reviews/2026-12-03-post-v0.9.1/requirements/OPS-04.md) · `OPS-04-F1`

### OPT-93 · Move generated Vulkan cache out of immutable content

**Trigger and effect:** The Vulkan slot writes vk_pipelines.bin into package_root, while cache clearing targets cacheRoot. An otherwise-admitted exact file-set health check can then reject the generated extra file.

**Change:** Use one owned cache scope and migrate only identified generated records; preserve signed resources and player data.

**Later validation:** Exercise first run, cache clear, rerun and full health checks with resource/save identity assertions and standalone compatibility.

**Existing protection/limits:** Software-rendered original modules are unaffected. The secondary health consequence has additional admission preconditions and was not reproduced on a phone.

**Evidence:** [PKG-08](reviews/2026-12-03-post-v0.9.1/requirements/PKG-08.md) · `PKG-08-F1`

### OPT-94 · Release physical input on detach and source changes

**Trigger and effect:** The legacy host can retain physical button/axis mirrors across detach while HID still merges them. Background epoch reset is an existing protection with a different trigger.

**Change:** Release held/latch/axis state per device or input generation and define touch takeover, focus and reconnect behavior.

**Later validation:** Hold input, detach, switch to touch and reconnect; assert no stale input and no release of another device state.

**Existing protection/limits:** Scoped to the legacy consumers. Actual peripheral behavior remains a device acceptance case.

**Evidence:** [RUN-05](reviews/2026-12-03-post-v0.9.1/requirements/RUN-05.md) · `RUN-05-F2`

### OPT-95 · Complete paused settings and same-session return

**Trigger and effect:** The common system-Back menu offers resume and hall return. The legacy landscape editor is a separate path from the shared S17 flow.

**Change:** Add capability-based paused settings while preserving session identity, pause, orientation and apply/cancel semantics.

**Later validation:** Enter settings from pause and apply/cancel/back to the same session without another load or stale audio/input/orientation.

**Existing protection/limits:** Preserve working resume/exit and legacy layout controls; expose only settings with real consumers.

**Evidence:** [RUN-06](reviews/2026-12-03-post-v0.9.1/requirements/RUN-06.md) · `RUN-06-F1`

### OPT-96 · Unify preparation phases and notification actions

**Trigger and effect:** Detail, cards and notifications can diverge in phase wording/progress/actions, including download-byte copy or pause actions during verification/installation.

**Change:** Generate copy and actions from shared task facts and disclose checkpoint-based pause semantics by phase.

**Later validation:** Walk download, verification, extraction, installation, waiting and failure across all surfaces and notification actions.

**Existing protection/limits:** Durable tasks and ready admission already exist; this does not show partial packages becoming playable.

**Evidence:** [APP-07](reviews/2026-12-03-post-v0.9.1/requirements/APP-07.md) · `APP-07-F2`

### OPT-97 · Send a terminal completion notification

**Trigger and effect:** With preferences and OS permission allowed, successful background installation has progress notifications but no dedicated success sender after the work ends.

**Change:** Send idempotent terminal notices, close activity notices and deep-link to the matching task/game without automatically launching gameplay.

**Later validation:** Cover API31–33/34+ scheduling, foreground/background, denied permission, retry and duplicate callbacks.

**Existing protection/limits:** OS permission and user preferences apply; optional auto-start remains outside the current scope.

**Evidence:** [DL-15](reviews/2026-12-03-post-v0.9.1/requirements/DL-15.md) · `DL-15-F1`

### OPT-98 · Preview lost rollback choices before collection

**Trigger and effect:** Collection retains active, one qualifying fallback and save references, but may directly remove other healthy versions without listing lost choices beforehand.

**Change:** Bind a version/byte/reference preview to confirmation, recheck at execution and report real deletion/residuals.

**Later validation:** Cover several healthy versions, save references, active sessions and stale plans; cancelling deletes nothing.

**Existing protection/limits:** Existing retention rules protect the essential versions; no deletion of the sole usable version was found.

**Evidence:** [UPD-03](reviews/2026-12-03-post-v0.9.1/requirements/UPD-03.md) · `UPD-03-F1`

### OPT-99 · Coordinate feedback revision, completion and leaving

**Trigger and effect:** Editable drafts, delayed saves, completion clearing and navigation lack a shared revision owner; leaving confirmation must also follow S21.

**Change:** Model dirty/submitting/acknowledged state, clear only the acknowledged revision, coordinate delayed writes/leaving choices and reject stale navigation callbacks.

**Later validation:** Hold response and persistence, then edit/back/open privacy/re-enter; preserve newer drafts, avoid resurrecting acknowledged drafts and retain exact retry identity.

**Existing protection/limits:** Encryption, a shared lock, submit gating, stable payload/key and saveable page state already exist. Permanent draft loss is not established; revision ownership and explicit leaving confirmation need coordination.

**Evidence:** [candidates](reviews/2026-12-03-post-v0.9.1/reverse/candidates.json) · `REV-FEEDBACK-F1, REV-FEEDBACK-F2`

### OPT-100 · Distinguish hash failure and late commit-space rejection in operations

**Trigger and effect:** Chunk-hash failure is classified as transfer failure while downloading; late commit-space rejection is classified as general installation failure. Aggregation drops the code dimension, so panels cannot group these causes.

**Change:** Use bounded phase/cause classification across client events, service aggregation and operations while preserving exact versions and redaction.

**Later validation:** Inject a bad chunk and final low-space rejection. Compare local codes, opted-in events, aggregates and panels; retain separate cancellation/network/general-install outcomes.

**Existing protection/limits:** Content and space guards remain effective; voluntary samples do not establish population rates. The mandatory-code-on-every-event claim from NFR-10 is dropped; precise local logging remains.

**Evidence:** [OPS-08](reviews/2026-12-03-post-v0.9.1/requirements/OPS-08.md) · `OPS-08-F1, OPS-08-F2`

### OPT-101 · Use lazy rendering for accumulated search pages

**Trigger and effect:** Search accumulates page results in a regular Column/forEach and creates all rows/image consumers. Snapshot limits are finite, but work grows with accumulated results.

**Change:** Use stable-key lazy lists while preserving query binding, scrolling, pagination retry and stale-request isolation.

**Later validation:** Load several pages and inspect visible/offscreen rows, image requests, return position and real memory before asserting performance.

**Existing protection/limits:** No unbounded growth, current-phone slowness or observed OOM is claimed.

**Evidence:** [NFR-01](reviews/2026-12-03-post-v0.9.1/requirements/NFR-01.md) · `NFR-01-F2`

### OPT-102 · Associate input declarations with verification scope

**Trigger and effect:** Operations defaults include controller metadata and detail displays those modes directly; their meaning must match the applicable release/device evidence.

**Change:** Avoid unchecked default modes and distinguish declared, experimental and verified support using applicable evidence.

**Later validation:** Cover touch-only, verified-controller, experimental and required-peripheral entries with accurate detail and pre-download disclosure.

**Existing protection/limits:** Missing device execution alone does not prove a false claim; independent specification adjudication determines the final scope.

**Evidence:** [RUN-05](reviews/2026-12-03-post-v0.9.1/requirements/RUN-05.md) · `RUN-05-F1`

### OPT-103 · Unify library and detail primary actions

**Trigger and effect:** A known-blocked featured installation can still advertise Continue while detail and launch preflight reject it.

**Change:** Project actions from the same active/target, block, repair and module facts and offer the appropriate recovery.

**Later validation:** Compare library/detail for blocked, repair, update and ready cases while retaining final admission checks.

**Existing protection/limits:** Existing blocking and launch checks remain effective; the gap concerns the advertised action.

**Evidence:** [APP-07](reviews/2026-12-03-post-v0.9.1/requirements/APP-07.md) · `APP-07-F1`

### OPT-104 · Make invalid save-import errors actionable

**Trigger and effect:** An unsupported backup schema reaches assertion wording and retry revalidates the same invalid copy.

**Change:** Use stable format/version errors and a new-file selection action while preserving current saves, backups and draft ownership.

**Later validation:** Cover old/unknown schemas, corrupt indexes and valid imports; invalid files explain the issue and allow reselection without replacing saves.

**Existing protection/limits:** Strict admission already prevents invalid save replacement; this is error and recovery UX.

**Evidence:** [APP-07](reviews/2026-12-03-post-v0.9.1/requirements/APP-07.md) · `APP-07-F3`

### OPT-105 · Coordinate compatibility freshness after probing

**Trigger and effect:** A completed GPU retry that changes current graphics identity/capability can leave loaded catalogue/detail showing earlier proof until refresh. A failed retry also needs clear last-success versus current-unknown semantics.

**Change:** Invalidate/re-evaluate by capability revision or disclose last evidence versus current unknown state; keep fresh grant/start admission.

**Later validation:** Start from an applicable result, change retry outcome, then inspect lists, open detail, refresh and admission.

**Existing protection/limits:** Fresh download/start checks remain conservative; this is not an admission bypass. Final normative scope awaits independent review.

**Evidence:** [CAT-05](reviews/2026-12-03-post-v0.9.1/requirements/CAT-05.md) · `CAT-05-F1`

### OPT-106 · Reject an empty compatibility response that violates the contract

**Trigger and effect:** When every requested release becomes invisible, the service can return HTTP200 with empty evaluations although the frozen response schema requires at least one. Partial omission alone does not establish a total-response or instant-unlisting obligation.

**Change:** Return a valid evaluation or explicit unavailability/failure. Validate response shape on the client, reject invalid emptiness, retain the prior trusted snapshot/time and offer appropriate retry.

**Later validation:** Cover all-invisible empty output, valid nonempty output and mixed batches. Invalid emptiness must not advance successful refresh time. Do not silently invent exact result cardinality or atomic cross-request visibility.

**Existing protection/limits:** The original mixed-snapshot claim is narrowed to a response-shape violation. Existing download/start admission remains effective.

**Evidence:** [CAT-08](reviews/2026-12-03-post-v0.9.1/requirements/CAT-08.md) · `CAT-08-F1`

### OPT-107 · Gate the performance switch by actual consumers

**Trigger and effect:** Original 2048/Fifteen expose a performance switch without a consumer. Audio works and touch-pad options are already gated.

**Change:** Declare performance-display capability and hide/disable unsupported options or implement real display before exposing it.

**Later validation:** Toggle and reopen each module; verify real effects and accurate unsupported states without regressing audio/touch settings.

**Existing protection/limits:** Legacy modules do have FPS consumers; the finding does not apply to every runtime.

**Evidence:** [RUN-06](reviews/2026-12-03-post-v0.9.1/requirements/RUN-06.md) · `RUN-06-F2`

### OPT-108 · Present native cache observations separately

**Trigger and effect:** Players see content preparation and generic loading while native-cache creation/reuse/rebuild observations largely remain in logs.

**Change:** Present observed absent/reused/rebuilding/not-required states or real bytes/time; keep unknown totals indeterminate.

**Later validation:** Cover cold, reused, corrupt/rebuilt and not-required caches with accurate states and working cancel/timeout recovery.

**Existing protection/limits:** Real stages and cancellation/timeout already exist; exact native percentages are not required.

**Evidence:** [PKG-08](reviews/2026-12-03-post-v0.9.1/requirements/PKG-08.md) · `PKG-08-F2`

### OPT-109 · Label cached search results with source and time

**Trigger and effect:** Offline same-query retry or restoration can retain results without displaying their cache update time on search.

**Change:** Reuse cache source/catalogueUpdated disclosure while preserving the query and returned rows.

**Later validation:** Cover successful search then offline retry, restoration and changed-query failure with correct time and result ownership.

**Existing protection/limits:** Discover and recovery pages already show time; no synthetic catalogue or block bypass is alleged.

**Evidence:** [APP-05](reviews/2026-12-03-post-v0.9.1/requirements/APP-05.md) · `APP-05-F1`

## Dropped claims and optional enhancements

NFR-01-F1: external end-to-end measurement is already specified; internal markers are not mandatory, so their absence is not a source compliance defect. Physical p95 remains open. NFR-10-F1: exact codes exist in local records and optional observation contracts do not require code on every event, so that mandatory-defect claim is dropped. Both may be enhanced voluntarily and receive no follow-up OPT number here.

## Existing controls and deferred gates

All four rules of DL-06, PKG-06, SAVE-04 and UPD-04 have traced current controls with no confirmed new source gap. SAVE-07 cloud sync remains optional P1 with no hidden upload. DL-15 rate limits/reordering/auto-start remain optional; only the current terminal-notification omission enters this list. A missing field, undeployed alert or unexecuted physical test alone is not treated as a failure.

| Deliverable | Current state | Next prerequisite |
|---|---|---|
| Source/desktop release | v0.9.1 published with recorded public read-back | No new version/tag in this review |
| Formal Android APK and G0 | Private candidates built; complete same-final-APK two-game acceptance open | Physical execution and exact artifact identity |
| Hosted catalogue/storage/PostgreSQL/OIDC/signing/monitoring | Tools/workflows exist; actual deployment deferred | User-supplied destination and real role/migration/recovery/delivery checks |
| Performance/audio/input/orientation/fault recovery | Historical scoped evidence exists; current candidate open | Current APK tests, representative 30-minute play and required fault cases |
| Current-candidate screenshots/game video/GIF | Existing media keeps its 2026-11-07 APK identity | Capture and privacy review after current physical acceptance |

The 75-item ledger remains **2 accepted / 12 pending / 61 deferred_by_user**. Each of the three 360-rule acceptance ledgers remains `unverified_current_candidate`; all four hash guards remain unchanged.

## Execution and documentation corrections

This round performs source/spec/call-path review, review-record integrity/citation checks and documentation/contracts checks. It does not rerun the earlier 192 service, 55 JVM or 149 core cases; their exact-source evidence remains historical. Instrumentation retains its compiled-only scope. See [patch execution](verification/completion-v0.9.1-2026-12-03.json) and [candidate records](verification/completion-v0.9.0-2026-12-02.json).

Both README current-validation links to 0.8.0 and the Chinese current-release navigation to 0.6.1 are corrected here. Historical device tables and old records remain. REV-DOC-F1 is resolved documentation work and receives no future OPT number. Program follow-ups are not implemented in this review.
