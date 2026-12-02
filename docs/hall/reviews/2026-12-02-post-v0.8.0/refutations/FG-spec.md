> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# FG 组独立规范反证

源码 `e0de62874c0b531a95901fbffb4ae9bc220d6264`；SPECIFICATION 视角。9 项候选中 **4 项 retain、5 项 narrow**；retain 包含一项仅保留成本优化的 RUN-09-F1。未读取 FG-code 或其他反证，未执行测试、状态探针、网络、浏览器、设备、虚拟化、签名或私人材料操作。公开范围按 ADR0013 为原创 2048/Fifteen；真机/部署暂缓不是代码缺口。以下引用以仓库根为基准，完整引用、前提与搜索记录见 JSON。

**RUN-03-F1 — retain。** RUN-03.01 明确要求竖屏显示检查、模块加载、图形准备，并要求事件携带会话/顺序号（`产品需求细则.md:L749`；`03-runtime-integration.md:L43-L55`）。实际 UI 使用通用说明，接收器更新 session phase 却不据此更新启动消息，两个公开模块也未生产 loading_modules/preparing_graphics（`HallApp.kt:L403-L408`；`SessionController.kt:L173-L174,L253-L282`；`2048/game.c:L249-L260`；`fifteen/game.c:L253-L264`）。事件元数据和鉴权顺序保护已存在，不能列为缺失。软件渲染的某阶段可能很短；修复应绑定真实工作，不能添加假进度或人为延时。本轮未测阶段显示时长。

**RUN-03-F2 — narrow。** 边界是“运行窗口接管”，**不是 first_frame**；不能增加等待首帧后才能横屏的要求（`产品需求细则.md:L743-L750`；`页面与交互验收规格.md:L134-L150`）。ADR0015:L17 明确保留后台库校验、认证 Activity 交接及封面释放；它没有另定义 runtime_entered。仍在的工程契约 L55 将该事件定义为窗口与执行循环接管，两个原创模块却在 pthread_create 前发送它（`2048/game.c:L260`；`fifteen/game.c:L264`）。可保留接管事件与调用顺序的窄问题；**仅凭 manifest sensorLandscape 或“尚未首帧”不能独立证明实际交接窗口提前横屏**。PREPARED/生命周期/取消/封面交接保护均存在（`GameProcessService.kt:L48-L57`；`SessionController.kt:L230-L251`）；实际旋转与接管时间未观察，勿把该候选扩大为无条件方向故障。

**RUN-03-F3 — retain。** 阶段超时的等待/取消/帮助是明确要求，默认值把检查 15 秒、启动 120 秒、图形上限 600 秒与无心跳 60 秒分别列出（`产品需求细则.md:L751`；`defaults.json:L60-L66`；`03-runtime-integration.md:L84`）。当前计时器在 connect 后启动，只检查连接/最后心跳；服务在 context 存在时持续发心跳，不能据此证明阶段有进展（`SessionController.kt:L106-L136,L176-L222`；`SessionWatchdog.kt:L3-L5`；`GameProcessService.kt:L93-L95`）。保留慢 preflight/活心跳停阶段的截止时间及帮助缺口；无心跳告警、普通取消、重连、强退、10 秒退出等待与 epoch/nonce/租约保护已存在。未复现任何挂起，底层单次 I/O 超时不等同整个阶段截止时间。

**RUN-04-F1 — narrow。** S17 明确要求按能力显示，未支持选项不显示伪开关，无支持选项使用游戏默认（`页面与交互验收规格.md:L260-L263`；`03-screen-specs.md:L611-L619`）。保留的是公开拼图仍显示 touch_controls 开关，而模块只消费 audio 设置、无对应开关消费者（`HallApp.kt:L329-L336`；`SessionController.kt:L201-L215`；`2048/game.c:L249-L260`；`fifteen/game.c:L253-L264`）。**不能由此要求直触棋盘增加虚拟摇杆或把游戏棋盘做成手柄布局编辑器**。RUN-04 的草稿/应用/取消要求仍约束真正支持的覆盖手柄编辑；旧 host 确有消费者及独立草稿（`front_android.c:L81-L110,L636-L665`）。隐藏不适用开关可以是这两款游戏正确的能力分流。未测设置回环。

