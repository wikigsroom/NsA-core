# System review after v0.7.0

[简体中文](post-release-review-v0.7.0-2026-12-02.zh-CN.md) · [Requirement records and independent challenges](reviews/2026-12-02-post-v0.7.0/README.md) · [Machine record](verification/post-release-review-v0.7.0-2026-12-02.json) · [Documentation checks](verification/post-release-review-v0.7.0-2026-12-02-checks.json)

**Further work remains. Prioritize publication approval consistency, installation failure propagation and accurate operations observations, then improve recovery choices, evidence explanations and runtime resource handling.** The main OPT-14–31 mechanisms are implemented; their historical absence findings should not be repeated against current source.

Reviewed source: `138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`, dated 2026-12-02, Asia/Taipei. Published v0.7.0 source is `2cd581af9156dd66da65caad1b9d604884c65725`; the difference is publication read-back and documentation, with unchanged application code. Android **0.4.0 / code 4** and source/desktop companions **0.7.0** are distinct identities.

This round adds review records and corrects documentation navigation. It changes no application, APK, published tag or release. Phone acceptance and actual deployment remain user-deferred. No USB, browser, Docker, WSL, emulator or VM was used.

## Coverage and evidence

Dedicated source checks cover **APP-06, CAT-01, CAT-05, NFR-01, NFR-05, NFR-06, NFR-10, OPS-08, OPS-10, PKG-06, SAVE-05, UPD-03 and UPD-05: 13 requirements / 52 rules**. Records retain entry points, callers, enforcement/persistence consumers, searches and limits. Different authors independently challenge code and specification interpretations. The remaining **77 requirements / 308 rules** have not received the same-depth review at this snapshot. Earlier snapshots cannot be added together to claim current acceptance of all 360 rules.

| Evidence | Observation | Does not establish |
|---|---|---|
| Source and independent challenges | Control flow, state dependencies, applicable requirements and narrowed prerequisites | Device execution of every path or an existing production incident |
| Isolated Kotlin selector | C→B can subsequently select C; invalid candidates are skipped | Complete rollback, real saves/signatures/SQLite or physical durability |
| Synthetic compatibility HTTP | Exact-identity negative controls work; experimental evidence stays unverified; some capability changes reuse verified | Physical incompatibility, unauthorized downloads or playable performance |
| In-memory observation service | Identical replay deduplicates; changed content under one event ID rolls back its batch | Android consent/scheduling reproduction |
| Synthetic performance inputs | A report calculated near 30 FPS/pass can archive inputs that replay at 10 FPS/fail | Real FPS or automatic playable admission; both reports remain pending human review |
| Offline document/integrity checks | Text, citations, links and unchanged application/ledgers | App, gameplay or deployment acceptance |

Requirement records preserve **first-pass conclusions**. This report, independent challenges and the machine record determine final classification. `implemented` means a substantive source control, not acceptance; `partial` does not mean the entire feature fails. Priority follows consequence rather than emphatic specification wording.

## Numbered follow-ups

OPT-01–31 retain their identities; this round continues at **OPT-32**. P1 denotes work to resolve before releasing the affected formal capability, P2 correctness/reliability/experience, and P3 lower-impact presentation or documentation. **The 25 rows include code gaps, conditional risks, optimizations and unresolved specifications; they are not 25 reproduced incidents.**

