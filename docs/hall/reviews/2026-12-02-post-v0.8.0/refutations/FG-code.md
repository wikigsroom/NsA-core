> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# FG · 独立 CODE 反证

源码 `e0de62874c0b531a95901fbffb4ae9bc220d6264`；读取 CHALLENGE_TASK、candidate-group-fg、实际源码和关联规范，未读 FG-spec。仅写本报告与 JSON；未运行测试/探针、网络/浏览器、设备、虚拟化或私有材料操作。结果为 **5 retain、4 narrow**。

共享反证：现有 session/generation/seq、取消 epoch、同一进程租约、resumed Activity 交接、失联保护和暂停恢复门禁仍有效（`SessionController.kt:224–298,315–348`；`GameActivity.kt:74–101`；`bootstrap.c:79–105`）。OPT-50/51 的后台库校验与下一帧封面交接确实存在（`GameProcessService.kt:41–57`；`HallApp.kt:111–115`），不作为历史缺失重报。公开双原创与独立私有实验边界按 ADR 0013:3–9。

**RUN-03-F1 — retain。** S08 只读通用 launchMessage（`HallApp.kt:403–410`），开始时置“正在检查游戏与设备”；接收原生 phase 只更新持久 session/诊断，没有映射显示阶段（`SessionController.kt:173–174,253–282`）。两原创 start 仅发 validating→runtime_entered，未发 loading_modules/preparing_graphics（2048 `game.c:249–260`；Fifteen `game.c:253–264`），但它们的事件仍带会话、代次、序号；私有 legacy adapter 的 loading_modules（`hall_adapter.c:126–133`）不能供应公开模块或补 UI 绑定。保留真实阶段展示缺口，不要求用计时器编造阶段；阶段多久/玩家是否实际看见某次闪过未验证。依据 RUN-03.01:749。

**RUN-03-F2 — narrow。** 静态 sensorLandscape 属于专用、认证后的 :game NativeActivity，而不是大厅准备页（Manifest:13–21；GameActivity:45–65），这是“实际运行窗口已经 handoff”的重要反证；大厅/hash/封面处理保持竖屏。剩余可确认事实是 controller 在文件 PREPARED 后 startActivity（controller:230–251；service:48–57），而模块 dlopen/identity/start 仍在该 Activity 的 bootstrap onCreate（`bootstrap.c:187–196`）；两原创 runtime_entered 甚至先于 pthread_create（2048:260；Fifteen:264），其名称不能证明窗口及执行循环都已接管。若采用工程 §03:55 的严格窗口＋执行循环定义，未见由该事实触发的横屏请求门禁；若以专用运行 Activity 接管为边界，早于 loop 的声明本身不足以证明违规。故收窄为**请求/执行顺序与边界解释问题**，不报告已观察到提前旋转、时长或 ANR；first_frame 与 interactive 的独立实现保留（2048:100–103,177–178；Fifteen:102–104,184–185）。

**RUN-03-F3 — retain。** connect 后存在 60 秒无 PREPARED/心跳 watchdog（controller:124–136；SessionWatchdog:3–5），但 preflight 在 connect 前（controller:178–220），无独立 15 秒检查/120 秒初始化/经声明至 600 秒图形期限；服务 main handler 每 10 秒按 context 非空发心跳，并不证明原生阶段推进（service:93–95）。因此仅当检查超过默认期限、或原生工作停止推进而服务仍响应时，活心跳不能提供阶段超时的等待/取消/帮助组合；通用取消、重连、确认强退以及 10 秒正常退出选择已存在（HallApp:408–410；GameActivity:110–117），HTTP 也有 20/30 秒连接/读写限制（Api:55），不能说完全无超时/无取消。静态阶段期限缺口不是已复现卡死或 ANR。依据 RUN-03.03:751、defaults:60–66、工程 §03:84。

**RUN-04-F1 — narrow。** S17 对两原创仍显示“触屏手柄/显示屏幕上的操作按钮”，保存 touch_controls，并在启动转换为 settings.txt overlay=（HallApp:329–336；controller:201–215）；两原创只消费 settings_json 的 audio 字段，布局和侧按钮固定在 render/input 内（2048:161–202,249–260；Fifteen:168–210,253–264），没有 overlay/layout 文件消费者。legacy 则已有默认表、分离用户覆盖、编辑草稿、opacity、按 settings_root 存储（front_android:75–110,276–284,642–665,1194；hall_adapter:115），否定“整个项目没有布局实现”。保留**公开槽位的无效 pad 选项及未连接的可调整布局能力**；不要求直触拼图增加摇杆/复合游戏动作，也不把直触本身判为错误。公开可用控制到底需要哪些编辑能力由规范反证确认；S17 的未支持选项约束见页面规格:260–263，RUN-04.01/.03:765,767。

