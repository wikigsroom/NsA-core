# Review evidence / 复查证据

[中文报告](../../post-release-review-v0.9.1-2026-12-03.zh-CN.md) · [English report](../../post-release-review-v0.9.1-2026-12-03.md) · [Inventory](inventory.json) · [Scope](scope.json) · [Inputs](inputs.json) · [Baseline](baseline.json)

Source: `98f2921d03681ce39f196d0c61ed43a18104cd3e`. 18 selected requirements / 72 rules, each in its own context. Remaining 72 / 288 inventory-only. These records preserve original author verdicts; final priorities, narrowed claims and consolidation are in the reports and machine record. No acceptance is promoted.

| Requirement | Original source verdict | Registered candidates | Final retained candidates |
|---|---|---|---|
| [APP-05](requirements/APP-05.md) | partial | APP-05-F1 | APP-05-F1 |
| [APP-07](requirements/APP-07.md) | partial | APP-07-F1, APP-07-F2, APP-07-F3 | APP-07-F1, APP-07-F2, APP-07-F3 |
| [CAT-05](requirements/CAT-05.md) | partial | CAT-05-F1 | CAT-05-F1 |
| [CAT-08](requirements/CAT-08.md) | partial | CAT-08-F1 | CAT-08-F1 |
| [DL-06](requirements/DL-06.md) | implemented | none | none |
| [DL-15](requirements/DL-15.md) | partial | DL-15-F1 | DL-15-F1 |
| [PKG-06](requirements/PKG-06.md) | implemented | none | none |
| [PKG-08](requirements/PKG-08.md) | partial | PKG-08-F1, PKG-08-F2 | PKG-08-F1, PKG-08-F2 |
| [RUN-05](requirements/RUN-05.md) | partial | RUN-05-F1, RUN-05-F2 | RUN-05-F1, RUN-05-F2 |
| [RUN-06](requirements/RUN-06.md) | partial | RUN-06-F1, RUN-06-F2 | RUN-06-F1, RUN-06-F2 |
| [SAVE-04](requirements/SAVE-04.md) | implemented | none | none |
| [SAVE-07](requirements/SAVE-07.md) | partial | none | none |
| [UPD-03](requirements/UPD-03.md) | partial | UPD-03-F1 | UPD-03-F1 |
| [UPD-04](requirements/UPD-04.md) | implemented | none | none |
| [OPS-04](requirements/OPS-04.md) | partial | OPS-04-F1 | OPS-04-F1 |
| [OPS-08](requirements/OPS-08.md) | partial | OPS-08-F1, OPS-08-F2 | OPS-08-F1, OPS-08-F2 |
| [NFR-01](requirements/NFR-01.md) | partial | NFR-01-F1, NFR-01-F2 | NFR-01-F2 |
| [NFR-10](requirements/NFR-10.md) | partial | NFR-10-F1 | none |

## Independent challenges / 独立反证

Each candidate has code and specification review by authors who did not produce it. Structural checks do not establish semantic correctness.

- [A input](challenges/input-A.json) · [Code](challenges/A-code.json) · [Specification](challenges/A-spec.json)
- [B input](challenges/input-B.json) · [Code](challenges/B-code.json) · [Specification](challenges/B-spec.json)
- [C input](challenges/input-C.json) · [Code](challenges/C-code.json) · [Specification](challenges/C-spec.json)

## Adjudication / 结论

- Registered candidates: 23. Consolidated future work: 18.
- README current-validation/release navigation resolved during this review; historical device evidence preserved.
- Program follow-ups remain unimplemented. Physical and deployment acceptance remain user-deferred.
- [Machine record](../../verification/post-release-review-v0.9.1-2026-12-03.json) · [Record checks](../../verification/post-release-review-v0.9.1-2026-12-03-record-checks.json) · [Contract checks](../../verification/post-release-review-v0.9.1-2026-12-03-checks.json).
