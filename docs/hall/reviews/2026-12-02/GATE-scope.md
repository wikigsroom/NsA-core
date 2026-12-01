> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# GATE：公开交付范围与全量验收门槛的独立反证

日期：2026-12-02。源码：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。本项独立于 NFR-09 四规则，不强行增加其缺陷计数。仅阅读本地源码、账本、规范和测试体；未测试、构建、设备/USB、部署、浏览器或虚拟化，也未修改程序/规范/门禁/验收记录。

**结论：保留“当前公开交付范围与门槛适用范围不一致”的架构/验收风险。** 在当前代码与真实证据要求都不改变的前提下，公开生产 APK 仅容许原创 2048 一个游戏 runtime，但公开发布门槛要求同一精确 APK 通过双模块/双游戏与 BotW 真机项目。没有找到将内部平台 G0/BotW 与公开 2048 交付分开的 applicability 路径。仅增加设备测试/部署证据，不能解决这个集合冲突。

这不是“当前公开 APK 包含 BotW”或“已发布未验收 APK”的结论。现有拒绝会保持关闭；用户暂缓真机/部署时拒绝发行是正确行为，不能为使门禁变绿改写状态或混用 APK 证据。风险在于未来恢复验收后，当前范围仍无法按真实语义同时完成这些条件。

## 已确认的两端约束

| 约束端 | 真实来源与行为 | 范围结果 |
|---|---|---|
| 公开输入准备 | `devtools/hall_distribution.py:79-86` 只接受 chosen runtime_slot_id 集合恰为 `{nsa-2048-v1}`；`:91-95` 写 public/official provenance 和该 allowlist。 | 当前受保护公开构建只能选择一个原创游戏 runtime。 |
| 公开输入验证 | 同文件 `:27-29` 要 public/official；`:50-66` 将 runtime slots 限于 nsa-2048-v1，原生库只容许 libnsa_bootstrap.so 与 libnsa_2048.so 且标记MIT；`:67-75` 再验实际 compiled identity/hash及完整文件集合。 | bootstrap 是框架加载库，不构成第二款游戏；不能加另一游戏/BotW库或未审文件来满足双游戏项目。 |
| 公开最终构建 | `.github/workflows/android-production.yml:55-68` 走 prepare、assembleRelease，最后 APK verifier 带 `--public`、production inputs、org.nsa.hall、版本、证书和服务URL。`hall_verify_apk.py:55-59,68-88` 再执行 validate_inputs/打包registry/实际库身份校验。 | 私有双游戏输入不能正常经过这条受保护公开构建路径。 |
| 全量交付门槛 | `hall_acceptance.py:17-26` 要完整 U-001..075，除074/075外全部 accepted且有evidence；`:31-32` 逐个 device 项须为 physical_device、apk_sha256等于本次待发APK。 | 内部双游戏 APK 的真机证明不能自动替代另一个公开单游戏APK的device证明。 |
| 明确双游戏项目 | `docs/hall/data/delivery-ledger.json:325-342`：U-032“同一最终包的双游戏基线”，要求同一APK加载两个真实模块；U-033要求五轮 A→大厅→B→大厅→A。 | 与当前公开单游戏runtime集合不相容。 |
| 明确 BotW 项目 | ledger `:405-452` 的 U-040..044 属于 BotW 正式可玩性，全部 device；U-044 `:445-450` 明确实际游戏声音/同步，2048测试音不得替代。 | 不能仅测2048再真实宣称这些项目在该公开APK中通过。 |
| 最终发布 | `packaging/android_release.py:18-25` 只收一个 protected production APK，调用同一全量 check_release 后还要求record public=true、application_id=org.nsa.hall及同一hash/source；`android-publish.yml:45-57` 取指定受保护构建artifact并运行它。 | 私有debug/candidate虽可容纳两款游戏，也不是可直接交给此公开发布器的替代品。 |

`delivery-ledger.json:25-32` 的 U-002 已要求声明首发游戏/版本及公开/内测范围，但该声明尚未被门禁用于决定项目适用性。现有 ledger source_revision/apk_sha256为空、设备和部署用户暂缓，会更早拒绝；本报告考虑的是这些暂缓条件未来真实完成以后仍存在的范围冲突，不把预期拒绝误报成正在泄漏未审内容。

## 逐项尝试反证

1. **“只要把内部双游戏APK的device evidence写进ledger就能满足。”→ 推翻。** hash检查要求evidence对应本次实际APK（hall_acceptance:20-32）。即使内部先通过G0，公开剔除私有runtime并换生产签名/配置会形成另一个工件；代码没有平台证明继承的兼容关系模型。改写evidence的apk_sha256为公开APK不是真实验收，不构成合法反例。

