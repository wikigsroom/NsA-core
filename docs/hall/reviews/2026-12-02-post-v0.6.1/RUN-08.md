# RUN-08 · 独立进程、多游戏切换与数据隔离复核

固定源码：`5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`，已核对 HEAD。本轮只读源码和规范，不构建、不执行测试、不操作 USB/手机/浏览器/本地虚拟化，不修改程序。逐规则完整证据、已读范围与搜索记录见同目录 `RUN-08.json`。

规范来源为 `docs/product/data/requirements.json:1941–1979`。AC-R05（`docs/product/data/acceptance.json:352–359`）要求至少五轮 A→大厅→B→大厅→A、每轮新游戏进程、资源释放、不累积泄漏和独立进度证据。源码已实现不等于这一验收通过。

| 规则 | 源码结论 | 当前候选验收 | 主要依据 |
| --- | --- | --- | --- |
| RUN-08.01 新进程与显式上下文 | implemented | 未验收 | manifest `:game`；PREPARE 只消费一次；新 session/generation/nonce；旧进程终止且真实内核租约释放后才能启动下一款。 |
| RUN-08.02 释放旧资源与原生全局状态 | implemented，通过生命周期清理和强制进程边界 | 未验收 | bootstrap 回调、音频关闭、输入 detach、Vulkan surface/swapchain 销毁及进程结束。不能仅凭源码证明五轮内存/句柄不累积。 |
| RUN-08.03 固定 release/runtime/driver/manifest | partial | 未验收 | 版本、库、manifest 和编译 profile 校验已存在；内部 BotW 的自定义驱动失败分支仍回退到未批准的系统驱动。 |
| RUN-08.04 按游戏隔离并有真实进度证据 | partial；源码隔离已实现 | 当前包证据缺失，用户暂缓 | per-game save/settings/cache；原生读取对应上下文；现行两目标账本均无四规则实机证据。 |

## RUN08-F01 · 内部 BotW 驱动失败后改变已固定的组合

严重性：medium。状态：源码确认，等待另一作者分别从源码和规范反证。未执行失败注入，没有断言参考手机已经触发此故障。

`devtools/hall_local.py:99–102` 为内部 BotW 声明的 `approved_driver_ids` 只有 `turnip26-sysmem-adreno650`，并将 `DM_VK_DRIVER` 固定为 `libnsa_driver_ad07xx.so`。`:104–109` 收集 adrenotools、hooks 和实际 Turnip 文件，registry 不含私有 `runtime_env`，但模块编译时使用该环境。公开 2048/Fifteen 声明 `system`、使用软件 RGBA 绘制，不经过此 BotW Vulkan 后端。

具体构建与启动链如下：

1. `hall_local.py:125` 调用 `android/build.py --hall-identity`，未覆盖 `build.py:23` 的默认 `--gfx=vk`。`build.py:38–50` 把环境生成到头文件，`:82` 启用 `DM_HALL_BINDING`，`:69–73,113–129` 将适用的 Android/Vulkan 源文件编译链接。
2. `Trust.kt:90–103` 对 manifest/registry 的槽位、profile、module、shader、批准驱动集合和实际库 SHA 作校验。`HallRepository.kt:322–339` 对已安装 manifest 再验签；这两层保护有效。
3. `SessionController.kt:186–205` 固定本次 release、slot、library SHA、profile/core/module/shader、manifest 摘要及路径。`GameActivity.kt:59–66` 复核库 SHA；`bootstrap.c:187–194` 再核实际 `get_info` 后才调用模块 start。
4. `hall_adapter.c:115–129` 设置编译环境后进入旧前端。`front_android.c:1233` 创建 `host_thread`，`:1114–1123` 调 `main`；`host/main.c:126–137` 通过 `front_run(guest_main)` 进入 SDK/游戏（`:16–36`）。游戏 NVN 提交最终通过 `gfx/nvn/hle_nvn.c:1307–1323` 的 `submit_now → mtl_sub_begin` 到 `gfx_vk_core.c:973–974` 的 `vk_init`。
5. `gfx_vk_core.c:147–151` 在缺入口、加载失败或未找到 Vulkan 1.3 GPU 时，仅记录日志并使 `lib` 保持/变为 NULL；`:154–156` 随后加载系统 `libvulkan.so`。该段没有统一大厅禁用回退的编译分支，也没有重新核对实际选择是否在本次批准集合内。

