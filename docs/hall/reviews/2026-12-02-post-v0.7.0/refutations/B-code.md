# Independent code challenge B

Source: 138ec6abf22c541649f1af2a0102c1f5a7e4bcd0 (parent-supplied identity; no Git operation). Role: independent_code. Date: 2026-12-02.

Eight independent checks completed: 6 retain, 2 narrow. Full short-line evidence, guards, exclusions and search scope are in B-code.json. Original firstpass records and the existing benign probe were read; no other refuter conclusions were read. These conclusions do not promote device/deployment acceptance.

| Candidate | Decision | Accepted scope |
| --- | --- | --- |
| OPS-08-F01 | retain | A qualifying regenerated event can repeatedly reject its current upload batch and delay unrelated events in that batch until expiry, clearing, or changed context. This affects optional metrics. |
| OPS-08-F02 | retain | The client Range-success sample can represent a rejected 206 protocol response, leaving Range anomaly accounting inaccurate. |
| OPS-08-F03 | retain | Known-release preflight refusals on this path have local diagnostics/UI error handling but no release-attributed launch/failed observation. |
| OPS-08-F04 | retain | A policy-denied renewal of a trusted known release is counted as failed but loses the exact-release dimension, including scoped-admin visibility. |
| SAVE-05-F01 | narrow | The release-only backup stamp can reuse an earlier valid A snapshot after new A progress is committed while B is paused. Source does not establish revision-based freshness at resumed activation. |
| SAVE-05-F02 | narrow | No supported source entry point coordinates selection of old A plus its g1 backup while preserving current g2 and explaining the effects. Incompatible rollback/import is explicitly refused and data/referenced resources are preserved. |
| NFR10-D01 | retain | A pre-activation publication failure can leave the task failed with blank typed fields while optional install/transfer success observations are attempted. |
| NFR10-D02 | retain | Local collection has no per-run actual cleanup result/completion audit; a false delete is not reported to callers. |

## OPS-08-F01 — retain (0.99)

The consent mutex serializes upload and toggles, but opt-out removes both seen and outbox facts without rotating the task/installation identity. A later automatic storage/network wait retry can preserve generation and failures, recreate the same event ID with a new occurred_at, and reach the immutable-event conflict. No caller removes that rejected item; the transaction prevents partial acceptance of its batch.

Evidence: android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:20–25; android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:41–43; android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:49–52; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:45–49; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:117–122; android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:74–80; services/catalog/metrics.py:62–67; services/catalog/app.py:721–733; docs/hall/reviews/2026-12-02-post-v0.7.0/probes/ops08_dedup_probe.json:20–38.

Guards: Same installation credentials and endpoint, previously accepted event retained by service, opt-out then opt-in, unchanged task generation/failures, and a later automatic rerun. The regenerated event remains within seven days, release/game/access validation passes, and consent/outbox/seen capacity permit recording. The mutex, default-off consent, queue limits, safe identical replay, explicit retries that advance generation, and worker retry caps remain effective.

Excluded: Ordinary replay of the unchanged queued body is safe. Not all retries share identity: manual resume increments generation and classified transfer failure increments failures. No byte-validation, installation or gameplay failure follows from this metrics conflict.

Unverified: Android toggle/scheduling sequence was source-traced only; no device or HTTP run. Existing probe proves service accept/transaction behavior with a synthetic visible release, not Android execution or production incidence.

## OPS-08-F02 — retain (0.99)

The production response helper decides range outcome from status before its caller validates metadata. A wrong-offset 206 therefore records range/succeeded, then the strict validator throws; the later failure is transfer/failed. The consumer groups category/outcome and does not convert that raw error code into a corrected range failure.

Evidence: android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:145–146; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:212–214; android/app/src/main/java/org/nsa/hall/transfer/TransferProtocol.kt:39–44; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:52–54; services/catalog/metrics.py:80–81; services/catalog/metrics.py:93–101; services/catalog/operations_health.py:46–49.

Guards: An observed ranged response is 206 with wrong Content-Range; opt-in, nonblank authorized release and local recording capacity apply. Use a first eligible range/succeeded observation for the attempt; subsequent identical category/outcome observations are deduplicated.

Excluded: Invalid bytes do not pass Range, ETag, chunk or whole-archive validation. The independent origin-health probe is not affected. No malformed response was injected and no device/CDN failure rate was measured.

Unverified: Production incidence and user-visible counts are unmeasured; source ordering is deterministic for the stated input.

