> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## CAT-02 — 搜索、范围与分页恢复

> "支持名称、英文名、中文别名的搜索，大小写和首尾空格不影响结果；结果分页且可以重试，不重复或漏掉同一页内容。"
> — `docs/product/产品需求细则.md:174`；机器源 `docs/product/data/requirements.json:365`

**Verdict:** partial · confidence: high · source: `e0de62874c0b531a95901fbffb4ae9bc220d6264`

仅审 CAT-02 四规则。`AGENTS.md`、`CLAUDE.md`、产品/工程 README、S02 页面与设计规格、相关 API/数据契约及 ADR 0013–0015 已读；以后续实施决策为准。没有运行测试、探针、网络、浏览器或设备操作，没有修改程序和验收状态。

**共用实际路径：**

- 全目录：`HallApp.SearchField` → `HallViewModel.refresh` → `HallRepository.refresh` → `Api.request/send` → HTTP handler 的 `Platform.dispatch(listCatalogue)` → `snapshot_for/materialize` → `Record.search_text` → `page_entries/frozen_summary` → 兼容评价和本地支持覆写 → 按请求版本提交缓存/界面。
- 本地：`dao.games()/transfers()/installed()` → `HallViewModel` 三条 Flow → `HallApp` 的 `libraryQuery`/`installed`；搜索渲染没有合并 transfers。
- 恢复：`catalogue-intent` + `catalogue-context` → `restoreCatalogueContext` → `initialize` → UI 查询恢复；错误/取消走 `refresh` 的 catch/finally。

**已实现的反证：**OPT-09 的数据库冻结条目/有界读取、OPT-30 的同条件/范围/地区/目录代次复用、过期回收和预算均存在；游标绑定安装身份，旧页仍重新调用可见性核验。Android 有请求递增版本、提交锁、持久化查询意图、匹配缓存恢复和追加时 `distinctBy(game_id)`。OPT-54 的持续标签及搜索键盘动作存在，不能再报“搜索框无标签”。见 `services/catalog/catalogue_query.py:24–112`、`services/catalog/app.py:224–255`、`services/catalog/db.py:89–118,130–168`、`android/.../HallRepository.kt:131–218`、`android/.../HallApp.kt:475`。

---

## CAT-02.01 — 查询规范化与别名

> "查询做 Unicode NFKC、首尾去空白和拉丁字符不区分大小写；中文别名显式维护。"
> — `产品需求细则.md:180`；`requirements.json:369`

**Verdict:** partial · confidence: high · candidate: CAT-02-F1

**What this demands:** 查询和可搜索名称/显式别名须使用相容的 NFKC、去首尾空白及大小写规则；NFKC 是原文明确要求，并非从“归一化”推导。

**Where enforcement lives:** 服务端查询仅 `.strip().casefold()`（`services/catalog/app.py:225–228`）；创建/更新 game 后的投影仅拼接 name 与 aliases 再 `.casefold()`（`services/catalog/db.py:89–107,130–142`），SQL 做转义的包含匹配（`catalogue_query.py:40`）。管理契约显式提供 aliases，创建/更新保留这些值（`domain.schema.json:925–945,1917–1934`；`app.py:511–552`）。本地库却只做原始 `libraryQuery` 对 name 的大小写不敏感包含匹配（`HallApp.kt:232`）。

**Paths walked:** UI 原文输入/64 长度截取 → repository URL 编码 → HTTP 直接转交 query → strip/casefold → 投影匹配；本地范围为另一条 name-only 路径。没有读到委托的 NFKC 转换。

**Searched:** `NFKC|nfkc|Normalizer` 于 `services/catalog`、`android/app/src/main/java`：仅 `Trust.kt:59` 的路径 NFC 检查；无搜索 NFKC。`libraryQuery|clearQuery|submitQuery|CURSOR_EXPIRED` 于 UI、Api、Android 测试目录：四处 libraryQuery 均在 HallApp，无测试命中。

**How reached:** 在线去空白、casefold、显式别名维护已实现；NFKC 缺失，且本地范围遗漏 trim/aliases，因此为 partial。

**Open questions:** Unicode/数据库排序规则未做运行验证；中文/英文实际登记内容未读取生产数据。

---

## CAT-02.02 — 提交隔离与清空

> "搜索提交使用独立请求 ID，迟到的旧响应不能覆盖新查询；清空后恢复当前筛选。"
> — `产品需求细则.md:181`；`requirements.json:373`

**Verdict:** implemented · confidence: high · no candidate

**What this demands:** 每次提交取得独立关联版本；旧成功和错误不能提交到新查询；提交空关键词保留当前筛选。

