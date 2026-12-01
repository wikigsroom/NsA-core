# Complete optimization implementation · 2026-12-02

[简体中文](optimization-round-2026-12-02.zh-CN.md) · [Original review](optimization-review-2026-12-02.md) · [ADR 0013](../engineering/decisions/0013-scoped-public-delivery-and-bounded-io.md) · [Ledger](delivery-ledger.md)

This batch implements OPT-01–13 in source, contracts, regressions and documentation. Android advances to **0.3.0 / code 3**. Work uses native host tools under `游戏移植/`. The user deferred phone acceptance and will provide deployment details later; neither is executed here. Historical media retains its original artifact identity.

## Public games and artifact scope

The public reference build includes two original MIT games: 2048 and Fifteen. Each has its own compiled slot, SONAME, source identity, immutable content release and committed save. Each session uses a fresh game process; bootstrap is not a second game. Downloads supply real inputs: 2048 reads board/target/spawn probability from `RomFS/rules.tsv`; Fifteen reads solvable shuffle seeds from `RomFS/levels.txt`.

| Field | 2048 | Fifteen |
|---|---|---|
| game_id | nsa-2048 | nsa-fifteen |
| runtime_slot_id | nsa-2048-v1 | nsa-fifteen-v1 |
| Library | libnsa_2048.so | libnsa_fifteen.so |
| Gameplay | Merge tiles toward 2048 | Arrange tiles 1–15 by moving the empty cell |
| Controls | Swipe and directions | Adjacent tile tap, swipe, directions; X undo, Y new game |
| Persistence | Independent state.dat | Independent state.dat with different magic/checksum |
| Audio | Native tone output | Native tone output |
| New candidate phone acceptance | Pending | Pending |

Separate `public-originals` and `internal-botw` acceptance inventories preserve all original U/requirement IDs. The public APK still needs its own two-game G0, A/B switching, actual input, audio, save/reload and return. Only explicitly BotW-specific U-044 is inapplicable to the public original games. Generic audio/performance/P0 requirements remain mandatory; no other APK's evidence can be borrowed. Original puzzles redraw on input changes; this is not a claim of meeting a sustained 30/60 FPS tier. Applicable performance requires real measurements.

## Implementation matrix

| ID | Change | Verification boundary |
|---|---|---|
| OPT-01 | Second original game, strict public allowlist, artifact-specific acceptance profiles | Cannot relabel evidence kinds, waive G0 or promote private content |
| OPT-02 | Signed64 counts, exact 8 MiB chunk geometry, worker reads ≤1 MiB | Invalid size/offset/count/short nonfinal blocks fail before archive reads |
| OPT-03 | Producer/worker/Android path, prefix and summary parity | NFC, controls, portable reserved names, I/ı collisions and exact digests |
| OPT-04 | Durable import owner before staging mkdir | Same-operation retry, cancellation and process death preserve committed/unique old saves |
| OPT-05 | Streaming JSON into disposable disk SQLite | Per-value/depth/raw-byte limits; active leases and 24-hour orphan reclamation |
| OPT-06 | Cooperative hash/copy checkpoints; hash during extraction | Complete archive, file and activation checks remain; phone latency pending |
| OPT-07 | Reclaim owned unusable pre-VERIFIED staging on failure | Trusted downloads, complete recovery candidates and old installs remain protected |
| OPT-08 | Stable failure references, diagnostic whitelist, catalogue timings and retention health | No paths/nonces/credentials/raw exception messages; retention independent of worker heartbeat |
| OPT-09 | Indexed projections, SQL snapshot entries and bounded pages | Frozen metadata, later withdrawal/access checks, preserved CAS; no production load claim |
| OPT-10 | Three full hashed platform locks, dependency triggers, actual inventory/SBOM | Matching platform build still required; locking is not byte reproducibility |
| OPT-11 | Single formal publisher; platform workflows only upload CI artifacts | Published release events and --clobber paths removed |
| OPT-12 | ZIP central-directory preflight and layered restore budgets | ZIP64/classic 65535 boundary; isolated restoration never overwrites the original |
| OPT-13 | Bilingual current-state navigation and history separation | Review/media identity preserved and superseded by this implementation record |

