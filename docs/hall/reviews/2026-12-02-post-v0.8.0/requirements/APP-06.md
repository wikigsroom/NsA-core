> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## APP-06 — 中文暗色、方向、无障碍与适配

> 简体中文、清晰文字和适配手机/平板；所有非游戏页面默认竖屏，包括游戏详情、下载和启动准备，手机四入口导航置底；关键触控目标必须不少于 48dp；下载进度与错误不能只靠颜色表达，基础流程可被读屏识别。
> — `docs/product/data/requirements.json:208`；`docs/product/产品需求细则.md:107`

固定源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`，已以只读 `git rev-parse HEAD` 核对。仅检查 APP-06 的四条规则，以及相关定稿组件和实际 UI/方向调用链。结构化证据见同目录 `APP-06.json`。本文件不改变任何验收状态。

| 规则 | Verdict | 结论边界 |
| --- | --- | --- |
| APP-06.01 | implemented | 已接入中文暗色主题、定稿主要颜色/尺寸与固定顺序的根导航；不代表 32 页逐像素验收。 |
| APP-06.02 | implemented | 准备在竖屏大厅；当前会话准备完成后才进入横屏 Activity；取消、失联与退出均保留/回到大厅边界。 |
| APP-06.03 | implemented | 主要共享控件有 48/56/64dp 下限，进度/错误有真实文字，搜索持续标签已修复，保留系统字号和字体分支；实际触控与读屏未测。 |
| APP-06.04 | partial | 限宽、安全区接入、滚动与字体降列已实现；C06 筛选仍强制横向滚动，见 APP-06-F1。 |

后续实施约束优先于旧基线的“尚未实现”措辞。ADR 0013:3–7 保留公开原创 2048/Fifteen 与独立私有 BotW 实验范围；ADR 0014:15、0015:17–21 继续固定 D 设计并明确真机/部署暂缓。已确认而不重复报缺失：OPT-24 卡片类型/适配文字（`HallApp.kt:546–555`）、OPT-25 欢迎页整体滚动（449–463）、OPT-26 最大 520dp 框架、16/24dp 边距和两行导航（190–198）、OPT-54 持续搜索标签和 IME Search（475），以及 OPT-51 运行交接前卸载封面 composition（111–116、188、478–485）。

---

## APP-06.01 — 定稿主题与四入口

> 按定稿令牌实现简体中文暗色界面，四个根入口顺序固定为发现、我的游戏、下载、设置。
> — `docs/product/data/requirements.json:212`；`docs/product/产品需求细则.md:113`

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 实际大厅入口安装所选暗色主题，并以固定顺序呈现四个中文根入口；定稿颜色、常用尺寸和信息层级用于真实组件。定稿中文导航称“发现游戏”（`05-components-copy.md:59–62`、`02-android-client.md:7`），不是另一个入口或顺序变更。

**Where enforcement lives:** `MainActivity.kt:89–107` 安装 `HallApp`；`HallApp.kt:67–82` 定义并无条件安装暗色 Palette，背景 `#101317`、卡片 `#1B2128`、冰青 `#81D8DF`、正文/次要文字/错误和边框对应 `tokens.json:4–21`。`HallApp.kt:190–198` 仅在根路由显示按 discover/library/downloads/settings 枚举的 NavigationBar，使用中文图标名和可见文字；二级页使用返回图标。`styles.xml:2–9` 为大厅与游戏弹框配置暗色平台背景。

**Paths walked:**

- `MainActivity.onCreate:89–107 → HallApp:85–110 → HallTheme:77–82 → NavigationBar:190–195 → root branches:216–259`。
- `tokens.json:33–90 → PageHeading/PrimaryButton/SecondaryButton/SettingRow:448–468 → 实际首页/详情/设置调用`；已核对标题 28/36sp、按钮圆角/高度、卡片圆角和限宽，未将其他 Material 默认排版视为已逐像素验收。
- `HallApp:231–251 → Featured/CompactGame/GameRow:503–551`：类型、安装与适配是 Text，不烘焙在封面里；对应 OPT-24 的现有修正。

**Searched:**

