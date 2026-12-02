# Post-v0.8.0 source review and optimization backlog

[简体中文](post-release-review-v0.8.0-2026-12-02.zh-CN.md) · [Records / 逐项记录](reviews/2026-12-02-post-v0.8.0/README.md) · [JSON](verification/post-release-review-v0.8.0-2026-12-02.json) · [Checks / 检查](verification/post-release-review-v0.8.0-2026-12-02-checks.json) · [Record checks / 记录检查](verification/post-release-review-v0.8.0-2026-12-02-record-checks.json)

**Further improvements remain: 46 first-pass candidates consolidate into 35 follow-ups, OPT-57–OPT-91.** Prioritize block-state transitions and restoration-evidence freshness, then launch, touch, maintenance and updates. Source gaps, conditional risks, optimization opportunities and specification issues are distinct; they are not all reproduced faults.

Reviewed source: `e0de62874c0b531a95901fbffb4ae9bc220d6264`, 2026-12-02, Asia/Taipei. This round adds review records/navigation only. Program, normative baseline, ledgers, APKs, release tags and historical media remain unchanged. The v0.8.0 source tag is `bbd2b685`; private Android 0.5.0/code5 candidates were built at `4dc837cc`; source/desktop version is 0.8.0.

## Scope and evidence

The inventory contains 90 requirements. The deep pass covers 24 requirements/96 rules across all nine families. Each requirement has its own review context, tracing entry points, callers, guards, persistence, failure/cancellation and counterevidence, followed by distinct code/specification challengers. The other **66 requirements/264 rules are inventory-only**. Historical snapshots cannot be added to claim current full coverage.

First-pass verdicts remain intact; this report, paired challenges and the machine record control final classification. `implemented` means a traced source control exists, not accepted behavior; `partial` does not mean the entire feature is unusable. Validators check structure, references and paired coverage, not the quality of independent judgment.

| Module / 模块 | Requirements / 需求 | Deep / 深查 | Rules / 深查细则 | Selected IDs / 选定编号 |
|---|---:|---:|---:|---|
| APP | 8 | 4 | 16 | APP-03, APP-04, APP-06, APP-08 |
| CAT | 10 | 2 | 8 | CAT-02, CAT-07 |
| DL | 15 | 2 | 8 | DL-08, DL-11 |
| PKG | 9 | 2 | 8 | PKG-05, PKG-09 |
| RUN | 12 | 3 | 12 | RUN-03, RUN-04, RUN-09 |
| SAVE | 8 | 3 | 12 | SAVE-03, SAVE-05, SAVE-06 |
| UPD | 8 | 3 | 12 | UPD-02, UPD-05, UPD-06 |
| OPS | 10 | 2 | 8 | OPS-01, OPS-09 |
| NFR | 10 | 3 | 12 | NFR-03, NFR-06, NFR-07 |


The read-only probe called the actual production search projection: 3 of 4 synthetic cases differed from required NFKC; the ASCII control matched. It also extracted 2 role routes from merged OpenAPI and ran 8 pinned-Starlette matches against explicitly decoded paths; both slash-subject cases failed to match. No handler, DB engine/write, auth request, real ingress, key or signing operation ran.

The initial harness omitted the legacy role route and failed its own route-count assertion. Its selector was corrected; this was a harness correction, not a production failure. The final rerun changed only repository discovery for the retained portable script and records its hash. These results do not establish online requests, Android UI, a real identity provider, phone or deployment acceptance.

## Numbered follow-ups

P1 precedes release of the affected formal capability; P2 covers correctness, reliability or major user flows; P3 covers performance/operations optimization or lower-impact presentation. There are **2 P1, 27 P2 and 6 P3** follow-ups: **24 source gaps, 8 conditional risks and 3 optimization opportunities**. These are **future development or validation**, not implemented in this review.

