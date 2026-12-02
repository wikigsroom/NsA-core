> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## NFR-03 — 服务可用性与离线保留

> 目录核心 API 月可用率默认目标 99.5%，不含已公告维护；没有监控周期前不声称已达标。服务故障时已安装的离线内容仍可使用。
> — `docs/product/产品需求细则.md:1363`；机器原文 `docs/product/data/requirements.json:3258`

源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。四条结论依次为 **undecidable / partial / implemented / undecidable**；1 个观测优化候选，未确认生产故障。JSON保存精确引用与搜索范围。`implemented`仅为源码判断，不提升验收。

适用ADR0013–0015：两个原创MIT模块；实际部署/真机暂缓；统计样本不能声称全用户率或月可用率。已读AGENTS、产品/工程基线、S01/S07/S08/S27交互与S01/S27设计、恢复操作说明。未使用网络、私有材料、设备、测试或虚拟化。

---

### NFR-03.01

> 目录核心 API 月目标 99.5%，维护窗口另列，并同时提供含维护的原始可用率。

**Verdict:** undecidable · confidence: high

**要求与实现位置：**目标0.995保存在`defaults.json:78`，质量章`08-quality-governance.md:76`要求只排除已公告维护且另报原始口径。`services/catalog/app.py:677–685`收集目录响应；`:477–495`仅给出5分钟错误率、样本数、实际覆盖、进程标识和截断标记，最多10000条（`:83–86`）。`metrics.py:91–112`的授权/自愿样本分母和7日保留另列，不承担月度SLO。

**Paths walked：**目录请求→middleware→进程队列→健康摘要；授权/自愿样本→计数→受控摘要/保留。健康摘要不声称月达标。

**Searched：**`catalogue_observations|observation_started|observation_truncated`找到上述生产者/消费者并阅读；对配置、operations_health、metrics及hall_ops/hall_backup搜`month|availability|maintenance|window`，该范围没有维护剔除/原始月率入口。没有将这个局部搜索扩大为“所有生产监控不存在”。

**判定与限制：**没有真实月度、维护公告及多进程外部汇总数据，源码不能证明99.5%或双口径报表。操作手册`:70`及ADR0014`:19`明确禁止由短样本声称月可用率。部署暂缓属待验，不新增缺陷。

---

### NFR-03.02

> 监控区分 DNS/TLS、API、对象服务及签名授予，记录测量探针与窗口。

**Verdict:** partial · confidence: high

**实现位置/路径：**`worker/main.py:236–254`→`operations_health.maintain`→`probe/alerts`。固定对象须为verified health_probe且2–65536字节；60秒节流后生成受控URL，检查GET摘要/ETag和Range内容（`operations_health.py:16–58`）。最新结果持久化为`delivery_probe/latest`；告警读取连续失败数，保存open/resolved（`:61–96`）。目录摘要另给进程/窗口、signer和对象健康；授权/续签独立计数（`app.py:477–495,686–695`）。未配置明确为unconfigured。

**Searched：**`probe|consecutive_failures|delivery_probe_failure`追到入口、持久化、告警和测试。`DNS|TLS|dns|available|health`检查hall_ops、remote_signer和storage：TLS在代理侧，组件探测为布尔值；对象探针异常未分类。测试`test_completion_round.py:181–195`只覆盖GET/Range摘要错误及连续告警，未运行。

**候选NFR-03-F1（optimization）：**探针网络异常、HTTP/摘要和Range失败都进入同一catch，写`DELIVERY_PROBE_FAILED`（`:36–50`）；告警仅消费失败数（`:75–91`）。因此这些内置记录不能区分DNS/TLS层与对象协议/内容层。可增加安全stage/reason枚举，或明确关联同窗口外部DNS/TLS探针；不保存原始异常/签名URL。

**反证与限制：**组件、授权计数、时刻、范围、预算、持久告警已有；外部代理/合成监控可另行满足分层需求，本轮未检查。F1仅为内置可诊断性优化，不是“生产无监控”结论。真实告警人员/外部路由/演练仍按ADR0014待部署验收。后续仅需父任务协调无网stub验证分层记录。

---

### NFR-03.03

> 服务故障保留客户端本地库和合法离线游玩能力，不能统一阻断已安装内容。

**Verdict:** implemented · confidence: high

**实现位置/路径：**Room的games/installs→ViewModel独立流（`MainActivity.kt:35–37`）→我的游戏（`HallApp.kt:231–250`）；S27可直接前往本地库（`:382–388`）。本地恢复读缓存后设ready，目录刷新另启动（`HallRepository.kt:131–168`、`MainActivity.kt:44–54`）。refresh异常只写catalogueError，不删除本地安装；同查询缓存不因网络异常清空（`HallRepository.kt:193–218`）。查询变更只清当前查询展示。

本地继续→`ViewModel.launch:69–71`→`SessionController.beginLaunch:176–222`→`preflightUnderOperationLock:404–421`。实际读取activeRelease和ready安装，核对资源、签名、模块、能力和空间。updatePolicies失败对offline_permitted内容降级；取消传播。`currentPolicy/requireLaunchPolicy:340–381`使用已保存可信策略，拒绝已知阻断；`createSession:384–390`在policyLock下最终再查。`updatePolicies:352–373`验签后事务保存，`PolicyState.kt:7–33`防旧策略回放和窄范围抹掉阻断。随后本地准备并connect，失败/取消走finish。

**Searched：**`refresh|offline|currentPolicy|requireLaunchPolicy|updatePolicies|preflight`覆盖上述调用者、持久化与守卫；`network-error|library|startGame|model.launch`覆盖UI入口。对Android测试搜`offline|preflight|updatePolicies|catalogue.*fail`未找到同名专项测试，未运行测试。

**限制：**首次策略准备未完成、已知阻断、无离线许可或损坏安装不是“合法离线”前提。已读Trust/StorageReconciliation入口保护；IndexStore、保存恢复和原生IPC不递归审计。未测超时等待、原生可玩性或实际APK。无新候选，不由静态I/O推断ANR/OOM。

---

### NFR-03.04

> 部署前完成恢复演练和预算评估；没有一个月数据时仅报告实际观察值。

**Verdict:** undecidable · confidence: high

**实现位置/路径：**`hall_backup.py:87–154`导出SQLite/PG共享快照、对象版本与摘要，流式加密且不覆盖既有备份；`:157–221`在新隔离目录执行解密、ZIP/展开/空间预算、摘要和SQLite对象核验，最后rename；返回production_modified=false，独立signer恢复仍显式要求。`hall_ops.py:38–73`检查组件连通性，离线ready=false，不伪称恢复演练已完成。

**Searched：**`restore|budget|snapshot|production_modified`找到工具及`test_native_operations.py:15–43`的SQLite往返/损坏测试、`test_bounded_delivery_round.py:225–237`的超预算拒绝；仅阅读。运维章`:103–121`已给容量/交付量公式、RPO/RTO与部署演练门槛。当前操作手册`:11–15`继续要求真实权限隔离/备份恢复/在线检查；短窗口摘要明确范围。

**判定与限制：**已有恢复和预算保护不等于生产PG/S3/signer恢复、供应商价格、DEC-09预算审批或月度数据已完成。本轮没有访问这些部署材料；它们仍是用户暂缓的验收条件，不算新增代码bug。下层加密/ZIP库及完整生产恢复流程不再递归审核。
