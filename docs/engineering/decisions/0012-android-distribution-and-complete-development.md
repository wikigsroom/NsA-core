# ADR 0012: complete Android distribution and the implementation batch

Date: 2026-12-01. Status: accepted implementation direction; verification is recorded separately.

The user's delivery target is an Android app: install, discover a supported title, download, prepare and play inside the same app. The previous source/desktop-only release preparation does not complete that target. Desktop tools remain companion artifacts.

The user explicitly deferred physical-phone acceptance and actual deployment until providing the device/deployment conditions. Finish all independent source, build, deployment preparation and computer verification without requesting those conditions again. Do not run USB scenarios or deploy a service in this round. Do not turn prepared scripts, simulated inputs or old APK results into new physical acceptance.

## Implementation batch

1. Preserve the existing internal two-game APKs, immutable packages, player data and raw verification. Release inputs must be isolated from debug native libraries and trust assets. Public Android builds require explicit HTTPS catalogue, production trust, allowed modules, version and signing configuration. Internal candidates remain clearly separate from public distribution.
2. Restore the selected Obsidian proportions, adaptive action rows, real catalogue cover metadata, readable empty/error states and explicit diagnostic preview. Preserve portrait outside actual game execution and the existing save-exchange guards.
3. Split user-requested API 34+ transfers from legacy foreground WorkManager scheduling. Reuse one durable transfer engine/lease. Background reconciliation may not manufacture UIDT eligibility or silently bypass a system stop with another foreground service. Notification operations retain task identity and user intent.
4. Fix confirmed source discrepancies in restoration, heartbeats, server endpoint validation, artifact authorization and credential receipts. Add regressions that detect the broken behavior, not just duplicate helper implementations.
5. Supply native deployment preflight/control/backup/restore preparation and a versioned acceptance ledger, with truthful host/device/deployment evidence classes. All local execution, artifacts and dependencies stay under the selected workspace; no Docker, WSL, virtual machine or emulator.
6. Add Android packaging/CI and artifact verification, update bilingual documentation and reconcile current/historical statements. Finish the complete source/test/document batch before consolidated verification, as required by ADR 0001.

## Compatibility and release discipline

Keep the existing debug application identity and player paths. Repository/tool version, Android version, runtime ABI, schema, native core identity and immutable content identities remain separate. Reused native bytes keep their actual compiled identity. A production build may not inherit a private game slot or development signing trust by copying the generated debug source tree.

Actual release publication still requires real artifacts and uploaded read-back verification. Source or behavior fixes after `v0.4.0` use a new version/tag; do not move the old tag. User-deferred device/deployment cases stay pending in the delivery ledger even after computer checks pass.

中文：本轮以 Android 产品为交付主线，桌面包只作配套。完整补齐代码、发行配置、部署准备与电脑验证；真机和实际部署按用户明确指示延后。内部双游戏输入与公开发行输入隔离，旧证据保留真实身份，任何未执行的验收都不写成通过。