| ID | Priority / category | Current difference and trigger | Proposed delivery |
|---|---|---|---|
| OPT-57 | P1 · code_gap | **Require newly recorded applicable evidence after a block**：An authorized operator can deselect old evidence before blocking, then reselect the same old row for restoration; the current baseline compares only IDs linked at block time. | Check record creation or block generation as well as applicability and independent review, with the same rule in the API and signer. |
| OPT-58 | P1 · code_gap | **Ordinary unlisting must not clear a severe block**：A scoped oncall or other permitted operator can change blocked to unlisted; a higher signed policy epoch can replace the client block and allow already-installed trusted content to start. | Persist severe blocks separately or require the same fresh evidence/independent approval for this transition; align the API, policy signer and client. |
| OPT-59 | P2 · conditional_risk | **Separate slow startup capability probing from local navigation**：If the first Vulkan probe in a cold process does not return, global readiness and local-library actions keep waiting. | Provide bounded wait, retry and degraded capability states while preserving mandatory installation, save and session recovery gates. |
| OPT-60 | P2 · code_gap | **Persist a minimal recoverable capability snapshot**：Default offline first use retains an opaque compatibility digest without a recoverable capture time, App/OS identity and probe state. | Persist a minimal snapshot with identity and capture time, expose its age/unknown state, and preserve current exact matching and invalidation. |
| OPT-61 | P2 · code_gap | **Explain task notifications and report their actual availability**：Normal first download/update confirmation omits notification purpose; S25 always reports allowed on API31/32 and omits the downloads channel on every supported version. | Explain purpose at task confirmation and display refreshed global/permission and downloads-channel facts. |
| OPT-62 | P2 · code_gap | **Unify search normalization and alias matching**：Queries and stored search projections omit required NFKC; local name search also omits trimming and registered aliases. | Share NFKC/whitespace/case rules across online and local search, and rebuild or migrate stored projections. |
| OPT-63 | P2 · code_gap | **Unify local version/task facts and navigation**：Uninstalled, unfavorited unfinished tasks are absent from local search; cards/detail do not fully separate an available old release from a new release being prepared. S26 omits the old continue target version/size; same-name task history omits target version labels, while actual task bytes remain correctly bound. | Merge installed, favorite and unfinished-task projections; show old-release continuation separately from actual new-task progress and link to the existing task. Label old version/size and task target version from immutable manifests, retaining actual task progress. |
| OPT-64 | P2 · code_gap | **Make search errors and filtered-empty states explicit**：S02 omits pagination/cursor-expiry feedback and an empty-state explanation when filtering hides all loaded results. | Render emptiness from visible results, show pagination errors and a fresh-query action, preserving query/filter context. |
| OPT-65 | P2 · conditional_risk | **Represent opaque identities in role management**：If an issuer emits slash-bearing subjects, ordinary decoded ASGI paths cannot represent them through the current single-segment role routes. | Use a request body or equivalent lossless identity protocol and verify the actual issuer/ingress while preserving permissions and audit. |
| OPT-66 | P2 · conditional_risk | **Refresh launch identity after rollback compensation**：In a specific residual rollback state in an initialized process, successful compensation can change the active release/save group while launch retains the earlier selection. | After recovery, reread and validate active release, save group and launch context under the protected boundary; first establish fault-state reachability. |
| OPT-67 | P2 · code_gap | **Return the existing task on same-target repair reentry**：Repeating redownload for the same exact target from repair returns a generic existing-task error instead of focusing the original task. | Reuse and open the existing task_id for the same game/release/manifest; retain rejection for conflicting targets. |
| OPT-68 | P2 · code_gap | **Unify cleanup capacity previews and factual receipts**：Cancellation/resource/save failures lack detailed partial results and five maintenance actions lack byte previews; S14 can report success after delete=false, and legacy cache targets are not current exchange/transfer cleanup. | Plan recyclable owned objects, recheck references/leases at execution and record actual deleted/residual/unknown amounts with refreshed capacity; expose failure and preserve protected temporary material. |
| OPT-69 | P2 · conditional_risk | **Protect cross-journal references during legacy cleanup**：Two legacy schema-1 VERIFIED journals can share one complete candidate; upgrade keeps a paused owner but cancellation of the duplicate can delete its referenced stage. | Check cross-journal references to canonical stage identity during migration/cancellation; retain any live reference until safely coordinated. |
| OPT-70 | P2 · code_gap | **Preserve manual pause when granting cellular consent**：For a paused task retaining a cellular blocker, the allow-cellular action also changes pause into queued execution. | Separate consent from run intent; preserve pause or explicitly offer a combined allow-and-resume choice. |
| OPT-71 | P2 · conditional_risk | **Recheck remaining storage budget before commit**：If free space drops after the final entry check or before a valid candidate resumes commit, the commit path does not recheck all remaining overhead and required reserve. | Share phase-aware admission, credit trusted allocated archive/resources/indexes and count only remaining work, fresh backup and reserve; preserve valid candidates while waiting. |
| OPT-72 | P2 · code_gap | **Include critical 2048 rules in quick preflight**：After installation, a same-size valid change to 2048 rules.tsv can pass quick checks and then change rules read by the module. | Hash the confirmed critical startup rules against signed indexes; assess other modules against their declarations and retain appropriate on-demand full checks for large assets. |
| OPT-73 | P2 · code_gap | **Persist repair-needed state after launch detects corruption**：If a critical file or READY disappears after initialization, launch is refused but installation remains ready with the same start action. | Under the operation lock, persist confirmed integrity failures and provide repair; do not classify network, policy, capacity or cancellation errors as corruption. |
| OPT-74 | P2 · code_gap | **Align real launch phases, takeover events and timeout recovery**：Public modules do not fully produce/project real preparation phases; runtime_entered precedes loop creation, orientation lacks an explicit event gate, and liveness heartbeats do not cover phase/preflight progress deadlines. | Bind real native phases, emit events at the defined window/loop takeover boundary, align orientation and add safe timeout/retry/exit choices without fabricated timed progress. |
| OPT-75 | P2 · code_gap | **Keep direct-touch gestures owned by one pointer**：A down, B joining, A lifting first and B lifting last can pair B up with A origin; sufficient separation in a legal direction can move the board without a real swipe. | Track gesture owner by pointer ID, finish/cancel when it lifts and never transfer the old origin to another finger. |
| OPT-76 | P2 · conditional_risk | **Synchronize window hit geometry and safe regions**：An in-place resize without create/resume/dirty can leave Fifteen cell/side-button hit geometry stale; an uncropped window containing reserved system space has no system-derived replacement placement. | Propagate resize/config/content-rect and applicable safe bounds, share updated render/hit geometry before input and validate edited positions. |
| OPT-77 | P2 · code_gap | **Keep the legacy layout draft after persistence failure**：A module using the legacy editor can promote/close a draft and log saved after persistence failure, while restart loads the old settings. | Return checked write/close/replace results, retain an editable failed draft/error and promote/close only after successful persistence. |
| OPT-78 | P2 · code_gap | **Complete pre-action deletion and cleanup disclosures**：Save confirmation omits size/latest commit; combined resource/save deletion needs complete save/backup disclosure, while cache/temporary buttons execute immediately. | Use action-specific impact confirmation with game identity, current-save size/commit and backup scope; preserve default keep-saves and allow cancellation before cache/temp work. |
| OPT-79 | P2 · conditional_risk | **Check retained-save identity on reinstallation**：After resources are removed while saves remain and active is cleared, reinstall admission can skip the retained save group; this additionally requires an authorized differing-group release. | Use trusted retained save-index/source identity even without active resources; preserve incompatible saves with an explicit recovery choice and recheck before launch. |
| OPT-80 | P2 · code_gap | **Admit covers/screenshots through controlled image assets**：A scoped editor can write regex-valid internal HTTPS covers; cover upload verifies actual size/digest but lacks image-specific format/pixel admission. | Generate references from controlled image objects, constrain allowed hosts/redirects and image format/dimensions/budgets, retaining actual byte/digest checks without blindly fetching arbitrary URLs. |
| OPT-81 | P2 · code_gap | **Distinguish undeclared limitations from an explicit none-known statement**：Candidate review does not require a completed limitation declaration, leaving undeclared versus explicit none-known insufficiently distinguished; applicable evidence already presents limitations. | Reuse existing declaration/evidence paths, record completion in the review contract and allow explicit none-known without mandating a field name or exposing raw evidence. |
| OPT-82 | P2 · code_gap | **Reuse stable submission identity for feedback retries**：When a feedback request commits but its success response is lost, retry generates a new idempotency key and can create a second ticket. | Retain stable pending intent/key with its content revision until definite success; changed/new feedback gets a new identity, preserving diagnostic consent and receipt privacy. |
| OPT-83 | P2 · code_gap | **Align feedback character length and field-error recovery**：Five supplementary-plane characters satisfy local UTF-16 length 10 but fail server character-count validation, without field-local error recovery. | Use one contract-defined counting/truncation rule without splitting characters and map server field errors back to retained input. |
| OPT-84 | P2 · code_gap | **Make the recovery positive fixture reach its intended assertions**：One startup-recovery positive fixture in SaveRecoveryTest lacks required role/other fields, so strict indexing rejects it before the first positive assertion; later assertions in that method do not cover their target path. | Build a complete valid current-format fixture and validate it first; retain old/bad-format negatives without relaxing production consumers to fit the test. |
| OPT-85 | P2 · code_gap | **Provide independent read-only diagnostics/preservation after migration failure**：Persistent database/migration failure leaves only retry on ready=false; ordinary diagnostics need DAO access and save export depends on the normal screen. | Offer redacted diagnostics independent of healthy DAO and separate user-controlled save preservation from upload; enforce read-only ownership/lease checks without clearing data or touching unknown recovery material. |
| OPT-86 | P3 · code_gap | **Wrap filters as required by the finalized design**：Discovery/search filters use a horizontal scroller when their combined width exceeds the content frame. | Implement C06 wrapping and verify focus order and touch targets with narrow widths and larger text. |
| OPT-87 | P3 · optimization | **Reduce repeated I/O in version/save previews**：S26 initial open or explicit recheck fully validates resources and up to 200 backups per version while holding the global operation lock. | Index/page backup metadata, reuse invalidatable summaries and shorten preview lock occupancy; retain full identity/content checks at confirmation. |
| OPT-88 | P3 · code_gap | **Gate the S17 pad option by game capability**：Public direct-touch puzzles expose a screen-pad option without a consumer for a virtual pad they do not provide. | Show settings according to the selected module capability; hide or clearly label inapplicable options and connect consumers only for supported pads. |
| OPT-89 | P3 · optimization | **Reduce paused-game polling and silent-stream maintenance**：Alive paused original modules poll with a 16ms timeout and maintain zero-output audio when enabled, including reopen/start while paused. | Evaluate event-woken pause loops and control-thread audio suspension/resume, preserving queue/window/route/shutdown wakeups. |
| OPT-90 | P3 · conditional_risk | **Unify no-link ownership checks for manual deletion**：Manual private-tree deletion does not reuse explicit no-link ownership checks; the defensive consistency gap requires an already unexpected private-tree link. | Share fixed-anchor ownership/no-link deletion, reject/quarantine anomalies and retain locks, recovery journals and live-reference guards. |
| OPT-91 | P3 · optimization | **Optionally classify redacted probe failure stages**：The built-in fixed-object probe combines DNS/TLS, HTTP/digest and Range failures into one result, limiting diagnosis granularity. | Add bounded safe failure stages or explicitly bind external layered monitoring, without sensitive URLs/tokens/raw errors. |

