## APP-07 — Player language and shared presentation

> 面向玩家的按钮使用“下载、准备中、开始游戏、返回大厅”等可理解语言。构建 ID、图形环境变量和目录细节放在高级诊断中。
> — `docs/product/产品需求细则.md:123`

**Verdict: partial; confidence: high for the three findings.** Source: `98f2921d03681ce39f196d0c61ed43a18104cd3e`, reviewed 2026-12-03. This is a bounded source review of Android action, status, progress, error and diagnostic presentation, including the HTTP error producer. It is not APK acceptance. No source, tests or acceptance records changed; no tests, device, browser, deployment or virtualization operations ran.

---

**All four rules, quoted exactly** (`产品需求细则.md:129–132`):

| Rule | Exact requirement | Verdict |
| --- | --- | --- |
| APP-07.01 | 主按钮从统一 action resolver 输出，使用下载、查看任务、准备中、开始、继续、修复等标准文案。 | partial |
| APP-07.02 | 同一对象的名称、阶段、进度、版本和可执行动作在详情、库、任务与通知一致。 | partial |
| APP-07.03 | 开发路径、编译参数、环境变量与堆栈只进入脱敏诊断，不作为玩家操作要求。 | undecidable |
| APP-07.04 | 未知大小或 ETA 显示尚未确定；错误提示说明发生什么、保留什么和可做什么。 | partial |

The engineering rule requires one resolver receiving policy, compatibility, installation, task and session facts (`docs/engineering/02-android-client.md:27–40`). Shared button styling does not establish shared action selection.

---

**APP-07-F1 · P2 · code_gap — Independent action branches disagree for a blocked installation.** After a valid installed release receives a blocking policy, `HallRepository.kt:285–300` updates blocked identities and game presentation without changing the ready installation. The featured library button checks only installation readiness and still offers “继续游戏” (`ui/HallApp.kt:249–262`); detail suppresses that button and explains retained resources/saves (`:310`). This is a normal policy transition, not a fabricated database state. Clicking the library action follows `startGame` → `HallViewModel.launch` → preflight and is rejected by `requireLaunchPolicy` (`HallApp.kt:167–170`; `MainActivity.kt:70–72`; `HallRepository.kt:401–445`). Thus protection holds, but the player is offered an unavailable action. Introduce the specified shared resolver, retain final command checks, and later verify identical blocked/ready/repair/task/session decisions across library and detail.

**APP-07-F2 · P2 · code_gap — One task has different stage and notification presentation.** An ordinary queued or downloading task shows its raw state such as `queued` or `downloading` in detail’s `VersionFacts` (`HallApp.kt:521–532`), while the shared library/download `TransferCard` displays Chinese stage names (`:272`, `:778–796`). Notifications always use “NsA · 游戏下载”, omit game name/version, and always add pause/cancel (`transfer/TransferScheduling.kt:91–107`). The runner updates notification text before work and after downloaded chunks, but not when entering verification or installation (`TransferRunner.kt:45`, `:244–258`). During those phases the page changes, while the notification retains downloaded-byte text and a pause action absent from the page. Use one task presentation for identity, stage, bytes, version and allowed commands; validate transitions on both scheduling branches, including a long verification/install interval. Notification cancellation already opens the same task’s confirmation, and generation checks protect updates; this finding does not claim wrong-task execution.

**APP-07-F3 · P2 · code_gap — Unsupported backup format produces an assertion message and ineffective retry guidance.** Select a structurally valid backup ZIP with all expected metadata fields but `save_schema=2`. `SaveManager.inspect` reaches the bare schema assertion (`transfer/SaveManager.kt:189–200`; `SaveFormat.kt:38–40`). `SaveExchange` stores and rethrows its message (`:24–25`, `:55–80`), and `MainActivity.kt:58` plus `HallApp.kt:428/459–473` present the Kotlin default “Failed requirement.” The dialog offers retry/cancel but does not explain the unsupported format or that inspection has not changed the existing save. Retry inspects the same retained ZIP (`SaveExchange.kt:99–112`). Map this failure to a stable player error with preservation and cancel/reselect guidance; later validate rejection, unchanged save, retained draft and selection of a compatible backup. No import-safety bypass is alleged.

---

**Protections and limits.** Unknown ETA uses estimation/pending text (`HallApp.kt:781–787`); valid detail/task sizes come from manifest byte counts (`services/catalog/app.py:294–299`; `HallRepository.kt:328`). No reachable unknown-size defect was established. HTTP errors map codes to client copy and filter request IDs, ignoring server message bodies (`data/Api.kt:150–154`). Descriptions, limitations and evidence scenes are intentional server-authored content (`HallApp.kt:304/708–724`), not evidence of a technical leak by themselves. Session/transfer diagnostic allowlists exclude paths, nonce, arbitrary exception text and stacks (`runtime/SessionDiagnostics.kt:20–38`; `transfer/DiagnosticFields.kt:7–27`); upload requires preview/confirmation (`HallApp.kt:865–883`).

**Searches and open questions.** Resolver-name searches across Android main sources found zero hits; actual button branches were read. All notification callers and both runner notification updates were traced. Technical-field searches found build identities in diagnostic construction and runtime access, not a normal rendered label; developer logs were not counted as player UI. Generic local exception forwarding remains in `MainActivity.kt:58`, `HallRepository.kt:231` and `SessionController.kt:248`. No concrete path/parameter/stack disclosure was proved, so APP-07.03 remains undecidable rather than a leak finding. Platform file-failure wording, deployed editorial content, visual/accessibility behavior and AC-A02 remain unverified.
