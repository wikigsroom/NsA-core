# Recovery and approval operating guide / 恢复与审批操作手册

[English implementation](completion-v0.8.0-2026-12-02.md) · [中文实施说明](completion-v0.8.0-2026-12-02.zh-CN.md) · [Base service/capture procedures](completion-operations-2026-12-02.md) · [ADR 0015](../engineering/decisions/0015-recovery-approval-and-evidence-consistency.md)

Source/tools 0.8.0; Android 0.5.0 / code 5; HTTP extensions 1.4.0; Room 4; server projection 3; runtime ABI 1. The procedures below describe operator/player actions, not completed production or phone acceptance. Use native host tools and the selected 游戏移植 workspace. Actual deployment and new-device checks remain deferred by the user.

本文说明操作条件和结果，不代表已经部署或完成真机验收。示例 ID、版本、摘要和证据必须来自真实工件；不得复制合成回归数据作为发布证据。旧安装、备份及历史媒体保留原身份。

## 1. Coordinated service upgrade / 服务协调升级

Back up the database and immutable object versions; retain the signer identity/pin and escrowed key independently. Stop API/worker for the maintenance window, deploy matching API, worker and signer code, review the signer's `evidence` read policy, then restart signer followed by API/worker. Projection schema remains 3: this batch adds no database column migration. Existing schema-2 installations still need the previous explicit migration before startup.

先保存数据库、对象版本和签名身份。API、worker、signer 应升级至同一批实现；签名账户增加读取 evidence 的适用权限，仍不得修改业务事实。参考 [RLS 示例](../../services/signing/postgresql-boundary.sql)，由 DBA 对现有策略执行适当的 ALTER，不能直接重复 CREATE POLICY。API/worker 不持有私钥。生产前仍须完成真实权限隔离、备份恢复和在线检查，不能把本机测试当作部署完成。

