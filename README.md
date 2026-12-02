# NsA Core

Published source/desktop companion **[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)**, tag `858c7aa`: all required Windows/macOS/Linux release checks and the Android source workflow succeeded. Four public assets were independently downloaded and verified, including exact hashes/CRC/VERSION/dependencies/SBOM and **752 tagged documents/media per archive**. [Readback](docs/hall/verification/release-v0.10.0.json) · [18-item completion](docs/hall/completion-v0.10.0-2026-12-03.md). Android 0.7.0/code 7 candidates remain private at source `912ae84`; phone/deployment acceptance remains user-deferred.

Current implementation batch: **all 18 OPT-92–109 source follow-ups**, Android **0.7.0/code 7**, HTTP extensions **1.6.0**. [Implementation](docs/hall/completion-v0.10.0-2026-12-03.md) · [Bilingual player/migration guide](docs/hall/operations-v0.10.0-2026-12-03.md) · [Actual checks and candidate identities](docs/hall/verification/completion-v0.10.0-2026-12-03.json). Host checks passed: **202 service, 68 JVM, 149 core cases (five local POSIX skips assigned to required Linux CI), eight contract groups and nine native syntax entries**; lint zero errors/29 warnings, instrumentation compiled only. Both private Android 0.7.0/code 7 candidates were freshly compiled and fully verified at `912ae84`, including actual optional ELF exports; all 145 legacy native sources were recompiled. Source/tool publication uses the required Windows/macOS/Linux release workflow and uploaded-byte readback. Device acceptance and deployment remain user-deferred. Prior release/test/media paragraphs below retain their historical scope.

Current source/desktop companion release **v0.9.1**: [downloads and notes](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1). Public read-back and all release/Android workflows passed; phone and deployment acceptance remain deferred.

Patch **v0.9.1** completes the isolated signer's read scope for game limitations declarations, adds an incremental RLS migration and rejects unavailable/non-boolean declarations. See the [migration guide](docs/hall/operations-v0.9.1-2026-12-03.md) and [patch execution record](docs/hall/verification/completion-v0.9.1-2026-12-03.json). Android program and private candidate compilation identities remain unchanged. Patch validation: **192 service tests and eight contract groups passed**; no actual PostgreSQL policy deployment or phone acceptance was executed.

The current development batch implements **all 35 OPT-57–91 source follow-ups** for **Android 0.6.0/code 6**: serious-block restoration, cancellable portrait preparation/background loading, task/version facts, commit space admission, measured cleanup, save compatibility, controlled images, feedback retry and local recovery preservation. See the [35-item implementation map](docs/hall/completion-v0.9.0-2026-12-02.md), [bilingual use/migration guide](docs/hall/operations-v0.9.0-2026-12-02.md), [ADR 0016](docs/engineering/decisions/0016-launch-maintenance-and-publishing-boundaries.md) and [actual verification record](docs/hall/verification/completion-v0.9.0-2026-12-02.json). Consolidated checks and publication read-back are recorded; phone/deployment acceptance remains deferred. Historical media retains its actual APK identity.

