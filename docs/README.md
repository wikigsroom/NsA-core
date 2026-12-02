# NsA documentation

Published source/desktop companion **[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)**, tag `858c7aa`: all required Windows/macOS/Linux release checks and the Android source workflow succeeded. Four public assets were independently downloaded and verified, including exact hashes/CRC/VERSION/dependencies/SBOM and **752 tagged documents/media per archive**. [Readback](hall/verification/release-v0.10.0.json) · [18-item completion](hall/completion-v0.10.0-2026-12-03.md). Android 0.7.0/code 7 candidates remain private at source `912ae84`; phone/deployment acceptance remains user-deferred.

Current implementation batch: **all 18 OPT-92–109 source follow-ups**, Android **0.7.0/code 7**, HTTP extensions **1.6.0**. [Implementation](hall/completion-v0.10.0-2026-12-03.md) · [Bilingual player/migration guide](hall/operations-v0.10.0-2026-12-03.md) · [Actual checks and candidate identities](hall/verification/completion-v0.10.0-2026-12-03.json). Host checks passed: **202 service, 68 JVM, 149 core cases (five local POSIX skips assigned to required Linux CI), eight contract groups and nine native syntax entries**; lint zero errors/29 warnings, instrumentation compiled only. Both private Android 0.7.0/code 7 candidates were freshly compiled and fully verified at `912ae84`, including actual optional ELF exports; all 145 legacy native sources were recompiled. Source/tool publication uses the required Windows/macOS/Linux release workflow and uploaded-byte readback. Device acceptance and deployment remain user-deferred. Prior release/test/media paragraphs below retain their historical scope.

Previous formal source/desktop companion **v0.9.1** is published with four independently verified assets and 668 exact tagged docs/media per archive. [Release](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1) · [Read-back / 回验](hall/verification/release-v0.9.1.json) · [RLS migration / 权限迁移](hall/operations-v0.9.1-2026-12-03.md). Android 0.6.0/code 6 candidates retain source 89ea2af; phone/deployment acceptance remains deferred.

Latest systematic review: [中文](hall/post-release-review-v0.9.1-2026-12-03.zh-CN.md) · [English](hall/post-release-review-v0.9.1-2026-12-03.md) · [Records](hall/reviews/2026-12-03-post-v0.9.1/README.md).

Previous batch implemented all 35 OPT-57–91 follow-ups: Android 0.6.0/code 6, projection 4, HTTP extensions 1.5.0, Room 4 and ABI 1. [Implementation / 实施对照](hall/completion-v0.9.0-2026-12-02.md) · [Operations / 中英操作](hall/operations-v0.9.0-2026-12-02.md) · [Verification / 实际记录](hall/verification/completion-v0.9.0-2026-12-02.json). Phone/deployment acceptance remains user-deferred; older release and media identities below remain historical.

Previous source: [all 25 OPT-32–56 follow-ups](hall/completion-v0.8.0-2026-12-02.md), [bilingual operations](hall/operations-v0.8.0-2026-12-02.md), [0.8.0 notes](releases/v0.8.0.md) and [exact execution record](hall/verification/completion-v0.8.0-2026-12-02.json). Android 0.5.0 / code 5; older rounds below retain their own identities. Phone/deployment acceptance remains deferred.

Previous implementation: [OPT-14–31 completion batch](hall/completion-round-2026-12-02.md), [bilingual operations/capture guide](hall/completion-operations-2026-12-02.md), [0.7.0 notes](releases/v0.7.0.md). Device/deployment acceptance remains deferred.

Historical implementation and execution: the [OPT-01–13 batch](hall/optimization-round-2026-12-02.md) and [12-01 execution record](hall/development-round-2026-12-01.md) retain their identities. Actual acceptance status is in the [delivery ledger](hall/delivery-ledger.md).

Previous review: [system review after v0.7.0](hall/post-release-review-v0.7.0-2026-12-02.md), covering 13 requirements / 52 rules, independent challenges and follow-ups continuing at OPT-32. The remaining 77 requirements / 308 rules have not received the same-depth review at that snapshot. The [previous review](hall/post-release-review-2026-12-02.md) and [original optimization review](hall/optimization-review-2026-12-02.md) retain their older scopes; the current candidate remains unaccepted.

[简体中文](README.zh-CN.md) · [Project home](../README.md) · [Release notes](releases/v0.8.0.md)

This documentation describes the unified Android game hall and its native content-production pipeline. Player behavior, development setup, deployment, design and actual verification have separate entry points.

| Reader | Read first | Continue with |
|---|---|---|
| Player or reviewer | [Player guide](hall/README.md) | [Screenshots and gameplay](media/README.md), [known limits](hall/implementation-status.md) |
| Android/native developer | [Development](development.md) | [Runtime constraints](engineering/03-runtime-integration.md), [architecture](engineering/01-architecture.md) |
| Service developer | [Development](development.md) | [API contracts](engineering/contracts/README.md), [service architecture](engineering/06-services-api.md) |
| Operator/release maintainer | [Deployment](deployment.md) | [v0.8.0 notes](releases/v0.8.0.md), [release process](releases/README.md) |
| Product/design | [Product baseline](product/README.md) | [Detailed requirements](product/产品需求细则.md), [finalized design](design/obsidian-portrait/README.md) |
| Tester | [Device procedure](hall/device-validation.md) | [Requirement map](hall/requirement-coverage.md), [current host verification](hall/verification/development-2026-12-01.json), [historical device results](hall/session-recovery-round-2026-11-07.md) |
| Standalone port author | [Desktop installation](../packaging/INSTALL.md) | [Original engine architecture](ARCHITECTURE.md), [porter development](DEVELOPMENT_GUIDE.md) |

English and Chinese operating guides describe the same implementation. Normative product/design/engineering documents are currently primarily Chinese. Dates and human-facing execution records use Asia/Taipei; JSON timestamps explicitly marked UTC remain UTC.

The source tree is authoritative for implementation. Specifications define required behavior; execution records identify what was actually tested. A design screenshot, source map, first game frame or software release does not establish complete gameplay acceptance.

## Document families

- `hall/`: player behavior, measured storage, acceptance procedure and immutable historical execution records.
- `development*.md`: reproducible native Windows setup, actual commands, source layout and extension rules.
- `deployment*.md`: production providers, configuration, content/signing pipeline and operational duties.
- `media/`: reviewed real-device and staff-site captures, with per-file provenance.
- `releases/`: bilingual version notes and automated publication procedure.
- `product/`: stable requirement identities, detailed rules, acceptance cases and offline handbook.
- `engineering/`: implementation constraints, schemas, OpenAPI, state machines and ADRs.
- `design/obsidian-portrait/`: accepted dark portrait design and prototype, clearly identified as design material.

[English project README](../README.md) · [中文项目说明](../README.zh-CN.md)


[v0.8.0 formal publication / 正式发行](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0) · [Independent public read-back / 独立公开回验](hall/verification/release-v0.8.0.json). All platform workflows passed; actual Android phone/deployment gates remain deferred.
