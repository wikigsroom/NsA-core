# APP-05 — 离线大厅、启动与缓存边界

> 无网络时可打开大厅和我的游戏；已安装且允许离线的内容仍可启动。首次没有目录缓存时明确解释，不伪造在线列表。
> — `docs/product/data/requirements.json:165-203`；`docs/product/产品需求细则.md:89-102`

**源码结论：partial；置信度：高。** 冻结源码为 `98f2921d03681ce39f196d0c61ed43a18104cd3e`。四规则均已检查；一个 P3 缺口只影响搜索页缓存时间披露。本记录是源码对照，不是 AC-A04/CON-19 真机验收，不改变原 `not_accepted` 状态。

| 规则 | 原文 | 结论 |
| --- | --- | --- |
| APP-05.01 | 无缓存离线时显示联网说明和空本地库；有缓存显示更新时间，不填造在线条目。 | partial — APP-05-F1 |
| APP-05.02 | 已安装开放内容在无本地阻断且安装有效时可离线启动；目录刷新失败不能成为统一登录墙。 | implemented |
| APP-05.03 | 联网恢复只刷新目录和任务，不自动启动游戏或改变页面方向。 | implemented，按 S27 显式重试及禁止自动启动/旋转的含义 |
| APP-05.04 | 缓存失效和内容撤回是不同事实；已知阻断必须持久保存，不能被旧目录覆盖。 | implemented |

规范逐条位置：`requirements.json:170-183` / `产品需求细则.md:97-100`。适用页面为 `页面与交互验收规格.md:114-126`（S07）、`:394-406`（S27）、`:408-420`（S28）。ADR 0007 `:11-19` 明确首次可信策略准备、签名绑定、持久阻断及启动重验；ADR 0016 `:7` 保留未正式恢复的严重阻断，`:19-23` 补充本地恢复与真实运行方向边界。

---

## APP-05-F1 · P3 · code_gap

**搜索页离线复用目录时缺少缓存更新时间。** 成功搜索后断网，再提交相同查询：`HallRepository.kt:193-200` 仅在查询绑定变化时清除条目/时间；同查询失败在 `:230-231` 登记错误并保留已有 `catalog` 和 `catalogueUpdated`。`HallApp.kt:286-295` 的搜索分支继续绘制这些结果，只展示通用错误文案，没有缓存来源或更新时间。

玩家因而无法在当前搜索结果页判断旧数据的新鲜度，违反 APP-05.01 “有缓存显示更新时间”（`requirements.json:171`）。这不会制造新条目、删除安装或绕过运行阻断，优先级为 P3。

**已有保护及反证：** 发现页 `HallApp.kt:237/239` 和网络恢复页 `:411` 已显示时间；查询改变会清除不同绑定的旧条目；失败保留已返回结果符合搜索恢复行为。检索该文件 `catalogueUpdated|restoredCache|hasCache` 得六行，除 `:104-106` 的订阅外，全部展示使用仅位于 `:237/:239/:411`；外层没有搜索页共享的时间条。因此不是“全 App 缓存没有时间”。

**建议：** 搜索分支复用缓存状态/更新时间展示，在恢复缓存或同查询刷新失败且有缓存时显示原 `catalogueUpdated`，保留查询及结果。后续验证“成功搜索→断网→同查询重试”、匹配查询缓存的进程重建恢复、改变查询失败不混入旧查询条目。本轮没有运行 UI 或设备复现。

---

## 实际执行链与已有保护

**APP-05.01：** `HallViewModel.initialize`（`MainActivity.kt:45-56`）先完成本地恢复，才异步发起目录/策略请求。仓库 `HallRepository.kt:142-157` 依据端点和已提交查询恢复实际缓存及 `updated_at`；`CatalogueBinding.kt:13-18` 不把不同绑定的旧行/游标恢复到新查询。`refresh :180-231` 只提交真实服务条目，使用请求序列丢弃迟到响应；没有填造在线游戏。发现页缺缓存时明确说明联网获取并提供本地库路径（`HallApp.kt:235-247`），库由本地记录构成，任务与安装分开（`:249-275`）；S27 有缓存时间或无缓存说明及本地入口（`:408-414`）。不足仅为 F1。

**APP-05.02：** `HallApp.startGame :167-170` / 库主卡 `:262` / 详情开始 `:310` → `HallViewModel.launch :70-72` → `SessionController.beginLaunch :202-246` → 存档恢复 → `preflightUnderOperationLock` → 最终会话声明。`HallRepository.kt:428-445` 检查实际有效安装、签名清单及摘要、保留存档兼容性、模块、能力和空间；`:439` 在 `offline_permitted` 为真时容许策略请求失败；`:401-414` 仍要求已准备的可信策略并在策略锁/事务内重验有效阻断和目标安装。ADR 0007 `:15` 明确 READY 不等于首次离线准备凭据，此门槛不属于缺陷。

