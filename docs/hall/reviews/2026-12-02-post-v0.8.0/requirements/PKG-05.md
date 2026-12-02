> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## PKG-05 — Remaining peak space

> 下载、解包和旧版并存的峰值按当前真实字节数计算；再次执行空间检查。手机 `/data` 与 `/sdcard` 可能是同一卷的视图，不能相加当作两份容量。
> — docs/product/产品需求细则.md:628; docs/product/data/requirements.json:1467

**Verdict:** partial · high confidence · frozen `e0de62874c0b531a95901fbffb4ae9bc220d6264`. One candidate. ADR 0013–0015 take precedence over historical implementation wording; OPT-02/05/06/07/20/21/33/35 controls are credited.

**Demands:** compare current free with remaining download/expansion/work plus reserve; avoid double-counting and false preallocation credit; repeat admission and retain recoverability. Engineering `04-transfer-install-save.md:36–45` specifies checked64, `max(2 GiB, ceil(expanded/20))` and pre-commit recalculation.

**Paths walked:** S04 `HallApp:415–422,560–561 → HallRepository.enqueue:293–317`; both `TransferWorker:24–28 / TransferJobService:39–43 → TransferRunner.run/perform → Installation.install → finish → InstallCommit.recover → activate`. Cold start `HallRepository:154–162 → Installation.recover / StorageReconciliation.reconcile`. Read relevant exceptions/cancellation, conditional DAO persistence, writer lease, hashes and directory barriers. References below are under `android/app/src/main/java/org/nsa/hall/` unless specified; exact file/line objects are in JSON.

---

**PKG-05.01 — partial; high confidence**

> 额外所需为尚需分配下载量、尚需展开量、剩余工作空间与余量之和。
> — 产品需求细则.md:634; requirements.json:1471

`transfer/StorageBudget:4–10` adds remaining archive/expansion, full working allowance, reserve, both remaining raw indexes, final index copy and 256 KiB with checked sums. Decimal parsing is signed64 (`security/Trust:14`). Preparation/missing chunks recheck (`TransferRunner:180,202`); each extraction entry rechecks and credits actual synced output (`Installation:171–186`). F1 below narrows the gap to commit admission. Raw indexes, disposable SQLite lookups and chunk temporaries coexist with archive/staging; actual use reduces free. Keeping full working allowance is conservative, not a proven leak.

**PKG-05.02 — implemented; high confidence**

> 当前空闲已扣除旧版占用，不能把旧版再加一次；同卷视图只计算一份容量。
> — 产品需求细则.md:635; requirements.json:1475

`data/HallRepository:312` reads only `StatFs(filesDir).availableBytes`. Private content/transfer/version/save roots (`:49–50,92–97`) and backup roots (`SaveManager:131–140`) constrain volume identity; no st_dev table is needed for two selectable views. Formula has no old-version operand or /data+/sdcard sum. Publication and backup use rename; old data remains until safe cleanup (`InstallCommit:35–55`).

**PKG-05.03 — implemented; high confidence for current paths**

> 稀疏逻辑长度不算已经分配的物理空间；预分配量需要可验证记录。
> — 产品需求细则.md:636; requirements.json:1479

No preallocation writer/credit exists. Correct contiguous hashes → verified temporary→archive copy → sync → progress (`TransferRunner:191–244`); recovery rehashes/trims (`StorageReconciliation:63–78`). Index credit requires length+digest (`TransferRunner:91–96`); expansion credit uses actual synced/hashed writes. The two setLength calls reconcile verified endpoints, without crediting unverified holes. Correct content needing no rewrite requires no future allocation; a digest does not measure physical blocks.

**PKG-05.04 — implemented; high confidence in source paths**

> 空间预检不保证外部应用不会占用，写入时仍须处理失败并恢复。
> — 产品需求细则.md:637; requirements.json:1483

Write/sync/rename failures reach `TransferRunner:47–65`; IOException maps to IO_WRITE_FAILED (`TransferFailure:12–29`). Conditional Room writes preserve intent/trusted progress and bound retries (`Database:43–55`); retry re-enters admission. Reclaim/cancel protects VERIFIED candidates, trusted archive, saves and sole old copies (`Installation:247–316`). Commit errors preserve journals and INSTALL_COMMIT_FAILED; activated cleanup is distinct (`:106–123`), crediting OPT-33. No immediate dedicated ENOSPC recalc branch was found; this does not establish failed recovery.

---

**Candidate PKG-05-F1 — No full pre-commit space recheck** · code_gap · high confidence.

Last content comparison is inside extraction (`Installation:171`). Final index/READY, backup, VERIFIED and commit/recovery (`:190–216`; `InstallCommit:26–48`) add no full budget comparison. `prepareActivation:94` returns for new/no-save installs; unchanged backup skips creation. New backup checks only bytes+64 MiB (`SaveManager:96`). Engineering §3:45 explicitly requires pre-commit recalculation.

Trigger: free drops after the last file check or while a complete candidate awaits recovery; small commit writes still succeed. Activation can proceed below the configured reserve. No ENOSPC/corruption/data-loss incident is claimed. Counterevidence: per-chunk/per-file admission, reserve, backup check, rename and recovery journals remain. Suggested fix: shared phase-aware normal/recovery admission, credit complete archive/expansion/final index, include refreshed backup work and preserve valid candidate on storage wait. Parent-coordinated free-space-provider injection is proposed, not executed.

**Searched:** exact patterns/scopes/results are in each JSON rule. `fallocate|st_blocks|st_dev|prealloc|setLength` across hall Kotlin found only `StorageReconciliation:73` and `TransferRunner:244` setLength. The content/activation search found only Installation:171's comparison and backup-specific checks; capacity search found one StatFs source. Failed initial app/HallDatabase/glob paths were corrected; no absence claim rests on them.

**Coverage only:** read `DevelopmentRoundTest:52–61`, `StorageBoundaryTest:10–12`, `TransferBoundaryTest:115–150`, `TransferPersistenceTest:227–250`: arithmetic/index credits/overflow, publication and cleanup interruption, sole-old-copy and commit-error cases. No tests rerun.

**Open questions / limits:** F1 awaits independent challenge. No space/sparse/mount/ENOSPC/power-loss measurement; platform StatFs/SQLite/ZipFile/Os/Room and unrelated trust/HTTP/runtime/save-swap/GC internals are not recursively audited. No private data, ignored probes, network/browser, device or virtualization used. AC-P04/CON-05/deferred acceptance unchanged.