## Acceptance conditions and limits

### OPT-57 · Require newly recorded applicable evidence after a block

**Future acceptance:** Cover linked/unlinked old evidence, pre/post-block creation, identity mismatch and independent review; pre-block records must never satisfy the freshness rule.

**Existing controls / limits:** Existing permissions, independent review, exact identity, rights and signing controls still apply. No state-changing or signing experiment ran; this is not anonymous publication.

**Evidence:** [NFR-06](reviews/2026-12-02-post-v0.8.0/requirements/NFR-06.md) · `NFR-06-F1`

### OPT-58 · Ordinary unlisting must not clear a severe block

**Future acceptance:** Cover oncall/publisher unlisting a blocked release, higher-epoch sync and installed launch; keep blocking without restoration approval while preserving normal unlisting semantics.

**Existing controls / limits:** Requires valid scoped credentials, current revision, trusted applicable policy sync and other launch conditions. New downloads/manifests remain gated; no mutation or signing experiment ran.

**Evidence:** [UPD-06](reviews/2026-12-02-post-v0.8.0/requirements/UPD-06.md) · `UPD-06-F1`

### OPT-59 · Separate slow startup capability probing from local navigation

**Future acceptance:** Use controlled slow/nonreturning probe substitutes to verify usable navigation and feedback; unsafe actions must remain blocked until required recovery completes.

