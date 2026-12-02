> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## CAT-07 — Task and installation ownership

> 同一游戏条目关联同一个下载与安装记录；从列表、搜索和详情重复点击不会创建第二份资源副本。
> — 产品需求细则 §CAT-07:L254; requirements.json:L560–595

**Verdict:** partial · high. Frozen source: `e0de62874c0b531a95901fbffb4ae9bc220d6264`. Source implementation is not acceptance.

**What this demands:** stable identities, one persisted owner, subscribed task/activation facts, and distinct old-install/new-task presentation.

**Paths walked:** discovery/search → detail → confirm → enqueue; repair also opens confirm. Room → ViewModel → cards. Both schedulers → shared runner/lease → installation journal/commit → Room activation. Cancel → maintenance/recovery → owned cleanup → acknowledgment.

ADR0008/0013–15 and current OPT-06/07/20/24/33/35/39/40 controls are credited. Full searches, references and limits are in CAT-07.json.

---

### CAT-07.01

> game_id 是逻辑身份，release_id 是不可变版本身份；名称修改不产生新资源副本。
> — 产品需求细则:L260

**Verdict:** implemented · high.

**Enforcement / paths:** Database.kt:L9–20 keys games and installs by IDs. HallRepository.kt:L92,L205–230 derives ID paths and preserves active pointers during metadata updates. enqueue binds manifest IDs; Installation.kt:L130–132,L208–216 rejects same-release digest changes and activates transactionally. Service rename changes metadata; AdminGameUpdate excludes identity fields.

**Searched / basis:** Android insert/owner/enqueue search finds one production insert; services/catalog+worker `updateRelease` has 0 hits, with creation/verification read. Display name never keys the walked resource paths. No rename experiment.

---

### CAT-07.02

> 同一游戏最多一个未结束内容任务，重复操作返回既有 task_id，目标版本改变需显式取消或更新。
> — 产品需求细则:L261

**Verdict:** partial · high · CAT-07-F1.

**Enforcement / paths:** operationLock plus unique ownerGameId retain ownership through pause/failure/cancel cleanup (Database:L11–14,L40–55). Retry mutates the same ID/generation; runner checkpoints fence stale writes. MaintenanceWorker:L14–29 and Installation:L287–316 acknowledge owned cancellation after cleanup.

**F1 trigger/result:** an existing task plus manage→repair→redownload→confirm (HallApp:L390–396,L416–422) reaches enqueue:L295, which throws instead of returning task_id. Normal detail already redirects to downloads; target changes are safely rejected. **No duplicate resource finding.** Return/focus existing ID for the same target, retain explicit changed-target conflict.

**Searched / limits:** production putTransfer/activeTransfer/enqueue callers walked. Android test/androidTest card/enqueue search: 0 hits; ownership/retry/migration assertions were read, not rerun.

---

### CAT-07.03

> 卡片进度从对应任务订阅，已安装状态从对应激活记录订阅，不能由页面本地布尔值推测。
> — 产品需求细则:L262

**Verdict:** partial · high · CAT-07-F2.

**Enforcement / paths:** MainActivity:L35–37 → HallApp:L87–90,L140–158 uses Room flows and activeRelease joins. TransferCard:L616–644 uses task bytes/total/state; installed labels use persisted activation, not a local Boolean.

**F2 / searched:** the full UI identity/TransferCard search finds progress only in downloads/install. Featured/CompactGame/GameRow:L503–545 have no pending-task input, so browse/library omit the GameCard.pendingTask projection required by 02-android-client.md:L15. Correct TaskCard provenance is credited; no rendering performed.

---

### CAT-07.04

> 同时保留旧安装与新版任务时，旧版继续入口和新版进度分开呈现。
> — 产品需求细则:L263

**Verdict:** partial · high · CAT-07-F2.

**Enforcement / paths:** verified commit switches active transactionally; preflight resolves that active install. Detail HallApp:L270–286 separates continue/manage from view-task.

**F2 trigger/result / search:** R1 ready plus R2 queued/downloading/paused: library has continue without R2 progress; detail has latest version heading and view-task, without old/new pairing. Progress at L589–654 is elsewhere, with no releaseId or old continue. S07 explicitly requires old/new versions and install/download states (screen-specs:L291–311).

**Counterevidence / fix:** active ownership and actions remain safe; no wrong-version-launch/overwrite claim. Join active install and owned task into cards/detail, labeling continue R1 separately from preparing R2 stage/bytes.

---

**Open questions:** two candidates await independent challenge. No tests/probes rerun or network/browser/device/virtualization used. SaveManager, StorageReconciliation, Trust, transport and runtime internals stop at read call boundaries; no recursive audit. OS latency, physical durability and deployment remain unverified; deferred gates and public two-original-MIT-game scope unchanged.
