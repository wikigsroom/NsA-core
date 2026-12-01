# System review and optimization backlog · 2026-12-02

[简体中文详细报告](optimization-review-2026-12-02.zh-CN.md) · [Delivery ledger](delivery-ledger.md) · [Individual reviews and challenges](reviews/2026-12-02/README.md)

**There is further work to prioritize: reconcile public distribution with the acceptance scope, bound worker chunk reads, align publication and installation validation, and recover abandoned save-import staging.** Performance, diagnostics, capacity and build reproducibility also have concrete improvement opportunities. No new phone performance result was measured.

The reviewed code revision is `95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`. Dates use Asia/Taipei. This round performed source review, bounded host probes and documentation corrections. Application code, APKs and release tags were not changed. Physical acceptance and actual deployment remain deferred at the user's request.

## Scope and evidence

Five requirements were individually reviewed against their twenty rules: PKG-04, SAVE-04, NFR-02, NFR-09 and NFR-10. Different reviewers attempted to refute the findings. Public APK gates, catalogue query behavior, release paths and documentation entry points were also examined. The other 85 requirements were not individually audited to the same depth; this is not acceptance of all 360 rules.

Six bounded host cases used synthetic data: one valid baseline and five abnormal variants. The largest ZIP was approximately 9 MiB. All reached the production archive verifier, which accepted the variants. This establishes verifier behavior, not publication of an abnormal package or Android execution. There was no OOM experiment, phone interaction, production load test, network access, USB or virtualization in the probes. See the [result](reviews/2026-12-02/package-probes.json) and [reproducible script](reviews/2026-12-02/package_probes.py).

The detailed Chinese report and challenge records distinguish confirmed paths, specification differences, conditional risks, optimization opportunities and deferred acceptance. Initial individual reports retain their authors' original judgments; the consolidated classifications below take precedence where a challenge narrowed a finding.

## Prioritized backlog

P1 means resolve before formal public Android delivery. P2 means the next reliability, capacity or performance round. P3 means maintenance. These priorities do not alter normative requirement priorities or acceptance statuses.

| ID | Priority | Area | Evidence and required improvement |
|---|---|---|---|
| OPT-01 | P1 | Public distribution versus acceptance scope | Public inputs permit only the original 2048 module, while the artifact-bound publication ledger requires two games and BotW-specific observations. Define applicable public/internal gates without weakening G0 or borrowing another APK's evidence. |
| OPT-02 | P1 | Worker chunk bounds | A schema-valid single chunk requested a 9,437,298-byte read and passed verification despite the 8 MiB chunk constant. Validate exact chunk geometry and signed64 semantics before reading; hash through fixed buffers. |
| OPT-03 | P2 | Publication/client validation parity | ISO-control paths, parent-file collisions and inconsistent index summaries can pass the worker and fail on Android. Reject them before publication with shared positive/negative vectors. |
| OPT-04 | P2 | Interrupted save imports | A process termination before the swap journal can leave `import-<old-id>` behind after draft cancellation. Register ownership before expansion and recover or reclaim unreferenced staging safely. |
| OPT-05 | P2 | Index parsing and preflight memory | Index bytes and entries are bounded, but both implementations load full DOMs and create additional collections/encodings. Measure peak memory, then stream to a disk index or document an explicitly accepted bounded alternative. |
| OPT-06 | P2 | Hashing, scans and cancellation | Several full-file hashes lack intermediate cooperative checks; normal paths perform repeated verification passes. Measure read volume and cancellation latency while retaining necessary integrity checks. |
| OPT-07 | P2 | Failed-install disk usage | Failed pre-VERIFIED staging remains owned and can be cleared by retry/cancel. Clarify cleanup timing and show/reclaim unusable bytes without deleting trusted archives, recovery candidates or old copies. |
| OPT-08 | P2 | Diagnostics and maintenance visibility | Preserve stable error codes and exact task/install/session/content/module identities in sanitized records. Observe retention attempts, failures, last success and backlog independently of the main worker heartbeat. |
| OPT-09 | P2 | Catalogue and administration scale | First-page catalogue generation scans all releases; per-item compatibility reads all evidence. Administration filters full collections in memory. Introduce indexed queries/read models and batch reads, retaining visibility and snapshot guarantees. |
| OPT-10 | P2 | Dependency locking and CI inputs | Desktop builds use unpinned root requirements/PyInstaller, and root dependency changes miss the three desktop/core main path filters. Lock the actual platform graphs and cover their inputs. |
| OPT-11 | P2 | One release publisher | Legacy release-event branches can overwrite ZIPs outside the unified manifest/checksum flow if a matching event is delivered. Retain a single publisher and immutable attachments. This is a conditional risk, not an observed v0.5.2 corruption. |
| OPT-12 | P2 | ZIP and restore capacity | Python reads ZIP central-directory metadata before application entry-count rejection. Add pre-allocation budgets. Independently bound authenticated operations-backup restore expansion and temporary disk usage. |
| OPT-13 | P3 | Current versus historical documentation | This round corrected stale v0.4.0 guide wording and a historical phone record labeled as current. Continue deriving public status from one precise version/evidence record. |