**Where enforcement lives:** `HallViewModel.refresh` 独立启动目录请求，不排在业务动作锁后（`MainActivity.kt:66–68`）。repository 用 AtomicLong/commit mutex，在请求开始、网络返回、事务前及发布前检查版本；仅当前请求写错误/结束 busy；取消重新抛出（`HallRepository.kt:53–57,169–218`）。HTTP 前保存 intent；恢复仅采用绑定相同的 snapshot，失败 Q2 不恢复 Q1（`CatalogueBinding.kt:13–17`；`HallRepository.kt:131–146,185–188`）。清空字段后重新提交仍传入当前 genre；catalogueFilter 不在此动作中重置（`HallApp.kt:126–129,263–265,475`）。空状态的“清除筛选”是另一个动作，不能与 clear-query 混同。

**Paths walked:** 搜索箭头/IME → ViewModel → revision → intent → 两个 HTTP 调用 → 检查/事务/发布；异常和 CancellationException；冷启动 intent/snapshot 匹配与 endpoint 变更；空查询提交。

**Searched:** `class HallViewModel|fun refresh\(` 于 Android main：实际 ViewModel 在 MainActivity，另一个入口为 repository。`catalogueRevision|catalogueCommitLock|CURSOR_EXPIRED|libraryQuery|clearQuery|submitQuery` 于 Android main/test/androidTest：请求版本/锁位于 HallRepository；未发现替代搜索提交实现。

**How reached:** 页面契约明确允许 request revision 关联（`页面与交互验收规格.md:52`；`02-android-client.md:23`），故不因它不是线上 UUID 而误判缺失。已有测试只覆盖绑定恢复（`DevelopmentRoundTest.kt:26–35`），没有据此声称实测并发通过。

**Open questions:** 未调度并发请求/取消实验；不保证取消会立即中止阻塞 HTTP。未审计设备生命周期完整行为。

---

## CAT-02.03 — 全目录与我的游戏范围

> "区分全目录搜索与我的游戏范围；本地范围包含已安装和本人的未结束任务。"
> — `产品需求细则.md:182`；`requirements.json:377`

**Verdict:** partial · confidence: high · candidate: CAT-02-F2

**What this demands:** 本地范围是有效安装与本人未结束任务所涉及游戏的集合，不能只查目录或只查已激活安装。S02 的独立范围见 `03-screen-specs.md:123`、`页面与交互验收规格.md:50–53`。

**Where enforcement lives:** `query` 与 `libraryQuery` 独立保存（`HallApp.kt:126–129`），前者调用在线目录；后者即时过滤本地 games。DAO 和 ViewModel 已分别提供 game、transfer、install 流（`Database.kt:30–40,58–60`；`MainActivity.kt:35–37`），但 library 的 installed 只接纳 `activeRelease.isNotEmpty()`，搜索结果、空状态均由它驱动（`HallApp.kt:231–250`）。transfers 被交给独立下载页（253），未并入本地搜索。

**Paths walked:** 两个搜索字段 → 各自状态/数据源；本地 DAO → ViewModel → library 过滤/列表/空状态；transfers 的独立下载页出口。

**Searched:** `libraryQuery|clearQuery|submitQuery|CURSOR_EXPIRED` 于 UI、Api 和 Android 测试：libraryQuery 仅四处命中 HallApp，没有任务合并或独立查询服务。`fun refresh|repository.refresh|\.refresh\(|allGames\(|allTransfers\(|fun games|fun installs|fun transfers` 于 data：找到 games/transfers DAO；本地搜索不调用 repository.refresh。

**How reached:** 范围已分开，因此不是 absent；没有 activeRelease 的未结束任务游戏必被本地 installed 谓词排除。

**Open questions:** P0 一个本地玩家见 `05-data-state.md:31`；多玩家隔离、安装/任务创建与完整文件对账不属于本次继续下钻范围。

---

## CAT-02.04 — 游标与无结果恢复

> "游标过期允许刷新首段并去重，保留查询与选择；无结果提供清除筛选和返回。"
> — `产品需求细则.md:183`；`requirements.json:381`

**Verdict:** partial · confidence: high · candidates: CAT-02-F3、CAT-02-F4

**What this demands:** 过期页有可理解的首段刷新恢复；不丢查询/选择；零可见结果有清除筛选和返回。

