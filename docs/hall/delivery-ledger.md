# NsA delivery ledger / 交付验收账本

2026-12-01 · Stable U IDs are preserved. Source/host checks do not accept device or deployment cases.

本轮用户明确暂缓真机验收与实际部署。未执行内容不得标成通过；历史截图保留旧包身份。

| ID | 事项 / Item | 源码状态 / Implementation | 验收类别 / Kind | 验收状态 / Acceptance |
|---|---|---|---|---|
| U-001 | 安卓产品发行主线 | source_built_host_checked_release_pending | source | pending |
| U-002 | 首发游戏、版本及交付范围 | source_built_host_checked_release_pending | source | pending |
| U-003 | 首发支持设备清单 | existing_or_external | device | deferred_by_user |
| U-004 | 正式包身份与版本规则 | source_built_host_checked_release_pending | source | pending |
| U-005 | 发行签名与密钥保管 | existing_or_external | deployment | deferred_by_user |
| U-006 | 正式网络与信任配置 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-007 | 最终游戏模块与资源绑定 | source_built_host_checked_release_pending | source | pending |
| U-008 | 可重现构建与产物清单 | source_built_host_checked_release_pending | source | pending |
| U-009 | 正式签名 APK | existing_or_external | deployment | deferred_by_user |
| U-010 | 公网 HTTPS API | existing_or_external | deployment | deferred_by_user |
| U-011 | 生产数据库与迁移 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-012 | 生产对象存储与交付 | existing_or_external | deployment | deferred_by_user |
| U-013 | 生产校验 worker | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-014 | 运营身份、权限与独立审核 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-015 | 正式目录元数据 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-016 | 首发内容实际发布 | existing_or_external | deployment | deferred_by_user |
| U-017 | 公网大包下载与续签 | existing_or_external | deployment | deferred_by_user |
| U-018 | 撤回、阻断与签名策略 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-019 | 监控、日志与诊断保留 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-020 | 备份与真实恢复演练 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-021 | 应急运行手册与责任 | tools_host_checked_deployment_deferred | deployment | deferred_by_user |
| U-022 | 容量、流量与可用性记录 | existing_or_external | deployment | deferred_by_user |
| U-023 | 真机测试执行前置 | existing_or_external | device | deferred_by_user |
| U-024 | 独立环境全新安装 | existing_or_external | device | deferred_by_user |
| U-025 | 完整在线使用闭环 | existing_or_external | device | deferred_by_user |
| U-026 | 目录、缓存与离线全状态 | existing_or_external | device | deferred_by_user |
| U-027 | 定稿布局还原 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-028 | 最终封面与展示内容 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-029 | 完整页面与交互状态 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-030 | 方向与返回来源恢复 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-031 | 无障碍与屏幕适配 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-032 | 同一最终包的双游戏基线 | existing_or_external | device | deferred_by_user |
| U-033 | 最终包五轮切换 | existing_or_external | device | deferred_by_user |
| U-034 | 受控大厅进程丢失后的存活重连 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-035 | 大厅重建与游戏退出竞争 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-036 | 游戏崩溃、卡死与未知占用 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-037 | 后台、锁屏与界面重建 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-038 | 退出后任务与状态恢复 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-039 | 跨游戏数据与资源隔离 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-040 | 代表性性能基线 | existing_or_external | device | deferred_by_user |
| U-041 | 帧率与帧时间优化 | existing_or_external | device | deferred_by_user |
| U-042 | 游戏逻辑速度 | existing_or_external | device | deferred_by_user |
| U-043 | 图形保真问题 | existing_or_external | device | deferred_by_user |
| U-044 | BotW 声音与音画同步 | existing_or_external | device | deferred_by_user |
| U-045 | 真实操作覆盖 | existing_or_external | device | deferred_by_user |
| U-046 | 连续 30 分钟实机游玩 | existing_or_external | device | deferred_by_user |
| U-047 | 网络异常与网络切换 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-048 | 断点、对象变化与授权过期 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-049 | 队列与操作竞争 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-050 | 系统下载调度与权限 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-051 | 安装中断与事务恢复 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-052 | 低空间、写满与临时清理 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-053 | 大包内存和空间曲线 | existing_or_external | device | deferred_by_user |
| U-054 | 存档选择器与确认竞争 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-055 | 存档交换和备份恢复 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-056 | 内容更新、回退与兼容 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-057 | App 更新与系统安装结果 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-058 | 数据库迁移与恢复对账 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-059 | 系统、GPU、内存与页大小 | existing_or_external | device | deferred_by_user |
| U-060 | 大厅与目录响应指标 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-061 | 最终安全与诊断边界 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-062 | 最终候选回归与跳过说明 | existing_or_external | device | deferred_by_user |
| U-063 | 逐需求验收账本 | source_built_device_acceptance_deferred | device | deferred_by_user |
| U-064 | 纠正 README 发布状态 | source_built_host_checked_release_pending | source | pending |
| U-065 | 统一规范与历史状态入口 | source_built_host_checked_release_pending | source | pending |
| U-066 | 双语正式版使用文档 | source_built_host_checked_release_pending | source | pending |
| U-067 | 最终包页面与游戏素材 | existing_or_external | device | deferred_by_user |
| U-068 | 新素材来源与隐私复核 | existing_or_external | device | deferred_by_user |
| U-069 | 最终版本说明与许可附件 | source_built_host_checked_release_pending | source | pending |
| U-070 | GitHub 构建执行前置 | actual_tag_ci_and_public_companion_readback_passed | publication | accepted |
| U-071 | Android 正式发行 CI | source_built_host_checked_release_pending | source | pending |
| U-072 | Windows/macOS 配套构建 | actual_tag_ci_and_public_companion_readback_passed | publication | accepted |
| U-073 | 发行附件与摘要清单 | companion_assets_checksums_verified_android_inventory_pending | source | pending |
| U-074 | 公开正式 Release | companion_release_published_formal_android_apk_pending | publication | pending |
| U-075 | 发布后下载与安装回验 | public_companion_readback_passed_android_device_acceptance_deferred | device | deferred_by_user |

Sources of truth: [delivery-ledger.json](data/delivery-ledger.json) and the complete [90 requirements / 360 rules](data/requirement-acceptance.json). Release requires executed evidence, hashes and the exact APK identity.

可选 P1 的五项继续独立列在 JSON 中，不自动改变首版范围。

## Explicit artifact targets / 独立工件范围

Public originals and internal BotW retain separate evidence; global pending/deferred items above remain visible. No profile waives same-APK two-game G0 or accepts historical phone evidence.

| Target | Scope | APK accepted | Device/deployment |
|---|---|---|---|
| public-originals | public | pending | deferred_by_user / deferred_by_user |
| internal-botw | internal | pending | deferred_by_user / deferred_by_user |