# CAT-01 · 目录可见性与卡片

固定源码：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`。只审查 CAT-01 四条规则；结论为 **4 implemented（源码）／0 项确认新发现**。本次读取现有测试作为证据，未执行测试或探针，未使用手机、USB、浏览器、部署或虚拟化，未改应用及验收账本。

> 服务端维护有发布状态的游戏目录；用户只获得其发行区域、内容范围和测试资格允许看到的条目。原始 profile 目录不能直接等同公开目录。
> — `docs/product/产品需求细则.md:158`

ADR 0014:9、21 明确可信地区、合法既有下载例外和同范围快照共享；当前补全说明 `completion-round-2026-12-02.md:13–14,21,27` 对应 OPT-16/17/24/30。它们修正了旧复查所见地区、候选清单、卡片标签及快照复用问题，不能沿用旧源码结论。`completion-operations-2026-12-02.md:45–56` 明示地区来源待部署、S3 已发 URL 的短时撤销边界；这些不是本次新缺陷。机器账本四条仍为 `unverified_current_candidate`（`docs/hall/data/requirement-acceptance.json:291–315`），本报告不提升产品验收。

---

## CAT-01.01

> 目录服务按渠道、区域、资格和发布状态生成可见集合；生产客户端不暴露草稿。
> — `docs/product/产品需求细则.md:164`

**Verdict:** implemented · confidence: high（源码）

**要求与执行位置：**普通玩家必须使用有效安装凭据；内测 bootstrap 需有效一次性邀请（`app.py:188–200`、`auth.py:51–60`）。通用 HTTP 入口在任何回执重放前认证并解析地区断言（`app.py:683–690`）；`regions.py:24–49` 验证 HMAC、用途、完整凭据摘要及最长 300 秒期限。空地区不限区，非空地区在 unknown 时拒绝（`:11–21`），没有把 locale 或普通地区头当权限。

**Paths walked：**

- 目录 → SQL `published`／approved rights／有效期／internal scope／地区过滤（`catalogue_query.py:24–39`）→ 每页再调 `visible`，缓存不能绕过撤回（`app.py:208–239`）。详情和兼容评估同调 `visible`（`:240–259`）。
- 清单 → `visible || held_grant`（`:260–264`）。后者仅接受 published/unlisted、当前 rights/地区/scope，以及本安装拥有的 active、未过期下载（`:118–136`）；未发布候选、blocked、失效 rights 和无关安装不获此例外。生产 signer 再检查独立审核与 verified manifest（`signing/main.py:47–61`）。
- 新下载 → `visible` → 精确 manifest、归属/期限正确的能力上下文、本机支持或受邀实验同意、对象归属（`app.py:265–285`）。续租 → 当前任务归属/期限/对象/摘要 → `held_grant`（`:286–292`）。
- create/renew 同键重放 → 重验任务 owner/state/expiry 与当前 `held_grant` → 按本次可信地区重发短 URL（`:709–718`）。兼容评估旧回执不替代新下载的权限复检。
- 本地对象 URL → HMAC/到期 → verified artifact → 该 owner 的有效对象下载及当前 `held_grant`（`:758–809`）。URL 固定签发时地区，scope 来自原授权记录；GET 是短期 bearer URL，不重新定位用户。S3 在相同授权入口后仅签 900 秒对象 URL（`app.py:95–102`、`storage.py:85–86`），无本地逐 GET 数据库复检；这是当前运行手册已声明的边界。

**Searched：**`regions/region_permits/request_region` 已追到请求入口、SQL 和 rights；`visible/held_grant` 已枚举目录、详情、评估、清单、新下载、续租、重放和本地对象入口。读取 `test_completion_round.py:38–76` 的未发布/普通下架/他人/blocked/伪造/跨凭据/地区变更控制及 `test_distribution.py:77–103` 的渠道、下载归属和阻断控制，未声称本轮执行通过。

**判定依据：**相关过滤与例外已实现，当前四条语义内没有确认绕过。**Open questions：**生产可信地区数据来源、边缘清除客户端断言及代理配置仍须部署验收（运行手册 `:45–56`）。独立发布流程中的 block/unblock 来源状态问题另交父审查的 NFR-06 检查，见文末；不重复作 CAT 发现。

---

## CAT-01.02

> 列表固定快照和游标分页；同一快照内 game_id 唯一，新增发布通过刷新进入。
> — `docs/product/产品需求细则.md:165`

**Verdict:** implemented · confidence: high（源码）

**要求与执行位置：**`catalogue_query.py:29–50` 先过滤可见发行，再按 `game_key` 分区取一条，复制 game/release/manifest payload 和顺序到快照。`page_entries/frozen_summary:110–121` 读取固定序号及冻结内容。`db.py:89–118` 的相关事实变更同事务递增 catalogue generation；新首屏只复用相同 query/genre/scopes/game scope/可信地区和 generation 的未过期快照（`catalogue_query.py:54–107`），并按 rights 时间边界缩短寿命。

**Paths walked：**refresh → `snapshot_for` → 序列化创建/容量检查 → materialize；load-next → HMAC/到期及安装+查询绑定 → scope_key/快照到期校验 → 固定 ordinal 页 → 实时撤回过滤（`app.py:212–239`、`crypto.py:59–66`）。共享 payload 不共享安装游标。Android refresh/load-more 固定查询意图、丢弃旧请求、按 `game_id` 去重并提交 cursor（`HallRepository.kt:166–214`）。新增发布改变 generation，刷新进入新集合，已有 cursor 留在旧集合。

**Searched：**`snapshot_for/scope_key/materialize/page_entries/bump_catalogue` 均追到调用者和投影；读取现有共享/并发/刷新/预算/清理用例（`test_completion_round.py:79–104`）、冻结 payload（`test_bounded_delivery_round.py:177–194`）、跨安装/查询游标拒绝（`test_distribution.py:136–158`）。

**判定依据：**稳定集合与新刷新均有控制；撤回导致短页是 ADR 0014:21 的明确保护。**Open questions：**无未定的 CAT-01.02 源码语义；生产 PostgreSQL 执行计划、磁盘维护和并发容量仍待部署测量（补全说明 `:67`）。

---

## CAT-01.03

> 卡片最少包含稳定 ID、名称、封面、类型、可见发行、本机支持摘要及主状态。
> — `docs/product/产品需求细则.md:166`

**Verdict:** implemented · confidence: high（源码）

**要求与执行位置：**服务冻结摘要含 game/release ID、名称、可选封面、genre、compatibility 与大小（`catalogue_query.py:115–121`）；无封面由下一条占位。Android 获取当前 APK/注册表/能力组合评估后再提交（`HallRepository.kt:188–209,235–238`）。

**Paths walked：**发现/搜索 → Featured/GameRow；本地库 → Featured/CompactGame（`HallApp.kt:198–231,242–249`）→ 固定封面、独立名称、类型+支持标签、已安装/待修复/查看或下载大小状态（`:481–534`）。所有三种卡片调用 `CardSupport`；`CompatibilityCache.kt:19–22` 阻止已安装旧发行借用新发行的 verified 标签，初始化也按实际执行身份降级旧兼容缓存（`HallRepository.kt:115–127`）。稳定内部 ID 用于关联和导航，不要求把内部编号显示给玩家。

**Searched：**`Featured/CompactGame/GameRow/CardSupport/supportLabel/genreLabel` 均有实际渲染消费者；读取 `CompatibilityCacheTest.kt:9–32`，包含旧发行和 APK/driver/registry 缓存身份控制。

**判定依据：**旧复查的逐卡类型/支持标签缺失已补齐。**Open questions：**真机字号、布局与标签可读性按用户指示待验收；源码结论不代替这些测试（补全说明 `:21–23`）。

---

## CAT-01.04

> 封面缺失采用同尺寸占位并保留名称；素材失败不阻塞整页及已安装入口。
> — `docs/product/产品需求细则.md:167`

**Verdict:** implemented · confidence: high（源码）

**要求与执行位置：**`Cover` 的同一个 Box 固定宽度/高度；HTTPS 图的 placeholder/error 使用同一 bundled drawable，空/不支持 URL 使用本地占位或 2048 本地封面（`HallApp.kt:458–478`）。

**Paths walked：**三类卡片 → Cover 的网络成功/加载/失败/空 URL 分支 → Box 外的名称与动作（`:481–523`）；本地库从 Room 的 `activeRelease` 取得入口（`:212–231`），不等待目录或图像请求。图片加载不参与 `HallRepository.refresh` 的目录事务（`:188–209`）。

**Searched：**`Cover/AsyncImage/cover_placeholder` 已枚举全部图像分支及三个卡片调用者；核读占位资源 `android/app/src/main/res/drawable/cover_placeholder.xml:1–7`，没有远程素材前置依赖。

**判定依据：**正常缺图/图像请求失败有局部降级，名字和已安装入口独立。**Open questions：**实际弱网/图片失败与无障碍布局仍待真机验收；没有据源码声称测过。

---

**范围外线索（未在此确认）：**`app.py:611–625` 的 block/unblock 未记录恢复前发布状态；unblock 只从 blocked 检查，可能涉及独立发布审核流程。生产 signer 的审核保护 `signing/main.py:50–60` 必须计入影响判断。已交父审查 NFR-06 作独立核验，不重复计入 CAT-01 findings，也不在此推导正式工件可安装。

**未检查与未验证：**其余需求未逐条检查；没有运行当前代码的回归、生产边缘/S3/PostgreSQL 测试或新候选真机测试。已确认的四个源码 verdict 不改变 AC-C01、G0、正式可玩性及部署状态。结构化证据见同目录 `CAT-01.json`。
