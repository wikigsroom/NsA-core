# Complete Android development batch · 2026-12-01

[简体中文](development-round-2026-12-01.zh-CN.md) · [Stable delivery ledger](delivery-ledger.md) · [ADR 0012](../engineering/decisions/0012-android-distribution-and-complete-development.md)

The product is one Android app: install, discover a supported title, download, prepare, play locally, save and return. Desktop authoring tools are companion deliverables. The user explicitly deferred physical acceptance and actual deployment, and will provide the deployment location later. Source, build configuration, native operating tools and host verification proceed independently.

## Build and content identities

Android version code 2 / 0.2.0 lives in `android/version.properties`. `org.nsa.hall.debug` preserves the existing development identity; `org.nsa.hall.candidate` is a separate internal candidate. Production uses `org.nsa.hall`, an actual HTTPS catalogue, independent production content trust and an explicitly configured APK signing key. Runtime ABI remains v1; Room migrates 1→2→3 without deleting player records. Tool version, Android version, native revision, content release and evidence identity remain distinct.

Generated main assets/native libraries are excluded from all variants. Debug and candidate read generated debug inputs; release reads only `NSA_ANDROID_RELEASE_INPUT`. Public preparation currently permits the original MIT 2048 module. Private BotW libraries, invitations, development CA/trust and unreviewed files are rejected. APK verification checks actual packaged library identities, package/version, certificate and embedded catalogue URL. No production private key is generated or escrowed by this batch. Configure the protected `android-production` environment when the real operator infrastructure exists.

## Player behavior

The accepted Obsidian portrait design is retained. Library proportions, cover fallbacks and adaptive columns/actions are restored; large fonts stack controls. Only actual game execution uses landscape. Server catalogue metadata can supply a stable HTTPS cover.

Draft search text, local library filtering, submitted catalogue intent and successful cached results have separate lifetimes. A failed submitted Q2 survives main-process reconstruction without showing Q1 results/cursor. Endpoint, query and genre bind pagination. Notifications navigate to the specific task; cancellation opens the existing confirmation. Diagnostics remain opt-in per submission and show the exact JSON, compressed size and retention before upload. The report includes version/capabilities and at most 100 transfer summaries; raw logs, paths, saves, keys and game data are excluded.

## Transfers and runtime recovery

API 34+ uses one durable UIDT job per transfer; API 31–33 retains foreground WorkManager. Both use the same transfer/install engine, kernel lease, object binding, chunk hashing and sync-before-accounting. UIDT is scheduled only from explicit actions in a resumed hall. A scheduling rejection does not fall back to a long foreground service. The assigned network is used for content and authorization/credential requests.

Every user command advances a persisted generation. Old progress/failure/stop callbacks cannot overwrite a new resume. Network constraint loss can be redelivered by Android; unknown stops become `system_paused`. Task Manager may kill the app without a callback. A later hall cold start preserves verified chunks, considers queued siblings and requires explicit continuation unless a legitimate system UIDT delivery already owns recovery. Maintenance does not manufacture user eligibility. Resource/network/space waits use OS backoff, without an exact wake-time promise.

Remaining storage includes archive, extraction, working space, both indexes, the installed file-index copy, metadata allowance and the larger of 2 GiB or 5% of expansion. The check runs before auxiliary downloads. Verified allocated indexes are deducted once; old detail caches use a conservative estimate.

Java coordinates lifecycle, audio focus, user pause and interruption acknowledgement. Focus gain cannot clear a user pause. Bootstrap starts paused and requires fresh Java authorization after Android resumes. The native input thread clears held state, axes, touch/gesture history and pending edges, rejects pre-boundary events and requires a new touch/neutral stick. Potential graphics waits are moved away from the Android main thread. These paths still require physical lifecycle/audio acceptance.

Authenticated read-only reconnection leaves the user in the hall. Explicit Continue opens the existing game window. A monotonic 60-second watchdog also covers missing PREPARED. Unresponsive sessions retain their resource/save protection. Dead-session recovery explains that only committed saves are reloadable. Native stderr is filtered as complete bounded records before writing; split secrets/paths and oversized records are redacted. Bootstrap uses the same filter.

