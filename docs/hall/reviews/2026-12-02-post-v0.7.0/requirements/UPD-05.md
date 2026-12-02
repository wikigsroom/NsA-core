## UPD-05 — 官网 App 更新、系统确认与恢复

> 官网渠道提供签名一致、versionCode 递增的 App 更新；显示版本说明和大小，由系统完成安装确认，不承诺普通 App 可静默安装或无感降级 APK。
> — `docs/product/产品需求细则.md:L1101`

**Source revision:** `138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`（开始及结束读取均核对；应用源码未修改）。

**Verdict:** partial · confidence: high（静态实现层面；UPD-05.03 的跨尝试结果呈现存在缺口）。另有一项撤销后页面异常候选，须经独立反证收窄。不把源码符合结论等同于真机验收通过。

**What this demands of an implementation:** 官网元数据须有可信签名，精确绑定 APK 身份；下载和重用都核对文件、包名、证书、递增版本；交系统和用户决定安装；拒绝/失败不能破坏旧版或谎报当前更新成功；修复通过同证书、更高 code 的包进行。

**Current document reconciliation:** `docs/engineering/decisions/0014-health-admission-signing-and-operations.md:L17` 现在明确要求待安装更新保留信封，prepare/retry/install 重验当前已知撤销；旧裸元数据精确重取；首版固定证书，不要求未来合法换证书支持。`docs/hall/completion-round-2026-12-02.zh-CN.md:L24-L25,L38` 记载实现了 OPT-27/28、24 小时安装器租约、两份/256 MiB 普通旧 APK 缓存及活动引用例外。当前 `AppUpdater` 确有这些机制，不能沿用 post-v0.6.1 报告“只存裸 metadata / 完全没有回收”的历史结论。元数据无 expiry，临时 URL 的到期不表示 metadata 到期。`completion-round…:L5,L73,L79-L84` 明确保留历史源码/APK 身份与用户暂缓的真机/部署；这些不是缺少程序代码的证据。

---

## UPD-05.01 — 可信更新元数据

> 官网更新包通过可信更新元数据给出版本、大小、摘要、签名谱系与下载来源。
> — `docs/product/产品需求细则.md:L1107`

**Verdict:** implemented · confidence: high，限 ADR 0014 的首版固定证书规则。

**Where enforcement lives:**

- `docs/engineering/contracts/app-update.schema.json:L9-L49,L59-L71` 要求 application/version、APK object/bytes/hash、证书摘要、说明、发布时间；`domain.schema.json` 的 Artifact 被复用。下载来源是已签名 object_id 对应的鉴权短时 URL，不要求把可过期 URL 固定到信封中（ADR 0002:L5-L7）。
- `services/catalog/app.py:L329-L345` 只选 published、同 application/channel、更高 code、支持的 API/ABI；`L295-L297` 返回 app_update 信封；`L181-L187` 的下载来源必须是该精确目标的 verified artifact。路由由 `services/catalog/contracts.py:L12-L13` 合并契约，`app.py:L668-L690,L753-L756` 注册并鉴权；不是裸匿名文件入口。
- `app.py:L351-L375,L426-L445`：verified APK → immutable metadata 摘要候选 → 不同 reviewer → 发布时精确摘要复核和同 application/channel 单调 code。生产 `remote_signer.py:L46-L61` 校验返回身份/签名；`services/signing/main.py:L62-L69,L115-L129` 独立解析 committed published update 与不同审核人、摘要，拒绝被撤销的 signer。开发 Signer 分支不被当成生产隔离证据。
- `Trust.kt:L69-L82,L112-L113` 检查用途、固定算法、APK 内信任 key 的 purpose、当前 revokedKeys、原 payload 摘要/签名和严格 JSON。`AppUpdater.kt:L24-L30,L50-L59,L77,L94-L107,L141-L144` 在 prepare、retry、install 重新使用此检查；旧裸元数据精确重取并要求 payload 全等，不赋予安装过的 release 例外。

**Paths walked:** UpdatePage 检查（HallApp:L675）→ `/v1/app-update` → published 选择/签名 → 客户端验签并保留完整 envelope；prepare → 下载鉴权 exact version → object_id/hash 比对 → 下载后再验信封；retry → retainedEnvelope → 精确旧版重取/相等比较 → prepare；install → retainedEnvelope → 文件/包证书复查 → 最终 verify → OS。

