# 可执行契约与验证说明

[文档总索引](../../README.zh-CN.md) · [技术基线](../README.md) · [当前使用与迁移](../../hall/operations-v0.10.0-2026-12-03.md)

当前扩展 **1.6.0**，合并 **59 HTTP 操作 / 52 路径**；原 [OpenAPI 基线](openapi.json)的 **43 操作 / 40 路径**保持编号，由服务与 [extensions-v1.1.json](extensions-v1.1.json) 合并加载。扩展文件名为兼容入口保留，不表示其 info.version 仍为 1.1。Room 4、投影 4、运行 ABI 1、manifest/save/registry schema 1 分别版本化。

证据的可选 `input_modes_tested` 只接受已声明且通过的模式子集，旧证据不追认逐项通过。注册表 `live_settings` / `performance_overlay` / `cache_observations` 缺省 false；ABI 1 的三个可选设置/观测导出不改变结构体与命令枚举。私有 IPC 11–15 按 session/generation/nonce/PID 关联。客户端附加记录包括加密草稿所有权/修订、本机缓存观测及 `old-versions` 清理回执操作。完整边界及 S3 旧授权排空迁移见 [ADR 0017](../decisions/0017-staged-uploads-and-paused-runtime-settings.md)。

契约定义格式与守卫，示例为虚构协议数据，不含可玩游戏、密钥或生产信任根。当前源码与实际回归见[本轮执行](../../hall/verification/completion-v0.10.0-2026-12-03.json)，历史基线校验不能替代服务/新候选真机/部署验收。

## 契约清单

| 文件 | 固定内容 |
| --- | --- |
| [openapi.json](openapi.json) | OAS 3.1.1；40 路径、43 操作；公开/管理身份、字段、幂等、角色和需求关联 |
| [extensions-v1.1.json](extensions-v1.1.json) | 当前 1.6.0 增量，服务合并为 59 操作/52 路径 |
| [domain.schema.json](domain.schema.json) | 通用标识/字节/状态及公开/管理 DTO，按各对象明确字段规则 |
| [operations-extension.schema.json](operations-extension.schema.json) | 运维扩展与严格过滤诊断 |
| [client-state.schema.json](client-state.schema.json) | 能力探测、清理回执、保全副本、反馈意图/草稿和本机缓存观测 |
| [release-manifest.schema.json](release-manifest.schema.json) | 发行、模块/profile/shader/driver 依赖、对象索引、空间、存档与离线条件 |
| [signed-envelope.schema.json](signed-envelope.schema.json) | 原始 payload、用途、key_id、Ed25519、摘要和签名编码 |
| [file-index.schema.json](file-index.schema.json) | 所有声明资源的相对路径、长度、摘要和角色 |
| [chunk-index.schema.json](chunk-index.schema.json) | 固定 8 MiB 段、偏移/长度/摘要、总对象身份 |
| [runtime-registry.schema.json](runtime-registry.schema.json) | APK 内可信 slot、唯一库名、精确构建与依赖版本 |
| [compiled-slot-identity.schema.json](compiled-slot-identity.schema.json) | ELF 中实际编入的 slot 身份，精确对应注册表字段，不包含库自身摘要 |
| [save-backup.schema.json](save-backup.schema.json) | 用户备份中的游戏/档案/组/提交序号/文件清单 |
| [policy.schema.json](policy.schema.json) | 单调 epoch、精确版本下架/阻断、已撤销签名 key |
| [app-update.schema.json](app-update.schema.json) | App 包名/版本/证书、APK 对象和更新说明 |
| [local-records.schema.json](local-records.schema.json) | READY、transfer、install journal、session、save commit 耐久记录 |
| [runtime-event.schema.json](runtime-event.schema.json) | 会话/代次/序号、真实阶段、提交和错误事件 |
| [state-machines.json](state-machines.json) | 传输、安装、会话、发行的枚举、边和守卫说明 |
| [errors.json](errors.json) | 错误码、HTTP 状态、重试/恢复与玩家文案 |
| [runtime-api-v1.h](runtime-api-v1.h) | bootstrap/module C ABI、上下文、生命周期回调所有权 |