The [previous guide](completion-operations-2026-12-02.md#2-schema-migration-and-service-start--迁移与启动顺序) retains exact `hall_ops.py` start/migrate/preflight commands. Keep private `.env`, credentials, keys, objects and evidence outside Git under the selected workspace. This round does not initialize or replace an existing private development database.

## 2. Review and publication / 审核与发布

Approval binds the current release content, verified manifest digest, rights revision and linked evidence identities/revisions/digests. A rights or linked-evidence change invalidates it. The API and signer independently apply the same resolver. Legacy published data has no fabricated approval: an independent reviewer reviews the current facts, then the publisher republishes before issuing new manifests/download grants. Existing installed resources are retained and continue to use their signed-resource, policy and runtime checks.

后台依次打开内容发行记录、核对实际材料、由不同于创建者的 reviewer 审核，再由 publisher 发布。每次动作读取最新 `revision`；遇到 409 重新读取并复核，不覆盖并发变更。以下是请求体形状，不含凭据，不能直接当成真实审批：

```http
POST /admin/v1/releases/{release_id}/reviews
Content-Type: application/json

{
  "expected_revision": 12,
  "verdict": "approve",
  "reason": "Independent review of the current exact manifest, rights and evidence.",
  "evidence_ids": ["actual-current-evidence-id"]
}
```

Use the returned revision for `POST /admin/v1/releases/{release_id}/publish` with `expected_revision` and a substantive `reason`. Empty review `evidence_ids` keeps the current linked list; it does not silently delete evidence. Rejected review cannot sign or publish. Official publication still requires verified evidence and independently approved current rights.

## 3. Restore blocked content / 解除内容阻断

1. Read the blocked record and reason. Blocking clears approval and records blocker, block revision and the evidence baseline. A legacy block without that baseline must be recorded again through `/block` using its latest revision.
2. Repair the underlying issue and upload new applicable evidence through the existing verified upload/evidence flow. It must bind the release runtime, exact APK, registry, slot and permitted effective driver. Failed evidence never qualifies. Official restoration requires a new `verified` record; internal restoration may use a new `experimental` record.
3. A reviewer different from both creator and blocker submits the review above. Its state **stays blocked** while the exact facts gain restoration approval.
4. Publisher/admin uses `POST /admin/v1/releases/{release_id}/unblock` with the returned revision and reason. The server and signer recheck approval and applicability. No fresh evidence, changed facts or wrong reviewer means refusal.

解除阻断是新证据 → 独立复核 → 明确恢复三步。审核通过不会提前解除阻断；历史“曾验证”也不能代替本次新证据。旧证据与原阻断原因继续保留。普通下架与严重阻断有不同含义；本机卡片显示已知阻断，即使历史兼容证据曾通过，启动检查也继续拒绝受阻版本。

## 4. Select an older version and save / 选择旧版本与存档

On an idle app, open **管理游戏 → 选择旧版本与存档恢复方案**. The app offers only earlier installed versions that have the current APK's local healthy confirmation and pass complete policy/runtime/resource checks. Ordering is `(installation time, release ID)`; after C → B, the next predecessor is A, rather than selecting C again.

有兼容存档组时，可以保留当前进度，或明确选取该目标版本的备份。存档组不兼容时，必须有通过完整校验且 `source_release_id` 匹配目标版本的备份；没有合适备份则保留当前状态并拒绝切换。备份选择按最近 200 个本地归档搜索，其他组或损坏归档不会作为可用选项。

Confirmation rechecks the active release, target identity, policy, files and selected backup hash. It backs up the latest committed current progress first and explains that newer progress is not merged. Save file exchange retains a durable journal; the save index and active release change in one Room transaction. If interrupted, initialization reconciles the owned save exchange before installation recovery. Unknown ownership preserves files and asks for recovery rather than guessing. A successful switch returns to the hall; playing is a separate manual action.

暂停游戏后进度发生变化也必须更新升级前备份。备份新鲜度取决于实际已提交文件与索引身份，不能只看旧序号。App 更新对同一 APK 重试可沿用已有备份记录，但在安装前仍重新计算实际文件身份。不要手动编辑恢复 journal 或用卸载清数据解决恢复提示。

## 5. Evidence, updates and optional observations / 证据、更新与可选统计

Tap the compatibility badge on game detail to expand a redacted date, duration, scene description/limit, input/reload result and optional FPS/GPU summary. Exact declared API, ABI, GPU, driver, page size, RAM, Vulkan and feature set define evidence scope; normalized feature order is immaterial, missing optional measurements are not universal coverage. Experimental evidence remains experimental. Private QA objects and build hashes are not download links in this summary.

App 更新预览在后台核验并响应已知撤销；拒绝会显示重新检查提示。下载、重试和交给系统安装前继续核验。系统返回结果标明目标版本，并作为历史结果呈现；开始新尝试会清除旧提示，不把打开安装器写成安装成功。

Usage reporting defaults off. Opt-in creates a local consent generation; opt-out deletes the outbox/dedup state and cancels registered upload calls. Calls registering after withdrawal cancel before sending; stale generations cannot acknowledge a new queue. Network waits hold no consent/gameplay lock. Requests already delivered cannot be unsent. The server discards an event-ID/body conflict separately and still accepts unrelated valid events. Optional samples remain separate from server/all-user denominators.

## 6. Cleanup and audit / 清理与审计

Local log collection records actual deleted files/bytes, residual bytes, expiration and failed deletions. Receipts contain no paths or log contents and retain at most 100 records / seven days. Failed deletion is not counted as freed space; maintenance retries. Before launch, old logs must fit the 8 MiB allowance before reserving the 40 MiB writer budget. Inspect the local recovery message if a file remains locked; do not erase player saves to reclaim diagnostic space.

后台审计记录适用的变更前后修订；签名审计区分只读观察和策略快照创建/观察，保留实际对象修订及 payload/key 身份。审计不会记录 bearer、私钥或原始存档内容。签名审计不是新审批，也不能替代业务审核。

## 7. Freeze performance inputs / 冻结性能输入

Use the [existing capture procedure](completion-operations-2026-12-02.md#6-freeze-and-capture-performance-evidence--冻结并采集性能证据) to freeze a real scene plan before a real run and retain raw observations. Stop capture writers before assembling:

```powershell
services/.venv/Scripts/python.exe devtools/hall_perf.py assemble --plan .gamedump/Hall/evidence/run-001/frozen-plan.json --capture .gamedump/Hall/evidence/run-001/capture.json --frames .gamedump/Hall/evidence/run-001/frames.csv --logic .gamedump/Hall/evidence/run-001/logic.csv --thermal .gamedump/Hall/evidence/run-001/thermal.csv --output .gamedump/Hall/evidence/run-001/bundle
```

Assembly first snapshots bounded regular files into private staging; calculation, retained files and hashes use those same bytes. Budgets: plan/capture 1 MiB each, frames 256 MiB, logic/thermal 128 MiB each. Links, changing input, missing/oversized input and invalid observations fail without publishing a partial final bundle. Originals remain. Never overwrite an existing evidence bundle; use a new run directory. After abnormal process death, remove a stale `.publish-lock` only after confirming no publisher remains.

冷热启动和首屏各需至少 **30 次独立样本**，不能用 20 次代替；背景哈希、释放封面和缩短锁范围只是已实现的优化，仍需实测启动、内存、温度、音画和持续帧率。报告保持 `pending_human_review`，合成正控制不会变成游戏证据。

## 8. Build and acceptance identity / 构建与验收身份

Finish the complete source/contracts/docs/regression batch before consolidated verification. Build native modules only from a recorded clean source, then verify packaged ELF/registry, notices, assets, application ID, code and certificate. Keep private candidates and game material ignored. The three-field Android READY marker has an explicit adapter in [local contracts](../engineering/contracts/README.md); it does not claim the eleven-field canonical marker was written by Android.

本批保留原 75 项交付账本与三份逐规则验收账本，不因主机测试通过提升真机验收。旧 2026-11-07 截图、GIF、录像只对应旧 APK。新的双游戏 G0、恢复故障、持续性能、实际部署及新包媒体，按用户安排另行执行；正式 Android APK 仍须受保护 CI 的精确工件通过这些门槛。
