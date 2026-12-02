> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## RUN-09 — Background suspension and honest session recovery

> 切后台时暂停或按已验证策略挂起画面、声音和输入。进程尚存时可恢复；被系统回收后重新启动游戏并读取最近已提交存档，不伪装成支持即时快照。
> — `docs/product/产品需求细则.md:839`; rules at 845–848; `docs/product/data/requirements.json:1982–2000`.

Source: `e0de62874c0b531a95901fbffb4ae9bc220d6264` (checked HEAD). Public scope: original MIT 2048/Fifteen (ADR 0013). Source verdicts do not change `not_accepted` or deferred physical gates.

**Verdict:** implemented · confidence: high for the source paths, with physical limits below. One optimization candidate; no confirmed new rule violation.

**What this demands:** revoke playback/stale input on backgrounding; authenticate surviving sessions; restart dead ones from committed files; give notification navigation no game-launch authority.

---

### RUN-09.01 · implemented · high

> 切后台、锁屏、失去音频焦点时按已验证策略暂停渲染、声音和输入并释放旧按键。

**Enforcement / paths (P1):** `GameActivity` focus/noisy-output/lifecycle → `PlaybackGate` → JNI → bootstrap → module pause (`GameActivity.kt:31–43,74–108`; `PlaybackGate.kt:10–15`; `bootstrap.c:79–116`). Resumed state, audio grant and user acknowledgement are required; focus gain/system resume cannot clear user pause. Bootstrap replays current Surface/InputQueue to late callbacks.

2048 `game.c:106–150,180–230` and Fifteen `game.c:113–157,188–238`: pause gates render/input and emits zero audio; epoch/cutoff resets gestures and rejects old key repeats (`playback_state.h:13–15`). Window destruction clears its locked reference; queue destruction detaches/clears the looper. Audio closes/recovers on the game thread.

Internal Switch path, separately read: `hall_adapter.c:137–147` → `front_android.c:138–166,948–974` resets input and holds execution/output; `hle_audio.c:467–483` uses its silent sink and `hle_nvn.c:1198–1204` gates/drains graphics. No runtime result is inferred.

**Searched:** `lifecycle\(|focus\(|interruptPlayback|reconcilePlayback` in `GameActivity.kt`: focus/menu/lifecycle/close callers found. Coverage read only: `DevelopmentRoundTest.kt:37–50`; `services/tests/test_native_privacy_playback.py:42–78` tests the actual C gate/key helper.

---

### RUN-09.02 · implemented · high

> 进程尚存可恢复原会话；恢复失败转错误恢复，不自动反复重启。

**Enforcement / paths (P2):** Application-owned controller → operation lock/kernel lease → stored session/generation/nonce → `RECONNECT` → exact service match → `PREPARED`/ordered replay (`SessionController.kt:62–153,240–251`; `GameProcessService.kt:19–37,72–103`). Unknown ownership/identity protects data and starts nothing. Main Binder death pauses the surviving Activity; its lease survives service unbind. Recovered PREPARED stays in the hall. Explicit continue requests the existing `singleTask` Activity under foreground/handoff guards (`SessionController.kt:157–174,224–251`; manifest 16–21).

Disconnection checks the lease; the 60-second watchdog warns once. Stop-reconnect invalidates its epoch/unbinds without cancelling the game (`:287–300`); errors expose user retry/confirmed force exit (`HallApp.kt:403–410`), not a relaunch loop.

**Searched:** `RECONNECT|enterGameRequested|preparedForActivity|connectionLost|watchdogWarned` in controller/service: separate reconnect/prepare, explicit window intent and epoch guards found. `SessionRecoveryTest.kt:24–34,79–119,136–178` covers isolated ownership/rejected contexts and deliberately rejects service binding; no live reconnect proof.

---

### RUN-09.03 · implemented · high

> 进程已回收则明确重新进入并读取已提交存档，不承诺内存即时快照。

**Enforcement / paths (P3):** initialization/controller share `SessionRecovery.kt:14–33`. Actual exclusive kernel ownership permits atomic orphan closure/context removal/interruption notice; held/unknown ownership preserves data (`RuntimeLease.kt:13–22`). Save bytes/indexes/counters are unchanged. `MainActivity.kt:44–51` and controller 73–81 explain committed-save-only recovery.

User start creates a new UUID/generation and passes the committed root (`SessionController.kt:168–220`; `HallRepository.kt:93,384–389`). Both modules validate/load `state.dat`, else start a new board (`2048:249–260`; `Fifteen:253–264`). Writers fsync/rename/fsync directories before success (`2048:64–85`; `Fifteen:66–87`); no memory snapshot path.

**Searched:** `reconcileStoppedSessionsUnderOperationLock|session-interruption|state.dat` in recovery/MainActivity/modules: orphan handling, explanation and file consumers found. `SessionRecoveryTest.kt:58–76,98–119` covers preserved bytes/indexes/idempotency and the existing initialization/live-exit repair; not rerun.

---

### RUN-09.04 · implemented · high

> 通知打开大厅只导航和读取真实会话，不在后台偷偷创建游戏窗口。

**Enforcement / paths (P4):** immutable MainActivity PendingIntent → validated `OPEN_TRANSFER` ID → downloads navigation (`TransferScheduling.kt:91–107`; `MainActivity.kt:78–91`; `HallApp.kt:161–166`). P2 recovery clears `enterGameRequested`; PREPARED stays in hall. `onResume` attaches a source; explicit prepared launch/RESUMED source/cover acknowledgement still gate a window (`SessionController.kt:224–251`).

**Searched:** `OPEN_TRANSFER|PendingIntent.getActivity|transferNavigation|startPreparedActivity` in those four files: navigation/cancel confirmation and guarded handoff; no notification-to-game command. `CLEAR_TOP`/`singleTask` stack effects remain unexercised.

---

### RUN-09-F1 — Suspend idle polling and real output while original games are paused

**Category:** optimization · confidence: high in source behavior; benefit unmeasured. Applies to RUN-09.01; does not change its verdict.

Trigger: pause/background either living original game with audio enabled. Loops still update audio/poll input/sleep 16,000 µs (`2048:204–216`; `Fifteen:212–224`); audio updaters can open/reopen/start while paused (`2048:124–150`; `Fifteen:131–157`). Callbacks emit zeros (`2048:106–113`; `Fifteen:113–120`). Work is visible in source; CPU/power/audio effects are unmeasured.

Counterevidence: render/input remain gated, stale input is rejected and output is silent; the rule does not require stream destruction. Consider an event-woken paused loop and control-thread stop/start, preserving resume/queue-destruction/shutdown/route-recovery wakeups. No probe ran; benefit needs measurement.

---

**Limits / open questions:** no build/test/probe/device/network/browser/VM/private-data access. No current-APK acceptance, controlled live reconnect, physical reclaim/reload, lockscreen/call/route/audio measurement. ADR 0010 repair and ADR 0013–0015/OPT-46/49/50/51 safeguards are credited. Unread callees: full SaveManager/preflight, input/touch/guest-clock internals and GPU drains; platform AAudio/Binder/task-stack behavior and private Switch save recovery remain unverified. Notification stack effects are not a confirmed finding. Exact references/searches and scope corrections are in the companion JSON.