**Searched:** `AppUpdater|app-update-attempt|app-update-result|app-update-lease` 遍历全部 Android main/test/androidTest；实际更新调用者为 UpdatePage 与 MainActivity.onResume。`revokedKeys|updatePolicies|policyLock` 追到初始化持久撤销恢复（HallRepository:L150）和网络策略合并（L304-L324）。`signingCertificateHistory` 在更新器/页面/主 Activity 无命中；ADR 0014:L17 明确将未来轮换排除首版，不能据此判失败。

**How the verdict was reached:** 原始签名与已知撤销在新下载和缓存复用均被检查。没有证明任意 APK 安装或元数据到期绕过。预览的错误处理另见 F01；它不取消核心验签的实现结论。

**Open questions:** 最后 verify 与系统 handoff 之间存在可挂起的数据库写入，未与 policyLock 原子串行。保留为条件加强问题；不能从现有文字推导系统确认期间持续撤销的原子承诺，也未演示授权绕过。

---

## UPD-05.02 — 下载后独立检查并交系统

> 下载后校验 APK 包名、签名和递增 versionCode，交系统安装确认。
> — `docs/product/产品需求细则.md:L1108`

**Verdict:** implemented · confidence: high。

**Where enforcement lives:** `AppUpdater.kt:L51-L83` 限应用身份/更高 code/min_api，最多 2 GiB，检测 cache 大小和 SHA；网络精确 object/hash，按声明字节数有界写入、fsync、完整 SHA 后 rename；PackageManager 读取当前和下载 APK，均须命中 approved 当前 signer，包名/目标 code 精确相等。`L91-L107` 在 handoff 前重新核对规范路径、文件 SHA、包名/code/当前和下一证书、信封；`L108-L120` 通过实际 canRequestPackageInstalls 判断去来源权限设置或带临时读权限的 ACTION_VIEW，异常记 not_installed 后交上层报告。

`AndroidManifest.xml:L8,L25-L27` 有请求来源安装权限和不可导出的 FileProvider；`res/xml/file_paths.xml:L1` 限定 updates 根。无静默 PackageInstaller commit、卸载旧 App、降级开关调用。

**Paths walked:** 缓存命中与重新下载；大小/哈希失败；非 APK/不匹配包名、证书、code；有/无系统来源安装权限；Intent 启动失败。prepare 与 install 使用 companion filesLock，防 GC 或另一更新准备在文件校验/handoff 中替换输入。`HallViewModel.perform:L57` 串行页面动作，`launch:L69-L71` 防同 ViewModel 在准备期间启动游戏；`operationLock + requireIdle`（AppUpdater:L84-L87,L104-L107；HallRepository:L326-L327）防游戏仍在写档时进入备份/交接。

**Searched:** `install -d|PackageInstaller|ACTION_UNINSTALL_PACKAGE|ACTION_DELETE|uninstall` 在更新器、更新页和主 Activity 无命中；正向入口为 ACTION_MANAGE_UNKNOWN_APP_SOURCES 与 ACTION_VIEW。全部 AppUpdater.prepare/install/retry 的生产调用者已读。

**How the verdict was reached:** 安装入口得到的是经过系统包解析、当前签名比较及文件完整校验的目标包；最终确认属于 OS。没有把“能弹安装器”当成安装成功。

**Open questions:** 真机的来源权限拒绝/取消、不同系统安装器/受管设备限制、进程杀死后 URI 读入时机未执行；按用户指示暂缓，不能归类为缺失实现。

---

## UPD-05.03 — 失败保留旧版、结果不误报

> 用户拒绝、安装失败或系统限制时保留旧 App 可用，不伪称更新已完成。
> — `docs/product/产品需求细则.md:L1109`

**Verdict:** partial · confidence: high（F02 为确定的结果作用域缺口；F01 为静态异常链候选）。

**Where enforcement lives:** `AppUpdater.kt:L32-L43,L84-L88,L104-L107` 在 idle/operationLock 内恢复存档交换并为有效安装游戏的存档建更新前备份。`SaveManager.kt:L27-L39,L44-L108` 先恢复、限制/核对真实文件，生成带来源 release/兼容组/清单的 ZIP、落盘同步、同卷 rename 到本地备份；不覆盖 current save。没有删除/卸载旧 App 的实现。

`AppUpdater.kt:L124-L139` 对账实际 PackageManager 安装 code 与证书：只有 >= target 且 approved cert 才记 installed；权限成功仅 ready，拒绝为 permission_denied；安装器返回但没装为 not_installed。`MainActivity.kt:L109-L116` 每次 onResume（含冷启动）保存这一实际结果；`HallApp.kt:L667-L678` 显示结果和继续安装入口。保存结果本意正确，但它不带 target/attempt 身份且新尝试不清除，见 F02。

