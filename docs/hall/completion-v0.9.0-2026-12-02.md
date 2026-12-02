# OPT-57–91 · Complete development batch

2026-12-02. This implements all **35 follow-ups** from the post-v0.8.0 review: 2 P1, 27 P2 and 6 P3. That review deeply inspected 24 requirements / 96 rules; the remaining 66 / 264 were inventory-only. This batch does not imply acceptance of the whole specification.

Source targets Android **0.6.0/code 6**, catalogue projection **4**, HTTP extensions **1.5.0 (59 operations / 52 paths)**, with Room **4** and runtime ABI **1** unchanged. Public reference modules remain exactly the original MIT 2048 + Fifteen. Commercial game code/data, keys, player saves and private APKs stay private.

[ADR 0016](../engineering/decisions/0016-launch-maintenance-and-publishing-boundaries.md) · [Operations / 操作迁移](operations-v0.9.0-2026-12-02.md) · [Verification / 执行记录](verification/completion-v0.9.0-2026-12-02.json)

| ID | Implemented behavior | Primary source | Verification scope |
| --- | --- | --- | --- |
| OPT-57 | Require post-block server evidence registration revision | [approvals.py](../../services/catalog/approvals.py) | HTTP + shared API/signer resolver |
| OPT-58 | Unlisting preserves serious blocks, including legacy bypass rows | [app.py](../../services/catalog/app.py) | HTTP + signed policy |
| OPT-59 | Background capability probe and native module loading | [DeviceCapabilities.kt](../../android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt) | Android/native build; phone responsiveness deferred |
| OPT-60 | Persist minimal capability capture and provenance | [DeviceCapabilities.kt](../../android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt) | Android build; hung-driver phone case deferred |
| OPT-61 | Task-time notification purpose and real OS/channel status | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build; permission device cases deferred |
| OPT-62 | Normalized remote/local name/alias search and projection rebuild | [db.py](../../services/catalog/db.py) | HTTP migration + compiled Android ICU test |
| OPT-63 | Local pending tasks and distinct active/target version facts | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build; visual device check deferred |
| OPT-64 | Search retry, expired-cursor refresh and filtered-empty state | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | HTTP existing cursor regressions + Android build |
| OPT-65 | Body-based opaque-subject role management with guards | [app.py](../../services/catalog/app.py) | HTTP opaque subject / CAS / self-change |
| OPT-66 | Recover save rollback before final launch selection | [SessionController.kt](../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) | Existing recovery tests + Android build |
| OPT-67 | Return/focus same-target task without automatic resume | [HallRepository.kt](../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) | Compiled isolated Room regression |
| OPT-68 | Cleanup preview and actual deleted/residual/unknown receipts | [OwnedCleanup.kt](../../android/app/src/main/java/org/nsa/hall/transfer/OwnedCleanup.kt) | JVM no-follow/measurement + compiled Room stale-plan regression |
| OPT-69 | Protect legacy shared staging/replaced journal references | [Installation.kt](../../android/app/src/main/java/org/nsa/hall/transfer/Installation.kt) | Android build; legacy fault case deferred |
| OPT-70 | Cellular consent preserves manual pause | [Database.kt](../../android/app/src/main/java/org/nsa/hall/data/Database.kt) | Compiled isolated Room regression |
| OPT-71 | Phase-aware commit space admission preserves candidates | [InstallCommit.kt](../../android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt) | JVM pre/post-publication admission failure and resume |
| OPT-72 | Quick preflight hashes bundled critical startup data | [StorageReconciliation.kt](../../android/app/src/main/java/org/nsa/hall/transfer/StorageReconciliation.kt) | Contracts/native/Android builds; corruption phone case deferred |
| OPT-73 | Persist repair-required after integrity failure | [HallRepository.kt](../../android/app/src/main/java/org/nsa/hall/data/HallRepository.kt) | Android build + compiled storage reconciliation regression |
| OPT-74 | Truthful stages/window takeover, timeout, cancellation and help | [SessionController.kt](../../android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt) | Native/Android builds; stage/orientation device acceptance deferred |
| OPT-75 | Own each gesture by pointer ID | [touch_owner.h](../../android/native-games/touch_owner.h) | Actual C helper event-sequence regression |
| OPT-76 | Refresh hit/render geometry and actual safe bounds | [game.c](../../android/native-games/2048/game.c) | Native builds/geometry regression; conditional device check deferred |
| OPT-77 | Legacy layout persistence failure retains draft and retry | [front_android.c](../../nxnative/dm/android/front_android.c) | Native compile; injected device IO failure deferred |
| OPT-78 | Disclose size, scope, commit time and preservation before deletion | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build + compiled stale-plan regression |
| OPT-79 | Admit retained saves by source/group after resource deletion | [SaveManager.kt](../../android/app/src/main/java/org/nsa/hall/transfer/SaveManager.kt) | Compiled isolated retained-save regression |
| OPT-80 | Controlled cover/screenshot format, dimensions and byte budgets | [media.py](../../services/catalog/media.py) | HTTP delivery + invalid raster/budget regressions |
| OPT-81 | Explicit limitations declaration bound into approval | [approvals.py](../../services/catalog/approvals.py) | HTTP approval and shared resolver regression |
| OPT-82 | Persist feedback body, diagnostic reference and idempotency key | [FeedbackOutbox.kt](../../android/app/src/main/java/org/nsa/hall/data/FeedbackOutbox.kt) | HTTP receipt/Unicode regression + Android build |
| OPT-83 | Unicode code-point limits and field-local errors | [UserText.kt](../../android/app/src/main/java/org/nsa/hall/data/UserText.kt) | JVM surrogate/code-point boundaries + HTTP limits |
| OPT-84 | Repair save-recovery positive fixture, keeping strict consumer | [SaveRecoveryTest.kt](../../android/app/src/androidTest/java/org/nsa/hall/SaveRecoveryTest.kt) | Instrumentation compiled only, execution deferred |
| OPT-85 | DAO-independent recovery diagnostic and preservation export | [RecoveryAccess.kt](../../android/app/src/main/java/org/nsa/hall/transfer/RecoveryAccess.kt) | Android build; persistent migration fault device case deferred |
| OPT-86 | Wrap filter chips per the finalized design | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Android build; font/width device screenshots deferred |
| OPT-87 | Lightweight cached rollback previews with full confirm validation | [ContentRollback.kt](../../android/app/src/main/java/org/nsa/hall/transfer/ContentRollback.kt) | Android build; large-backup device timing deferred |
| OPT-88 | Hide unsupported screen-pad options for direct-touch games | [HallApp.kt](../../android/app/src/main/java/org/nsa/hall/ui/HallApp.kt) | Registry contract + Android build |
| OPT-89 | Event-woken paused loops and control-thread audio lifecycle | [game.c](../../android/native-games/fifteen/game.c) | Native compile; no power/performance measurement claimed |
| OPT-90 | Shared owned no-follow tree deletion | [DurableDirectories.kt](../../android/app/src/main/java/org/nsa/hall/transfer/DurableDirectories.kt) | JVM link rejection; OS-specific execution scope recorded |
| OPT-91 | Safe health-probe failure stages | [operations_health.py](../../services/catalog/operations_health.py) | DNS/TLS/timeout redaction regressions |

