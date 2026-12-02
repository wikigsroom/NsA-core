# 四项候选的独立代码反证

Source revision：`138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`（任务指定；未调用 Git）。Reviewer role：`independent_code`。只读源码/合同/既有测试及指定 Kotlin 桩结果；没有运行测试、探针或管理请求。机器可读证据与限制见同目录 `A-code.json`。

| 候选 | 决定 | 置信度 | 保留范围 |
| --- | --- | --- | --- |
| NFR06-C01 | retain | high | 有身份、角色和项目范围前提的批准状态不一致；静态确定，未执行绕过 |
| F-UPD-03-01 | retain | high | 合格候选持续存在时，连续回退在最近两次安装间循环 |
| UPD05-F01 | narrow | medium | 接受有效撤销且本页观察状态后续变化时的条件性 composition 异常 |
| UPD05-F02 | narrow | high | 真实历史成功结果缺乏尝试/版本范围；建议 P3 呈现问题 |

## NFR06-C01

**最强反证成立，但没有消除缺口。** 正式 HTTP 的 `block` 合同只允许 oncall/admin，`unblock` 允许 publisher/admin（`openapi.json:2066–2069,2133–2136`）；`app.py:679–690` 确实执行合同角色检查。不能从 `auth.py` 的旧 action 集合单独推导 publisher 能 block。管理身份/OIDC、对象/项目范围、当前 revision、幂等和事务审计均继续生效（`auth.py:71–85`；`record_access.py:20–39`；`app.py:702–734`）。

**控制谓词仍不一致。** `app.py:589–600` 对 approve/reject 都写 `reviewer_id`，区别只存在于当前 state；作者分离不等于批准结论。`611–625` 的 publish 要 approved、restore 要 blocked，block 没有前态限制，restore 没有新独立批准/新证据检查。`db.py:98–108` 只执行 CAS 与传入 state，服务源码未加载 release 状态机作为变更守卫。worker 已在审核前提交 verified manifest（`worker/main.py:149–155`），reject 不删除它。

独立 signer 的 `approved_payload` 只要求 published/unlisted、不同 reviewer、当前有效且独立批准的 rights 和 verified manifest（`signing/main.py:47–61`）。后续用途凭据、未撤销 key 与精确 digest 检查都真实存在（`115–129`），但同一 manifest 的 digest 不能区分其审核是批准还是拒绝。目录实际 SQL 以及 manifest/new grant 入口继续信任发布状态，另有地区、渠道、能力、对象和兼容检查（`catalogue_query.py:24–39`；`app.py:260–279`）。

因此保留**有权管理流程未维持明确独立批准不变量**这一源码缺口。必要条件是有范围的 oncall/admin 阻断、有范围的 publisher/admin 恢复、不同审核人记录、已批准有效 rights、verified manifest，以及 official 所需的合格 evidence。不能省略任一守卫来声称任意签名/下载。本次未执行状态变更、签名或分发；部署额外约束与实际影响仍未验证。旧审批探针没有读取、运行或复制到报告。

## F-UPD-03-01

**保留方向问题，排除坏包与存档结论。** `ContentHealth.kt:69–86` 的健康条件、存档组、完整资源/策略/slot/设备验证是真实反证：不合格版本会被跳过，取消正常传播。`HallRepository.kt:424–436` 还要求 idle、无传输/安装/待存档，验证后恢复并备份当前存档，最后事务切换 active；失败可在切换前终止。

但 DAO 和 selector 都只按 installed 倒序排除 active，没有 active 的时间上界（`Database.kt:58–63`）。切换不更新安装时间或撤销健康事实，也没有历史游标。生产管理页只有自动回退按钮，没有 release 参数或版本选择器（`HallApp.kt:279–285`）；安装激活同样保留已有安装记录的时间（`Installation.kt:200–207`）。因此在 A<B<C 三版都持续合格且当前 C 时，候选依次为 B、C，A 不会被此按钮选中。C 若失效被跳过，A 就可能可达，不能说永久不可恢复。

实际读取了 `probes/upd03/Probe.kt:14–36`、全部相关 stubs 与 `result.json:9–19`。探针直接调用 `rollbackCandidate` 并手改内存 active map，**没有执行生产 `HallRepository.rollback`、SaveManager 或 Room 事务**；验证函数仅依据 stub 的 invalid 集拒绝（`DataStubs.kt:16–49`），Room transaction 也是直接执行 block。结果中的 B/C 循环、无效 B→A 与源码一致，但不证明真实签名、策略、存档兼容、耐断电或 UI。其 collection 结果也不是存档丢失证据：真实清理另保护 active、save-index、备份来源并须明确操作（`ContentHealth.kt:89–121`）。本轮未重跑。

