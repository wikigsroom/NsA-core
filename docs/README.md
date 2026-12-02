# NsA documentation

[简体中文](README.zh-CN.md) · [Project home](../README.md) · [Current release](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0)

NsA delivers a portrait Android game hall, prepared content and isolated native gameplay. Use this index for the current implementation; past releases/reviews retain their original evidence and version scope in the history below.

## Current implementation and evidence

| Topic | Authoritative entry |
| --- | --- |
| Source/desktop release v0.10.0, tag `858c7aa` | [Bilingual release notes](releases/v0.10.0.md) · [Four-asset public readback](hall/verification/release-v0.10.0.json) |
| All 18 OPT-92–109 source follow-ups | [Implementation map](hall/completion-v0.10.0-2026-12-03.md) · [Chinese detailed map](hall/completion-v0.10.0-2026-12-03.zh-CN.md) |
| Android 0.7.0/code 7 private candidates, source `912ae84` | [Exact candidates, host checks and successful CI](hall/verification/completion-v0.10.0-2026-12-03.json) |
| Player changes and operator migration | [Current bilingual operations manual](hall/operations-v0.10.0-2026-12-03.md) · [ADR 0017](engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md) |
| Product acceptance | [75-item ledger](hall/delivery-ledger.md) · [Requirement/code map](hall/requirement-coverage.md) · [Implementation evidence](hall/implementation-status.md) |
| Actual phone footage | [Screenshots/GIF/MP4 and per-file provenance](media/README.md), historical 2026-11-07 identities |
| Git and README consistency | [2026-12-03 documentation/synchronization audit](hall/verification/git-readme-sync-2026-12-03.json) |

Recorded host results: **202 service, 68 JVM, 149 core cases** (five local POSIX skips executed by required Linux CI), eight contract groups, nine native syntax entries; lint zero errors/29 warnings. Instrumentation is compiled only. Both private candidates were freshly built/verified; all 145 legacy native sources were recompiled. Source/release publication and public readback succeeded. Device/G0/performance/new-media and actual production deployment remain user-deferred; implementation records do not promote the acceptance ledgers.

## Read by role

| Reader | Start here | Continue with |
| --- | --- | --- |
| Player / reviewer | [Player guide](hall/README.md) | [Media](media/README.md), [known limits/evidence](hall/implementation-status.md), [storage](hall/storage.md) |
| Android / native developer | [Development](development.md) | [Client](engineering/02-android-client.md), [runtime ABI/IPC](engineering/03-runtime-integration.md), [transfer/install/save](engineering/04-transfer-install-save.md) |
| Service developer | [Development](development.md) | [Service architecture](engineering/06-services-api.md), [executable contracts](engineering/contracts/README.md), [current migration](hall/operations-v0.10.0-2026-12-03.md) |
| Operator / release maintainer | [Deployment](deployment.md) | [Release procedure/history](releases/README.md), [v0.10.0 notes](releases/v0.10.0.md), [signer read-policy migration](hall/operations-v0.9.1-2026-12-03.md) |
| Product / design | [Product baseline](product/README.md) | [90 requirements / 360 rules](product/产品需求细则.md), [interaction acceptance](product/页面与交互验收规格.md), [finalized Obsidian design](design/obsidian-portrait/README.md) |
| Tester | [Physical-device procedure](hall/device-validation.md) | [Current host/candidate record](hall/verification/completion-v0.10.0-2026-12-03.json), [delivery ledger](hall/delivery-ledger.md), [historical phone results](hall/session-recovery-round-2026-11-07.md) |
| Standalone port author | [Desktop installation](../packaging/INSTALL.md) | [Original engine architecture](ARCHITECTURE.md), [porter development](DEVELOPMENT_GUIDE.md) |

The operating guides are available in English and Chinese. Normative product/design/engineering documents are primarily Chinese. Human-facing dates use Asia/Taipei; JSON timestamps explicitly marked UTC retain UTC. The App UI currently uses Simplified Chinese.

## Document families

| Location | Content |
| --- | --- |
| `hall/` | Player operations, implementation maps, storage, acceptance procedures and source-bound execution/review records |
| `development*.md` | Native Windows setup, build/content commands, checks and game integration |
| `deployment*.md` | Production providers, authorization, isolated signing, content delivery and operations |
| `media/` | Reviewed physical phone and separately identified staff-site captures; each artifact has provenance |
| `releases/` | Version notes, immutable public receipts and automated publication procedure |
| `product/` | Stable requirements, detailed rules, acceptance cases and generated offline handbooks |
| `engineering/` | Architecture, machine contracts, state/recovery rules and accepted ADRs |
| `design/obsidian-portrait/` | Selected dark portrait design, screens, components and prototype; design material is not runtime evidence |

## Historical versions and reviews

| Snapshot | Preserved record |
| --- | --- |
| v0.9.1 signer declaration read-policy fix | [Notes](releases/v0.9.1.md) · [Execution](hall/verification/completion-v0.9.1-2026-12-03.json) |
| v0.9.0 / Android 0.6.0, OPT-57–91 | [Implementation](hall/completion-v0.9.0-2026-12-02.md) · [Execution](hall/verification/completion-v0.9.0-2026-12-02.json) |
| v0.8.0 / Android 0.5.0, OPT-32–56 | [Implementation](hall/completion-v0.8.0-2026-12-02.md) · [Execution](hall/verification/completion-v0.8.0-2026-12-02.json) |
| Earlier releases | [Complete release index](releases/README.md) |
| Review underlying OPT-92–109 | [Post-v0.9.1 source review](hall/post-release-review-v0.9.1-2026-12-03.md); its 18 follow-ups are implemented in the current completion map |
| 2026-11-07 phone snapshots | [Recovery round](hall/session-recovery-round-2026-11-07.md) · [Media identities](media/README.md) |

The source defines implementation, specifications define requirements, and execution records define what was tested. A design, first frame or source/tool release does not establish sustained gameplay or production acceptance.
