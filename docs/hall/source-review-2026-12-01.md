# Scoped correction review · 2026-12-01 / 定向修正复核

[Current batch / 当前批次](development-round-2026-12-01.zh-CN.md) · [Executed host record / 电脑执行记录](verification/development-2026-12-01.json) · [Delivery ledger / 交付账本](delivery-ledger.md)

This is a bounded source review of confirmed findings and their corrections. Independent readers used immutable Git blobs, followed callers/callees and attempted to refute the proposed failure paths. They did not run tests or inspect the phone. The primary implementation process separately executed the host checks in the machine record. This is not an audit or acceptance of all 90 requirements / 360 rules.

这是对已确认问题的限定复核：独立阅读固定提交及完整相关调用链，反证后才保留问题；复核人员不运行测试、不操作手机。实际电脑执行结果单独记录。下表不等于 90 项需求与 360 条细则已经全面验收。

| Requirement | Confirmed boundary / 确认边界 | Final source / 最终修正 | Evidence limit / 证据边界 |
|---|---|---|---|
| APP-08 | A submitted Q2 waited behind a long Q1/business operation / 新搜索排在长业务之后 | `093d3da`: independent catalogue revision/commit path / 独立提交与结果代次 | Binding restoration JVM cases; actual process/UI timing remains physical acceptance |
| APP-08 | Automatic first-page refresh erased restored multipage/scroll basis / 自动刷新抹掉多页缓存 | `093d3da`: keep restored results until explicit refresh / 恢复后等待明确刷新 | Source caller path checked; screen recreation still deferred |
| APP-08 | Stale enter-game request could reopen the old game on reconnect / 旧进入标志导致重连自动开窗 | `093d3da`: clear request on success and every reconnect / 成功与重连均清除 | Independent source path, no new phone observation |
| APP-08 | Canceling a read-only reconnect could end the game; a late old click could cross PREPARED / 只读取消与迟到点击误结束 | `0f783fe`: stop only binding; freeze displayed epoch/mode and reject stale/completed cancellation / 停止连接并校验原显示身份 | Final independent review closed the reported timing path; physical Binder scenarios deferred |
| DL-10 | Migrated/unsubmitted orphan A concealed when legitimate B arrived first / B 先交付掩盖 A 孤儿任务 | `0f783fe`: exact task/generation delivery map; cold reconciliation for remaining rows / 逐任务代号交付证明 | New real-Room case compiled, not executed on phone |
| DL-10 | Waiting Wi-Fi task blocked a cellular-approved sibling / Wi-Fi 等待阻塞已授权移动任务 | `093d3da`: eligibility includes network/consent/lease/backoff/space / 判断真实执行条件 | JVM blocker combinations passed; OS ordering still needs API 34+ phone |
| DL-10 | API 31–33 user-stop could resume from a later background worker / 用户停止后后台继续 | `093d3da`: consume main-process exit identities before all execution; durable pause / 执行前处理退出身份并持久暂停 | All scheduler/maintenance entry paths checked; Task Manager/OEM behavior untested |
| DL-10 | Old FGS rejection could adopt a newer generation or poison its appended worker / 旧启动拒绝影响新继续 | `093d3da`: original generation snapshot and non-poisoning completion / 固定快照并保留后续任务 | Guard paths independently checked; actual foreground eligibility deferred |
| RUN-09 | Window focus could be lost during native reset / 重置丢失真实窗口焦点 | `093d3da`: persistent focus cache and synchronized final replay / 缓存真实焦点并同步回放 | Native compilation, source ordering; actual focus callbacks not simulated |
| RUN-09 | Old held-key repeats could move 2048 after reset / 旧按住键重复触发移动 | `093d3da`: physical down-time/repeat boundary / 物理按下时间边界 | Actual shared C helper executed in Windows DLL; device event delivery deferred |
| RUN-09 | Old/fallback external Pad latch could survive callback-before-poll reset / 旧外接分支锁存跨回调重置 | `093d3da`: persistent seen epoch / 持久代次清除本地锁存 | Conditional fallback only; excludes OriginalPad and public 2048; no claimed phone reproduction |
| NFR-06 | Foreign build association could launder raw-artifact scope / 挂接外部构建绕过产物范围 | `093d3da`: check target and transitive references before association / 关联前核对全部引用 | Real HTTP denial and no-created-association regressions passed |
| NFR-06 | Foreign support ticket PATCH and role-alias action mismatch / 越范围工单修改及别名权限不一致 | `093d3da`: record scope and canonical action roles / 项目范围与规范角色 | Real HTTP / contract/action regressions passed |
| NFR-06 | Expired encrypted receipts retained an extra day or starved behind work / 回执多留一天或清理饥饿 | `093d3da`: own expiry and independent periodic maintenance / 独立周期按到期清理 | Host expiry cases passed; not instant physical erasure |
| NFR-06 | Cleanup could delete a concurrently updated or recreated valid receipt / 清理误删更新或同键重建回执 | `aad4529`: same DELETE matches old revision and exact old payload / 同语句匹配原代号与内容 | Real second-SQLite-transaction update and recreate cases passed; final independent refutation closed both reported paths |
| UPD-05 | Selected-version/monotonic/installer-return corrections / 选定版本、递增发布与系统安装返回 | First batch `9aa99ff`; no further confirmed defect in the bounded independent recheck / 未发现新增确认缺口 | HTTP/JVM/source checks; actual installer/certificate rotation remains device acceptance |

The original first-run failures remain in local evidence and in the host record: backend protocol/handle/test defects, Kotlin compilation, manifest lint and extension-reference validation. Successful later checks do not erase them. The first cloud run failed before compilation; later cloud status is recorded separately rather than inferred from these local results.

原始失败、跳过与历史包身份继续保留。正式签名、公网服务、G0、双游戏最终包切换、后台/锁屏/声音、代表性性能、30 分钟持续游玩以及新包素材，仍按用户安排等待真机和部署条件。

Clean-runner Android workflows subsequently passed at `0478775` and `3837938`, including actual candidate APK read-back and CI artifact upload. The first failed run remains recorded. The root companion suite also passed at `5a9e7f0`: 135 total, 39 platform compiler skips. Its first reporting wrapper failed after the suite passed; the clean standard rerun and separate result record preserve that distinction.
