> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# PKG-04 独立反证记录

审查快照：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。日期：2026-12-02。被反证报告：`output/review-20261202/PKG-04.md`（已完整读取其 F1–F4、规则表和证据边界）。本记录由另一需求审查者独立阅读生产调用链后形成。未运行探针、测试、构建、USB、手机、部署、浏览器或虚拟环境；仅新增本文件，不改原报告、程序、规范或验收状态。

## 结论

| 原报告项目 | 独立结果 | 置信度 | 应保留的实际结论 |
|---|---|---|---|
| F1：服务端未禁全部 ISO 控制字符 | 保留 P2，并限定影响 | high | 授权制作/上传的包可以满足 schema 和 worker 校验，但含 U+0001 或 U+007F 的文件路径被 Android 明确拒绝。不是客户端越界写或匿名可发布漏洞。 |
| F2：服务端未禁父子文件冲突 | 保留 P2，并限定影响 | high | 两个普通文件 `data`、`data/config` 可通过 worker 的流式验证，但不能被 Android 安装为文件树。客户端最终 I/O 拒绝保护了旧版，未补齐发布前语义校验。 |
| F3：index 汇总字段未核对 | 保留 P2，并限定影响 | high | worker 忽略 `index.file_count` 与 `index.unpacked_bytes` 的跨字段等式；Android 最终拒绝，因此是已验证内容与客户端可安装性不一致，不是成功安装超声明内容。 |
| F4：CREATED/EXTRACTED 失败保留 staging | 降级为失败空间回收优化/规范时点澄清 | 行为 high；硬性规范违例 medium/undecidable | 保留路径成立，但既有规范没有明定“何时必须清理”，补充决策又允许保留操作与恢复材料。已有归属、重试和取消清理；不能按延迟清理直接认定永久孤儿、不可恢复、旧版污染或验收阻断缺陷。若产品明确终态失败应自动释放不可复用展开量，才可据此确认 .04 的违例。 |

Windows 保留名称不作为“两端规则不一致”的缺陷：两端都没有明确完整禁止 DOS 保留名，这与 F1 的客户端必拒控制字符不是同一事实。是否补齐制作端 Windows 可表示性是独立要求，不可拿它证明当前 Android 会拒绝。

## 共同调用链与反证范围

服务端实际可达链：

1. `services/catalog/app.py:L469–L480,L488–L518` 允许授权上传对象，并验证上传后完整字节大小/SHA-256；这没有检查 ZIP 文件树语义。输入不被限制为仅由本仓库 package.py 生成。
2. `app.py:L531–L538` 将发行置 verifying 并创建 operation；`services/worker/main.py:L49–L91` 读取并检查 build/artifact、SBOM manifest、对象引用、索引身份，然后调用 `verify_archive`。
3. `services/catalog/contracts.py:L13–L17` 只执行 JSON Schema；`file-index.schema.json:L12–L29,L55–L66` 限制字段类型、范围、数组长度和单路径 pattern，没有父子关系或汇总等式。`strict_json:L20–L31` 拒绝重复 JSON 字段/非法常量，不实施额外路径规则。
4. `services/catalog/packages.py:L20–L76` 逐条读取 ZIP 内容、核对文件 SHA-256/大小和 manifest 总量，再验证分段/归档摘要。成功后 `worker/main.py:L94–L96,L140–L147` 校验可签名并持久登记 verified manifest/release。
5. `app.py:L520–L530,L541–L554` 仍需要独立审核、有效授权和发布角色；official 还需要 verified evidence，internal 无同等 device evidence 条件。这些是实际存在的权限/发行保护，因此不能写成任意外部用户能直接公开坏包。但这些步骤没有重新执行路径集合或 index 汇总语义校验，也不能推翻“worker 可验证坏输入”。

Android 实际消费链：

`TransferRunner.perform:L166–L173` → `auxiliary:L137–L164` 核对索引对象摘要、读取原始 index → `TransferRunner:L215–L218` 核对归档 SHA 并持有 operationLock 进入 `Installation.install` → `Installation.kt:L142–L178` 路径/声明/方法/流式写入/摘要/实际总量校验 → `L179–L193` metadata/fsync/VERIFIED/发布。没有发现上游会自动修复或丢弃 index 汇总字段来阻止 F1–F3 到达这些分支。

## F1：控制字符 — 保留

**候选反证 1：Schema 是否已拒绝全部控制字符？不成立。**

`file-index.schema.json:L29` 的 pattern 为非绝对/非 `..`/非反斜线等约束加 `.+`，并没有控制字符禁用字符类。正则的点会排除某些换行字符，但不能由此推出拒绝 U+0001、TAB 或 U+007F；原报告使用 U+0001/U+007F 的例子没有依赖换行语义。

