> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# EI · 独立规范反证

源码 `e0de62874c0b531a95901fbffb4ae9bc220d6264`；specification 视角。结论：**2 retain / 4 narrow / 1 reject**。下列路径相对 `E:\dev\sandbox\游戏移植\nx2android`；精确引用对象见匹配 JSON。

1. **DL-11-F1 — narrow。** `.03` 明确网络阻断不能移除用户暂停，工程 `05-data-state.md:99` 同样把意图独立保存。`Database.kt:45-48` 的移动网络同意却写 run；`HallApp.kt:647-650` 当前将“允许此任务使用移动网络”和“继续”分别呈现，保留其未说明合并继续的差异。前提是已有计费阻断、仍可处理的通知 Pause 留下 pause+blocker，再点击网络同意；该通知窗口没有复现。用户明确同意移动数据，不能称静默计费，清楚写明的“允许并继续”也可合法合并。关键规范：细则 `:487-490`；代码：`HallRepository.kt:322-335`、`TransferScheduling.kt:97-119`。

2. **PKG-05-F1 — narrow。** 提交前复检有明确依据（工程 `04-transfer-install-save.md:39-45`），而非把初始峰值永久保留。最后内容预算检查在 `Installation.kt:171`；其 `:90-123,190-216`、`InstallCommit.kt:26-58` 没有同类提交预算，备份检查 `SaveManager.kt:86-96` 只有 bytes+64MiB。保留候选在最后展开后/等待恢复时 free 下降的窄情况；应查尚需新增工作+余量，完全归档、已展开/索引及旧版不能重复加。已有余量、阶段检查、同卷提交、OPT-33/35 恢复保护不被否定，未证明 ENOSPC 或丢档，也不保证复检后其他 App 不占空间。规范：细则 `:628-637`；预算实现 `StorageBudget.kt:3-10`。

3. **PKG-09-F1 — narrow。** `.02/.03` 要求关键配置快验和损坏降级，没有要求所有大资源每次 SHA-256。公开 2048 的 `game.c:232-253` 启动必读 rules.tsv；等长且合法范围内的参数变化可通过语义解析，默认 `StorageReconciliation.kt:18-50` 只核文件存在/长度，摘要在 full 分支。保留这个小型启动必需配置的完整性判定缺口；不把所有 RomFS、Fifteen 文件或任意游戏扩为 critical。`package.py:52-63` 的 resource 标签不改变实际配置作用。元数据、内置库、初装/完整校验保护都存在；仅在私有文件已变且其他守卫通过的条件下成立，没有修改或执行复现。规范：细则 `:692-701`。

4. **PKG-09-F2 — retain。** `.03` 的“标为 repair_required”是明确要求。初始化后新缺失在 `HallRepository.kt:404-421` 被 require 拦住，但没有写安装降级；`SessionController.kt:176-188,221-222,335-348` 失败收尾也不改该状态。已有冷对账 `StorageReconciliation.kt:52-55`、S31 `Installation.kt:321-333` 会降级，是重要反证但不覆盖热大厅本次发现。前提是 ready 初始化之后文件/READY 才消失、尚未做另次冷对账/S31；本次启动在创建新会话前已被阻止，不能报告缺失内容实际执行或无修复入口。规范：细则 `:700`、设计 S08 `03-screen-specs.md:330-336`。

5. **PKG-09-F3 — reject。** 引用的 `.04` 允许完整包并要求实际下载量，S31 要求计划、受影响状态和保档恢复；没有规定所有完整修复必须重取同一 release，或历史 A 永远有重新下载 UI。源码确由检查活动 A 转取目录 B（`HallApp.kt:390-396`、`HallRepository.kt:220-241`），但 `:416-422` 确认 B 的实际字节，enqueue `:293-306` 及安装 `Installation.kt:90-103` 仍验签/授权/slot/存档与备份。B 不兼容被正确拒绝、或用户偏好只修 A，不足以推出同版保证。规范：细则 `:692-701`、页面 S31 `:456-459`、设计 `:1056-1066`。不另造目标说明缺陷；A/B 实际授权未验证。

6. **UPD-02-F1 — narrow。** `.04` 和 S26 明确当前/可用版本与相关大小的可见事实（细则 `:1059-1062`；页面 `:386-391`；设计 `:894-915`）。`HallApp.kt:270-304` 共用目录新版 currentDetail 的版本/字节，而继续动作对应 active 旧版；`:589-616,633-653` 的同名任务卡不显示目标版本。保留展示不足，前提为 A/B 不同或同游戏多版本任务；不要求所有页重复所有历史归档成本。active 安装/开始及 task.id/releaseId/manifest/total 已分离，OPT-40 支持/阻断也存在，不能说实际按钮执行半包或字节串账。未做 UI 设备验证。

7. **UPD-06-F1 — retain。** 旧状态机确允许 blocked→unlisted（`state-machines.json:378-394`），`.04` 单看允许新可信解除；但较新 ADR0015 `:5` 要求保持 blocked 完成新证据与独立恢复审核，`.01` 又把严重阻断独立于普通下架。`app.py:637-655` 对 unlist 不走批准解析器；oncall 有 unlist、无 unblock（`auth.py:23-44`、OpenAPI `:1997-2001,2134-2136`）。隔离 signer 仍从当前行状态签新策略（`policy.py:36-62`、`signing/main.py:143-164`），Android 接受更高 epoch unlisted 并以当前 state 决定新会话（`PolicyState.kt:7-33`、`HallRepository.kt:352-389`）。故保留**有项目范围权限的已安装内容恢复旁路**；正常 unblock 的 OPT-32、新清单签名批准、CAS/幂等/审计、隔离私钥和回放保护均有效，不能外推匿名、新下载或私钥泄露。前提含真实范围/当前 revision、可信 policy signer 与同步成功及其余本地启动条件；没有发请求或签名实验。

检索边界：提交预算查询定位仅 Installation171；同版/同 release 修复保证检索未找到，增量补丁基线不混版不支持该推论；policy/approval/blocked_revision/unlist/unblock 检索与直接读取确认普通下架未保留独立阻断。精确 pattern/scope/result 已写 JSON。

仅写 EI-spec.md/json，未读 EI-code 或其他反证，未改 APP-04、程序、规范、测试、账本、Git 或其他输出。无测试、探针、构建、状态变更/签名实验、网络、浏览器、设备/USB、虚拟化或私密材料。ADR0013–0015 优先，公开范围仅原创 MIT 2048/Fifteen；相关已有保护已计入反证，设备/部署延期不算 bug。
