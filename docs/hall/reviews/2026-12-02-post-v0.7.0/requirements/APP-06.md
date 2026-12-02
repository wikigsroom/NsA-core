# APP-06 · 中文暗色、方向与适配复核

固定源码：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`。仅检查 APP-06.01–.04 及必要生产调用链；结构化证据见 [APP-06.json](APP-06.json)。结论是源码符合性判断，不是当前 APK 的验收。

| 规则 | 源码结论 | 范围与限制 |
| --- | --- | --- |
| APP-06.01 | implemented | 中文暗色、定稿主色、固定根入口顺序、520dp 框架及 16/24dp 边距已有实现；不据此声称 32 页视觉逐项通过。 |
| APP-06.02 | implemented | 非游戏与启动检查在 portrait MainActivity；有效准备完成后进入独立的 sensorLandscape GameActivity，暂停/退出留在运行边界，结束回大厅。实际旋转和系统大屏覆盖未测。 |
| APP-06.03 | partial | 最小目标、sp 文字、字体降列、完整欢迎页滚动及进度/错误文字均存在；共用搜索字段缺少定稿要求的持续标签，见 F01。200% 布局和 TalkBack 未实测。 |
| APP-06.04 | implemented | edge-to-edge、adjustResize、Scaffold padding、有限宽度/边距、滚动与字体分支已接入；IME、安全区及强制宽窗口的实际可达性仍需设备验证。 |

四条实际链路：

1. **界面与导航：**`MainActivity.onCreate:89–107 → HallApp:75–101/169–185 → 根导航:172–175 → discover/library/downloads/settings:197–240`。界面使用同一暗色 Palette；偏好默认 `zh-CN`（Preferences:13），服务错误使用中文映射/默认提示（Api:145–150）。卡片通过 Featured/CompactGame/GameRow → CardSupport:524–533 输出类型及支持文字，OPT-24 已存在。
2. **方向边界：**`详情/库/安装页开始:139/220/263/276 → HallViewModel.launch:69–71 → SessionController.launch/beginLaunch:152–210 → HallRepository.preflightUnderOperationLock:355–372/createSession:335–341 → connect:102–119 → GameProcessService.PREPARE:37–44 → prepared/startPreparedActivity:213–231 → GameActivity.onCreate:46–69`。大厅检查、取消及失败提示仍由 MainActivity 承载；只有 GameActivity 声明 sensorLandscape（Manifest:13–18）。`pauseMenu/exitConfirmation:103–120 → native exit/CLOSED → SessionController.finish:295–328` 结束游戏进程并恢复原大厅。未把 first_frame/interactive 当作方向切换前提，也未把 NativeActivity 内模块启动阶段单独判为大厅提前旋转。
3. **触控与语义：**`Room flow → HallViewModel:35–40 → HallApp.collect:77–99 → Downloads:540–565 → TransferCard:567–605`，阶段、字节/百分比、失败及阻断都有 Text，动作经 transferAction:141 → HallViewModel.perform:57 → HallRepository.transferAction:274–288 操作同一任务。主/次按钮、设置/勾选行和筛选有 56/48/64/48dp 下限（445–457）；未关闭 Material3 的默认 48dp 交互下限。发现/库/搜索的 SearchField 调用（201、218、244）最终均到缺少持续字段标签的 455 行。
4. **响应布局：**`MainActivity.enableEdgeToEdge:92 + Manifest.adjustResize:13 → HallApp.Scaffold:171–179 → 根惰性列表/ScrollPage:427/Welcome:429–443 → 库字体降列:214–226/Featured 操作纵排:482–508`。内容框最大 520dp、600dp 起用 24dp，否则 16dp；欢迎页整体滚动，标题/导航已允许增长/换行。没有 app 级 Density/fontScale 替换或缩放上限。反馈、定义行、系统选择器及 IME 的实际表现仍待测。

**F01 · P2 · 搜索字段只提供占位说明，缺少持续字段标签**

定稿组件契约 `05-components-copy.md:13` 明确要求搜索框“明确可访问标签”“不只靠占位符做标签”。共用 `SearchField`（HallApp.kt:455）只向 OutlinedTextField 传入 `placeholder`，没有 `label` 或字段级用途语义；前导图标为装饰图标，末尾另一个 IconButton 的“搜索”是提交动作名。三个实际调用方也没有补字段标签或关联。

触发条件是输入非空查询，或恢复已有查询。占位说明不再显示时，应用未持续定义编辑框的搜索用途标签，与 C05 的明确约束不同。后果限定为字段标签契约缺口：不能将它扩大为已在某台设备观察到“无法搜索”或“TalkBack 完全不可用”。可让共用字段接收并呈现/关联稳定的搜索用途与范围标签；保留已有查询及提交按钮名称。

代码侧回读了三个入口、共用字段及父层，搜索整个主应用的 label/semantics/CompositionLocalProvider；其他表单已有 label，但搜索字段未获得补充。规范侧回读 APP-06.03、定稿 C05、无障碍表单语义及 ADR 0014，未发现允许只留占位符的例外。这两次回读由本文件同一审查者完成，不冒称作者外的独立反证。若后续作者外复核或精确 APK 语义树证明编辑控件在非空时已有稳定用途标签，应相应收窄或撤销 F01；原生朗读结果仍未验证。

旧缺口已按当前代码排除：OPT-24 的逐卡类型/支持文字、OPT-25 的 Welcome 完整滚动、OPT-26 的 520dp 框架与手机/平板边距均存在，没有重复报告旧版缺失。对没有显式 imePadding、InfoRow 仍左右排、反馈提交按钮固定 56dp、图标/标签可能重复朗读等源码形态，只保留测量问题，不推断已经发生裁切、遮挡或读屏失败。

本轮只读源文件、文档、既有测试及锁定 Material3 1.4.0 的缓存字节码；未执行测试/构建/应用、USB、浏览器、部署、Git 或虚拟化操作，未修改应用、设计及验收账本。NavigationRecoveryTest:17–29 仅覆盖设置/协调器重建，DeviceContractTest:14–26 仅覆盖设备能力线型；均不能证明字体/读屏验收。本文件不改变 AC-A05、CON-19 或当前四条 `unverified_current_candidate` 状态（requirement-acceptance.json:181–212）。

未检查其余 356 条规则的完整调用链、全部 32 页/73 状态的视觉效果、各游戏 HUD 与全平台运行表现。待用户恢复设备验收后，使用同一个精确 APK 验证 360/393/412/600dp、100/130/200% 字号、实际触控边界、非空搜索字段、IME/系统安全区、TalkBack/焦点及从运行返回来源的方向录像。当前真机与实际部署仍按用户指示暂缓。
