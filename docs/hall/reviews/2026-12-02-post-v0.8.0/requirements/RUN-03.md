> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## RUN-03 — Startup phases and return

Source: `e0de62874c0b531a95901fbffb4ae9bc220d6264`; root `E:/dev/sandbox/游戏移植/nx2android`. Static review only; no tests/probes/device actions. Scope is original MIT 2048/Fifteen; BotW stays separate (ADR 0013:3–9).

> 启动阶段区分检查资源、加载游戏、准备画面和进入游戏；原生层返回明确事件。大厅检查与准备页保持竖屏，仅进入游戏运行界面时切横屏；退出、取消或启动失败返回大厅恢复竖屏和原页面。超时可返回、查看帮助或重试；首帧出来不自动等于用户已能操作。
>
> — `docs/product/产品需求细则.md:743`; `docs/product/data/requirements.json:1748`

**Verdict: partial; confidence: high.** Three candidates, no acceptance promotion.

| Rule, verbatim | Verdict |
| --- | --- |
| RUN-03.01：竖屏启动检查依次显示检查、模块加载和图形准备；原生事件需带会话与顺序号。 | partial / high / F1 |
| RUN-03.02：运行界面接管后才切横屏；first_frame 与 interactive 分开，不能把首帧当已可操作。 | partial / high / F2 |
| RUN-03.03：阶段超时给继续等待/取消/帮助，取消后迟到事件不得重新拉起游戏。 | partial / high / F3 |
| RUN-03.04：正常退出、启动失败与崩溃回到竖屏来源，恢复任务和页面，不无限旋转或转圈。 | implemented / medium; source path only |

---

**Demands / enforcement / paths walked**

Kotlin paths below are relative to `android/app/src/main/java/org/nsa/hall/`.

- Manual start: `ui/HallApp.kt:156–159` → `MainActivity.kt:69–72` → `runtime/SessionController.kt:157–220` → locked preflight/session claim (`data/HallRepository.kt:384–421`) → service background hash (`runtime/GameProcessService.kt:41–70`) → PREPARED/Activity (`SessionController.kt:230–251`) → bootstrap dlopen/start (`android/app/src/main/cpp/bootstrap.c:166–196`). OPT-50/51 are present: prepared file identity (`runtime/PreparedNativeLibrary.kt:12–42`), cover disposal/next-frame cache clear/handoff acknowledgment (`ui/HallApp.kt:109–116,478–485`), restoration on finish (controller:347–348).
- Actual public events: `android/native-games/2048/game.c:249–260`, `fifteen/game.c:253–264` emit validating then runtime_entered before pthread_create. first_frame follows buffer post (2048:177–178; Fifteen:184–185); interactive follows valid movement (2048:98–103; Fifteen:95–104). Correlated serialized sequences (2048:54–60; Fifteen:56–62) reach controller:253–285. Only interactive updates lastPlayed; health also requires save/exit facts and player confirmation (`transfer/ContentHealth.kt:31–71`). Buffer post does not prove physical presentation.
- Cancellation binds frozen connection epoch/reconnect authority (`ui/HallApp.kt:403–408`; controller:287–299), plus token/cancel/lifecycle/nonce/generation/seq (controller:108–123,230–264). Exit/error/CLOSED/Binder death → finish (controller:52–58,139–152,284–285,315–349): verify lease release, persist terminal state, delete context, wake downloads; uncertain ownership remains protected. Cold recovery closes stale rows under a real exclusive lease (`runtime/SessionRecovery.kt:14–33`; `MainActivity.kt:44–51`). Portrait MainActivity and retained source route/page state support .04 (`AndroidManifest.xml:13–20`; `ui/HallApp.kt:121–129,153–159,215`). Native normal/forced return was read at original loop exits and `runtime/GameActivity.kt:110–134`.

---

**Searched**

- `RUN-03`: original sources agree; checked S08–S12/INT-10, runtime chapter and ADR 0013–0015.
- `event\("(loading_modules|preparing_graphics)"` in `android/native-games`: 0 hits. `preparing_graphics` in Android main/native-games and nxnative Android: 3 receiver/diagnostic enum hits only.
- `requestedOrientation|setRequestedOrientation|SCREEN_ORIENTATION|runtime_entered` in Android Java/Manifest: no dynamic direction setting; runtime_entered only receiver/diagnostic. Manifest requests sensorLandscape.
- `withTimeout|deadline|15_000|120_000|600_000|15000|120000|600000` in runtime Kotlin: 0 hits. Timeout/wait/cancel/help search found liveness monitoring, normal-exit choices and generic hall help.
- Read, not rerun: `DevelopmentRoundTest.kt:37–40` (heartbeat threshold), `RecoveryResourceBoundaryTest.kt:61–70` (library identity), `SessionRecoveryTest.kt:107–179` (ownership/nonce/reconciliation), `NavigationRecoveryTest.kt:17–29` (Activity recreation). These do not prove device timing.

---

**How the verdict was reached / candidates**

**F1 — code_gap (.01).** Normal launch keeps a generic progress/message (`ui/HallApp.kt:403–408`; controller:173), while accepted phases only update session/diagnostic (controller:279–282); public producers omit loading_modules/preparing_graphics. Existing identity/seq and receiver phase support are counterevidence, as is private `nxnative/dm/android/hall_adapter.c:126–133` loading_modules; neither supplies the public UI. Bind S08 to actual work boundaries. Norm: detailed rule:749; runtime chapter:43–55.

**F2 — code_gap (.02).** When the OS honors orientation, library PREPARED opens sensorLandscape before dlopen/start (service:48–57; controller:230–251; Manifest:16–19; bootstrap:187–196). No actual window/loop takeover gate exists; public runtime_entered also precedes thread creation. This uses runtime chapter:55's explicit definition; ADR 0015:17 optimizes hash/cover handoff without explicitly redefining that boundary. Interpretation remains open to challenge. Counterevidence: hall/hash/cover preparation stays portrait; frame/interactive are separate. Request landscape after authenticated takeover. No observed rotation interval claimed. Norm: detailed rule:750; runtime chapter:44–55.

**F3 — code_gap (.03).** Preflight over 15s precedes watchdog creation (controller:178–220). Later only 60s without heartbeat warns (controller:128–136; `SessionWatchdog.kt:3–5`); service heartbeats every 10s depend on context, not native progress (service:93–95). Thus a stationary phase with responsive service has no 120/600s deadline or timeout wait/cancel/help (UI:403–410). No observed hang claimed. Counterevidence: existing no-heartbeat warning, cancel/reconnect/force-exit and separate 10s normal-exit wait (`GameActivity.kt:115–117`). Add phase deadlines/progress/actions while retaining all ownership guards. Norm: detailed rule:751; `docs/product/data/defaults.json:60–66`; runtime chapter:84.

---

**Open questions / limits**

Source implementation is not acceptance; user-deferred gates remain deferred. Rotation/presentation/duration/operability, OS NativeActivity/Surface/AAudio and full process-death task-stack/SavedState restoration are unverified. Private frontend downstream graphics/guest paths are unread. Trust, StorageReconciliation, SaveManager and full UIDT/WorkManager recovery are delegated call boundaries, not recursive audits. Candidates await independent refutation; full structured references/counterevidence are in RUN-03.json.