**候选反证 2：safe_path 的 NUL 检查是否就是 ISOControl 检查？不成立。**

`services/catalog/packages.py:L10–L18` 仅明确排除 `\x00`，其余控制字符没有分支。Android `android/app/src/main/java/org/nsa/hall/security/Trust.kt:L54–L59` 使用 `relative.none { Character.isISOControl(it) }`，覆盖原报告两个例子。长度、NFC、分隔符和 SHA 都合法不能补齐这一差异。

**候选反证 3：Windows 创建不了 U+0001 文件是否使全链不可达？不足以推翻。**

当前 Windows 本机 source_files 遍历确实不能正常从文件系统产生所有控制字符文件名，但 ZIP 上传输入并不必来自本机真实同名文件。`content_tools/package.py:L51` 也只复用 safe_path，`app.py` 上传协议验证字节而不要求本工具 provenance。可以构造 ZIP 项名并同步重算索引/归档引用，再经授权上传；无需签名私钥。只有添加“只能接收某受信平台制作器的产物”的实际代码门槛才能推翻，当前没找到这种门槛。

**影响收窄：** verified 阶段是可达结论；最终用户收到坏包还需要审核/发布。Android 在 staging 的路径预检 `Installation.kt:L147–L148` 已拒绝控制字符，不能说它成功安装了非法路径或损坏了旧目录。

规范依据：`docs/engineering/04-transfer-install-save.md:L51` 明确拒绝控制字符路径；PKG-04 制作链/安装层责任见 `docs/product/data/requirements.json:L1426–L1455`。保留 P2。

## F2：父子文件冲突 — 保留

**候选反证 1：字典唯一与 casefold 唯一是否足够？不成立。**

`packages.py:L25–L30` 只比较完整文件路径；`data` 和 `data/config` 是不同键，casefold 后仍不同。`safe_path:L13–L17` 各自只检查单条路径。Schema 无跨条目约束。

**候选反证 2：verify_archive 在解压时是否会遇到操作系统拒绝？不成立。**

`packages.py:L32–L58` 使用 ZipFile 的逐项 stream 读出和计算 hash，未在本地将 ZIP 项具象化成文件树，因而不会因为父项已经是文件而失败。两项为普通文件、大小/摘要/总量/分段均正确时，此处没有另一个文件系统冲突拒绝条件。

**候选反证 3：Android 是否同样接受？推翻这种扩大表述。**

`Installation.kt:L145–L148` 只有完整名去重及根归属；`safeChild` 并不验证文件集合的父子关系。随后 `L160–L173` 物化文件。若先写 data，后项的父目录是文件；若先写 data/config，再打开 data 时它是目录。两种顺序都失败，不能发布为 ready。只是当前在 I/O 时拒绝、不是发布 worker 预检拒绝。

**影响收窄：** 正常从真实目录遍历的 package.py 不会产生“同一路径既是文件又是目录”；这只收窄常用制作器的触发面，不能保护接受其他 ZIP 输入的发布端。原报告仅使用精确同大小写父子例，保留；不要外推大小写父路径关系在 Android 一定失败。

规范依据：`docs/product/data/requirements.json:L1435–L1436` 与 `04-transfer-install-save.md:L51` 要求拒绝冲突。保留 P2。

## F3：index 汇总不一致 — 保留

**候选反证 1：Schema 的 required/count 范围是否带有跨字段等式？不成立。**

`file-index.schema.json:L12–L19,L55–L66` 只要求 file_count 在范围内、unpacked_bytes 类型合法、files 非空且有界。`contracts.validate` 没有附加不变量。可以让单项 files/manifest 都为 1，index.file_count 为 2，所有字节引用仍按最终内容正确重算。

**候选反证 2：worker 调用者是否补比了 index 汇总？不成立。**

`worker/main.py:L75–L88` 检查发行/游戏/通道/slot/profile、对象引用、索引 release/object 身份；没有比较 index.file_count 或 index.unpacked_bytes。`packages.py:L26,L58` 比的是真实文件数/真实展开量与 manifest，并未读取这两个 index 字段。`crypto.Signer.envelope:L31–L39` 校验 manifest schema 并签其规范字节，不读取 file index 内容来补充等式。

**候选反证 3：package.py 总会生成正确字段是否覆盖边界？不成立。**

`content_tools/package.py:L72,L84–L86` 的默认输出一致是正向证据，不是强制所有上传输入经该函数产生的证据。对象 SHA 与 manifest 绑定只能证明那份语义不一致的 index 确实就是被批准的字节，不会校正其中错误的 summary。

**候选反证 4：客户端是否会超声明安装？推翻这种扩大表述。**

