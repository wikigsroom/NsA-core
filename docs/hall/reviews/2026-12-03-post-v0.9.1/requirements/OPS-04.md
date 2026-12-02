## OPS-04 — 上传回验、签名与不可变私有对象

> 上传对象存储后完成真实下载、摘要和解包验证，生成签名发行清单。对象采用不可变版本地址，禁止原地替换一个已发布 release 的字节内容。
>
> — `docs/product/data/requirements.json:L2893-L2912`；`docs/product/产品需求细则.md:L1214-L1227`

**Verdict:** partial · confidence: high。固定源码 `98f2921d03681ce39f196d0c61ed43a18104cd3e`，2026-12-03。四条规则全部逐项审查，发现一个 **P1 条件性授权上传者风险 OPS-04-F1**。没有操作真实 S3、PostgreSQL、部署、浏览器或手机；没有运行应用测试或新增探针；不提升验收状态。

约束来源：已读上层/仓库 AGENTS、CLAUDE，以及指定单需求工作流、分析格式、服务领域说明与严重性量表。基线/补充核对 `docs/engineering/06-services-api.md:L65-L77`、`07-build-release-operations.md:L23,L31-L66,L99,L119`；ADR 0004:L10-L28、0013:L11、0014:L7-L11、0015:L5,L11、0016:L7-L9。页面 S04/S06 的实际阶段与来源约束见 `docs/product/页面与交互验收规格.md:L73-L112`。

| 规则 | 判定 | 结论 |
| --- | --- | --- |
| OPS-04.01 | partial / high | 新身份、只读事实、上传者/审批边界存在；S3 single PUT 的旧授权仍指向最终键，无法由数据库 verified 状态撤销。 |
| OPS-04.02 | implemented / high | 完成上传及 worker 都有真实存储回读，索引/ZIP/展开文件/分块/完整摘要都有检查；后续不可变性由 F1 单独评价。 |
| OPS-04.03 | implemented / high | 验证后独立精确审批、有效范围、正式兼容证据和签发限制均可追踪；v0.9.1 signer 的 game 只读修正已在。 |
| OPS-04.04 | partial / medium | 应用无公开对象列表、清单不保存临时 URL、原始材料按角色/范围访问；实际 bucket/IAM/ACL 不在本次可核实范围，不宣称已公开列表或已完成生产验收。 |

---

## OPS-04.01

> 对象地址不可变，字节变化创建新 object_id/release_id，不覆盖已发布对象。
>
> — `docs/product/data/requirements.json:L2898-L2899`；细则:L1222

**要求的实际属性：** 已验证、已关联或已发布对象的可读字节必须始终绑定其对象/发行身份；旧上传能力不能改变最终内容。

**Where enforcement lives：**

- `services/catalog/app.py:L46-L47,L595-L609` 为每次登记分配随机新 ID；`services/catalog/db.py:L13-L20,L90-L110` 的复合主键、已存在身份拒绝与 revision CAS 防止正常登记覆盖旧记录。
- `content_tools/package.py:L39-L46` 拒绝已存在归档；`content_tools/publish.py:L37-L47,L85-L97` 对 journal 指纹、输入与终态做检查，变化要求新 release；L113-L119 也拒绝上传索引内容改变。
- 本地传输 `app.py:L841-L884` 验证 HMAC 对象/方法/期限、owner、uploading/pending 状态；流式写独立 incoming 文件，再按原 revision/state/expiry 条件锁住行后 rename。因此 verified **已经提交之后**重放本地旧 PUT 会被拒绝；在途 PUT 的最终发布也检查状态。不能据此声称 S3 分支同样检查状态。
- multipart 只授予绑定 upload_id/part_number 的 upload_part，服务端要求段号完整有序并完成合并：`app.py:L96-L100,L600-L615,L627-L631`。本次不把已完成 multipart 的旧 part URL 等同于最终键的 PutObject。

**缺口：** 生产 single 分支只有最终键的 PutObject，缺少验证后的封存或版本绑定。它受到 URL 期限限制，但不受之后的数据库状态约束，详见 F1。

**判定理由：** 正常身份、客户端重跑和本地已提交状态边界存在，不能判 absent/contradicted；生产小对象仍有可达的条件性相反路径，因此 partial。

---

