# v0.10.0 integrated completion · OPT-92–109

[简体中文 / Detailed 18-item map](completion-v0.10.0-2026-12-03.zh-CN.md) · [Bilingual operations](operations-v0.10.0-2026-12-03.md) · [ADR 0017](../engineering/decisions/0017-staged-uploads-and-paused-runtime-settings.md) · [Execution record](verification/completion-v0.10.0-2026-12-03.json)

This batch implements all **18** source follow-ups from the [v0.9.1 review](post-release-review-v0.9.1-2026-12-03.md). It targets source/desktop companion **v0.10.0** and Android **0.7.0/code 7**. The product remains one dark portrait App for discovering supported games, downloading authenticated content and running an isolated landscape game session. The public content scope remains the original MIT 2048 and Fifteen games; private BotW remains experimental and separately scoped.

| ID | Result | Main implementation / regression |
| --- | --- | --- |
| OPT-92 | Client S3 grants name staging; revision claim precedes final copy/readback/verification | `storage.py`, `app.py`; real HTTP/transaction + in-memory S3 regressions |
| OPT-93 | Generated pipeline records leave the immutable package; only recognized unsigned legacy cache migrates | `gfx_vk_exec.c`, reconciliation, `LegacyPipelineCache.kt`; real-file migration tests |
| OPT-94 | Selected-device detach, focus/pause and physical/touch source changes reset held input state | shared `front_android.c`; native build and existing input invariants; physical tests deferred |
| OPT-95 | Common pause opens portrait S17; acknowledged supported controls return to the same session | Activity/controller/authenticated IPC/optional ABI hooks; settings whitelist regression |
| OPT-96 | Task cards/version facts/notifications share phase and action rules | `Presentation.kt`, transfer scheduling/UI; actual projection tests |
| OPT-97 | Separate permission-aware completion/failure reminders survive scheduler teardown and recover recently | `TerminalNotices.kt`, runner/repository; host compilation; system delivery deferred |
| OPT-98 | Preview old-version bytes and lost rollback choices, revalidate references on confirm, record partial outcomes | `ContentHealth.kt`, owned cleanup/UI; existing file-boundary regressions; device scenarios deferred |
| OPT-99 | Encrypted endpoint/game/owner/revision drafts withstand late debounce/receipts and protected navigation | `FeedbackOutbox.kt`, form/navigation; production outbox transition tests |
| OPT-100 | Actual integrity/storage cause wins over outer transfer phase in optional observations | presentation/runner; cause-priority and existing commit-space regressions |
| OPT-101 | Accumulated search pages render lazily | `HallApp.kt`; compilation and existing catalogue regressions; scrolling/memory acceptance deferred |
| OPT-102 | Explicit tested input modes require passing subset evidence; declarations/legacy fields are distinct | domain/service/admin/detail; real evidence request/public-summary regressions |
| OPT-103 | Installed primary actions consistently choose block recovery/App update/repair/continue | shared projection and both entry points; decision tests |
| OPT-104 | Unsupported save schema offers update/reselection; a new picker ignores old callbacks | save format/exchange/UI; JVM and compile-only instrumentation |
| OPT-105 | Completed capability probes invalidate cached compatibility and refresh visible data | repository/ViewModel/UI; existing identity tests and compilation; physical probe deferred |
| OPT-106 | Empty/invalid evaluations fail closed; all-invisible requests return 404 without empty context | shared client validator/API; HTTP and JVM response regressions |
| OPT-107 | Performance controls require a declared real consumer | registry/generator/UI; declaration/normalization and candidate identity checks |
| OPT-108 | Actual native cache state/bytes have a separate bounded observation path | Vulkan/adapter/bootstrap/session/UI; parser tests/native compile; driver acceptance deferred |
| OPT-109 | Search cache provenance/count/time are visible | cached search presentation and existing cache tests |

All sources, contracts, regressions and documents precede consolidated verification under ADR 0001. The execution record contains actual results/commits/hashes rather than planned counts. No Docker/WSL/VM/emulator, ADB or actual deployment is used.

HTTP extensions are **1.6.0**, still **59 operations / 52 paths**. Room 4, projection 4, ABI 1, save/registry schema 1 remain. Tested modes and registry flags are optional; undeclared capabilities default false. Three optional ABI exports do not alter existing structs/commands. Pending old S3 production uploads require abort/re-upload, and old final-key grants must expire after quiescence before publication resumes. See the operations manual for provider permissions, lifecycle, final-byte revalidation and >5 GiB acceptance.

The user has deferred device acceptance and will provide a deployment destination later. Source/host checks do not accept G0, phone playability/performance, controller/audio, actual provider, PostgreSQL/OIDC/HTTPS or public deployment. The 75-item ledger retains **2 accepted / 12 pending / 61 deferred**, and all three scoped 360-rule ledgers remain unverified. The two optional proposals dropped by review are not resurrected as mandatory defects.

Existing README screenshots/recordings/GIFs keep their **2026-11-07** candidate/source attribution; this batch produces no new phone media. Private APK candidates and formal source/tool publication have separate identities and gates. No public Android acceptance is implied by a source release. Consult the execution record for actual CI and public artifact readback.
