> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# B · CAT-02 独立规范反证

源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。视角：specification。仅读取指定候选、规范和用于反证的直接源码；未读 B-code 或其他反证。路径相对 `E:\dev\sandbox\游戏移植\nx2android`。

| 候选 | 处置 | 保留的边界 |
| --- | --- | --- |
| CAT-02-F1 | retain | 明确 NFKC 未实现；本地搜索未去空白/匹配登记别名。 |
| CAT-02-F2 | narrow | 本地搜索集合遗漏未结束任务；完全不可见需排除收藏展示。 |
| CAT-02-F3 | narrow | S02 未显示分页失败与恢复提示；已有同查询重新提交的首段刷新。 |
| CAT-02-F4 | narrow | S02 缺少筛选后无可见项的空态；手动清筛选与返回均存在。 |

ADR 0013 保留全部需求身份并要求投影/快照优化保持权威语义（`:5-7,17`）；ADR 0014 保留游标绑定和已有快照、只改变共享与回收约束（`:21`）；ADR 0015 增加搜索字段标签，未取消本组搜索行为（`:19`）。OPT-09、30、54 的投影、快照和搜索键盘动作分别已存在，不重报历史缺失，也不视其为设备验收。

## CAT-02-F1 · retain

> 查询做 Unicode NFKC、首尾去空白和拉丁字符不区分大小写；中文别名显式维护。
> — `docs/product/产品需求细则.md:180`；`docs/product/data/requirements.json:369`

这不是从“归一化”泛词推断 NFKC。主陈述支持名称/英文名/中文别名，`.03` 与 S02 将全目录、我的游戏定义为独立搜索范围，没有降低本地匹配语义。S07 明确其搜索仅本地库，故不能以页签名称不同豁免（细则 `:174-183`；设计 `03-screen-specs.md:123-125,297`）。

直接读到在线 q 已 `strip().casefold()`（`services/catalog/app.py:224-228`），投影已含登记 aliases（`services/catalog/db.py:130-142`），SQL 用该投影匹配（`catalogue_query.py:35-41`）；它们没有 NFKC。本地入口只比较 `name.contains(libraryQuery,true)`，SearchField 只截 64 字符（`HallApp.kt:231-238,475`），没有去空白或取 aliases。

反证已排除“服务没有别名数据”：两种 summary 都返回 aliases（`app.py:171-177`、`catalogue_query.py:115-123`），客户端缓存完整 summary（`HallRepository.kt:208`）。因此保留原缺口，同时禁止写成线上没有大小写/去空白/别名支持。

前提是不同 NFKC 等价形式未被另一个直接匹配别名覆盖；本地例需已安装记录及仅去空白/别名比较才命中。没有读取实际内容或执行查询证明当前公开游戏已触发；不扩展为拼音、模糊搜索或任意新游戏支持。

## CAT-02-F2 · narrow

> 区分全目录搜索与我的游戏范围；本地范围包含已安装和本人的未结束任务。
> — `docs/product/产品需求细则.md:182`；`requirements.json:377`

未结束任务是明确集合要求。S07 主卡/继续按钮必须绑定有效安装，不会取消本地搜索的任务范围；S02 与 S07 分别规定范围及 searchLibrary（`页面与交互验收规格.md:50-55,120-125`；设计 `:123-125,293-303`）。P0 一个默认本地档案已明确（`05-data-state.md:31`），不另生多玩家问题。

`HallApp.kt:231-253` 的搜索集合只含 activeRelease 非空。**但** `:248-250` 独立显示未安装的收藏游戏，并未按查询过滤。因此，断言 task-only 游戏在页面完全无行，应补 `favorite=false`；保留核心“任务未进入搜索集合”，不宣称所有此类游戏都不可见。前提还包括匹配缓存名称、本人未结束任务、无激活版。

下载中心仍可展示/管理任务（`HallApp.kt:253,589-607`；持久 task Flow 为 `MainActivity.kt:35-37`、`Database.kt:30-40`）。缺口不是任务丢失、全 App 无入口，也不要求把下载中内容伪装成可继续游戏。

## CAT-02-F3 · narrow

