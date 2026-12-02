# NsA documentation

Current implementation: [OPT-14–31 completion batch](hall/completion-round-2026-12-02.md), [bilingual operations/capture guide](hall/completion-operations-2026-12-02.md), [0.7.0 notes](releases/v0.7.0.md). Device/deployment acceptance remains deferred.


[Current batch: two original games, bounded delivery/recovery, migrations, budgets and acceptance boundaries](hall/optimization-round-2026-12-02.md).

Current implementation: [2026-12-02 complete optimization batch](hall/optimization-round-2026-12-02.md), [delivery ledger](hall/delivery-ledger.md). The [12-01 execution record](hall/development-round-2026-12-01.md) retains its own identity. Device acceptance and actual deployment are explicitly deferred by the user.

Latest review: [system review after v0.6.1](hall/post-release-review-2026-12-02.md), covering nine requirements / 36 rules and OPT-14–31 with independent challenges. The [original optimization review](hall/optimization-review-2026-12-02.md) retains its older source scope; the current candidate remains unaccepted.

[简体中文](README.zh-CN.md) · [Project home](../README.md) · [Release notes](releases/v0.5.2.md)

This documentation describes the unified Android game hall and its native content-production pipeline. Player behavior, development setup, deployment, design and actual verification have separate entry points.

| Reader | Read first | Continue with |
|---|---|---|
| Player or reviewer | [Player guide](hall/README.md) | [Screenshots and gameplay](media/README.md), [known limits](hall/implementation-status.md) |
| Android/native developer | [Development](development.md) | [Runtime constraints](engineering/03-runtime-integration.md), [architecture](engineering/01-architecture.md) |
| Service developer | [Development](development.md) | [API contracts](engineering/contracts/README.md), [service architecture](engineering/06-services-api.md) |
| Operator/release maintainer | [Deployment](deployment.md) | [v0.5.2 notes](releases/v0.5.2.md), [release process](releases/README.md) |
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