继续追读 `StorageReconciliation.kt:18-54`：READY 身份及签名索引绑定、逐文件大小、配置和注册表关键启动文件哈希均实际检查；失败在 `HallRepository.kt:448-452` 标记 `repair_required`。`Trust.kt:69-82` 的已安装例外保留原摘要及 Ed25519 校验，仅不因密钥后来撤销而单独作废旧安装；模块文件再由 `:116-129` 验证。`Api.kt:79-124` 的凭据流程属于网络 API 请求，异常可回到离线允许分支，未变成统一登录页或清除安装。

**APP-05.03：** S27 `HallApp.kt:412` → `model.refresh(query, genre)` → 仓库目录/兼容/策略读取，随后返回来源；没有运行会话命令。任务通过 `TransferScheduling.kt:51-71` 的平台调度及 `TransferRunner.kt:106-118` 的实际网络/活会话检查继续或等待。检索所有启动和方向调用，唯一游戏窗口启动在 `SessionController.kt:262`，由显式请求、有效会话、准备状态和 resumed Activity 约束；重连 `:112-115` 清除进入请求，`:266-277` 在未请求进入时留在大厅。唯一 `requestedOrientation` 赋值在 `GameActivity.kt:112`，来自认证的运行窗口接管；清单 `AndroidManifest.xml:13-18` 中大厅和初始游戏准备均为竖屏。

代码没有大厅网络状态观察器，因此本结论验证“联网恢复不能自动启动或旋转”的限制和 S27 的显式重试，不声称链路恢复立即自动刷新目录。平台调度何时继续任务仍需设备证明。

**APP-05.04：** 实际服务 `services/catalog/app.py:346-347` → `policy_snapshot`（`services/catalog/policy.py:26-63`）→ `effective_release_state`（`services/catalog/approvals.py:14-18`）会保留未正式恢复的阻断，并通过持久写栅栏/序列生成稳定签名策略。客户端 `Api.policyResponse :114-124` 将回应绑定实际请求端点及安装身份；`HallRepository.updatePolicies :375-396` 在策略锁和 Room 事务内验签、比较序列/摘要、合并每个发行决策及撤销密钥，并持久保存独立策略事实。

`PolicyState.kt:7-33` 拒绝同范围较低序列/同序列不同摘要，忽略逐发行更旧序列，遗漏条目不删除旧决策。`HallRepository.kt:285-300` 启动/更新时由这些持久事实重建阻断并投影到列表；`HallApp.kt:689-690` 独立读取有效阻断，最终启动仍读取数据库策略而不信目录标签（仓库 `:401-414`）。目录替换仅更新目录事实和元数据；常规缓存清理 `:455-507` 仅清运行缓存，不触及策略。`Database.kt:23-24/:73-79/:82-110` 提供持久事实、显式键操作及保留迁移，没有破坏性清库回退。

---

## 检索与验证范围

具体检索命令、匹配结果及证据结构见同名 JSON 的 `searched` / `paths_walked`。关键负向搜索：

- `registerDefaultNetworkCallback|registerNetworkCallback|NetworkCallback|CONNECTIVITY_ACTION`：Android 主代码/清单 0 命中；不把不存在的自动目录恢复观察器当成实现。
- `deleteFacts\("(policy|catalogue)|deleteFact\("policy|clearAllTables|fallbackToDestructiveMigration`：Android 主代码 0 命中；另读实际维护目标和所有事实删除调用，未发现普通清缓存删除策略。
- `controller\.launch|preflightUnderOperationLock|createSessionUnderOperationLock`：追到 `MainActivity.kt:72` 和 `SessionController.kt:210/213` 的真实调用；不凭函数名断言保护存在。
- `catalogueUpdated|restoredCache|hasCache`：六行匹配，搜索分支没有时间展示，是 F1 的直接证据。

已只读检查现有 `DevelopmentRoundTest.kt:26-36`（提交查询绑定恢复）与 `RecoveryBoundaryTest.kt:45-57/:69-73`（策略重放、较窄范围遗漏、同序列摘要）。它们没有覆盖 F1 的搜索页展示。此轮未运行测试、构建、服务、部署、浏览器、手机/ADB、模拟器或任何虚拟化环境；未访问凭据或游戏材料。复核 HEAD 与冻结提交一致，Android/服务/产品/工程规范没有已跟踪改动；本代理只写本目录的 `APP-05.json` 和 `APP-05.md`。

未决边界是实际 APK 的断网/恢复与 UI 展示、进程重建、Room 并发和平台任务交付；这些保持 open questions，不能由源码结论提升为真机验收。未检查其他需求的结论。
