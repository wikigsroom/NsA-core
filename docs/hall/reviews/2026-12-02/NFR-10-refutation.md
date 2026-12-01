> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# NFR-10 独立反证

2026-12-02；源码基线 `95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。逐项对照 [NFR-10.md](NFR-10.md)，重新沿 API 错误、下载持久化、运行上下文、诊断白名单及留存维护/健康路径寻找补偿。只读代码、契约和既有记录，只新增本反证报告；未运行测试、构建、探针、依赖解析、外部服务、设备/USB、部署、浏览器或虚拟化环境。

## 裁决

| 原项/子主张 | 反证裁决 | 有效范围 |
| --- | --- | --- |
| D01 · ApiException.code 在 runner→Room 退化为文本 | **保留，P2，高置信静态缺口** | API 正确解析 code，但下载 catch 未持久保存；request_id 有部分文本保留。不能称“协议没有错误码”或“所有日志都没错误码”。 |
| D01 · 任务/内容/模块版本关联不足 | **限定为当前诊断/支持关联不足；推翻全链路关联全无** | 本地 task/manifest、安装 journal 和 runtime-context 关联真实存在；反馈正文还可带 game_id。诊断包内 transfer 项没有对应 task/release/manifest/模块身份，不能稳定关联具体条目，但不应另计一个“所有关键本地记录无版本”的确认缺陷。 |
| D02 · 维护异常吞掉，主 worker 心跳不足以说明清理健康 | **保留，P2，高置信静态缺口** | 独立维护线程消除了长验证导致的清理饥饿；失败却无结果字段/历史/健康摘要补偿。默认按30秒重试，不能写成“不会重试”或“完全没有维护”。 |
| D02 · 成功删除是否有记录 | **有；否定“完全没有记录”** | expired + updated + revision + 保留对象/owner/payload 是最小持久完成记录；没有独立 Audit 行只说明尝试/失败历史不完整。原报告已经作此区分。 |
| DEC-09 地区/最终保留未冻结 | **保持部署前待决，不计程序 bug** | 用户已暂缓实际部署；没有外部配置/地区/供应商依据，不虚构冻结，也不据此暂停无依赖开发。 |

## D01：错误码丢失的独立调用链

1. **实际可达场景**：已有合法下载任务排队后，该 release 被正常下架/阻断；runner 重新获取授权。调用 [TransferRunner.kt:123](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt#L123) → [HallRepository.kt:217](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L217) 至 `:219` 的兼容检查和 download-session API。服务 [app.py:250](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/app.py#L250) / `:272` 可以给出 RELEASE_BLOCKED，`:648` 保留 code/message/request_id。
2. **解析端没有丢码**：[Api.kt:34](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/data/Api.kt#L34) 的 ApiException 有独立 code；`:139–141` 从响应读 code，并把 request_id 拼到显示 message。AUTH_EXPIRED 的特定恢复也会根据 code 分支（`:85–89`）。因此“Api 全部只剩文字”不成立。
3. **丢失点确在下载持久化**：[TransferRunner.kt:48](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt#L48) 至 `:54` 根据 type/status/retryAfter 选择失败策略，但 `dao.transferFailure` 只收到 error.message；[Database.kt:12](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/data/Database.kt#L12) / `:44–45` 只有自由文本 error，没有独立 code/request_id/失败 phase。RELEASE_BLOCKED 在 Api.kt:140 被映为中文，故不能期待字符串中必然还有原协议 enum。`TransferProtocolException` 本身也只有文本/permanent/retryAfter（TransferProtocol.kt:12）。
4. **没有找到另一份成功持久化的错误回执**：服务 app.py:621 调 dispatch，`:625–631` 只在 dispatch 正常返回后创建幂等 receipt；RELEASE_BLOCKED 抛异常走 `:648`，不是先写一份错误 receipt 再返回。管理 Audit 记录管理动作及 reason/revision（`:95–98`），不是下载错误 code。HTTP middleware `:565–580` 只为 catalogue 保存最近 HTTP status，没有 code/task/release 的错误事件统计。外部代理/日志平台可能另有数据，但部署未提供，本轮不能假设存在或不存在这种外部补偿。
5. **诊断附件也未恢复它**：[HallApp.kt:611](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L611) 只把 state/bytes/failures 放进 transfer 项；即使 request_id 已保存在本地 error 文本，也不会进入该附件。[operations-extension.schema.json:57](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/contracts/operations-extension.schema.json#L57) 至 `:88` 只接受这些字段且禁止额外字段，因此不能靠另一路客户端填字段来补上。

这足以保留“跨 catch/Room 的结构化分类丢失”，影响 NFR-10.01 的稳定错误分类/阶段统计，不证明下载正确性、安装内容或存档被破坏。安全补救是明确的白名单 code/phase/关联引用，不是把可能含 URL、路径或凭据的原始异常全量上传。

## D01：已有身份关联是重要反证

| 现有补偿 | 精确证据 | 能证明/不能证明 |
| --- | --- | --- |
| 下载任务本地身份与内容清单 | Database.kt:12 的 id/gameId/releaseId/manifest；TransferRunner.kt:117–120 的 `transfer-object:<id>:<key>` fact 绑定 release/manifest/object/length/SHA/ETag。 | 能在本机确定此任务对应的签名清单与内容组合；不能说下载任务无版本。该 fact 不是代码/阶段错误事件，也未被诊断生成器包含。 |
| 安装日志 | Installation.kt:40–46 校验 transfer/game/release/manifest；`:132–134` 持久完整 manifest 与 phase。 | 提供 install 操作归属和版本恢复事实；不能把没单独叫 install_id 当作没有 install 关联。 |
| 精确运行上下文 | [SessionController.kt:194](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt#L194) 至 `:202`，包含 session/generation/game/release、slot/library SHA、core/profile/shader chain/module Build IDs、manifest SHA，写 runtime-context fact。 | 精确模块/内容版本已在本地建立。context 还含 nonce/私人路径，绝不能把整份上传作为补救。 |
| 运行事件错误分类 | SessionController.kt:236 校验 session/generation/seq，`:256–260` 保留 event.error_code 并处理 fatal_error。 | 推翻“所有原生/运行日志没有错误码”；不补偿下载授权错误被 catch 丢掉的独立 code。 |
| 反馈游戏与所有者 | [HallApp.kt:327](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L327) 至 `:332` 可在 selected 非空时给 feedback 加 game_id；服务 app.py:302 保存 actor owner 与 body，diagnostic 也有 owner。服务 download row 另有 release/manifest/object（`:262–265`）。 | 支持人员并非完全不知道来自哪款选中游戏/安装。可是 selected 可为空，最多100个诊断 transfer 项没有 task ID 或 release，多个版本/重试不能仅凭状态和 bytes 稳定一一匹配；这些现有数据不等于精确附件关联。 |

因此建议将 D01 汇总为一个具体代码分类缺口，附“诊断白名单关联增强”优化；不要把本地已实现的精确版本链再次报告为缺失。NFR-10.01 要求关键日志有精确信息，不直接等于应把所有本地 context 字段上传；新增诊断引用须保持用户预览/同意及 schema 约束。

## D02：确认成功记录，仍无法由主心跳反证维护失败不可见

**成功记录确实成立**：[worker/main.py:153](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/worker/main.py#L153) 至 `:176` 先调用 DeleteObject/local unlink，再 change expired，最后 commit。[db.py:56](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/db.py#L56) 至 `:64` 的 change 更新 state、revision+1、updated，保留行、owner、object identity 和 payload。正常成功或对象本已不存在时有幂等完成登记，updated 是最低限度的成功完成时间。缺少 Audit 行不能推出“删除成功无任何记录”。对象删除成功后 DB 提交失败仍可重试；代码未声称跨 S3/DB 原子。

**失败观察的缺口仍成立**：DeleteObject/unlink 若抛异常，不会执行该条 expired 或本次 commit；[MaintenanceLoop:191](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/worker/main.py#L191) 至 `:195` 的 except Exception: pass 把异常吞下，30秒后重试，没有专属 attempt/last_error/last_attempt/last_success 或结果引用。其避免把 driver/credential 原文放日志的意图有效，不能据此免去安全错误分类。`Record.updated` 只在成功 change 后发生，不能反向记录一连串失败及恢复历史。db.py 的 event hook 是 SQLite connect 设置，不是自动审计；也没有 logger/after_update/after_delete 补偿。

**“有独立维护线程”只能反驳饥饿，不反驳失败不可见**：MaintenanceLoop 独立于 run_once，故旧的“长验证完全阻止维护执行”不在当前代码成立；但清理线程一直失败时，主循环 [main.py:208](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/worker/main.py#L208) 仍可写 worker_heartbeat。该心跳 payload（`:181`）只有 observed_at。

**“worker ready / 存储可达”不是删除健康**：[app.py:404](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/services/catalog/app.py#L404) 至 `:413` 读最近 catalogue 5xx、operation failed/pending、主心跳或验证 lease、签名文件和 Objects.available；没有 maintenance 成功/失败/逾期统计。Objects.available `storage.py:24–31` 只 head_bucket/本地根存在。bucket 可 head 但 DeleteObject 权限错误、或本地根可存在但 unlink 失败，都能与 worker_ready/object_store_available 为 true 并存。`/healthz` app.py:715–720 只 SELECT 1；hall_ops preflight:55–64 同样只做桶/versioning/OIDC/health 预检，未发现它增加清理结果。admin 前端只是展示同一 summary，不另采集清理状态。

单对象持续失败还可能使本轮函数在其异常处终止，后续 diagnostic/其他 TTL 行不处理；这是可达的条件影响，非本轮实际故障观察。成功 expired 记录、30秒重试和主心跳都不足以推翻它。工程 [06-services-api.md:107](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/06-services-api.md#L107) 要求诊断清理逾期可告警，[05-data-state.md:121](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/engineering/05-data-state.md#L121) 要求删除结果对账，因此保留 D02 的独立维护可观察性缺口。无需强制恰好用 Audit 表，可以用安全的维护事件/状态与 overdue 摘要满足意图。

**不扩大到未核实云状态**：未访问 S3，没有证据证明任何真实对象超期、现有数据已泄露或被拒绝删除；版本化桶的 delete marker/旧版本物理留存需部署策略说明，不能从未知配置编造当前故障。过期内容的管理读取入口会检查 retention_until（app.py:339–349），所以物理清理失败也不等于该 API 仍允许读取。

## 诊断安全、默认值与 DEC-09

本轮直接核对了生成器、附件 SHA、上传/complete 和服务 verifier：app.py:280 限10MiB，`:291–294` 读回 size/hash/ZIP/schema 后才 verified；diagnostics.py:9–23 只允许一个≤1MiB JSON report（或兼容 gzip），schema 额外字段拒绝。原报告把当前白名单生成/接受路径判为源码 implemented 有依据；未运行恶意归档或真实上传，不升级动态验收。

[defaults.json:68](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/product/data/defaults.json#L68) 至 `:73` 写50MiB/7天/30天与地区待决；代码使用这些默认。30天和本地天数现在是代码常量，原报告没有误称可热配置。最终策略/地区需要在用户提供部署位置后冻结，不把 DEC-09 待决计作当前程序 bug。未来若调整配置，还须明确已有对象 TTL 的迁移规则，而不能悄悄延长用户已同意的留存。

## 反证覆盖和结论

重新读取 Api.send/request、grant、Runner catch、Room 模型/SQL、transfer identity fact、安装 journal、runtime context/event、FeedbackForm/prepareDiagnostic/upload、服务 diagnostic complete/feedback/access、strict schema/verifier；读取服务请求 middleware、success idempotency receipt、Audit helper/Record change、retention thread/main heartbeat、health summary/healthz、Objects.available 和 ops preflight/管理前端。搜索 code/request_id/phase/last_error/last_success/attempt/retention/overdue/logging/logger/事件 hook，没有发现能补齐 D01/D02 的另一生产记录路径。少量初始猜测路径不存在及大输出截断已用实际文件和有界编号补读，不将失败输出当作缺失证明。

**最终保留两个 P2，但限缩 D01 关联主张**：下载的结构化错误码确在持久化时丢失；任务/安装/运行精确版本在本地已有补偿，附件关联不足只应在诊断与支持范围表述。维护成功有 expired/updated 最小记录，失败尝试与独立健康仍未观察化。原报告不把 DEC-09 和实际部署暂缓当 bug 的处理正确。没有修改程序/契约/验收状态，也没有给出未经验证的真实设备、云删除或外部监控结论。
