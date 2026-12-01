> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# NFR-02 独立源码核对

日期：2026-12-02。基线：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。本报告只核对 NFR-02 的四条细则，不构成整体验收或真实设备性能结论。没有运行测试、构建、手机/USB 操作、部署、浏览器或虚拟化环境；除本报告外未修改任何文件。

## 规范与逐条结论

规范来源为 `docs/product/data/requirements.json` 的 NFR-02；对应可定位文本在 `docs/product/产品需求细则.md:1345-1356`。工程验收要求见 `docs/engineering/08-quality-governance.md:77`：≥10 GiB 自造归档、≥40000 小文件、跨中断继续，记录内存与空间实际分配。读取过根 `AGENTS.md`、`CLAUDE.md` 及本轮审查方法说明；没有发现免除这些规则的决策。ADR 0004 的读回/租约/发布恢复优化不等于规模验收（该 ADR:30-31）。

| 细则与原文 | 判定 | 已确认部分 | 未满足或不能确认部分 |
|---|---|---|---|
| NFR-02.01：传输、哈希、解包和索引处理流式执行，进度/长度/空间全部使用安全 64 位运算。 | partial，高置信 | Android 正常资源分块≤8 MiB、解包 1 MiB 缓冲；归档/文件哈希顺序读取；主要字节、偏移、Room 进度和空间运算是 Long，使用 checkedBytes / addExact。Python 正常生成器按 1/8 MiB 读取，整数没有 32 位截断。 | 索引全量 DOM、列表/字典及再编码，不是流式索引；worker 的分块 read 长度未限 8 MiB（F01/F02）。Python ByteCount 的“最大 signed64”只写在描述，尚无统一语义上限验证，不能给出全链路“全部安全 64 位”结论。 |
| NFR-02.02：测试包覆盖 >4GiB、>10GiB 和不少于四万文件，并检查边界、取消和恢复。 | partial，证据边界明确 | 历史记录记载真实 App 安装 15,354,465,247 字节归档、41,086 文件，单个数据集同时超过两种容量和文件数门槛。已有小规模边界、条件 SQL、恢复日志和服务发布恢复测试。 | 未见当前快照同规模取消/恢复、内存曲线、实际分配对账的验收证据；不能把历史成功安装推广到新候选所有边界，也不能把它说成从未做过规模验证（F05）。 |
| NFR-02.03：文件大小不决定等量内存分配；设置缓冲、索引和解压总量硬上限。 | contradicted，worker 路径高置信 | Android 有固定数据缓冲、索引 64/16 MiB 上限、25 万文件/1048576 块上限，逐次实际写入受 signed 文件和展开总量约束。备份加密每块固定 4 MiB。 | worker `read(int(length_bytes))` 可由索引指定整个归档长度，分配与归档同量内存（F01）；ZIP 中央目录在条数拒绝前读入（F04）。worker 解压只在所有文件处理后核对总量；未见在解压每次读取时实施独立总量限额。 |
| NFR-02.04：网络/压缩层声明超出限制时受控失败，不能因整数截断导致越界、假完成或错误空间。 | partial，高置信 | Android 对范围、ETag、identity 编码、实际块长、实际索引字节、实际解包累计和最终 hash/length 检查；416 本身不算成功。Long 溢出抛异常，空间折叠 addExact；本地对象交付按实际写入拒绝超长。 | worker 未在 read 前拒绝超长 length_bytes，不能保证资源耗尽前受控拒绝；ZIP 中央目录和 worker 展开总量也有前置限制缺口。没有发现正常 Android 路径的 4 GiB 整数截断/假完成证据。 |

`docs/hall/data/requirement-acceptance.json:2841-2872` 仍将四条全部记录为 `unverified_current_candidate`，evidence 为空；本次源码核对没有更改其状态。

## F01 — worker 读取块长度由索引直接决定，缺少 8 MiB 上限

建议优先级 P1；影响 .01/.03/.04。源码已确认，未进行资源耗尽试验。

真实调用路径为 `services/worker/main.py:118-124` → `verify()` → `main.py:85-91` 的有界索引读取/JSON 解析 → `catalog.packages.verify_archive()` → `services/catalog/packages.py:60-69`。在 `packages.py:66`，`stream.read(int(chunk['length_bytes']))` 一次读入指定长度，随后才比较长度/hash。`chunk-index.schema.json:15-16` 固定 chunk_size_bytes 为 8388608，但 `:30-31` 的 length_bytes 只引用 ByteCount；`domain.schema.json:13-16` 仅限定十进制最多 19 位。`packages.py:62-67` 检查序号和连续偏移，却没有把长度限制到 1..8388608，也未强制非末块长度等于固定块长。