**Paths walked:** permission_requested → ready / permission_denied；installer_opened → installed / not_installed；Intent 异常 → not_installed；未完成下载 → retry；已安装历史 attempt → 下次更高版本 prepare → 保留旧 result（缺口）。另追读策略异步到达 → revokedKeys 改变 → 保留 preview envelope → 重新 composition 的未捕获验证异常（F01）。

**Searched:** `app-update-result` 在 production 只有 MainActivity:L115 的写入和 HallApp:L668 的订阅；未找到清除、绑定 target/version 或新 attempt 时替换。`try|runCatching|catch` 在 HallApp 的检查没有 UpdatePage composition 异常边界；`ScrollPage:L427` 与 `Group:L447` 直接执行 composable content。perform:L57 的 catch 只包 action，不包 setContent/UpdatePage。

**How the verdict was reached:** 失败不卸载旧版、系统事实对账与备份均存在，所以不是 absent/contradicted；当前结果展示会跨尝试复用不再适用的成功结论，不能判全路径 implemented。

**Open questions:** F01 的实际设备 Compose 重绘/异常表现未执行；独立反证仍需检查可达时序和强跳过行为。F02 不要求拿到特定 APK 工件才能证明持久状态不带身份；用户可见情形尚未在手机重演。

---

## UPD-05.04 — 用更高 code 修复

> App 恢复方案使用签名一致更高 versionCode 修复版，不执行静默 APK 降级。
> — `docs/product/产品需求细则.md:L1110`

**Verdict:** implemented · confidence: high，限程序提供的更新恢复入口。

**Where enforcement lives:** service 发布（app.py:L435-L439）和选择（L341-L345）均要求递增；client verify（AppUpdater:L24-L25）、APK code 精确匹配（L82-L83,L98-L107）与当前/下一 signer 相同。重试没有独立放宽版本/签名的分支。工程基线 `07-build-release-operations.md:L70-L76` 明确 App 系统防降级不同于内容 rollback；`HallRepository.rollback` 处理的是内容 release 指针，不是 APK。

**Paths walked:** 新修复版发布 → 检查更新 → prepare/install；旧/同 code 元数据 → 客户端拒绝；服务发布旧 code → Conflict；pending 旧版本在更高 APK 已安装后 → reconcile 实际 code，或 verify 拒绝不适用的 target。没有静默/强制降级后门。

**Searched:** 与 .02 相同的 downgrade/uninstall/API 搜索；`version_code|VERSION_CODE|longVersionCode` 追到服务和所有三条客户端入口。未找到“恢复”绕过 verify 的第二个 App APK 安装器。

**How the verdict was reached:** 恢复实际使用相同校验的前向包；并未承诺任意历史 APK 降级或尚未决定的证书轮换。

**Open questions:** 从所有受支持真实旧 APK 升级、Room/设置/存档保留以及最终签名修复工件的真机验收暂缓，源码核对不能替代它们。

---

## Findings for independent refutation

### UPD05-F01 · P2 — 已知撤销后的预览验签可越过页面错误边界

**Trigger:** S22 已从可信响应把 envelope 放入 `remember`（HallApp:L666,L675）。启动时未等待的策略刷新（MainActivity:L54），或用户此前发起、尚在后台完成的目录刷新（HallRepository:L166-L212），随后接受撤销该 App-update key 的有效策略（L304-L324）。该 envelope 没有被清除。下一次 UpdatePage 实际重绘（例如并发准备/系统返回改变本页观察的 attempt/result，L667-L668）进入 L678。

**Consequence:** `Trust.kt:L74` 的 require 抛 IllegalArgumentException；它在 composable 绘制中，既不在 L675/L678 点击 action 的 perform try/catch 内，也不在 MainActivity:L107 setContent、HallApp:L339 路由、ScrollPage:L427 或 Group:L447 的错误处理内。源码存在未处理 UI 异常路径，无法在 S22 正常呈现 failed/recheck。它会拒绝授权，**没有证明失效 APK 可安装、旧 APK 被卸载或永久损坏**。

**Spec basis:** S22 的失败状态和拒绝后的恢复（页面规格:L330-L334）；ADR 0014:L17 的已知撤销生命周期；UPD-05.03 的旧版可用要求为相关恢复约束。纯 .01 的信任检查仍满足，不把这个候选报告成签名绕过。

