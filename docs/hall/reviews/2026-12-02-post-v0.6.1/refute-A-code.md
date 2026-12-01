# A 组独立代码反证

源码：`5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`，已核对 HEAD。作者 `/root/refute_a_code` 未创作四项原发现。本次只读真实调用链，不运行测试、构建、手机、浏览器或虚拟化，不改程序。完整已读范围和搜索见 [JSON](refute-A-code.json)。

| 候选 | 反证裁决 | 保留范围 |
|---|---|---|
| PKG06-O01 · 健康晋级/回退 | uphold | 新安装记录没有 `healthy=true` 生产写入，不能满足现有回退谓词；不扩张到所有历史数据库 |
| PKG06-O02 · `.previous` 恢复发现 | narrow | 窗口成立，包括普通恢复异常返回 false 的已验证阶段；保留为恢复发现与清理优化，不宣称丢档/半包激活 |
| PKG06-O03 · 恢复测试正例 | narrow，修正最早失败点 | 三处必需字段缺失；首先是索引文件项缺 `role`，而非清单缺 `release_id` |
| RUN08-F01 · BotW 驱动回退 | uphold | 仅内部 BotW 自定义驱动失败路径；系统后续能否继续尚未测，公开双原创不经过该后端 |

## 健康状态：有遗留 true 的数据库不受“永远 false”泛化结论约束

`Database.kt:20` 新记录默认 false；`Installation.activate:187–195` 新建默认记录或保留旧值。修复和对账只保留或降级；`SessionController:248–265/295–326` 的实际交互、保存和退出没有健康晋级。`HallApp:281` 确实提供回退入口，`HallRepository:395` 必须选中 healthy 的旧 ready 版本。

最强反证是已有 true 可以被保留：迁移不重建 installs，测试还明确插入遗留 `healthy=1`。因此结论限于当前生产链新装的版本。旧 release 一直保留且用户能显式删除全部资源；空间管理仍是生命周期优化，不能反向说保留策略破坏了唯一旧副本。

## 日志旋转：生产 wrapper 会把普通异常转为 false

`InstallCommit.recover:29` 只对 CREATED/EXTRACTED直接返回 false，其他恢复失败通常抛异常。**但实际调用者 `Installation.finish:104–109` 捕获普通异常、写警告并返回 false**。所以 `install:123–128` 的旋转也可能发生在 VERIFIED/DIRECTORY_PUBLISHED 的重试失败后，不能把窗口仅缩到草稿阶段。取消异常继续向外抛；DB_ACTIVATED/CLEANED 的内存阶段在 `:124` 阻止旋转。

当前日志 rename 并同步后（`:128`），新 CREATED 日志持久化前（`:137`）退出，会只有 `.previous`。恢复和 `hasPending` 只找 `.json`；取消也只读当前 `.json`；终态保护只计 `.json/.invalid`。后续成功完成会删除 `.previous`，但没有 previous-only 读取入口。

任务/归档仍可重试，目标/候选完整校验、目录所有权、操作锁和旧副本保留仍在。本次没有证明丢失唯一有效旧版或激活半包。建议修恢复发现/归属和残留处理，不能直接通配删除历史目录。

## 恢复夹具：需要补完整契约

`TransferPersistenceTest.seedCandidate:156–176` 有三处缺失：顶层索引 `index_schema`、文件项 `role`、清单 `release_id`。`canonicalIndexBytes` 只序列化，不会补字段；`legacyCanonical` 只兼容身份摘要，也不会放宽结构。

实际最早顺序是：`IndexStore.open:162–168` 因文件项缺 role 而拒绝；补 role 后，`:184` 还会拒绝缺 index_schema 的顶层字段；完整索引通过后，`checkFiles:80` 才会触发清单 release_id 缺失。**只补 manifest.release_id 不足以修复夹具。**

- `damagedSameReleaseAndIndependentBadJournalDoNotBlockOtherRecovery`：原 target 没有 READY/index 是故意损坏；恢复随后验证 staging 时被缺 role 拒绝，没有有效候选，finish 记失败，首个“目标内容为 abc”断言不能被该路径满足。
- `fullCandidateVerificationRejectsSameLengthCorruptionAndUnexpectedFiles`：最初直接调用 `installationProblem(stage,true)` 已返回非空，初始 assertNull 就失败；后面的额外文件/等长损坏注入尚未执行。

这些是静态确定的夹具不一致，未执行 instrumentation。保留正控制与严格生产校验，先修合法输入，再验证真正的故障边界。

## 驱动：批准的二进制本身包含回退，不被库 SHA 校验阻止

`hall_local.py:99–102` 的 BotW 只批准 Turnip，`:125` 以默认 vk 后端调用 hall 构建。`build.py:38–50/69–82/113–129` 将环境编入头文件、定义 DM_HALL_BINDING，并实际编译链接 `gfx_vk_core.c`。adapter 设置环境后进入游戏前端；NVN 提交调用 `mtl_sub_begin → vk_init`。

`gfx_vk_core.c:147–157` 的缺入口/加载失败/无合适 GPU 分支仍加载系统 libvulkan；此处没有 hall 专用失败关闭或批准驱动检查。上层 `Trust.slot`、GameActivity 和固定会话的 profile/库摘要检查是真保护，但不能阻止已批准库内部的选择变化。后端已有 GPU/驱动日志，不能说完全无诊断。

结论要求系统驱动后续初始化能够成功才是“继续使用未批准组合”；在实际手机上也可能直接启动失败。本次没有测量该条件、画面或存档后果。2048/Fifteen 使用独立软件绘制源码和 system 方案，不在此缺口范围。
