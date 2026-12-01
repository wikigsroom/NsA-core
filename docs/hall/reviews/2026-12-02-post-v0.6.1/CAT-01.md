# CAT-01 · 目录可见性与卡片 · 源码复核

固定源码 `5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`，2026-12-02（Asia/Taipei）。本次只审查 CAT-01 四条规则，未运行测试、构建、浏览器、手机、USB、部署或虚拟化。完整已读范围、搜索结果、实际调用链和限制见 [CAT-01.json](CAT-01.json)。所有候选发现待其他作者独立反证；源码结论不提升验收。

| 规则及原文 | 源码判定 | 已有实现与缺口 |
| --- | --- | --- |
| CAT-01.01 · 目录服务按渠道、区域、资格和发布状态生成可见集合；生产客户端不暴露草稿。 | partial | 公开目录、详情和新下载已经检查 published、内测范围、rights 审批及有效期；但 regions 没有实际消费者，直接读 manifest 的较窄入口也没有沿用 published/rights 检查。 |
| CAT-01.02 · 列表固定快照和游标分页；同一快照内 game_id 唯一，新增发布通过刷新进入。 | implemented（源码） | SQL 按 game 分区取唯一发行，复制 payload 和顺序，后页读同快照；游标 HMAC/owner/query/genre/expiry 绑定；客户端按请求修订提交、按 game_id 去重。撤回后再过滤是已有保护。 |
| CAT-01.03 · 卡片最少包含稳定 ID、名称、封面、类型、可见发行、本机支持摘要及主状态。 | partial | JSON 与本地投影有身份、类型和 compatibility；Android 会用真实 App/注册表/能力重新评估后提交。卡片渲染只显示封面、名称及安装/大小/查看状态，类型和逐卡支持标签在详情才显示。 |
| CAT-01.04 · 封面缺失采用同尺寸占位并保留名称；素材失败不阻塞整页及已安装入口。 | implemented（源码） | 固定尺寸 Cover Box；https AsyncImage 带 placeholder/error；无 URL 用占位或原创封面；名称在图片之外，本地库入口不依赖图片加载。未做新截图或实机故障验收。 |

规范为 `docs/product/data/requirements.json:325–360`、`产品需求细则.md:155–169`；页面为 S01/S03；服务约束在 `06-services-api.md:7–72`，AC-C01 仍为 `not_run`。

## CAT01-F01 · P1 · 区域配置尚未参与可见性决策

`domain.schema.json:1606–1637` 允许且要求提供 `regions`。创建 rights 的通用分支 `app.py:432–462` 保存字段，独立审核 `525–535` 不删除它。但 `visible:112–123` 只看渠道、发布状态、审批、开始与截止；`catalogue_query.py:10–30` 的 SQL 条件也只有这些。`Actor` 与安装凭据 `auth.py:12–20,50–59` 没有可信区域上下文，部署示例也没有区域决策配置。

因此，**已批准的限制区域非空时，配置没有改变目录/详情/兼容评估/新下载/续签的授权结果**。触发条件必须包含这样的内容与可用发布；本次不声称现有公开原创游戏已经违规，也没有实测某个境外用户下载。

已有内测单次 grant、内容摘要、capability-context 归属、精确对象和实验同意仍然有效，不能描述成“没有鉴权”。建议先冻结可信区域及 unknown 的含义，统一所有可见性与授权入口；尚不能确定时，对已配置的受限内容失败关闭。语言、locale、机型不能当作区域权限。

父代理的有界 TestClient 记录使用人工插入的 100 条 published 记录、`regions=['JP']` 和未知所在区域的普通安装，首屏返回 24 条。它说明服务未要求区域上下文；**`en-US` 不是位置，不是越区下载证明，人工插 DB 也不是完整审核发布验证**。

## CAT01-F02 · P1 · 直接读候选清单没有沿用发布可见性

生产调用链是：`verifyReleaseArtifacts app.py:536–545` → worker 校验 → `worker/main.py:142–155` 同事务保存 manifest，并把 release 改为 `verified` → 后续仍需独立 `reviewRelease` 及 `publishRelease`。这个中间状态是正常可达候选，未成为公开目录。

