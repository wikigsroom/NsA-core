# NsA player and operating guide

[简体中文](README.zh-CN.md) · [Project](../../README.md) · [Documentation](../README.md) · [Screenshots and recordings](../media/README.md)

The player path is **install → discover → download → prepare → play → save → return**, in one Android App. The operator supplies the catalogue, precompiled supported runtimes and reviewed content. The current App UI uses Simplified Chinese; visible labels are included below.

## Version and orientation

This guide describes **Android 0.7.0/code 7**, source `912ae84`. Both candidates are private and physically unaccepted for this version. The public [v0.10.0 release](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0) contains source and Windows/macOS desktop authoring tools. Public catalogue deployment and the public Android package remain deferred. [Actual execution record](verification/completion-v0.10.0-2026-12-03.json).

Discovery, My Games, Downloads and Settings are portrait root tabs in the dark Obsidian interface. Details, management, saves and help use back navigation. Tapping a cover opens details. The actual game becomes landscape only after window takeover. Failure, cancellation and normal exit restore the portrait source flow. The controls/sound page opened from a paused game is portrait while preserving that same paused game session.

![Historical actual portrait library, 2026-11-07](../media/session-library.png)

All screenshots/GIFs in this guide are historical physical captures with [per-file APK/date provenance](../media/README.md), not current-candidate visual acceptance.

## First opening, discovery and compatibility

Complete welcome. The App stores local preferences and creates installation credentials for the configured catalogue; a player password is not required. Network failure retains available library/cache data. Cached search results show source, count and update time rather than pretending to be a new server response.

In **发现游戏 / Discovery**, browse, search names/aliases, choose a genre and load more. Search matching normalizes case, width and surrounding whitespace. Accumulated pages render lazily. **当前设备可玩 / Playable on this device** is the default compatibility filter; **实验游戏 / Experimental games** is an explicit invited view. **已安装 / Installed** filters fetched entries by local installation. My Games also searches local installs, pending tasks and favorites. A filtered page is not an inventory of every supported game.

Open details to inspect language, limitations, version, download/expansion/space, controls and compatibility evidence. Declared input modes and modes actually tested on the exact combination are separate. Legacy passing input evidence does not verify every control mode. Games without declared touch controls warn that another input device is needed. A missing compiled module leads to an App update requirement before the large download.

Tap the compatibility badge to inspect the evidence date, duration, scene and input/save-reload scope. Device probes run asynchronously; completing a probe invalidates stale compatibility summaries and refreshes results. Empty/invalid evaluations are rejected. Current known blocking prevents launch even when historical evidence passed.

## Download and preparation

1. Tap **下载游戏 / Download** and read the space, compatibility and control requirements.
2. Confirm experiment access when applicable. Under the Wi-Fi default, a metered/mobile transfer requires approval for that task.
3. Confirm once. Reentering the same target focuses the persisted task without duplicating it or resuming a manual pause.
4. Follow the actual phase. Leaving the page does not discard the task.
5. After full validation and activation, continue from the library/detail page. Downloaded bytes reaching 100% only complete the transfer phase.

| Phase | Behavior |
| --- | --- |
| Queued / downloading | Pause is available; verified progress is retained |
| User-paused | Waits for explicit resume, including after network recovery |
| Waiting / system-paused | Shows the actual blocker or manual-continue instruction |
| Verifying | Checks blocks/archive/indexes; no fabricated completion percentage or pause action |
| Installing | Extracts, checks files and commits activation with recovery journals |
| Completed | The matching version is prepared; launching is a separate action |
| Failed | Retains the error and verified progress for deliberate retry |
| Cancelling / cancelled | Confirms cancellation and cleans incomplete materials while keeping existing installs/saves |

Cancellation remains explicit during verification/installation. UI, version facts and notifications share phase/action rules. App/system/channel permission governs reminders; denied notifications do not hide in-App task status. Separate completion/failure reminders can remain after the scheduler removes its progress notification. They open the task, not an automatic game launch.