**Existing controls / limits:** The probe already runs off the main thread and progress UI exists. No ANR, blank screen or real probe latency was measured.

**Evidence:** [APP-03](reviews/2026-12-02-post-v0.8.0/requirements/APP-03.md) · `APP-03-F1`

### OPT-60 · Persist a minimal recoverable capability snapshot

**Future acceptance:** Verify offline first use, process recreation, App/OS changes and failed probes show the correct capture time and unknown state.

**Existing controls / limits:** Full raw JNI output is not required; exact compatibility matching and invalidation already exist.

**Evidence:** [APP-03](reviews/2026-12-02-post-v0.8.0/requirements/APP-03.md) · `APP-03-F2`

### OPT-61 · Explain task notifications and report their actual availability

**Future acceptance:** Cover API31/32 global disable, API33+ denial and channel disable; downloads remain available after denial.

**Existing controls / limits:** API33+ already reads its real runtime grant. Automatic prompting or mandatory consent is not the requirement.

**Evidence:** [APP-04](reviews/2026-12-02-post-v0.8.0/requirements/APP-04.md) · `APP-04-F1`, `APP-04-F2`

### OPT-62 · Unify search normalization and alias matching

**Future acceptance:** Cover width/compatibility characters, aliases, surrounding whitespace, an ASCII control and projection upgrades.

