> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## RUN-04 — Touch layout/input review

> 复用并适配触屏手柄，支持位置、尺寸、透明度与每游戏保存的布局；多点触控可同时移动和按键，安全区域不被系统导航遮挡。
> — docs/product/产品需求细则.md:757–770

**Verdict:** partial / high. Frozen source `e0de62874c0b531a95901fbffb4ae9bc220d6264`. Five candidates for independent challenge. Object references, exact searches and counterevidence are in RUN-04.json.

**What this demands:** scoped layout overrides, recoverable drafts, correct pointer ownership and current window/safe-region mapping. ADR0013:5–9 preserves public input obligations; direct puzzle touch exists, and no virtual-stick/simultaneous-action puzzle mechanic is assumed.

---

| Exact rule | Verdict | Basis |
| --- | --- | --- |
| RUN-04.01: 触屏布局按游戏和本地玩家保存，默认值与用户覆盖分离。 | partial / high | Local/game namespace and legacy default/override separation exist; public consumer/editor missing (F1). |
| RUN-04.02: 触控坐标随真实窗口、安全区和方向变化更新，支持移动与动作同时按下。 | partial / high | Legacy per-pointer composition/release exists; public ownership/resize gaps (F2/F3), conditional safe-region gap (F4). |
| RUN-04.03: 布局编辑的应用、取消、重置可恢复，不能把编辑中的草稿直接写为有效设置。 | partial / high | Legacy drafts/cancel and S17 reset confirmation exist; public editor missing (F1), failed save closes draft (F5). |
| RUN-04.04: 遮挡系统手势或关键控件时提供合法位置；不能用绝对像素适配所有手机。 | partial / medium | Normalized/density geometry and window-edge clamp exist; system-reserved bounds do not reach native placement (F4). |

**Where enforcement lives / paths walked**

- S17 → Room → per-game/local settings and retained ui/opacity/grid → bootstrap → independent public callbacks, or legacy adapter → DM_HALL_ROOT → settings_load (`SessionController.kt:201–215`, `hall_adapter.c:109–132`). Public starts consume audio only.
- Native Edit remains reachable (`overlay_layout.h:114–118`); ed_open → drag/pinch/reset → save/cancel uses separate arrays and dirty discard confirmation (`front_android.c:642–721`). S17 reset confirms and requires idle under the operation lock (`HallApp.kt:415`, `HallRepository.kt:465–468`).
- Legacy touch_event → dm_input_set/dm_touch_set combines captured IDs, releases lifted pointers and normalizes picture coordinates (`front_android.c:829–885`). Epoch reset clears held values/pending edges (948–982). Public CANCEL/pause cutoffs also clear armed gestures.

**How the verdict was reached**

- **F1, code gap:** S17 pad switch has no public consumer or layout editor (`HallApp.kt:329–336`, public starts 2048:249–260/Fifteen:253–264). Actual direct touch remains implemented. Connect supported controls to scoped editing/consumption; hide unrelated slot options.
- **F2, code gap:** A DOWN → B POINTER_DOWN → A POINTER_UP → B UP compares stationary B with origin A. Separation >32 plus a legal direction invokes a move (`2048/game.c:191–202`, Fifteen:198–210). Track the owner ID through release.
- **F3, code gap:** Resize without create/resume/gameplay invalidation leaves dirty=0 and old geometry; input precedes render (`2048/game.c:161–229,257`; Fifteen:168–237,261; `bootstrap.c:96–105`). Invalidate geometry before input. Visible/platform consequences remain unverified.
- **F4, conditional risk:** No inset/content-rect bridge (`bootstrap.c:174–178`, `overlay_layout.h:42–56`). If the window includes reserved system regions, no legal-position adjustment follows. Android may already crop particular windows. Supply system-safe bounds; no actual overlap claimed.
- **F5, code gap, legacy only:** Save promotes/closes before void unchecked persistence; failures still reach the saved log (`front_android.c:101–110,648–665`). Keep draft/visible error until checked commit. Public originals never enter this editor.

**Searched / open questions**

JSON records public setting consumers, pointer-ID/POINTER_UP absence, dirty/resize writes, system safe/inset absence and reachable legacy editor/writer. Invalid exploratory paths were corrected, not counted as absence evidence. Reviewed production/spec diff against the frozen revision was empty.

Only read coverage: overlay geometry (`tests/test_overlay_layout.py:15–120`), guest latches/releases (`nxnative/dm/host/tests/t_touch.c:25–57`), puzzle rules (`tests/test_fifteen_rules.py:13–50`). None establishes Android event/resize/insets or writer-error behavior; none rerun.

No tests/probes/builds, browser/network, device/adb/USB, VM/emulator, signing or private game/player data. External-display Java/P1 and framework internals were not recursively audited. No capability, measured performance, durability or acceptance claim; OPT-01–56 and deferred phone/deployment gates retained.
