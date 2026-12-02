> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# A 组独立规范反证

源：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。结论：**4 retain，1 narrow**。只读规范和实际源文件；未读取其他反证输出，未运行测试、探针、网络、浏览器、设备或虚拟环境，仅写本组两个结果文件。

ADR0013:3–7 保留全部 P0；ADR0014:15 保留冻结 D；ADR0015:3、21 保留用户暂缓的设备/部署验收。这些是符合性结论，不是已测性能或实机严重度。完整路径、逐项条件与精确搜索见同名 JSON。

## APP-03-F1 — retain

最强反证是：探测只查系统属性而不创建逻辑 GPU device/加载游戏；初始化在后台，有可绘制的恢复进度和重试（ADR0003:13–24；`bootstrap.c:120–163`；`MainActivity.kt:43–57`；`HallApp.kt:209–212`）。因此不能写成主线程探测、白屏或已观测 ANR。

但 APP-03.03 明确要求探测有截止、先提供本地入口（`docs/product/产品需求细则.md:59–68`；设计 `03-screen-specs.md:57–63`）。首次 `graphics` 的同步调用仍先于 `ready`，导航/欢迎入口都在 `ready` 后（`DeviceCapabilities.kt:13–24`；`HallRepository.kt:116–118,147–165`；`HallApp.kt:190–215`）。若该调用实际迟延，本地入口同样等待；迟延发生率和时长未测。

ADR0007:19、数据章:105 要求保留恢复门控。修复不得跳过安装/会话/存档对账而放行陈旧记录；应拆开慢图形探测与必要本地恢复。OPT-50/51 只针对进入游戏交接（ADR0015:17），不能替代本项截止。

## APP-03-F2 — narrow

**保留“最低可恢复能力记录缺失”，删除“必须保存完整原始探测包、重启免重探或 S20 必须显示年龄”的扩大含义。** APP-03 要求保留结果及采集时间、App/系统版本；数据章把 `device_capability` 的 App/OS/GPU/driver/ABI、`probe_state`、`measured_at` 列为 Room 最小必需字段（`产品需求细则.md:59,68`；`docs/engineering/05-data-state.md:23–35`）。所以持久化并非凭空要求，但不必新增同名实体表；已接受的 namespaced facts 可以承载语义记录（ADR0007:23；`Database.kt:23–24,73–82`）。

默认首启把测量用于 SHA-256 身份，不能从哈希恢复采集元数据（`HallRepository.kt:116–130`；`security/CompatibilityCache.kt:7–11`）。在线上下文、可选诊断/统计不覆盖默认离线首次采集（`HallRepository.kt:283–286`；`Preferences.kt:13,18`；`UsageObservations.kt:49–71`；`HallApp.kt:691–700`）。S20 规范只列必要摘要/unknown/最近探测，未明确要求年龄 UI（`页面与交互验收规格.md:302–305`；设计:703–715）。

反证必须计入：进程内 lazy 保留结果，且 OPT-15/38 的精确身份哈希、系统 fingerprint 和事务失效已存在（`DeviceCapabilities.kt:13–29`；`CompatibilityCache.kt:7–17`；`HallRepository.kt:118–130`；ADR0015:11）。这不是旧可玩证据继续放行问题。

## APP-04-F1 — retain

**规范要求发起任务时说明通知用途，不要求下载时必弹系统权限，也不允许把授权变成下载前置。** 直接依据是 `产品需求细则.md:75–84`，尤其:81；S04 的空间/网络样例不是豁免（该文件:5；`页面与交互验收规格.md:78–83`）。

详情/游戏更新共享下载确认只列体积、空间、移动网络和实验风险，随后提交任务（`HallApp.kt:283–286,416–422`；`HallRepository.kt:293–310`）。S19/S25 已有通知解释和显式请求（`HallApp.kt:152,338–342,367–372`），应予承认，但它们不在首次发起任务的上下文。保留解释缺口；不附加每次重试重复弹窗、强制授权或调度越权结论。

## APP-04-F2 — retain

APP-04.04 单独主要约束永久拒绝与返回重读；更直接的覆盖依据是 S25 必须来自 Android 权限、通知渠道和系统真实结果（`页面与交互验收规格.md:372–375`；设计:864–879）。API31/32 确属支持范围（`defaults.json:5–8`；`android/app/build.gradle.kts:24–25`）。

S25 在 SDK<33 时无条件写“系统通知 已允许”，API33+ 只读 POST_NOTIFICATIONS；实际创建的 `downloads` 渠道没有状态展示（`HallApp.kt:367–372`；`HallApplication.kt:16–20`）。应用开关/渠道关闭是条件性场景，未在实机复现。API33+ 渠道关闭只支持“展示不完整”，不能写成运行时权限伪造。

反证是：API33+ 真正重组会读取真实权限，系统设置使用实际 package，回调来自系统（`HallApp.kt:152,369–371`）。`MainActivity.kt:109–116` 有恢复代码；不能从没有显式通知刷新就推定所有返回帧都陈旧。未发现调度越权证据。

## APP-06-F1 — retain

APP-06.04 本身不全面禁止横向滚动；成立依据是共同冻结设计以及 C06 明文的“标签可换行，无横向强制拖动”（`产品需求细则.md:5,113–116`；`05-components-copy.md:5–14`；`data/components.json:38–42`；ADR0014:15）。

发现/搜索使用同一组无条件 `Row(horizontalScroll)`（`HallApp.kt:222–226,261–265,476–477`）。当选项总宽超出内容区，契约偏离成立。可滚动、可见标签、selected、min48dp 均已存在；不能夸大为选项丢失、目标过小或 TalkBack 不可达（同:476–477）。限宽/边距、大字库降列及 OPT-54 搜索标签也已实现（同:198,233–234,475），但没有改变筛选组换行。

未测具体字号/窗口阈值、裁切、读屏或焦点结果；仍需后续获授权的实机矩阵（`02-android-client.md:62`）。

精确不存在性搜索记录在 JSON 的 S-ADR、S-CAP、S-CAP-CONSUMERS、S-NOTIFY；均限定给出的生产源码/规范范围，没有以全仓库未知命名或未来实现作绝对断言。