## Verification and delivery boundaries

The complete source/contracts/regression/documentation batch precedes consolidated checks. Actual outcomes and corrections belong in the verification record; no pass is declared in advance. Compiled instrumentation is not an executed phone test.

Phone acceptance and actual deployment remain user-deferred. No USB, emulator, Docker, WSL or VM is invoked. The 75-item delivery ledger and three 360-rule candidate ledgers retain exact bytes and statuses. Current-candidate G0, audio, input, save/reload, orientation, fault, performance and production gates require exact-artifact evidence. Existing screenshots/GIF/MP4 retain their 2026-11-07 APK identities and cannot stand in for new media.


实际集中结果 / Consolidated host results: **186 service; 55 JVM (0 skipped); 149 core (5 local POSIX skips); 8 contract groups; lint 0 errors/29 warnings; instrumentation compiled only.** 原始日志和两项初次修正均留存。Ledger hashes unchanged; no phone/deployment acceptance. Exact-source native/APK build and remote workflow results are recorded separately as completed.


Final layout boundary: cancellation after an uncertain rename now restores/syncs the committed layout; a failed restoration retains the draft and reports failure. Six native sources and the actual geometry regression passed again. 保存替换结果不确定时，取消须先恢复并确认原布局；恢复失败继续保留草稿。私有候选将按这次修正后的提交重新构建，不沿用初次候选身份。


Both current private 0.6.0-candidate/code 6 APKs compiled and verified at source `89ea2afb`: originals 70926530 bytes (`7c8eda5be0c6…`), with experimental BotW 78396901 bytes (`5641d7ec5a3b…`). All 145 legacy native sources rebuilt, zero cached/failed. Exact identities/paths are in the execution record; neither APK was uploaded or run on a phone. 初次 `50b6f26` 候选已被本次布局取消边界修正后的候选取代；源码/桌面工具标签与 Android 编译提交分别记录。
