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

## Consolidated correction batch

The first consolidated attempt compiled both native slots and passed the 135-case companion suite (39 platform skips), eight documentation groups and staff JavaScript parsing. Backend results were 60 passed / 18 failed: the client ZIP media type did not match the gzip-only request contract, SQLite context managers left Windows handles open, and several new assertions/route names were incorrect. Android compilation failed at Kotlin DNS construction and ambiguous generated-resource imports. Those failures remain in the local raw evidence; they are not reported as successful checks.

The correction batch addresses the independently confirmed edge paths together. Catalogue submissions no longer wait behind unrelated business actions; restoration keeps multipage results until explicit refresh. Reconnection clears any old enter-game request, rejects stale connection callbacks and gives Stop Connecting a non-destructive action. Its cancellation does not issue the game termination command.

Cold transfer reconciliation covers migrated rows with no scheduler marker and the death window between enqueue and submission, on both scheduler families. ApplicationExitInfo user-requested exits are fingerprinted and consumed durably before any background execution; a known user stop overrides an apparent scheduler delivery. FIFO admission checks actual network, cellular consent, game lease, retry time and storage eligibility. The legacy foreground snapshot and failure callbacks retain their original generations, and an old foreground rejection does not fail a newer appended successor.

Project scope is checked on management reads and writes, including feedback mutation and transitive build references before a release association is created. Canonical role aliases pass both contract and action guards. Expired encrypted response receipts are removed at their own expiry by a separate 30-second maintenance loop; long verification work cannot starve retention. This is bounded periodic cleanup, not a promise of zero-delay physical erasure. ZIP and legacy gzip share the same strict report schema and 1 MiB uncompressed limit; staff downloads retain the actual media type. SQLite source/restore handles close explicitly before Windows cleanup/rename.

The native frontend caches the latest real window focus and synchronizes its final replay with focus callbacks. Original 2048 rejects repeats whose physical key-down predates the reset boundary. The old/fallback external Pad branch compares a persistent reset epoch so a native callback consuming the reset inside poll cannot preserve a local latch. OriginalPad and the public 2048 path do not use that fallback branch; the theoretical callback interleaving is not claimed as an observed phone failure. Native outputs must be rebuilt from the corrected revision.

After database migration, the trusted host can provision the first exact OIDC subject using `hall_ops.py ... provision-admin --subject SUBJECT --reason "Initial administrator bootstrap"`. This one-time audited operation creates no password/token and serializes against concurrent bootstrap; it refuses if an administrator already exists. Later assignments use the authenticated API. Neither this command nor a production deployment is executed against a real environment in this batch.

CI reads versionCode from the shared version properties. Room schema 3 is checked in. The offline contract validator includes the complete merged API and extension references. Correction regressions, native collection, JVM/lint/APK builds and contract checks run only after the complete source/docs batch; their actual outcomes are recorded separately. Physical/deployment cases and the 360 rule-level acceptance inventory remain unaccepted.

## Final bounded concurrency corrections

The second consolidated run passed all 88 backend cases, rebuilt both native slots and passed 31 JVM cases; debug/candidate/test APK assembly succeeded. Lint still failed with one API-level manifest error (22 warnings), and documentation reference walking needed to resolve extension-local component references against the assembled API (7/8 groups). Both failures are retained and corrected; no lint baseline or global suppression is added.

The UIDT service is disabled by the default resource and enabled only by API 34 resources, with its manifest API target declared; scheduling remains API guarded. Recovery proof is now a task/generation map: actual delivery of B cannot conceal orphan A or a newer unsubmitted generation. A displayed cancel callback freezes its connection epoch and mode; the controller rejects completed, old or mismatched attempts before any side effect. Retention deletes require the observed record revision, preserving a valid receipt created by concurrent expired-key reuse. A regression interleaves a real second SQLite transaction before cleanup. The Android persistence case for sibling delivery/new generation is compiled but not run on a phone.

The protected artifact upload allows hidden paths only for its three explicit reviewed files, including the two public JSON records below `.gamedump`; signing files and directory wildcards are absent. This follows [the action's hidden-file rules](https://github.com/actions/upload-artifact#uploading-hidden-files). The complete subsequent check results and exact artifact identities belong to the final verification record, not to the preceding failed attempts.
