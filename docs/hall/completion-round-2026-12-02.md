# Completion batch: OPT-14–31

[简体中文](completion-round-2026-12-02.zh-CN.md) · [ADR 0014](../engineering/decisions/0014-health-admission-signing-and-operations.md) · [Original review](post-release-review-2026-12-02.md)

This source batch targets **Android 0.4.0 / code 4** and **0.7.0 source/desktop companions**, retaining the approved dark portrait Obsidian design. Source implementation and host checks do not accept the product. Phone acceptance, actual deployment and media captured from the new APK remain deferred by the user.

## Implementation matrix

| ID | Resulting behavior | Main entry point | Verification boundary |
| --- | --- | --- | --- |
| OPT-14 | A normally ended, interactive, natively saved session creates a candidate. Explicit player confirmation plus resource/save checks establishes local rollback health. Rollback rechecks policy, slot and all bytes and backs up saves; collection protects references | ContentHealth / game management | New Room/filesystem cases; actual play, rollback and interruption tests await the phone |
| OPT-15 | Verified evidence binds actual APK SHA-256, versionCode, registry, runtime fingerprint, slot and effective driver; legacy evidence stays historical | compatibility.py / Trust | Positive/negative HTTP controls; measured device combinations remain independent |
| OPT-16 | Restricted regions require a short-lived trusted-edge assertion bound to the bearer credential; unknown regions fail closed across all delivery routes | regions.py | Forgery, cross-credential and existing-URL withdrawal controls; real region authority awaits deployment |
| OPT-17 | Never-published candidates cannot fetch manifests; ordinary unlisting preserves only an owned valid grant, subject to current rights and serious blocking | Manifest/download routes | HTTP regressions |
| OPT-18 | Production API/worker have no signing-key access. A separate purpose-restricted signer resolves committed approved facts; App updates need an independently reviewed candidate | services/signing | Local controlled HTTP provider tests; production identity, TLS, roles and escrow remain deployment work |
| OPT-19 | A hall session fails when its pinned custom Vulkan driver cannot initialize, without silently using a system driver | gfx_vk_core.c | Native compilation; device fault injection deferred |
| OPT-20 | Retry retains current ownership while syncing history; previous-only journals are discovered and validated; cancellation/completion safely retires history | Installation | New Android filesystem cases compiled; execution awaits the phone |
| OPT-21 | Recovery positive fixtures contain the required index schema, release and resource roles | TransferPersistenceTest | Test APK compilation is distinct from test execution |
| OPT-22 | Audit HTTP responses include canonical created_at and retain occurred_at as an alias | Audit route | Response schema validation |
| OPT-23 | Approved exact runtime dependencies and selected native inputs generate offline full-text notices; unknown dependencies, modified text and changed pinned external binaries fail | hall_notices / About | Dependency/text/APK asset checks; private modified driver distribution still requires review |
| OPT-24 | Every featured, compact and list card shows genre and support state, including unverified and blocked | CardSupport | Compilation; device typography and screenshot matrix deferred |
| OPT-25 | First-use content and CTA scroll together | Welcome | Compilation; small-screen/font interaction deferred |
| OPT-26 | Content maximum 520dp; phone/tablet horizontal gutters 16/24dp; header/navigation can wrap | HallApp | Compilation; physical layout matrix deferred |
| OPT-27 | Pending updates retain their envelope; prepare/retry/install recheck known revocations; legacy bare metadata requires exact authorized refetch | AppUpdater | JVM signature/revocation controls; no invented metadata-expiry policy |
| OPT-28 | Update collection respects active attempts and 24-hour installer leases, retains bounded old APK history and removes expired inactive partials | AppUpdater / update page | Compilation; system-installer lifecycle tests deferred |
| OPT-29 | Separate explicit opt-in, bounded observations, dedup/retention, grouped dashboard, separate server request counters, origin GET/Range probe and durable alert state | UsageObservations / metrics / operations | HTTP/storage/probe controls; external owners, routes and drills await deployment |
| OPT-30 | Query/scope/region/generation-matched snapshots share data while cursors remain installation-bound; mutations refresh first pages, rights boundaries expire caches, budgets fail visibly | catalogue_query | Concurrent creation, freshness, budget and collection controls; production scale deferred |
| OPT-31 | Freeze a hashed scene plan before importing presented frames, logic timing and thermal data; calculate cold/hot distributions and package immutable raw evidence | hall_perf | Synthetic mathematics controls; actual capture and human gameplay review deferred |

