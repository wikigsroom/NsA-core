# NsA Core

[简体中文](README.zh-CN.md) · [Documentation](docs/README.md) · [Player guide](docs/hall/README.md) · [v0.10.0 notes](docs/releases/v0.10.0.md) · [Releases](https://github.com/wikigsroom/NsA-core/releases)

**One Android app: find a supported game, download its resources, and play locally.** NsA combines an Android game hall, authenticated content delivery, installation, saves and operations services with the nx2android/nxnative runtime. The finalized **Obsidian** interface uses dark surfaces and portrait navigation. Only the actual game window becomes landscape; returning restores the portrait hall.

## Current version and downloads

| Component | Current identity | Availability |
| --- | --- | --- |
| Source and desktop authoring tools | **[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)**, tag commit `858c7aa` | Normal public release; four assets independently read back |
| Android hall candidates | **0.7.0 / code 7**, source `912ae84` | Two private builds: originals-only and originals plus private BotW |
| Contracts | HTTP extensions **1.6.0**, 59 operations / 52 paths; Room 4, projection 4, runtime ABI 1 | [Contracts](docs/engineering/contracts/README.md) and [ADR 0017](docs/engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md) |
| Public Android service | No public APK or hosted catalogue delivered | Physical acceptance and deployment remain user-deferred |

Download **desktop authoring tools**, not an Android installer:

| Platform / artifact | Download |
| --- | --- |
| Windows x64 | [nx2android-v0.10.0-windows-x64.zip](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/nx2android-v0.10.0-windows-x64.zip) |
| macOS 15 / Intel x64 | [nx2android-v0.10.0-macos-x64.zip](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/nx2android-v0.10.0-macos-x64.zip) |
| SHA-256 checksums | [SHA256SUMS.txt](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/SHA256SUMS.txt) |
| Release identity | [release-manifest.json](https://github.com/wikigsroom/NsA-core/releases/download/v0.10.0/release-manifest.json) |

[Desktop installation](packaging/INSTALL.md) explains verification and startup. Windows/macOS/Linux release checks and the Android source workflow passed. The [public readback receipt](docs/hall/verification/release-v0.10.0.json) verifies hashes, CRC, exact VERSION, dependency/SBOM inventory and **752 tagged documents/media files per platform archive**. These archives retain their immutable tagged documentation; `main` also includes later documentation corrections.

## Real phone screenshots and gameplay

The captures below are **historical physical-device evidence from 2026-11-07**, not screenshots of Android 0.7.0. Each capture retains its own APK/source identity. The gameplay excerpts use recovery APK `3bd6c8…3451d` on a Motorola edge plus, Android 12, Snapdragon 865 / Adreno 650. [Full gallery and provenance](docs/media/README.md).

![Actual Breath of the Wild scene on the Android phone](docs/media/botw-gameplay.png)

![Actual Breath of the Wild touch movement, nine-second excerpt](docs/media/botw-input.gif)

[BotW MP4](docs/media/botw-input.mp4) · [Capture record](docs/media/botw-input.json) · [Fresh-process reload](docs/media/botw-reloaded.png)

BotW remains an **experimental private integration**. Real scene loading, touch movement, a new manual save and fresh-process reload were observed. Earlier short shrine measurements were approximately **7–13 FPS**; representative sustained playability has not been accepted. Public clips are silent and do not establish audio quality.

<table>
<tr><td><img src="docs/media/session-library.png" width="240" alt="Historical portrait game library"></td><td><img src="docs/media/download-confirmation.png" width="240" alt="Historical download confirmation and space disclosure"></td><td><img src="docs/media/settings.png" width="240" alt="Historical portrait settings"></td></tr>
<tr><td>Game library</td><td>Download confirmation</td><td>Settings</td></tr>
</table>

![Original native 2048: real input and return to the hall](docs/media/session-play.gif)

[2048 MP4](docs/media/session-play.mp4) · [Capture record](docs/media/session-play.json) · [Reloaded board](docs/media/session-reloaded.png) · [More pages and staff-site screenshots](docs/media/README.md)

## Player flow

1. **Install the operator-configured App.** Complete welcome; the hall stays portrait. The App UI currently uses Simplified Chinese.
2. **Find a game.** Browse Discovery, search, filter or open My Games. Cached results show their source and update time; compatibility uses this device, APK and compiled runtime.
3. **Inspect details.** Read download/preparation space, languages, limitations, declared controls and explicitly tested control modes. A missing native slot requires an App update; experimental content requires entitlement and confirmation.
4. **Confirm download.** Follow the persisted task through download, verification and installation. File bytes reaching 100% do not mean the game is ready. Pause/resume/retry/cancel follow the actual phase; permitted completion/failure notifications retain the result.
5. **Play locally.** After activation, tap Continue. A fresh `:game` process loads the selected compiled module and takes over the landscape game window within the same App.
6. **Adjust supported controls.** The common pause menu opens portrait controls/sound while preserving the paused session. Supported changes require native acknowledgement before return. Cancel restores the entry settings; timeout keeps the game paused.
7. **Save and return.** Save inside the game, press Back and confirm return to the hall. A new launch reads committed progress in a new game process; unsaved progress is not recovered by a screenshot or first frame.
8. **Manage safely.** Export/import backups, repair resources, select a locally healthy compatible older version or preview old-version cleanup. Resource removal keeps saves by default. Unsupported backups offer reselection; feedback preserves an encrypted revision-owned draft when leaving.

The [complete player guide](docs/hall/README.md) covers permissions, offline behavior, failures and recovery. An English README does not imply an English-localized App.

## Implementation and architecture

| Area | Implemented behavior |
| --- | --- |
| Hall | Welcome, discovery/search/filtering, details, local library, downloads, device/storage/help/privacy and game management; lazy accumulated search rows |
| Delivery | Persistent task intent, verified 8 MiB checkpoints, Range/ETag checks, scoped renewal, phase-aware actions and separate terminal reminders |
| Installation | Signed manifests, streamed ZIP64/index validation, unsafe-path/link/collision rejection, journaled activation and recovery |
| Runtime | APK-compiled slots, actual ELF/registry identity checks and distinct SONAMEs; authenticated session/generation/nonce/PID coordination |
| Lifecycle and controls | Pause/exit/focus handling, protected reconnect, input-source reset, capability-gated same-session settings |
| Saves and versions | Per-game committed saves, hashed export/import, backup before replacement, compatible explicit rollback, previewed cleanup and measured receipts |
| Local graphics cache | Immutable resources separated from rebuildable cache; actual bounded state/bytes, content/module/GPU/driver/OS binding and guarded legacy migration |
| Services and staff | Catalogue, installation credentials, capability evaluation, staged S3 sealing/readback, worker verification, independent review, isolated signer, policy, feedback, roles and audit |
| Privacy and quality | Optional filtered diagnostics/statistics, encrypted feedback intent/drafts, stable requirements/contracts and exact source/artifact evidence |

```mermaid
flowchart LR
    Staff[Staff website] --> API[HTTPS catalogue API]
    API --> DB[PostgreSQL]
    API --> Objects[Private object storage]
    Worker[Verification worker] --> DB
    Worker --> Objects
    API --> Signer[Isolated content signer]
    Phone[Portrait Android hall] --> API
    Objects --> Download[Verified download and installation]
    Phone --> Download
    Download --> Game[Landscape native game process]
    Game --> Saves[Per-game committed saves]
    Game --> Phone
```

The main process owns Compose, Room, transfers, installation and save management. Content packages contain prepared resources; a new native runtime requires an APK update. The phone does not decrypt, compile or adapt arbitrary new Switch games when Download is tapped. An operator prepares and verifies each offered game/profile/content combination beforehand.

Production uses PostgreSQL, private S3-compatible storage, HTTPS/OIDC and the isolated signing boundary. Native Windows development uses SQLite/local objects and development credentials. The public demo scope is the **original MIT 2048 and Fifteen games**; it requires no commercial inputs or keys. Private BotW preparation is documented separately and its programs, resources, APKs, keys and player saves remain outside public Git/release assets.

## Build the two-original local demo

Use native Windows with Git, Python 3.13, Java 21, Android SDK 36 / build-tools 36.0.0 and NDK r27c (`27.2.12479018`). Set `JAVA_HOME` to Java 21; when the SDK/NDK are already installed, `NSA_SDK_SOURCE` / `NSA_NDK_SOURCE` select their locations. Setup copies required components into project-local tools. Keep the checkout, downloads, caches and outputs under `游戏移植/`. Do not use Docker, WSL, VMs or Android emulators.

From the chosen parent directory:

```powershell
New-Item -ItemType Directory -Force 游戏移植 | Out-Null
Set-Location 游戏移植
git clone git@github.com:wikigsroom/NsA-core.git
Set-Location NsA-core
./devtools/hall_bootstrap.ps1
./devtools/hall.ps1 native
./devtools/hall.ps1 build
```

In two separate terminals at the repository root, keep the API and worker running:

```powershell
# Terminal 1
./devtools/hall.ps1 serve
```

```powershell
# Terminal 2
./devtools/hall.ps1 worker
```

In a third terminal, prepare and publish both original games to the local invited catalogue:

```powershell
./devtools/hall.ps1 content
./devtools/hall.ps1 publish-2048
./devtools/hall.ps1 publish-fifteen
```

When performing device acceptance, connect an unlocked arm64 Android 12+ phone, authorize USB debugging, then run `./devtools/hall.ps1 install`. This overlays `org.nsa.hall.debug` and configures USB reverse to the local API. Keep the services/USB available during downloads and select the invited experimental view. This documentation check does not run phone installation or tests.

Do not regenerate identities or overwrite an already published immutable content release after source changes. Use freshly compiled matching identities and a new release ID; the [development guide](docs/development.md) covers repeat builds, provisioning renewal, exact checks and optional private inputs. Development secrets and generated artifacts remain Git-ignored.

## Storage and supported devices

| Item | Scope |
| --- | --- |
| Private Android 0.7.0 candidates | Originals: **71,049,914 bytes**; originals + private BotW: **78,619,017 bytes**; source `912ae84` |
| Original game resources | Separate small content packages; no Switch game/key dependency |
| Historical private BotW content | 14.300 GiB archive; 14.292 GiB indexed expansion; approximately 30.592 GiB initial additional preparation space in the 2026-11-07 measurement |
| Development storage | Toolchains, environments, inputs, extracted resources, native builds, service objects and retained candidates consume additional space |
| Device baseline | Android API 31+, arm64-v8a; tested historical phone uses 4096-byte pages |

Current space admission includes the remaining archive, remaining expansion, working space, reserve `max(2 GiB, ceil(expanded / 20))`, remaining file/block indexes, the final index copy and 256 KiB metadata. Updates also retain the previous installation and required backups. The App shows a fresh per-task estimate; the historical BotW figure is not a universal minimum. [Storage measurements](docs/hall/storage.md) · [Current calculation](android/app/src/main/java/org/nsa/hall/transfer/StorageBudget.kt).

GPU features, driver and profile further constrain individual integrations. This record does not accept Mali/PowerVR, 16 KiB-page devices or every upstream-supported game/device combination.

## Verification and remaining acceptance

The [v0.10.0 execution record](docs/hall/verification/completion-v0.10.0-2026-12-03.json) binds actual checks, candidate hashes and successful CI to their source revisions.

| Check | Recorded result |
| --- | --- |
| Service integration | 202 passed |
| Android JVM | 68 passed |
| Core | 149 cases; five POSIX cases skipped locally and executed by required Linux CI |
| Contracts / native syntax | Eight contract groups and nine native entries passed |
| Android lint | Zero errors / 29 warnings |
| Instrumentation | Test APK compiled; current-candidate phone execution deferred |
| Private candidates | Both fully built/verified at `912ae84`; all 145 legacy native sources recompiled, zero cached objects |
| Public source/tool release | Required Windows/macOS/Linux and Android source workflows passed; four public assets independently verified |

All **18 OPT-92–109** source follow-ups are implemented; [the item map](docs/hall/completion-v0.10.0-2026-12-03.md) explains each result. The 75-item delivery ledger remains **2 accepted / 12 pending / 61 deferred**; all three scoped 360-rule ledgers remain unverified. New-candidate G0, game/performance/audio/controller/fault testing, fresh phone media and actual HTTPS/OIDC/PostgreSQL/S3 deployment remain user-deferred. Historical phone captures retain their own acceptance scope.

## Documentation and troubleshooting

| Need | Entry |
| --- | --- |
| All documentation / player operations | [Documentation index](docs/README.md) · [Player guide](docs/hall/README.md) |
| Development / production rollout | [Development](docs/development.md) · [Deployment](docs/deployment.md) · [Current bilingual migration guide](docs/hall/operations-v0.10.0-2026-12-03.md) |
| Product / design / engineering | [90 requirements and 360 rules](docs/product/README.md) · [Finalized Obsidian design](docs/design/obsidian-portrait/README.md) · [Engineering constraints](docs/engineering/README.md) |
| Media / exact evidence | [Screenshots, GIF and MP4](docs/media/README.md) · [Implementation evidence](docs/hall/implementation-status.md) |
| Current changes / past versions | [v0.10.0 notes](docs/releases/v0.10.0.md) · [Release history/process](docs/releases/README.md) |

| Symptom | Response |
| --- | --- |
| Empty local catalogue | Check API/worker, invitation, filters and publication; cache is not a current admission decision |
| Cannot reach localhost | Check USB authorization/reverse, matching debug CA and running services |
| App update required | Obtain an App with the matching compiled slot; more resource downloads cannot create it |
| Task waits or fails | Inspect actual phase, consent, active game and remaining space; preserve the reported release/error and verified progress |
| Settings acknowledgement times out | The game stays paused; retry or cancel on the controls page |
| Save schema unsupported | Update App or select a compatible backup; the original save is preserved |
| Session ownership uncertain | Keep data protected; retry or explicitly confirm process termination as offered |
| Update certificate differs | Obtain the correctly signed update; uninstall/clear-data may delete progress |
| Black screen or low speed | Record exact APK/content/driver/device and selected diagnostics; keep experimental status |

## Repository and attribution

Updates go to **[wikigsroom/NsA-core](https://github.com/wikigsroom/NsA-core), branch `main`**. Documentation corrections on `main` do not rewrite the published tag or its archived files. Historical implementation/review/media identities stay in their dedicated records rather than being presented as current results.

The native foundations come from [nx2android](https://github.com/shirai91/nx2android) and [nxnative](https://github.com/seedds/nxnative). Preserve the [native MIT license](nxnative/LICENSE), [2048 license](android/native-games/2048/LICENSE), [Fifteen license](android/native-games/fifteen/LICENSE) and third-party notices. The desktop standalone workflow remains in the [upstream documentation](https://github.com/shirai91/nx2android) and [desktop guide](packaging/INSTALL.md). Game names and captured imagery belong to their respective owners.
