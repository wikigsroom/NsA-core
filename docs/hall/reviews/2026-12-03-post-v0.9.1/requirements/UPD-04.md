# UPD-04 — compatible content rollback

> 自动回退只适用于已声明内容与存档兼容的情况；不兼容时保留备份并提供说明，不把“回退引擎”当作任意存档格式都可读取。
> — `docs/product/产品需求细则.md:1085`

**Verdict: implemented within the inspected source paths; confidence: high. No finding.** Source: `98f2921d03681ce39f196d0c61ed43a18104cd3e`; HEAD matched and the inspected main-source/specification paths had no diff against that commit. Input: `docs/hall/reviews/2026-12-03-post-v0.9.1/inputs/requirements/UPD-04.json`. This covers all four rules, S26/S16 and T-16, without changing AC-U03 or acceptance status.

| Exact rule (`产品需求细则.md:1091–1094`) | Verdict | Bounded source evidence |
| --- | --- | --- |
| UPD-04.01: 自动回退前核对旧 package、内置模块、驱动及存档组/备份均可用。 | implemented | The live explicit flow rechecks older healthy content, full installed integrity, policy, compiled slot/approved driver bindings and current-save group or matching backup. |
| UPD-04.02: 只在已声明并验证兼容的组合自动回退，记录失败原因与实际切换结果。 | implemented | No failure-triggered automatic switch was found. Session failures persist; explicit recovery records its source, destination and backup choice. |
| UPD-04.03: 条件不成立时停止自动回退并展示恢复选项，原存档和备份保留。 | implemented | S26 explains incompatibility/no recovery point, retains data and requires a separate confirmation; failed checks stop before save publication. |
| UPD-04.04: 回退不会将故障版本重新标记为新版本，后续重试仍需独立健康检查。 | implemented | Rollback changes the active pointer without rewriting installation order or promoting health. Retrying launch rechecks the selected release and uses a separate session. |

Supporting constraints are `docs/engineering/04-transfer-install-save.md:74–76`, `07-build-release-operations.md:76,119`, ADR 0014:5, ADR 0015:9 and ADR 0016:23. S26 requires explicit recovery choice/confirmation; S16 prohibits incompatible imports (`页面与交互验收规格.md:247–250,387–390`). Paths below are rooted at `android/app/src/main/java/org/nsa/hall/`.

**Paths and protections.** `ui/HallApp.kt:331,956–991` reaches `transfer/ContentRollback.options/restore`. Preview selects installations strictly older by `(installed, release_id)`, requiring local health bound to the current APK/registry (`ContentHealth.kt:18–20,74–95`). Preview reads bounded backup headers outside the operation lock and labels them as candidates. Missing compatible progress disables direct switching; absent matching backups stop that choice. The dialog explains that newer progress will not merge automatically.

Confirmation reacquires the operation lock, excludes live runtimes, active transfers, installation journals and pending save exchanges, then resolves prior save recovery (`ContentRollback.kt:22–26,59–87`). It checks unchanged source release, older target, manifest identity and health. `data/HallRepository.kt:416–425` verifies full indexed resource contents, signed manifest, current blocking policy, compiled module/profile/shader and approved driver intersection (`security/Trust.kt:116–129`), plus minimum capability. Preview validity cannot bypass these checks.

Keeping current progress requires equal save groups and creates a retained backup first. Choosing a backup additionally rechecks owned filename/location, length, modification time and uncached metadata digest, then requires the target release as its source (`ContentRollback.kt:68–80`). `transfer/SaveManager.kt:189–215,220–255` validates game/player/group, strict metadata, paths, file set, sizes and expansion budget; extraction hashes every file before publication. Space/backup failure aborts the exchange. Thus a small header preview is not accepted as proof of backup contents.

`SaveManager.kt:47–76,245–258` journals both manifest identities and switches the save index and active release in one Room transaction. `transfer/SaveSwap.kt:31–85` retains a completed import only when its index and full committed tree match; otherwise it restores the old snapshot/index, or stops with recovery materials retained. Initialization reconciles stopped ownership before save recovery (`HallRepository.kt:165–168`); launch recovers saves before selecting and validating the final active release (`runtime/SessionController.kt:202–215`). Recovery itself does not start a game.

First-start exceptions/fatal events reach `SessionController.kt:247–248,312–313,344–378`, recording failed session/error and persistent diagnostic phases (`runtime/SessionDiagnostics.kt:60–77`), without an automatic content switch. Successful explicit switching records actual endpoints (`ContentRollback.kt:86–87`). The older `HallRepository.rollback` helper (`:532–544`) has no main-source caller; its candidate-before-recovery ordering is dead-path evidence, not a reachable incompatibility finding.

New installations default unhealthy (`data/Database.kt:20`). Only explicit confirmation promotes health after an ended, error-free session with interaction, native save, exit/hall-return evidence, matching release/save revision and full integrity (`ContentHealth.kt:31–79`; `HallApp.kt:444`). Failed attempts do not stage health; rollback does not write health or installation timestamps. Historical local health is not formal compatibility acceptance.

**Searches and limits.** Rollback/automatic-rollback searches across hall main source, catalog service and porter found the explicit UI flow, uncalled helper and an unrelated service database rollback. Health-writer, pending-save, save-index and recovery searches identified the controls above. No reachable incompatible rollback bypass was established. UPD-03-F1 collection disclosure is already recorded and is not duplicated.

**Open evidence:** AC-U03 (`开发计划与验收矩阵.md:142`) still needs authorized compatible/incompatible first-start, interrupted recovery and actual save-reload execution. Its automatic wording is not evidence that a background switch exists. No tests, ADB/phone actions, browser/network, virtualization, deployment or private materials were used. This source finding set does not establish power-loss durability or real driver/game readability, does not promote deferred physical acceptance, and does not audit unrelated save flows.