## Persistence and resource budgets

Room **3→4** adds non-null `errorCode`, `errorPhase` and `requestId` with empty defaults, plus a session_diagnostics table for sanitized stage history. Existing 1→2→3→4 migrations preserve task ownership, bytes and command generations. These fields reference the last failure; current state/intent still controls behavior after retry or completion.

Server projection schema 2 adds indexed game/relationship/build/channel/search/genre/UTC rights/expiry columns and `catalogue_entries`. Migration preserves payload bytes, revision, timestamps and IDs. Production must back up, enter maintenance, run the explicit migration and update API/worker together; startup fails on a missing schema. Old 15-minute snapshot records remain readable during the transition. Retention uses revision+payload guards against identity reuse/ABA deletion.

Limits remain: file index 64 MiB, chunk index 16 MiB, 250000 files, 1024 UTF-8 bytes/32 path components, 8192 characters per parser value and depth 32. SQLite lookup caches use about 2 MiB of page cache and disposable disk; that is not a limit on total process memory. ZIP preflight permits ≤64 MiB central metadata, ≤1024-byte names, ≤4096-byte extras and ≤1024-byte entry comments before ZipFile allocation. Client hash buffers are ≤1 MiB and chunk copy/check buffers ≤64 KiB. Eight MiB defines trusted checkpoints, not a required single allocation.

Save drafts have durable ownership before staging creation. Existing operation/runtime exclusion applies to recovery and cancellation. Failed extraction can reclaim only owned pre-VERIFIED staging. Committed saves, backups, complete recovery candidates, trusted prefixes and the only old copy remain protected. A cleanup failure retains ownership/journal for retry.

Restore supports `--max-unpacked-bytes` (64 GiB default) and `--max-files` (250000 default). Encrypted output, central metadata, declared expansion, actual writes and free disk space are checked before publishing an isolated destination. SQLite integrity and all included object digests are verified. S3 versioned deletion still requires an operator lifecycle policy for noncurrent versions; local retention success does not prove those historical versions were physically erased.

## Commands and operations

After bootstrap on clean source:

```powershell
./devtools/hall.ps1 identities
./devtools/hall.ps1 native
./devtools/hall.ps1 content
./devtools/hall.ps1 build
```

Identities selects both originals by default. Only `identities -WithBotw` adds existing private local BotW inputs. Source/profile changes require new compiled identities and immutable content release IDs. Original game data is left in place.

Run API/worker in separate native terminals, then `publish-2048` and `publish-fifteen`. These commands use actual uploads, worker verification and independent rights/release reviews. They do not deploy a public service. Public downloading still requires matching verified device compatibility; invited internal development may explicitly acknowledge experimental content.

Production collection consumes `services/local/public-slots.json`, permits exactly both originals plus bootstrap, and continues to require real protected endpoint/signing/trust inputs. Publication verifies exact APK, source, public scope, full ledger and actual phone/deployment evidence. It continues to reject publication while those user-deferred gates remain open.

`NSA_DIAGNOSTIC_RETENTION_DAYS` defaults to 30 (range 1–365); `NSA_MAINTENANCE_HISTORY_DAYS` defaults to 30 (range 1–90) for scheduled maintenance attempt history. Existing upload deadlines are not silently extended by configuration changes. Health exposes recent attempt/success, safe error code, consecutive failures and overdue backlog independently of verification heartbeat. Server-Timing and client request duration omit credentials.

Desktop runners install the [matching hashed dependency graph](../../packaging/dependencies/README.md). Bundles record actual installed versions, lock digest and source revision in `DEPENDENCIES.json`, `DEPENDENCIES.txt` and `SBOM.cdx.json`. Only the unified release workflow publishes checked Windows/macOS assets; standalone jobs cannot replace public attachments.

## Consolidated verification and remaining acceptance