## UPD05-F01

**收窄触发前提。** `Trust.revokedKeys` 是普通 volatile Set（`Trust.kt:85–113`），单独更新它不产生 Compose invalidation。当前 Kotlin/Compose 为 2.2.21（`android/build.gradle.kts:1–6`）；不能假定父页面因 loading/notice 变化就必然重新执行被强跳过的 UpdatePage/content。离开页面、Activity 重建或进程死亡还会丢弃普通 remember 的预览。

不过本页有独立可达的状态依赖：`HallApp.kt:665–678` 将 attempt/result 收集为 State，并在 `ScrollPage` 的 composition content 内实际读取。系统返回时 `reconcile` 可将 permission_requested/installer_opened 改为 ready/permission_denied/not_installed（`AppUpdater.kt:124–139`），`MainActivity.kt:109–116` 还写 result。这些实际变化直接使读取它们的 content scope 失效，强跳过不能消除该 State 依赖。若同一 composition 仍保留 update，便再次调用 `678` 的验签。

一个受源码支持、未执行的时序是：预览和 handoff 时 key 尚有效；启动/此前目录刷新发起的独立 ViewModel 策略任务在外部来源权限页或安装器期间完成；有效新策略撤销预览 key；用户拒绝/取消回到仍存活的 Activity，对账使本页状态变化。策略刷新独立于 `perform` 的 actionLock（`MainActivity.kt:52–57`；`HallRepository.kt:166–214,304–324`），没有清理 remember preview。

**还有信任配置反证。** 当前 debug 信任资产只有 `local-release-v1` 一个 key，服务禁止撤销 active key（`app.py:398–405`）。所以不能说现有 debug/正常管理流程已经满足上述时序；正常轮换还需要 APK 已信任替换 policy signer 并接受其有效、单调策略。release 资产来自外部 releaseInputs（`app/build.gradle.kts:45–50`），其实际 key 集合未检查，既不能假定存在，也不能据 debug 排除未来合法轮换。

条件成立时，`Trust.kt:69–82` 会失败关闭并抛异常；该次 verify 在 composition，超出 `perform` 只包 action 的 catch。route、ScrollPage、Group 和 setContent 没有将其转成正常 failed/recheck 的产品错误边界（`HallApp.kt:339,427,447`；`MainActivity.kt:95–107`）。保留这一**条件性源码异常/恢复缺口**，不标成已复现崩溃。`PendingEnvelopeTest.kt:22–28` 只验证撤销拒绝，不验证 Compose；未运行。也不声称撤销 APK 可安装、旧 App 被卸载或永久失效。

## UPD05-F02

**收窄为结果范围问题。** A 的旧成功文字本身来自实际已安装 code/cert 对账（`AppUpdater.kt:124–139`），因此不是伪造 A 的历史 OS 事实。底层 B attempt、当前版本与待安装块也提供了反向上下文。没有证据表明 B 被设为 installed，更没有安装/签名绕过。

但 `MainActivity.kt:109–116` 的唯一 writer 持久保存裸文字，无 target/attempt/version/time；新 `prepare` 仅替换 attempt，随后空间/下载/备份都可能失败（`AppUpdater.kt:50–88`）。Intent 异常只写 not_installed 并抛给 action 提示（`104–120`），不改旧 result。尤其 B 处于 downloading/ready/not_installed 时，未安装的 `reconcile` 在 `131` 可直接返回 null，**后续 onResume 也不必覆盖旧文字**。源码未发现对应删除；通配事实删除仅针对 usage-%。

`HallApp.kt:667–678` 无条件显示旧 Notice，另显示 B 的待安装信息而未标历史。因此保留“B 未完成/准备失败时仍显示 A 的无身份成功文字”；建议按 **P3 历史标示/结果作用域缺陷**处理，P2 用户影响待证明。真机具体可见时长、弹窗与生命周期时序未验证。

## 检索与未做事项

- 沿四项所需的完整生产分支读取调用者/被调函数，检索 state-machines/trigger、全部 Android activeRelease/rollback、AppUpdater 调用、事实读写/删除、异常边界与强跳过配置；详细范围见 JSON 的 `searched`。
- 遵守祖先和仓库 AGENTS/CLAUDE。没有产品修改、Git 操作、构建、测试重跑、管理/签名请求、网络、浏览器、USB、Docker、WSL、VM 或模拟器；没有读其他反证者结论。
- 只新增这两份报告；不将历史测试、桩运行或未核对身份的既有编译文件称为当前工件验收。真实部署、OS 安装、信任轮换、存档和设备验收继续未验证。