## OPS-04.02

> 上传完成后从对象服务真实下载验证长度、完整 SHA-256、索引和解包一致性。
>
> — `docs/product/data/requirements.json:L2902-L2903`；细则:L1223

**要求的实际属性：** 校验真实存储字节，不能只接受 complete 声明或 ETag；归档、索引及每个展开文件必须一致。

**Where enforcement lives：**

- complete 合并后调用 `Objects.size_hash` 并比较声明长度/完整 SHA-256，然后才写 verified：`app.py:L627-L648`。`storage.py:L36-L45` 对 S3 实际 get_object Body 或本地对象文件读完计算摘要，没有以 ETag 替代完整 SHA-256。
- `services/worker/main.py:L53-L89` 拒绝未验证工件，重新读回非归档工件，要求唯一 SBOM 提议且验证 manifest Schema、game/release/version/channel、build profile/slot 和三个对象长度/摘要引用；额外归档也会回验。
- S3 `download_path` 实际下载到临时文件，本地打开对象目录的真实文件：`storage.py:L59-L71`，worker:L90-L99。不是使用制作端已有目录冒充最终字节。
- `index_store.py:L119-L205` 校验 UTF-8/精确 JSON 字段、重复/碰撞/树冲突路径、计数/总长度、分块顺序和 8 MiB 几何；`packages.py:L13-L54` 校验 ZIP 元数据预算、精确文件集合、安全类型/路径、逐展开文件长度/摘要、完整展开总量、逐块及完整归档长度/SHA-256。
- 验证过程 `worker/main.py:L24-L50,L104-L158` 用可续租随机 owner 和原 release revision/state 提交结果；失去租约、失败或管理员新状态不会被旧作业覆盖。L100-L102 明确验证候选只做 Schema 校验，不签未批准内容。

**判定理由：** 要求的回验确实存在且覆盖完整内容链，判 implemented；这是源码执行路径结论，未宣称真实生产 S3 验收。该规则不能替代 .01 的持续不可变性：索引先 size_hash 后 download_path 也未固定同一 VersionId，F1 的键变化可使两次读取不再对应同一版本。

---

## OPS-04.03

> 通过验证再签名候选清单并开放内测，正式上架再完成范围/兼容/审批门槛。
>
> — `docs/product/data/requirements.json:L2906-L2907`；细则:L1224

**要求的实际属性：** 未验证/未批准发行不能交付签名清单；内部资格、范围和正式兼容证据各自检查。

**Where enforcement lives：**

- 路由从 OPENAPI 注册；进入 dispatch 前鉴权并检查契约角色，handler 再检查 action/项目/对象范围：`app.py:L741-L764,L836-L839`，`auth.py:L23-L44,L51-L85`，`artifact_access.py:L57-L79`。
- `reviewRelease` 在验证之后、拒绝作者自审；publish 需要 approved、当前肯定审批、独立有效 rights、manifest 和 official verified evidence：`app.py:L650-L698`。
- `approvals.py:L21-L74` 将发行内容、manifest 摘要、rights revision、证据 ID/revision/内容摘要、游戏限制声明绑定到批准摘要；修改这些事实会失配。缺少 game 明确拒绝，肯定声明只接受布尔 true。
- 内测 bootstrap 使用一次性 access_grant；internal_content、rights 时窗/地域、可见/阻断状态在 manifest/new/renew 路径实施；下载还必须满足 capability context、精确对象和适用兼容，内部未验证/实验状态需显式同意：`app.py:L131-L151,L236-L248,L311-L345`。channel=internal 的已发布记录提供内测交付，manifest 在获取时签发。
- 生产签名由独立进程解析 committed 事实，API/worker 不加载私钥：`config.py:L79-L95`、`crypto.py:L49-L53`、`remote_signer.py:L18-L61`。signer 的 `approved_payload` 只允许 published/unlisted release，重新检查精确审批、有效独立 rights 与 verified manifest；请求只提交 target/digest，返回前核对其与实际解析 payload 一致：`services/signing/main.py:L48-L70,L122-L141`。

