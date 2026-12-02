> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

**A — independent code challenge**

Source revision: `e0de62874c0b531a95901fbffb4ae9bc220d6264`. Perspective: code. All five bounded source claims are retained after seeking caller/callee guards, alternate records/routes, transaction/lease controls and library-default counterexamples. No tests, probes, device operations, network/browser use, or program/specification/ledger/Git edits were performed. Practical timing and device acceptance remain unverified.

**APP-03-F1 — retain**

Conditional liveness gap: on the first process-level graphics read, a slow or nonreturning Vulkan loader/API call keeps ready false and leaves the recovery screen without local-library actions for that wait. [C1–C5] Ordinary latency or an ANR is unverified.

Reason: The counterexamples do not break the first-process dependency: initialize holds its initialization/operation locks while calling capability(), and sets ready only afterwards; the UI's local content and bottom navigation remain behind ready. DeviceCapabilities.read synchronously enters the lazy JNI probe, whose loader/instance/properties/cleanup calls have no application deadline. [C1–C5] APP-03.03 explicitly requires a deadline and local actions before a slow probe finishes. [S1]

Preconditions:

- The process graphics lazy has not completed, and initialization reaches capability(). [C1,C3]
- A native loader/Vulkan call is slow or fails to return: an explicit external precondition, not an observed device fact. [C2]
- If a prior background initialization already finished, initialized bypasses this work; this candidate does not apply to that warm path. [C3]

Counterevidence credited:

- The ViewModel and repository use Dispatchers.IO; the recovery UI draws progress and exposes retry after an initialization exception. This refutes a UI-thread-JNI or white-screen claim. [C3–C5]
- The native path creates no logical GPU device/game runtime, bounds its own output/work lists, destroys the instance and closes the loader, and returns an empty result on ordinary failure; the process lazy deduplicates successful/empty results. These reduce cost but supply no deadline for an external native call. [C1,C2]
- The worker's 2-second scopes surround cancellation bookkeeping after cancellation reaches its catch/finally, not the direct ViewModel initialization or nativeProbe. [C4,C6,C7]
- The newer game-service background preparation decision concerns runtime handoff; it is not a replacement for the capability-probe path. [C1–C4,S2]

Limits:

- Unverified: frequency, duration, driver hangs, ANRs, white screens and device acceptance. No probe or test was executed.
- Do not claim an unbounded application loop, a logical-device creation, or that a coroutine timeout alone can terminate JNI; the confirmed property is the missing application wait boundary around the listed synchronous calls. [C1–C4]

Exact absence-search records:

- Pattern `withTimeout|withTimeoutOrNull|\.initialize\(`; scopes: `android/app/src/main/java/org/nsa/hall/MainActivity.kt`, `android/app/src/main/java/org/nsa/hall/data/HallRepository.kt`, `android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt`, `android/app/src/main/java/org/nsa/hall/transfer/TransferWorker.kt`, `android/app/src/main/java/org/nsa/hall/transfer/TransferJobService.kt`, `android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt`, `android/app/src/main/java/org/nsa/hall/transfer/MaintenanceWorker.kt`. No outer deadline found on the direct initialization/probe path; matching worker timeout bodies were inspected. [C1–C4,C6,C7]

