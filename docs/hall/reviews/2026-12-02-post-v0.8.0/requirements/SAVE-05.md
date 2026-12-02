> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## SAVE-05 — Upgrade backups and rollback

> 内容或 App 更新前保留可恢复的存档版本；回退内容版本前检查存档兼容。新版存档不能被未声明兼容的旧版直接覆盖或静默降级。
> — `docs/product/产品需求细则.md:970,976–979`; `data/requirements.json:2304–2317`.

**Verdict:** partial · medium · `e0de62874c0b531a95901fbffb4ae9bc220d6264`. Two candidates; source review, not acceptance.

**What this demands / enforcement:** fresh committed snapshots, compatible target/module/save, explicit backup choice and protected recovery references. ADR0015:9/current S26:389 resolve historical ambiguity. Credit OPT-04 import ownership, OPT-14 health/retention and OPT-34–36 stable predecessors, actual snapshot fingerprints and explicit coordinated restoration. Public scope: original MIT 2048/Fifteen; private BotW is separate.

---

**SAVE-05.01 — implemented / high**

> App/内容升级前按兼容规则保留最终激活前最新已提交存档快照及来源版本；暂停后新增提交需重验并刷新快照。

**Paths walked:** `TransferRunner:250–255 → Installation.install/recover → finish:112 → prepareActivation:90–104 → SaveManager:71–83,108–140`. Sorted committed file bytes plus index determine freshness; compatible activation backs up source-labelled, synced bytes and repeats comparison after pause. `AppUpdater.prepare/install/retry → backupChangedSaves:33–44` repeats under idle/operation exclusion before installer handoff. OS final-confirmation behavior is unverified; no pending-installer gameplay prohibition is inferred.

---

**SAVE-05.02 — partial / medium**

> 回退同时要求旧资源、旧模块和兼容保存组，不能只检查旧包还在。

**Paths walked:** `HallApp:303,306 → RollbackPage → ContentRollback:20–79 → ContentHealth:18–20,74–83 → HallRepository:392–401 → StorageReconciliation:18–50 / Trust.slot:116–129`. Normal checks cover idle/pending work, strict predecessor, current-APK health, full resources, signature/policy, compiled module/profile/shader/driver IDs/library, minimum capability and current group or exact-target-source matching backup. Partial is limited to F1's exceptional consumer.

---

**SAVE-05.03 — partial / medium**

> 不兼容的新版存档不静默降级；显示可选备份与影响，由用户明确选择。

**Paths walked:** `RollbackPage:783–807 → ContentRollback:63–69 → SaveManager:186–227 → SaveSwap:32–85`. UI explains incompatibility/no-backup refusal, date/size and no merge. Confirmation rechecks and backs up current data; full extraction precedes durable journal and one Room index/active transaction (`SaveManager:23–43,215–221`). Recovery compensates precommit or retains verified indexed new files; failure preserves journal. Confirm-dismiss changes selection only; commit UI disables dismissal.

---

**SAVE-05.04 — implemented / high**

> 清理旧版前检查是否仍承担回退或唯一备份引用，禁止自动删掉唯一恢复点。

**Paths walked:** `HallApp:302 → ContentHealth.collect:99–133`: explicit idle/no-pending action, healthy validated current, retain active/predecessor/save source/all backup sources. Unreadable backups or uncertain historical recovery refuse GC. Deletion marks repair_required first; failure retains retryable state. `Installation:266–285` preserves replaced until target validation. Whole-game deletion is SAVE-06.

---

**F1 · conditional_risk:** Initialized process retains indexed cross-group B→A rollback; new-tree verification fails but old B/g2 is restorable. `SaveSwap:51–68 → SaveManager:29–41` compensates active/index to B. `SessionController:178–188` already selected A, then constructs A session/package with now-B save_root (:198–215). Session creation (`HallRepository:384–390`) and service/activity authentication do not re-read active/group. Recover before preflight, then bind resulting identity. Counterevidence: cold initialization recovers before ready (:154–164); ordinary errors immediately try recovery (`SaveManager:222–227`); matching new tree keeps A. Reachability needs isolated fault injection; actual damage is unproved.

**F2 · optimization:** `ContentRollback:26–50` holds the global operation lock through target validation and T×min(N,200) metadata checks. All N backups are materialized/sorted before take(200); target count T is not paged. Only exact-source matching archives receive ZIP hashes. Existing archive/metadata/file/central-directory budgets, IO loading and cancellation-aware hashes are credited. Reuse bounded metadata and page preview, retaining full confirmation checks. No cost or ANR/memory result was measured.

---

**Searched:** exact patterns/scopes/results in JSON: `snapshotIdentity|save_backup_fingerprint|save_revisions` (transfer:9 hits); `\.rollback\(` (main:0 legacy callers); `compatibility_group|save-index:|rollback_target` (publication/recovery/launch); `collect|rollbackCandidate|backups|source_release_id|hasPending` (reference set); new-entry/fingerprint test search (health candidate/simulated rollback fields only). Failed brace/guessed-file queries were corrected, not used as absence proof.

**Evidence / open questions:** `RecoveryBoundaryTest:89–141` defines nine protocol checkpoints with variable index/active and stub sync; `RecoveryResourceBoundaryTest:21–30` tests ordering. Real Android Room definitions in `SaveRecoveryTest:39–91` and `TransferPersistenceTest:26–62` cover ordinary import/export/install/health, not new joint rollback/freshness faults. None was run. Signature internals, full IndexStore and native read/write remain outside this bounded review. No probes/network/browser/device/VM/private data/delegation. Physical durability, cancellation timing, OS installer behavior and performance remain unverified. All four acceptance statuses remain `unverified_current_candidate`.