触发条件：具备内容上传/提交权限的操作者提交合法 schema 的文件索引和归档，再提交仅一块、offset=0、length=整个归档长度的块索引，块 hash 设为完整归档 hash。此处不需要外部下载者控制生产密钥。归档完整文件验证可以正常通过；块验证随后请求整个归档大小的 bytes 对象。即使块 hash 错误，内存读取也发生在拒绝之前。结果是单次分配随包体增长；可能产生 MemoryError 或进程/主机资源压力，不能断言本机已 OOM。worker 的 `except Exception`（`main.py:125-126`）不能把分配前置变成硬资源界限，也不能覆盖系统终止。

反证检查：`content_tools/package.py:18,75-80` 自己生成的是正常 8 MiB 块，因此常规生产器输出没有这个问题；但后台允许独立上传索引，worker 的 schema 和调用路径没有额外块长约束。`Objects.read` 的 16 MiB 索引上限只限制索引本身，不限制索引声明的读取长度。对象上传的 10000×64 MiB 限制（`catalog/app.py:472-476`）限制存储对象总量，依然允许远超 worker 可承受的一次分配。

最小验证建议：在隔离的小型合法 ZIP 验证路径记录/拦截实际 read 请求长度，将一块声明为 >8 MiB，并要求在读取归档数据前以确定错误拒绝；再覆盖 0、末块、块数/偏移、Long 最大边界。修复应先进行语义范围验证，或把块哈希拆成固定小缓冲累计。无需先建立 10 GiB 恶意文件。

## F02 — 索引字节有界，但全部读入 DOM 且反复复制

规范偏差/性能优化，建议 P2；影响 .01，及 .03 的内存限额评估。源码复杂度高置信，真实峰值未测。

- `TransferRunner.kt:137-165,171-174`：索引下载采用 64 KiB 写盘并先检查 signed bytes ≤64/16 MiB；完成后却 `file.readBytes()` → `strictObject()`。`Trust.kt:107-138` 先 UTF-8 解码整个文本，再递归创建 JSONObject/JSONArray；`HallRepository.kt:401` 的 `objects()` 再创建列表。不是逐项解析。
- `Installation.kt:143-147`：文件条目列表之外再构建 associateBy 字典、lowercase 路径列表和 distinct 结果；`ZipFile` 自身还持有目录元数据。复杂度是 O(文件数＋路径字节)，并受现有文件数/索引输入上限约束；不能写成“直接把 14 GiB 游戏文件全读内存”。块索引项数随 B/8 MiB 增长，到输入字节/条数上限受拒绝。
- `StorageReconciliation.kt:20-28`：每次安装检查先 readBytes、完整 DOM，再无条件 `canonicalIndexBytes(index)`。`Trust.kt:37-51` 为每层数组/对象 joinToString 再生成 UTF-8 字节。raw 已经匹配签名时仍先计算 canonical，保留原始、DOM 和再编码相关对象。`:30-45` 再创建去重/完整树比对集合。
- 访问路径包括启动初始化 `HallRepository.kt:96-143`、每次启动游戏 `:319-325` → `StorageReconciliation.installationProblem()`，以及 repair `Installation.kt:280-283`。初始化/启动校验是在 IO dispatcher 上（`SessionController.kt:168-175`、`MainActivity.kt:57`），所以不能直接称为主线程卡死；但会占用操作锁并延迟 ready / preflight。
- Python 同样为 `Objects.read`（`storage.py:47-57`）→ `strict_json`（`contracts.py:20-31`）→ worker `main.py:85-86`。`packages.py:24-30` 再建 expected 字典和 casefold 集合，`package.py:46-83` 保留 files/seen/chunk_items，canonical 写 JSON（`:34-35`）。文件数 25 万有生产器上限，但 64/16 MiB 是消费者限制，生产器写文件前未检查规范化索引的输出字节预算，可能制作出最终被 worker 拒绝的索引。`publish.py:108-109` 还完整加载和重写块索引。

反证：这不是无限接收网络体。Android 下载前、计数写入和文件复用检查，服务 Objects.read 的 maximum+1 都阻止正常元数据无限增长。主要缺口是“有界全量解析”与规范“流式索引”的差异，以及 64 MiB JSON 输入上限不能当作 64 MiB 堆峰值证明。没有测量足够支持具体峰值倍数、GC 时长、某设备 OOM 或某次启动秒数。