**RUN-04-F2 — retain。** 这是直触手势的指针所有权问题，不依赖“同时移动+动作”的虚拟手柄机制。两款 handler 记录首个 index 0 DOWN，忽略 POINTER_UP 所有权，在最后 index 0 UP 与原点作差，因此 A DOWN、B DOWN、A UP、B UP 的静止双指序列可把不同指头的位置配成滑动（`2048/game.c:L191-L202`；`fifteen/game.c:L198-L210`；规范 `产品需求细则.md:L766`）。成立还需没有 CANCEL/生命周期 epoch 重置、间距超过 32px、所得方向对棋盘合法。现有 CANCEL、暂停、时间截断、旧按键与 epoch 清理不能否定这个不中断序列，但必须计入反证（两文件 L180-L185/L223-L229、L187-L192/L231-L237）。未执行输入或状态探针，不宣称全部多点触控都错。

**RUN-04-F3 — narrow。** 只保留实际尺寸**原地改变且没有重建、恢复或其他 dirty 失效**的条件。桥接层有 resize/redraw/config 转发，公开模块未注册对应处理，board 几何只在 dirty render 内计算（`bootstrap.c:L96-L105`；`2048/game.c:L161-L177,L204-L229,L257-L258`；`fifteen/game.c:L168-L184,L212-L237,L261-L262`）；规范要求实际 Surface 尺寸更新渲染/触控（`产品需求细则.md:L766`；`02-android-client.md:L46-L48`）。create/resume/合法操作本来就会置 dirty，平台若重建或恢复窗口则避开这条路径。实际点击错位还依赖平台的输入/合成缩放没有补偿；未做窗口、旋转或 hit-test 检查，不能写成每次旋转必错。

**RUN-04-F4 — narrow。** 系统安全区要求真实存在（`产品需求细则.md:L766-L768`；`页面与交互验收规格.md:L148-L150`），但平台若已提供安全裁剪窗口，不必再额外读取一套 Insets 才能合规。所查 Activity/bridge/公开几何/旧 overlay 无显式 safe/cutout/gesture 输入，使用整窗尺寸（`GameActivity.kt:L45-L69`；`bootstrap.c:L174-L178`；`overlay_layout.h:L28-L56`；`fifteen/game.c:L168-L182`）。因此仅保留**运行窗口确实包含保留区域、影响控件且平台未先裁剪**的集成风险。归一化位置、密度/窗口比例缩放和边缘夹取已存在，不能写成所有手机用同一绝对像素布局；未观察真实遮挡。

**RUN-04-F5 — narrow。** 写入失败保留草稿是 INT-01 的明确要求（`页面与交互验收规格.md:L469`；`02-android-client.md:L54`）。实际 host 菜单 OVM_EDIT→ed_open→OVE_SAVE→ed_close(1) 先提升草稿并关编辑，再调用无结果 writer；打开失败只记日志，close/rename 也不检查，随后输出 saved（`front_android.c:L101-L110,L455-L464,L648-L665`）。问题限定于**真正调用旧编辑器的模块及设置写入失败**；公开 2048/Fifteen 不走这条路径。独立草稿、取消/丢弃、尺寸界限和临时 rename 均已有，不能报告“拖动通常直接持久化”。未注入失败、修改设置或验证重启。

**RUN-09-F1 — retain，仅成本优化。** 规范要求暂停画面、声音、输入并释放旧按键，没有要求销毁 AAudio 流或禁止每次维护唤醒（`产品需求细则.md:L839-L845`；`03-runtime-integration.md:L76-L78`）。源码确实在暂停后仍 usleep(16000) 轮询、处理队列/音频维护，启用声音时可重开输出流，但暂停回调输出为零，render/input 有门控及 epoch/cutoff 清理（`2048/game.c:L106-L150,L180-L229`；`fifteen/game.c:L113-L157,L187-L237`）。焦点、路由中断和用户确认 gate 已存在（`GameActivity.kt:L28-L43,L74-L101`；`PlaybackGate.kt:L3-L16`），错误回调只交换原子状态，关闭/重开在控制线程。保留事件唤醒/暂停输出的优化方向，不称规则违例、漏音或已测 CPU/功耗/发热回归，也不把关闭流移入错误回调。

精确搜索包括：phase/deadline/message（controller/watchdog/service/两原创）、orientation/runtime_entered（runtime 与 ADR0013–15）、touch_controls/settings/layout/pointer（两原创）、resize/redraw/config callbacks（原创及 bootstrap）、Insets/cutout/safe-area（runtime/bridge/原创/overlay/host）与 ed_open/ed_close/settings_save（host）。零命中仅用于这些已列作用域，不推断 Android 框架没有安全裁剪或外部组件没有超时。
