# NFR-10 — Bounded logs, diagnostics and stage observations

Source: `98f2921d03681ce39f196d0c61ed43a18104cd3e`; 2026-12-03; `all4rules`. **Verdict: partial.** One P2 source finding. Product priority P0, AC-N06/CON-16 and `not_accepted` remain unchanged. Applicable AGENTS/CLAUDE and the assigned review guidance were read. No tests, builds, devices, browser, deployment or private materials were used. Only these two review files were written.

> 有下载、准备、启动、运行和返回大厅各阶段的日志与指标；记录错误码和精确版本组合。设备本地日志默认滚动上限 50 MiB / 7 天，诊断服务默认保留 30 天；数据地区与最终保留由 DEC-09 冻结，实际删除需有记录。
>
> — `docs/product/产品需求细则.md:L1475`; four rules `L1481-L1484`; machine source `docs/product/data/requirements.json:L3537-L3555`.

Client references below resolve under `android/app/src/main/java/org/nsa/hall/`; service references under `services/`.

## Four-rule assessment

**NFR-10.01 — partial, high confidence.** “关键日志带 request/task/install/session 与精确版本信息，错误码稳定且可分阶段统计。” Transfer records retain task/release, request/error/phase and manifest/runtime fingerprints (`transfer/DiagnosticFields.kt:L8-L27`; `data/Database.kt:L12-L22,L49-L50`). Installation journals reuse the transfer identity with game/release/manifest (`transfer/Installation.kt:L194-L200`); this is correlation by an existing identity, not an absent install subsystem. Launch preparation freezes manifest, library, core, profile and module identities (`runtime/SessionController.kt:L234-L243`). Session history keeps named phases, elapsed times and known error codes while preserving the originating App version across recovery (`runtime/SessionDiagnostics.kt:L20-L66`). However, the observation bridge discards available failure codes: F1 below. Transfer hash/storage classification candidates belong to OPS-08 and are not duplicated here.

**NFR-10.02 — implemented in source, medium confidence.** “默认本地滚动上限 50MiB/7天，上传诊断30天；到期清理可配置并审计，不能永久无限增长。” Before launch, old native logs must fit 8 MiB; the active writer retains four 10 MiB files, leaving 2 MiB for structured histories (`runtime/SessionController.kt:L219-L221`; `nxnative/dm/android/hall_adapter.c:L31-L78`). Histories are at most 16 KiB each, capped at 100 with active-session protection (`runtime/SessionDiagnostics.kt:L75-L77`; `data/Database.kt:L71-L72`). Startup, completion and idle maintenance collect logs; seven-day/byte pruning produces bounded receipts including actual deleted/residual/failed counts (`data/HallRepository.kt:L158-L161,L514-L528`; `transfer/SessionLogRetention.kt:L13-L32`; `transfer/MaintenanceWorker.kt:L21-L29`). Maintenance avoids the live writer. Android scheduling delay alone is not a defect; ADR 0005:L15 explicitly recognizes maintenance opportunities.

Uploaded diagnostics default to 30 days, configurable within 1–365 (`catalog/config.py:L99-L101`). The worker deletes objects before recording `expired`, revision and completion time, retries failures independently, and records bounded attempt health/history (`worker/main.py:L184-L225,L236-L254`; `catalog/db.py:L99-L105`; `catalog/maintenance_health.py:L14-L35`). Pending uploads use their 900-second deadline; retries of completed uploads preserve the original retention deadline (`catalog/app.py:L351-L367`).

**NFR-10.03 — implemented, high confidence.** “诊断包默认≤10MiB，剔除敏感路径、签名查询、凭证、存档和原始程序。” Feedback starts unchecked and requires preview/confirmation. The archive contains only filtered JSON, bounded to 1 MiB before compression; its digest is rechecked before upload and its temporary file is deleted after upload failure/success (`ui/HallApp.kt:L807,L852-L895`). Transfer/session allowlists omit paths, nonce, URLs and exception text. Service completion checks owner, declared/read-back size/hash and a strict report schema; ZIPs allow one unencrypted bounded `diagnostic.json` (`catalog/app.py:L351-L367`; `catalog/diagnostics.py:L9-L23`; `docs/engineering/contracts/operations-extension.schema.json:L37-L59,L222-L228`). Native raw logs are not attached.

**NFR-10.04 — undecidable for deployment; policy recording implemented.** “日志策略及服务数据地区在部署前按 DEC-09 确定，运营默认值修改经变更记录。” Defaults explicitly leave the data region unresolved (`docs/product/data/defaults.json:L68-L73`); DEC-09 is due before deployment (`docs/product/游戏大厅二次开发需求说明书.md:L398`). Worker policy audits preserve previous/new retention values (`worker/main.py:L173-L183`). These controls do not prove operator approval or deployed region. No deployment defect is inferred from deferred external decisions.

## NFR-10-F1 · P2 · implementation_gap

**Runtime failure observations lose the stable error code retained locally.** Location: `runtime/SessionDiagnostics.kt:L79-L89`; rule `.01`.

Trigger: enable usage statistics, then lose the game process while its runtime lease is released. `SessionController.kt:L154-L158,L369-L370` records `crashed`; the trace receives `RUNTIME_CRASHED` at `SessionDiagnostics.kt:L61`. The subsequent `UsageObservations.record` call passes only category/outcome. Its optional code defaults empty, so the outgoing event has no code (`data/UsageObservations.kt:L49-L64`); the server stores that event without reconstructing the missing reason (`catalog/metrics.py:L81-L85`). Accepted fatal events have the same omission even when their code is available.

Impact: consented phase statistics retain failure counts but cannot classify these failures by their stable code. Existing protection: the local trace and an explicitly attached diagnostic retain the code; gameplay and saves are not changed. Recommendation: forward the whitelisted trace/event code through this bridge, including synthesized crash/launch codes, without exporting exception text or private context. Proposed test, not run: record a crash and a known-code fatal event with consent on/off; assert matching code in trace and permitted outbox event, deduplication, and no event after withdrawal.

## Searches and open questions

Targeted searches covered `SessionLogRetention|trimSessionLogs|retention_until|retention_policy_changed`, diagnostic producers/allowlists/schema, and `usageMetrics|error_code|recordSessionDiagnostic`. Caller/callee paths above were read; existing tests were inspected only. Consent is separately off by default; queues cap at 128/256 KiB, dedup at 4096/seven days, server raw rows at 100000/seven days (`UsageObservations.kt:L27-L33,L67-L104`; `catalog/metrics.py:L42-L85,L110-L112`).

Actual DEC-09 approval, object-store lifecycle/version deletion, deployed log policy and device maintenance timing remain unverified. No all-user rate, precise cleanup deadline or deployment acceptance is claimed. Independent refutation of F1 remains with the parent review.
