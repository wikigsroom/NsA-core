# OPS-08 源码复核

固定版本：`5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`。2026-12-02。仅阅读源码及规范；未跑测试、未使用手机、浏览器或虚拟化，未部署、未改程序。完整读取范围、调用链、搜索与条件见同目录 `OPS-08.json`。本报告待其他作者独立反证，不变更 `not_accepted` 验收状态。

| 规则 | verdict | 已有实现 | 仍有差距或边界 |
|---|---|---|---|
| OPS-08.01 六类结果分别统计 | partial | 本地传输 code/phase、取消/暂停独立状态；会话 launch_failed/crashed/cancelled；可逐案下载经用户同意的诊断 | staff 面板没有把传输、校验、安装、启动、崩溃、取消分别统计；`failed_jobs` 是服务端校验作业数量 |
| OPS-08.02 续签、Range、CDN、重试、空间与告警负责人 | partial | 对象 HEAD、目录短窗、作业 attempts、清理健康；客户端 Range code/failures/storage blocker；有值班角色和文档义务 | 缺少这些玩家事件的可查询聚合；bucket HEAD 不能替代内容 GET/Range 可用性；源仓库尚无对应阈值/路由。真实负责人、监控渠道与告警演练待部署 |
| OPS-08.03 精确版本和支持设备分组 | partial | 诊断含 release/manifest/App/slot/profile/core/module 与能力摘要 | 健康聚合只有全局目录样本及作业 state，未按游戏/精确版本/支持设备能力桶聚合 |
| OPS-08.04 样本和观察窗口、不提前宣称月达标 | implemented（源码展示范围） | 返回 `observed_at/window_seconds/catalogue_samples`；staff 展示 JSON；未声称月达标，文档明确没有生产月度数据 | 300 是配置上限；实际覆盖及实例范围仍可补充，见 C01；不代表生产 SLO 或 OPS-08 正式验收通过 |

规范依据：`docs/product/data/requirements.json:3055–3094`；`docs/engineering/06-services-api.md:97–111`；`07-build-release-operations.md:113–121`；`08-quality-governance.md:72–79`。

## D01 · P1 · 六类结果尚未接成面板统计

`services/admin/app.js:24–38` 通过通用 `load → /admin/v1/health-summary → render(JSON)` 展示摘要；`services/catalog/app.py:406–418` 只返回目录错误率/耗时、作业状态、worker、签名文件、对象可达性与清理健康。

反向追踪确认已有结构化基础：`TransferRunner.kt:38–59 → TransferFailure.kt:8–29 → Database.kt:43–54`，区分传输阶段、取消和系统暂停；`SessionController.kt:259–265、315–320 → SessionDiagnostics.kt:14–77` 记录运行阶段和终态。`HallApp.kt:579–627` 仅在用户本次选择并预览后上传诊断。`app.py:286–305` 验证报告但不消费解析结果作统计；`app.py:341–351 → admin/app.js:38–50` 只提供受权附件下载。

因此“没有诊断”不成立；“已分开统计”也不成立。触发条件是多种失败/取消发生后查看服务状态，当前结果仍不显示六类客户端结果。建议先冻结最小统计事件、尝试分母、终态、去重、同意及保留规则，再接运营聚合，避免把重复诊断附件计为重复尝试。

## D02 · P1 · 交付异常信号尚未完整贯通

续签分支 `services/catalog/app.py:269–275` 校验后直接回授权，没有累计续签结果；客户端 `TransferRunner.kt:129–140` 在过期后续签重试。空间不足在 `TransferRunner.kt:114–119` 保存 waiting/storage blocker，`DiagnosticFields.kt:8–27` 不导出 blocker。Range、重试错误和 failures 已存在，不能报为完全缺失，但尚无聚合消费者；`Database.kt:46` 手动恢复会把本轮 failures 归零，也不能把该快照当历史总重试量。

`storage.py:24–31` 的生产可用性仅做 `head_bucket`，本地仅查目录存在。具体对象 GET/Range 故障可与 bucket HEAD 成功同时存在。`worker/main.py:104–115` 已有校验 attempts，`maintenance_health.py:14–51` 已有清理失败/积压/逾期，均作为反证保留。

建议补充签发/续签结果与分母、符合用户同意范围的 Range/重试/空间事件、安全内容 GET/Range 探针，并把阈值、观察窗口、值班角色及升级规则写入可执行运维配置。**没有将用户暂缓部署、未配置真实监控或负责人本身写成已经发生的线上故障。**

## D03 · P1 · 聚合缺少版本与设备维度

`app.py:581–586` 每个目录样本只含时间、HTTP 状态与耗时；`app.py:413` 只按 operation state 分组；staff `app.js:24–33` 没有这些维度的查询或筛选。

`SessionDiagnostics.kt:20–38`、`DiagnosticFields.kt:11–24`、`HallApp.kt:611–613` 的精确身份与能力是已有基础，但自愿上传的最近 100 个传输和最近 10 个会话不是全部真实尝试分母。某游戏某版本/设备组合持续失败时，当前目录全局均值不会反映其客户端结果。建议按游戏、release、App、runtime 和支持设备能力桶提供样本/尝试/成功失败/取消及窗口，少样本明确提示不足，trace 保留在受限下钻。

## C01 · P2 · 有界样本的实际覆盖可进一步说明

`app.py:79` 的 `deque(maxlen=10000)` 和 `app.py:583–586` 的 300 秒淘汰**已经保护内存和最大样本量**，schema `domain.schema.json:1410–1413` 也明确最多 10000。不存在本报告所谓“无限采样增长”。

条件边界是：300 秒内超过 10000 个目录请求时会丢弃仍在时间窗内的旧样本；均匀流量约超过 33.3 次/秒。刚启动、重启或多进程/多副本时，各 Platform 也只拥有本实例本次进程的样本。`app.py:414–417` 仍返回 `window_seconds=300`，没有实际覆盖起点、截断标记或实例范围。

建议区分配置窗口与实际 `observed_since/coverage_seconds`，补充截断/实例范围；需要全服务口径时改用有界时间桶或独立聚合。该项是条件容量与展示语义优化，**未实测此流量、未部署多副本、未断言月度达标被错误宣称**。

## 搜索和未执行边界

完整解析 `openapi.json` 与 `extensions-v1.1.json` 的路径列表，核对 `contracts.py:9–13` 合并、`app.py:659–662` 注册；追踪已有健康、诊断、反馈和续签入口。对 `services/admin`、`services/catalog`、`services/worker`、`devtools/hall_ops.py`、部署示例检索 metric/counter/histogram/telemetry/alert/Range/续签/空间相关生产消费者，没有找到上述分类与维度聚合、对应可执行告警阈值和路由。该搜索不声称仓库外的云监控不存在。

本轮未登录 staff、未制造网络/Range/空间/崩溃等场景、未使用手机、未运行任何测试、未验证公网 CDN/S3/数据库/OIDC/告警实发，也未采集月度数据。`docs/deployment.zh-CN.md:3–13` 明确实际部署暂缓；真实部署、责任人与监控运行效果仍待后续证据。
