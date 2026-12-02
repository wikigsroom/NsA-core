> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## UPD-06 — 下架与紧急阻断

> 下架和紧急阻断分开：普通下架停止新下载；确认严重故障的特定版本可在下一次同步后阻止再次启动并给恢复入口。不远程删除玩家存档；离线设备不能保证即时收到服务端撤回。

规范：{"file":"docs/product/产品需求细则.md","start":1115,"end":1128}。源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。

**Verdict:** partial · confidence: high。1 个待独立反证候选。源码判定不提升验收；公开范围为原创 MIT 2048/Fifteen。已读 ADR0013–0015，并计入 OPT-01–56，尤其 OPT-17/32/36/40 已修控制。完整检索与调用记录在配套 JSON。

---

**UPD-06.01**

> 普通下架停止新下载但默认保留已安装开放内容使用；紧急阻断独立按版本施加。

**partial。** 新授权必须 published；原有未过期授权可按 ADR0014 续用，不报成新下载漏洞。已有安装由 preflight→createSession 按 release 精确拒绝 blocked。差距是 F1 的 blocked→unlist。依据：[{"file":"services/catalog/app.py","start":142,"end":149},{"file":"services/catalog/app.py","start":277,"end":310},{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":403,"end":421}]。

**路径：** enqueue→manifest→grant；我的游戏→SessionController→预检/会话。`unlistRelease|unblockRelease` 定位 API/角色；测试覆盖详 JSON，均未执行。

---

**UPD-06.02**

> 阻断策略有单调序号、原因和恢复入口，下一次同步后限制新启动，不远程删档。

**implemented。** 签名 epoch/reason_code→事务 facts→初始化重建阻断；预检及最终会话创建共享 policyLock 重查。管理游戏可检查更新或选择旧版/备份；取消/失败结束会话并保留存档。依据：[{"file":"services/catalog/policy.py","start":41,"end":62},{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":352,"end":389},{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":298,"end":306}]。

**检索/边界：** `updatePolicies\(` 覆盖初始化至启动/下载拒绝；`deleteResources|clearCache` 定位显式玩家动作，策略只写 facts。UI为通用指引；失败/取消及删除依据见 JSON。

---

**UPD-06.03**

> 完全离线设备无法即时得知服务变更，客户端不得宣称实时全网撤回。

**implemented。** 同步异常仅让 offline_permitted 内容使用已有策略；取消仍传播，已知本地阻断仍拒绝。UI只说明缓存与离线策略。依据：[{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":392,"end":415},{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":221,"end":221}]。

**检索：** `实时|全网|远程停用|瞬间`，android/app/src/main 的 Kotlin/XML，0 命中。未检验外部宣传或同步时延。

---

**UPD-06.04**

> 解除阻断也需新可信策略记录，旧缓存不能覆盖已知更高序号。

**partial。** 验签、防回放及正常解除已实现：同 scope 低 epoch/同 epoch 不同摘要拒绝；逐 release 高水位合并，范围遗漏不清阻断。partial 仅指适用 ADR0015 审核被 F1 旁路，不是旧缓存或无效签名可解除。依据：[{"file":"android/app/src/main/java/org/nsa/hall/security/PolicyState.kt","start":7,"end":33},{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":340,"end":373},{"file":"services/catalog/approvals.py","start":44,"end":70}]。

**检索：** `policyReplayCannotClear|policyEqualEpoch` 定位防回放用例；测试均未运行。`deleteFacts|deleteFact("policy` 未找到策略删除调用。

---

**UPD-06-F1 · code_gap · high**

已 blocked 的发行可被普通 unlist 间接恢复新启动。只有 publish/unblock 调批准检查，unlist 无 blocked 前置限制；有项目权限的 oncall 亦可调用。CAS、幂等及审计不代替恢复批准。独立 policy signer 直接签当前状态为较高 epoch 的 unlisted；客户端替换 blocked 后，启动策略不再拒绝。关键引用：[{"file":"services/catalog/app.py","start":637,"end":655},{"file":"services/signing/main.py","start":143,"end":160},{"file":"services/catalog/policy.py","start":36,"end":62},{"file":"android/app/src/main/java/org/nsa/hall/security/PolicyState.kt","start":22,"end":33},{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":378,"end":389}]。

**前提与观测：** 已有 ready 安装/可信清单且同步过 blocked@N；有项目权限人员合法 unlist 后，同端点/范围同步新策略。key与其余启动约束仍须通过。预期越过策略启动检查；未执行，未证明原生启动成功。

**反证：** OPT-32 正常 unblock 已要求独立审核与新适用证据，其现有回归覆盖此流程；新清单 signer 仍要求批准，因此候选限已有安装。旧状态机列有 blocked→unlisted {"file":"docs/engineering/contracts/state-machines.json","start":387,"end":394}；后来 ADR0015 要求恢复前独立审核 {"file":"docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md","start":5,"end":5}，下架转移不应隐含释放严重阻断。

**建议：** 独立保留严重阻断状态，或 blocked→unlisted 同样要求恢复批准；补 oncall/publisher 转移及客户端合并回归。先独立源码反证，后续合成检查由父审查协调。

---

**限制：** 只读源码和相关测试，未运行测试、网络、浏览器、签名/状态探针、USB/设备或虚拟化；未读私有材料。SaveManager/SaveSwap/ContentHealth、资源与原生组件止于需求调用边界，不评价性能或实际存档耐久。真机/部署为用户暂缓门，不计新增代码缺口。