`Installation.kt:L144` 在解包前校验 index.file_count；`L178` 在交换前校验 index.unpacked_bytes。`L167–L169` 每次写前检查单文件及 manifest 总量，且未通过就不能到 `L188` VERIFIED。因此保留的是坏输入通过 worker 并导致 Android 拒绝/迟拒，不是客户端突破声明上限。

原报告 F3 的额外全局读预算观察（`PKG-04.md:L71`）也成立但需独立描述：`packages.py:L50–L57` 在每文件声明内流式读取，只有全部读完 `L58` 才比 manifest 总量。错误的总声明可能浪费授权 worker 的 CPU/I/O；不会被置 verified，也没有解包到 Android 磁盘的越界证据。不能把它与坏 summary 的 verified 路径混写为同一结果。

规范依据：`04-transfer-install-save.md:L53` 明确“文件索引长度和总和必须一致”；PKG-04.03 `requirements.json:L1439–L1440`。保留 P2。

## F4：未验证 staging 保留 — 行为保留，规范违例降级

**源码观察被证实：**

- `Installation.install:L138–L140` 先登记 CREATED 和创建 staging；`L162–L173` 可以发生写失败/坏 hash，此函数没有异常清理块。`TransferRunner.kt:L48–L54` 记失败或等待，不立即清 staging；`Database.kt:L44–L45` 五次或 permanent 后可以进入 failed。
- `InstallCommit.recover:L26–L29` 对 CREATED/EXTRACTED 返回 false；`Installation.recover:L214–L215` 保留 paused/failed 的未完成记录。
- 重试 `Installation.kt:L122–L140` 保留之前恢复记录后清本操作 staging；取消 `L229–L270` 按派生目录清 staging、下载 workspace，保护未知记录和唯一旧副本。不是没有清理入口。

**对“因此肯定违反 .04”的反证：**

1. `.04` 原文（`requirements.json:L1443–L1444`）写“失败仅清理该安装的 staging，保留旧有效版本、下载可信段和用户数据”，没有写“失败返回前”“自动”“终态后 N 秒内”。它可以约束清理对象及保留范围，也可以被产品理解成失败就应清。单靠这句不能唯一确定清理时点。
2. 技术章 `04-transfer-install-save.md:L53` 更明确写“失败只处理本安装staging，不改旧版和保存目录”，强调作用域；`L59–L60` 为 CREATED/EXTRACTED 写继续或受控取消/继续验证，而非一切中断先删除。
3. 已接受的补充实现约束 `ADR 0008:L7,L11,L23–L33` 让 failed 仍持有操作所有权，并允许恢复材料/清理记录保留和可重试。`L27` 要求同步失败保留恢复记录，`L29` 要求缺失/坏候选保留旧副本与 journal，`L33` 禁止不明归属时强删。这不能被拿来证明所有 EXTRACTED 字节必须永久保留，但足以推翻“未立即删 staging 本身就一定是缺陷”的推理。
4. 原报告 F4 没有展示现有安装、save、可信段被删除或半包可启动；它也没有展示丢失 operation/journal 归属的永久 orphan。保持 failed 意图且等待明确重试/取消，是现有设计的已知持久状态。一次操作的多次重试复用同 ID 并先删旧 staging，不会由每次重试无限叠加同一个操作的展开目录。

**最终判定：降级，不作为已确认的 .04 硬性违例或阻断验收发现。** 保留为 P2 空间回收优化候选，或文档需求澄清：终态失败的不可复用展开字节是否应自动释放、何时释放、是否展示实际占用、清理失败怎样进入可重试状态。若产品选择自动释放，修正必须只覆盖确定 VERIFIED 前且归属明确的失败；不能把恢复候选/唯一旧副本笼统放进 finally 删除。用户取消后清理下载包属于取消语义，不应被解释为失败丢了可信下载段。

这不是推翻“存在大量失败 staging 字节”的实物事实，而是拒绝把缺少时限的要求强解为即时自动清理。若原报告坚持 partial，应把“清理时点需求待明确”与源码已确认差异分开，不能写成纯 high-confidence 规范违例。

## 搜索与限制

成功搜索覆盖 `verify_archive/safe_path` 所有生产调用者；worker 的 file_count/unpacked_bytes/file_index；Schema validator 和签名；发布/审核入口；制作工具；Android Installation/InstallCommit/TransferRunner/Database 的失败、恢复、重试和取消；工程章及 ADR0008 的失败/清理约束。没有发现可推翻 F1–F3 的发布前保护。早期个别 Windows glob 路径无效，改为明确文件或目录加 `-g` 后重新读取；不把报错视为缺失证据。

未执行最小 ZIP 探针、真实 HTTP 发布、平台文件系统行为、Android I/O 或 ENOSPC；“可通过/必拒”的结论来自固定源码对人工构造条件的演绎，而不是声称本轮运行已复现。正式部署与真机验收仍按用户要求暂缓。
