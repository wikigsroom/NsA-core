# RUN-05 — input declarations and release boundaries

**Verdict: partial; two P2 source findings.** Reviewed all four rules at `98f2921d03681ce39f196d0c61ed43a18104cd3e`, using the assigned `docs/hall/reviews/2026-12-03-post-v0.9.1/inputs/requirements/RUN-05.json`. RUN-05/AC-R03 remain **not accepted**. This review ran no tests or device/browser/deployment operations and changed only these two reports. It certifies no Bluetooth/USB controller. Missing physical acceptance is not itself a defect.

The exact rules are at `docs/product/产品需求细则.md:L781-L784` and `docs/product/data/requirements.json:L1831-L1844`:

| Rule | Exact requirement | Verdict |
| --- | --- | --- |
| .01 | 详情声明触屏、手柄及每游戏必需输入，未验证能力不显示支持。 | partial — F1 |
| .02 | 物理手柄接入、断开、切后台或切到触屏时清空原按键与摇杆状态。 | partial — F2 |
| .03 | 手柄焦点可到达暂停/返回入口，断连后可通过触屏继续操作。 | partial — F2; hardware mapping remains open |
| .04 | 需要特定外设的内容在下载前说明，不能完成大包下载后才告知缺少必须输入。 | undecidable for peripheral-required content; no finding |

**RUN-05-F1 · P2 · implementation gap: unqualified input metadata.** An authorized editor can retain the admin default `input_modes=['touch','controller']` (`services/admin/app.js:L10`). Game creation accepts that metadata (`services/catalog/app.py:L545-L582`); detail returns it unchanged (`L289-L299`); `HallApp.kt:L306/L700` renders “手柄” independently of evidence. `_compatibility` can return `unverified` without matching evidence (`app.py:L168-L175`). Thus opening such a visible release advertises a mode without establishing its support. This is a source declaration gap, not a claim about deployed rows or failed hardware.

Existing protections include exact compatibility evidence, honest overall badges, independent approval and explicit limitations declaration. They do not bind each input mode to controller evidence. Registry `touch_pad` governs virtual controls only (`devtools/hall_local.py:L77-L82/L100-L103`; `HallApp.kt:L362-L364`). The publisher CLI's defaults also mention controllers, but its missing limitations fields cause rejection before registration (`content_tools/publish.py:L98-L100/L156-L159`); F1 does not rely on automatic publication from that CLI.

Recommendation: distinguish verified modes and mandatory inputs, retain exact controller/artifact applicability, and qualify unknown modes. Proposed verification: render a release with no controller evidence, then touch-only evidence; neither may acquire a verified controller claim. These checks were not run.

**RUN-05-F2 · P2 · implementation gap: legacy removal retains physical input.** The conditional trigger is mapped nonzero physical input followed by removal/touch takeover without a final neutral/key-up or lifecycle reset. `front_android.c:L954-L987` publishes through `pad_publish:L278-L282` into `dm_pad_set`. The device watcher detects removal but only restores overlay/haptics (`L441-L445`). Touch writes a separate channel (`L927-L928`). In `hle_hid.c:L242-L245`, every sample combines both channels: consuming edge latches leaves physical held buttons/axes intact. `dm_pad_players:L226-L229` preserves player 1 and only clears removed players numbered above it. There is no read-time expiry that repairs this boundary. A newly selected device ID also does not reset old state.

Ordinary release/neutral events work. Native menu opening clears held values (`front_android.c:L469-L479`), while background/resume/queue loss request the full epoch reset (`L162-L210/L992-L1026/L1154`). Those controls do not execute merely because the watcher detects removal. OS-generated neutral events can mask the gap; specific hardware behavior remains unverified. This finding concerns an enabled internal legacy module; the original puzzle modules do discrete moves and have no persistent physical-axis channel.

Recommendation: invalidate old input on the owning thread at removal, replacement and touch takeover, including held state, axes, edges and stale-device events. Proposed checks omit final release events, include replacement/another attached controller, and verify successive HID samples remain neutral. Later AC-R03 must use exact declared hardware/APK identities. No checks were executed.

**Other paths and controls.** `GameActivity.kt:L115-L141` → `bootstrap.c:L86-L112/L139-L146` → original `playback_pause` (`2048/game.c:L250-L257`; `fifteen/game.c:L258-L265`) or legacy `hall_adapter.c:L136-L155` is a real background reset chain. Original gesture handlers (`2048:L194-L220`; `Fifteen:L201-L228`) allow touch without peripherals. Native Back remains unhandled (`front_android.c:L937-L940`) and reaches Java pause/exit (`GameActivity:L143-L172`); legacy Mode/Menu and directional selection also work in source (`front_android:L943-L955/L541-L555`). Universal controller-to-Back mapping is not established.

Focus-only loss forwards `bootstrap.c:L112` to optional module callbacks; originals omit them, and legacy `front_android:L176-L180` only calls `dm_focus_set`, which updates notification state (`hle_oe.c:L68-L77`). It does not run input reset; actual audio/lifecycle interruptions separately can.

For .04, descriptions, modes and limitations precede the download action (`HallApp:L303-L315/L707-L709`), and approval requires limitations declaration (`approvals.py:L41-L46`). No reviewed release requires peripherals, so neither a compliant specific warning nor a late-warning counterexample was established. A structured mandatory-input field is not itself required by this rule.

**Search evidence and open questions.** `request_input_reset(` has six legacy hits: declaration, definition, background, foreground, queue loss and startup; none handles detach/source switching. `InputDeviceListener|onInputDeviceRemoved` has no hook in the checked Android/bootstrap/module paths; device polling supplies detection. Searches for `input_modes|required_inputs|supported_inputs` located metadata/pass-through/rendering but no per-mode verification hook. Exact scopes and references are in the JSON. Supported controller models, synthesized removal events, focus-only behavior and future peripheral-required content remain open; no acceptance status was promoted.
