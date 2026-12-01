# UPD-05 · App 更新源码复核

固定提交 `5bb2020aa1c1ba0b5bb11d0df237b0f524ea11f7`，2026-12-02，Asia/Taipei。本报告仅核对 UPD-05 四条规则及实际调用链；原始逐项证据、搜索范围和未检查边界见 `UPD-05.json`。候选发现尚待其他审查者独立反证。

## 逐条结论

| 规则 | 原文 | 源码判断 | 核心链路与边界 |
|---|---|---|---|
| UPD-05.01 | 官网更新包通过可信更新元数据给出版本、大小、摘要、签名谱系与下载来源。 | partial，待反证缓存信任生命周期 | 新检查有用途限定验签、当前撤销检查、版本/大小/摘要/证书信息和受权精确对象下载。持久待安装记录仅存裸 metadata，缓存重试不再验其原签名 key；见 F01。 |
| UPD-05.02 | 下载后校验 APK 包名、签名和递增 versionCode，交系统安装确认。 | implemented，仅源码 | prepare 核对长度/SHA、当前及 next APK 证书、实际包名和版本；install 再哈希后交系统权限/安装器。没有静默安装或降级分支。 |
| UPD-05.03 | 用户拒绝、安装失败或系统限制时保留旧 App 可用，不伪称更新已完成。 | implemented，仅源码 | installer_opened 与 installed 分开；onResume 读系统实际 version/certificate 决定结果，拒绝/未安装保留现有 App 并可重试。未执行真实系统流程。 |
| UPD-05.04 | App 恢复方案使用签名一致更高 versionCode 修复版，不执行静默 APK 降级。 | implemented，仅机制 | 发布按包名/渠道递增；查询仅选较高版，客户端继续强制较高 code/同证书。修复版可走同一链，但没有证明实际生产修复 APK 或迁移矩阵已验收。 |

规范：`requirements.json:2615–2657`、`产品需求细则.md:1099–1110`、`页面与交互验收规格.md:324–335`、`07-build-release-operations.md:35–49/68–76`。AC-U01、CON-18 均仍为 `not_run`；源码 verdict 不替代真机验收。

## 实际生产链

1. `HallApp.UpdatePage:641` → `Api.request` → `/v1/app-update` → `Platform.app_update:312–327`：按 application/channel/API/ABI/更高版本过滤，返回签名 envelope。
2. `Trust.verify:75–88`：固定用途、算法、内置 key、当前撤销集、摘要与 Ed25519 签名；UI 展示大小、版本说明。
3. `HallViewModel.perform:57` 持有 actionLock 串行命令，`AppUpdater.prepare:24–60` 绑定精确版本和对象，固定小缓冲下载、检查长度/摘要，再用 PackageManager 核对 APK。不能把重复点击误报为并行写同一个 partial。
4. 服务 `getAppUpdateArtifact:168–174` 仅授予 published 的确切请求版本及 verified app_apk。`publishAppUpdate:380–395` 有角色、对象访问、真实摘要/长度、单调版本和签名保护；HTTP 注册/鉴权/幂等/事务链也已阅读。
5. `prepare:51–58` 在 operationLock 内要求游戏结束、恢复保存事务并备份存档；`install:62–78` 写权限或安装器阶段，使用只读 FileProvider 授权打开系统 UI。
6. `MainActivity.onResume:109–117` → `reconcile:80–94`，实际已装版本/证书达到目标才标 installed；否则写 ready/permission_denied/not_installed，并持久化返回说明。

## F01 · P2 · 待安装记录没有可重新核对的签名身份

触发顺序：先检查并准备一个更新；用户暂不安装或拒绝来源权限；之后受信任策略告知当初 metadata key 已撤销；用户点击待安装更新的“继续安装”。

`HallApp:641` 验签后只保留 payload，`AppUpdater:59` 也仅持久化 metadata/stage。`retry:97–99` 读这份裸 metadata 后重新 prepare；如果 `32` 的缓存 APK 长度/摘要仍匹配，就跳过服务请求。整个 prepare/install/retry 没有 envelope、key_id 或 Trust.verify，因而不能按当前 `Trust.revokedKeys` 重新拒绝原签名 key。

已有保护仍然有效：APK 字节必须匹配，当前/next APK 证书需命中同一批准摘要，包名与更高 versionCode 必须匹配，最终由系统与用户确认。这里没有证明不同签名、低版本或恶意 APK 能被装入。独立文档反证需确认“此前已信任但尚未安装”的更新应如何响应已知 key 撤销；不得将本候选直接放大成任意代码安装漏洞。

建议保留原始 envelope 及可信 payload 摘要，在 prepare/retry 重新验当前已知 key 状态并绑定目标身份。若需要 metadata 有效期或版本撤回，先建立明确契约。**当前 app-update 只有 published_at，没有 payload 到期字段；短下载 URL 的 900 秒到期不等同 metadata 到期**。离线仍不能得知尚未同步的新撤销。

## 两项有边界的优化

| 编号 | 内容 | 证据与触发 | 建议 |
|---|---|---|---|
| O01 · P2 | 更新下载存储回收 | `AppUpdater:28–42` 按 SHA 留 APK/partial，`reconcile:80–94` 只改 Fact；维护任务和 S14 清临时仅处理其他目录。不同 SHA 的成功/失败下载可累积。单次已限 2 GiB、预查可用空间，同版本重试会覆盖自身 partial，未实测写满。 | 登记活下载/待安装引用，安全回收无引用历史 APK/partial，设置数量/字节/时间预算，保留安装器可能仍使用的文件。 |
| O02 · P3 | 未来合法签名轮换 | schema 只存一个证书摘要，`prepare:49` 使用 current/next 的当前 signer，不处理历史谱系。当前固定同证书发行不触发。 | 在需要轮换前定义签名谱系、平台及多签名策略并做真机矩阵；不因报告而放宽当前检查。 |

本轮未跑任何测试/构建、未连接手机、未打开浏览器、未使用虚拟化、未改生产源码。已有服务测试使用人工 APK 字节，只能约束 HTTP 协议；不能据此宣称系统安装、升级后内容兼容或真实回退已通过。
