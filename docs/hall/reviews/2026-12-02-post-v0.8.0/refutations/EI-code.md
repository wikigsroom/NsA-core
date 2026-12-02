> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

# EI · 独立代码反证

源码 `e0de62874c0b531a95901fbffb4ae9bc220d6264`；七项均非我提出，未读 EI-spec 或其他作者反证。结论：retain 2、narrow 5。必要的完整引用、前提和搜索记录保留于 EI-code.json。

## DL-11-F1 · narrow

授权控件只写“允许此任务使用移动网络”，另有“继续”；DAO 却同时写 consent=true、intent=run、state=queued。保留特定 paused+cellular_consent 状态下暂停意图被清除的问题，不称未经授权耗流量。普通队列/调度/恢复均尊重 pause；无修改的触发依赖通知暂停在网络等待持久化之后处理，通知移除使其实际时窗/频率仍未测。关键引用：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":647,"end":650}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/Database.kt","start":43,"end":55}`、`{"file":"android/app/src/main/java/org/nsa/hall/transfer/TransferScheduling.kt","start":91,"end":119}`。

## PKG-05-F1 · narrow

逐段/逐文件预算、完整候选、同卷 rename 和恢复保护存在；最后 checkpoint 只验意图/网络，提交/恢复激活没有新 content reserve 比较。仅保留当前空闲与剩余工作/元数据开销/余量的复核缺口：归档、展开目录和最终索引已分配后必须 credit，不能要求第二份完整资源预算；不宣称已发生 ENOSPC/丢档，也不保证复核后外部不会继续抢占。关键引用：`{"file":"android/app/src/main/java/org/nsa/hall/transfer/StorageBudget.kt","start":4,"end":10}`、`{"file":"android/app/src/main/java/org/nsa/hall/transfer/Installation.kt","start":167,"end":216}`、`{"file":"android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt","start":26,"end":58}`。

## PKG-09-F1 · retain

限安装后的私有规则文件等长且语法有效变更：quick 仅验索引条目对应文件的存在/长度，2048 parser 接受并使用 0–100 的 spawn_four_percent，故 10→90 的条件例未被否定。初装/完整修复哈希、签名索引/READY、真实内置库与 slot 校验均存在；不扩大为远程写入、程序替换或任意代码执行。关键引用：`{"file":"android/app/src/main/java/org/nsa/hall/transfer/StorageReconciliation.kt","start":18,"end":47}`、`{"file":"android/native-games/2048/game.c","start":232,"end":260}`、`{"file":"android/app/src/main/java/org/nsa/hall/transfer/Installation.kt","start":321,"end":332}`。

## PKG-09-F2 · narrow

初始化之后新出现的私有文件/READY 缺失会在创建 session 前被 preflight 阻止；异常收尾只记会话/诊断，不降级安装，因此保留 ready/按钮与修复引导未持久更新的问题。冷对账与 S31 可真实降级；正常 App 删除资源也会先降级，不是这个故障触发。不能说损坏内容仍能运行。关键引用：`{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":404,"end":421}`、`{"file":"android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt","start":176,"end":187}`、`{"file":"android/app/src/main/java/org/nsa/hall/runtime/SessionController.kt","start":335,"end":348}`。

## PKG-09-F3 · narrow

S31 检查 active A，重下却重新按 game_id 获取当前详情；在线选择 B 时不携带 A 的修复计划。需同时限定 A 仍能取得新授权、没有 A 未结束任务可重试；缓存回退仍可能是 A，A=B 时也无差异。确认会显示实际大小，enqueue/激活会验授权、slot、存档兼容并备份，所以不是静默覆盖、必然丢档或普遍无法修复。关键引用：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":390,"end":396}`、`{"file":"services/catalog/app.py","start":256,"end":265}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":293,"end":309}`。

## UPD-02-F1 · narrow

S26 的版本/大小来自目录，旧版继续与任务卡缺少清楚并列的版本说明；但 selectedInstall/startGame/preflight 仍绑定活动安装，已有任务可进下载中心，卡片动作/字节仍用 task.id/total。仅保留可见版本/大小说明差异，不称为半包启动、旧任务入口消失或字节记录混用。关键引用：`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":270,"end":296}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":589,"end":616}`、`{"file":"android/app/src/main/java/org/nsa/hall/ui/HallApp.kt","start":633,"end":653}`。

## UPD-06-F1 · retain

已独立追查权限/项目范围、CAS/幂等/审计、生产独立 signer、policy epoch 与客户端双重启动检查：有 unlist 权限的运营者可把 blocked 写为 unlisted，未调用恢复批准解析器；policy signer 根据当前状态产生更高 epoch，客户端对同端点/适用范围中明确列出的新项替换旧 blocked，启动只拒绝 blocked。保留这条已有可信安装的新启动阻断释放路径；需无后续重新 block、签名 key 可信且同步成功、其余启动条件通过。新 manifest/新 download session 的批准/visible 守卫仍在，不涉及匿名、伪造签名或新包授权。关键引用：`{"file":"services/catalog/app.py","start":637,"end":659}`、`{"file":"services/signing/main.py","start":143,"end":164}`、`{"file":"services/catalog/policy.py","start":36,"end":62}`、`{"file":"android/app/src/main/java/org/nsa/hall/security/PolicyState.kt","start":21,"end":33}`、`{"file":"android/app/src/main/java/org/nsa/hall/data/HallRepository.kt","start":378,"end":421}`。

只写 EI-code 两个文件；未执行测试/探针、状态变更/签名、网络/浏览器、设备、虚拟化或再委派。实际时序、频率、生产额外控制和当前 APK 表现未验证，不改变暂缓验收。