## Player flow and recovery

The primary flow remains portrait catalogue → support/size details → download confirmation → validation/install → landscape runtime → save/exit → original portrait flow. Official downloads require evidence for the current combination; invited internal experiments require explicit acknowledgement. Cards, first frames and historical media do not promote compatibility.

Game management offers local-health confirmation only after a normally exited native session with first-frame, interactive and save observations. The player confirms reaching an operable scene, actual input/save and absence of a blocking fault; the application then checks resource bytes and committed saves. Local health is a recovery decision, not the 30-minute input/audio/video/reload/performance acceptance gate.

Rollback searches locally confirmed compatible older versions under the current APK/registry, rechecks every file and policy, then backs up current saves before switching the active pointer. Collection is explicit and protects the active version, one usable compatible predecessor, pending journals/transfers/saves and every retained save/backup reference. When old-version conditions cannot be established, resources stay available for recovery. Deleting game resources still retains saves by default.

Pending App updates retain the signed envelope. Prepare/retry/install verify current known revocations, target, file hash, package/version and installed signing certificate before system confirmation. Old bare-metadata attempts must refetch the exact currently published version. No expiry is inferred from a temporary URL. Cached historical APKs are limited to two and 256 MiB in total; the pending APK and a 24-hour installer URI lease are protected separately, potentially retaining a maximum 2 GiB pending package. Inactive partials become eligible after 24 hours. Collection runs explicitly on the update page and before preparing a new update; active inputs are protected.

About → offline licenses reads bundled full texts without networking. The reviewed catalogue covers all 141 release runtime coordinates and selected native inputs; framework JNI is attributed through its Maven component. Unknown coordinates require review. The private Turnip binary is pinned to its existing release, archive and binary digest and carries Mesa source license texts. This inventory does not authorize public distribution of the modified binary or any game content.



Compatibility cache identity also binds the actual APK, registry, measured driver capability and execution bindings. An identity change downgrades cached catalogue/detail/library conclusions; an installed predecessor cannot borrow the latest release’s verified badge. Existing offline launches still check their installed signatures and policy without manufacturing new formal evidence.

## Observations and operational limits

Usage observations have their own initially disabled opt-in, separate from feedback diagnostics. They contain bounded event/attempt IDs, game/release, App version/hash, coarse device buckets, phase/outcome, stable error code and time. They exclude saves, keys, content bytes, raw logs and contact details. Immediate work and an opt-in periodic fallback drain the outbox. The local outbox is limited to 128 events / 256 KiB; dedup IDs to 4096 / seven days; server raw rows to 100000 / seven days. Capacity, stale samples, withdrawal and lost access may discard observations. Opt-out cancels work and deletes pending records; already transmitted requests cannot be recalled and expire under server retention. Consent is serialized with transmission, so no new request starts after opt-out finishes.

Offline delay and missing/dropped start or terminal events prevent all-user success estimates. Server download_authorization / url_renewal HTTP counts remain a separate source; neither source measures all-player installation or gameplay success. Aggregates use fixed device buckets and registered version codes, otherwise unregistered. Exact APK hashes remain in restricted raw detail.

Catalogue latency/error samples are explicitly per API process, configured for 300 seconds and capped at 10000. The dashboard also reports actual coverage, instance identity and truncation. Cold starts, low traffic and truncated samples do not prove full-window or monthly availability.

When configured, the worker probes one verified health_probe object of 2–65536 bytes about once a minute: full GET/hash, Range 206, Content-Range and ETag. URLs come from the object provider, never arbitrary user input. Unconfigured probes stay unconfigured. This checks the configured origin, not CDN edges, a phone network, large downloads or gameplay.

Checked-in initial alerts cover at least 20 authorization requests over five minutes with ≥5% failures, two consecutive probe failures, worker heartbeat older than 120 seconds and three consecutive retention failures. Open/resolved state is durable, owned by the oncall role and routed to the operations dashboard. Real people, external destinations and drills require deployment setup; no messages are sent by this batch.

## Migration and deployment

