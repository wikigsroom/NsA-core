# NsA player and operating guide

Published source/desktop companion **[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)**, tag `858c7aa`: all required Windows/macOS/Linux release checks and the Android source workflow succeeded. Four public assets were independently downloaded and verified, including exact hashes/CRC/VERSION/dependencies/SBOM and **752 tagged documents/media per archive**. [Readback](verification/release-v0.10.0.json) · [18-item completion](completion-v0.10.0-2026-12-03.md). Android 0.7.0/code 7 candidates remain private at source `912ae84`; phone/deployment acceptance remains user-deferred.

Current implementation batch: **all 18 OPT-92–109 source follow-ups**, Android **0.7.0/code 7**, HTTP extensions **1.6.0**. [Implementation](completion-v0.10.0-2026-12-03.md) · [Bilingual player/migration guide](operations-v0.10.0-2026-12-03.md) · [Actual checks and candidate identities](verification/completion-v0.10.0-2026-12-03.json). Host checks passed: **202 service, 68 JVM, 149 core cases (five local POSIX skips assigned to required Linux CI), eight contract groups and nine native syntax entries**; lint zero errors/29 warnings, instrumentation compiled only. Both private Android 0.7.0/code 7 candidates were freshly compiled and fully verified at `912ae84`, including actual optional ELF exports; all 145 legacy native sources were recompiled. Source/tool publication uses the required Windows/macOS/Linux release workflow and uploaded-byte readback. Device acceptance and deployment remain user-deferred. Prior release/test/media paragraphs below retain their historical scope.

Previous formal source/desktop companion **v0.9.1** is published with four independently verified assets and 668 exact tagged docs/media per archive. [Release](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1) · [Read-back / 回验](verification/release-v0.9.1.json) · [RLS migration / 权限迁移](operations-v0.9.1-2026-12-03.md). Android 0.6.0/code 6 candidates retain source 89ea2af; phone/deployment acceptance remains deferred.

Latest systematic review: [中文](post-release-review-v0.9.1-2026-12-03.zh-CN.md) · [English](post-release-review-v0.9.1-2026-12-03.md) · [Records](reviews/2026-12-03-post-v0.9.1/README.md).

Previous batch implemented all 35 OPT-57–91 follow-ups: Android 0.6.0/code 6, projection 4, HTTP extensions 1.5.0, Room 4 and ABI 1. [Implementation / 实施对照](completion-v0.9.0-2026-12-02.md) · [Operations / 中英操作](operations-v0.9.0-2026-12-02.md) · [Verification / 实际记录](verification/completion-v0.9.0-2026-12-02.json). Phone/deployment acceptance remains user-deferred; older release and media identities below remain historical.

Previous Android **0.5.0 / code 5**: [25-item implementation](completion-v0.8.0-2026-12-02.md), [complete operations/migration](operations-v0.8.0-2026-12-02.md), [execution record](verification/completion-v0.8.0-2026-12-02.json). Management offers explicit version/save recovery; details expand redacted evidence, updates label historical targets, and initially disabled observations cancel registered calls on withdrawal. The 0.4.0, release and phone records below retain their historical scopes.

[v0.8.0 source/companion release / 源码与配套工具正式版](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) · [Public read-back / 公开回验](verification/release-v0.8.0.json): four assets verified; both archives match 561 tagged documentation/media files. Android phone/deployment acceptance remains user-deferred.


[Previous source 0.4.0 / code 4: health/rollback, exact compatibility, isolated signing, offline notices and operations](completion-round-2026-12-02.md). [Concrete operator/capture commands](completion-operations-2026-12-02.md). [Previous 0.3.0 batch](optimization-round-2026-12-02.md) retains its historical scope.

The user deferred new-device acceptance and actual deployment; existing media identifies its historical APK.

The [post-v0.7.0 system review](post-release-review-v0.7.0-2026-12-02.md) follows 13 requirements / 52 rules with independent challenges and follow-ups continuing at OPT-32. The remaining 77 requirements / 308 rules have not received the same-depth review. The [previous report](post-release-review-2026-12-02.md) retains its source scope.

[简体中文](README.zh-CN.md) · [Project README](../../README.md) · [All documentation](../README.md) · [Actual media](../media/README.md)

NsA's intended flow is **install → find → download → prepare → play → save → return** in one Android app. This guide describes implemented behavior. A catalogue operator prepares supported content and a matching app beforehand. [v0.8.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) covers source and Windows/macOS companion authoring tools; formal assets pass the unified CI build and read-back process before publication. The local two-game APK and a hosted public catalogue are not included.