- `^(class|data class|enum class|private (data class|enum class|fun)|fun |@Composable)|^object |fontScale|semantics|Screen|Root|SearchField|OutlinedTextField|clickable|size\(|height\(`，范围 `HallApp.kt`：定位唯一 HallApp/HallTheme 和共享组件；随后完整阅读该文件 1–809 行。
- `heading|liveRegion|stateDescription|semantics|contentDescription|LocalDensity|fontScale|CompositionLocalProvider|LocalMinimum|minimumInteractive`，范围 UI 与 `MainActivity.kt`：CompositionLocalProvider 仅提供封面/阻断状态，未发现另一个主题或系统字体替换入口；语义局限另列于末节。

**How the verdict was reached:** 固定导航顺序与主题根是真实入口的确定行为，不以设计截图或测试数量代替。未发现当前调用链绕过暗色根或重排四入口。候选 F1 针对筛选交互布局，不推导主题或根导航缺失。

**Open questions:** 32 页/73 状态的逐像素、所有默认 typography、对比度和实际渲染没有本轮图像证据；不宣称完整视觉验收。

---

## APP-06.02 — 竖屏准备与游戏横屏边界

> S00–S08、S12–S31 为竖屏；仅 S09–S11 表达游戏横屏边界，启动准备不提前旋转。
> — `docs/product/data/requirements.json:216`；`docs/product/产品需求细则.md:114`

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** 非游戏页、确认与启动检查属于竖屏大厅；横屏仅由明确的当前游戏会话进入运行窗口触发。取消、失败、退出不能凭迟到回调重新进入横屏。S17 的完整功能属于相应 RUN 规则，本次只检查已存在页面的方向，不能将其暂停来源功能视为已完成。

**Where enforcement lives:**

```xml
<!-- android/app/src/main/AndroidManifest.xml:13,16–18 -->
<activity android:name=".MainActivity" android:exported="true" android:screenOrientation="portrait" android:windowSoftInputMode="adjustResize">
<activity android:name=".runtime.GameActivity" android:exported="false" android:process=":game"
    android:screenOrientation="sensorLandscape" android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|density|uiMode"
    android:theme="@style/GameTheme" android:launchMode="singleTask">
```

`HallApp.kt:403–410` 的检查/取消/恢复弹框仍由 MainActivity 承载。`SessionController.kt:230–251` 在已准备、未取消、当前 session/generation/nonce 且来源 Activity resumed 时才打开 GameActivity；OPT-51 的封面卸载确认也是交接条件。`GameActivity.kt:45–68` 再次检查准备上下文；暂停和退出确认由该 Activity 自身承载（102–119）。

**Paths walked:**

- `HallApp.startGame:156–159 / library:239 / detail:282 / install:295 → HallViewModel.launch:69–72 → SessionController.launch:157–175 → beginLaunch:176–223 → connect:106–137 → GameProcessService.PREPARE:41–70 → PreparedNativeLibrary.prepare:29–43 → PREPARED → prepared:240–251 → startPreparedActivity:230–238 → HallApp:111–116 → completeHallHandoff:225–228 → GameActivity.onCreate:45–68`。实际哈希在服务准备线程；prepare 失败发 UNAVAILABLE 并回大厅提示，而不是启动横屏窗口。
- `HallApp 启动弹框:404–408 → cancel:287–299 → finish:315–349`；取消绑定 attempt epoch/重连类型，迟到 PREPARED 被当前状态守卫拦住。预检异常走同一 finish。
- `GameActivity.pauseMenu/exitConfirmation:102–119 → Protocol.CLOSED 或 exit_complete → SessionController:52–60 / 253–285 → finish:315–349`。结束只操作 :game 进程，保留竖屏 MainActivity；租约仍被占用时保留保护和解释，不虚称完成。
- `MainActivity.onResume:109–117 → attach:224 → startPreparedActivity`；`recover:62–104 → connect(reconnect=true) → prepared` 不主动重新进入游戏，待用户明确继续；`connectionLost:139–143` 区分租约释放与失联保护。

**Searched:**