**v0.9.1 修复核对：** `postgresql-boundary.sql:L29-L35` 和 `migrations/0001-game-declaration-read.sql:L1-L7` 都包含 game 只读。signer 仍不读 artifact/feedback/diagnostic/roles，只能更新指定 policy 行并写审计（完整 SQL:L6-L8,L31-L35）。`test_review_followups_round.py:L184-L214` 从真实 SQL 提取 allowlist，执行实际解析器的 game 可见/不可见与非布尔声明拒绝用例。这里只读其定义，未运行测试，也未把它当成真实 PostgreSQL 角色验收。**已修复的 game 读取遗漏不作为新发现。**

**判定理由：** 对已验证数据库事实的签名与发布门槛 implemented；它不等于对象已经存储封存。S3 原 PUT 绕过的是外部写能力，不是伪造 reviewer、绕过 signer 或获得任意签名。

---

## OPS-04.04

> 私有对象不开放公共列表，临时 URL 不记录到不可变清单或公开 Git。
>
> — `docs/product/data/requirements.json:L2910-L2911`；细则:L1225

**Where enforcement lives：**

- 未发现公开 raw artifact/bucket 列表路由；本地对象只有 GET/PUT，生产该路由 404：`app.py:L836-L885`。按对象审阅访问要求 verified、种类角色以及 owner/assigned object/项目范围：L539-L544，`artifact_access.py:L7-L19,L57-L79`。owner、内部图片和玩家下载有各自的短时授权路径。
- 清单的三个对象引用都是闭合 Artifact（object_id/bytes/sha256），清单不允许额外 URL 字段：`domain.schema.json:L237-L255`、`release-manifest.schema.json:L80-L88,L155`；更新 APK 也复用此 Artifact（`app-update.schema.json:L37-L39,L71`）。
- URL 只在 grant 响应生成；审计记录原因/修订/引用而不保存授权正文：`app.py:L96-L120,L378-L380`。HTTP replay response 使用认证加密：L813-L815，`receipts.py:L19-L43`。
- publisher journal 确实包含上传响应和短时授权，**属于私有可恢复检查点，不是不可变发行清单**：`publish.py:L30-L47,L85-L93`，ADR 0004:L23-L28。默认位于 .gamedump 或 services/local（publisher:L160-L163；`.gitignore:L23-L24,L46-L53`）；这些路径不会默认进入 Git。任意外部自选目录的手工误提交不能由 ignore 规则全面证明不会发生。
- Android 只持久化白名单下载身份，不存 URL/凭据：`TransferProtocol.kt:L14-L31`、`TransferRunner.kt:L129-L144`。限定源目录的现成签名 URL 标记扫描为 0，见搜索记录。

**判定理由：** 应用访问与清单分离已有实施；`production.env.example:L1-L2,L25-L30` 明确 bucket 和角色由运营提供，`Settings.load` 也只要求 bucket 配置（config:L78-L95）。没有真实 IAM/ACL/Block Public Access/CDN 资料，故全规则 partial/medium；没有发现公共列表已经开放，不将未部署事实写成漏洞。

---

## OPS-04-F1 · P1 · 条件性授权上传者完整性/可用性

**标题：S3 single PUT 的旧授权仍可改写已验证对象的最终键。**

触发前提是生产采用允许同一未到期预签名 PutObject 重写相同键的 S3/S3 兼容提供器，并且没有额外强制的一次写入策略。具有 upload 权限的 builder/editor/qa/admin（`auth.py:L23-L29,L82-L85`）为自己的新小对象获得授权；该对象先按正常流程上传、验证、关联和必要的独立审核/发布。持有该原 URL 的人随后在 900 秒期限内再次 PUT 不同字节，不需要全局 bucket 凭据，也不需要选取其他对象的键。

直接机制：

```python
# services/catalog/app.py:L96-L100
if self.objects.s3:
    if part:
        return self.objects.presign('upload_part', object_id, UploadId=part['upload_id'], PartNumber=part['number'])
    return self.objects.presign('get_object' if method == 'GET' else 'put_object', object_id)

# services/catalog/storage.py:L85-L86
def presign(self, operation, object_id, **extra):
    return self.s3.generate_presigned_url(operation, Params={'Bucket': self.settings.s3_bucket, 'Key': object_id, **extra}, ExpiresIn=900)
```