可确认的触发条件是：采用上述 BotW profile，自定义驱动初始化失败，同时系统 Vulkan 后续可以继续。结果是同一会话仍保留原 Turnip-only profile/manifest 身份，却实际运行系统驱动。系统后续初始化也可能失败；这不会消除错误路径中的身份变化，但会缩小具体设备上的后果。没有证据可据此断言画面必坏或存档受损。

`gfx_vk_core.c:181–183` 确实记录实际 GPU/driver 版本，不能把它误报为完全无诊断日志。该日志不负责批准实际驱动，也未改变固定的会话身份。ADR 0003（`:13–23`）明确系统能力探针只描述系统驱动，不能认证捆绑运行驱动；ADR 0009 不允许用编译元数据代替 driver/session 约束。未找到规范允许 BotW 自动使用 system 的豁免。

建议在统一大厅构建中按已固定 driver 严格失败；若产品确需回退，先批准可用组合、在启动前选定并固定实际驱动，记录其身份和缓存绑定。上游 standalone 的回退策略可显式保留。此报告不实施修改。

## 启动、返回、再次进入及旧缺口反证

`HallApp.kt:136–138 → MainActivity.kt:69–71 → SessionController.launch:152–175 → beginLaunch:185–208 → GameProcessService.PREPARE:37–44 → prepared:220–231 → GameActivity.onCreate:46–66 → bootstrap:166–198 → 模块 start`。当前会话只能继续同一游戏；另一款被阻断。继续同一存活会话与重新初始化已结束游戏是不同分支。

正常退出经过 `GameActivity.exitConfirmation:111–119 → requestCommand(3) → bootstrap.nativeRequest:109–116 → 模块 request`。原创两模块置 stopped，控制线程退出时关 AAudio 并上报 exit_complete；BotW 前端结束 Activity，其 `on_destroy:167–171` 在 `:game` 中上报并 `_exit`。`SessionController.finish:295–326` 仍会终止本 UID 的 `:game`，确认内核租约释放后才清理活动会话；未知占用继续阻断启动和资源修改。强制/失联路径也不能只凭心跳或数据库行认定释放。

Surface/InputQueue 由 `bootstrap.c:86–107` 统一重放/分发；原创模块窗口/队列销毁回调清指针并 detach；BotW `front_android.c:58–66,1109–1110` 调 `vk_window_lost` 和 detach，`gfx_vk_present.c:97–103,949` 销毁 swapchain/surface。Java 放弃音频焦点和取消消息/广播，最终结束整个进程。因此静态全局、detached 线程和未 dlclose 不应单独报告成跨游戏复用缺陷；真实资源释放和非累积性仍须采样证明。

旧 `USB-RECOVER-01` 不重复列为新问题：`SessionRecovery.kt:14–33` 已在实际内核排他锁内关闭无主行；`SessionController.recover:58–101` 会重新对账。活租约走 session/generation/nonce 认证重连，未知归属继续保护。完整存活重连及竞态实机证明仍未验收，不能从修复代码推断通过。

保存和设置使用 `HallRepository.kt:89–94` 的按游戏根，`SessionController.kt:189–203` 固定当前快照；2048/Fifteen 从各自上下文读 `state.dat` 并有不同 magic，BotW 通过 `hall_adapter.c:115–119 → hle_fs.c:493–512` 使用本次 `DM_SAVE`。安装提交、回退、删除和保存操作受 operationLock/requireIdle/真实租约保护。未发现当前源码把另一游戏的数据根作为本次启动根。

## 证据边界

`docs/hall/data/requirement-acceptance.internal-botw.json:1721–1752` 及公开/全局同规则仍为 `unverified_current_candidate`、空证据。ADR 0013 规定公开双原创与内部 BotW 分范围，同包 G0 不互借。历史 BotW 实拍及旧包切换不转移到当前源码/候选。

本次新增的可修复源码差异只有 RUN08-F01。五轮真实切换、新进度重读、每游戏设置差异、PID/内存/句柄/声音记录属于用户已暂缓的验收工作；它们保留待办，不作为本轮新开发缺陷，也不改成通过。
