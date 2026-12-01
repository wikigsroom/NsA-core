> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# PKG-04 独立复查

审查日期：2026-12-02。代码快照：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。范围仅为 PKG-04 的四条细则；不把相邻需求的缺失归入本需求。

已阅读根 `AGENTS.md`、`CLAUDE.md`、requirements/defaults、安装工程规范、ADR 0008，以及下面列出的制作、发布、安装、恢复与持久化调用链。本轮只读源代码与既有测试源码，未运行产品代码、测试、构建、手机、部署、浏览器或虚拟化环境；未改程序、规范和验收状态。以下“确认”指静态路径和条件成立，尚未经本轮动态复现。

## 原文与结论

原始需求位置：[requirements.json](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/product/data/requirements.json#L1426)。主张是“解包采用受控临时目录，限制路径、文件数量、展开大小和链接类型；拒绝越界路径、重复冲突、非法链接和超过声明范围的内容。失败时不污染已有安装。”

| 细则 | 原文规则 | 静态结论 | 依据与边界 |
| --- | --- | --- | --- |
| PKG-04.01 | 只在专属 staging 目录解包，逐条按已验证文件索引比对路径、长度和摘要。 | implemented；高置信 | Android 的对象索引先按签名清单的长度/SHA 验证，再传给安装器；目录按 transfer identity 派生；ZIP 项逐条按原样路径、长度、实际输出 SHA 检查。旧版 v1 暂存命名兼容和唯一任务所有权一起使用。没有发现正常内容绕过逐文件验证或直接写进现有安装的路径。 |
| PKG-04.02 | 拒绝绝对路径、上级目录、链接、设备节点、重复或冲突路径、未声明文件及不支持压缩方法。 | partial；高置信 | 客户端大部分拒绝条件成立；发布端缺控制字符和父子文件冲突的拒绝。发布端可 verified 的两类包最终在客户端拒绝或文件写入时失败，见 F1/F2。不是已证明的目录越界或旧版破坏。 |
| PKG-04.03 | 限制索引字节、文件数量、单条路径和展开总量；流式累计真实写入而不信任 ZIP 头。 | partial；高置信 | Android 的 64 MiB 索引/25 万文件/1024 UTF-8 字节/32 层与逐次写入总量检查成立。发布端未核对索引汇总字段与真实内容、也未在每次解压读出时以 manifest 总量提前拒绝，见 F3。 |
| PKG-04.04 | 失败仅清理该安装的 staging，保留旧有效版本、下载可信段和用户数据。 | partial；高置信 | 旧版、可信下载段和用户数据的隔离基本成立；解包阶段异常后的未验证 staging 没有失败清理路径，会延迟到重试/取消，见 F4。VERIFIED 之后保留可恢复候选和唯一旧副本属于有意保护，不作为 F4。 |

本需求源数据仍为 `not_accepted`，本次复查不改变其状态。四条规则均已逐条审查；该结论不表示整仓需求、实际手机或线上部署验收。

## 可核实的差异

### F1 · P2 · 制作/发布路径规则与客户端规则不一致

**对应**：PKG-04.02；规范 [04-transfer-install-save.md:51](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/04-transfer-install-save.md#L51) 明确拒绝控制字符。

**证据**：共享制作/验证函数 [packages.py:10](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/packages.py#L10) 只拒绝 NUL、冒号、反斜线、绝对前缀、空/点段、尾点/尾空格、超长/层级和非 NFC；不检查其他 ISO 控制字符。制作入口 [package.py:51](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/content_tools/package.py#L51)、发布验证入口 [packages.py:25](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/packages.py#L25) 与 ZIP 项检查 `:38` 均复用此函数。文件索引 schema [file-index.schema.json:25](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/contracts/file-index.schema.json#L25) 的路径 pattern 也不拒绝 `U+0001`。

**逐例条件**：

1. 一个普通文件命名 `a\u0001.bin`（此处表示真实 U+0001 字符），索引和 ZIP 使用相同路径，长度/SHA/分块等均正确：发布端此路径检查通过；Android [Trust.kt:55](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/security/Trust.kt#L55) 的 `Character.isISOControl` 拒绝。
2. 路径使用真实 `U+007F` 也是相同差异。此字符不是 `safe_path` 明确拒绝的 NUL，也不受当前 schema 路径 pattern 排除。两个例子都只需普通文件 ZIP，不依赖链接或特殊节点。

**可达性与影响**：有 builder 权限的正常制作/上传输入即可触发，无须获得内容签名私钥。worker [main.py:91](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/worker/main.py#L91) 校验后会执行 `signer.envelope`（`:95`）并把 release/manifest 设为 verified（`:141–145`）；审核通过后可能向用户提供必然安装失败的控制字符包，浪费下载与安装尝试。没有证明外部匿名调用者可直接发布，也没有证明越界写。

**已尝试反证**：schema validator 仅执行 Draft202012Validator（[contracts.py:13](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/contracts.py#L13)）；没有附加路径语义检查。签名只证明这些字节获准，不补充客户端路径规则。原始 NUL 会被 `safe_path` 拒绝，因此没有用 NUL 作为可触发例。规范要求 NFC 的检查已经实现，不将其列为缺陷。

**建议验证/修复**：制作、worker、Android 共用协议测试向量；以实际 U+0001、U+007F 验证发布前拒绝。统一路径规则时保留客户端独立验证；不要放宽客户端以接受控制字符。Windows 文件名可表示性另见文末补充建议，不作为本确认缺陷的客户端必拒条件。

### F2 · P2 · 发布端没有识别“文件是另一文件的父路径”的冲突

**对应**：PKG-04.02“冲突路径”。

**证据**：[packages.py:25](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/packages.py#L25) 用全路径建立字典，`:28–30` 仅按完整字符串 `casefold` 去重；`:34–58` 可以逐项验证这两条普通文件内容，未检查所有父路径是否也是声明文件。Android [Installation.kt:145](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L145) 同样仅做完整路径去重和 lowercase 去重，直到 `:160` 创建父目录/打开输出文件才暴露冲突。

**逐例条件**：

| 索引与 ZIP 文件名 | 发布端结果 | Android 结果 |
| --- | --- | --- |
| `data`、`data/config`，两者均普通文件，声明/SHA/总量正确 | 不重复、均为 safe_path，静态路径可完整通过 verify_archive | 任意顺序都不可物化：先写 `data` 时后者父目录是文件；先写后者时 `data` 已是目录。最终 I/O 失败。 |
| 同一组 `data`、`data/config`，交换 ZIP 项先后顺序 | 仍不属于重复完整字符串，仍能逐文件完成服务端校验 | 先创建 `data/config` 将使 `data` 成为目录，再打开 `data` 为文件失败；两种顺序都不能安装。 |

**影响**：正常 builder 上传格式有效但语义冲突的包后，worker 可产生 verified 发行，客户端下载全部内容后才出现 I/O 错误。该输入不会被当前创建普通文件的代码转化为越界写，旧版仍受隔离。

**已尝试反证**：制作工具从真实文件系统遍历，通常不会自行产生精确父子文件冲突；这不是发布接口对外部 ZIP 的充分保证。ZIP 索引 schema 仅约束每条字符串和数组长度，没有相互前缀约束；大小写全名去重不足以处理父子冲突。`safeChild` 的规范化/根归属检查也不检查文件集合之间的关系。客户端最终 I/O 拒绝保护了安装目录，却不能使发布端的验证结论成立。

**建议验证/修复**：两项正常文件构造最小包并保持摘要/索引合法，确认 worker 在解压读取前拒绝；对所有路径及其父路径做统一规范化后的文件/目录集合冲突检查。覆盖两种 ZIP 项顺序；大小写父路径关系另列平台约定向量，不与这个精确父子冲突的必败例混算。

### F3 · P2 · worker 可验证通过与真实内容不一致的索引汇总字段

**对应**：PKG-04.03；[04-transfer-install-save.md:53](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/04-transfer-install-save.md#L53) 规定“文件索引长度和总和必须一致”。

**证据**：[packages.py:24](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/packages.py#L24) 取 `index['files']`；`:26` 核对字典数量、数组长度和 `manifest['file_count']`，没有读取 `index['file_count']`；`:58` 只核对实际展开量与 `manifest['unpacked_bytes']`，没有读取 `index['unpacked_bytes']`。schema 对这两个字段分别验证类型/范围（[file-index.schema.json:12](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/contracts/file-index.schema.json#L12)），没有跨字段等式。worker `main.py:87` 只补查 release/object 身份，未补查汇总字段。

**最小可触发变体**：以一个内容为 `x`、长度 1 的普通文件为基础，索引长度/SHA 和 manifest 中的索引引用均按最终字节正确重算。

| 仅改变的字段 | worker 行为 | 客户端行为 |
| --- | --- | --- |
| 索引 `file_count=2`，数组实际一项，manifest `file_count=1` | 字段本身符合 schema，`:26` 比较真实项数与 manifest，因此仍可通过 | [Installation.kt:144](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L144) 安装开始时拒绝。 |
| 索引 `unpacked_bytes="2"`，实际总量及 manifest 均为 `"1"` | `:58` 只比较真实总量与 manifest，因此仍可通过 | [Installation.kt:178](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L178) 所有文件写完后拒绝。 |

**同一边界的限量补充**：发布端按每文件声明限制流式读取（`packages.py:50–55`），但展开全局总量只在全部读完后比较（`:57–59`）；若 file-index 声明之和超过 manifest 总量，worker 会先读取超出 manifest 总量的数据再最终失败。Android 在 [Installation.kt:167](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L167) 至 `:169` 每次写入前验证文件/总量，因此没有发现客户端突破 signed unpacked limit 的路径。此补充不证明客户端 ZIP 炸弹可越界落盘。

**影响**：发布前完整校验的含义不一致，客户端承担坏索引的迟拒与重试。若全局声明很小但文件声明合计很大，worker 还会做本可以预检拒绝的额外解压工作。

**已尝试反证**：正常 package.py 会生成一致汇总值（`:72`、`:85–86`），但上传接口和 worker 仍须处理合法 schema 的其他输入。摘要绑定会把错误汇总字段一并正确签下，不会自动纠正其语义。Android 最终拒绝意味着旧版安全，不能当成 worker 已满足索引一致性。

**建议验证/修复**：在 worker 和客户端写入前核对 `index.file_count == len(files) == manifest.file_count`，用安全整数累计 `sum(file.bytes) == index.unpacked_bytes == manifest.unpacked_bytes`；worker 每块读出后也检查实际累计量不超过签名总量。对上表两个最小变体独立验证，避免一个拒绝条件掩盖另一个。

### F4 · P2 · 解包失败后的未验证 staging 未被清理

**对应**：PKG-04.04 的“失败仅清理该安装的 staging”。

**证据与条件**：正常有效包开始解包后，输出写入抛出 `IOException`/ENOSPC，或逐文件摘要失败。安装方法 [Installation.kt:114](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L114) 至 `:194` 没有异常清理块；`:162–173` 已可能写入本文件和之前的文件。异常离开安装器后，[TransferRunner.kt:48](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt#L48) 至 `:54` 仅登记重试/失败。DAO 预算耗尽会停为 failed（[Database.kt:44](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/data/Database.kt#L44)）。

CREATED/EXTRACTED 记录在 [InstallCommit.kt:29](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt#L29) 返回 false；恢复阶段对 failed 非完成记录在 [Installation.kt:215](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L215) 跳过。因此启动/定期 recover 并不清理这份未验证内容。已确认的清理入口是用户重试时 `Installation.kt:139`，或者取消时 `:233`。下载中心失败状态只提供继续/取消（[HallApp.kt:566](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L566)），独立“重试清理”按钮只对 completed/cancelled 开放（`:569`）。

**影响**：一次失败可以长期保留大量已经展开、但不能复用的 staging 字节，直到用户再操作；多款游戏分别失败可累计占用空间。正常重试会从头删除并解包，并没有逐文件复用这些未验证字节的实现。旧版本和可信完整下载包仍保留，未证明玩家数据被删或现有安装受污染。

**已尝试反证与排除**：

- 暂停、失去网络或 command checkpoint 中断属于可继续的用户/调度状态，不拿它们作为“失败必须清理”的证据。
- VERIFIED 或已发布后的 fsync/DB/清理失败应保留恢复候选、日志和唯一旧副本，ADR 0008:27–33 有明确保护目的，不建议笼统 finally 删除所有 staging。
- 显式取消删除下载 workspace 符合取消语义；没有用取消清理错误指称“失败丢失可信下载段”。
- 空间检查不能保证随后所有写入不失败，其他应用可以占用空间，因此有效包的写异常条件成立，不依赖签名系统失陷。

**建议验证/修复**：只对确定发生于 VERIFIED 前的解包/校验失败，在关闭 ZIP/文件流、保有操作锁和 transfer lease 后，清理本操作派生的 staging，并保留下载包/索引、旧版、存档及能说明清理结果的状态。对删除失败单独持久记录待清理，并允许重试；勿沿用此策略删掉 VERIFIED 恢复候选。建议注入写入失败、哈希失败及清理失败验证最终磁盘事实。

## 已覆盖的正向与反证路径

| 边界 | 代码证据 | 本轮判断 |
| --- | --- | --- |
| 制作源遍历与类型 | `content_tools/package.py:20–29,49–65` | 不跟随目录链接；拒绝 symlink/junction；普通文件流式复制/摘要；读取前后长度一致。硬链接源会被复制成普通 ZIP 字节，未证明其可在 Android 制造硬链接。 |
| 发布输入绑定/对象读取 | `services/worker/main.py:49–96,141–145` | 读回 artifact size/hash；索引 64/16 MiB 上限；release/object 身份绑定；校验后签名和 verified。仅三类不一致按 F1–F3 报告。 |
| ZIP 类型/压缩/项集合 | `services/catalog/packages.py:32–58`；`Installation.kt:142,156–178,289–315` | 两端拒绝加密/Unix 链接/特殊 mode；STORE/DEFLATE 普通文件；未登记或重复项失败；逐文件最终 SHA；Android 还专门读 central directory mode。代码严格拒绝显式目录项，较工程规范允许普通目录更严格；现有制作只打文件，所以未作为失效缺陷。 |
| 已验证索引进入安装 | `TransferRunner.kt:137–174,213–218`；`Installation.kt:180–184` | 先校验下载索引原始长度/SHA，再 strict JSON；整包 SHA 验完才 install；安装元数据复制时再次核对索引。 |
| 客户端路径/限量 | `Trust.kt:15,54–65`；`Installation.kt:144–178` | 拒绝绝对、冒号、上级、空/点段、反斜线、控制字符、尾点/尾空格、非 NFC、路径超限；计数 25 万；每块检查真实写入总量、长度/SHA。未发现信任 ZIP 头即可越过写入总量限制。 |
| 独立暂存与并发 | `Installation.kt:39–54,132–140`；`TransferQueue.kt:25–35`；`TransferRunner.kt:29–34,216–218`；`Database.kt:11,35` | staging 名称从 safeId 和 transfer hash 派生；app 私有根、全生命周期 kernel lease、operation mutex、每游戏任务唯一所有权。没有可证明的“不同正常安装互删 staging”路径。 |
| 无跟随/归属 | `DurableDirectories.kt:7–17,21–38`；`Installation.kt:25–34`；`Trust.kt:61–65` | 非所有文件写入都使用 openat/O_NOFOLLOW；但私有目录、新建/清理 staging、祖先路径验证和写入者序列化共同构成当前等效边界。无额外同 UID 对抗写入者的可达证据，不把假设的 TOCTOU 当成已确认越界漏洞。 |
| 正常发布/中断恢复 | `InstallCommit.kt:27–58`；`Installation.kt:56–57,94–110,195–227` | 完整候选校验后 rename；先发布再事务激活；DB_ACTIVATED 之后只做完成/GC，不重激活旧指针；候选不全保留旧数据和日志。 |
| 取消/未知日志 | `Installation.kt:229–270` | 只清理已知任务根/派生 stage；损坏日志隔离为 invalid；replaced 唯一副本保留至有效 target 存在。已发布临界点按可信状态完成，未把用户取消当做任意递归删。 |
| 持久化/冷启动/修复 | `HallRepository.kt:89–90,113–141`；`StorageReconciliation.kt:14–48,54–80`；`Installation.kt:275–285` | 安装、存档、下载根分离；恢复在 operation mutex 内；下载重新核验可信前缀并截断无效后缀；READY/索引/文件检查；修复逐文件 SHA 并标记需要修复。安装提交的 full=true 校验还核对确切文件集合。 |

## 搜索和现有证据覆盖

检索范围包含 `content_tools`、`services/catalog`、`services/worker`、Android `transfer/security/data/ui`，以及 JVM/Android/服务端测试源码；关键词包括 `safe_path`、`safeRelativePath`、`safeChild`、`casefold`、`file_count`、`unpacked_bytes`、`file_index`、`rejectLinksAndSpecialEntries`、`staging`、`replaced`、`repair`、`installationProblem`、`transferFailure`、`catch`、`cancel`、`recover`。沿 `package → publish → upload/verify operation → worker.verify → verify_archive → verified` 和 `auxiliary → install → journal/commit → activate → recover/repair` 逐个追踪，未仅按函数名判断实现。

负面检索及完整函数检查确认：`safe_path`/schema 没有完整控制字符校验；包路径集合没有父路径文件冲突检查；worker 包校验没有读取两个索引汇总字段；安装异常到 runner 的路径没有 VERIFIED 前 staging 失败清理。搜索曾有不存在的猜测文档名、PowerShell 不支持的大括号路径表达式和输出截断；均改用实际文件列表、显式目录和有界编号源码补读，未把失败/截断输出当作缺失证据。

既有测试源码已查看但没有执行：`services/tests/test_distribution.py:123–125` 覆盖常见路径拒绝，缺本报告三类发布一致性变体；`StorageBoundaryTest.kt:14–17` 覆盖客户端普通越界；`TransferBoundaryTest.kt:115–150` 覆盖发布/清理故障与旧副本；`TransferPersistenceTest.kt:153–185` 覆盖同版本修复、坏日志、额外/损坏文件与旧下载清理。未发现这些测试已覆盖 F1–F4 的完整条件；不能把测试文件存在当作本次通过证据。

本轮未动态验证 malformed ZIP 解析器差异、手机文件系统耐断电或真实大包规模。这些属于补充验证边界，未据此新增无法反证的缺陷，也不改变用户暂缓真机与公网部署验收的安排。

额外平台约定建议：工程文档还要求制作端拒绝 Windows 无法稳定表示的路径。当前 Python 与 Android 都没有完整的 Windows 保留名/`< > " | ? *` 限制，`DATA` 与 `data/config` 的大小写父子关系也仅有全名去重。应明确可移植路径策略并加相应输入向量；这些名称在大小写敏感 Android 文件系统上可能可用，因此本报告不把它们归入“发布可接受、Android 必拒”的确认实例，也不单独计为 PKG-04 缺陷。