但普通安装凭据可调用 `GET /v1/releases/{release_id}/manifest`。通用处理器 `app.py:590–640` 只做该主体认证/限流后调分支；分支 `245–249` 仅拒绝无内测范围的 internal 和 blocked，随后 `Signer.envelope` 校验 schema 并签回清单。它没有 `visible`、published、rights 审批/有效期或该主体已持有授权的判定。因此已知 official 候选 ID 可读取尚未审核发布的清单；到期范围在此读路径也未检查。

影响限定为**候选 manifest 元数据**（对象标识、内容/运行/存档描述与摘要）。正常目录/详情仍不可见；新下载 `250–268` 依然调用 visible 与匹配兼容/对象保护，不能由此推导游戏本体已可下载、私钥泄露或数据可被修改。

建议新清单读取沿用主体范围。若普通下架后合法既有任务仍需清单，应核对归属明确的有效既有授权，并重验严重阻断/范围撤销；不能让任意安装仅凭 ID 读取。下一轮回归至少覆盖验证完成但未审批/未发布、rights 到期、普通下架后的既有持有人与无关安装。此发现仅为静态源链，尚待独立反证和执行。

## CAT01-F03 · P2 · 卡片需要逐项可理解的支持摘要

`frozen_summary catalogue_query.py:38–49` 的字段齐全。`HallRepository.refresh:171–188` 在落库前调用 `compatibility/evaluate`，输入实际 `BuildConfig.VERSION_CODE`、注册表摘要和设备能力，覆盖每项 compatibility；详情 `200–216` 再评估并检查内置 slot。**不能把服务端默认 App 1 的初始摘要直接称为 Android 最终错误状态。**

缺口在展示：发现/搜索 `HallApp.kt:197–208,241–248` 传入 summary；`Featured/CompactGame/GameRow:459–499` 没有渲染类型和单卡 compatibility。`visibleCatalogue:124–130` 将全部非 verified 状态归入“实验游戏”，其中 `unsupported`、`app_update_required` 与缺少实测证据可混合；玩家必须点详情才知道区别。详情 `254–267,500–505` 已有可复用的本地化类型/支持标签。

该项按“卡片最少包含”的可见事实解释为展示差异，不是元数据丢失或授权失效。若产品实际只要求隐藏投影而允许这些事实只在详情显示，应明确修改规范，而非宣称当前卡片已经显示。补充应与定稿密度及大字号一起验证，不把内部 release ID 强行显示给玩家。

## CAT-01.02 / .04 的已有保护与容量边界

快照 `app.py:195–225` 默认 15 分钟；`catalogue_query.py:15–30` 使用数据库 `row_number` 固定唯一 game 和顺序，`33–49` 仅把请求页读入 Python；`crypto.py:45–56` 校验 cursor HMAC/到期。后页实时 `visible` 可以缩短页面以保证撤回立即生效。客户端 `HallRepository:150–198` 和 `CatalogueBinding.kt` 阻止旧查询响应覆盖新意图、跨查询误用游标，并按 game_id 去重。

新首屏仍为每次请求创建一份全匹配快照；相同绑定未复用。父代理的 100 条/10 次有界查询形成 1000 个 snapshot entries，这是下一步容量预算/复用机会，已有 120 次/分钟主体配额与过期清理不能被遗漏。本报告没有做并发、生产 PostgreSQL、OOM 或延迟 p95 结论。

图片链 `Cover:436–456` 保持相同 Box 尺寸和名字独立；`AsyncImage` 的单图失败不改变目录事实。`library:211–230` 来自本地 activeRelease，网络目录和图片失败不阻止其入口。源码足以确认这些控制流，不代表已完成实机图片故障/可访问性验收。

## 反证需要优先检查

1. 是否有未被本次搜索覆盖的可信网关/单区域部署规则让 `regions` 有效；仓库外的服务本次未检查。即使有全球部署决策，也需解释非空限制字段为何可被接受而无效。
2. 是否有显式 ADR 允许所有普通安装读取未发布 official manifest，或 getReleaseManifest 外层实际另有范围依赖。本次通用 endpoint 与分支均未找到，普通保留授权需求不能自动授权无关安装。
3. CAT-01.03 是否仅为 DTO 投影要求；已有数据与 Android 再评估必须保留，卡片逐项展示的解释可由独立规范复核者收窄。

未改生产代码、规范编号或验收账本。未把这四条的源码结论扩张为其余 356 条规则已检查，也未接受当前 APK、G0、可玩性或部署。
