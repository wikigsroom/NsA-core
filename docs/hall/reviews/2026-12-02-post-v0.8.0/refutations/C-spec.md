> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# C 组独立规范反证

源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。视角：SPECIFICATION。只读取指定候选和实际规范/源码；未读取 C-code 或其他反证，未改 APP-03 原记录。未执行测试、签名、存档实验、网络、浏览器、设备或虚拟化操作。

| 候选 | 处置 | 保留范围 |
|---|---|---|
| NFR-06-F1 | retain | 有权限的解除阻断流程中，证据记录新鲜度不足 |
| NFR-06-F2 | narrow | 特定 OIDC 主体格式与入口解码条件下的集成/契约风险 |
| SAVE-05-F1 | narrow | 特定同进程残留事务补偿后的启动选择失配风险 |
| SAVE-05-F2 | narrow | 源码成本优化，不是已证实的规范失败或卡顿 |

## NFR-06-F1

**保留。** ADR 0015 明确要求 “Restoration requires newly recorded applicable evidence”；手册要求修复后上传新证据，历史“曾验证”不能代替本次新证据（`0015-recovery-approval-and-evidence-consistency.md:L5`；`operations-v0.8.0-2026-12-02.md:L39-L44`）。仅判断 ID 未出现在阻断时所选列表，不满足这个时间/事件顺序要求。

已尝试否定“旧证据可能未关联”的前提：创建证据确实自动追加关联，但后续非空审核列表会替换它，故旧记录可以在阻断前被移出列表；阻断只保存当时关联的 IDs（`app.py:L533-L546,L621-L626,L652-L654`）。共享 resolver 的新鲜度分支只做 ID 排除及结果/执行身份核对，没有记录创建顺序与阻断代次的比较（`approvals.py:L61-L69`）。

**反证与范围：** 精确事实摘要、独立审核、有效权利、官方 verified、显式 unblock 和 signer 复核均已存在（`approvals.py:L31-L60`；`app.py:L637-L651`；`signing/main.py:L48-L61`）。候选需要有对象范围的审核者与发布者操作，不是匿名授权绕过。应归为 ADR 0015 的恢复完整性缺口；NFR-06.01 自身的 HTTPS/鉴权文字并没有单独定义新鲜度（`产品需求细则.md:L1417`）。未执行解除阻断或签名，实际发生率未证实。

## NFR-06-F2

**收窄为条件集成风险。** `StaffSubject` 明确为不等同内容 ID 的不透明身份，但 GET/PATCH 角色路径和旧 PUT 路径仍采用不含斜杠的 `Id`（`domain.schema.json:L5-L14`；`extensions-v1.1.json:L183-L274`；`openapi.json:L2139-L2184`）。最终兼容说明也确认 staff/OIDC 主体不透明（`completion-v0.8.0-2026-12-02.zh-CN.md:L76`）。

这说明契约/集成边界不一致，**不能仅凭 NFR-06.01 推导所有 OIDC 主体格式都必须能作为单段 URL 参数**。真实 OIDC 接入是部署输入（`06-services-api.md:L13,L22,L29`）。只有所选 issuer 使用含斜杠主体，并且实际入口/ASGI 把编码斜杠当分隔符时，才成立候选的管理失败；本轮未验证这两个事实。

**反证与范围：** OIDC 仍按精确 sub 查询角色，管理员权限和禁止修改自身仍有效（`auth.py:L73-L85`；`app.py:L429-L444`）。界面编码路径、服务按普通参数注册路由已确认（`admin/app.js:L26,L53`；`app.py:L793-L796`）。路径 schema 的 Id 文档不能独自证明大写/冒号被拒，实际 handler 只校验请求体并直接使用路径参数（`app.py:L698-L720`）。首次主机 bootstrap 仅供无管理员时使用，不是持续分配入口（`hall_ops.py:L76-L101`）。未发现提权、匿名赋权或所有主体普遍失败的依据。

## SAVE-05-F1

**收窄为同进程特定残留状态风险。** SAVE-05.02 要求旧资源、模块与兼容组，ADR 0015 要求恢复时同时协调存档与 active release（`产品需求细则.md:L977-L978`；`ADR0015:L9`）。该 Room 补偿事务已经存在，不能报告为“没有原子恢复”（`SaveManager.kt:L29-L41`）。

可保留的窄链为：已 ready 的进程留下已 indexed 的 B/g2→A/g1 交换日志及 before-import；即时恢复未完成；稍后启动先选 A，再因 A 新树不匹配而恢复 B，并补偿 active/index，最后仍用先前 A 选择构建会话/路径（`SessionController.kt:L178-L188,L198-L215`；`SaveSwap.kt:L51-L68`；`SaveManager.kt:L29-L41`）。创建会话检查空闲/策略，没有重选 active/group（`HallRepository.kt:L384-L390`）。

**重要反例：** 冷初始化在 ready 前恢复存档；普通异常立即尝试恢复；已 indexed 且新树有效时保留 A（`HallRepository.kt:L154-L164`；`SaveManager.kt:L221-L227`；`SaveSwap.kt:L51-L56`）。因此不能扩写为普通回退、一次进程死亡后的必然失配。服务/Activity 的 nonce、路径、库和租约验证仍在（`GameProcessService.kt:L41-L67`；`GameActivity.kt:L45-L65`）。完整故障链、真实跨组样例及游戏数据损失均未验证；SAVE-05.03 的实际静默降级也未证实。

## SAVE-05-F2

**仅保留优化项。** SAVE-05.03 要求显示备份及影响、明确选择，并不规定预览算法；手册明确最近 200 个归档的搜索范围，ADR 要求确认时继续全校验（`产品需求细则.md:L978`；`operations-v0.8.0-2026-12-02.md:L48-L52`；`ADR0015:L9`）。

源码成本成立：先枚举/过滤/排序整个目录再取 200；在 operation lock 中对候选目标重复 inspect，并对每个目标做 full 资源校验（`ContentRollback.kt:L26-L50`；`StorageReconciliation.kt:L18-L45`）。但 inspect 是结构/元数据检查，**不是逐目标重复散列所有归档内容**；只有 source_release_id 匹配后才散列归档（`SaveManager.kt:L155-L181`；`ContentRollback.kt:L45-L47`）。

**反证与范围：** 上限、取消检查、后台 IO 与加载文字均存在；原创公开 slot 的存档被限制为 state.dat（`SaveFormat.kt:L33-L47`；`StreamingHash.kt:L9-L14`；`MainActivity.kt:L57`；`HallApp.kt:L775-L785`；`SaveManager.kt:L170`）。操作锁保护与启动等待是实际安全控制（`MainActivity.kt:L69-L71`）。未测任何卡顿、ANR、内存或时延；最大允许值不是 2048/Fifteen 的实际样本。可复用有界元数据、缩短预览锁占用，但不能据此删掉确认时校验或唯一恢复点保护。

精确搜索模式、作用域、引用和每项限制见配套 JSON。搜索包括 `blocked_at|blocked_revision|blocked_evidence_ids`（resolver/API/signer）、`StaffSubject|subject_id|principal_id`（契约/auth/API/bootstrap）、启动恢复调用和 `listFiles|sortedByDescending|take(200)|inspect|sha256Checked|withLock`（回退预览）。结论不依赖其他作者输出或旧探针。
