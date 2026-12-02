# RUN-06 — Pause menu and module-supported per-game settings

Source: `98f2921d03681ce39f196d0c61ed43a18104cd3e`. Review date: 2026-12-03. Mode: `all4rules`. **Overall verdict: partial.** Two P2 source findings; all four rules reviewed. Product priority P0 and acceptance identity AC-R04 remain unchanged.

> 暂停菜单可返回游戏、调整已验证的画质/帧率目标、控制布局、音量和返回大厅。画质目标只表示上限或设置，不承诺所有设备达到该帧率。
>
> — `docs/product/data/requirements.json:L1866`; `docs/product/产品需求细则.md:L791`

This is host source compliance, not APK/device/G0/performance/fault/deployment acceptance. No phone/ADB, browser, virtualization, private game/save acquisition, build or test execution was used. Only this report and its companion JSON were written. Applicable ancestor/root/native AGENTS, CLAUDE and the spec-to-code-compliance skill/references were read. No further delegation was performed; independent code/spec refutation is left to the parent review.

---

## RUN-06.01 — partial · high confidence

> 暂停菜单提供返回游戏、控制画面和返回大厅，保持运行横屏边界。
>
> — `requirements.json:L1869-L1870`; `产品需求细则.md:L797`

**What this demands:** the landscape pause menu offers resume, controls/settings and return to hall.

**Where enforcement lives:** `GameActivity.kt:L143-L155` pauses playback and creates only “继续游戏” and “返回游戏大厅”; `L157-L165` implements exit confirmation/timeout force choice. `L109-L114` authorizes landscape, while `AndroidManifest.xml:L13-L18` fixes the hall as portrait and keeps the game Activity alive across orientation changes.

**Paths walked:** system Back (`GameActivity.kt:L99,L167-L172`) → `pauseMenu` → `PlaybackGate.pause` → `nativeRequest` → `bootstrap.c:L86-L102,L139-L147` → module pause/onPause. Resume reuses the existing Activity; denied audio focus stays paused and displays a retry explanation (`GameActivity.kt:L125-L141`). Exit reaches the original/legacy module stop paths and the correlated session cleanup (`SessionController.kt:L279-L314,L344-L379`). These existing actions are why the verdict is partial rather than absent.

**Gap:** RUN-06-F1. The common menu has no controls action. S17 is a separate HallApp route entered from manage (`HallApp.kt:L328,L358-L367`). Legacy `front_android.c:L504,L683-L699` has a real landscape layout editor, but that does not add the missing action to the system-Back menu; originals have no alternate native settings menu.

---

## RUN-06.02 — partial · high confidence

> 设置项由模块能力声明生成，只开放实际验证支持的选项与范围。
>
> — `requirements.json:L1873-L1874`; `产品需求细则.md:L798`

**What this demands:** render each module's declared supported controls and ranges; no control whose consumer belongs only to another module.

**Where enforcement lives:** `HallApp.kt:L362-L364` uses the trusted slot's `touch_pad` with false fallback and hides pad/haptics for unsupported modules. `runtime-registry.schema.json:L71-L74` defaults it false; `devtools/hall_local.py:L77-L82` declares originals false, while `L100-L103` declares the legacy slot true. This implements the ADR 0016/OPT-88 gate and is not a new pad no-op finding.

**Paths walked:** Hall settings → serialized `HallViewModel.perform` (`MainActivity.kt:L58`) → DAO settings (`Database.kt:L34`) → `SessionController.kt:L227-L242` → PREPARE Binder (`L121-L138`; `GameProcessService.kt:L41-L58`) → `bootstrap.c:L212-L218` → each native consumer:

- 2048: `game.c:L288` consumes only `settings_json.audio`; `L128-L155` prevents audio opening when disabled. `L176-L193` renders board/score/buttons and has no FPS display or settings.txt reader.
- Fifteen: independently read `game.c:L292,L135-L162,L183-L200`; same working audio consumer and missing performance consumer.
- Legacy: `front_android.c:L95-L113` reads `fps=`; `L468` exposes it; `gfx_vk_present.c:L582-L594,L679,L872,L1044` counts and draws actual presented FPS. Its overlay/haptic consumers also exist. `hall_adapter.c:L128` → `hle_audio.c:L169-L174` implements binary mute.