**Where enforcement lives:** 服务端签名、到期、绑定和 snapshot 验证失败返回 CURSOR_EXPIRED（`crypto.py:59–66`；`app.py:230–255`）；契约规定“列表已更新，请刷新后继续”/“刷新结果”（`errors.json:33–39`）。Android 保留列表/查询与旧 cursor，异常仅存字符串（`HallRepository.kt:175–218`）；Api 只专门重试 AUTH_EXPIRED，其他错误抛出通用 ApiException（`Api.kt:106–111,149–153`）。S02 不渲染 networkError；“加载更多”仍 more=true。再次提交关键词可无 cursor 刷新首段，成功追加有去重——这是现成绕行，不是缺失全部恢复。

S02 用原始 catalogue.isEmpty 决定空态，用 visibleCatalogue 渲染列表（`HallApp.kt:143–150,261–269`）；状态筛选清空可见结果时没有空态按钮。通用返回按钮/BackHandler 存在（189、200）；关键词、筛选与选择保存在 rememberSaveable（125–129）。

**Paths walked:** 同一 cursor 重试 → 冻结 ordinal page → live visibility recheck → merge/dedup；签名/到期错误 → ApiException → repository error flow → S02/发现页不同消费者；无 cursor 重新提交；原始空与过滤后空两分支。

**Searched:** `networkError|catalogueError` 于 HallApp/MainActivity/HallRepository：错误只在发现页与独立 network-error 页消费，S02 无消费。`CURSOR_EXPIRED` 在前述 Android main 搜索只见 TransferFailure 错误码白名单，没有目录专门恢复分支。

**How reached:** 正常快照分页、重试同一 cursor、去重、查询/选择与返回均已有；差异在 S02 错误恢复及过滤后空态，故 partial。

**Open questions:** 后端撤回条目按现行权限重新过滤是有意控制，不将其报成漏页。兼容筛选完整服务端语义归 CAT-03/CAT-01，本次只记录 CAT-02 的零可见结果恢复。未做手机/网络运行验证。

---

## Candidate findings

| ID | 类别 | 源码可推导的触发与结果 | 反证与建议 |
| --- | --- | --- | --- |
| CAT-02-F1 | code_gap | 对 ASCII 名称提交全角同词，例如已登记 Fifteen 而输入 `Ｆｉｆｔｅｅｎ`，查询与投影不经 NFKC；本地输入 ` Fifteen ` 或显式中文别名也只与 raw name 比较。对应等价查询不能依靠当前实现匹配。 | 在线 strip/casefold 与 aliases 维护存在。统一规范化两端和本地匹配，并升级/回填投影；无需改原需求。源码事实高置信，示例未运行。 |
| CAT-02-F2 | code_gap | 某游戏仅有本人 queued/paused 等未结束任务、尚无 activeRelease；在“我的游戏”搜索其名称仍被过滤掉，空库可提示先下载。 | 任务可在独立下载页查看；不是任务丢失。合并本人未结束任务涉及游戏与有效安装，按 game_id 去重后搜索。 |
| CAT-02-F3 | code_gap | 非空 S02 的 next cursor 到期后点“加载更多”：409 仅写错误流，S02 不显示失败/“刷新结果”；再次点更多仍发送旧 cursor。 | 手动重新点搜索可刷新首段；发现页有重试，旧结果保留，成功追加去重。把结构化错误接到 S02，过期时提供保留查询/选择的首段刷新。 |
| CAT-02-F4 | code_gap | 服务返回非空 catalogue，但状态筛选后 visibleCatalogue 为空（例如“已安装”且无安装）：S02 无行，也无“清除筛选”空态，仍可显示“加载更多”。 | 返回和各筛选 chip 存在；原始 catalogue 为空时有清除动作。按实际可见结果显示空态，明确清除当前局部筛选，并区分尚有后续页。 |

精确代码与规范引用、前提、建议和独立候选字段见同名 JSON；四项均是源码候选，不是已执行的故障重现。

**Coverage read, not rerun:** `test_distribution.py:136–158`（快照重放/查询和身份绑定）、`test_bounded_delivery_round.py:154–197`（投影回填与冻结页）、`test_completion_round.py:87–112`（代次刷新、预算、过期回收与并发快照复用）、`DevelopmentRoundTest.kt:26–35`（失败新查询恢复）。未据文件或历史通过数宣称本轮测试通过。

**Limits:** 未完整复审兼容评价、localSupport、updatePolicies、权限/地区、安装与任务归属创建内部；这里只追踪其调用和结果消费者。没有测量手机时延、内存、ANR 或持久性。早期探索用错的 `ui/HallViewModel.kt`/`hall/HallViewModel.kt`、`services/catalog/models.py`、`scripts` 路径均不存在，已通过 MainActivity/db 的实际定义纠正，不将这些失败搜索用作缺失证据。到 CAT-02 边界停止。