## Decisions that matter before the next implementation round

`devtools/hall_distribution.py:50–66,79–95` restricts public production inputs to `nsa-2048-v1` and two specific MIT native libraries. `hall_acceptance.py:16–50` requires all prepublication delivery items to be accepted and binds device evidence to the same APK hash. U-032/U-033 require two games and repeated switching in that final APK; U-044 contains BotW-specific audio acceptance. `packaging/android_release.py:24` also requires `public=true`. There is currently no applicability mechanism separating these scopes.

The internal two-game candidate cannot substitute for a public artifact, and a 2048-only public artifact cannot normally satisfy the whole two-game/BotW ledger. Server configuration and resuming phone tests alone will not resolve this. Define an explicit scope matrix for internal platform G0, public product tests and experimental BotW cases. If public G0 remains a two-game gate, integrate and validate a second publicly distributable real game. Any scope change needs a recorded decision, machine-readable applicability and fail-closed tests; do not skip U-032 or mark deferred evidence accepted. See the [independent scope analysis](reviews/2026-12-02/GATE-scope.md).

The chunk issue is reachable through authorized content-upload/verification workflows; it does not imply anonymous publication access. Fixed `chunk_size_bytes` alone does not constrain each declared length. The documentation validator already has stricter count/offset/last-chunk/signed64 semantics, but production callers do not use them. The host probe demonstrates the missing bound with a small input; no multi-GiB allocation was attempted.

The save issue concerns unowned disk usage after a particular termination/cancel sequence. Ordinary exceptions run cleanup, and a same-ID retry can clean its staging if it reaches that step. The existing committed save is not swapped in the pre-journal window. Neither actual save loss nor inevitable loss after power failure was established. Ancestor-directory durability and conditional device-save roots remain separate unverified risks.

Retention deletion already records an `expired` state and update/revision; it is incorrect to say successful deletion has no record. The missing visibility concerns failed attempts and the retention thread's own success/history. Existing 50 MiB/7-day local limits, 30-day diagnostic retention, independent maintenance and the diagnostic size/whitelist controls should be retained.

Local Room records, installation journals and runtime context already associate precise content/module versions; feedback may also carry the selected game ID. The confirmed error gap is the loss of a stable download code across catch/persistence, plus insufficient transfer references in the diagnostic attachment. Do not report all local version association as missing or upload complete private runtime context to compensate.

## Important exclusions

- Historical records already contain a 15,354,465,247-byte archive with 41,086 files installed on a real phone. Current-candidate cancellation/recovery and peak-memory/space curves remain unaccepted; there was not an absence of all large-package testing.
- Index consumers already impose byte/item limits. Full DOM parsing does not mean the entire game archive is loaded into the Android heap, and no new OOM/ANR claim is supported.
- Failed installation staging has ownership and retry/cancel cleanup. A challenge downgraded “not immediately deleted” to cleanup policy/capacity work, rather than confirmed permanent orphaning or old-version destruction.
- Backend dispatch uses a thread pool, and the reviewed Android network/install paths use IO dispatch. Synchronous callees alone do not establish main-loop/UI blocking.
- Services and Android already have dependency/version locks. They do not cover the separate Windows/macOS desktop dependency graphs. Release-configuration lock coverage still needs direct validation.
- The unified release workflow already performs both platform builds, POSIX checks, manifest/checksum generation, draft read-back and refusal to overwrite an existing release. The legacy risk is conditional on a real release event; default workflow-token recursion is not assumed.
- v0.5.2's four public assets and 396 tracked documentation/media files per ZIP were independently read back. The previous macOS UTF-8 issue is resolved, and no current asset damage was found in this review.
- The app is intentionally Simplified Chinese under the current baseline. Bilingual repository documentation does not imply an omitted mandatory English UI.

## Recommended implementation and acceptance order

1. Resolve OPT-01, then implement the chunk/semantic/save-recovery corrections and structured error association as one source batch. Update contracts, migrations, recovery rules and negative cases before consolidated verification.
2. Measure index parsing, hash/read passes, cancellation, cleanup backlog and query costs. Improve the measured paths while preserving integrity, ownership, policy, snapshot and rollback guarantees. Host fixtures can precede deferred device measurements.
3. Lock actual build graphs and their CI inputs, consolidate publication, and emit precise component/version inventories. Resume dependent real-device and deployment acceptance only when the user restores those activities and supplies the deployment location.

The delivery ledger remains **75 items: 2 accepted, 12 pending and 61 user-deferred**; 45 device and 16 deployment items are deferred. All 360 current-candidate rule records remain `unverified_current_candidate`. These counts measure acceptance state, not a percentage of code completeness.

The published v0.5.2 source/desktop tools remain companions. Android is 0.2.0/code 2; the historical BotW shrine observations were approximately 7–13 FPS. Same-artifact G0, sustained play, sound/performance/fault recovery, current design screenshots/recordings, a public flow without USB forwarding, and the signed Android release retain their own evidence requirements. Source review and the bounded host cases do not satisfy them.
