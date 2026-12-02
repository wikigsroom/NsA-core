# Review records / 复查记录

[English report](../../post-release-review-v0.8.0-2026-12-02.md) · [中文报告](../../post-release-review-v0.8.0-2026-12-02.zh-CN.md) · [Machine index](index.json)

24 requirements / 96 rules are source-deep; 66 / 264 are inventory-only. First-pass verdicts are not final issue classifications or physical acceptance. / 24项96条深入核对；其余66项264条只做总览。一审判定不是最终问题分类或实机验收。

| Requirement / 需求 | First-pass rules / 一审规则 | Candidates / 候选 |
|---|---|---:|
| [APP-03](requirements/APP-03.md) · [JSON](requirements/APP-03.json) | implemented, implemented, partial, partial | 2 |
| [APP-04](requirements/APP-04.md) · [JSON](requirements/APP-04.json) | partial, implemented, implemented, partial | 2 |
| [APP-06](requirements/APP-06.md) · [JSON](requirements/APP-06.json) | implemented, implemented, implemented, partial | 1 |
| [APP-08](requirements/APP-08.md) · [JSON](requirements/APP-08.json) | implemented, implemented, implemented, implemented | 0 |
| [CAT-02](requirements/CAT-02.md) · [JSON](requirements/CAT-02.json) | partial, implemented, partial, partial | 4 |
| [CAT-07](requirements/CAT-07.md) · [JSON](requirements/CAT-07.json) | implemented, partial, partial, partial | 2 |
| [DL-08](requirements/DL-08.md) · [JSON](requirements/DL-08.json) | implemented, partial, partial, implemented | 2 |
| [DL-11](requirements/DL-11.md) · [JSON](requirements/DL-11.json) | implemented, implemented, partial, implemented | 1 |
| [PKG-05](requirements/PKG-05.md) · [JSON](requirements/PKG-05.json) | partial, implemented, implemented, implemented | 1 |
| [PKG-09](requirements/PKG-09.md) · [JSON](requirements/PKG-09.json) | implemented, partial, partial, partial | 3 |
| [RUN-03](requirements/RUN-03.md) · [JSON](requirements/RUN-03.json) | partial, partial, partial, implemented | 3 |
| [RUN-04](requirements/RUN-04.md) · [JSON](requirements/RUN-04.json) | partial, partial, partial, partial | 5 |
| [RUN-09](requirements/RUN-09.md) · [JSON](requirements/RUN-09.json) | implemented, implemented, implemented, implemented | 1 |
| [SAVE-03](requirements/SAVE-03.md) · [JSON](requirements/SAVE-03.json) | partial, partial, implemented, partial | 3 |
| [SAVE-05](requirements/SAVE-05.md) · [JSON](requirements/SAVE-05.json) | implemented, partial, partial, implemented | 2 |
| [SAVE-06](requirements/SAVE-06.md) · [JSON](requirements/SAVE-06.json) | partial, partial, implemented, partial | 3 |
| [UPD-02](requirements/UPD-02.md) · [JSON](requirements/UPD-02.json) | implemented, implemented, implemented, partial | 1 |
| [UPD-05](requirements/UPD-05.md) · [JSON](requirements/UPD-05.json) | implemented, implemented, implemented, implemented | 0 |
| [UPD-06](requirements/UPD-06.md) · [JSON](requirements/UPD-06.json) | partial, implemented, implemented, partial | 1 |
| [OPS-01](requirements/OPS-01.md) · [JSON](requirements/OPS-01.json) | implemented, contradicted, partial, implemented | 2 |
| [OPS-09](requirements/OPS-09.md) · [JSON](requirements/OPS-09.json) | partial, implemented, implemented, partial | 2 |
| [NFR-03](requirements/NFR-03.md) · [JSON](requirements/NFR-03.json) | undecidable, partial, implemented, undecidable | 1 |
| [NFR-06](requirements/NFR-06.md) · [JSON](requirements/NFR-06.json) | partial, implemented, implemented, implemented | 2 |
| [NFR-07](requirements/NFR-07.md) · [JSON](requirements/NFR-07.json) | implemented, partial, implemented, partial | 2 |

## Independent challenges / 独立反证

- [A-code.json](refutations/A-code.md) · [JSON](refutations/A-code.json) · code

- [A-spec.json](refutations/A-spec.md) · [JSON](refutations/A-spec.json) · specification

- [B-code.json](refutations/B-code.md) · [JSON](refutations/B-code.json) · code

- [B-spec.json](refutations/B-spec.md) · [JSON](refutations/B-spec.json) · specification

- [C-code.json](refutations/C-code.md) · [JSON](refutations/C-code.json) · code

- [C-spec.json](refutations/C-spec.md) · [JSON](refutations/C-spec.json) · specification

- [D-code.json](refutations/D-code.md) · [JSON](refutations/D-code.json) · code

- [D-spec.json](refutations/D-spec.md) · [JSON](refutations/D-spec.json) · specification

- [EI-code.json](refutations/EI-code.md) · [JSON](refutations/EI-code.json) · code

- [EI-spec.json](refutations/EI-spec.md) · [JSON](refutations/EI-spec.json) · specification

- [FG-code.json](refutations/FG-code.md) · [JSON](refutations/FG-code.json) · code

- [FG-spec.json](refutations/FG-spec.md) · [JSON](refutations/FG-spec.json) · specification

- [H-code.json](refutations/H-code.md) · [JSON](refutations/H-code.json) · code

- [H-spec.json](refutations/H-spec.md) · [JSON](refutations/H-spec.json) · specification

- [J-code.json](refutations/J-code.md) · [JSON](refutations/J-code.json) · code

- [J-spec.json](refutations/J-spec.md) · [JSON](refutations/J-spec.json) · specification

## Scope and read-only samples / 范围与只读样例

[Scope](scope.json) · [90-requirement inventory](inventory.json) · [Module overview](overview.json) · [Protected-file snapshot](protected-files.json) · [Historical lint context](lint-context.json) · [Harness/citation corrections](review-process-notes.json)

[Read-only probe source](probes/readonly_probes.py) · [Actual result](probes/readonly-probes-result.json). The script finds the repository by tracked anchors; use an isolated copy to avoid replacing this immutable result. It imports production projection/contracts but never constructs an engine/signer or invokes a handler. / 脚本按仓库锚点定位；复验请复制到隔离位置，保留本结果。只调用投影和路由匹配，不创建引擎/签名器或调用端点。

Historical code citations carry an explicit `revision`; otherwise references use the frozen review source. Markdown source links were made portable and first-pass scope notices added; `index.json` records original/exported hashes. JSON findings are unchanged. / 历史源码引用明确带revision，其余以固定审查源码为准。Markdown仅增加一审范围说明并转换可移植源码链接，原始/导出哈希记录在index；JSON结论不变。

For reproduction, first check out the frozen source revision `e0de62874c0b531a95901fbffb4ae9bc220d6264` with its locked service dependencies, then copy the probe into an isolated task directory inside that checkout. Its source_revision field declares the recorded context; it does not automatically verify a future checkout. / 复验须先检出固定审查提交并使用其锁定服务依赖，再把脚本复制到该检出内的隔离任务目录。source_revision是留存上下文声明，不会自动校验未来检出。

Terminal newlines were normalized during final whitespace checks; findings and JSON values are unchanged, and exported Markdown hashes were refreshed. / 最终格式检查统一了文末换行，结论与JSON值不变，已刷新导出Markdown哈希。
