> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## SAVE-03 — 删除资源与存档保护

> 删除已安装游戏资源默认保留存档、控制布局和必要设置；重新下载后可继续使用。单独“删除存档”需展示游戏名和影响，并再次确认。
> — 产品需求细则.md:938；requirements.json:2222

**Verdict:** partial · confidence: high · source: `e0de62874c0b531a95901fbffb4ae9bc220d6264`

**What this demands:** 默认删除仅处理资源；重下复用保存身份/布局/设置。删档独立确认真实影响，先排除占用，按文件与索引反馈结果。

---

**Where enforcement lives / paths walked**

> SAVE-03.01 删除资源确认默认保留存档、控制布局和必要设置，重下后再次使用同一保存身份。

**partial / medium**。HallApp:304/423默认保留；HallRepository:423–442只删版本/安装索引，留下存档、备份、设置与保存索引。Installation:208–216保留GameRecord设置；SessionController:201–215复用保存根/布局，2048:249–260与Fifteen:253–264读取原state.dat。空active重装兼容检查见F3。

> SAVE-03.02 删除存档为独立破坏性动作，展示游戏名、大小、最近提交和不可撤销影响并二次确认。

**partial / high**。HallApp:327→414有独立入口、游戏名/影响/不可撤销和第二次确认；缺大小与最近提交。423取消保留则在同一资源确认后连带删档/备份（F1）。

> SAVE-03.03 运行/导入/导出占用期间禁止删除活动存档，操作先取得互斥锁。

**implemented / high**。HallRepository:375–377、423–428、470–478持operationLock排除会话/内核租约及pending-save。MainActivity:57–71串行UI命令，SaveExchange持久保存选择器归属；SaveManager:85–90/183–196快照/导入同锁。GameProcessService:41–67及98–104保持运行租约。SaveSwap/SaveImportDraft恢复会保护未解决旧档。

> SAVE-03.04 删除成功以实际文件与索引一致为准，失败报告残留，不伪称空间已释放。

**partial / high**。HallRepository:429–442/470–479检查删除结果才清索引，失败资源留repair_required；MainActivity:57转错误，HallApp:414只在返回后提示成功。缺实际残留/释放量回执（F2）；未见虚报字节。

---

**Searched**

- `deleteResources|deleteSaves|keepSaves`：main有两仓库函数/两UI调用；test/androidTest无直接删除用例。
- `compatibility_group|save-index|saveRoot`（runtime/Installation）：94空active跳过97；启动无旧group比较。已读preflight:403–421及Trust.slot:116–129。
- `save-index|save-seq|committed_at`（UI）：0；删档框未读取预览元数据。
- `deleted_bytes|remaining_bytes|local-cleanup`（HallRepository）：仅日志回收449–463有回执，删除路径未调用。精确搜索与对象引用在JSON。

---

**How the verdict was reached / candidates**

- **F1 / code_gap / high**：删除预览缺大小/最近提交，取消保留分支共用资源确认。保留已有确认功劳；统一独立删档预览。依据规则945、S30:1028、工程04:86。
- **F2 / code_gap / high**：部分删除失败只给固定重试错误，无真实剩余/已释放量。已有返回值/索引保护，未证明误删或虚报。依据规则947、S30:1034、工程04:90。
- **F3 / conditional_risk / medium**：保留档却清active后，Installation:90–104跳过兼容复验；启动仍交付同根。前提是同游戏存在通过其他许可/组件检查而不兼容旧组的合法发行，**该输入和当前公开模块损失均未证明**。普通升级/导入/回退已有检查与OPT-35备份；服务发布端另有限制的可能待挑战。依据规则944、工程04:80。

---

**Open questions / limits**

未运行测试、探针、网络/浏览器、设备或虚拟化；未接触私有材料。只读测试覆盖交换恢复/租约/选择器，不能代表本轮已通过。未实测重装读档、删除故障/重启、耐断电与空间回收；SAF、完整运行ABI/解包/服务许可不递归审计。按ADR0013限定双原创范围。完整规范、反证及未验证项见同名JSON。