- `startActivity|GameActivity|landscape|portrait|Orientation|launching|cancel|restore|handoff|completeHall|fun launch|Protocol.PREPARED|Protocol.CLOSED|recover\(`，范围 `SessionController.kt`：唯一运行 Activity 启动点为 236 行，随后完整阅读 1–351 行及游戏服务/Activity。
- `fontScale|Density\(|LocalMinimum|minimumInteractive|setRequestedOrientation|screenOrientation|requestedOrientation|FlowRow|horizontalScroll`，范围 `android/app/src/main`：方向只有 Manifest 的 portrait 与 sensorLandscape 两项；没有大厅浏览/下载路由的方向请求。

**How the verdict was reached:** Manifest 只是起点；实际走读了准备成功、失败、取消、重连、进程失联和结束路径。程序把横屏请求留在真正运行窗口，不把下载完成或封面点击当旋转条件。系统可能忽略大屏方向请求是规范已要求适配的条件，不据此报一个新的代码缺陷。

**Open questions:** 真机物理旋转、强制宽窗口、取消/退出转向和 Activity 配置变更没有执行或录像。原生 Surface、HUD、安全区和游戏输入内部不在本次四条 UI 规则的完整运行验证范围。

---

## APP-06.03 — 触控、文字语义与系统字号

> 主要触控区域至少 48dp，关键文本/进度/错误同时具备文字语义；覆盖 200% 系统字号。
> — `docs/product/data/requirements.json:220`；`docs/product/产品需求细则.md:115`

**Verdict:** implemented · confidence: high for inspected source controls; no device acceptance

**What this demands of an implementation:** 主要操作具备足够点击区域；任务进度、阶段和错误可通过文字理解；表单保留用途标签，文字随系统放大并通过滚动/布局增长保持使用，而非降低字号或关闭缩放。

**Where enforcement lives:** `HallApp.kt:465–477` 的主要/次要按钮为 min56/min48dp，设置行 min64dp、勾选行与目录筛选 min48dp、搜索框 min56dp。图标动作有返回/搜索等中文描述，装饰按钮图标为 null 描述。系统 Material3 控件保留框架默认交互与选中语义，没有应用级关闭最小触控目标的覆盖；本轮没有实测其边界。

持续搜索标签已修复：475 行 `label = { Text("搜索游戏") }`，占位内容独立为“输入名称或别名”，并带 `ImeAction.Search`/`KeyboardActions`。实际发现、库和搜索调用为 220、237、263 行；填入及恢复查询均使用同一实现，不能重复旧“只有 placeholder”的 F01。查询以 rememberSaveable 保留（126–129），目录恢复效果在 168–170 行接回。

**Paths walked:**

- `HallDao.transfers:37 → HallViewModel.transfers:36 → HallApp:90 → Downloads:589–614 → TransferCard:616–655`：任务阶段、字节/可信百分比、总量未知文字、速度/ETA、错误及 game_running 暂停原因分别用 Text（635–647），颜色是辅助。
- `TransferCard 动作:648–653 → HallApp.transferAction:160 → 取消确认:413 / HallViewModel.perform:57 → HallRepository.transferAction:322–336 → DAO pause/resume/cancel/cellular:45–48`：控件绑定同一任务 ID；错误通过 notice 弹框（402）回传。调度执行器未在本 APP-06 审查中重新审计。
- `Welcome:449–463 / ScrollPage:447 → 全体常规非游戏页`：整段内容与进入按钮可滚动；`library:233–245` 在 fontScale >1.6 时降至一列；`Featured:518–529` 在字体放大或可用宽度不足时将主要/管理操作纵排。
- `FeedbackForm:664–687 / UpdatePage:734–768 / RollbackPage:781–808 / OfflineNotices:21–49`：检查真实辅助页面的文字、字段标签、可见动作和滚动入口，未用样例页面代替。

**Searched:**