The complete source/contracts/tests/bilingual docs batch precedes consolidated service, eight-group document, native rule, JVM, lint, candidate and instrumentation-APK compilation checks. Failures and corrections are retained. `hall_scale.py` measures 1000/40000-entry indexes and 100/5000-game SQLite query primitives in fresh child processes, without private game data, phone access or production connections. Results are recorded separately after execution.

Awaiting user scheduling: exact-candidate two-game G0, audio, save/reload, sustained play, process recovery, network/disk fault matrix, real large-package memory curves and device coverage; actual endpoint/TLS/PostgreSQL/object storage/OIDC/signing and restore drills. Historical BotW 7–13 FPS is not sustained playability acceptance. New screenshots/GIF/video require actual new-candidate execution and are not replaced by mockups.

Independent source review also led to durable sanitized session traces for launch checks, runtime stages/relative timing, save, return and orphan recovery, with exact core/profile/module/manifest/library identities. Retain ≤100 completed sessions / 7 days and ≤16 KiB per trace; preview/upload includes the latest ten. Original app version and observer version remain distinct across upgrades; unknown old versions remain unknown. Native logs use a 48 MiB budget (≤8 MiB old + ≤40 MiB active), reserving 2 MiB for structured history. Nonces, paths and raw exceptions remain excluded.

Local development uploads and retention now serialize the final rename/delete with the same database row lock and fresh state/revision/expiry checks, preventing late uploads from recreating expired files. This route returns 404 in production; S3 lifecycle remains a deployment check. Retention configuration audits retain old and new values. Public policy fixes physical evidence kinds for RUN and SAVE-02; other unclassified rules still require classification and actual evidence before acceptance.

Consolidated host results: [execution record](verification/optimization-2026-12-02/implementation.json). Services **141/141**; core **147 cases, five skipped, zero failed**; JVM **40/40**, lint **zero errors / 22 warnings**, instrumentation APK compiled only; contracts **8/8 groups**. The core record distinguishes the actual NDK Clang/native GNU host harness from real GCC/POSIX execution. The 40000-entry index measured about 100 KB Python heap and 60 MiB peak process working set, with tracemalloc overhead and without complete ZIP extraction. A 5000-game snapshot used two SQL queries; a 24-item page used one. [Scale data](verification/optimization-2026-12-02/host-scale.json) preserves concurrent-host and dirty-source context. Final native artifact identities follow below.

Both local candidates were assembled and checked for package/code 3/debug signer, complete assets/native inventory, compiled identity and SONAME. Both use internal development inputs and cannot enter public production APK publication. Original content packages also passed the production archive validator.

| Candidate scope | Native source | Slots | APK SHA-256 | MiB |
|---|---|---|---|---|
| internal-originals-development | 7ff14c3 | 2 | be613eb62a22f25542ab327eac6f373ea797e8f598ffb3888733b28d63446367 | 66.958 |
| internal-originals-and-botw | 49070b6 | 3 | 8c6da5fa7f4c0b69713f6ccf94d4e31f88c998add919c599a6e966a99ad19272 | 74.088 |

All 145 BotW native sources compiled successfully into the isolated three-slot internal candidate. Original inputs and the phone were untouched. Independent source review/refutation covers 16 rules across PKG-04, SAVE-04, NFR-02 and NFR-10; the other 344 rules did not receive the same individual audit in this batch. The [machine record](verification/optimization-2026-12-02/implementation.json) retains initial failures, corrections and boundaries.

Release patch: v0.6.0 builds passed, but pre-publication byte checks rejected Windows CRLF dependency inventory. No formal assets were uploaded. Explicit UTF-8/LF and an actual producer-to-ZIP regression fix the boundary; patch core results are **147 cases, five skipped, zero failures**. The original tag is retained; [v0.6.1](../releases/v0.6.1.md) repeats the complete release workflow.

Final publication: [v0.6.1 is public](https://github.com/wikigsroom/NsA-core/releases/tag/v0.6.1), with [independent read-back of all four assets](verification/release-v0.6.1.json). Each archive matches 444 tagged documentation/media files and the dependency inventory. Formal assets cover source/desktop companion tools; internal Android candidates and user-deferred phone/deployment gates retain their original scope.