最小验证建议：先以 4 万与接近条数/字节限额的自造索引记录 JVM heap/PSS、Python RSS、解析/检查耗时；保留相同文件数而改变归档大小，另保留相同总大小而改变文件数。将索引逐项入临时表/磁盘索引，或明确修改规格并经设计接受受控 DOM 方案。canonical 兼容检查可先验证 raw，仅 raw 失败才生成旧格式兼容字节，且应分别验证兼容安全性。

## F03 — 大文件哈希和恢复扫描缺少中途检查，取消延迟随待读数据增长

建议 P2；涉及 .02 的取消/恢复验收与性能预算。没有计时结论。

`Trust.kt:14` 的 sha256(file) 用固定 1 MiB 缓冲，却是没有停止/取消回调的完整同步循环。`TransferRunner.kt:213-218` 在最后完整归档哈希前后才 checkpoint。安装每文件写入时有 checkpoint（`Installation.kt:155,165`），但写后完整文件哈希（`:173`）中没有；一个大文件的这个阶段也不能逐缓冲响应取消。`StorageReconciliation.kt:67-76` 在初始化时重新哈希已下载连续块，没有 checkpoint；进入 `perform()` 后 `TransferRunner.kt:178-187` 还会再读已存在块确认。

安装发布 `Installation.kt:56-57,69-74,193-196` → `InstallCommit.kt:35-45` 可调用数次 full=true 目录验证，每次遍历和哈希所有已展开文件。activate 又调用默认的全索引/文件元数据检查。所有重验证各有完整性用途，不能简单删除；已确认正常路径存在多个 O(包体字节)/O(文件数) 顺序遍历、逐文件 fsync（Installation:171）及目录 fsync（DurableDirectories:29-32）。这是 I/O 成本和可中断性的优化候选，不是已经证明的性能不达标。

反证：下载使用 8 MiB 有界块，解包内循环已有检查；整个 runner 在 Dispatchers.IO 下，用户命令采用独立条件 SQL 和 generation，旧写入不能任意复活任务（`Database.kt:38-50`）。发布安全区的完成语义允许已开始的安全提交结束。问题只在没有回调的长读阶段，不能泛化为所有下载都不能取消。

最小验证建议：用受控慢输入/哈希读取钩子测量取消从命令持久化到退出读取的延迟，分别覆盖整档 hash、超大单文件 hash、连续块恢复、发布临界区。定义取消响应预算，按固定读取字节/时间协作检查；保留验证事实缓存必须绑定内容身份并验证恢复时的可信性。

## F04 — ZIP 目录在条数拒绝前整体读入，备份恢复也缺少展开预算

风险/优化记录，建议 P2；尚未复现资源耗尽。影响 .03/.04。

worker `packages.py:32` 先构造 ZipFile，`:33-35` 才取得 infolist 并比对 signed 文件数。本机只读核对的实际 callee 为 `C:/Python313/Lib/zipfile/__init__.py:1439-1523`：`:1450` 取中央目录声明 size_cd，`:1468` 执行 `fp.read(size_cd)`，随后建立所有 ZipInfo/NameToInfo，最后再按偏移排序。因而“文件索引 ≤25 万项”不等于“ZipFile 构造前中央目录 ≤预算”；大量额外项或大的 ZIP 注释/extra 可以先消耗内存，随后才被条数/路径校验拒绝。没有把这一实现确认推广成所有生产 Python 版本的精确内存数字。

`devtools/hall_backup.py:125-139` 是 ZIP64 顺序写盘再固定 4 MiB AES-GCM 加密；恢复 `:152-163` 也是解密到盘、逐条用 1 MiB copy，不随单个数据对象等量入堆。但 ZipFile 构造同样先读取目录，restore_extract 未见条目数、展开总量/每文件、临时磁盘空间的独立预算，`:166` 又无字节界限读取备份 manifest。恢复输入需要合法备份密钥/认证才能走到解包，攻击面与普通玩家下载不同；没有发现可借此覆盖现有目标，目标必须不存在（`:147-150,172-174`）。这是运维容量/受损或异常大备份风险，不表述为公开匿名攻击或已 OOM。