- `heading|liveRegion|stateDescription|semantics|contentDescription|LocalDensity|fontScale|CompositionLocalProvider|LocalMinimum|minimumInteractive`，范围 UI 与 MainActivity：显式 SwitchRow 内容名在 469 行；字号读取仅见库/Featured，未发现 Density/fontScale 替换或关闭系统缩放；其他语义由真实 Text/Material 控件提供。未把“无自定义 heading/liveRegion”直接推导成实机读屏失败。
- `APP-06|SearchField|字体|缩放|200|48|宽|orientation|PORTRAIT|LANDSCAPE|semantics|Search|label`，范围 `src/test`、`src/androidTest`：找到查询恢复与 Activity 重建相关覆盖；没有找到覆盖 SearchField 持续标签、200% 字号矩阵或触控边界的断言。仅阅读测试，不执行测试。

**How the verdict was reached:** 主要控件约束、真实文字与系统缩放接入存在；v0.8 标签修复已在三个调用方实际生效。200% 的完整可达性仍依赖设备证据，不能因用户暂缓该证据就新报一个代码故障。F1 单独指出有明确设计反例的筛选布局，不宣称所有大字流程已失败。

**Open questions:** Material 默认 IconButton/TextButton/Chip 的实际触控区域；TalkBack 的标题初始焦点、导航任务数合并朗读、弹框焦点恢复、CheckRow 嵌套点击的名称/状态关联、进度播报节奏未测。InfoRow（471）始终保留左右权重，反馈类别（665）始终单行、反馈提交按钮（676）固定 56dp；这些位置需纳入字号矩阵，当前未证明文字裁切或操作不可达，不升级为确定运行缺陷。

---

## APP-06.04 — 响应布局与系统窗口

> 安全区、输入法、平板和系统强制宽窗口使用响应布局；不能通过缩小字或关闭缩放完成验收。
> — `docs/product/data/requirements.json:224`；`docs/product/产品需求细则.md:116`

**Verdict:** partial · confidence: high

**What this demands of an implementation:** 使用系统窗口、安全区与键盘缩放结果，保留字号，按内容和窗口调整排列。定稿 C06 明确要求筛选标签可换行、无需横向强制拖动（`05-components-copy.md:14`；`data/components.json:38–42`）。

**Where enforcement lives:** `MainActivity.kt:92` 使用 edge-to-edge；Manifest:13 使用 adjustResize；`HallApp.kt:190–198` 将 Scaffold 的 padding 应用于内容，最大 520dp 并居中，600dp 起 24dp 边距，否则 16dp。页面垂直滚动和字体降列路径见上一节。导航有实际 bottomBar 布局空间；源码没有 app 级关闭字体缩放的提供器。但 C06 两个生产组件在 476–477 行无条件使用 `Row(Modifier.horizontalScroll(...))`，没有按字体/宽度换行的分支。

**Paths walked:**

- `MainActivity:89–107 → HallApp.Scaffold:190–198 → root LazyColumn:217–251 / Downloads:600–614 / ScrollPage:447 / Welcome:449–463`：系统 padding 和内容限宽进入真实页面。
- `发现页:222、226 → CatalogueFilters/GenreChips:476–477`；`搜索页:264–265 → 同一组件`。父级 LazyColumn/ScrollPage 只做纵向滚动，不替子 Row 换行；两行在任何宽度/字号仍是横向单行。
- `SearchField:475 → IME Search/单行输入`；`MainActivity:13/92 + ScrollPage:447 → FeedbackForm:664–676`。这些是接入路径，不是已经测得的键盘可达性结论。
- `rememberSaveable:121–138 / SaveableStateProvider:215 → 各路由与输入状态`；运行返回原 Activity 而不是另建横屏大厅，设备强制窗口重排的实际效果未验证。

**Searched:**

- `fontScale|Density\(|LocalMinimum|minimumInteractive|setRequestedOrientation|screenOrientation|requestedOrientation|FlowRow|horizontalScroll`，范围 `android/app/src/main`：只找到库/Featured 的字号分支、两项 Manifest 方向和筛选两个 horizontalScroll；没有 FlowRow 或筛选降行分支。
- `C06|label|search|wrap|selected|no.*scroll`，范围 `data/components.json` 和原型 app.js：机器设计源 C06:38–42 再次规定“标签可换行，无横向强制拖动”。没有找到后续 ADR 为横向滚动筛选增加例外。

