> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## OPS-09 — 反馈、主动诊断与重试

> 有内容反馈和问题工单入口；诊断由用户主动附加，包含脱敏的版本与错误码，不上传密钥、原始游戏程序、完整存档或其他应用数据。

规范来源：`{"file":"docs/product/data/requirements.json","start":3096,"end":3115}`；对应细则原文一致。冻结源码 `e0de62874c0b531a95901fbffb4ae9bc220d6264`。结论是静态实现核对，不提升验收。

| 规则原文 | 判定 | 置信度 |
|---|---|---|
| OPS-09.01 玩家反馈包括类型、描述和可选联系方式，校验失败保留草稿并就地提示。 | partial | high |
| OPS-09.02 附加诊断默认未选，用户先预览脱敏内容；有效提交收到真实工单编号后才显示成功。 | implemented | high |
| OPS-09.03 日志不得包含私钥、prod.keys、签名 URL 查询、原始程序、完整存档或其他 App 数据。 | implemented | medium |
| OPS-09.04 失败可保留草稿重试，幂等键防止弱网重复提交多个工单。 | partial | high |

实现需同时满足真实字段/回执、上传前单次选择与预览、日志与附件的隐私边界，以及同次反馈跨重试的去重。两项候选详细证据、逐规则搜索、引用对象见同名 JSON。

---

**实际路径与已有控制**

设置入口进入 FeedbackForm，四种类型、描述、可选联系由 rememberSaveable 保存；页面状态容器以当前来源/路线/游戏为键保存字段。类型固定，描述本地 trim 后限长，联系方式可留空。网络/校验异常经 perform 转为提示，不清字段。字段错误恢复尚有 F2。

证据：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":661,"end":676}`；`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":215,"end":215}`。

本次附诊断初始 false。选择后先准备白名单报告，展示完整 JSON、大小和保留期；取消删除附件，不上传。确认后复核同一 ZIP 摘要，申请上传、传字节、complete；任何失败不会进入成功页，附件 finally 删除，原字段可继续纯文字提交。服务验证本人归属、大小、哈希、报告 schema；关联本人 verified 附件后创建真实工单。客户端只有读取成功响应的 ticket_id 才跳 S29。

证据：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":678,"end":711}`；`{"file":"services/catalog/app.py","start":317,"end":341}`；`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":350,"end":358}`。

日志与附件不是原始目录打包：transfer/session 字段重建排除路径、nonce 和原始异常；能力只输出摘要。大厅 stderr 过滤器按完整行跨 pipe 读取保留状态，URL、敏感词、绝对路径、超长记录整行移除；打开失败转空设备，bootstrap 回调同样过滤。服务报告解析拒绝额外 ZIP 文件和额外 JSON 字段。已追支持范围/保留期读取与过期对象清理消费者，没有把任何实际私有材料作为证据。

证据：`{"file":"android/app/src/main/java/org/nsa/hall/transfer/DiagnosticFields.kt","start":7,"end":27}`；`{"file":"android/app/src/main/java/org/nsa/hall/runtime/SessionDiagnostics.kt","start":20,"end":38}`；`{"file":"nxnative/dm/android/log_privacy.h","start":19,"end":40}`；`{"file":"services/catalog/diagnostics.py","start":9,"end":25}`。sink 接线及失败路径引用详见 JSON。OPS-09.03 的 implemented 限所追边界，不是任意未来 producer 的无泄漏证明。

---

**OPS-09-F1 · 重试换键使真实受理后的丢失响应可变成重复工单（code_gap）**

纯文字请求已在服务 commit，而响应丢失时，表单仍保留供玩家重试。公开 Api.request 没有草稿键参数，send 每次为 POST 新建 UUID；服务查 actor/path/key 收据，换键后不命中，submitFeedback 再生成随机 ticket。actionLock 只串行执行已排队动作，提交按钮也没有 working 门禁。连点和丢失响应重试共享这一缺口。

关键证据：`{"file":"android/app/src/main/java/org/nsa/hall/data/Api.kt","start":106,"end":110}`；`{"file":"android/app/src/main/java/org/nsa/hall/data/Api.kt","start":130,"end":139}`；`{"file":"services/catalog/app.py","start":742,"end":774}`。

反证：服务同键同体重放、加密收据、草稿字段保留和动作互斥均存在；问题是反馈没有保留和传递同次提交身份。建议冻结反馈正文/附件 upload_id 与稳定键，贯通用户重试及鉴权重试，并拒绝重复排队。仅新增键参数仍不足以处理重新上传后改变的附件身份。未做丢包实验，重复记录是源码推导。

**OPS-09-F2 · 长度口径不一致且服务拒绝未回到字段（code_gap）**

五个补充平面字符在 Kotlin UTF-16 length 中为 10，可启用提交；JSON Schema 字符长度为 5，服务拒绝 minLength。Api 把 REQUEST_INVALID 转为通用连接失败提示，表单只弹全局提示，没有字段错误或修正焦点。草稿保留已实现，不能将本项扩大为完全没有校验。

证据：`{"file":"docs/engineering/contracts/domain.schema.json","start":798,"end":802}`；`{"file":"android/app/src/main/java/org/nsa/hall/data/Api.kt","start":149,"end":154}`；`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":402,"end":402}`。字段本地门槛见前述表单引用。

规范明确 invalid 字段旁错误并保留草稿、焦点到错误字段：`{"file":"docs/design/obsidian-portrait/03-screen-specs.md","start":745,"end":752}`。建议统一字符计数，避免截断代理对，校验拒绝回到可修正的字段状态。未运行输入探针。

---

**搜索、反证与边界**

逐规则精确搜索范围/结果在 JSON：反馈入口、preview/上传/回执、幂等 header/草稿身份、字段错误/焦点、过滤器真实 sink 与服务白名单。曾按不存在的 ui/HallViewModel.kt 定位，随后修正到 MainActivity.kt 并读完 perform；错误 glob 也以明确测试文件搜索替代，未以失败搜索推断缺失。

已读 OPT-01–56 实施表及 ADR0013–0015。与本题相关的白名单诊断、会话轨迹、独立统计同意、日志维护及密钥隔离计入反证；不重报历史缺少预览、ZIP MIME 拒绝或未过滤原生日志。诊断权限、原生过滤及白名单测试只作为已有覆盖阅读，通用服务同键测试不证明 Android 反馈重试。

四条已收束，未递归审查全仓/第三方内部；完整未验证范围见 JSON。无网络、浏览器、设备、虚拟化、测试执行、签名或状态变更探针。仅写本需求两份文件；用户暂缓真机/部署不列为新问题。
