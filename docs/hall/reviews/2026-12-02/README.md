# 2026-12-02 review evidence / 复查证据

[中文汇总与最终分类](../../optimization-review-2026-12-02.zh-CN.md) · [English summary](../../optimization-review-2026-12-02.md) · [Machine inventory](../../verification/optimization-review-2026-12-02.json)

Reviewed source: `95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`. Five requirements / twenty rules were reviewed individually, followed by independent challenges. Public distribution applicability was examined separately. The remaining 85 requirements were not individually audited. Neither a source verdict nor a host probe accepts a new Android APK, device or deployment.

审查原稿保留作者的初判，反证记录保留推翻、限定与降级过程。**最终裁决在汇总报告中**：安装失败 staging 的延迟清理降为优化；长哈希缺少中途检查降为性能/验收问题；首次目录耐断电、条件设备存档根及生产容量保留为未验证风险。不能把原稿条目数简单相加作为已确认缺陷数量。

| Requirement / concern | Initial analysis | Independent challenge | Consolidated use |
|---|---|---|---|
| PKG-04 · package installation | [Review](PKG-04.md) | [Challenge](PKG-04-refutation.md) | Publication/client validation parity; failed staging timing is an optimization |
| SAVE-04 · save exchange | [Review](SAVE-04.md) | [Challenge](SAVE-04-refutation.md) | Pre-journal orphan staging; no observed save loss |
| NFR-02 · large packages | [Review](NFR-02.md) | [Challenge](NFR-02-refutation.md) | Chunk read bound, bounded DOM difference, measured-performance work |
| NFR-09 · reproducibility/governance | [Review](NFR-09.md) | [Challenge](NFR-09-refutation.md) | Desktop dependency/CI gaps and conditional legacy publishing risk |
| NFR-10 · diagnostics/retention | [Review](NFR-10.md) | [Challenge](NFR-10-refutation.md) | Error association and retention-failure visibility; successful expired state retained |
| Public APK / whole-ledger applicability | Root review in the summaries | [Independent scope analysis](GATE-scope.md) | Current 2048-only public build cannot truthfully satisfy same-APK two-game/BotW requirements |

## Bounded host probes

[Script](package_probes.py) · [Observed result](package-probes.json)

Run from the native Windows repository root using the existing service environment:

```powershell
$env:TEMP = Join-Path $PWD 'tools/hall/tmp'
$env:TMP = $env:TEMP
$env:PYTHONUTF8 = '1'
services/.venv/Scripts/python.exe -X utf8 docs/hall/reviews/2026-12-02/package_probes.py --report output/review-20261202/package-probes-rerun.json
```

The script builds six synthetic cases in an automatically removed task-local temporary directory: a valid baseline; an ISO-control path; a parent-file collision; separate incorrect index count and expanded-size summaries; and a valid approximately 9 MiB ZIP described as one chunk despite the 8 MiB constant. It calls the actual `catalog.packages.verify_archive` function. A wrapped file reader records requested read sizes without altering those reads.

All six calls returned archive verification success. The five abnormal variants expose missing server semantics; the single-chunk request was 9,437,298 bytes. This is a bounded observation, **not** a multi-GiB memory-allocation experiment, real worker publication, Android execution or production attack test. The source and caller review establish how the verifier is reached through authorized publication workflows.

本轮只运行上述有界样例及文档检查。没有重跑应用完整测试、构建 APK、读取私人游戏或存档、访问手机/USB、建立部署、调用本地虚拟化或启动浏览器。既有大包/真机/公开发行记录保持其原身份；本轮不重签它们。