Transfers validate 8 MiB checkpoints, `Content-Range`, ETag, chunk hashes and the final archive. Scoped URLs renew only for the same identity. ZIP64 validation rejects unsafe paths, links, special files, duplicate/colliding entries, extras and size/hash mismatch. Remaining space includes archive/expansion, work/reserve, indexes and metadata, with fresh checks during preparation. A live game defers content preparation at a checkpoint.

## Play, pause and controls

Installed primary actions reflect actual conditions: block recovery, App update for a missing module, resource repair or **继续游戏 / Continue**. Launch preflight checks policy, real installed files, trusted runtime identity, capability and saves. A fresh `:game` process holds the selected session/data lease and executes locally.

![Historical real BotW touch movement, 2026-11-07](../media/botw-input.gif)

[BotW MP4](../media/botw-input.mp4) · [Original 2048 gameplay](../media/session-play.gif) · [Evidence and limits](session-recovery-round-2026-11-07.md). BotW remains experimental; short historical measurements of approximately 7–13 FPS do not establish sustained playability. Clips are silent.

Press Android Back for the common pause menu:

| Action | Effect |
| --- | --- |
| **继续游戏 / Continue** | Explicitly resumes the current game when audio/lifecycle conditions allow |
| **控制与声音 / Controls and sound** | Opens portrait S17; the same game process/session stays paused |
| **返回游戏大厅 / Return to hall** | Opens exit confirmation; it does not fabricate a save |

S17 shows only controls actually declared by the module: live audio and, where supported, touch pad, haptics and performance overlay. **应用并返回游戏 / Apply and return** waits for native acknowledgement, persists settings and returns to the same session. **取消调整并返回原会话 / Cancel** restores entry settings. Timeout/rejection retains the paused game/page. Navigating elsewhere cancels adjustments and leaves the session paused. An older undeclaring module offers return only; next-launch settings stay in management.

Backgrounding, audio-focus loss or output changes pause the runtime. Source changes/selected-controller detach reset held input state; actual hardware behavior still needs the scoped device tests. Recreating the hall is not a new game session. Unknown ownership keeps resources/saves protected; a verified live lease permits authenticated reconnect, and a released lease permits conservative stopped-session reconciliation.

## Save, exit and reopen

Save through the game's own operation. Only actual committed save events/bytes support a save result. Select Return to hall, then confirm **退出游戏 / Exit**. Choosing Continue cancels exit. Normal exit releases the game process and restores portrait; reopening starts a fresh process and reads committed progress.

If exit stalls, wait or explicitly confirm force termination. It may lose unsaved progress and never creates a save-success event. Controlled live-main-loss recovery, full G0 and fault/performance coverage remain deferred for current candidates.

## Manage content, versions and local cache

| Operation | Scope |
| --- | --- |
| Check/repair | Rechecks real resources against signed metadata; redownload matching content if needed |
| Clear cache | Removes rebuildable graphics/runtime cache and its stale observation; preserves resources/saves |
| Reset settings | Separate confirmation for this game's next-launch preferences |
| Remove resources | Previews the scope and keeps saves/backups by default |
| Delete saves/backups | Separate destructive choice; export important progress first |
| Update content | Prepares a new immutable release with compatibility/backup and retained-version safeguards |
| Select older version/save | Chooses a locally confirmed healthy compatible install and progress/verified backup; protects current progress before switching |
| Collect old versions | Previews version IDs, bytes/files and lost rollback choices; confirms a fresh reference/fingerprint check before deletion |
| Update App | Checks package, hash, increasing version and signing continuity, backs up saves, then asks the Android installer |

A first frame does not mark an install healthy. Collection preserves the active validated healthy install, the required rollback and save/backup origins; unreadable references or changed scope stop deletion. Cleanup receipts report actual deleted/residual logical bytes, unknowns/partial failures and separately remeasured free space. They do not promise physical disk gains.