`createArtifactUpload` 在 <64 MiB 时走 single，给的是最终 object_id 的 PUT（`app.py:L595-L609`）；调用未签入登记时的 SHA-256、长度或条件写入参数。complete 读完旧字节后仅更新 verified 和 ETag（L643-L648），没有转存到不同只读键或撤销已发出的 S3 能力。此后 S3 get_object/download_file/GET grant 都只指定 Key（`storage.py:L36-L86`），没有固定已核验的 VersionId。生产 /objects 404（app:L843）因此不会让直接到 S3 的 PUT 执行本地状态检查。

精确审批保护的是数据库记录而非实时对象内容（`approvals.py:L21-L38,L57-L74`）；独立 signer 也从 committed manifest 等事实解析，不读取原对象（`signing/main.py:L48-L61`）。因此 verified、审批摘要、发行 revision 和已签清单可保持不变，底层同一键的字节已变化。风险包含在 worker 成功之后及较快完成的发布之后；在 worker **之前**修改已关联构建工件，通常会由其完整回验发现。

| 消费者与已走通路径 | 既有防护与剩余影响 |
| --- | --- |
| publisher upload → complete → build → worker → manifest CAS → review/publish → signer → grant → Android | worker 对所有构建工件真实回验，包有文件/分块/完整摘要。Android `TransferRunner.kt:L151-L175,L203-L234,L250-L253` 和 `TransferProtocol.kt:L16-L44` 拒绝版本/索引/分块/完整摘要变化，主要影响是无法完成下载或修复，不能据此主张接受任意代码。 |
| complete → inspect_image → game image admission → image_url → AsyncImage | 入库有 8 MiB、尺寸/格式/像素检查（`media.py:L6-L25`、app:L643-L648），后续只查保存的 image_admission（app:L187-L203）。封面/截图直接传 URL（`HallApp.kt:L308,L619-L625`），后续字节不逐次验摘要，可绕过原图片入库结果。 |
| verified rights/evidence/runtime/SBOM → 登记/审阅 → approval → raw artifact access | 登记、kind、角色/项目范围和 verified 检查均在（app:L539-L582,L650-L665；`artifact_access.py:L57-L79`）。原始附件变化不自动增加 rights/evidence JSON revision，审阅 URL 仍可取到新字节。相关 build 工件在下次 worker 验证时才再哈希。 |
| verified app_apk → candidate review → publishAppUpdate → signer → artifact grant → AppUpdater | 精确 metadata/审核/版本递增检查在 app:L404-L425,L479-L498；签名解析在 signing:L62-L69；`AppUpdater.kt:L51-L91` 再查完整长度/摘要、包名、版本和证书。替换会造成更新不可用，不能据此宣称安装恶意 APK。 |
| Objects.put、维护与备份 | put helper 本身覆盖键（storage:L73-L83），但在 services/devtools/content_tools 找不到调用方，不把未暴露 helper 当独立攻击入口。维护删除的是过期诊断（worker:L166-L195）。生产备份要求 versioning 并保存 VersionId（`hall_backup.py:L118-L134`），它未绑定在线登记和 GET，不能保证实际交付已核验版本。 |

**现有保护/反证：** 随机新身份、OIDC/RBAC、owner、对象范围、独立 reviewer/publisher、严格签名、15 分钟期限、本地最终状态检查、multipart 上传会话绑定和客户端摘要校验全部保留。普通玩家不能自行取得已发布任意键的上传能力。外部 IAM/bucket 写一次策略可以消除或缩窄前提；本次没有这些配置，也未证明任何真实部署可被利用。单启用 versioning 保留历史不等于在线 GET 固定原版本。

**建议：** 仅向客户端授予独立暂存键；停止其写入后核验并封存到上传者不可写的最终身份，再进入审批和发行。若使用版本/预期摘要/写一次条件方案，必须把已核验身份固定到所有读回和交付，而不只是记录历史版本或 ETag。需要在授权隔离环境覆盖 complete 后、worker 后、发布后的旧 URL 重放，和小归档、索引、图片、材料、证据、SBOM/runtime、APK；也检查 multipart 旧 part grant、版本化 bucket、并发 PUT/complete、验证期间替换。任何旧 URL 重放必须被拒绝或仍只交付精确已验证版本。

---

## Paths walked 与搜索结果