**Existing controls / limits:** Online ordinary case handling, trimming and alias maintenance already exist. Read-only projection samples confirm the mismatch, not end-to-end UI behavior.

**Evidence:** [CAT-02](reviews/2026-12-02-post-v0.8.0/requirements/CAT-02.md) · `CAT-02-F1`

### OPT-63 · Unify local version/task facts and navigation

**Future acceptance:** After offline recreation, search queued/paused/recoverable-failed tasks; old/new actions and progress retain their own identity without duplicate task creation. Old update facts and historical task targets are clear without duplicating every historical archive cost.

**Existing controls / limits:** The download center and existing detail/favorite routes still manage tasks; this is not data loss or proof the old release cannot continue.

**Evidence:** [CAT-02](reviews/2026-12-02-post-v0.8.0/requirements/CAT-02.md) · [CAT-07](reviews/2026-12-02-post-v0.8.0/requirements/CAT-07.md) · [UPD-02](reviews/2026-12-02-post-v0.8.0/requirements/UPD-02.md) · `CAT-02-F2`, `CAT-07-F2`, `UPD-02-F1`

### OPT-64 · Make search errors and filtered-empty states explicit

**Future acceptance:** Cover expired cursors, pagination network failure and fully filtered results without mixing snapshots or duplicating rows.

**Existing controls / limits:** Resubmitting the same query already refreshes page one; all-status/type and back controls remain available.

**Evidence:** [CAT-02](reviews/2026-12-02-post-v0.8.0/requirements/CAT-02.md) · `CAT-02-F3`, `CAT-02-F4`

### OPT-65 · Represent opaque identities in role management

**Future acceptance:** Cover slash, colon, uppercase and percent characters with one exact identity across authentication, management and audit.

**Existing controls / limits:** Read-only route matching confirms the slash condition. No admin endpoint, real issuer or proxy was exercised; this is not privilege escalation.

**Evidence:** [NFR-06](reviews/2026-12-02-post-v0.8.0/requirements/NFR-06.md) · `NFR-06-F2`

### OPT-66 · Refresh launch identity after rollback compensation

**Future acceptance:** Construct a reachable controlled residual state and verify post-compensation session identity matches active resources/save group; fail closed otherwise.

**Existing controls / limits:** Cold initialization recovers first, ordinary paths are protected and failed recovery blocks launch. Fault reachability, incompatibility and data loss remain unverified.

**Evidence:** [SAVE-05](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-05.md) · `SAVE-05-F1`

### OPT-67 · Return the existing task on same-target repair reentry

**Future acceptance:** Repeated repair/download and page recreation resolve to one task; a different target cannot overwrite it.

**Existing controls / limits:** Normal detail already reuses tasks; owner uniqueness, generations and transactions prevent duplicate resource writes.

**Evidence:** [CAT-07](reviews/2026-12-02-post-v0.8.0/requirements/CAT-07.md) · `CAT-07-F1`

### OPT-68 · Unify cleanup capacity previews and factual receipts

**Future acceptance:** Cover cancelled previews, partial deletion/sync failure, restart/retry and S14 false results; never claim unconfirmed freed space or clear save-exchange/transfers, referenced journals or unique old copies.

**Existing controls / limits:** Real StatFs, some reclamation results, cancellation intent, reference guards and OPT-49 log receipts exist. Resource/save paths check deletion results; no current false-success or numeric-freed-total claim is made for those paths.

**Evidence:** [DL-08](reviews/2026-12-02-post-v0.8.0/requirements/DL-08.md) · [SAVE-03](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-03.md) · [SAVE-06](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-06.md) · `DL-08-F1`, `SAVE-03-F2`, `SAVE-06-F2`

### OPT-69 · Protect cross-journal references during legacy cleanup

**Future acceptance:** Use the traced historical producer format for a dual-journal upgrade fixture; preserve paused-owner recovery and schema-2 isolation.

**Existing controls / limits:** This is a legacy compatibility risk. Actual occurrence and public dual-original APK applicability remain unverified; no installed-resource or save loss is established.

**Evidence:** [DL-08](reviews/2026-12-02-post-v0.8.0/requirements/DL-08.md) · `DL-08-F2`

### OPT-70 · Preserve manual pause when granting cellular consent

**Future acceptance:** Cover network wait followed by pause, recreation, consent and stale notification actions; consent alone preserves pause and explicit resume runs.