[简体中文](README.zh-CN.md) · [Documentation](docs/README.md) · [v0.9.1 version notes](docs/releases/v0.9.1.md) · [Releases](https://github.com/wikigsroom/NsA-core/releases)

[Post-v0.9.1 systematic review](docs/hall/post-release-review-v0.9.1-2026-12-03.md) · [中文复查](docs/hall/post-release-review-v0.9.1-2026-12-03.zh-CN.md). Scope: 18 requirements / 72 rules deeply reviewed; remaining requirements inventoried. Program follow-ups and deferred acceptance are recorded separately.

**One Android app: discover a supported game, download its resources, and play locally.** NsA adds a portrait game hall, content delivery, installation, saves and operations services to the native nx2android/nxnative runtime.

The interface follows the finalized **Obsidian** design: dark surfaces, restrained accents and portrait navigation. A game switches to landscape only when its runtime takes over; leaving it restores the portrait hall.

Previous v0.9.1 host validation: **192 service, 55 JVM, 149 core cases (five local POSIX skips assigned to Linux CI), eight contract groups**, lint zero errors/29 warnings; instrumentation compiled only. Both private Android 0.6.0/code 6 candidates were compiled and fully verified at `89ea2afb`; BotW remains experimental. New-candidate phone/deployment/media acceptance remains deferred. Source/companion publication and public read-back are complete; see the download and verification records below.

This batch completes the listed 35 source follow-ups. The 90 requirements/360 rules and 75-item delivery ledger retain evidence-based acceptance. Media below retains its actual 2026-11-07 APK identity.

## Actual gameplay on a physical phone

![Breath of the Wild running on the USB-connected Android phone](docs/media/botw-gameplay.png)

![Actual Breath of the Wild touch input](docs/media/botw-input.gif)

[Gameplay MP4](docs/media/botw-input.mp4) · [Capture provenance](docs/media/botw-input.json) · [Full screenshot and recording index](docs/media/README.md)

These are real USB captures from a Motorola edge plus, Android 12, Snapdragon 865 / Adreno 650. BotW is an **experimental local integration**: actual scene loading, touch movement, a new manual save and fresh-process reload have been observed. The short shrine measurements were approximately 7–13 FPS; this is not sustained playability acceptance. Exact APK identities and the boundaries of each observation are recorded beside the media. Clips are silent.

<table>
<tr><td><img src="docs/media/session-library.png" width="240" alt="Actual portrait game library"></td><td><img src="docs/media/download-confirmation.png" width="240" alt="Download confirmation and storage requirements"></td><td><img src="docs/media/settings.png" width="240" alt="Portrait settings"></td></tr>
<tr><td>Portrait library</td><td>Download confirmation</td><td>Settings</td></tr>
</table>

![Original native 2048 input and return](docs/media/session-play.gif)

[2048 MP4](docs/media/session-play.mp4) · [Reloaded board](docs/media/session-reloaded.png) · [Media identities and historical captures](docs/media/README.md)

## Distribution preparation and deliverables

**[v0.9.1 is published normally](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1)**: source and Windows/macOS x64 desktop companions at tag commit `4ec747f`. [Independent public read-back](docs/hall/verification/release-v0.9.1.json) verifies four assets, VERSION, SHA-256, CRC, dependencies/SBOM and 668 exact tagged docs/media per archive. Windows/macOS/POSIX/Android workflows passed.

[Windows x64](https://github.com/wikigsroom/NsA-core/releases/download/v0.9.1/nx2android-v0.9.1-windows-x64.zip) · [macOS 15 / Intel x64](https://github.com/wikigsroom/NsA-core/releases/download/v0.9.1/nx2android-v0.9.1-macos-x64.zip) · [SHA256SUMS](https://github.com/wikigsroom/NsA-core/releases/download/v0.9.1/SHA256SUMS.txt) · [Release manifest](https://github.com/wikigsroom/NsA-core/releases/download/v0.9.1/release-manifest.json)

Both private Android **0.6.0/code 6** candidates retain their actual `89ea2af` compilation identity, separate from the desktop tag. See the [full candidate/source record](docs/hall/verification/completion-v0.9.0-2026-12-02.json) and [signer patch record](docs/hall/verification/completion-v0.9.1-2026-12-03.json) for scope and retained directories. Phone, actual PostgreSQL role, G0, performance, deployment and new-media acceptance remain user-deferred. Older versions retain their identities in the [release index](docs/releases/README.md).

| Deliverable | Purpose | Prerequisites |
|---|---|---|
| Tagged source | Build and operate the unified Android hall and services | Native Android toolchain, Python and a configured catalogue |
| Windows x64 bundle | Desktop GUI/CLI for preparing supported native ports | Windows, tool downloads, your own required game inputs |
| macOS bundle | Desktop GUI/CLI; architecture is in the asset name | Matching macOS architecture and tool downloads |
| Reviewed media | See the actual hall and phone gameplay | Any image/video viewer |
| Internal development candidates | Originals-only and originals + BotW builds retained locally | Local credentials and private game modules; **not a public release attachment** |

The user deferred physical acceptance and will provide deployment details later. No hosted public catalogue or public hall APK is currently delivered. The documented local setup builds both original open-source profiles without commercial game inputs. An operator must deploy a real service, configure signing/trust and prepare approved content before offering the target player flow to general users. Source publication does not include game programs, keys, personal saves or the internal APK.

## Player experience

1. **Install and open the configured app.** Complete the welcome page. The hall remains portrait.
2. **Find a game.** Browse Discovery, search, filter by genre or inspect the local library. Compatibility is evaluated for this device and APK, including its compiled slots.
3. **Read the detail page.** Check the download size, preparation space, language, controls and compatibility. Experimental access requires an appropriate entitlement and explicit confirmation.
4. **Download.** Confirm the task. The download centre shows progress, speed, estimated time and its actual state. Pause/resume/retry/cancel affect the persisted task.
5. **Prepare resources.** The client checks signatures, blocks, archive hashes and every indexed file before activating the installation.
6. **Play.** Tap Play/Continue after preparation. A fresh native game process opens in landscape; no second app is launched.
7. **Save and return.** Save inside the game, press Back, then confirm return to the hall. Reopening starts a fresh process and reads the game's committed save.
8. **Manage the library.** Export/import backups, repair resources, select an older healthy version with an explicit compatible save/backup, or remove resources while retaining saves by default. Current committed progress is backed up before recovery; newer progress is not merged into an older backup.

Tap the compatibility badge for evidence date/duration/scene and input/reload results. Known serious blocking is shown even when historical evidence passed. App update results identify the target and history. Optional statistics start off; withdrawal cancels registered uploads and clears queued samples. See the operating guide for exact recovery and migration conditions.

The current app UI is Simplified Chinese. This repository's entry points and operating guides are bilingual; English documentation does not imply a fully localized English app.

## Functional scope

| Area | Implementation |
|---|---|
| Hall | Welcome, discovery/search/filtering, details, library, download centre, settings, device/storage/help and game management |
| Transfers | Single active queue, persistent intent, verified 8 MiB checkpoints, Range/ETag checks, scoped URL renewal and shared failure budget |
| Installation | Signed manifests, ZIP64 streaming, file indexes, path/link/collision rejection, staging and journal-backed activation/recovery |
| Runtime | Compiled native slots, exact ELF/registry identity checks, distinct SONAMEs, authenticated session/generation/nonce handshake, fresh `:game` process |
| Lifecycle | Application-owned coordinator, pause/exit, Surface/input restoration, protected recovery and conservative stopped-session reconciliation |
| Saves | Per-game committed directories, versioned hashed exports, import validation, pre-swap backup and recoverable swap journals |
| Updates | Separate app/content updates, compatible save rules, previous-install retention and healthy-version rollback rules |
| Services | Catalogue, installation credentials, compatibility, immutable objects, publication, worker verification, policies and feedback |
| Staff website | Metadata, rights/build/release records, uploads, independent review, evidence, feedback, roles and audit |
| Engineering | Native Windows tooling, USB verification, structured contracts, requirement tracing and capture provenance |

Implementation and formal acceptance are tracked separately in the [verification record](docs/hall/implementation-status.md) and [90-requirement map](docs/hall/requirement-coverage.md).

## Architecture and execution model

```mermaid
flowchart LR
    Staff[Operations website] --> API[HTTPS catalogue API]
    API --> DB[PostgreSQL or local development SQLite]
    API --> Objects[Private immutable object storage]
    Worker[Verification worker] --> Objects
    Worker --> DB
    Phone[Portrait Android hall] --> API
    Phone --> Download[Download and verified staging]
    Objects --> Download
    Download --> Install[Activated per-game resources]
    Install --> Game[Landscape native game process]
    Game --> Saves[Independent committed saves]
    Game --> Phone
```

The main process owns Compose, Room, transfers, installation and save management. Each session uses a fresh `:game` process. A compiled slot identifies its game modules, profile, shader chain, permitted drivers and native-library digest. The catalogue delivers resources; adding a new native slot requires an APK update.

This is local native execution. Switch system services and graphics are adapted by the host; a phone does not decrypt or compile arbitrary new games when the user taps Download. Every offered game must be prepared, integrated and checked beforehand.

The API and worker run as separate services. Local development uses SQLite and filesystem object storage. Production providers use PostgreSQL, private S3-compatible storage and OIDC. The staff website is separate from the player app.

## Build the open-source local demo

Use native Windows and a USB-connected physical Android device. All new tools, caches and outputs stay inside this checkout under `游戏移植/`. No Docker, WSL, virtual machine or emulator is used.

Prerequisites: Git, Python 3.13, Java 21, Android SDK 36 / build-tools 36.0.0, NDK r27c (`27.2.12479018`), and an arm64 Android 12+ device. Set `NSA_SDK_SOURCE` / `NSA_NDK_SOURCE` when these are installed elsewhere. The setup copies required components into the project tool directory.

```powershell
git clone git@github.com:wikigsroom/NsA-core.git
Set-Location NsA-core
./devtools/hall_bootstrap.ps1
./devtools/hall.ps1 native
./devtools/hall.ps1 build
```

Run the catalogue and verification worker in separate terminals:

```powershell
./devtools/hall.ps1 serve
```

```powershell
./devtools/hall.ps1 worker
```

Then prepare, publish and install both original open-source demos:

```powershell
./devtools/hall.ps1 content
./devtools/hall.ps1 publish-2048
./devtools/hall.ps1 publish-fifteen
./devtools/hall.ps1 install
```

Unlock the phone and authorize USB debugging. The installer connects the phone's localhost port to the computer with ADB reverse. Keep API/worker running while fetching content. Select the experimental filter when using the invited internal development catalogue. Development credentials stay under ignored `services/local/` and must not be shared.

Do not regenerate runtime identities for an already published immutable release. Source/profile changes require newly compiled identities and a new content release ID. See the [development guide](docs/development.md) for prerequisites, repeat builds, private BotW integration and complete checks.

## Storage and device support

| Item | Measured or required scope |
|---|---|
| Original 2048 + Fifteen | Separate small content packages; no Switch files or keys required |
| Historical internal two-game APK | About 78.4 MiB; contains private compiled game code, so retained locally |
| BotW archive | 14.300 GiB, with 14.292 GiB indexed expanded content |
| Initial BotW phone preparation | About **30.592 GiB additional free space**, including a 2 GiB reserve; installed resources about 14.39 GiB |
| Development material | Source inputs, extracted data, compiled output, service copies and toolchains consume separate space |

General additional space: `max(archive − downloaded, 0) + max(expanded − installed, 0) + working + max(2 GiB, ceil(expanded × 5%))`. Updates also retain the previous version and required backups. See [measured storage](docs/hall/storage.md).

The hall targets Android API 31+, arm64-v8a. The tested phone has 4096-byte pages. Individual Switch integrations additionally depend on graphics features, driver and game profile; upstream results on another device do not verify this phone. Mali/PowerVR and 16 KiB-page devices are not accepted by this local record.

## Verification and known limits

Current service/source validation is in the [0.9.1 patch record](docs/hall/verification/completion-v0.9.1-2026-12-03.json); Android/native checks and exact private candidates are in the [0.9.0 execution record](docs/hall/verification/completion-v0.9.0-2026-12-02.json). Prior [0.8.0](docs/hall/verification/completion-v0.8.0-2026-12-02.json) and [0.7.0](docs/hall/verification/completion-2026-12-02-host.json) results retain their historical scope. The table below retains historical 2026-11-07 device identities and does not accept a new candidate.

| Evidence | Actual scope |
|---|---|
| Recovery candidate | Android source `5c1bff0`; APK `3bd6c8…3451d`; native libraries reused exactly from `d427f08` |
| Computer checks | Build/package guard passed; 26 JVM cases freshly passed; lint 0 errors / 16 warnings |
| USB instrumentation | All 22 cases passed, including nine Room/kernel-lock recovery cases; all 22 preexisting player files unchanged after overlay/tests |
| Original 2048 | Actual input, changed save, normal portrait return and byte/16-tile-identical fresh-process reload |
| BotW | Experimental actual input, new manual save and reload; exact per-candidate details in the execution record |
| Previous switching batch | Five A → B → A rounds on the preceding `5808f5…6d06` APK; evidence is not relabeled as a newer build |
| Open gates | Full G0, controlled live-main-loss recovery, representative 30-minute performance/game speed/temperature, subjective/BotW sound, physical power-loss/ENOSPC and broader device coverage |

A GitHub release records a software version; the open gameplay and production gates remain visible. The source regression cases do not prove every physical recovery timing. Do not describe BotW as verified/playable or infer audio quality from silent GIFs.

## Documentation by role

| Start here | Details |
|---|---|
| [Documentation index](docs/README.md) | Complete bilingual reading paths |
| [Player/operating guide](docs/hall/README.md) | All player actions, states, saves, failures and recovery |
| [Development guide](docs/development.md) | Build, service startup, content preparation, testing and adding games |
| [Deployment guide](docs/deployment.md) | Production configuration, signing/trust, identity, storage and maintenance |
| [Media index](docs/media/README.md) | Real phone screenshots, game GIF/MP4, desktop captures and provenance |
| [v0.9.1 version notes](docs/releases/v0.9.1.md) | Contents, changes, upgrade path, validation and limits |
| [Product baseline](docs/product/README.md) | 90 requirements, 360 detailed rules and page/acceptance definitions |
| [Engineering constraints](docs/engineering/README.md) | Architecture, contracts, runtime/install/save/release rules |
| [Finalized design](docs/design/obsidian-portrait/README.md) | Portrait Obsidian design, screens, components and prototype |
| [Implementation evidence](docs/hall/implementation-status.md) | Results pinned to actual source/APK snapshots |

## Troubleshooting

| Symptom | Action |
|---|---|
| Empty development catalogue | Check API/worker, device entitlement, filter and published release; cached empty results are not proof of support |
| Cannot reach localhost | Keep USB connected; check authorization and `adb reverse tcp:8443 tcp:8443`; use the matching local debug CA |
| App update required | The APK lacks the matching compiled slot/profile; downloading more resources cannot repair it |
| Download waits | Inspect network consent, explicit pause, active game and remaining storage; resume deliberately when required |
| Resource verification fails | Keep the error, repair or redownload the matching immutable release; preserve saves |
| Session protection remains | Use retry/confirmed process exit as offered; unknown ownership must keep player data protected |
| APK signature differs | Use the same application identity and signing key; uninstalling can delete private progress |
| Black screen/low speed | Record exact APK/content/driver/device and filtered diagnostics; do not promote the title to verified |

## Repository and attribution

Updates are published to [wikigsroom/NsA-core](https://github.com/wikigsroom/NsA-core), branch `main`. The root README files now describe NsA; the old upstream game list and standalone README text have been removed. The original standalone workflow remains available through the desktop tool and [upstream documentation](https://github.com/shirai91/nx2android).

The native runtime comes from [nx2android](https://github.com/shirai91/nx2android) and [nxnative](https://github.com/seedds/nxnative). Preserve their [MIT license](nxnative/LICENSE) and third-party notices. The original native 2048 has its own [MIT license](android/native-games/2048/LICENSE). Game names and captured game imagery belong to their respective owners; the public source and tool archives contain no commercial game programs, private keys or player saves.