> 游标过期允许刷新首段并去重，保留查询与选择；无结果提供清除筛选和返回。
> — `docs/product/产品需求细则.md:183`；`requirements.json:381`

此文不要求自动刷新或固定组件。**已有手动首段刷新**：S02 搜索箭头/键盘 Search 重新提交同 query/genre（`HallApp.kt:263,475`）→ `HallViewModel.refresh` 默认 more=false（`MainActivity.kt:68`）→ requestCursor 保持 null、不发旧 cursor，成功替换首段；只有 more 才取旧 cursor、append 并去重（`HallRepository.kt:169-218`）。故不能报成“没有游标恢复能力”。

可保留的是 **S02 未呈现失败与恢复指引**：设计要求“网络失败保留输入与旧结果，明确重试”及“失败转原因与重试”（`03-screen-specs.md:131,137`），CURSOR_EXPIRED 契约为用户“刷新结果”（`errors.json:33-39`）。服务静态分支会拒绝过期 cursor（`app.py:230-255`），客户端错误仅存 catalogueError（`HallRepository.kt:218`），S02 `HallApp.kt:261-269` 不消费它。全局提示消费的是另一 notice，refresh 也未走 perform 的 notice 捕获（`MainActivity.kt:57,68`；`HallApp.kt:402`）。

范围限定：旧结果/next cursor 非空，cursor 已到期且请求仍为当前 revision，用户停留 S02。再次按“加载更多”会继续旧 cursor；重新提交搜索可恢复。同绑定失败保留结果/查询、发现页重试和网络恢复页均已有（`HallApp.kt:125-129,217-229,382-388`）。没有 HTTP/过期时序实测，也未发现重复页或数据损坏。

## CAT-02-F4 · narrow

`.04` 要求可清筛选及返回；S02 空态描述进一步要求表达当前条件没有内容，并保留查询（`03-screen-specs.md:119-137`；`state-contracts.json:58-72`）。

源码用 raw catalogue 是否为空决定 Empty，真正行集合却是 visibleCatalogue（`HallApp.kt:143-150,261-269`）。当前者非空而后者为空时，S02 没有对应空态说明/引导。此窄缺口成立；明确例可限于 installed 筛选且本地无任何 activeRelease。

同时，S02 始终保留“全部状态”和“全部类型”（`HallApp.kt:264-265,476-477`）及返回来源（`:153-154,189-200`）。规范未规定独立固定文案或一键按钮，故不能称筛选无法清除、不能返回或无恢复路径。raw-empty 已有清除提示，发现页也处理了 visible-empty（`:224,266`）。

有后续页时只证明当前可见集合为空，不等于全站零匹配、数据漏失或分页错误。本反证不展开 CAT-03 服务端筛选问题，也不新增 raw-empty 按钮其他细节。

## 搜索记录与限制

- `rg -n 'NFKC|nfkc' services/catalog android/app/src/main -g '*.py' -g '*.kt'`：0 hits、exit 1。扩展 `NFKC|casefold|search_text|alias|aliases|normalize` 命中上述服务查询/投影/summary；路径 NFC 不被当作搜索归一化。
- `rg -n 'networkError|catalogueError' HallApp.kt HallRepository.kt`：HallApp `:93` 读取，显示消费者只有 discover `:221,223,229` 及 network-error `:384`；S02 body 已直接逐行读取。
- 规范先查中文/小写游标词，未命中 ADR 后再用 `rg -ni 'NFKC|search|alias|query|cursor|empty|filter|unfinished|local' docs/engineering/decisions -g '*.md'`；命中 ADR0005/0012/0014/0015 等，再结合已读 ADR0013–0015 正文，没有找到取消本组行为的决策。

精确引用对象及逐项前提/反证/未验证范围见 `B-spec.json`。仅写 B-spec 两份文件；未修改 APP-04、程序、规范、测试、账本、Git 或其他输出。未运行测试、探针、构建、网络、浏览器、设备、虚拟化或私密输入操作。没有重新审核所有服务授权、Compose 内部或原生被调链，也不把用户暂缓的手机/部署门槛升级为代码缺失。