Graphics preparation distinguishes packaged resources from rebuildable local pipeline cache. Cache state/bytes describe actual observation: pending, created, reused, rebuilt, disabled, not required or unavailable. They are not FPS/hit-ratio/preparation percentages. Content/module/GPU/driver/OS changes produce a new binding. Signed resources and unrecognized legacy files are not silently deleted as cache.

## Export/import saves

Export fixes a versioned ZIP snapshot with hashes before opening the Android document picker. Import validates game/player/compatibility group, paths, counts, bytes and digests. The draft remains bound to its game/operation. Cancel is available before confirmation; after confirmation the swap blocks duplicate/cancel/outside-dismissal until it completes or recovers. Current progress is backed up before replacement. Import completion does not automatically launch a game.

Unsupported backup schemas explain update/reselection while preserving original progress. **重新选择备份 / Reselect backup** starts a fresh picker identity, so stale callbacks cannot replace the new choice. Incompatible rollback needs an explicitly selected matching backup; newer progress is not merged into an older snapshot.

```text
files/content/<game>/versions/<release>/      installed resources
files/players/local/saves/<game>/committed/   actual committed saves
files/players/local/backups/<game>/          in-App backups
files/players/local/settings/<game>/         independent settings
files/runtime-cache/<game>/<binding>/        rebuildable local graphics cache
files/transfers/<task>/                      incomplete downloads
files/sessions/<session>/                    bounded runtime diagnostics
```

## Preferences, feedback and privacy

Settings includes network/notifications, local player preferences, reduced motion, device capability, storage, help, privacy, updates and About. Reducing motion changes the actual animation scale. Cache/resources/settings/saves remain distinct scopes.

Feedback accepts **10–2000 Unicode code points** after trimming; contact is optional and bounded. Encrypted local drafts bind service/game, page owner and revision. Leave/back/privacy/notification navigation offers save-and-leave, stay, or discard only when allowed. Submission freezes editing. Late writers cannot resurrect an acknowledged draft; late receipts preserve newer text and do not force a departed page to navigate back.

An uncertain retry reuses the exact body, idempotency key and diagnostic reference. The safe retry window stops after 23 hours; an explicit new submission warns of possible duplication. Optional diagnostic attachments require preview/consent per submission, are filtered to at most 10 MiB and have a 30-day server retention policy. They exclude saves, game files, keys and credentials. Optional usage statistics are independently off by default; withdrawal cancels registered uploads and clears the queue.

## Connection and common failures

Local debug builds connect to `https://localhost:8443` using USB reverse and a debug-only CA. Keep API/worker/USB available for local catalogue/download operations. Production requires a real HTTPS origin and matching trust. Prepared content may run under its signed offline policy; known blocks and save/runtime protection still apply.

| Problem | Response |
| --- | --- |
| Connection unavailable | Check USB authorization/reverse, matching CA and running API/worker; preserve installed data |
| Invitation expired/consumed | Developer renews provisioning and overlays the build without resetting unchanged published identities |
| Missing native slot | Obtain a matching App update |
| Resource/hash/space failure | Preserve the reported release/error and verified progress; repair or retry after resolving the cause |
| Settings timeout | Keep paused; retry or cancel on S17 |
| Unsupported save | Update App or reselect compatible backup; keep the original |
| Ownership uncertain | Keep data protected; retry or explicitly confirm termination as offered |
| Different signing certificate | Obtain the correctly signed update; uninstall/clear-data can delete private progress |
| Low speed/black scene | Report exact APK/content/driver/device and selected diagnostics; keep experimental status |

[Development](../development.md) · [Deployment](../deployment.md) · [Current bilingual migration](operations-v0.10.0-2026-12-03.md) · [Actual acceptance/evidence](implementation-status.md) · [Media provenance](../media/README.md)
