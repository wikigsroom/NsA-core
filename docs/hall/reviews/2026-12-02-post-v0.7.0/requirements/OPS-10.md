# OPS-10 · 审计、签名隔离、许可与源码边界

审查源码：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`（上级指定）。本次只读源码、规范和已有测试/验证记录，输出审查文件；没有执行测试、服务/签名请求、授权探针、Git 命令、浏览器或设备/部署操作。独立代码与规范反证由上级统一安排。

依据：[四条原始规则](../../../../product/产品需求细则.md)；[审计前后修订语义](../../../../engineering/05-data-state.md)；[管理端回查与审计](../../../../engineering/06-services-api.md)；[来源/许可发行资料](../../../../engineering/07-build-release-operations.md)；[ADR 0014](../../../../engineering/decisions/0014-health-admission-signing-and-operations.md)；[当前操作说明](../../../completion-operations-2026-12-02.md)。

| 子规则 | 结论 | 边界 |
| --- | --- | --- |
| OPS-10.01 | partial，0.98 | 必需操作都有审计路径；签名及 App 更新发布缺少具体修订记录，见 OPS10-F01。 |
| OPS-10.02 | implemented，0.94 | 生产源代码使用隔离 signer；实际 OS/DB/TLS 权限尚未部署验证。 |
| OPS-10.03 | partial，0.84 | Android 全文许可/来源控制已落实；最终工具/内容组件的完整许可与必要源码提供方式仍未证实。 |
| OPS-10.04 | implemented，0.93 | 忽略、目标仓库、受控发布路径存在；未做 Git 历史或最终二进制复审。 |

这里的 implemented 是所查源码控制结论，不提升产品验收。[当前四条验收记录](../../../data/requirement-acceptance.public-originals.json)仍是 `unverified_current_candidate`。

## OPS-10.01 · 敏感操作到审计读回

共同入口是 UI 理由/修订输入 → OpenAPI 注册路由 → 请求 DTO/管理鉴权/角色检查 → 管理分支 → `change`/审计 → 幂等回执 → 同一数据库提交。[DTO/鉴权](../../../../../services/catalog/app.py)、[幂等与提交](../../../../../services/catalog/app.py)。HTTP `request_id` 由中间层生成，并放入响应头；审计使用同一请求号。[请求号](../../../../../services/catalog/app.py)。

| 操作 | 写入链与字段 |
| --- | --- |
| 内容与范围审批 | 独立 reviewer + expected_revision + reason → change → 共用审计。[审批分支](../../../../../services/catalog/app.py) |
| 发布/下架/阻断/解除阻断 | 角色/目标范围 → expected_revision 状态变更 → 共用审计。[状态分支](../../../../../services/catalog/app.py) |
| 两种角色配置 API | 目标 subject/禁止自改 → 创建或 CAS → 共用审计；新角色记录保留输入 0。[角色分支](../../../../../services/catalog/app.py) |
| 初始管理员配置 | 单次主机引导 → 角色创建/变更 → 单独审计，包含 resulting revision、理由和随机 request_id。[引导审计](../../../../../devtools/hall_ops.py) |
| App 更新审核/发布 | 审核保存 expected_revision；发布创建 update、推进 candidate 后调用共用审计，但请求只有 reason/metadata。[更新审核](../../../../../services/catalog/app.py)、[更新发布](../../../../../services/catalog/app.py) |
| 生产签名/策略 | RemoteSigner 自建 sign-/policy- 请求号 → signer 用途鉴权 → 审批事实/摘要 → envelope + 同事务 Audit；记录服务 actor、目标、固定理由、摘要/key_id，但修订固定为空。[RPC 请求号](../../../../../services/catalog/remote_signer.py)、[签名审计](../../../../../services/signing/main.py) |

[共用审计](../../../../../services/catalog/app.py)只把输入 `expected_revision` 放入 payload，结果修订另在 `admin_result` 返回。普通 CAS 可由输入推知 +1，但并未显式保存前后修订；生产签名和更新发布连该具体输入修订都没有。未把“缺少原 HTTP 请求号传播”单独列为缺陷：规范没有明确要求服务请求号必须复用人的发布请求号，且 signer 服务 actor 与签名字节摘要确实存在。

读回：GET audit → 管理角色 → 时间/ID 排序分页 → `can_read_audit` 按管理员、本人或项目范围过滤 → 返回 payload、actor/action/target/request_id。[审计 DTO](../../../../../services/catalog/app.py)、[行范围](../../../../../services/catalog/record_access.py)。OPT-22 的 `created_at` 已实现，`occurred_at` 保留同一事件时间别名，已有测试覆盖相等与 schema；不能重报旧时间字段缺失。[已有测试](../../../../../services/tests/test_completion_round.py)。

## OPS-10.02 · API 到独立签名进程

生产配置必须给出 HTTPS signer、长服务凭据、key_id 和公钥 pin，并拒绝 `NSA_SIGNING_KEY`。[配置门槛](../../../../../services/catalog/config.py) → [production provider](../../../../../services/catalog/crypto.py) → RemoteSigner 只保留服务连接和公钥。客户端校验 pin、算法/用途/key_id、签名和精确 payload，禁止重定向；提交的是用途、对象标识、摘要、请求号。[身份 pin](../../../../../services/catalog/remote_signer.py)、[回执验证](../../../../../services/catalog/remote_signer.py)。

独立 signer 以自己的绝对私钥路径/数据库身份启动，按 token 摘要限制用途；从已提交 release/rights/manifest 或 App-update candidate 读取事实，再比较摘要签名。[启动配置](../../../../../services/signing/main.py)、[事实解析](../../../../../services/signing/main.py)、[签名事务](../../../../../services/signing/main.py)。策略在 signer 中解析并推进序列/快照；worker 校验未审核候选时只做 schema 检查。[策略委托](../../../../../services/catalog/policy.py)、[worker 边界](../../../../../services/worker/main.py)。生产备份只保留 signer 身份 pin；开发本地密钥另有明确分支。[备份分支](../../../../../devtools/hall_backup.py)。

以上确认 OPT-18 的源码隔离已经实现。[数据库边界文件](../../../../../services/signing/postgresql-boundary.sql)明确是 DBA 审核示例，不是自动执行的部署证明。OS ACL、独立服务身份、真实 PostgreSQL 非 owner/非超级用户/无 BYPASSRLS、网络/TLS、密钥托管与恢复均待用户安排部署。审批/恢复发布事实一致性由 NFR-06 审查负责，本项不重复开展或清除该问题。

## OPS-10.03 · 真实依赖到离线许可与发行资料

Android：release runtime lock → 精确坐标审核目录 → 选中 native 的摘要 → 全文/NOTICE 哈希核对 → 生成索引/全文 → 独立公开 staging → Gradle release → APK 资产/原生库集合和摘要 → 关于页离线列表/全文。[锁定坐标](../../../../../devtools/hall_notices.py)、[文本和未知依赖检查](../../../../../devtools/hall_notices.py)、[选中输入收集](../../../../../devtools/hall_native.py)、[公开输入核验](../../../../../devtools/hall_distribution.py)、[实际 APK 清单](../../../../../devtools/hall_verify_apk.py)、[离线读回](../../../../../android/app/src/main/java/org/nsa/hall/ui/OfflineNotices.kt)。未知依赖、全文被改、外部二进制 pin 变化已经失败关闭；已有 141 坐标回归，不能重报 OPT-23 旧缺失。[已有许可测试](../../../../../services/tests/test_isolated_signer_and_evidence_tools.py)。

公开 original 的 C/header/LICENSE 都有源摘要与 MIT 标记，公开 staging 仅允许 2048/Fifteen 和 bootstrap；私有 Turnip 记录发布页、归档/二进制摘要与 Mesa 许可目录，文字明确另需分发审核。[原创来源清单](../../../../../services/catalog/public_games.py)、[私有驱动来源 pin](../../../../../android/notices/catalog.json)。许可文本目录不构成 modified binary 的完整来源/许可清场结论。

桌面：平台 hash lock → CI 安装版本检查 → PyInstaller 收集包/数据/二进制 + 已追踪 nxnative 源码/许可 → DEPENDENCIES/SBOM → source/lock/版本核对 → ZIP 摘要/回读。[冻结包收集](../../../../../packaging/nx2android.spec)、[源码与许可复制](../../../../../packaging/build_bundle.py)、[清单生成](../../../../../packaging/dependencies/record.py)、[发行核验](../../../../../packaging/release_assets.py)。生成的桌面组件只包含名字、版本、PURL 等身份字段；是否带齐实际冻结组件的许可文本和必要源码提供方式，需要核对最终包，不能由版本匹配代替。

内容：package 的 manifest/file/chunk 身份 → SBOM → 上传时重建 SBOM → build/input_inventory_digest 关联；两个 SBOM 生成点的 `components` 都固定为空。[内容清单](../../../../../content_tools/package.py)、[上传清单](../../../../../content_tools/publish.py)。具体包是否包含需要登记的第三方组件必须结合实际输入和审核材料判断，本次没有读取私有游戏输入。

因此 .03 是全范围证据尚未闭合的 partial；未据此声称已发布二进制违反许可证，也未把未知依赖拒绝机制列为缺失。

## OPS-10.04 · 源码/私有数据到公开发布

仓库规则和只读 remote 配置指向 NsA-core；.gitignore 隔离工具链、构建、游戏 dump、密钥/环境、私有服务与生成原生/信任/许可资产和大证据。[工作约束](../../../../../AGENTS.md)、[目标仓库](../../../../../.git/config)、[忽略规则](../../../../../.gitignore)。工具 bundle 复制 tracked 源码/文档，而最终 ZIP 检查拒绝私有 roots、游戏包、APK、密钥/provisioning 和 BotW 模块。[复制边界](../../../../../packaging/build_bundle.py)、[最终包排除](../../../../../packaging/release_assets.py)。Android 用另建的双原创 staging 和受保护签名输入；不从 debug 树整包复制。

统一工作流显式向 NsA-core 上传，两个桌面 ZIP 检查/上传读回通过才公开。[发布顺序](../../../../../.github/workflows/release.yml)。已有 v0.7.0 回读记录的源码是 `2cd581af...`，两包各有 493 个 exact tagged doc/media 项；它证明该历史记录的范围，不证明本审查 `138ec6...` 的最终二进制。[历史身份](../../../verification/release-v0.7.0.json)、[回读范围](../../../verification/release-v0.7.0.json)。

忽略规则不是 Git 历史/force-add/远端无敏感内容的证明；本次没有执行 Git 索引/历史扫描、外部请求、凭据文件读取或新发行物解包。

## OPS10-F01 · P2 · 签名及 App 更新发布审计缺少具体修订

触发：授权的 App 更新发布或生产 release/app_update/policy 签名成功。共用审计仅取请求 `expected_revision`；App 更新发布请求只允许 reason/metadata，签名审计则明确写空修订。[审计写入](../../../../../services/catalog/app.py)、[发布 DTO](../../../../engineering/contracts/operations-extension.schema.json)、[发布状态写入](../../../../../services/catalog/app.py)、[签名写入](../../../../../services/signing/main.py)。

结果：审计仍有 actor、目标、理由、request_id，签名还有精确摘要/key_id，但无法从事件直接确认该次操作对应的提交对象/候选/策略修订；普通响应结果与有时限的幂等回执不能替代长期审计的前后修订关联。[规范](../../../../product/产品需求细则.md)和[前后 revision 约束](../../../../engineering/05-data-state.md)有明确要求。当前 AuditPage schema 允许省略修订，已有时间字段测试不会发现此问题。[机器契约](../../../../engineering/contracts/domain.schema.json)。

反证边界：payload 摘要能证明签名字节，但不等于数据库修订；新的 immutable update 的 revision 可推为 1，但候选推进和签名观察版本仍未写入事件。若有已接受的“不可变创建/签名免修订”决策或按事件永久关联的补充修订日志，可收窄或推翻本项。本次未发现。此项只涉及审计完整性，不宣称能越权签名、泄漏私钥或绕过发布门禁。

验证方式：静态追链并阅读已有测试；没有执行实验。待上级独立代码/规范反证后纳入最终报告。

## 未验证范围

真实 signer OS/DB/网络/托管与恢复，实际候选 APK 的手机/部署验收，最终桌面/内容二进制的完整许可和必要源码提供方式，Git 索引/历史/当前远端敏感内容，以及本源码修订的重新打包/回读均未验证。历史候选 `52703bf9...`、发行 `2cd581af...` 和当前审查源码 `138ec6...` 保持各自身份。