**Existing controls / limits:** Task-specific explicit consent and durable tasks already exist; this is not unauthorized cellular traffic.

**Evidence:** [DL-11](reviews/2026-12-02-post-v0.8.0/requirements/DL-11.md) · `DL-11-F1`

### OPT-71 · Recheck remaining storage budget before commit

**Future acceptance:** Cover a late capacity drop, absent/unchanged saves and VERIFIED/DIRECTORY_PUBLISHED recovery without recounting allocated data.

**Existing controls / limits:** 64-bit budgets, StatFs, per-entry/backup checks and failure recovery exist; no ENOSPC, partial activation or data loss was observed.

**Evidence:** [PKG-05](reviews/2026-12-02-post-v0.8.0/requirements/PKG-05.md) · `PKG-05-F1`

### OPT-72 · Include critical 2048 rules in quick preflight

**Future acceptance:** Change 2048 rules to valid same-size content in an isolated copy; reject before launch with repair guidance while valid rules start.

**Existing controls / limits:** Limited to the reviewed 2048 rule resource and post-install local corruption. Full install/repair and runtime-library checks exist; an invalid signed package is not admitted.

**Evidence:** [PKG-09](reviews/2026-12-02-post-v0.8.0/requirements/PKG-09.md) · `PKG-09-F1`

### OPT-73 · Persist repair-needed state after launch detects corruption

**Future acceptance:** Remove a controlled-copy critical file/marker after initialization; repeat launch/recreation retains accurate repair state while unrelated denials keep their category.

**Existing controls / limits:** Preflight already blocks incomplete launch; this concerns state/recovery, not corrupted content already running.

**Evidence:** [PKG-09](reviews/2026-12-02-post-v0.8.0/requirements/PKG-09.md) · `PKG-09-F2`

### OPT-74 · Align real launch phases, takeover events and timeout recovery

**Future acceptance:** Cover ordered preflight/load/graphics/takeover events, slow phases, cancellation and late callbacks; do not gate orientation on first_frame and retain explicit force-exit confirmation.

**Existing controls / limits:** The dedicated GameActivity is already a real window handoff. Identity/generation/nonce/sequence, cancellation, heartbeat and disconnect guards exist. Visible early rotation, a stall or ANR is unproved.

**Evidence:** [RUN-03](reviews/2026-12-02-post-v0.8.0/requirements/RUN-03.md) · `RUN-03-F1`, `RUN-03-F2`, `RUN-03-F3`

### OPT-75 · Keep direct-touch gestures owned by one pointer

**Future acceptance:** Cover both stationary two-finger release orders, legal/illegal directions, CANCEL and lifecycle changes; only a valid same-pointer gesture moves.

**Existing controls / limits:** CANCEL, input epochs and legacy multi-pointer dispatch guards exist. This concerns uninterrupted original-game events; no phone test ran.

**Evidence:** [RUN-04](reviews/2026-12-02-post-v0.8.0/requirements/RUN-04.md) · `RUN-04-F2`

### OPT-76 · Synchronize window hit geometry and safe regions

**Future acceptance:** The first click after a controlled in-place resize matches rendering; later verify real crop/navigation/gesture/cutout combinations without generalizing to every rotation or swipe.

**Existing controls / limits:** Create/resume invalidation, normalized/density geometry and edge clamps exist; the platform may crop the window. No actual overlap or hit mismatch was observed.

**Evidence:** [RUN-04](reviews/2026-12-02-post-v0.8.0/requirements/RUN-04.md) · `RUN-04-F3`, `RUN-04-F4`

### OPT-77 · Keep the legacy layout draft after persistence failure

**Future acceptance:** Use isolated write/short-write/close/replace failure and success cases; failed drafts can retry/cancel and restart matches confirmed success.

**Existing controls / limits:** Limited to modules actually using the legacy host editor. Separate drafts, discard confirmation and temporary replacement exist; this is not a public-original path and no file-fault experiment ran.

**Evidence:** [RUN-04](reviews/2026-12-02-post-v0.8.0/requirements/RUN-04.md) · `RUN-04-F5`

### OPT-78 · Complete pre-action deletion and cleanup disclosures

**Future acceptance:** Cancellation from every route deletes nothing; separate/combined save deletion shows consistent facts, and cache/temp confirmation precedes only the intended safe scope.

**Existing controls / limits:** Separate save/resource/settings confirmations, default preservation, opt-out and backup warnings already exist; this is not unwarned one-click save deletion.

**Evidence:** [SAVE-03](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-03.md) · [SAVE-06](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-06.md) · `SAVE-03-F1`, `SAVE-06-F1`