**Gap:** RUN-06-F2. `HallApp.kt:L366` always renders “显示性能信息”. `SessionController.kt:L230` writes `fps=1`, but original modules never read this file/key or draw the promised data. Registry/ABI have no performance-display capability flag/range. The working legacy consumer refutes any universal no-op claim; the defect is specifically unconditional UI on modules without that consumer.

---

## RUN-06.03 — implemented for the current conditional option set · medium confidence

> 分辨率/帧率是目标或上限而不是性能承诺；需要重启的选项先说明并保留旧值。
>
> — `requirements.json:L1877-L1878`; `产品需求细则.md:L799`

**What this demands:** no target advertised as guaranteed achieved performance; explain deferred application and retain current values until any required restart.

**Where enforcement lives:** current S17 has booleans and an explicit “仅应用到此游戏，下次启动生效” heading (`HallApp.kt:L359-L367`); no numeric resolution/frame-target range or restart command is exposed. The active process retains launch-time `settings_json` (`SessionController.kt:L227-L242`; `bootstrap.c:L212-L216`; normative `runtime-api-v1.h:L103`: “Validated immutable settings snapshot.”). Room changes are copied during a later `beginLaunch`, not pushed into the current native session.

**Paths walked:** Hall boolean edit → next-launch Room snapshot; no implicit restart or target-achievement promise. The legacy Show FPS option measures presented frames and shows unknown on initial/stale intervals (`gfx_vk_present.c:L582-L587`), rather than treating a selected target as measured performance. Legacy handheld/docked mode is a native operation-mode notification (`front_android.c:L94,L502`), not an S17 numeric frame-rate guarantee.

**Why this verdict:** supported current UI avoids unsupported target/restart controls and explains next-launch application. This conditional source conclusion does not certify an unimplemented future target/restart workflow or physical performance. No defect is inferred merely from hiding unverified quality/framerate controls.

---

## RUN-06.04 — absent · high confidence

> 从暂停进入竖屏控制页时冻结游戏输入，返回同一会话后恢复横屏，不重复启动。
>
> — `requirements.json:L1881-L1882`; `产品需求细则.md:L800`

**What this demands:** a reachable S10 → portrait S17 → same paused landscape session transition, with input frozen and no second native start.

**Where enforcement lives:** pause protection exists, but no settings transition does. `GameActivity.kt:L143-L155` contains the entire common menu. `GameProcessService.kt:L27-L28,L88-L95` has runtime commands/window-status messages, not a settings navigation command. `MainActivity.kt:L79-L85` handles transfer navigation only. S17 belongs to HallApp's management route (`L328,L358-L367`).

**Paths walked:** only resume or exit follows the system pause menu. The legacy native menu/editor stays landscape; unified-hall Back deliberately returns unhandled to Java (`front_android.c:L937-L940`). There is no portrait-S17 return token/bridge to follow. Existing same-game Activity reuse in `SessionController.kt:L172-L181` does not create that missing menu action.

**Searched:** `openControls|game-settings|S17|startActivity|SCREEN_ORIENTATION_PORTRAIT` over `GameActivity.kt` and `GameProcessService.kt` → 0 matches. Full Activity/service handlers, Hall route source, MainActivity intent handler and manifest were also read. `GameActivity`'s sole orientation assignment is landscape at L112.

**Gap:** RUN-06-F1. The missing transition is a source feature gap. This does **not** assert that a currently reachable S17 transition leaks input or double-starts a game.

---

## Findings

### RUN-06-F1 · P2 · implementation_gap

**Common pause menu cannot open controls or return from portrait S17 in the same session.** Location: `android/app/src/main/java/org/nsa/hall/runtime/GameActivity.kt:L143-L155`. Rules: `.01`, `.04`.

Trigger: open system Back during an entered game and try to change supported controls/picture/sound without ending the session. The menu offers continue/return hall only. A player choosing exit to reach hall management can lose uncommitted in-memory progress. Original modules have no alternate native settings menu; the legacy landscape editor is real but is a different route.

Recommendation: add the declared controls action and an authenticated same-session portrait-S17 navigation/return flow. Keep playback/input frozen and restore the same paused landscape session on apply/cancel/back without another native start; expose only supported controls.