1. Back up the database, object versions and service secrets; escrow the signing key separately under its independent identity. Production backup schema 2 records key ID/public-key pin and never reads/includes a signing private key. Legacy schema 1 local key-containing backups remain extractable into a fresh isolated directory.
2. Stop API/workers for the maintenance window and run services/migrate.py or hall_ops.py migrate under the migration identity. Projection schema becomes **3**, adding region projections, catalogue generation and operational counters. Derived columns are backfilled without changing immutable payloads, revisions or audit. Do not invent missing hashes on historical evidence.
3. Production API/worker settings now require signer HTTPS endpoint, restricted service credential, DER public-key SHA-256 pin and key ID. Remove NSA_SIGNING_KEY; its presence is rejected. The signer uses a separate environment, OS identity and private key directory inaccessible to business processes.
4. A DBA must review the PostgreSQL role/RLS example under services/signing. Use non-owner, non-superuser identities without BYPASSRLS. The signer can read necessary facts, update policy state and insert audit; business identities cannot replace signed policy cache or advance the sequence. Key isolation does not make compromised business-database approval facts trustworthy; database writes and reviewer identity remain protected dependencies.
5. Run the independent signer behind operator-managed HTTPS/network controls and secret injection; verify its public-key pin before starting API/workers. Production cannot fall back to a newly generated local key.
6. App updates follow builder/editor candidate → different reviewer approval → publisher publication. Metadata/APK identity is immutable across approval; the independent formal APK/G0 gate still applies. Legacy published updates do not acquire a fabricated independent approval.
7. Android Room remains **4**. New fact prefixes store health, observation and update-lease state. Old installs are not automatically healthy; legacy pending metadata is refetched; previous-only installation journals recover only after ownership checks.
8. Snapshot row deletion does not immediately shrink physical database files. Defaults are 10000 games / 16 MiB estimated payload per snapshot; 200000 rows / 128 MiB and 4096 snapshots globally. The estimate budgets UTF-8 upper bounds and row allowance, not physical database storage. Execution plans, disk maintenance and live concurrency remain deployment acceptance.

See the [operations and capture guide](completion-operations-2026-12-02.md) for concrete commands and formats. These instructions do not claim any production command was executed.

## Verification and delivery

Local consolidated checks completed: 159 service tests; 11 affected signer/evidence-tool tests after the complete-window hardening (overlapping, not additive); 44 Android JVM tests; lint with zero errors / 23 warnings; 148 core tests with five explicitly Windows-skipped POSIX cases awaiting the corresponding remote Linux run; eight contract/doc groups; and operations JavaScript syntax. The Android instrumentation APK compiled but was not executed on a device. See the [machine execution record](verification/completion-2026-12-02-host.json) for failures and corrections. Native collection, candidates and remote publication are recorded separately against their actual source identities.

The complete source/contracts/migrations/regression/doc batch precedes consolidated service, contract, core, JVM, lint, native and candidate/test-APK builds. Preserve original failure output and record final exact source/artifact identities in verification records. Compiling Android tests is not executing them.



Native and candidate verification is [recorded separately](verification/completion-2026-12-02-candidates.json): originals APK approximately 67.2 MiB, SHA-256 `d6ee59ff…b591f11`; originals plus private experimental BotW approximately 74.4 MiB, SHA-256 `faf8ce5f…d5505c`. Both are code 4 at source `52703bf9`; all 145 BotW sources compiled. Actual compiled identities, native dependencies, full assets, package/version/certificate checks passed. Remote Windows/macOS/POSIX companion workflows and the Android workflow succeeded at the exact source identities linked in the record. Public input positive, extra-asset rejection and restored positive controls passed with ephemeral validation trust, not deployment trust.

No USB, virtual machine, WSL, Docker or public deployment is used in this batch. The 75-item ledger remains 2 accepted / 12 pending / 61 deferred_by_user, and all three current 360-rule ledgers retain their evidence states. New-candidate screenshots/GIF/video and exact-APK two-game G0 remain deferred. BotW has a separate experimental target and cannot borrow acceptance from either public original game.


正式源码／配套工具发行与独立公开回验已完成：[v0.7.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.7.0)、[机器回验记录](verification/release-v0.7.0.json)。All four public assets passed hashes, VERSION, dependencies/SBOM and 493 tagged docs/media per archive. Public release source is `2cd581af`; Android candidate source remains `52703bf9`. Existing device/deployment deferrals are unchanged.