## Orientation and navigation

The finalized Obsidian interface is dark and portrait. Discovery, Library, Downloads and Settings are the four root tabs. Game details, management, saves and help are secondary pages with Back navigation. Opening a cover does not start the game. Only the actual game activity enters landscape. Cancellation, failed launch and normal exit return to the source portrait flow, preserving navigation context where available.

![Actual portrait library](../media/session-library.png)

The current app UI is Simplified Chinese. Names below include the visible Chinese labels where useful.

## First opening and game discovery

Complete the welcome page. The app records local preferences and creates installation credentials for the configured catalogue. These are installation credentials, not a required player password. Network failures retain the local library and available catalogue cache; cache presence, count and age are shown separately from current server results.

In **发现游戏 / Discovery**, browse recommendations or search by name. Genre and pagination operate on the catalogue. The default compatibility filter is **当前设备可玩 / Playable on this device**. **实验游戏 / Experimental games** is an explicit invited test view; **已安装 / Installed** filters fetched entries by local installation. A title absent from one filtered page is not a universal compatibility decision.

The detail page shows title, description, language, controls, download/expanded size, version, compatibility and the main action. A missing compiled runtime leads to an App update requirement before a large resource download. Experimental access requires server authorization plus explicit consent for that download.

## Download and preparation

1. Tap **下载游戏** and read the confirmation: actual archive size, additional preparation space and compatibility.
2. Confirm experimental access when applicable. Mobile/metered data requires the relevant separate approval under the default Wi-Fi preference.
3. Confirm the task. It remains in Downloads even after changing pages or recreating the Activity.
4. Follow its real state. The client preserves user intent independently from temporary network or runtime conditions.
5. After verification and preparation, the detail/library action becomes Play/Continue. Download completion alone is not installation activation.

| Displayed state | Meaning and available response |
|---|---|
| Queued | Another task or game owns the active operation; retain the task |
| Downloading | Actual bytes arrive; speed and ETA use observed three-second windows |
| Paused by user | Wait for explicit resume, including after network recovery |
| Waiting for conditions | Restore network/consent/space conditions, then follow the offered action |
| Verifying | Check blocks, archive and signed indexes |
| Preparing | Extract and verify into a staging directory, then journal activation |
| Ready | The matching installed release is activated; launch is a separate action |
| Failed | Keep the reported error; fix the condition and explicitly retry |
| Cancelled | Incomplete transfer material is cleaned after cancellation acknowledgement |

The client verifies 8 MiB checkpoints, `Content-Range`, ETag, block hashes and the final archive digest. Expired URLs are renewed for the same immutable object. ZIP64 preparation rejects unsafe paths, links, special files, duplicates/collisions, unexpected entries and size/hash mismatch. The operation lock serializes install/save/session changes. A live game defers resource preparation at a checkpoint.

Pause retains verified progress. Cancel asks for confirmation and removes incomplete transfer data after cleanup; it does not remove an installed game or saved progress. Task history remains visible. A failed grant/policy decision is not bypassed by retrying arbitrary URLs.

## Starting and controlling a game

Tap **继续游戏 / Continue** only after resources are ready. Preflight checks policy, real installed files, matching native slot and remaining space. The main process creates an authenticated session, then a fresh `:game` process loads only the selected native game library. Game code runs locally on the phone.

![Actual BotW gameplay](../media/botw-gameplay.png)

![Actual BotW input excerpt](../media/botw-input.gif)

The current BotW integration exposes an on-screen controller; compatible physical controls depend on the title/profile. Game-specific language and settings are independent. The original 2048 demo also accepts directional inputs. A published catalogue cannot inject an arbitrary new native library: the required slot must already be in the APK.

Backgrounding, audio-focus loss or an output change pauses the runtime. Return to the app and explicitly continue when offered. Activity recreation and a new game session are different operations; recreation must retain ownership and must not start a duplicate game.

## Saving, exiting and reopening

Use the game's save operation. A visible “saving” message or changed frame is not sufficient proof of a completed save. The runtime reports actual committed progress and the app retains the per-game save/index state.

Press Android Back to open the native pause menu, select **返回游戏大厅**, then confirm **退出游戏**. Choose **继续游戏** in the confirmation to cancel and resume the same process. Normal exit ends the game process and restores the portrait detail page. Reopening uses a new game PID and reads committed bytes.