另：worker 展开 `packages.py:48-59` 只逐文件限制 signed 文件长度，直到所有文件读完才比较总展开量。若 manifest 总量比文件索引之和小，仍会把所有数据解压/哈希完才拒绝；它没有写出游戏文件，所以这里的直接代价是 CPU/读取量，而非 worker 展开目录占满磁盘。Android 与之不同，在每次写入前以 `Math.addExact(total,count)` 限制 manifest 总量（Installation:167-169）。

最小验证建议：构造小型但目录项超过给定预算/extra 超预算的 ZIP，记录在拒绝前被请求的目录读长度；中央目录预检设字节、条数、条目字段预算。备份恢复按已认证 manifest 建立独立导入/空间预算，实际流式累计并在写出前拒绝。不要以“减少校验”替代预算。

## F05 — 真实规模已有历史证据，当前候选全套验收仍缺失

这是验证缺口，建议 P2，不是重新发明一个“未做大包”缺陷。

历史 `docs/hall/implementation-status.md:89`、`docs/hall/requirement-coverage.md:98`、`docs/hall/storage.md:21-23` 记载：15,354,465,247 字节 ZIP、41,086 文件、15,346,165,157 展开字节，真实 App 下载/校验/安装；已装资源分配约 14.39 GiB。这一包同时超过 >4 GiB、>10 GiB、4 万文件，故不能判“没有任何符合规模的数据集”。本次仅审阅已有记录，没有重新读取/哈希私有大对象或操作设备，不为历史记录增加新的观察日期。

边界测试实际范围：`StorageBoundaryTest.kt:9-22` 检查 Long 最大文本、负数/前导符号/溢出、路径和重复 JSON；`DevelopmentRoundTest.kt:52-61` 检查预算构成及溢出，但使用小数值和纯函数；`TransferBoundaryTest.kt:25-42` 的范围/416 是 3/9 字节模拟；其 `:87-122` 的发布恢复使用短文本。`TransferPersistenceTest.kt:26-95` 用真实 Room 但字节量 42/100 或 3/9；这证明命令/持久性边界的设计覆盖，不是大包性能曲线。`services/tests/test_distribution.py:35` 的夹具只有一份 `b'actual resource\n' * 1000`；`test_publication_resume.py:13-15,25-41` 为小 JSON 并在对象间故意中断；`test_worker_concurrency.py:15-39` 以等待事件模拟昂贵验证，没有实际解压 >10 GiB。

`devtools/hall_smoke.py:286-330` 的可选 BotW 下载检查观察下载中心最终状态，已经安装时直接返回（`:297-298`）；不记录堆/PSS 曲线、不主动注入取消/恢复/空间边界。账本 `docs/hall/data/delivery-ledger.json:535-542` 的 U-053“≥10 GiB、≥4 万文件的内存和空间曲线”仍 `deferred_by_user`、evidence=[]。用户当前暂不真机验收，故本次没有擅自补跑。

最小验收建议：等用户恢复设备/部署验收后，以当前候选绑定源码/APK/服务/数据身份，用自造内容分别记录超 4 GiB、超 10 GiB、≥4 万文件在网络中断、hash 阶段取消、展开取消、进程终止、恢复和清理边界的内存/时间/64 位进度/实际分配。可复用已存在的合法私有大包作为补充，但不要要求发布私有游戏数据；正常完成一次不替代故障注入矩阵。

## 已追踪的正常有界路径及热点

