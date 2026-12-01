# Post-v0.6.1 review evidence / 复查证据

[中文汇总与最终分类](../../post-release-review-2026-12-02.zh-CN.md) · [English consolidated report](../../post-release-review-2026-12-02.md) · [Machine record](../../verification/post-release-review-2026-12-02.json)

Reviewed application source: `5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`. Date: 2026-12-02, Asia/Taipei. Nine requirements / 36 rules received individual source-path review. The other 81 requirements / 324 rules were not individually audited at this snapshot. No phone, deployment, browser or virtualization was used. No application code, acceptance status, APK or release was changed.

原稿保留作者初判；独立代码／规范反证分别尝试推翻它。最终以汇总报告为准，不把原稿发现数相加成故障数。`implemented` 只说明源码保护可见；没有把当前候选、G0、实际可玩或生产验收标为通过。

## Individual analyses / 逐项分析

| Requirement | Source analysis | Machine evidence | Consolidated interpretation |
|---|---|---|---|
| APP-06 | [Analysis](APP-06.md) | [JSON](APP-06.json) | Orientation and minimum targets exist; constrained Welcome and wide-window tokens need work |
| CAT-01 | [Analysis](CAT-01.md) | [JSON](CAT-01.json) | Snapshot/cover guards exist; regions, direct manifests and visible card summaries differ |
| DL-06 | [Analysis](DL-06.md) | [JSON](DL-06.json) | All four source rules implemented; no new confirmed deviation found |
| PKG-06 | [Analysis](PKG-06.md) | [JSON](PKG-06.json) | Six-phase publication and old-copy preservation exist; health, discovery and fixtures require distinct treatment |
| RUN-08 | [Analysis](RUN-08.md) | [JSON](RUN-08.json) | New processes/context and per-game paths exist; internal Vulkan fallback can change the pinned combination |
| UPD-05 | [Analysis](UPD-05.md) | [JSON](UPD-05.json) | APK/system checks exist; cached trust policy and storage are conditional hardening/capacity work |
| OPS-08 | [Analysis](OPS-08.md) | [JSON](OPS-08.json) | Local diagnostics and bounded health exist; full outcome aggregation/dimensions/alerts remain disconnected |
| OPS-10 | [Analysis](OPS-10.md) | [JSON](OPS-10.json) | Business audit and tool-release protections exist; signer boundary, offline notices and audit response need work |
| NFR-05 | [Analysis](NFR-05.md) | [JSON](NFR-05.json) | Numeric thresholds exist; exact evidence applicability differs; measurement packaging is a workflow improvement |

## Independent challenges / 独立反证

Each group has a source challenger and a specification challenger who did not author its initial findings. They examine the candidate claims rather than pretending to repeat all 360 rules.

| Group | Candidates | Source challenge | Specification challenge |
|---|---|---|---|
| A | Health/rollback, journal rotation, recovery fixtures, internal driver fallback | [Code](refute-A-code.md) · [JSON](refute-A-code.json) | [Specification](refute-A-spec.md) · [JSON](refute-A-spec.json) |
| B | Regions, candidate manifests, card summaries, compatibility evidence, performance workflow, snapshot budgets | [Code](refute-B-code.md) · [JSON](refute-B-code.json) | [Specification](refute-B-spec.md) · [JSON](refute-B-spec.json) |
| C | Operations, App updates, constrained layouts, signing, notices and audit response | [Code](refute-C-code.md) · [JSON](refute-C-code.json) | [Specification](refute-C-spec.md) · [JSON](refute-C-spec.json) |

重要收窄包括：旧版永久保留满足保留安全条件，却不等于可用回退；previous 发现缺口没有证明半包激活或丢档；恢复夹具缺多个严格字段，不只是 manifest.release_id；人工性能附件可以合规，工具自动化不是必需解析录像；重复快照是容量建议，不是快照一致性规则失败；已知签名撤销后的待安装更新属于需明确的条件策略；当前布局没有新实机裁切结论。

## Bounded probes / 有界探针

| Probe | Script | Observed result | Limits |
|---|---|---|---|
| Catalogue | [Script](catalogue_probe.py) | [100 records / 10 requests](catalogue-synthetic-complete/result.json) | Synthetic published rows, sequential SQLite/TestClient; no real publication, location or load proof |
| Audit contract | [Script](audit_contract_probe.py) | [One nonempty HTTP response](audit-contract-synthetic/result.json) | Synthetic authentication/fact; normative response mismatch, not a production audit loss |

Run from the native Windows repository root using the existing service environment. Pick a new task-local output directory; scripts refuse to overwrite an existing directory.

```powershell
$env:PYTHONUTF8 = '1'
$reviewRevision = git rev-parse HEAD
services/.venv/Scripts/python.exe -X utf8 docs/hall/reviews/2026-12-02-post-v0.6.1/catalogue_probe.py --repository . --output output/hall/post-v0.6.1-review/catalogue-rerun --source-revision $reviewRevision
services/.venv/Scripts/python.exe -X utf8 docs/hall/reviews/2026-12-02-post-v0.6.1/audit_contract_probe.py --repository . --output output/hall/post-v0.6.1-review/audit-rerun --source-revision $reviewRevision
```

The probes explicitly isolate test-mode database/signing/authentication settings. Synthetic credentials/private test keys remain in ignored local output; only scripts and sanitized observations are tracked. The reported locale is not a verified location. No private game, user save or real credential is read.

第一次目录记录尝试在所有 HTTP 调用后，子进程读取 Git 元数据时因继承的 Git 配置环境失败，未产生最终报告。修正为外部显式传入源码身份后，独立输出目录的完整重跑成功；汇总只采用该次十请求结果。该记录工具问题不归因于程序或目录服务。

本轮没有重跑完整应用测试、构建新包或重新验证旧发行附件。文档／记录检查与当前探针单列，旧回归结果和媒体保留自身源码／APK 身份。详见[机器记录](../../verification/post-release-review-2026-12-02.json)。
