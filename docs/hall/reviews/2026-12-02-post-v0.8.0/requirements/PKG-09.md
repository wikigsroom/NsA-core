> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## PKG-09 — 本地安装快验与按需修复

> 安装完成写入可核对的本地记录。启动时做关键文件和元数据快速检查，完整校验提供按需修复入口；文件缺失或损坏显示“需要修复”，不保留可启动的假状态。
> — docs/product/产品需求细则.md:692；data/requirements.json:1626–1645

**Verdict:** partial · confidence: high。源码 e0de62874c0b531a95901fbffb4ae9bc220d6264；静态审阅，未执行测试/探针。

**What this demands of an implementation:** 可核对真实安装身份；新启动检查关键文件和依赖；已知损坏持久进入修复状态；提供诚实的完整包修复计划。

---

**Where enforcement lives:**

- Database.kt:9–20、HallRepository.kt:92、Installation.kt:185–215 绑定 manifest/state、目录、READY 和事务 activeRelease。三字段 READY 已由 ADR0015:19、contracts/README.md:84 明确映射。
- StorageReconciliation.kt:18–46 校验 READY/索引及文件长度，full=true 才哈希内容；IndexStore.kt:118–192 校验索引摘要。HallRepository.kt:404–421 重验签名、模块/库和依赖。
- 冷对账、S31 会写 repair_required，新启动只抛错（StorageReconciliation.kt:52–55；Installation.kt:321–333；HallRepository.kt:409）。S31 的自有循环确实完整哈希索引文件。

**Paths walked:**

1. TransferRunner → install/finish → InstallCommit → valid(full=true) → activate；未验证不激活，错误传播，唯一旧副本/日志受保护（Installation.kt:106–124,266–316；InstallCommit.kt:27–58）。
2. startGame → ViewModel → beginLaunch → preflight → createSession → 后台库核验/Activity 认证/bootstrap ABI → 原版 rules/levels 解析。
3. S31 → 动作锁/操作锁/requireIdle → repair 哈希 → 状态；不删存档。重下 → gameId 详情 → 最新版 → 完整字节确认 → enqueue → 下载/安装；详见 JSON。

---

**Searched:**

- installationProblem / hall main：启动默认快验；安装 valid 显式 full=true；S31 自有哈希循环。
- role、entry.role、sha256Checked / hall main：role 只解析/存储/序列化，未用于关键快验；内容哈希在安装、repair、full 分支。
- repair_required、preflightUnderOperationLock / hall main：冷对账/手动校验有降级；启动 require/finish 无安装写入。
- 重新下载资源、enqueue、getGameDetail / UI、repository、service：重下只携 gameId，release 来自最新可见详情。
- installationProblem、repair、preflight / test/androidTest：TransferPersistenceTest:193–243 覆盖完整候选等长损坏/额外文件；未找到直接新启动等长配置或 S31 旧版重下用例。未运行。

**How the verdict was reached:**

| 规则（原文） | 结论 |
| --- | --- |
| PKG-09.01 有效安装记录绑定目录、清单摘要、READY、运行模块和激活版本，不仅保存一个 installed 布尔值。 | implemented / high |
| PKG-09.02 每次启动快验元数据、关键可执行/配置文件及依赖；完整大文件校验由按需修复执行。 | partial / high，F1 |
| PKG-09.03 关键内容缺失或损坏标为 repair_required，普通开始不可执行。 | partial / high，F1/F2 |
| PKG-09.04 首版修复可重新获取完整包，明确实际下载量；未实现逐文件补丁时不伪称增量修复。 | partial / medium，F3 条件风险；完整包和大小展示存在 |

三个候选的完整引用、触发与反证见 JSON：

- **F1 / code_gap：** rules.tsv 的 10→90 等长规则变更通过快验并被原版接受（StorageReconciliation:28–34；2048/game.c:232–253）。建议声明并哈希关键启动文件；库、初装和 S31 的哈希仍有效。
- **F2 / code_gap：** 初始化后文件消失，启动被挡住但安装仍 ready、页面仍“继续游戏”（SessionController:335–348；HallApp:239）。建议完整性失败持久降级；冷对账/S31 已有补救。
- **F3 / conditional_risk：** A 损坏、目录推进 B 后重下选 B；若 B 不兼容，入口无法重取仍可授权的 A。建议绑定修复版本并明确区分更新；现有授权、兼容及旧数据保护不应削弱。

**Open questions / limits:**

仅两款原创 MIT 2048/Fifteen；未读取私有游戏/存档，未用网络、浏览器、设备、虚拟化、签名或新探针。F1/F2 是源码分支，F3 需两版本/持续授权场景后续确认；服务鉴权全链及存档交换内部未递归审计。未证明手机画面、时延、断电耐久、FPS/内存/ANR/音频或部署结果。

已计入 OPT-05/06、20/21、33/35、46/50/55 的修复。TransferPersistence 有效候选夹具已补；SaveRecoveryTest:93–125 旧夹具缺当前索引字段，不作为有效正控。测试源码不代表执行；用户暂缓的手机/部署门槛不是新增代码缺陷。
