# 0.8.0 completion: consistent approval, recovery and evidence

[简体中文](completion-v0.8.0-2026-12-02.zh-CN.md) · [Bilingual operating guide](operations-v0.8.0-2026-12-02.md) · [ADR 0015](../engineering/decisions/0015-recovery-approval-and-evidence-consistency.md) · [Original review](post-release-review-v0.7.0-2026-12-02.md)

This batch implements **all 25 OPT-32–56 follow-ups**, targeting **Android 0.5.0 / code 5** and **source/desktop companions 0.8.0**. Room 4, content schema 1 and runtime ABI 1 stay unchanged. HTTP extensions advance to 1.4.0, retaining 57 operations / 51 paths. Requirement, screen and acceptance IDs remain stable.

The whole implementation/contracts/regression/documentation batch precedes consolidated checks. Implementation is not acceptance: exact execution results, source identities, candidates and failures are recorded separately. Phone and actual deployment remain user-deferred. No USB, emulator, Docker, WSL or VM is used, and no generated image is presented as a new device capture.

| IDs | Implemented result |
|---|---|
| OPT-32 | One API/signer resolver checks affirmative review over release, manifest, rights revision and evidence. Blocking invalidates approval; fresh review and evidence precede restoration. |
| OPT-33 | Commit errors propagate, retain INSTALL_COMMIT_FAILED/installing and cannot emit success through a swallowed failure. Activated cleanup debt is distinct. |
| OPT-34 | A stable installed-time/release predecessor order prevents successive rollback from selecting forward. Collection uses the same rule. |
| OPT-35 | Actual committed files plus index identity determine backup freshness; paused play refreshes pre-activation snapshots, and unchanged App retry backups can be reused. |
| OPT-36 | S26 offers explicit target/backup choices, revalidates at confirmation, protects current progress and reconciles save exchange with active-release/index activation. |
| OPT-37–38 | Exact applicable experimental evidence stays experimental; declared API/ABI/GPU/driver/page/RAM/Vulkan/features define the default scope, with normalized feature sets. Missing measurements are not wildcards. |
| OPT-39–40 | Browsing applies complete local runtime/minimum restrictions. Known serious blocks affect labels/actions independently of historical compatibility; authoritative refusal is not a successful cache fallback. |
| OPT-41 | Players can expand a redacted evidence date/duration/scene/input/reload summary. Raw QA attachments and private hashes stay private. |
| OPT-42–43 | Preview verification runs outside drawing, reacts to known revocation and displays recheck failure. System results identify their target and history; new attempts clear old messages. |
| OPT-44 | Re-consent creates a new event generation; event bodies stay immutable. The server discards only conflicting observations, preserving unrelated valid samples. |
| OPT-45–47 | Range success follows protocol validation; known-install preflight failures and owned-renewal failures keep trusted attribution. Unknown requests remain unassigned. |
| OPT-48–49 | Audits retain applicable mutation/observed revisions. Local collection receipts record actual deleted/residual bytes and failure, bounded to 100 records / seven days; failed cleanup retries. |
| OPT-50–51 | The game service hashes the native library on a preparation thread. Activity checks process-local verified identity. Hall covers are disposed, image memory cleared on the next frame, then runtime handoff is acknowledged; return/failure restores the page. |
| OPT-52 | Optional network upload holds no consent/gameplay lock. Withdrawal cancels registered calls; late registration cancels before send, and stale generations cannot acknowledge new queues. |
| OPT-53 | Bounded regular inputs are frozen before calculation; retained bytes, metrics and hashes agree. A complete staged bundle is published atomically. |
| OPT-54–56 | Search keeps a persistent label and keyboard action. The private READY adapter is explicitly mapped. Startup/first-content acceptance requires at least 30 independent samples. |

## Migration and operations

Upgrade API, worker and signer together after backing up database/object versions and the isolated signing environment. Database projection remains 3 with no new columns. JSON adds approval/block identities, snapshot fingerprints and audit revisions.

Legacy publication acquires no fabricated approval. Operators explicitly review current facts and republish before new manifest signing/downloads. Existing installed content is not deleted; its historical signed resource, policy and compiled-slot rules remain. Legacy blocking must be recorded again to establish a current blocker/evidence baseline. New applicable evidence is uploaded, another reviewer approves while state stays blocked, then publisher/admin restores. Reviewer must differ from both creator and blocker. Official restoration needs new verified evidence; internal restoration may use new experimental evidence. Failed evidence cannot clear a block. Rights/evidence revisions invalidate the old exact approval.