## OPS-08-F03 — retain (0.99)

The controller has no current session when a new launch starts. Its two preflight diagnostics omit release, and preflight can resolve an intact known active install then reject low runtime space before session creation. The catch calls finish; its saved/current fallback is null and it forwards blank release, which the observation producer drops. Local diagnostic persistence does not recover a release for metrics.

Evidence: android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:168–175; android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:358–359; android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:369–372; android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:209–210; android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:317–320; android/app/src/main/java/org/nsa/hall/runtime/SessionDiagnostics.kt:84–89; android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:41.

Guards: Fresh launch after initialization, no active runtime/session, valid installed active release/resources/signature/policy/capability, and insufficient runtime working space. Consent would otherwise permit reporting. The case excludes failures before an install can be identified.

Excluded: No claim that unknown games/absent installs require invented release attribution. Session-created launch/runtime failures remain separately observed. No low-space phone scenario was executed.

Unverified: Whether product reporting deliberately excludes all preflight refusals is not explicitly resolved in the reviewed baseline; the implementation itself names this branch launch_failed.

## OPS-08-F04 — retain (0.99)

A valid owned renewal can pass its identity/expiry checks and fail held_grant after loading the exact release. The request-state release label is assigned only after successful dispatch. The error therefore reaches the boundary with the default empty release, and the scoped summary cannot restore the trusted association.

Evidence: services/catalog/app.py:287–292; services/catalog/app.py:132–136; services/catalog/app.py:721–723; services/catalog/app.py:749–750; services/catalog/app.py:660–662; services/catalog/metrics.py:90–98; services/catalog/operations_health.py:67–76.

Guards: Authenticated owner, valid contract/idempotency key, rate limit passed, unexpired active download row and matching object/manifest; denial occurs only at the trusted policy/rights check. Server request counters and optional client outcomes keep their intentionally separate denominators; fresh successful dispatch attribution is implemented.

Excluded: No untrusted caller-supplied attribution for malformed/unknown requests is demanded. No demand for App/device labels on server request counters. Global failure alerting remains present; no deployment request or rate measurement occurred.

Unverified: Real deployment incidence and alert routing were not tested.

## SAVE-05-F01 — narrow (0.97)

The paused-VERIFIED path is reachable at least on API 31–33: pause takes the separate command lock, and legacy cancelJob does not cancel the running worker. The backup can finish, persist save_backup_for=A and VERIFIED, then the generation checkpoint stops it. After the operation lock is released, the model lock and preflight do not forbid playing A merely because this task is paused. Resume can recover the verified candidate, but its backup suppression compares only active release A, not a new save revision.

Evidence: android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:274–277; android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt:73–75; android/app/src/main/java/org/nsa/hall/data/Database.kt:45–46; android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:97–99; android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:191–193; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:104–105; android/app/src/main/java/org/nsa/hall/MainActivity.kt:69–71; android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:356–359; android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:250–255; android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:223–226.

Guards: A has committed valid save data; B declares save compatibility; enough space and signed resources/runtime policy pass. Pause occurs during the backup after the last necessary suspend read and before the post-VERIFIED checkpoint; ordinary synchronous ZIP/fsync/stamp work can finish on API 31–33. A stays active, is played and commits a new revision, then exits fully before B resumes; operationLock and runtime lease still serialize actual snapshot/activation. Recovery at runner startup can finish the same verified journal; the stamp is not automatically invalidated by a new A commit.

Excluded: No mandatory latest-preactivation snapshot guarantee is inferred: SAVE-05.01 requires a recoverable old snapshot/source but gives no freshness interval. No observed lost save, overwritten committed directory or invalid ZIP is claimed. App-update freshness is excluded; this finding concerns content journal recovery only. An uninterrupted installation remains protected by operationLock/idle guards.

Unverified: API >=34 cancellation timing and the complete phone pause/save/resume sequence were not executed. Whether this valid earlier snapshot violates the intended backup-freshness policy requires specification clarification; retain the code fact without claiming a mandatory latest snapshot.

## SAVE-05-F02 — narrow (0.97)

The source confirms that rollback uses only a healthy candidate matching the current save group, and ordinary import checks against the active manifest. A retained A/g1 backup is therefore not a coordinated target-A restore option while B/g2 is active. These are positive safety guards. The baseline is not uniform: SAVE-05.03 asks for backup choices, while S26 explicitly permits incompatible rollback to be refused. Code absence alone does not resolve that specification tension.

