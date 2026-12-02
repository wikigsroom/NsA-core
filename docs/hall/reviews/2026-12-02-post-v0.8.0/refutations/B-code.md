> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# B · CAT-02 独立代码反证

源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。我未提出这四项候选；仅阅读指定候选与实际代码/相应规范，未阅读 B-spec 或其他反证。结论：F1 保留，F2–F4 收窄。完整对象化引用及精确搜索记录见 B-code.json。

| 候选 | Disposition | 收窄后的结论 |
| --- | --- | --- |
| CAT-02-F1 | retain | 查询/索引缺少 NFKC，本地匹配未 trim/读取 aliases；在线已有 strip/casefold 与显式别名投影，不能说所有名称搜索失效。 |
| CAT-02-F2 | narrow | 未安装、未收藏而有未结束任务的游戏不进入“我的游戏”搜索结果；已收藏任务游戏可在独立收藏区出现，下载页也始终是实际任务入口。 |
| CAT-02-F3 | narrow | S02 不展示分页失败/游标过期原因，但搜索按钮和 IME 搜索确实能以同查询刷新首段；不是永久无法恢复。 |
| CAT-02-F4 | narrow | S02 对“已加载条目非空但当前筛选无匹配”缺少解释性空态；“全部状态”“全部类型”和返回仍可用，不是缺少全部清筛选能力。 |

## F1

尝试否定：沿 HTTP 入参、JSON 校验、游戏创建/变更、投影回填和本地输入查找共同正规化。服务确实对 q 做 strip/casefold，索引确实包含 name/aliases；CRUD 与迁移都会调用同一 projection。这些控制没有 NFKC；本地谓词只检查 name.contains(libraryQuery, true)，SearchField 只截取长度。保留原候选的条件化结论：需要两侧字符形式不同且无另一个显式别名补偿，或本地别名/带空格输入只有正规化后才匹配。不将结论扩大到所有查询或所有生产数据库排序规则。

引用：`{"file":"services/catalog/app.py","start":224,"end":228}`、`{"file":"services/catalog/db.py","start":130,"end":142}`、`{"file":"services/catalog/db.py","start":159,"end":166}`、`{"file":"services/catalog/catalogue_query.py","start":40,"end":41}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":231,"end":238}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":475,"end":475}`。

## F2

不能保留“所有任务型游戏都不显示”的绝对说法：favorite=true、activeRelease 为空的游戏仍由收藏区显示，且这一区不按 libraryQuery 过滤。收窄为未收藏任务型游戏缺少本地搜索入口。真实任务可在激活前持久存在；enqueue 写入 TransferRecord，activeRelease 在安装激活事务才设置。它不因不进库搜索而消失，根导航和 Downloads 仍显示/控制该任务。未证明数据丢失或必须重新下载。

引用：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":231,"end":253}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":293,"end":309}`、`{"file":"android/app/src/main/java/org/nsa/hall/transfer/Installation.kt","start":208,"end":216}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":589,"end":607}`。

## F3

已找到足以否定“无刷新恢复能力”的路径：S02 SearchField 的提交调用 model.refresh(query, genre)，默认 more=false；requestCursor 从 null 开始，因此即使私有旧 cursor 保留也不会发送它。服务随后走 snapshot_for；成功首段替换旧结果，追加则按 game_id 去重。状态没有要求玩家改关键词或退出 App。v0.8 的搜索标签、可见提交按钮与 IME Search 也已经存在。

仍成立的窄缺口是失败反馈：409 只形成 ApiException，repository 把 message 存入 catalogueError；S02 不消费该错误，没有给用户说明旧页为何不再增长。若当前绑定/缓存/游标仍相同，反复“加载更多”仍用旧 cursor；但旧请求被新请求 supersede 后，其错误会被 revision 守卫丢弃，不能声称每次并发操作都会卡住。已有查询意图/快照恢复与服务冻结页、过期/归属检查都应保留，不新增未经执行的并发故障判断。

引用：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":261,"end":269}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":475,"end":475}`、`{"file":"android/app/src/main/java/org/nsa/hall/MainActivity.kt","start":66,"end":68}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":169,"end":218}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/Api.kt","start":106,"end":111}`、`{"file":"services/catalog/app.py","start":230,"end":255}`。

## F4

raw catalogue 与 visibleCatalogue 的空判定确实不同，源码会出现“有原始数据、当前筛选下没有行、没有 Empty、仍有加载更多”的组合。但选择“全部状态”会立即解除本地状态筛选，“全部类型”可清类型并重提查询，返回控件也没有被移除。若还有 next cursor，后续页甚至可能有符合当前筛选的条目；不能把当前已加载区为空称为整个查询已经穷尽。

因此只保留空态说明/集中清除引导的 UX 差异。若最终规范解释只要求可清筛选和返回的能力，而不要求独立空态呈现，则现有手动入口已是重要反证，不应按“清除/返回能力缺失”报告。

引用：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":143,"end":150}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":189,"end":200}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":261,"end":269}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":476,"end":477}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":178,"end":180}`。

本次没有测试/探针、网络/浏览器、设备/VM、业务状态变更或再委派；只写 B-code 两个文件。未测数据库实际排序规则、当前 APK 输入/界面与请求时序；源码事实不当作复现或真机验收。未改 APP-06、候选、规范或验收记录。