## Service and operations

All management operations enforce contract roles before receipt replay. Canonical roles are builder/editor/qa/reviewer/publisher/oncall/admin, with legacy aliases. The normative principal-role route and the staff-role route share audited mutation behavior and prohibit changing one's own assignment. Raw artifacts also require an owner, explicit object grant or assigned associated-game scope. Cross-owner independent review remains possible; reference creation cannot launder guessed object IDs. Diagnostics require an assigned ticket and valid retention. Staff navigation is role-aware and login uses the identity endpoint rather than an oncall-only health endpoint.

HTTP replay responses are encrypted with AES-256-GCM, a domain-derived key and receipt-bound AAD. Exact retry behavior remains: bootstrap 10 minutes, refresh 24 hours. Explicit migration and lazy replay upgrade legacy plaintext while preserving expiry/digest/payload. Production endpoint settings reject HTTP, credentials, query/fragment, invalid ports and local/metadata endpoints. Signing-key revocation is permanent, audited and included in monotonic policy; the active signer cannot revoke itself, and startup rejects a revoked signer.

App updates filter by installed version, application, channel, API and ABI. Publication is monotonic per application/channel; download grants bind the selected version. Size and notes are shown. Hash/package/certificate/version checks and save backups precede the system installer. A durable attempt survives permission/installer round trips; returning checks actual installed facts and offers continuation without claiming success from opening a system page.

`hall_ops.py` reads private environment files as data, supplies offline planning and online preflight, and controls local native API/worker processes through instance-specific cooperative stop files. It never kills an unrelated reused PID. The API binds localhost behind the operator's real TLS proxy. Worker heartbeat/leased work and backlog are observable. Use the commands in the Chinese guide or [deployment guide](../deployment.md); no containers, WSL, VM or emulator are needed.

`hall_backup.py` uses a separately escrowed 32-byte key and authenticated bounded chunks. Backups contain a consistent database snapshot, service secret, content private key and recovery inventory. PostgreSQL shares an exported snapshot with pg_dump. Production requires versioned S3 and retained object versions; local SQLite uses online backup and verifies copied local objects. Restore extraction authenticates everything into a new isolated directory and checks database digest/SQLite integrity. It does not connect to or overwrite the production database. Actual PostgreSQL/S3 restore drills remain deployment acceptance.

## Verification and publication

Commit the complete source batch before native collection. Native outputs are revision-specific below `.gamedump/Hall/build/<revision>/`; old builds and original inputs remain intact. Changed 2048 bindings produce a new immutable resource release. Unchanged private BotW resources can be reused without copying the entire game again. Windows Python transitive versions are recorded in the Windows lock files; Android dependency locking is enabled and the consolidated build produces its reviewed lock.

`Android hall build` checks the original demo candidate, backend, JVM/lint and actual APK contents. `Signed Android distribution` requires real protected production inputs and emits an APK verification record. `Publish accepted Android APK` downloads the same previously tested CI artifact, checks the delivery ledger/evidence hashes/exact APK, attaches it to the completed normal core release and verifies public read-back. It never rebuilds or resigns the accepted APK. Existing Windows/macOS companion workflows remain separate.

The ledger retains U-001–U-075. Source, host, device, deployment and publication evidence cannot substitute for one another. `check-release` fails while device/deployment acceptance is user-deferred; U-074/U-075 are publication/postpublication steps. The five P1 options do not silently expand the first release.

New regressions cover restoration, watchdog/pause ownership, storage, generations, artifact/role boundaries, encrypted receipts/migration/tampering, monotonic updates, endpoints, actual C headers, SQLite backup/restore and release gates. Execute them together after the source/document batch. Results and exact candidate identities are recorded separately.

Existing screenshots/GIFs/MP4s remain real **2026-11-07 historical APK evidence**. This batch captures no phone media. BotW remains experimental: representative performance, logic speed, audio, graphics, sustained 30-minute play and final two-game switching are still open. No new frame-rate, G0 or production-playability claim is made from host checks.