| ID | Priority / class | Current difference and effect | Concrete deliverable |
|---|---|---|---|
| OPT-32 | P1 · privileged control | Reviewer identity alone does not prove affirmative approval; restoration and signer lack a shared current approval fact | Bind approval to release/manifest revision and enforce it across publication, restoration and signing; rejection/change invalidates prior approval |
| OPT-33 | P2 · failure propagation | An internal pre-activation error can return normally to success observations and lose typed diagnostic fields | Propagate structured failure; emit success only on actual success; verify wrapper→runner→diagnostics |
| OPT-34 | P2 · rollback selection | A second rollback can select the newer version, leaving an earlier valid one unreachable through the button | Define predecessor or explicit version choice consistently for rollback and collection |
| OPT-35 | P2 · snapshot policy | A release-only backup stamp can reuse an earlier ZIP after paused-update play advances saves; no demonstrated loss | Decide final pre-activation freshness; if required, bind and recheck committed save revision or actual snapshot |
| OPT-36 | P2 · recovery specification | Detailed rules call for backup choices/impacts while S26 permits explicit refusal | Reconcile the first-release contract; any recovery choice preserves current saves and binds old resources/module/group/backup |
| OPT-37 | P2 · support states | Exact experimental evidence collapses to unverified | Return applicable experimental results without weakening formal verified admission |
| OPT-38 | P2 · evidence applicability | RAM, Vulkan and features are excluded from matching/cache identity; physical regression is unproved | Define release-relevant conditions or reviewed equivalence, then match or conservatively downgrade |
| OPT-39 | P2 · local override | Cards/detail do not fully apply compiled slot/profile/module restrictions; enqueue/preflight still reject | Reuse complete local admission before support presentation and action resolution |
| OPT-40 | P2 · cache reconciliation | A known serious block can leave a current-looking verified/continue state; launch/grant still deny | Explain current blocking separately from historical compatibility, ordinary unlisting and network fallback |
| OPT-41 | P2 · readable evidence | Verified detail lacks readable date/range and evidence action | Provide a redacted identity/date/scene/duration/input/reload/limitations summary, retaining private raw QA access controls |
| OPT-42 | P2 · conditional UI exception | With trusted rotation/revocation prerequisites, retained preview re-entry can throw from composition | Convert invalid preview into failed/recheck state; keep prepare/retry/install revalidation |
| OPT-43 | P3 · historical result | Last genuine install success persists into a later attempt without historical target identity | Bind result to attempt/target or label it as history; never infer OS success from a click |
| OPT-44 | P2 · optional metric identity | Re-consent can regenerate one attempt event with the same ID/different timestamp and reject its batch | Freeze event identity/content or define consent generation; valid replay must not block other events |
| OPT-45 | P2 · Range accounting | 206 is counted successful before range validation; invalid bytes are still rejected | Record validated success and categorize protocol mismatch as Range failure |
| OPT-46 | P2 · launch coverage | Known installed-release preflight failures occur before session creation and lose reportable release identity | Establish trusted launch-attempt identity before preflight, including cancellation/terminal results; do not invent unknown attribution |
| OPT-47 | P2 · server failure grouping | Rejected renewal of a trusted owned download can be recorded under empty global release | Retain trusted download/release attribution for failure; keep unknown requests global |
| OPT-48 | P2 · audit revisions | Mutation-producing App-update publication/new-policy signing lacks concrete revision association; digest/request identity remains | Record created/changed revisions; clarify observed identity for read-only signing without inventing before/after mutations, retaining digest and receipt |
| OPT-49 | P2 · local retention outcome | Cleanup has no completion/residual audit and silently ignores failed deletion | Persist completion/time/count/bytes and residual/failure; never claim undeleted bytes were freed |
| OPT-50 | P2 · startup optimization | Game Activity hashes its entire library on its own UI thread; no measured ANR/target breach | Perform controlled background integrity preparation while retaining final process/file/launch identity checks |
| OPT-51 | P2 · memory optimization | No explicit pre-game release of hall cover references; no measured leak/OOM | Add reversible handoff resource release, measure bitmap retention and test navigation restoration |
| OPT-52 | P2 · optional metric isolation | Network-spanning consent lock can delay readiness/events/exit coordination | Remove upload from critical operation locks, preserving short consent/queue identity checks and withdrawal semantics |
| OPT-53 | P2 · reproducible evidence | Calculations can differ from the subsequently copied/hash-valid input snapshot | Freeze inputs first, calculate and archive from those same bytes, then publish a complete bundle atomically |
| OPT-54 | P2 · field label | Search is placeholder-only despite C05 persistent-label requirement | Keep search-purpose label for filled/restored queries and separate submit-control semantics |
| OPT-55 | P3 · format question | Three-field private READY lacks an explicit mapping to eleven-field normative ReadyMarker; full verification remains | Document the adapter or align format and contract tests; do not infer partial-package activation |
| OPT-56 | P3 · sampling documents | Older engineering table says ≥20 cold-start samples; AC-N01 says ≥30 | Use stricter ≥30 independent samples and define end-to-end cached cold-start/first-visible-content timing |

## Priority boundaries and counterevidence

### Approval and signing

OPT-32 is a **privileged source control gap**. Blocking requires oncall/admin, restoration publisher/admin, plus assigned game scope, valid rights, verified manifest and applicable evidence prerequisites. Distinct reviewers, isolated private keys, purpose separation and digest verification remain implemented. The gap is affirmative/current approval resolution, including fresh independent conditions for restoration after serious blocking.