Code references: C1 [android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt:11–31](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt#L11>); C2 [android/app/src/main/cpp/bootstrap.c:120–164](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/cpp/bootstrap.c#L120>); C3 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:99–165](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L99>); C4 [android/app/src/main/java/org/nsa/hall/MainActivity.kt:43–57](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/MainActivity.kt#L43>); C5 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:190–215](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L190>); C6 [android/app/src/main/java/org/nsa/hall/transfer/TransferWorker.kt:15–33](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferWorker.kt#L15>); C7 [android/app/src/main/java/org/nsa/hall/transfer/TransferJobService.kt:39–52](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferJobService.kt#L39>).

Specification references: S1 [docs/product/产品需求细则.md:59–68](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L59>); S2 [docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md:17–19](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md#L17>).

**APP-03-F2 — retain**

Default offline first-use collection has no durable capture time plus recoverable App/OS/probe-state capability snapshot; the S20 route reads current values and shows no stored capture age. [C1–C5] This is a collection-record gap, not stale verified admission.

Reason: The default initialization writes a hashed compatibility identity after reading current capabilities, rather than a recoverable measurement/capture record. The hash function retains neither measured_at nor readable capture metadata. Room has a generic facts store, so this conclusion is based on the actual first-use writes and capability consumers, not merely the absence of a named table. [C1–C4] The capture-time/App-system requirement and device-capability data contract remain explicit. [S1,S2]

Preconditions:

- Fresh/default offline first use completes initialization; no voluntary observation/diagnostic or online compatibility request is substituted for its local record. [C2,C6–C8]
- Scope is the first-use collection record, not every later artifact that can contain capability or version data. [C6–C8]

Counterevidence credited:

- The process lazy does retain graphics results; basic fields are read afresh, and a successful GPU digest incorporates Build.FINGERPRINT. There is no claim that capabilities are wholly absent. [C1]
- The cache identity binds exact APK/registry, API/ABI/GPU/driver/page/RAM/Vulkan/features and runtime bindings; changed identities transactionally invalidate game/detail/catalogue compatibility. This credits OPT-15/38 rather than reopening them. [C2,C3,S3]
- The current service matcher checks exact App/registry/runtime/driver and normalized capability scope before returning evidence; missing local capture metadata does not show evidence reuse. [C10,S3]
- Optional observations carry App identity and occurred_at, diagnostics carry App version/current capability, and the online service stores capability requests. These are real alternate records, but observations default off and require consent/release attribution; diagnostic capture requires the separately checked feedback action; online requests do not cover offline first use. [C6–C11]

Limits:

- Absence is scoped to main-source collection/persistence paths below. No live database, player files, upgrade or restart was inspected.
- Unverified: physical upgrade/driver-change behavior. Current hash-based invalidation is implemented and must be preserved. [C1–C3]
- Do not infer that a missing named Room entity alone proves missing persistence: facts can store arbitrary records. [C4]

Exact absence-search records:

- Pattern `measured_at|probe_state|capture_time|captured_at|device.capability|capability.snapshot|capability-record|DeviceCapabilities|nativeProbe`; scopes: `android/app/src/main`. No collection-time/probe-state snapshot implementation matched; actual DeviceCapabilities and initialize writes were read. [C1–C4]
- Pattern `capabilit`; scopes: `android/app/src/main/java/org/nsa/hall (all *.kt)`. Read the capability/hash/default-init and conditional observation/diagnostic consumers; default first-use persistence was inspected directly. [C1–C7,C9–C11]

Code references: C1 [android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt:11–31](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/DeviceCapabilities.kt#L11>); C2 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:116–164](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L116>); C3 [android/app/src/main/java/org/nsa/hall/security/CompatibilityCache.kt:7–17](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/security/CompatibilityCache.kt#L7>); C4 [android/app/src/main/java/org/nsa/hall/data/Database.kt:73–82](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/Database.kt#L73>); C5 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:343–348](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L343>); C6 [android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt:36–75](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/UsageObservations.kt#L36>); C7 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:691–700](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L691>); C8 [services/catalog/app.py:266–276](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/services/catalog/app.py#L266>); C9 [android/app/src/main/java/org/nsa/hall/data/Preferences.kt:11–18](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/Preferences.kt#L11>); C10 [services/catalog/compatibility.py:8–72](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/services/catalog/compatibility.py#L8>); C11 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:661–676](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L661>).

Specification references: S1 [docs/product/产品需求细则.md:59–68](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L59>); S2 [docs/engineering/05-data-state.md:23–35](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/05-data-state.md#L23>); S3 [docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md:11](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md#L11>).

**APP-04-F1 — retain**

A user starting a normal game download/update without first visiting download/permission settings receives no in-context explanation of task notification purpose before confirmation/submission. [C1–C3] This is a copy/flow gap, not an authorization or execution bypass.

Reason: Detail and game-update share a download dialog explaining bytes, space, cellular consent and experimental support, then invoke enqueue directly. enqueue verifies admission/space/grant and persists/submits the task without a notification-purpose UI step. [C1,C2,C4] Settings explanations exist outside this task-start path. [C3] APP-04.01 explicitly requires use-time explanation. [S1]

Preconditions:

- A new game transfer is started from detail/game-update, rather than opening an existing transfer. [C1]
- The relevant first-use case has not already learned the notification explanation by visiting settings. [C3]

Counterevidence credited:

- Settings describe completion/exception notifications, OS control and the in-App progress fallback; OS requests occur only through explicit settings actions, and the permission callback uses the OS result. [C3,C7]
- Actual execution has a clearly named NsA game-download notification with progress text and pause/cancel actions. This refutes any claim that no task notification exists, but it is built after confirmation and is not a first-task purpose explanation. [C2,C4,C6]
- Admission, storage, grant and platform scheduling checks remain; no notification grant is fabricated by enqueue, and the manifest requests no all-files permission. [C4,C5,C8]

Limits:

- No test/device run. This record does not require notification authorization to become a download prerequisite, or claim that denial blocks the task centre.
- Keep the conclusion about a missing explanation at task start; notification delivery and platform acceptance are separate behaviors. [C2,C4–C6]

Exact absence-search records:

- Pattern `POST_NOTIFICATIONS|notifications\.launch|areNotificationsEnabled|getNotificationChannel|NotificationManagerCompat`; scopes: `android/app/src/main`. Permission requests resolve only to the two settings controls. The complete normal confirmation, enqueue and scheduler/notification construction paths were inspected. [C2–C8]

Code references: C1 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:283–286](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L283>); C2 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:416–422](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L416>); C3 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:338–372](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L338>); C4 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:293–310](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L293>); C5 [android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt:30–71](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt#L30>); C6 [android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt:91–107](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt#L91>); C7 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:152](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L152>); C8 [android/app/src/main/AndroidManifest.xml:1–9](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/AndroidManifest.xml#L1>).

Specification references: S1 [docs/product/产品需求细则.md:75–84](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L75>).

**APP-04-F2 — retain**

S25 always labels system notifications allowed on API 31/32, even under the explicit precondition that app notifications are disabled. API 33+ correctly reads its runtime grant but does not report downloads-channel availability. [C1–C3] No OS authorization bypass is established.

Reason: For supported API 31/32, the S25 condition short-circuits on SDK<33 and always renders 已允许; it cannot reflect an app notification switch being off. On API 33+, it reads the real POST_NOTIFICATIONS grant but never the downloads channel. [C1–C3] Thus the app-level false-positive branch survives independently of any return/recomposition timing, and channel availability is a separate missing fact required by S25. [S1,S2]

Preconditions:

- API 31/32 (within minSdk 31 support) with the app notification switch off; open/re-enter S25 so its branch is evaluated. [C1,C2] Switch behavior is an external platform precondition, not a reproduced device state.
- Separate completeness case: API 33+ runtime grant is allowed while the downloads channel is disabled. Channel identity is implemented; its disabled state was not exercised. [C1,C3]

Counterevidence credited:

- API 33+ uses ContextCompat.checkSelfPermission rather than locally granting itself permission; its allowed state is true for the runtime permission even when a channel is disabled. Treat that channel case as incomplete availability reporting, not a false runtime-grant claim. [C1]
- The real package system-settings action is always present and the request callback records the OS result. Permanent-denial navigation is not missing. [C1,C4]
- UIDT scheduling checks eligibility; notification setup failures persist system_paused, and cold-start reconciliation preserves tasks for explicit continuation. Status-display incompleteness does not remove these controls. [C6,C7]

Limits:

- Unverified: whether a particular return from system settings re-executes the relevant Compose scope. onResume has no explicit notification refresh, but that absence alone cannot show every resumed frame is stale. [C1,C5]
- No device settings were changed, and no notification/permission/OS execution was probed. API 33+ channel-disabled text remains a completeness issue, not proof of forged authorization. [C1,C3]

Exact absence-search records:

- Pattern `areNotificationsEnabled|getNotificationChannel|NotificationManagerCompat|IMPORTANCE_NONE|ACTION_APP_NOTIFICATION_SETTINGS|POST_NOTIFICATIONS|notifications\.launch`; scopes: `android/app/src/main`. No app-switch/channel-availability reader matched. All POST_NOTIFICATIONS/request matches and S25 plus onResume were read; channel creation exists in HallApplication. [C1,C3–C5]

Code references: C1 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:367–372](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L367>); C2 [android/app/build.gradle.kts:21–25](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/build.gradle.kts#L21>); C3 [android/app/src/main/java/org/nsa/hall/HallApplication.kt:16–20](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/HallApplication.kt#L16>); C4 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:152](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L152>); C5 [android/app/src/main/java/org/nsa/hall/MainActivity.kt:109–117](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/MainActivity.kt#L109>); C6 [android/app/src/main/java/org/nsa/hall/transfer/TransferJobService.kt:24–45](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferJobService.kt#L24>); C7 [android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt:30–84](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt#L30>).

Specification references: S1 [docs/product/产品需求细则.md:75–84](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L75>); S2 [docs/product/页面与交互验收规格.md:372–375](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E9%A1%B5%E9%9D%A2%E4%B8%8E%E4%BA%A4%E4%BA%92%E9%AA%8C%E6%94%B6%E8%A7%84%E6%A0%BC.md#L372>).

**APP-06-F1 — retain**

When the intrinsic combined chip widths exceed the content frame, the discovery/search filters remain a horizontally scrolling strip rather than wrapping their options. [C1,C2] No clipping, inaccessible target or specific failure width was measured.

Reason: Both shared functions are unconditional Row(horizontalScroll(...)) containers, used by both discovery and search. There is no width/fontScale-dependent replacement or wrapping group in those paths. [C1,C2] C06 explicitly requires no forced horizontal dragging, while ADR 0014 keeps the frozen design authoritative. [S1,S2]

Preconditions:

- Discovery or search renders GenreChips/CatalogueFilters. [C1]
- Combined chip widths exceed the available frame (for example in a narrow/enlarged-text configuration); the actual threshold is unverified. [C2,C3]

Counterevidence credited:

- The FilterChip calls retain visible Chinese labels, selected values/callbacks and an explicit minimum 48dp height; horizontalScroll preserves an access path. Do not convert this into a missing-touch-target or wholly unreachable-option finding. [C2]
- The hall has a 520dp maximum frame, 16/24dp gutters, fontScale-aware library columns, a scrollable welcome, and the OPT-54 persistent search label/keyboard action. None conditionally replaces the two filter rows. [C2–C5]
- The locked dependencies are Compose foundation/layout 1.9.4 and Material3 1.4.0; no custom FilterChip implementation or minimum-interactive-size override matched the UI source search. The conclusion relies on the explicit Row/scroll structure, not a guessed Material default visual height. [C2,C6]

Limits:

- Unverified: device/font/window measurements, TalkBack traversal, keyboard/gamepad focus and practical severity. No tests or UI were run.
- The claim concerns group wrapping. Text(label) has no explicit maxLines=1, so do not assert that the label component itself categorically forbids multiline text. [C2]
- Pinned dependency source jars were not present in the searched local module caches; internal library defaults were not independently inspected. They are not used to infer a touch-target defect.

Exact absence-search records:

- Pattern `FlowRow|GenreChips|CatalogueFilters|horizontalScroll|LocalMinimumInteractiveComponent|fun FilterChip`; scopes: `android/app/src/main/java/org/nsa/hall/ui`. Only the two shared unconditional scroll rows and their four callers matched; no alternate wrapping implementation or target-size override matched. [C1,C2]
- Pattern `*sources.jar`; scopes: `tools/hall/gradle-home/caches/modules-2/files-2.1/androidx.compose.foundation/foundation-layout-android/1.9.4`, `tools/hall/gradle-home/caches/modules-2/files-2.1/androidx.compose.foundation/foundation-android/1.9.4`, `tools/hall/gradle-home/caches/modules-2/files-2.1/androidx.compose.material3/material3-android/1.4.0`. No source jars found; no download or build was attempted.

Code references: C1 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:222–265](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L222>); C2 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:475–477](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L475>); C3 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:197–198](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L197>); C4 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:231–246](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L231>); C5 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:449–463](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L449>); C6 [android/app/gradle.lockfile:21–26](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/gradle.lockfile#L21>).

Specification references: S1 [docs/design/obsidian-portrait/05-components-copy.md:5–14](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/design/obsidian-portrait/05-components-copy.md#L5>); S2 [docs/engineering/decisions/0014-health-admission-signing-and-operations.md:15](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/decisions/0014-health-admission-signing-and-operations.md#L15>); S3 [docs/product/产品需求细则.md:113–116](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L113>).
