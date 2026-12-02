> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## UPD-02 — 运行版固定与更新切换

> 正在运行的内容版本保持固定；下载/准备新版可以排队，但不得覆盖旧版正在使用的文件。有效版本切换在会话结束后进行。
> — 产品需求细则.md:1053；四条规则原文、精确文件引用及搜索记录见同名 JSON。

源：e0de62874c0b531a95901fbffb4ae9bc220d6264。**1 条候选，待独立反证**。

| 规则 | 判定 | 置信度 |
|---|---|---|
| .01 | implemented | high |
| .02 | implemented | high |
| .03 | implemented | high |
| .04 | partial | high |

---

**要求、执行路径及反证**

01 运行版不能跟随目录变化。HallApp.startGame → SessionController.beginLaunch:176–218 同锁读取 active 安装并建精确 release 会话，冻结 package_root；GameProcessService:41–70 → GameActivity:45–60 消费认证上下文。Installation:48–62,287–316 使用发行目录和任务 staging，取消保护已完成/唯一旧副本。

02 阻断必须在执行层生效。Worker/UIDT 共用 TransferRunner:103–115,246–256，持久会话或内核租约阻断传输；安装与启动共享 operationLock/requireIdle。InstallCommit:27–58 提交区不插用户 checkpoint。SessionController:315–345 确认进程租约释放才结束会话；冷启动 SessionRecovery:13–32 对占用/未知继续保护。失败留日志，已激活清理不重新切旧版。

03 Installation:90–113 重查存档组/兼容前序；SaveManager:62–83,130–140 按真实提交文件和索引指纹刷新升级备份（OPT-35）。InstallCommit:31–48 完整重验目录、索引及逐文件哈希后，Installation:208–215 才切 Room active。恢复缺少重新解析当前 slot/minimum 的搜索结果留作限制：尚未建立一个获授权 APK 升级会使完整 pending 候选失配的触发，工程07:76又要求兼容窗口，不据此制造第二条缺陷。

04 active 安装与任务的 release/total 内部隔离，开始不选半包；跨页面版本事实仍见 F1。

**搜索**：activeRelease|releaseId|game_version|download_bytes|unpacked_bytes（UI）；Installation 调用者（初始化、Runner、Maintenance）；trust/verify/slot/minimum/validateInstalled/requireLaunchPolicy（安装恢复三个类，0 命中）。具体范围与结果在 JSON，实际入口和消费者均已读。

---

**UPD-02-F1 · 代码缺口 · 旧版继续只伴随新版版本/大小**

r0 已安装、目录 r1 时，S13→S26（HallApp:270–304）的版本/下载/展开大小均来自 r1，“继续游戏”正确启动 r0，却不显示 r0 自身版本/大小；下载卡片:589–616,633–653 也不显示目标版本。暂停、失败、取消后仍无对应事实；同名历史任务难区分。违反 .04 和设计 S26:894–911。

反证：active、task.id/total/代次和开始绑定正确；OPT-40 的已安装适配标签不补版本/大小。因此只报事实与动作展示缺口，不声称启动半包或字节混用。建议分别从 active 安装/任务清单呈现版本及大小，并携带任务身份打开详情。源码分支确定，未渲染 UI；后续可用版本/大小明显不同的 r0/r1 场景核对。

---

**控制、覆盖与限制**

ADR0013–15、OPT33/35/39/40/42/43/55 已计入。AppUpdater:25–31,85–153 保留信封，prepare/retry/install 重验已知撤销、精确目标/摘要/双方证书，刷新备份、空闲锁后交系统安装器；实际安装包/证书对账决定结果。不是缺签名、绕撤销或点安装即成功。MainActivity:109–116 持久化结果，UpdatePage:714–766 标历史并处理预览验签失败。三字段 READY 按 ADR0015 适配器解释。

只读测试定义覆盖发布中断/清理、完整候选拒绝、运行阻断、held/unknown lease 和变更存档备份；未重跑。未递归审计服务发布/签名器、SaveSwap、Activity 后原生消费者及完整索引解析器。未用网络、浏览器、设备、虚拟化、状态/签名探针或私有数据；只写本需求结果。真机/部署、性能、耐久未验证，用户暂缓不算新缺陷。