- `content_tools/publish.py`：request/stage 私有检查点 → upload 单段/多段 → complete → create/review rights → archive/index/SBOM → build/release → verify operation 轮询 → independent review → publish。入口 L15-L28、L37-L83、L85-L140。后台另一调用者 `services/admin/app.js:L66` 同样请求单段上传、PUT、complete。
- `app.py`：OPENAPI/角色入口 → create/parts/complete/abort → build/release/evidence 与访问范围 → verify enqueue → review/publish/block → manifest/new/renew → download/image/raw access。具体 L539-L698、L311-L345、L187-L203、L841-L918；DB create/change 已追至 `db.py:L90-L110`。
- `worker/main.py`：operation claim/lease → verify → storage/index/package callees → 新事务 owner/revision 检查 → manifest/release/result CAS，L24-L158；失败和失去归属路径均读。Objects 本地/S3 方法全文已读；包/索引完整验证和客户端消费逐项见前表。
- `signing`：RemoteSigner pin/digest/envelope → authenticated `/v1/sign` → approved_payload → require_release_approval → reviewed_facts/rights/evidence/game → schema/domain-separated Ed25519。源码 `remote_signer.py:L18-L61`、`signing/main.py:L48-L70,L81-L106,L122-L141`、`approvals.py:L21-L87`、`crypto.py:L20-L39`；SQL allowlist 与增量脚本均读。

| 搜索 | 范围与结果 |
| --- | --- |
| OPS-04；upload/object/sign/S3/immutable | requirements/product detail 与 ADR 中找到精确四规则及补充约束；不把旧验收记录当实现证明。 |
| createArtifactUpload / completeArtifactUpload / authorizeUploadParts / abortArtifactUpload / verifyReleaseArtifacts / publishRelease / add_api_route / /objects | 定位并读全部相关 API 注册/handler、publisher 与后台调用；无公开 bucket/raw artifact 列表路由。 |
| objects.put/read/size_hash/download_path/presign；.s3.；generate_presigned_url | services/devtools/content_tools 找到完成、诊断、worker、授权、图像、维护、备份路径；没有 Objects.put 调用。 |
| VersionId/version_id/IfNoneMatch/IfMatch/ObjectLock/ChecksumSHA256/ContentMD5/ACL/copy_object/put_bucket/get_bucket_policy/get_public_access_block/list_objects | services/content_tools 的 Python/SQL/JSON 为 **0 hits**；扩大到 devtools 仅 hall_backup:L124,L126 的版本记录相关，不在在线读取路径。 |
| sha256/hash/ETag/cover_url/screenshots/download_url | Android 找到索引/分块/完整包/APK拒绝改变的保护；图片仅 URL 消费。 |
| nsa_signer_read / limitations_declared / game_visible / approved_payload | SQL 模板、v0.9.1 增量和实际审批解析已修正；host test 定义不能证明数据库实角色已部署。 |
| 现成 `X-Amz-(Signature|Credential)=` 或长 `grant=` 值，文件名扫描 | services、content_tools、docs/engineering、docs/product、.github 的 py/js/md/json/yml 为 **0 matching files**；不是全部 Git 历史/任意凭据编码的扫描结论。 |

早期定位搜索中的不存在目录 publisher/hall_tools 和 requests.schema.json 已更正为 `content_tools/publish.py`、`domain.schema.json`/`openapi.json`；不能把这些失败搜索用作缺失证据。

## Open questions 与验证边界

- 真实提供器的重复写入行为、IAM/ACL/Block Public Access、凭据角色、CDN 和限时 URL 策略均未提供/未运行；未建立已部署利用或公开列表暴露事实。
- 本地 complete 在哈希之后才改 verified（app:L643-L648）。本地旧 PUT 在 verified 提交后的保护已确认；与 complete 的并发替换时序未执行。本报告不把生产 F1 外推为本地所有时序已安全或已证实可利用。
- signer SQL 已包含 v0.9.1 修复；实际 PostgreSQL 角色是否非 owner、无 BYPASSRLS 且按模板部署，仍待独立授权验收。
- 当前树 URL 标记扫描和 ignore 仅提供有界证据，未审查完整 Git 历史，不声称所有位置都不会误提交。

仅新增本需求 JSON/Markdown 两份审查记录。源码、测试、交付/需求账本和验收状态不变。详细结构化触发、证据与限制以配对 JSON 为准。