| 路径 | 源码已确认行为 | 复杂度/限制及证据边界 |
|---|---|---|
| Android 数据下载 | Runner:181 限单块 1..8 MiB，199 校验范围，200 bounded+1，201 校验后写，215 最终顺序哈希。 | 数据块内存 O(固定块)；readBounded 使用 ByteArrayOutputStream 后 toByteArray（Trust:16-25），有额外固定块复制。续传重读 O(可信前缀)，未测真实速度。 |
| Android 解包 | Installation:158 比 signed length，163 固定 1 MiB，167-174 checked 长度/总量，逐文件 fsync/hash；ZIP64 预检 :289-315 用 ≤65557 字节尾部与固定头。 | 解包内容内存 O(缓冲)，索引/ZIP 元数据另计；文件数上限 250000，path≤1024字节/32层（Trust:54-59）。 |
| Android 字节与空间 | checkedBytes 使用 toLong，Database:12/39/50 存储/更新 Long；StorageBudget:4-10 全 Long，正数、reserve 与 fold addExact；StatFs.availableBytes。UI HallApp:555 先转 Double 再求比例，只影响显示。 | 未发现 byte counter 截为 Int；toInt 仅用于已限 8 MiB 的数组长度、已限 25 万的 ZIP 项数、格式化百分比等。不能用显示浮点近似替代原始64位验收。 |
| Python 制包 | package:47 allowZip64，60 force_zip64，61 固定1MiB；75-79 固定8MiB并同时算整档/块hash。 | payload 流式；files/seen/ZipFile 写目录 O(N)、chunk_items O(B/8MiB)，canonical 序列化全量元数据；没有测制作 RSS/峰值磁盘。 |
| CLI 上传 | publish:60-61 单对象以文件迭代传输；72 多部分每次读服务固定64MiB；78-79每块追加日志并canonical整个日志。 | 数据缓冲固定；日志按部分数增长，每次整份落盘使累计序列化/日志 I/O 随部分数呈二次量级，服务将部分数限制≤10000；实际耗时未测。 |
| 对象交付 | app:678-685 迭代 request.stream，实际 count 超 signed maximum 拒绝；GET :703-712 固定≤1MiB生成器；合并parts :505-516 固定1MiB并读回。storage:36-45 使用 file_digest。 | 本地文件内容没有整档 read_bytes；API execute 在run_in_threadpool（app:596-646）而非事件循环上做整档 read-back。S3 upload_file/download_file 是SDK传输，未核对生产SDK内存并发参数/真实负载。 |
| worker 验证 | main:85-93 索引有界/归档下载到临时文件；packages:50 用1MiB解压hash，60-75再次顺序archive/chunk hash。 | 正常生产器输出的内容读有界；F01/F04 是异常索引/ZIP路径。worker lease心跳独立线程（main:20-45），不意味着数据读取本身可即时停止。 |
| 运维备份 | hall_backup:80-97 DB快照；125-144 ZIP到盘，再4MiB加密到输出；52-68解密块≤4MiB+16。 | 内容缓冲有界，DB与ZIP/最终加密文件有多份阶段性磁盘占用；artifact和inventory列表按对象数量增长（86/92/110-124），S3备份仅登记版本不下载全部对象。恢复预算见F04。 |

## 搜索范围、反证边界与 notChecked

已按实际调用阅读 Android `TransferRunner`、`Installation`、`InstallCommit`、`StorageBudget`、`StorageReconciliation`、`DurableDirectories`、`Trust`、`Api`、`HallRepository`、`Database`；核对 worker/前台任务共用 runner、UI perform/launch 的 IO 调度与数据根传递。阅读 Python `content_tools/package.py`、`publish.py`、`catalog/packages.py`、`storage.py`、`contracts.py`、`worker/main.py`、`catalog/app.py` 上传/合并/下载/线程池分派实际段及 `hall_backup.py`。核对 chunk/file/release/domain schema，查找 ByteCount语义上限、全量读取、长度toInt、sum/addExact、超4/10GiB/40000、RSS/PSS/heap、取消恢复相关测试/记录；没有以函数名或注释替代函数体证据。

notChecked：

1. 没有执行现有测试或新回归，报告里的测试覆盖来自测试体和历史记录，不宣称本次通过。没有重新检验历史大包SHA/原始手机抓取证据。
2. 没有当前候选设备 heap/PSS/RSS、GC、CPU、I/O、温度、取消延迟、峰值磁盘和清理测量；不能给出“已OOM”“必然ANR”“需多少RAM”或具体耗时结论。
3. 没有验证生产S3/代理/SDK multipart并发内存、生产Python版本ZipFile实现、对象临时空间配额、系统OOM和外部中断行为；本机标准库源码证据明确限于所读Python313。
4. Android Java/libcore ZipFile 自身中央目录分配策略未深入到具体设备系统源码，未将其宣称为已证实的整档堆分配。native 游戏 ROMFS/shader/runtime 加载、模拟器缓存和游戏帧性能不属于这次传输NFR源码核对；只确认 SessionController:191-202 传递安装目录根，不等于审核所有游戏内读取。
5. 未完整审核存档业务、认证/签名策略或所有包安全要求；引用它们只为解释上述读取路径和输入信任边界。未创建或操作云资源、手机、Docker、WSL、VM或浏览器。

建议交给独立反证：优先 F01 的长度约束是否有遗漏的前置验证、F02 的规范是否明确允许有界DOM替代流式索引；反证应保留历史真实规模安装与当前未验收的区别。