### OPT-79 · Check retained-save identity on reinstallation

**Future acceptance:** First construct a legal published/module/signed differing-group fixture; verify same-group reload and safe incompatible refusal/choice without changing old saves, or record an invariant proving it unreachable.

**Existing controls / limits:** Signing, policy, slots and ordinary upgrade/import/rollback guards exist. Current fixed public module formats are unchanged; incompatibility or loss is unproved.

**Evidence:** [SAVE-03](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-03.md) · `SAVE-03-F3`

### OPT-80 · Admit covers/screenshots through controlled image assets

**Future acceptance:** Cover private/uncontrolled hosts, nonimages, excessive bytes/pixels and valid images; published/player metadata uses admitted objects.

**Existing controls / limits:** Requires authorized editing and an already visible release. HTTPS regex, object scope, actual size/digest and Coil controls exist; server SSRF, private-network reads and OOM are unproved.

**Evidence:** [OPS-01](reviews/2026-12-02-post-v0.8.0/requirements/OPS-01.md) · `OPS-01-F1`

### OPT-81 · Distinguish undeclared limitations from an explicit none-known statement

**Future acceptance:** Incomplete declarations cannot pass as complete metadata; explicit none-known and actual limits can be reviewed at the current revision and presented accurately.

**Existing controls / limits:** Version/language/input, rights, package validation and independent exact approval exist. Limitations already have an applicable-evidence-to-player-detail presentation path; only declaration completion is missing.

**Evidence:** [OPS-01](reviews/2026-12-02-post-v0.8.0/requirements/OPS-01.md) · `OPS-01-F2`

### OPT-82 · Reuse stable submission identity for feedback retries

**Future acceptance:** Simulate commit plus lost response, recreation and repeated submit; one ticket returns its original receipt while legitimate new feedback remains independent.

**Existing controls / limits:** Same-key/body server replay, encrypted 24h receipts, retained drafts and exclusion exist; server idempotency is not absent and no real feedback was sent.

**Evidence:** [OPS-09](reviews/2026-12-02-post-v0.8.0/requirements/OPS-09.md) · `OPS-09-F1`

### OPT-83 · Align feedback character length and field-error recovery

**Future acceptance:** Cover BMP/ASCII, supplementary characters, mixed text and length boundaries; invalid text is correctable at the field and valid text submits.

**Existing controls / limits:** Ordinary trim/bounds, length guidance and draft retention exist. This is a static mismatch, not absent validation, draft loss or an executed network failure.

**Evidence:** [OPS-09](reviews/2026-12-02-post-v0.8.0/requirements/OPS-09.md) · `OPS-09-F2`

### OPT-84 · Make the recovery positive fixture reach its intended assertions

**Future acceptance:** The fixture passes strict index/identity/chunk geometry checks before target recovery assertions; later run the method on an authorized phone while keeping other recovery tests independently valid.

**Existing controls / limits:** legacyCanonical does not waive preceding field/geometry checks. androidTest was not executed here; this does not invalidate the entire recovery suite or justify weaker production checks.

**Evidence:** [NFR-07](reviews/2026-12-02-post-v0.8.0/requirements/NFR-07.md) · `NFR-07-F1`

### OPT-85 · Provide independent read-only diagnostics/preservation after migration failure

**Future acceptance:** During controlled migration failure, inspect redacted causes and cancel/export permitted preservation data; exclude credentials/raw keys, fail closed for running/unknown ownership and leave original data unchanged.

**Existing controls / limits:** Migration, preservation, retry and normal diagnostic/save routes exist. This concerns an independent persistent-failure entry, not observed database corruption or save loss.

**Evidence:** [NFR-07](reviews/2026-12-02-post-v0.8.0/requirements/NFR-07.md) · `NFR-07-F2`

### OPT-86 · Wrap filters as required by the finalized design

**Future acceptance:** All options remain discoverable without mandatory horizontal dragging under many genres, narrow widths and larger text.

**Existing controls / limits:** Width limits, gutters, navigation and Material touch defaults already exist. No clipping or untappable control was measured.

**Evidence:** [APP-06](reviews/2026-12-02-post-v0.8.0/requirements/APP-06.md) · `APP-06-F1`

### OPT-87 · Reduce repeated I/O in version/save previews

**Future acceptance:** Compare bytes read and lock duration on controlled multi-version/backup data; tampered or stale indexes must not pass final confirmation.

**Existing controls / limits:** This is a source-cost optimization, not measured latency, memory or ANR, and must not weaken final integrity checks.