Schema 使用 Draft 2020-12、离线可解析 `$id`；`schemas.nsa.invalid` 是命名空间，验证时注册本地资源，不发网络请求。OpenAPI 固定 [3.1.1 语义](https://spec.openapis.org/oas/v3.1.1.html)，不把它称为最新版本；实现不能因工具默认 OAS3.0 而改变 nullable/JSON Schema 行为。

## Schema 之外的硬性检查

1. ByteCount 是十进制字符串，语义范围≤Long.MAX_VALUE；任何求和/预留运算检查溢出，超过 2^53 不转 JS Number。
2. 文件路径≤1024 UTF-8 字节、≤32 层，拒绝绝对/盘符/UNC/空/点/上级/反斜线/控制字符、链接与归一化冲突；Windows 制作端拒绝大小写和保留名冲突。仅 regex 不足以代替真实路径归属与 no-follow 检查。
3. file_count 与数组长度、各文件长度之和与 unpacked_bytes 一致；不得有额外文件、重复文件或缺文件。
4. chunk index 从 0 连续、偏移无洞无重叠、非末段 8 MiB、末段为剩余长度，总和等于对象大小；清单和索引身份/摘要一致。
5. slot 和 library_name 唯一，manifest 模块、profile、shader、driver 与 APK 注册表精确匹配；下载包不能指定任意绝对库路径。
6. raw payload 的摘要和 Ed25519 签名通过才解析；目的绑定消息为 `NSA/<purpose>/v1` + NUL + 原始 UTF-8 字节。key_id 必须来自该用途既有信任根。
7. 保存包归档及展开各≤2 GiB、文件≤10000，全部文件摘要/总量匹配；不能覆盖其他游戏或正在运行的存档。
8. 本地 durable≤total；READY 与已签发行/真实目录/DB 一致；session source_screen 实际存在；状态转换、锁、nonce、seq 不由 Schema 自动保证。
9. verified 证据必须包含时长/实际读档/输入/帧时间/游戏速度/测试计划，满足 [质量口径](../08-quality-governance.md)；合法 JSON 不等于已验证可玩。
10. 请求通过 Schema 之后仍要认证、角色/范围检查、幂等、revision、双人审核与真实对象核验；不得以字段正确代替业务守卫。
11. `.nsa_identity` 必须是唯一、分配到镜像的 ELF PROGBITS 段，包含至多 16 KiB、NUL 结尾的严格 UTF-8 JSON；拒绝重复字段、非整数版本或非有限数值。核对实际 AArch64 共享库、全部身份字段与真实 `DT_SONAME`，再复制完全相同的字节；打包后重复核验，手机继续核对实际 ABI/`get_info`。新库需重新编译，不能将旧库摘要配上新构建标识。

## 示例与签名向量

[examples](examples/README.md) 提供索引、发行/运行注册表、存档、READY/journal、运行事件和签名 envelope；只包含小型虚构数据。归档本体并不存在，示例 archive hash 只是协议占位，不能用它演示安装成功。文件索引对虚构文字字节计算真实摘要，索引对象摘要与清单互相校验。

签名 fixture 公钥为临时测试生成，`production_trust_root=false`；私钥从未保存。校验器验证原向量通过、被改字节和错用途失败。若重生成向量，必须在临时进程生成新 key、签完整原始 payload，并同步公钥/信封，不把私钥写盘或加入生产配置。

## 重跑文档校验

验证依赖单独列在 [requirements-validation.txt](requirements-validation.txt)，仅供文档工具，不是产品后端依赖锁。使用 Windows 原生 Python 3.13（或经验证兼容的版本）在任务根创建工具目录，依赖与缓存留在用户指定路径。示意命令中的路径按实际工具位置填入：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:TEMP='E:\dev\sandbox\游戏移植\tools\temp'
$env:TMP=$env:TEMP
$env:PIP_CACHE_DIR='E:\dev\sandbox\游戏移植\tools\pip-cache'
python -m venv 'E:\dev\sandbox\游戏移植\tools\doc-venv'
& 'E:\dev\sandbox\游戏移植\tools\doc-venv\Scripts\python.exe' -m pip install -r docs/engineering/contracts/requirements-validation.txt
& 'E:\dev\sandbox\游戏移植\tools\doc-venv\Scripts\python.exe' -X utf8 docs/engineering/verify_baseline.py --report 'E:\dev\sandbox\游戏移植\doc-review.json'
```

先创建对应 TEMP/cache 父目录，必要时为已有 Python 传入任务内 `--deps` 目录。校验器只读规范，报告仅写显式路径，默认 stdout。内容包含需求/页面/验收追踪、离线 Schema/OpenAPI、示例语义、签名和负例、状态和本地链接。报告不包含游戏/服务已运行的结论。

离线阅读手册由 [build_handbook.py](../build_handbook.py) 从 14 份规范 Markdown 生成；使用同一文档工具环境运行，修改源后同步重建。正文中的 Mermaid 源以代码块保留供研发查看，不依赖远程渲染服务。

## 历史兼容增量（保留原版本范围）

2026-12-01 兼容修正：`DiagnosticRequest.content_type` 允许客户端实际使用的 `application/zip` 与旧版 `application/gzip`；两种格式都只容纳 ≤1 MiB、相同白名单 JSON 诊断报告，ZIP 仅允许 `diagnostic.json` 一项。`DiagnosticAccess` 返回实际媒体类型，后台下载按类型命名。离线校验同时验证原始 43 个操作及合并后的 53 个操作（48 路径），扩展引用同样禁止网络解析。


## 0.8.0 additive consistency rules / 一致性补充

[ADR 0015](../decisions/0015-recovery-approval-and-evidence-consistency.md) freezes OPT-32–56. Extensions are **1.4.0**, with the same 57 operations/51 paths. `ReleaseApproval` binds affirmative review to exact committed facts; blocking invalidates it and restoration stays blocked until independent review plus new applicable evidence. `EvidenceSummary` exposes a redacted date/range, and browse DTOs include runtime/minimum metadata for local action overrides. Operator-only raw evidence remains private.

`AndroidReadyMarker` explicitly maps the private `.ready.json` three-field adapter. `release_id`, `manifest_sha256` and `file_count` are serialized. `game_id`, installed directory, selected index, byte count, file hashes, slot and transaction owner are resolved from the validated immutable manifest/index, owned journal and fixed private paths. The adapter schema does not authorize activation: full index/file verification, publication barriers and Room activation still apply. The normative eleven-field `ReadyMarker` remains unchanged for other consumers.

`AndroidInstallJournalV2.save_backup_fingerprint` binds the latest actual committed-save snapshot. `AndroidSaveImportIndexV1` carries optional from/target release and manifest identities together for rollback; the save index and active release update in one Room transaction. No Room column migration or ABI change is required. Old markers/journals stay readable; a missing old fingerprint triggers a fresh backup.

Audit revision references distinguish mutations from read-only signing. Consent-generation event IDs prevent legitimate regeneration conflicts, and the server discards only conflicting observations while accounting for the entire batch. These are source/contracts, not device or deployment acceptance.

`StaffSubject` represents an opaque authenticated reviewer/blocker identity (1–200 characters), including OIDC subjects containing uppercase or punctuation. It does not use the lower-case content-ID pattern. Rights and release review/block fields share this definition; role/scope and independent-review checks remain server responsibilities.

后续 1.5.0 的不透明工作人员身份、受控图片、限制声明、触屏/关键路径及维护记录见 [ADR 0016](../decisions/0016-launch-maintenance-and-publishing-boundaries.md)。当前合并结果以开头 1.6.0 和实际契约为准，历史路径数/版本不作为当前清单。
