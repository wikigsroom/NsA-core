> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## SAVE-06 — 清理范围与保存隔离

> “清图形缓存、清下载临时文件、卸载游戏资源、重置设置、删除存档分成不同动作，并分别显示可释放空间和影响范围。不能以“修复游戏”为由清掉存档。”
> — 产品需求细则.md:984–995；requirements.json:2341–2359

**Verdict:** partial · confidence: high。源码 e0de62874c0b531a95901fbffb4ae9bc220d6264。

**边界：**公开原创 2048/Fifteen；云同步为 SAVE-07 P1。App 内备份、受保护交换草稿、下载文件与外部 SAF 导出分别处理。明确卸载整套资源与保护活跃版/回退点的旧资源 GC 不混同。

---

### SAVE-06.01

> “清缓存、清临时文件、删资源、重置设置和删存档使用独立命令与确认文案。”

**Verdict:** partial · confidence: high。

**Demand / Enforcement / Paths:** HallApp.kt:298–312、390–423 → perform → Repository。删档/重置/资源有对话框，缓存/临时按钮直接删除；取消下载有独立确认→持久取消→后台清理。

**Searched / Conclusion:** UI 的 deleteResources|deleteSaves|resetSettings|clearCache 定位全部调用。**F1** 只报缓存/临时缺事前确认。反证：已有独立命令及三类确认；资源默认保留档，可选连同删档有警告，不记为静默删除。

---

### SAVE-06.02

> “每个动作先给作用域和可释放量，完成后按真实文件更新容量。”

**Verdict:** partial · confidence: high。

**Demand / Enforcement / Paths:** HallApp.kt:307–312 → Repository.kt:312 的真实 StatFs；五类动作无逐动作收益计划或删除/残留回执。S14 忽略删除返回值后报成功，目标为旧 cacheDir/exports、save-import；SaveManager.kt:21 的当前交换根及 Repository.kt:50 的传输根属于另一组受保护对象。

**Searched / Conclusion:** main/test/androidTest 的五方法名、StorageSnapshot|可释放|remaining_bytes；无五类容量计划。**F2**：预览/结果不全，返回 false 仍成功提示。反证：有真实可用空间、旧资源尺寸结果，OPT-49 日志已有回执。建议按所有者筛选可回收对象，保留 pending-save/活动任务/journal/唯一旧副本，禁止整根清空交换/下载目录。

---

### SAVE-06.03

> “修复只处理内容/缓存，不默认操作用户存档或控制布局。”

**Verdict:** implemented · confidence: high。

**Demand / Enforcement / Paths:** Installation.kt:321–333 的 idle/资源检查仅改安装状态；缓存只删 runtime-cache/game。重下→Runner.kt:250–255 同锁→Installation.kt:90–104 恢复/备份旧档→208–216 激活保留 settings。SessionController.kt:201–215 消费独立根并保留布局字段。

**Searched / Conclusion:** repair|saveRoot|settingRoot|deleteSaves|resetSettings 覆盖上述链路，未见修复调用重置/删档。恢复/备份是保护动作，无候选；原生/设备耐久性未验证。

---

### SAVE-06.04

> “清理任务中断可幂等重试，始终验证目录归属和活跃引用。”

**Verdict:** partial · confidence: medium。

**Demand / Enforcement / Paths:** Repository.kt:375–478 操作锁、会话/内核租约、pending-save/交换恢复；资源先标 repair_required。Installation.kt:266–319 持久 abandoned、保护唯一旧副本再确认取消，维护重试。SaveSwap→SaveImportDraft durable owner；SaveExchange.kt:114–141 保留 pending 并串行回收孤儿。ContentHealth.kt:98–133 保护当前/健康前驱/档及全部备份。

**Searched / Conclusion:** deletePrivateTree 被安装/导入采用；手动方法直接 deleteRecursively，测试方法名零命中。**F3** 为条件风险：手动路径缺无链接校验。前提是已有私有目录写能力的篡改/迁移残留；safeId/私有固定根/排他保护为反证。未建立正常玩家造链接路径，未证明越界删除。

---

**Open questions / Limits:** 三候选完整触发、引用和反证见 JSON，待独立挑战。未运行测试/探针/网络/设备/签名/虚拟化；相邻恢复/日志测试仅阅读。OPT-04/07/15/20/33–36/49 已修保护不重报，真机/部署暂缓不列缺陷。平台链接语义、SAF、原生内部、物理中断未审；F3 需无害探针定级。