**Evidence:** [SAVE-05](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-05.md) · `SAVE-05-F2`

### OPT-88 · Gate the S17 pad option by game capability

**Future acceptance:** 2048/Fifteen retain direct touch without an inert pad promise; supported modules persist and apply their actual settings.

**Existing controls / limits:** Both originals already support direct touch; puzzles do not need a new virtual joystick or controller layout editor.

**Evidence:** [RUN-04](reviews/2026-12-02-post-v0.8.0/requirements/RUN-04.md) · `RUN-04-F1`

### OPT-89 · Reduce paused-game polling and silent-stream maintenance

**Future acceptance:** Measure paused activity/benefit on the exact APK and cover resume, route changes, absent windows and shutdown; establish correctness before power claims.

**Existing controls / limits:** Render/input are gated and output is silent. Stream destruction is not mandatory; CPU, power, thermal impact and audible leakage were not measured.

**Evidence:** [RUN-09](reviews/2026-12-02-post-v0.8.0/requirements/RUN-09.md) · `RUN-09-F1`

### OPT-90 · Unify no-link ownership checks for manual deletion

**Future acceptance:** Use isolated nonsensitive targets for normal trees, unexpected links and references; do not claim cross-tree deletion before confirming platform behavior.

**Existing controls / limits:** Requires prior private-tree write capability or anomalous residue. Kotlin traversal bytecode was read, Android libcore internals were not; no ordinary-player escape, actual traversal deletion or loss is established.

**Evidence:** [SAVE-06](reviews/2026-12-02-post-v0.8.0/requirements/SAVE-06.md) · `SAVE-06-F3`

### OPT-91 · Optionally classify redacted probe failure stages

**Future acceptance:** Controlled failures distinguish required layers or map to the external solution; do not infer monthly availability from this item.

**Existing controls / limits:** Independent API/object/signer status, authorization counters, budgets, timestamps/durations and durable alerts exist. External monitoring can satisfy the requirement; this is optional, not a confirmed specification defect or production SLO failure.

**Evidence:** [NFR-03](reviews/2026-12-02-post-v0.8.0/requirements/NFR-03.md) · `NFR-03-F1`

## Rejected or unresolved candidates

- `PKG-09-F3`: The specification does not require repair to keep the same release; existing full-redownload confirmation and module/save guards permit a compatible newer target. Drop the same-release-mandatory defect claim; no silent overwrite or save loss is inferred.

## Existing controls and development order

Unique task ownership/generations, integrity checks, same-volume commit/recovery, runtime leases, save exclusion, exact runtime identity, independent review and signing controls are credited. Evidence cannot be borrowed across devices/versions. New edge cases do not make OPT-01–56 wholly unimplemented.

Under ADR0001, complete the next integrated program/contracts/migrations/UI/regression-definition batch before consolidated validation. Address P1, then touch/recovery/maintenance correctness, then search, notification and preview cost. First establish legal reachable fixtures for conditional risks; arbitrary private JSON, external tampering or assumed platform behavior is not a production premise.

Original optional P1 scope remains separately tracked: CAT-10 favorites/sorting, DL-15 rate/queue controls, RUN-12 additional input capabilities, SAVE-07 accounts/cloud saves and UPD-08 rollout/deltas. Subsets may exist; these are not new P0 defects or accepted features.

## Actual acceptance remains open

The 75-item delivery ledger remains **2 accepted / 12 pending / 61 deferred_by_user**. Each of three candidate ledgers retains 360 `unverified_current_candidate` rules. This review does not invent a product-completion percentage. Phone acceptance and actual deployment remain user-deferred.

Retained host results are 174 service, 50 JVM and 148 core checks (5 local POSIX skips executed by native Linux CI), 8 contract groups, lint 0 errors/23 warnings, and androidTest compilation only. Final-source platform/unified workflows and four-asset public readback retain their recorded identities; none of those program checks was rerun here. Historical lint warnings are not automatically defects or current dependency recommendations.

Both public original games still require G0 in the same exact APK: runtime/input, save, fresh-process reload and safe return. BotW has a separate experimental target. The 2026-11-07 APK screenshots/GIF/silent clips and approximately 7–13 FPS short shrine sample keep their original identity and cannot accept current sustained gameplay, audio, durability or all devices.

[The v0.8.0 source/desktop release](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) and historical readback of all 561 tagged documentation/media files per archive remain unchanged. This review is a subsequent main update, not a rewritten release asset. No browser, USB, Docker, WSL, VM or emulator was used.
