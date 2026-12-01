> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# NFR-02 独立反证

2026-12-02；基线 `95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。独立复读 [NFR-02.md](NFR-02.md)，重点寻找能够推翻 F01、F02、F05 的上游约束、允许有界 DOM 的设计决策及历史规模证据；同时复核 F03/F04 的定性。没有运行测试/产品代码、构建、设备、部署、浏览器或虚拟化环境；只新增本反证报告。

## 逐项裁决

| 原项 | 裁决 | 独立结论 |
| --- | --- | --- |
| F01 · worker 由索引决定一次 read 长度 | **保留，P1；高置信静态缺陷** | 找不到生产上游 8 MiB 长度语义检查。固定 chunk_size 字段不约束每项 length，制作器默认 8 MiB 不限制其他合法上传输入。触发需要 builder/verify 权限；不是匿名外部下载者可直接调用。没有实际 OOM 观察。 |
| F02 · 有界索引全量 DOM/复制 | **保留但限定：P2 规范偏差与性能优化** | NFR-02.01 明确要求索引流式，实际是全量解析；未找到 ADR 允许 DOM 替代。但消费者输入与项数确有硬上限，因此推翻“索引元数据无限增长/等同整包入堆/必然 OOM”的任何解释。原报告本身已经保留了这些限制。 |
| F03 · 大哈希与恢复读缺少中途取消检查 | **降级为优化/验收问题，不单独计确认功能缺陷** | 无回调的长读取成立，但 NFR-02 没给取消响应的秒数/字节预算；已持久命令并有后续检查，不能仅凭缺中途回调判违反既定时限。完整提交临界区还明确允许完成。需要测试预算，不能声称“取消失效”。 |
| F04 · ZIP 中央目录前置预算与运维恢复预算 | **拆分：worker CEN 保留 P2 资源边界风险；运维备份部分降为独立建议** | 本机 Python 标准库确实先全量读取 CEN，之后才进入服务校验；文件项上限不能消除此前读取。没有测内存耗尽/生产版本，不据此声称线上故障。运维备份需要密钥、隔离目标且不是玩家资源安装，应独立列 ops 容量建议，不与 worker 同根因或作为 NFR-02 玩家乐观/悲观结论混算。 |
| F05 · 规模验收 | **保留为当前候选验证缺口；明确已有历史大包成功** | 仓库确有 15,354,465,247 字节、41,086 文件真实下载安装记录；足以推翻“从未覆盖 >4/10 GiB 或四万文件”。未发现同规模取消/恢复及内存/空间曲线验收；现有 PSS 样本是游戏切换后的大厅样本，不能替代安装曲线。用户已暂缓当前真机验收，不把待测项计作新增开发失败。 |

## F01：逐一排除上游补偿

1. **正常制包器**：[content_tools/package.py:18](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/content_tools/package.py#L18) 固定 `CHUNK=8*1024*1024`，`:75–80` 按该值生成块。这保证自己的正常输出，不保证经 admin 上传的其他索引。
2. **上传授权**：[app.py:469](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/app.py#L469) 至 `:481` 按对象字节数选择 single/multipart；multipart 是 64 MiB 一段、最多 10000 段。这里的 upload parts 与内容 chunk-index 两套身份不同，允许数 GiB 对象，不能限制 worker 每次 read 为 8 MiB。
3. **上传完成**：[app.py:499](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/app.py#L499) 至 `:518` 验证所有上传段、最终对象 size/hash，然后 artifact=verified；不解析 chunk-index 或执行块长度语义校验。`verifyReleaseArtifacts` 在 `:531–540` 登记 worker operation，同样没有该检查。
4. **worker 输入**：[main.py:80](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/worker/main.py#L80) 至 `:91` 绑定对象引用、限制索引原始字节为 64/16 MiB、比 release/object identity，再调用 verify_archive。索引文件很小而声明 length 很大，仍满足索引原始字节限额。
5. **schema**：[chunk-index.schema.json:15](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/contracts/chunk-index.schema.json#L15) 固定 `chunk_size_bytes="8388608"`，但 `:30–31` 的每项 length 只引用 ByteCount；没有 `length <= chunk_size` 或块数等式。ByteCount [domain.schema.json:13](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/contracts/domain.schema.json#L13) 的 signed64 最大值写在 description，pattern 本身允许最多 19 位；[contracts.py:13](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/contracts.py#L13) 只是 JSON Schema 调用，没有补充语义分派。
6. **真正读取点**：[packages.py:62](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/packages.py#L62) 至 `:75` 只检查块 index/offset 连续性，然后 `read(int(length_bytes))`，读完后比长度/SHA/整档总量。一个合法 STORE ZIP 若超过 8 MiB，只声明一块覆盖完整归档，字段固定 chunk_size 仍写 8388608；按静态代码可先通过展开校验，再请求与完整归档等大的 bytes 分配。无需先构造 10 GiB 文件才能用较小输入验证错误长度会走到读取。

**确实存在但未连接到生产的严格实现**：[verify_baseline.py:96](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/verify_baseline.py#L96) 至 `:103` 的 `chunk_semantics` 正确核对块数、固定 offset 和每项/末块长度，`:58–62` 也检查 Long.MAX_VALUE。该工具的调用对象是文档 examples 和 negative vectors（`:377–382`），报告作用域明确是 documentation and contract conformance（`:493–501`）。对 `services/catalog`、`services/worker`、`content_tools`、Android 生产源码和 devtools 检索 `verify_baseline|chunk_semantics|file_semantics|MAX_LONG` 没有生产调用命中。因此不能把“基线测试通过”当作实际上传输入已执行此语义约束。可以复用这套意图建立生产校验，不能靠测试辅助函数存在宣布修复完成。

**对原报告严重性的限制**：正常制包输出是固定块，Android [TransferRunner.kt:181](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt#L181) 和恢复 [StorageReconciliation.kt:69](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/StorageReconciliation.kt#L69) 都限制 1..8 MiB。这是发布 worker 的边界缺陷，不能泛化为手机正常下载必然全包入堆。超出 Python 可表示读取长度的极端文本可能先抛 OverflowError，也不能反驳几 GiB 的合法整数读取案例；没有必要以极端 Long 输入或真实 OOM 作唯一证明。

## F02：硬上限成立，流式约束仍未满足

Android [TransferRunner.kt:137](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt#L137) 至 `:164` 下载索引时逐块落盘、验证实际长度/SHA，随后 `file.readBytes()` 进入 `strictObject`。后者 [Trust.kt:107](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/security/Trust.kt#L107) 至 `:138` 全量 UTF-8 文本、递归 JSONObject/JSONArray；[HallRepository.kt:401](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L401) 再把数组转列表。安装器 `Installation.kt:143–146` 建列表/字典/规范化路径集合；`StorageReconciliation.kt:22–25` 还在 raw 哈希成功前无条件进行 canonical 再编码。

服务端也由 [storage.py:47](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/storage.py#L47) 的 `read(maximum+1)` → strict_json → files/expected/casefold 集合，确非逐项解析。**同时，这个 maximum+1 和后续拒绝确实存在**；Android 的 64/16 MiB 上限、250000 文件和块数上限也存在。固定上限能让最坏元数据输入有限，不能把完整文本、DOM、各集合和编码副本的实际 heap 峰值直接认作 64 MiB。

[requirements.json:3220](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/product/data/requirements.json#L3220) 明确写“索引处理流式执行”；工程 `04-transfer-install-save.md:49` 只是声明 byte/count/path 硬上限，没有说“允许 DOM 替代流式”。ADR 0004:17–21 只说明归档/chunk 摘要合并顺序读避免额外遍历，未豁免索引要求；其余 ADR 也未检得相关豁免。故**保留 NFR-02.01 规范偏差**，但没有证据单凭 DOM 就认定 NFR-02.03 已发生无界内存或当前手机内存不足。

初始化/launch 的 IO 调度也不能被误读为主线程卡死：实际启动检查 [SessionController.kt:168](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt#L168) 明确 `withContext(Dispatchers.IO)`，`:169` 在 operationLock 内执行 preflight，后者 `HallRepository.kt:325` 进入安装记录检查。可描述延迟和锁占用的优化候选，不应无测量给出 ANR、OOM、特定手机 RAM 或耗时数字。

## F03/F04：限制缺陷与性能候选的边界

F03 的代码事实保留：`Trust.kt:14` 的 1 MiB 文件哈希循环没有中途取消回调，`TransferRunner.kt:213–218` 最终归档哈希前后才有 checkpoint，安装单文件摘要 `Installation.kt:173` 也无回调。**但检查在阶段之后仍会发生**；用户意图在 Room 内单独持久化（`Database.kt:40–50`），不证明取消后继续激活；规范 `04-transfer-install-save.md:68` 还明确规定提交最短临界区不任意取消。NFR-02.02 要求检查取消/恢复，没有明确规定此循环必须可随每个缓冲取消。把 F03 计为等待定义预算/测量的优化即可，不能据此直接标 `contradicted`。

F04 的 worker CEN 事实独立确认：`packages.py:32` 构造 ZipFile，`:33–35` 才比项数；本机 `Python313 zipfile:1450`（所读宿主 Python 源码，非仓库文件） 取得 `size_cd`，`:1468` 执行 `fp.read(size_cd)`，`:1490–1492` 再逐条创建 ZipInfo/extra/comment。上传对象总大小虽然有上限，却可远大于 8 MiB/64 MiB 元数据预算。`expected` 先限 25 万不代表 ZIP 构造前已限制实际 CEN size/count/extra；该风险在本机版本成立，生产解释器/内存峰值未知。Android 手写 CEN 检查使用小尾部与固定头，不足以推断 Java/libcore ZipFile 的具体分配；原报告也未把它列为已证实的 Java 全量堆分配，保持此限制。

备份恢复 `devtools/hall_backup.py:147–174` 确实没有独立展开预算，manifest 在展开后才全量读取，但这是持有认证密钥的运维恢复；目标必须不存在、先在隔离目录解密/解包，最后 rename。建议移到运维恢复容量专项，不与玩家下载资源风险叠加为同一 P2。worker 全局展开量最终才比较的事实也成立（packages.py:50–59），与 PKG-04-F3 同一代码边界，应避免跨报告重复计数。

## F05：历史成功能反驳什么

| 历史/现有证据 | 反驳结果与限度 |
| --- | --- |
| [implementation-status.md:89](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/hall/implementation-status.md#L89)，[storage.md:21](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/hall/storage.md#L21)：归档 15,354,465,247 字节，41,086 文件，展开 15,346,165,157 字节，约 14.39 GiB 安装占用，真实 App 下载安装。 | **推翻“没有任何实际规模测试/规模数据”**。一份数据集同时超过 >4 GiB、>10 GiB、四万文件；本轮没有复读私有数据或重测，只认可已有记录的明确范围。 |
| [transfer-round-2026-11-07.md:45](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/hall/transfer-round-2026-11-07.md#L45)：最终 transfer 分配 4 KiB，旧完成 BotW 归档清理。 | 证明历史清理观察；不是同规模下载途中取消/恢复、峰值磁盘曲线或物理断电全矩阵。该轮新下载是 191 字节 2048（`:42`），不能把它称为重复 15 GiB 下载故障测试。 |
| [native-build-round-2026-11-07.md:54](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/hall/native-build-round-2026-11-07.md#L54) 至 `:56`：五轮 A→B→A，事后大厅 PSS 五个样本约 106740–108195 KiB。 | **反驳“从无 PSS 样本”**，但这些是已安装后游戏切换的大厅样本，不是下载/索引/解包阶段峰值，不反驳 U-053 曲线待验收。`:50` LOW_MEMORY 也是游戏运行期观察，不能转嫁为安装 DOM 已 OOM 的证据。 |
| [hall_smoke.py:286](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/devtools/hall_smoke.py#L286) 至 `:330`：可选实际 BotW 安装流程。 | 已装时 `:297–298` 直接成功返回；循环仅观察阶段，未注入大包中断或采集内存/空间曲线。工具存在本身不证明当前候选覆盖了全部故障。 |
| [delivery-ledger.json:535](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/hall/data/delivery-ledger.json#L535) 至 `:542`；requirement-acceptance.json:2841–2872。 | U-053 明确 deferred_by_user、evidence=[]；四规则 unverified_current_candidate。用户暂缓验收，保留为计划与证据差额；不擅自执行，也不据此宣称整个程序未开发。 |

因此原报告 F05 的谨慎表述基本成立，无须推翻“当前候选全套待验收”。需要收窄的是任何后续汇总中可能形成的“从未做过符合规模的真实包/没有任何内存记录”表述。工程 [08-quality-governance.md:77](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/08-quality-governance.md#L77) 还要求 ≥10 GiB 自造归档、≥40000 小文件跨中断及空间实际分配对账，已有私有游戏的一次完成不能自动替代这套计划。

## 反证搜索与最终使用建议

重新检索生产调用链中的 `chunk_size_bytes`、`length_bytes`、`8388608`、`ByteCount`、`verify_baseline`、`chunk_semantics`、`MAX_LONG`；逐段读 upload grant/completion/verify、worker 与 packages、schema/validator/Signer、Objects.read。检索 `JsonReader`/`ijson`/DOM/索引流式/有界索引和全部 ADR，未找到将 DOM 方案接受为规范替代的决策。检索 hall 历史的 4/10 GiB、40000/41086、PSS/RSS/heap、取消/恢复；复读原报告所引具体历史和新找到的五轮 PSS 上下文。一次 PowerShell 路径 wildcard 搜索报错后，改为显式目录检索；没有将搜索报错或未命中直接当作缺失证明。

交付汇总建议：**F01 是可直接修复的确认代码缺陷；F02 是有界实现与明确流式规范的差异；F04 worker CEN 是未前置限额的资源风险；F03、F04 运维恢复和 F05 则分别列为优化、运维建议、用户暂缓的验收工作。** 不重复计算 PKG-04 的全局展开/索引一致性边界。不提供未经测量的手机内存需求、OOM/ANR 或性能通过结论。