The signer RLS read example now includes `evidence`; the DBA reviews/applies the appropriate policy alteration for actual roles. Replaying CREATE POLICY blindly is inappropriate. API/worker still have no key access, and the example is not proof of deployed OS/DB privileges.

Old READY/import journals remain readable. Missing backup fingerprints trigger fresh snapshots. New rollback index metadata binds both release/manifest identities; Room commits index and active release together, while the file exchange retains its durable recovery journal. Invalid ownership or unreadable recovery facts preserve files rather than guess.

## Player behavior

The main flow remains discover → detail → download/prepare → manually play. Support badges explain the applicable evidence. Known blocking is shown separately from ordinary unlisting/offline cache. Download and launch retain signatures, policy, full resources and compiled-module checks.

Choose **管理游戏 → 选择旧版本与存档恢复方案**. A compatible save group allows current progress or an explicit older backup. An incompatible group requires a matching backup; without one, switching is refused. Confirmation explains that newer progress is not merged. Current saves are backed up first, and recovery never auto-starts a game. Collection protects active/predecessor, pending journals/tasks and all retained save/backup references.

App updates still require system confirmation. Prepare/retry/handoff retain envelope/revocation, file, package, increasing-code and certificate checks. Preview failure does not weaken installation. Historical target-scoped results are not a claim that opening the installer succeeded.

Statistics are initially off. A new opt-in starts a new observation generation; opt-out erases queued samples and cancels registered calls. Already delivered requests cannot be unsent. Network waits are outside consent/gameplay locks, and optional sampling remains distinct from all-user/server denominators and monthly availability.

## Evidence and acceptance limits

`hall_perf assemble` leaves originals intact and freezes regular inputs before validation/calculation. Budgets are 1 MiB each for plan/capture, 256 MiB frames and 128 MiB each logic/thermal. Stop capture writers before assembly. The retained snapshot, hashes and report use identical bytes. Failure does not publish a partial final directory. Cooperative publishers serialize a target with a publication lock; after an abnormal exit, establish that no publisher remains before removing its stale lock. Originals are retained.

Background hashing, cover disposal and short locks are implemented optimizations, not measured startup/FPS/memory/audio acceptance. The formal APK still requires protected CI and exact-artifact phone/deployment gates. 2048/Fifteen and experimental BotW retain separate identities and do not inherit old 2026-11-07 screenshots, GIFs, recordings or short-run performance.

The existing 75-item and three requirement ledgers retain their records. New source/candidate/check identities are recorded separately; source or host checks never promote deferred physical/production acceptance.

## Consolidated host execution

The [exact execution record](verification/completion-v0.8.0-2026-12-02.json) records 174 service tests, 50 JVM tests, 148 core tests with five POSIX cases reserved for native Linux CI, eight documentation/contract groups and zero lint errors / 23 warnings. Android instrumentation compiled only. Initial failures and corrections are retained, including Windows snapshot metadata/lock handling and an optional native-file key. Native APK compilation/identity and public companion publication are recorded separately as they complete. All four acceptance-ledger hashes remain unchanged.


Both private candidate APKs were freshly built and fully verified at source `4dc837cc`: originals 70,657,066 bytes (`943cd404…07cf722`); with experimental BotW 78,223,341 bytes (`a4b9d96d…d685642`). Both are `org.nsa.hall.candidate`, 0.5.0-candidate / code 5. All 145 BotW sources recompiled, zero cached/failed. Native/API/registry/resource/certificate identities remain separate from the subsequent source/tool release commit. No phone execution or APK upload occurred.

两份私有候选已完成真实编译和完整身份核验，分别约 67.4 MiB、74.6 MiB；准确 SHA 与路径见执行记录。源码／桌面工具版本在后续独立提交递增至 0.8.0，不冒充原生编译提交。真机、部署与新媒体继续按用户安排暂缓。


Final contract compatibility: authenticated staff/OIDC subjects are opaque, distinct from lower-case content IDs. The full blocked → fresh evidence → independent review → restoration path also passes with uppercase/punctuation subjects. 完整恢复流程已覆盖真实身份服务常见的大写／标点账户标识，服务测试最终为 174 项通过。


[v0.8.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) source/companion publication and [independent public read-back](verification/release-v0.8.0.json) completed: four assets, 561 exact tagged docs/media per archive, dependency/SBOM/version/hash checks passed. All final-source Windows/macOS/POSIX/Android workflows succeeded. 正式源码／桌面配套工具发行与公开回验已完成；精确候选、真机／部署暂缓及历史媒体身份继续分别保留。
