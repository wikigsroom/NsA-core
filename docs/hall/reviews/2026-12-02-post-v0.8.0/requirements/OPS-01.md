> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## OPS-01 — 游戏资料与发布数据

> 后台编辑游戏 ID、名称与别名、类型、介绍、封面截图、语言、控制方式及已知限制；玩家目录和这些信息由同一份发布数据生成。

规范：`{"file":"docs/product/产品需求细则.md","start":1165,"end":1179}`。HEAD 已只读核对为 `e0de62874c0b531a95901fbffb4ae9bc220d6264`。

**Verdict:** partial · high；2 项候选待独立反证。没有运行测试或探针。

**What this demands:** 同一发布身份与资料修订；经图片验证的受控素材；完整资料才能审核且草稿发行隐藏；资料更新不写包或清单。

---

**Where enforcement lives / paths walked:**

| 规则原文 | 结论 | 已追实际路径 |
| --- | --- | --- |
| 后台编辑元数据与玩家目录使用同一 game/release 身份，名称与别名可版本化修改。 | OPS-01.01 implemented / high | JSON 编辑器 → 契约/角色/范围 → game CAS/审计；目录连接同一 game，worker 对比清单身份；修改推进代次，旧页冻结。旧 revision 拒绝、保存失败保留输入。 |
| 封面截图校验格式/大小并生成面向移动端的受控素材引用，不接受任意内网热链。 | OPS-01.02 contradicted / high，F1 | cover_url 正则 → 原样写 game → DTO → AsyncImage；cover 上传 complete 仅比真实长度/摘要，没有图片/像素准入及派生引用。 |
| 必填版本、语言、输入和限制完整后才能进入审核；草稿不出现在正式接口。 | OPS-01.03 partial / high，F2 | 版本/非空语言/输入 → 包验证 → 独立审核/精确批准；目录/详情要求 published。game 接口没有限制字段，Evidence 可选，审核没有显式限制门槛。 |
| 编辑元数据不改变已发布包的对象字节和清单摘要。 | OPS-01.04 implemented / high | updateGame 仅写 game/代次/审计；摘要来自独立 manifest。生产 RemoteSigner → 独立进程读取批准事实 → 比较摘要签名 → API 核对精确 payload。 |

关键引用（完整逐规则对象在 JSON）：

`[{"file":"services/catalog/app.py","start":547,"end":552},{"file":"services/catalog/db.py","start":98,"end":118},{"file":"services/catalog/catalogue_query.py","start":24,"end":50},{"file":"docs/engineering/contracts/domain.schema.json","start":1973,"end":1982},{"file":"services/catalog/app.py","start":604,"end":626},{"file":"services/catalog/approvals.py","start":14,"end":40},{"file":"services/signing/main.py","start":48,"end":61},{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":478,"end":485}]`

---

**Searched:** 后台游戏/发行/素材动作、契约 aliases/cover_url/asset_object_ids；服务/worker/signer/后台的 `screenshots|image/|PIL|Image\.open|resize|thumbnail|cover` 无图片处理命中；`known_limitations` 仅兼容定义、可选证据和输出共 7 行；Android URL/图片/主机检查搜索仅定位上述 Cover。逐项 pattern/scope/result 在 JSON。

**How the verdict was reached / counterevidence:** F1：授权编辑者用当前修订填 `https://127.0.0.1/cover.png` 可进入玩家 DTO；非图片 cover 只要摘要/长度相符即可 verified。现有 HTTPS、对象权限、限时授权及真实哈希仍有效，但不能完成素材准入。建议由已验证素材对象生成移动端引用。未实际访问内网，不声称连接成功、资源损耗或服务端 SSRF。

F2：games/release 不带限制仍可继续审核；加入 known_limitations 反被 game 契约拒绝。建议区分未填写、明确无、非空列表并绑定审核。版本/语言/输入、草稿发行隐藏、独立审核与精确批准均有效；不推断真实内容一定存在未披露问题。现有内部发行测试仅作路径覆盖证据。

已计入 OPT-09/30 快照、OPT-18 独立签名、OPT-32 精确批准、OPT-48 修订审计及 ADR0013–15；未重复历史缺口。

**Open questions / limits:** 版本化按 CAS/快照解释；未做历史恢复或对象前后哈希实验。不递归包解析/index_store、evidence_for、OIDC/地区供应方或图片库。无网络/浏览器/签名/设备/USB/虚拟化及状态变更探针，未读私有材料。用户暂缓的同工件真机/G0、生产隔离和部署验收不列作新代码缺陷；后续负正控制由父任务协调。
