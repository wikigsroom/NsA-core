# NFR-06 — 安全传输、信任与诊断边界

源码：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`。范围：四条细则的只读源码、契约与防御控制分析；不是生产部署或设备验收。

> NFR-06.01：生产全部 API/对象传输使用 HTTPS，内容受可信签名及完整性约束，管理端独立鉴权。<br>
> NFR-06.02：随机凭证存安全本地存储，日志默认脱敏，不使用证书校验关闭或硬编码管理 token。<br>
> NFR-06.03：签名根、轮换和撤销有版本与恢复流程；不接受 payload 自带未知根直接建立信任。<br>
> NFR-06.04：用户可预览诊断并选择上传，私钥和原始游戏数据不进入玩家端或 Git。<br>
> — `docs/product/产品需求细则.md:1417–1420`

| 规则 | 首遍结论 | 主要证据 |
| --- | --- | --- |
| NFR-06.01 | undecidable · 中等置信度；主要防护已有实现，完整批准事实控制待独立复核 | `config.py:79–95`、`crypto.py:49–53`、`remote_signer.py:22–61`、`signing/main.py:47–69,81–87,123–130`、`app.py:681–690,753–756` |
| NFR-06.02 | implemented · 高置信度，源码层 | `app.py:87–93`；Android `Api.kt:36–46,54–78`；`DiagnosticFields.kt:7–27`；`SessionDiagnostics.kt:19–38`；`app.py:641–646,742–748` |
| NFR-06.03 | implemented · 高置信度，源码与流程层 | `Trust.kt:69–90`；`PolicyState.kt:7–18`；`HallRepository.kt:304–324`；`AppUpdater.kt:24–30,94–107`；`app.py:398–409`；`hall_backup.py:129–139,193–203` |
| NFR-06.04 | implemented · 高置信度，源码与有限当前树检查 | `HallApp.kt:612–662`；`diagnostics.py:9–23`；`app.py:303–322`；Gradle `45–50,65–75`；`hall_distribution.py:53–84`；`.gitignore:16–24,32–53` |

## 防护链与部署边界

生产 `Settings → Platform → signing_provider → RemoteSigner` 不装载私钥，明确拒绝旧 `NSA_SIGNING_KEY`。独立 signer 用哈希服务凭据限制用途，重新读取已提交权利/发行/候选事实，核对摘要、已知撤销，再签名；调用方核对 pin、签名、用途和完全一致的 payload。worker 验证未审核候选仅验证 Schema，不请求签名（`worker/main.py:99–102`）。App 更新的候选审核与发布还绑定不可变元数据摘要（`app.py:351–374,426–444`）。

`contracts.py:12–13` 合并的实际契约共有 **42 个管理操作**，全部声明 `adminBearer` 和显式角色表，经同一注册包装器进入 OIDC/角色检查；公开操作仅 bootstrap/refresh，其余 13 个玩家操作需安装凭据。已追踪记录、引用对象、原始材料和诊断下载范围。`blockRelease` 仅 oncall/admin；`unblockRelease` 仅 publisher/admin，publisher 单角色不能阻断。完整路由清单、逐条检索与引文见 JSON。

Android 固定 APK 公钥，按用途校验原始 payload 与摘要；索引、分块、完整归档、展开文件分别核对哈希。未知 payload 公钥不会建立信任。撤销通过带单调 epoch 的签名策略持久并集保存；待安装 App 更新重新验签。已安装旧发行的精确摘要例外符合技术章第 49 行，不作为新内容或更新的撤销豁免。新根通过审核过的新 App 信任配置推进，密钥另行托管、恢复后核对 pin。

`postgresql-boundary.sql:1–35` 是需要 DBA 审阅执行的权限/RLS **部署示例**：签名身份只能读必要事实、写受限策略缓存/序列并插入审计；业务身份不能改写签名策略缓存或推进序列。程序不自动应用该文件，也不保证真实角色非 owner/superuser/BYPASSRLS。该边界已在 ADR 0014:11、补全说明:58–69、操作手册:5–24 明确；真实 HTTPS、OS 权限、DB 角色、托管与恢复演练暂缓，不能列作缺少源码实现。

## NFR06-C01 — P1 候选，尚未独立确认

**高层控制不一致：独立审核结论与恢复发布状态缺少共同的不可变批准凭证。** `app.py:595–600` 对批准和拒绝都写 `reviewer_id`；普通 publish 在 `618` 要求 approved，但恢复发布 `619–625` 只对 blocked、有效权利、清单与相应证据检查。`signing/main.py:49–61` 对 release 检查当前发布状态和不同审核人，未读取一个单独的批准结论/摘要。

如果独立复核确认这些状态间可以形成未获批准的恢复发布，依赖 published 的目录/详情/授权及信任签名控制就可能将审核人身份存在误作批准事实。仅涉及已有适当权限、项目范围和其他前提的管理流程；不宣称匿名访问、publisher 单角色越权或已发生生产影响。不同审核人、权利有效期、已验证清单、正式渠道证据等防护仍存在。DB 被攻陷不作为前提，RLS 示例的已声明信任边界也不是本项缺陷。

规范依据：ADR 0014:11 要求 signer 独立解析已批准事实；技术章 `06-services-api.md:87–93`、`07-build-release-operations.md:60–64` 要求恢复发布仍有独立复核。建议防御修正：保存绑定精确发行/清单 revision 的批准结论、摘要及审核身份，并让发布、经复核的解除阻断与 signer 共同核对；拒绝或变更事实使旧批准失效。

**验证状态：只读控制追踪，未做动态验证；由独立代码与规范复核者另行反证。** 在收到只读约束前已写的 `docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr06-approval-bypass.py` 保留为 local-only、从未执行，其未经验证的角色假设不作为证据；没有据此声称签名或下载成功。

## 明确保留的未验收项

- 无外部请求、真实凭据、浏览器、USB、构建、虚拟化、应用变更、Git 写入或完整套件执行。
- 本轮未验证部署 TLS/OIDC、对象存储、signer OS 密钥 ACL、真实 PostgreSQL/RLS、生产轮换/恢复演练和设备 Keystore 行为。
- 仅检查当前受版本控制文件的敏感扩展名及 PEM 私钥头，均未返回匹配；不覆盖全部 Git 历史或不透明二进制内容。最终生产 APK/源工具发布物仍须既有的精确工件审查。
- 未全面审查 legacy 原生日志或运营方代理/身份/对象提供方日志。诊断路径已读白名单构造、完整预览、明确确认、附件摘要和服务端归属/Schema 检查。

本记录不提升交付账本、验收状态或完成百分比。