Evidence: android/app/src/main/java/org/nsa/hall/transfer/ContentHealth.kt:79–84; android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:425–430; android/app/src/main/java/org/nsa/hall/transfer/SaveManager.kt:135–138; android/app/src/main/java/org/nsa/hall/transfer/SaveExchange.kt:78–80; android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:299–305; docs/product/产品需求细则.md:978; docs/product/页面与交互验收规格.md:389; android/app/src/main/java/org/nsa/hall/transfer/ContentHealth.kt:104–111.

Guards: Authorized future A/g1→B/g2 content transition; A remains locally healthy with compatible installed runtime/resources, and a valid retained g1 backup exists. B has actually committed a g2 save index. Existing App identity, policy and health guards remain required; package existence alone is insufficient.

Excluded: No unsafe automatic downgrade, deleted backup, lost current save or broken rollback safety guard. No claim that the currently public original games actually ship this group transition. Do not classify the explicit refusal itself as a definite requirement violation while S26 permits it.

Unverified: The stronger backup-choice requirement versus permitted explicit refusal needs specification reconciliation before calling this an unconditional implementation defect. No group-transition device run or private player data was inspected.

## NFR10-D01 — retain (0.99)

From a fresh owned installing task, a candidate sync/rename failure can occur inside finish before activate/DB_ACTIVATED. finish catches the ordinary exception, writes warning and bare transferFailure defaults, returns false, and the Unit install caller ignores it. The runner has no intervening checkpoint/result check before success observations. This is a concrete error-classification/optional-observation fallthrough; no database activation is needed for it.

Evidence: android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt:35–42; android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt:46–51; android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:113–118; android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:197; android/app/src/main/java/org/nsa/hall/data/Database.kt:49–50; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:245–246; android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:45; android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:68–69; android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:204–206.

Guards: Fresh run-owned installing row, valid VERIFIED candidate and no concurrent pause/cancel; concrete ordinary I/O exception occurs before activate. Warning/DAO persistence succeeds. To store success samples, usage consent is on, release is nonblank and dedup/outbox capacity allows it. CancellationException propagates; failures outside finish still reach the typed runner catch. Post-DB_ACTIVATED cleanup is a separate path.

Excluded: For this fault, old active pointer remains old; completeTransfer is not reached. No half-installed ready version, save loss, observed disk fault or production corruption. Recovery journal and warning are present and not treated as absent diagnostics.

Unverified: No fault injection, host test or phone run executed; exact device I/O failure incidence remains unmeasured.

## NFR10-D02 — retain (0.99)

Every local retention caller reaches a Unit collector. It subtracts bytes only when File.delete is true, but does not return/record completion, failures, residual size or time. False deletion therefore reaches scheduled success (unless unrelated cancellation remains) and does not gate a new session. Native rotation and server cleanup audit are implemented but do not audit Android collector results.

Evidence: android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:399–403; android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:404–406; android/app/src/main/java/org/nsa/hall/transfer/MaintenanceWorker.kt:21–28; android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt:181–184; android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:145–148; nxnative/dm/android/hall_adapter.c:42–47; services/catalog/maintenance_health.py:20–27; docs/engineering/05-data-state.md:123.

Guards: A local collector selects an over-age or over-budget regular nonsymlink log; no actual false deletion is assumed. Runtime exclusion, 40 MiB native current-session rotation, 8 MiB old-log prelaunch target and bounded structured history remain credited. Server retention delete/result/audit is separate and remains implemented.

Excluded: No observed overbudget/overdue file, device permission failure or permanent growth claim. Normal-path logical 40+8+2 MiB budgeting is not a measured physical SQLite/WAL bound. Android scheduling delay/active-runtime protection is not classified as a defect. No repeat finding against already-audited server retention.

Unverified: Phone scheduling, actual file deletion failures/residual bytes, long-session rotation and physical storage consumption were not measured.

Scope limits: No new test, security experiment, synthetic probe, build, network/server request, device/USB/emulator/app interaction, browser, Docker/WSL/VM, Git operation or subagent dispatch. No application/source/specification edits and no read of other refuters' conclusions. No measured production rates, real I/O faults, data loss, storage overbudget, device freshness sequence or deployment acceptance. App-update freshness, whole-codebase/whole-requirement acceptance, unrelated candidates and historical gate status are outside this challenge.
