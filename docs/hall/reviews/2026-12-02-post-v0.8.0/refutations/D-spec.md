> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# D 组独立规范反证

当前源：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。结论：**2 retain，2 narrow**。未读 D-code 或其他作者反证；未执行程序测试、探针、迁移、网络、设备或虚拟化。仅写本组两个文件。完整路径、逐行引用与精确搜索在 JSON。

最新 ADR 保留 P0/验收身份，设备/部署仍暂缓（ADR0013:3–7；ADR0015:3、21）；下面不是实机事故或性能结论。

## CAT-07-F1 — narrow

CAT-07.02 明文要求重复操作返回既有 `task_id`，同时规定目标改变需显式取消/更新（`产品需求细则.md:261`；`requirements.json:569–570`）。**只保留同一精确目标的修复重入。** 目标不同的安全拒绝不能算缺陷。

正常详情已有 `selectedTransfer` 分流；下载中心也能按 task ID 定位（`HallApp.kt:283–286,589–599`）。但管理→修复→重新下载无该检查，详情加载后共享确认调用 `enqueue`，遇 owner 抛错，不走成功导航（同:298–300,390–396,416–422；`HallRepository.kt:293–310`）。

唯一 owner、互斥与条件 SQL 均保护资源（`Database.kt:11,40–54`；ADR0008:7）。本项不是重复副本或错版覆盖；规范也不强制某个 Kotlin 返回类型或每次自动滚动。

## CAT-07-F2 — retain

.03 要求卡片从对应任务订阅进度，.04 要求旧版继续与新版进度分开呈现（`产品需求细则.md:262–263`）；GameCard 最小投影明确含 `activeInstall/pendingTask`，S07 有更新/任务事实与旧新版本分别显示（`02-android-client.md:13–18`；`页面与交互验收规格.md:120–124`；设计 `03-screen-specs.md:291–311`）。

库卡/共享卡片只接 summary 和 GameRecord；旧版与 R2 任务并存时没有接新版阶段/字节，详情只有继续/查看任务动作（`HallApp.kt:231–250,270–286,503–551`）。任务中心确实有真实进度（同:589–654），安装状态也来自激活记录；不能夸大成项目无进度或用本地布尔值伪造安装。

保留并存展示缺口；不要求普通玩家看原始 release ID，也不声称启动错版或事务覆盖。OPT-24、39/40 的类型/支持和阻断展示已计入反证（同:282–286,546–551；ADR0014:15；ADR0015:11）。未渲染并存状态。

## DL-08-F1 — retain

**失败后记录残留大小是明确义务，不是新增字段要求。** 依据是 `产品需求细则.md:441` 与 `04-transfer-install-save.md:90`。

取消清理失败保留 abandoned、warning、cancel intent、owner 和重试，成功草稿回收也会记 `reclaimed_bytes`；这些控制有效（`Installation.kt:247–257,266–316`；`TransferRunner.kt:51–65`）。但失败分支没有该任务受控目录的实际残留量。现有 `remaining_bytes` 记录服务于 sessions 日志回收（`HallRepository.kt:449–460`），不覆盖下载取消；OPT-49 不能替代本义务。

不要求名为 `remaining_bytes` 的新列，可用受控 facts。若不能安全测量则明确未知/待处理，不能复用下载进度充作残留。没有证据证明已虚报释放、损坏安装或存档；删除/同步失败均未注入。

## DL-08-F2 — narrow（历史兼容条件风险）

仅“两个 JSON 可通过私有校验”不足以成立。本次另外读取 **真实旧版生成器 `312bfbe515e4a7a2fed05ccf3291c91e6d114e52`（`9c26afd^`）**，找到以下源码可达链，未执行：

1. 旧 `enqueue` 不把 failed 行算作阻止新任务的活动项；旧修复页能重新下载（历史 `HallRepository.kt:144–158`；`HallApp.kt:341–347`）。
2. 旧 install 给每个 task 写独立日志，但 staging 只含 release；在写 VERIFIED 后还会做可能失败的备份/兼容检查，worker 重复失败可落为 failed（历史 `Installation.kt:27–36,65–81`；`TransferWorker.kt:42–47`）。因此同一旧进程里可先后留下 A/B 两份日志及同内容的完整候选。
3. 旧 failed A 可在无网络、无活动 writer 时经继续→queued→暂停保留日志；调度有网络约束（历史 `HallRepository.kt:166–175`；`HallApp.kt:458–459`）。**不能经过旧版冷启动恢复**：旧 recover 会删除未发布 staging/日志（历史 `Installation.kt:110–130`；`HallRepository.kt:59–88`）。
4. 直接升级后，已注册迁移将最早 A 留为 owner、重复 B 改为 cancel；A paused/VERIFIED 的恢复跳过发布，B 不拥有发布时却能取消并删除共享 staging（当前 `Database.kt:86–110`；`Installation.kt:228–234,266–274,301–316`）。即使串行持锁，仍缺其他日志对同一目录的引用判定。

**收窄为此类旧数据直接升级的取消边界。** A 的候选还须满足当前完整 manifest/index/READY/文件校验，R2 未激活且 A 尚未消耗目录。没有核实真实设备存在这种组合，或公开双原创 APK 实际继承该历史；不能写成已发生的公开生产故障。

反证必须保留：新 schema-2 路径带 task 哈希；唯一 owner、代次、TransferLease、operationLock、ownsPublication、完整候选校验和唯一旧副本保护均存在（`Installation.kt:48–65,151–159,271–306`；`Database.kt:40–54`；`TransferRunner.kt:30–35,98–105`；`InstallCommit.kt:26–57`）。当前草稿回收只处理 CREATED/EXTRACTED，未找到足够历史证据把一般 draft 回收也列成有效 A 候选损失（`Installation.kt:247–257`；ADR0013:13）。

损失边界仅为可重建的暂存候选和重新解包成本；没有安装、存档或唯一旧副本丢失证据。旧历史引用在 JSON 里带独立 `revision`，没有重标为当前源。