**RUN-04-F2 — retain。** 两原创将 ACTION_DOWN 的 index 0 坐标保存成 origin，只在最终 ACTION_UP 取当时 index 0 计算位移，未保存 pointer ID，POINTER_DOWN/POINTER_UP 不结束或转移 ownership（2048:180–202；Fifteen:187–210）。在未触发 CANCEL/暂停 epoch 的 A down→B pointer down→A pointer up→B up 序列中，最后比较 B 坐标与 A 原点；若两指静止但分离超过 32 且方向合法，会调用 move。这不是“必须给拼图提供双摇杆”，而是同一手势被另一指结束。CANCEL/旧输入 cutoff 控制真实存在；legacy 的逐 ID arm/lift/control ownership（front_android:829–875）不在公开 InputQueue 路径上，不能作为其反证。仅源码推导，未执行手势或观察棋盘；依据 RUN-04.02:766。

**RUN-04-F3 — narrow。** Bootstrap 已转发 resize/redraw/config（bootstrap:98–105,174–178），但两原创注册表未提供这些回调；render 仅 dirty 时更新 board_*，成功 post 后清 dirty，loop 又先处理 input 再 render（2048:161–177,191–229,257–258；Fifteen:168–184,198–237,261–262）。因此限定为**原窗口原地变尺寸、dirty=0，且未发生 window-created/onResume/其他游戏失效**：几何仍旧，Fifteen 点格与两游戏侧按钮命中可使用旧范围。单纯方向滑动主要取位移，不应一起宣称失准；常见 surface 重建/恢复回调会置 dirty，是有效反证。实际 OS 是否交付这种路径、旧图如何合成及可见误触未测，不扩大成所有旋转失败。legacy 每次触控读取当前 W/H（front_android:829–830），也不受相同缓存路径影响。依据 RUN-04.02:766、工程 §02:46–48。

**RUN-04-F4 — narrow。** 在 runtime Java/native/原生模块/legacy overlay 的定向检索未见 WindowInsets、contentRect、cutout/gesture exclusion 输入；GameActivity:45–69 与 bootstrap:174–185 没有相应桥接，legacy ov_box/ov_drag_pos 只接整窗 W/H（overlay_layout.h:42–56），Fifteen 也按整 buffer 放置（:168–182）。但既有 normalized/density 尺寸、整窗边缘 clamp（front_android:269–301）及 Android 自身可能已裁剪窗口，足以否定“必然遮挡”“全用绝对像素”的说法。只保留**系统交给运行层的窗口确实包含保留区、且控制落入其中时，应用没有系统来源的合法替代位置**的条件风险。未读平台 WindowManager/cutout 实现或测任何系统导航模式；依据 RUN-04.02/.04:766–768、S09:148–150。

**RUN-04-F5 — retain（仅 legacy 编辑器）。** ed_close(save) 先将 g_cust[1] 草稿复制为有效 g_cust[0] 并关闭 editor，再调用 void settings_save，无条件记录 saved（front_android:648–665）；settings_save 的 .new 打开失败只日志返回，fprintf/fclose/rename 返回值未检查（:101–110）。所以明确的 writer 失败不会保持可重试编辑状态或向 caller 回报失败，本次内存布局可变但重启仍读旧文件；不能把此点说成一般拖动就持久化草稿——分离草稿、取消/丢弃确认、重置和尺寸范围都存在（:642–667）。触发须使用该 legacy host 的已有 editor 且写入失败，不是公开原创执行路径；未执行 I/O 故障，不宣称实际丢设置。依据 RUN-04.03:767、INT-01:469、工程 §02:54。

**RUN-09-F1 — retain（优化，非规则违规）。** 两原创只把 render/input 和声样值按 paused 门禁；活着且被调度的 loop 仍 update_audio/处理队列/usleep(16000)，音频启用时 update_audio 无 paused 条件，可恢复/启动流，而 sound 在暂停时清 remaining 并输出零、返回 CONTINUE（2048:106–150,204–229；Fifteen:113–157,212–237）。Java/Bootstrap 的焦点/生命周期/用户确认恢复，以及 epoch/cutoff 清旧输入都保留；声音路由错误只交换 atomics，stop/close 留在控制线程。保留事件唤醒暂停循环/控制线程停启静音流的评估项，绝不改称有声泄露、实测后台播放、CPU/功耗/温升问题或节能收益；规则没有要求销毁静音流。真实暂停调度和恢复/路由/退出行为待设备验证，不能以用户暂缓当新增缺陷。依据 RUN-09:839–845、工程 §03:76–78。

检索记录见 JSON：阶段/超时/方向、public settings consumer、pointer ownership、resize dirty、系统 safe-region、writer 返回路径均已定位；只把实际读取的调用链作为证据。未进一步审计平台窗口时序、驱动/音频实现或任意新游戏执行能力。