Proposed test: for each original and a pad-capable legacy module, system Back → S17 → apply/cancel/back; assert same session/generation/PID, one native start, stale-input rejection, portrait settings then landscape return, and unchanged cancelled drafts. Include ended-session and persistence-error paths. Not executed.

### RUN-06-F2 · P2 · implementation_gap

**Performance switch is rendered for original modules that never consume it.** Location: `android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:L366`. Rule: `.02`.

Trigger: enable “显示性能信息” for 2048/Fifteen, then start again. Room saves `show_performance`, SessionController writes `fps=1`, but neither module reads it or draws performance data. The control remains ineffective after the advertised next launch.

Recommendation: declare performance-display support per slot with an unsupported default; hide the switch or implement/verify its original-module consumer before advertising it. Preserve the repaired touch_pad gate.

Proposed test: original capability sets must omit inert performance/pad/haptic controls and retain working audio. A declared legacy FPS slot must apply persisted off/on and display measured/unknown FPS. Include absent-capability/invalid-slot fallback. Not executed.

---

## Existing cancellation, failure and boundary protection

- `PlaybackGate.kt:L10-L15` prevents focus regain alone from clearing a user pause/interruption. Originals reject paused/stale input and reset gesture ownership (`2048/game.c:L194-L201,L250-L257`; `fifteen/game.c:L201-L208,L258-L265`); their paused loops release audio and wait on events (`L128-L130,L236`; `L135-L137,L244`).
- Legacy menu open clears pressed input and holds clock/audio (`front_android.c:L155-L170,L469-L479`). Layout editing copies committed layout to a draft (`L683-L686`), clamps changes (`L701`), prompts before discarding dirty edits (`L699`) and promotes only after successful durable write (`L116-L133,L689-L695`).
- Failed write/flush/fsync/close/rename retains editor/error/retry/cancel. Failed directory sync after replacement marks uncertainty; discard must restore/sync the committed layout, and failed restoration retains the editor (`front_android.c:L128-L133,L690-L693`). Both error states are displayed (`gfx_vk_present.c:L465-L475`). These implement ADR 0016 L27-L29; no missing-discard-rollback finding is asserted.
- S17 reset has explicit scope/next-launch explanation and cancel/confirm (`HallApp.kt:L365,L537-L554`). Hall booleans save immediately for next launch; their generic persistence errors surface through `HallViewModel.perform`. They are not native layout drafts.

## Search record

The companion JSON records scopes/results and detailed paths. Principal absence checks:

- `show_performance|settings\.txt|fps|performance|quality|resolution|frame.?rate|volume` over both original `game.c` files → 0 matches. Their only settings_json consumers are audio at 2048 L288 / Fifteen L292; full renderers/entry points were read separately.
- `performance|quality|resolution|frame.?rate|fps|volume|feature_flags|CapabilityOptions` over registry schema and ABI header → 0 matches. Only touch_pad is a settings capability gate; ABI exposes identity/settings-schema fields and pause/resume/exit/cancel commands.
- `quality|resolution|frame.?rate|fps.?target|volume` over HallApp → 0 matches. S17's full branch L358-L367 establishes the current controls.
- `touch_pad|show_performance` over relevant source/generator paths → HallApp L362/L366, SessionController L230, hall_local.py L82/L102. Only touch_pad gates UI.
- `g_set_fps|dm_overlay_fps|OVM_FPS|settings_save_layout|ed_close|OVE_SAVE_FAILED|OVE_DISCARD_FAILED` over legacy frontend/layout/draw sources → found the real FPS chain and existing draft/error/restoration protections; used as counterevidence.

## Open questions and limits

Exact-candidate device orientation/audio/controller/fault behavior remains user-deferred. These source findings do not promote or fail that deferred acceptance.

The S17 prototype (`docs/design/obsidian-portrait/prototype/app.js:L72`) illustrates a numeric 0–100 volume slider and explicit Save. Current source offers next-launch binary mute/immediate Room persistence. The four audited rules declare no mandatory numeric gain range or verified module range; clarify product/contract semantics before adding a numeric control. No third finding is invented from the illustrative range.

No target/restart editor is exposed; a future capability must define verified ranges, target wording and cancelled-restart retention. Unrelated requirements, standalone menus/game adaptation, binary rebuilds and device/deployment testing were not audited.