**Classification / validation:** source exception-flow defect candidate，P2，confidence medium；本轮只读追踪，未运行手机/Compose 复现，尚待独立代码及规范反证。已有 PendingEnvelopeTest:L22-L28 只覆盖 verifier 的撤销拒绝，不覆盖页面对异常的处理，也未在本轮重新运行。

**Possible refutation:** 若独立复核能证明保留 preview 的同一 composition 在 revokedKeys 改变后绝无可达重绘，或存在本报告未找到的有效 composition exception boundary，则撤回/收窄。强跳过可能延后重绘，不能单独证明 L678 一旦被调用不会抛错。

### UPD05-F02 · P2 — 上一次安装成功提示跨更新尝试残留

**Trigger:** 更新 A 真实成功，onResume 对账写 `app-update-result = 应用更新已由系统安装`（AppUpdater:L130-L139 → MainActivity:L115）。未来检查到更高版本 B 后，prepare 仅覆盖 app-update-attempt（L58-L59），不清/换 result。B 下载失败、备份失败、ready 或启动系统 Intent 失败（L119）期间均可停留在 App 内；这些路径不会产生新的 onResume 结果覆盖。尤其 B stage=downloading/ready/not_installed 时，S22 的旧 Notice 与 B 的待安装块同时存在（HallApp:L667-L678）。

**Consequence:** 当前尝试尚未安装或失败时，页面仍无版本/时间限定地声称“应用更新已由系统安装”。底层 B stage 和 PackageManager 没有被伪改，但 UI 没有将上次成功与本次未完成区分，违背 .03“不伪称更新已完成”。不声称数据丢失或 OS 校验失效。

**Spec basis:** UPD-05.03:L1109；页面规格 S22:L330,L333；工程基线:L72。当前 completion 文档:L38 声称“显示系统返回状态”，未授权将任意历史成功当作当前结果。

**Classification / validation:** implementation status-scoping defect，P2，confidence high for persisted-source transition / medium for user-facing severity；静态穷尽 `app-update-result` 读写确认，未设备复现，待独立反证。修复方向应绑定 attempt/target，或在新 prepare 前清除/明确历史身份，而不是改用点击状态判断成功。

**Possible refutation:** 旧 Notice 确实源自真实历史安装，因此可争议为历史 UX 而非虚假 OS 事实。若结果有当前代码之外的明确版本/历史标签，或新尝试总能清除该 fact，则撤回。当前页面只显示裸文本，且源搜索未发现清除路径。

---

## Conditional observations, not demonstrated UPD-05 failures

- AppUpdater 的 GC 已实现：filesLock 下活动 SHA/24h 文件租约保护，普通旧 APK 两份/256 MiB，非活动 partial 24h 后删除，删除失败不报已释放（L146-L164）。受保护 lease 与年轻 partial 不进入硬字节限制；多次不同目标的 24h lease 可以同时存在。完成说明 L38 的额外“一个最大 2 GiB”不宜被解释为整个 updates 根硬上限。未演示磁盘耗尽、当前 App 丢失或可强制安全删除安装器文件；保留为容量说明/策略问题，不恢复历史“没有 GC”缺陷。
- 最终手交前 verify 后还有 suspend DAO writes（L107-L116），而策略写入只拿独立 policyLock。是否要求把授权判定与 handoff 原子化需明确；本轮不报告窄竞争为 APK 绕过。
- `prepare` 重新创建 attempt，重试不继承 save_revisions，可能重复建同一存档备份（L58 与 L32-L43）。当前旧档保护有效；是否优化重复备份属于容量策略，不是已证明 .03 失败。

## Not checked / unverified

- 未调用 USB、Docker、WSL、VM、模拟器、浏览器；没有应用编辑、commit、部署、生产读写或外部消息。
- 未运行新的测试或探针。阅读服务两项 update 测试（test_completion_round:L130-L146；test_security_distribution_round:L118-L144）和 PendingEnvelopeTest 全文，用于判断已有覆盖；不把历史通过数归到本次源码身份。
- 未执行实际 OS 安装、拒绝/取消/设备管控、旧版升级、进程杀死/24h URI 生命周期、真实证书和签名谱系、存档恢复。用户明确暂缓，不列为缺程序。
- 不审核其他 89 项需求、整个签名隔离/运营授权体系或生产数据库部署。服务只沿 update 身份、候选审核、签名及精确下载路径读取。
- 两项 finding 尚未经过独立反证；本分析不代表已经确认最终报告应保留的严重性或真机验收失败。
