> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## UPD-05 — 官网 App 更新

> 官网渠道提供签名一致、versionCode 递增的 App 更新；显示版本说明和大小，由系统完成安装确认，不承诺普通 App 可静默安装或无感降级 APK。

规范：`{"file":"docs/product/产品需求细则.md","start":1098,"end":1112}`。源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。四条均 **implemented / high**，新增候选 **0**；不提升 AC-U01 或真机、部署验收。

---

### UPD-05.01

> 官网更新包通过可信更新元数据给出版本、大小、摘要、签名谱系与下载来源。

**实现与路径：**UpdatePage → 服务选择更高适用版本 → 已审核记录签名 → 客户端验签；签名元数据绑定版本、对象、大小、摘要及证书，精确版本授权提供下载 URL。页面验证后展示版本、大小、说明。

**搜索与反证：**追读 app_update/app-update、签名器及下载来源。最新决策明确首版固定证书，未来轮换另行处理，不能把单证书摘要重复报作谱系缺口。`{"file":"docs/engineering/decisions/0014-health-admission-signing-and-operations.md","start":17,"end":17}`。

---

### UPD-05.02

> 下载后校验 APK 包名、签名和递增 versionCode，交系统安装确认。

**实现与路径：**下载按钮 → prepare → 大小/摘要与 APK 包信息；重试 → 精确保留授权 → prepare → install，再核对目标、文件和证书后交系统确认。`{"file":"android/app/src/main/java/org/nsa/hall/transfer/AppUpdater.kt","start":85,"end":130}`。

**搜索与反证：**追完 prepare/install/retry 调用；缓存命中仍校验，旧 bare metadata 必须精确 refetch，已知撤销不能沿已安装内容的例外绕过。OPT-27/28 已修，不重复报告。

---

### UPD-05.03

> 用户拒绝、安装失败或系统限制时保留旧 App 可用，不伪称更新已完成。

**实现与路径：**系统交接 → onResume → reconcile → Room 记录 → 页面。只有系统实际 code 达到目标且证书匹配才确认；拒绝/异常可重试。新 attempt 清旧结果，旧结果显示为目标明确的历史记录。`{"file":"android/app/src/main/java/org/nsa/hall/transfer/AppUpdater.kt","start":132,"end":148}`。

**搜索与反证：**追读状态/结果生产消费及缓存删除；未见卸载当前 App。下载失败保留 downloading 供重试，并非成功。失效预览已有失败状态，OPT-35/42/43 的备份和结果保护已修。

---

### UPD-05.04

> App 恢复方案使用签名一致更高 versionCode 修复版，不执行静默 APK 降级。

**实现与路径：**修复版本沿正常发布/prepare/retry/install；服务拒绝不递增发布，客户端拒绝不高于当前 code 或不同批准证书。`{"file":"services/catalog/app.py","start":454,"end":464}`。

**搜索与反证：**查降级标志、PackageInstaller、installExistingPackage、deletePackage、uninstall 等，未见静默 APK 降级入口；游戏内容旧版恢复不等于 App 降级。本结论不声称修复 APK 已发行。

---

**覆盖与开放边界：**配套 JSON 保留逐规则完整调用、精确搜索、引用与反证。只读服务单调发布/精确授权/独立审核及 JVM envelope 撤销/篡改测试定义，未运行；服务 APK 是合成字节。没有测试、签名、状态探针、网络、浏览器、USB 或虚拟化操作。系统安装生命周期、跨旧版升级及数据保留、Room/文件物理耐久性、底层存档交换和生产签名/对象存储未动态验证。按 ADR0013–0015 保留用户延期边界；两款原创公开 APK 与内部 BotW 的验收身份不互借。