If the process cannot finish, the app can offer an explicit force-exit action with a second confirmation. **结束游戏进程** opens the confirmation; **结束进程** submits it. Forced exit may discard unsaved game progress. It cannot generate a successful save event.

If the hall is reconstructed while a game still owns the save lease, it must protect that data and authenticate reconnect to the existing session/generation/nonce. If the exclusive lease proves the old game is gone, reconciliation closes abandoned rows conservatively and removes their matching contexts. Unknown ownership remains protected. The isolated regression cases pass; controlled physical main-process-loss recovery is still an open acceptance case on the current phone.

## Library, resources and updates

| Action | Effect |
|---|---|
| Continue | Launch the activated release after preflight |
| Check/repair resources | Compare actual files to the signed index; redownload matching resources when required |
| Clear game cache | Remove rebuildable graphics/runtime cache; keep game resources and committed saves |
| Reset game settings | Reset only that game's settings after confirmation |
| Remove resources | Remove that installation; preserve saves by default |
| Delete saves/backups | Separate explicit destructive action; export important progress first |
| Update game content | Prepare a new immutable release, check save compatibility and retain the required previous installation |
| Update App | Verify package, digest, increasing version and installed signing certificate before system confirmation |
| Select older version/save | Explicitly choose an older locally healthy installation and compatible progress or a verified matching backup; protect current committed saves before switching |

A first frame does not mark an installation healthy. Rollback requires a previously healthy, compatible version. App updates back up installed-game saves before handing the APK to the system installer; backup failure prevents the hand-off. Android uninstall/clear-data can delete all private progress, so they are not routine troubleshooting steps.

## Exporting and importing saves

Exports use Android's document picker and a versioned ZIP manifest containing per-file hashes. The app fixes the export snapshot before choosing its destination. Keep external backups in a location under your control.

Imports validate the game, local player, save compatibility group, paths, file counts, size and every digest. A draft stays bound to its original game/operation. Before confirmation it can be cancelled. After confirmation the swap is protected against cancellation, repeated confirmation and outside dismissal; current progress is backed up before replacement. A persisted journal reconciles interrupted exchanges. Import completion does not auto-start a game.

Save paths are separate:

```text
files/content/<game>/versions/<release>/      installed resources
files/players/local/saves/<game>/committed/   actual committed progress
files/players/local/backups/<game>/          in-app backups
files/players/local/settings/<game>/         independent settings
files/transfers/<task>/                      incomplete downloads
files/sessions/<session>/                   bounded runtime diagnostics
```

## Settings, storage and feedback

Settings includes network preference, notifications, player display preferences, reduced motion, device support, storage, help, privacy, update and about pages. Reduced motion changes the actual animation scale. Cache, resources, settings and save deletion have separate controls.

Additional preparation space is the remaining archive plus remaining expanded content, working space and `max(2 GiB, ceil(expanded × 5%))` reserve. Updates also retain the previous version and required save backup. BotW's measured initial additional requirement is approximately 30.592 GiB; this is independent of APK size. See [storage](storage.md).

Feedback accepts 10–2000 characters. Diagnostics are explicitly selected for each submission, filtered and capped at 10 MiB. Normal feedback does not attach personal saves, game content or credentials. Uploaded diagnostics have a 30-day retention policy. Local session logs are bounded; Android scheduling opportunities determine maintenance timing.

## Local connection and common failures

The developer build connects to `https://localhost:8443` over USB reverse. The local CA is debug-only. Keep the API, worker and USB available for catalogue/download operations. A prepared installation may use its signed offline policy, but known blocking policy and save/runtime protection still apply. Production operators supply a real HTTPS origin and signing trust.

| Problem | Response |
|---|---|
| Connection unavailable | Check USB authorization/reverse, matching CA and API/worker; preserve existing installation data |
| Invitation expired/consumed | Developer regenerates only provisioning, rebuilds and overlays without resetting runtime/content identities |
| Missing slot/profile | Install an operator-prepared APK with the matching compiled slot |
| Resource/hash failure | Preserve the reported release/error, check space and repair or redownload |
| Ownership uncertain | Keep data protected; retry or explicitly confirm termination when offered |
| Different update certificate | Obtain the correctly signed app; do not uninstall merely to bypass the check |
| Low speed or black scene | Treat as experimental; report exact build/content/driver/device and selected diagnostics |

[Development](../development.md) · [Deployment](../deployment.md) · [Exact verification status](implementation-status.md) · [Media provenance](../media/README.md)