2. **“只发内部双游戏APK，令ledger绑定它即可。”→ 推翻作为当前公开发布路径。** android_release:24同时要求 public=true及org.nsa.hall；production verifier先执行公开输入allowlist。将私有候选重命名、改JSON为public或伪造验证记录既不是当前构建路径，也不满足真实受保护产物约束。内部验证/私有分发可以另有目标，不能因此称公开APK已可放行。

3. **“scope/internal_candidates/evidence.scope字段已经分层。”→ 未找到可执行分层。** ledger顶层internal_candidates保留实际内部APK身份，U-070/U-072的evidence.scope明确仅source/desktop companion；但check_release:16-50只按固定U集合、status、acceptance_kind、hash、P0优先级判断，没有读取发行范围、候选集合、适用内容或引用APK关系。没有 scope/applicability/not_applicable/waiver 参数或分支。packaging调用也没传可筛选requirement范围。

4. **“P1/不适用项可以跳过。”→ 对本冲突不成立。** check_release:43对原规范P1组跳过P0规则检查，这是有效的既存范围边界；然而U-032/U-033/U-044固定在75项清单且全部device，U循环唯一跳过074/075。写not_applicable或保留deferred不会被接受。P0细则层 `:35-50` 还要求全部P0 accepted，无独立public/demo scope。不能从一个P1例外推导出内部BotW项目豁免。

5. **“把U-032/U-044改成source类别，或交一份表格证明即可。”→ 不作为合法反证。** 当前机器检查主要相信账本中的状态/类别/证据hash，单元夹具确实能批量制造accepted，但实际事项文字仍要求真实双游戏/BotW声音且精确APK。为了绕过验证而改类型/状态是虚报结果，不是范围设计。`services/tests/test_acceptance_ledger.py:20-35` 用人工同一证明检查机械门禁和hash拒绝，并未测试公开允许runtime与要求项目的语义适用性。

6. **“第二款使用相同2048 slot/两个同名条目也算两个模块。”→ 不成立。** 公开 allowlist只包含nsa-2048-v1和它的唯一主库，`hall_native.py:43-48` 拒绝重复主库/slot；U-032要求两个真实模块，U-044明确不能用2048测试音替代。两份不同资源或重复条目不是相应的BotW运行能力证据。

7. **“G0要求可只在内部平台验证一次，不影响公开范围。”→ 文档上有分层意图，代码尚未承接。** `docs/engineering/08-quality-governance.md:89` 把平台G0、干净候选G1、可靠性G2、正式内容范围G3区分；ADR0011:9-11又明确内部商业模块APK私有，source/tool release不会自动打开G0等门槛。这可以成为设计分层的依据，但当前公开发布器引用同一全量、单一APK账本，不能用文档意图反证实际hash绑定冲突。

8. **“v0.5.2已经正式发布，说明全部门禁已通过。”→ 推翻。** `release.yml`是独立source/desktop companion链，不调用android_release/check_release。ledger U-070/U-072各自scope明确配套工具；U-074仍正式Android待交付、U-075仍设备验收暂缓。配套release成功与当前冲突可同时成立，不能因此否定历史回读或宣称Android全套已放行。

## 对交付的影响与需要明确的决策

建议作为独立 **GATE-P1：公开范围/平台验收关系未闭合** 记录；严重性表示它阻断当前目标中的正式公开Android交付路径，不是设备运行崩溃或未授权公开事件。当前安全行为是继续拒绝。

后续应由明确的范围决定与ADR/CR统一三类事实：内部平台G0验证的APK/两款游戏、BotW专项实验/可玩性验证、当前公开产品APK及其允许内容。若允许“内部平台能力证明＋公开有限内容产品验收”，需定义可以继承的证明及不能继承的device/升级/存档项目，并对公开最终APK保留真实、精确工件的必要验收；原有BotW和完整目标仍作为开放事项，不能悄悄删除或标通过。若交付仍要求公开同包双游戏/BotW，必须先形成对应可交付内容与运行模块的受审方案，再同步允许范围和真实最终工件验收。

这些是需要形成一致约束的选项，本审查没有替用户选范围、放宽门禁或改allowlist。不能只把accepted改绿、去掉hash匹配、取消真机条件，或把私有商用模块塞进当前公开2048包。

## 最小后续验证与 notChecked

无需构建即可先补一个声明式适用关系检查：给定公开runtime/content scope与固定验收项，必须能解释每个必需device项目在该scope下如何真实执行、绑定哪个工件；含另一个工件的平台证明时明确独立身份/关联及继承规则。以当前“仅2048、要求同APK双模块/BotW”的组合，应报告范围不一致，而不吞掉门禁或伪造证明。随后任何获批范围实现仍要实际候选、设备和部署验证。

本次没有运行此检查或现有测试，没有检查真实production环境/密钥/部署/线上APK，也不推断当前公开附件含BotW。搜索限于当前acceptance、distribution、APK verifier、Android构建/发布workflow、ledger/requirements与对应工程/ADR；未发现scope例外路径。全部状态保留，不修改源报告或账本。