**How the verdict was reached:** 不是 absent：真实响应框架、滚动、限宽与字号分支已落地。不是 implemented：两个真实入口复用的筛选组与明确冻结的组件交互要求相反。这个结论只需要静态结构，不依赖声称某手机上已经裁切。

**Open questions:** 见候选 F1 和总体未验证范围；没有执行窗口/IME/平板/字体截图。

---

## APP-06-F1 — 发现与搜索筛选仍强制横向滚动

**Category:** code_gap · **Rule:** APP-06.04 · **Confidence:** high for static divergence, runtime impact unmeasured

**Concrete trigger and observable result:** 打开发现或搜索，在可用宽度不足以放下五个类型或四个状态筛选时，触控用户需横向移动该筛选行才能找到末尾选项；系统字号放大不改变它的单行滚动结构。源码确定的是“不换行、仍横向滚动”，没有本轮实测截图或 TalkBack 不可达的结论。

**Evidence:** `HallApp.kt:476–477` 的两个组件均为无条件 `Row(Modifier.horizontalScroll(...))`；`222/226/264–265` 是真实调用方。与 `05-components-copy.md:14` 及机器源 `data/components.json:38–42` 的“标签可换行，无横向强制拖动”冲突。`产品需求细则.md:5` 将定稿设计纳入共同实施约束；ADR 0014:15 保持冻结设计，0015 未放宽此项。

**Consequence and preconditions:** 选项总宽度超过窗口内容宽度时，缺少可换行的可见选择布局，增加横向手势与找选项成本。并不意味着筛选完全不能操作、关键主按钮被遮挡或读屏无法访问。

**Counterevidence:** FilterChip 保留中文可见标签、selected 参数和 48dp 最小高度；横向滚动容器可以提供滚动途径。全局限宽、欢迎页滚动、卡片降列和 Featured 纵排均存在，故不报“没有适配”或“关闭系统缩放”。这些控制没有使该 Row 换行，也不是 C06 的例外。

**Suggested fix:** 将共享筛选组改为保留 48dp 目标/8dp 间距的可换行布局，保持当前选择与回调身份。后续获准设备验收时，在 360/393/412/600dp、100/130/200% 字号检查所有选项可见、选中语义和手柄/键盘焦点。静态偏差不需要执行探针才能确认；实际改善幅度需设备验证。

---

## 覆盖、反证与未验证范围

本轮完整阅读 `HallApp.kt`、`MainActivity.kt`、`SessionController.kt`、`GameProcessService.kt`、`GameActivity.kt`、`PreparedNativeLibrary.kt`、`OfflineNotices.kt`；读取 DAO UI 投影/命令、transferAction，以及定稿令牌、导航、无障碍和组件契约。页面设计读取 32 页方向索引、S00–S02、S07–S12、S17–S18；其余页面在 HallApp 的实现入口均读过，但未做全页视觉对照。文档和源码的自我反证只用于收窄候选，不冒称作者外独立反证。

`NavigationRecoveryTest.kt:17–29` 只检验设置页/协调器在 Activity 重建后保留；`DeviceContractTest.kt:14–26` 只检验设备能力线型；`DevelopmentRoundTest.kt:26–35` 检验失败搜索上下文恢复。这些测试不是当前 200% 字号、读屏或方向真机验收。本轮没有运行测试、构建、程序、设备或探针。

未继续展开的委托边界：HallRepository 的完整预检/安装/对账、SaveManager 的存档恢复、TransferScheduling 的执行与重试、Material3/Compose 的平台语义/尺寸内部以及原生 Surface/HUD。已经读取其相关调用点，未以未读内部宣称全链功能通过。这些独立业务要求不从 APP-06 外推。

未进行网络、浏览器、Docker、WSL、VM、模拟器、USB/adb、签名实验；未触碰私有游戏、玩家数据、密钥或忽略的旧探针。仅新增本 APP-06 的两个审查文件。真机/部署仍遵循 ADR 0015:3 的用户暂缓决定；不将该门槛重复列为新代码 bug。APP-06 四条机器验收仍为 `unverified_current_candidate`（`docs/hall/data/requirement-acceptance.json:181–212`），本审查不修改 AC-A05。
