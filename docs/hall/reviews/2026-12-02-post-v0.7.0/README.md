# v0.7.0 review evidence / 复查证据

[中文结论](../../post-release-review-v0.7.0-2026-12-02.zh-CN.md) · [English conclusions](../../post-release-review-v0.7.0-2026-12-02.md) · [Machine record / 机器记录](../../verification/post-release-review-v0.7.0-2026-12-02.json)

Reviewed source: `138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`. Published v0.7.0 source: `2cd581af9156dd66da65caad1b9d604884c65725`; application code is unchanged between these revisions. These records describe source controls, bounded synthetic observations and independent challenges. They do not accept the Android candidate, production deployment or gameplay.

核对范围为 13 项需求／52 条规则，其余 77 项／308 条没有在当前快照完成同等深度复查。逐项文件是**首遍分析**，其候选、严重性及解释可能被独立反证收窄；最终分类以中英汇总和机器记录为准。历史验证和媒体保留各自真实身份。

## Requirement records / 逐项记录

| Requirement | First-pass record | Structured evidence |
|---|---|---|
| APP-06 | [界面、布局与方向](requirements/APP-06.md) | [JSON](requirements/APP-06.json) |
| CAT-01 | [目录与可见性](requirements/CAT-01.md) | [JSON](requirements/CAT-01.json) |
| CAT-05 | [本机支持状态与证据范围](requirements/CAT-05.md) | [JSON](requirements/CAT-05.json) |
| NFR-01 | [启动、交互与资源](requirements/NFR-01.md) | [JSON](requirements/NFR-01.json) |
| NFR-05 | [性能证据工具](requirements/NFR-05.md) | [JSON](requirements/NFR-05.json) |
| NFR-06 | [信任、传输与诊断边界](requirements/NFR-06.md) | [JSON](requirements/NFR-06.json) |
| NFR-10 | [日志、诊断与保留](requirements/NFR-10.md) | [JSON](requirements/NFR-10.json) |
| OPS-08 | [统计、探针与告警](requirements/OPS-08.md) | [JSON](requirements/OPS-08.json) |
| OPS-10 | [审计、签名、来源与许可](requirements/OPS-10.md) | [JSON](requirements/OPS-10.json) |
| PKG-06 | [安装提交与恢复](requirements/PKG-06.md) | [JSON](requirements/PKG-06.json) |
| SAVE-05 | [升级、回退与备份](requirements/SAVE-05.md) | [JSON](requirements/SAVE-05.json) |
| UPD-03 | [可用旧版与回退](requirements/UPD-03.md) | [JSON](requirements/UPD-03.json) |
| UPD-05 | [App 更新与系统结果](requirements/UPD-05.md) | [JSON](requirements/UPD-05.json) |

## Independent challenges / 独立反证

| Batch | Code | Specification | Candidate scope |
|---|---|---|---|
| A | [Report](refutations/A-code.md) · [JSON](refutations/A-code.json) | [Report](refutations/A-spec.md) · [JSON](refutations/A-spec.json) | Publication approval consistency, rollback direction, update preview and historical result |
| B | [Report](refutations/B-code.md) · [JSON](refutations/B-code.json) | [Report](refutations/B-spec.md) · [JSON](refutations/B-spec.json) | Operations metrics, save recovery and installation/log diagnostics |
| C | [Report](refutations/C-code.md) · [JSON](refutations/C-code.json) | [Report](refutations/C-spec.md) · [JSON](refutations/C-spec.json) | Compatibility, performance/resource boundaries, evidence assembly, field label and audit revisions |

The finding author did not perform either independent challenge. A challenge may retain the source fact while lowering severity, limiting prerequisites or classifying it as an optimization/document question. An unexecuted device scenario is never promoted to a measured failure.

## Bounded probes / 小型隔离探针

| Observation | Retained result | Limits |
|---|---|---|
| Rollback selector | [Result](probes/upd03/result.json) · [Kotlin harness](probes/upd03/Probe.kt) | Unchanged production selector compiled with Android/Room/validator stubs; no end-to-end save, policy or durability certification |
| Compatibility branches | [Result](probes/cat05-probe-result.json) · [Harness](probes/cat05_probe.py) | Synthetic in-process HTTP/SQLite fixtures; no actual gameplay or deployed access |
| Observation deduplication | [Result](probes/ops08_dedup_probe.json) · [Harness](probes/ops08_dedup_probe.py) | Actual service accept function with in-memory SQLite; Android regeneration path is source-derived |
| Performance input snapshot | [Result](probes/nfr05-input-snapshot-race-verified/result.json) · [Harness](probes/nfr05-input-snapshot-race.py) | Synthetic CSV writer; both reports remain pending human review; no real FPS or playable admission |

Three copied Python harnesses only adapt their repository-root locator for this deeper directory. They were executed at the ignored original paths; relocation is not represented as another execution. Kotlin source and stubs are retained without the compiled JAR or synthetic file state. [Coil bytecode excerpt](probes/nfr01-coil/bytecode.txt) is a read-only dependency countercheck, not device memory evidence.

## Preservation and exclusions / 保留与排除

[Scope and specification hashes](inputs/scope.json), [426 protected application-file hashes](inputs/protected-application-files.json) and [four acceptance-ledger hashes](inputs/acceptance-guard.json) identify the original inputs. The three requirement-ledger item counts in the initial guard used the wrong top-level extraction; the corrected nested-rule counts are in the final machine record. Their original hashes are unchanged.

No database, object fixture, generated test signing key, token, game, player save, APK, toolchain, binary probe or unexecuted approval-control draft is included. No browser, USB, Docker, WSL, emulator or VM was used. Device/deployment acceptance remains explicitly user-deferred.
