> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# J 组独立代码反证

源码：`e0de62874c0b531a95901fbffb4ae9bc220d6264`。仅阅读候选及实际源码，未读 J-spec；四项保留、三项收窄。结构化引用及检索边界见 J-code.json。

- **OPS-01-F1 — narrow。** 受权编辑者可在所属 game 的当前 revision 写入 HTTPS 私网地址，已有可见发行的详情/新目录仍原样投影给 Coil。引用检查只识别 object_id，不检查 cover_url。另有 cover 对象通用上传流程，但其 verified 只代表实际长度/摘要吻合，不代表图片格式合格，也不代表该对象已经被玩家加载。保留素材准入缺口；不成立服务端 SSRF、已发生连接或内存故障的结论。权限/项目范围、流式声明长度、读回哈希、Coil 2.7.0 与加载错误占位均为反证。关键路径：`app.py:547–552,604–607`、`catalogue_query.py:24–39,115–123`、`HallApp.kt:478–485`。

- **OPS-01-F2 — narrow。** 不能概括为“没有限制声明路径”：后台 JSON 编辑器可在 QA 证据中加入可选 known_limitations；服务保存并将该证据完整摘要绑定审核，适用 verified 兼容结果传给详情并显示。仍可定位的是 AdminGame/Release 与证据 required/allOf 没有“限制声明已完成”的门槛，内部发行也可无证据进入独立审核。收窄为审核前完整性检查，而非缺少限制字段/披露功能；真实限制是否遗漏未证明。关键路径：`domain.schema.json:1261–1289,1291–1351`、`approvals.py:14–40`、`app.py:160–167`、`HallRepository.kt:220–230`、`HallApp.kt:562–570`。

- **OPS-09-F1 — retain。** 反馈草稿只保存四个表单值；提交调用的 Api.request 不能传稳定键，每次 send 都随机生成。actionLock 只串行化，响应丢失后同稿重试会用另一键。服务端按安装身份/路径/键重放同体收据并与 ticket 同事务提交，保护确实存在，但不能识别换键的用户重试。只保留“已提交而回执丢失”条件下的重复风险，不声称发生过重复。关键路径：`HallApp.kt:350–356,661–676`、`Api.kt:106–110,130–139`、`app.py:743–774`。

- **OPS-09-F2 — retain。** 本地 .length/.take 按 UTF-16 单元，服务按 JSON Schema Unicode 字符长度检查；五个补充平面字符可满足本地 10，却不足服务 minLength 10。服务返回 REQUEST_INVALID，客户端映为通用连接提示，经全局对话框显示，没有字段错误恢复。rememberSaveable 与普通 BMP/ASCII 长度检查保留，不能写成草稿丢失或完全没有校验。关键路径：`HallApp.kt:662–676,402`、`contracts.py:23–30`、`domain.schema.json:798–806`、`app.py:782–788`、`Api.kt:149–154`。

- **NFR-03-F1 — narrow。** 内置探针确实将传输及 GET/hash/Range 异常合并为 DELIVERY_PROBE_FAILED；已有配置对象约束、64KiB 预算、15 秒超时、观察时刻/耗时、持久告警和独立 API/对象/signer 指标。外部 DNS/TLS 与合成监控能够满足规范，不能由这一内置工具推出生产监控缺失。仅保留降低排障成本的运维优化候选，不作发布阻断或停机结论。关键路径：`operations_health.py:16–57,75–91`、`app.py:477–495`；外部实际配置未检查。

- **NFR-07-F1 — retain。** 正例先通过 marker/file 存在检查，随后 IndexStore 在读取第一条文件时因缺 role 于 :168 拒绝；installationProblem 转为非空，:110 assertNull 因而失败。legacyCanonical 只在结构解析/finish 成功后比较摘要，不能豁免 schema。缺 index_schema、manifest.release_id 以及后续非 8MiB 分块仍是独立后续问题，不能误列为本次最早拒绝点。已有 TransferPersistenceTest 当前正例，不代表所有恢复测试失效。关键路径：`SaveRecoveryTest.kt:98–125`、`StorageReconciliation.kt:18–29,49–50`、`IndexStore.kt:162–190`。

- **NFR-07-F2 — retain。** 增量迁移及不破坏原库的保护存在；冷启动迁移持续失败时 ready 不会发布，内容分支仅提供重试。正常诊断查询 DAO，正常导出依赖 DAO 安装/存档记录；既有备份的 FileProvider 分享虽可直接读文件，入口也在 ready 后的存档页。检索未发现数据库不可用时的独立恢复诊断/保全导出入口。只保留该入口缺口，不声称清库、存档损坏或界面必崩。关键路径：`Database.kt:101–110`、`HallRepository.kt:163–165`、`HallApp.kt:209–215,319–325,691–700`、`SaveManager.kt:54–57,85–98`。

未执行测试、请求、构建或状态探针；未用网络/浏览器、USB/设备/虚拟化、私有材料或签名操作。引用测试只是覆盖证据，用户延期的真机/部署验收未被改写为代码缺陷。