Both independent reviews retain the bounded invariant. No state-changing/signing probe was executed. This does not claim anonymous publication, publisher-only completion of the whole path, a signed envelope, key leakage or production impact. Check every transition into published rather than patching only one UI action. [Code A](reviews/2026-12-02-post-v0.7.0/refutations/A-code.md) · [Specification A](reviews/2026-12-02-post-v0.7.0/refutations/A-spec.md)

### Installation, rollback and saves

OPT-33 specifically concerns a publication/sync error **before DB activation**: the old active pointer remains, the task stays failed, and `completeTransfer` is not reached. Correct failure propagation, typed diagnostics and optional success observations. Do not describe this as unsafe activation or weaken integrity checks.

OPT-34 proves selector direction only; C may remain healthy and compatible. The stub probe is not end-to-end save/durable rollback evidence. OPT-35/36 are source-supported recovery decisions with unresolved normative scope, not demonstrated player data loss. The preliminary App-update retry backup concern was refuted: UI retry prepares again and snapshots actual files.

Current/previous journal discovery, ownership checks, same-volume publication, DB activation, restart reconciliation, complete positive fixtures and health/reference protection are implemented. PKG-06's four first-pass chains produced no new behavioral gap; physical durability remains untested. [Installation record](reviews/2026-12-02-post-v0.7.0/requirements/PKG-06.md) · [Code B](reviews/2026-12-02-post-v0.7.0/refutations/B-code.md)

### Compatibility and trust

Exact APK, versionCode, registry, slot, runtime fingerprint and driver binding exist. Changed-APK/registry/driver controls downgrade and minimum capability checks reject insufficient declarations. OPT-38 does not repeat the historical unbound-new-APK finding; it concerns the remaining relevant capability/equivalence contract.

OPT-39/40 concern presentation, action explanation and cache reconciliation for known serious blocks. Enqueue/preflight, known policy and service grants retain enforcement. Ordinary unlisting or an arbitrary 403/404 does not itself invalidate historical technical compatibility; explain current availability separately. OPT-41 should expose a redacted player summary, not private raw QA attachments. [Compatibility observations](reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json)

### Performance, experience and operations

OPT-50–52 are source-located performance improvements without new phone latency, dropped-frame, memory, ANR, OOM or deadlock measurements. Awaiting IO is not UI-thread network execution. Existing Coil size resolution, font scaling, scrollable welcome, 520dp frame, 16/24dp gutters and default 48dp targets are credited.

OPT-53 reproduces inconsistent synthetic evidence, but both reports remain `pending_human_review`; no game was automatically promoted to verified. OPT-44–47 concern voluntary cohorts or attributable service requests. Separate denominators, controlled device/version groups, bounded coverage windows, origin GET/Range probes and alert routing exist. Origin checks do not accept a real CDN deployment. [Performance probe](reviews/2026-12-02-post-v0.7.0/probes/nfr05-input-snapshot-race-verified/result.json) · [Deduplication probe](reviews/2026-12-02-post-v0.7.0/probes/ops08_dedup_probe.json)

## Next complete batch and deferred acceptance

1. Resolve the approval fact/state model, failure propagation, metric identity/grouping and audit/cleanup outcomes while retaining permissions, consent and integrity controls.
2. Freeze rollback/snapshot/backup-choice semantics; update affected contracts, durable state, UI and meaningful negative controls together.
3. Complete compatibility explanations, update UI, immutable performance inputs, resource handoff and field labels within the existing Obsidian design.
4. After the full batch is implemented, run consolidated relevant service/Kotlin/contract/recovery/build checks. Avoid tests that merely mirror implementation.
5. When the user resumes phone acceptance and provides deployment location, execute the same exact APK's 2048/Fifteen G0, separate BotW experimental work, save/reload/audio/performance, fault and production delivery/signing/recovery matrices. Then capture current screenshots, GIFs and recordings.

Final artifacts and deployment still require actual component notices/source offers, signer OS/DB privileges, TLS/OIDC, data regions, responsible operators/alert drills and retention-policy verification. This source review neither certifies those external/final-binary facts nor establishes legal noncompliance.

The 75-item ledger remains **2 accepted / 12 pending / 61 deferred_by_user**. Each of the three current candidate requirement ledgers retains 360 `unverified_current_candidate` rules. The two accepted items concern source/companion delivery; these are not an App completion percentage. Historical 2026-11-07 media and BotW's 7–13 FPS short sample retain their actual APK identity.

Only stale current-version/latest-review navigation is corrected here. Prior implementation, acceptance, release tags and evidence remain intact. The existing v0.7.0 [public companion read-back](verification/release-v0.7.0.json) was not repeated or republished; formal Android APK release remains open.
