# Release process / 版本发布流程

2026-12-03 current / 当前正式版：[v0.10.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.10.0), tag `858c7aa`. Complete OPT-92–109 implementation, validated Android 0.7.0/code 7 private candidates at `912ae84`, and required source/release CI succeeded. Four public assets and **752 exact tagged docs/media per archive** independently read back. [Receipt / 回验](../hall/verification/release-v0.10.0.json) · [Bilingual notes / 双语说明](v0.10.0.md) · [Migration / 迁移](../hall/operations-v0.10.0-2026-12-03.md). No public APK or promotion of deferred phone/deployment acceptance.

2026-12-03 historical / 上一正式版：[v0.9.1](https://github.com/wikigsroom/NsA-core/releases/tag/v0.9.1)，tag `4ec747f`。Windows/macOS/POSIX/Android checks and unified publication passed; four public assets, exact VERSION/hashes/CRC/dependencies/SBOM and 668 tagged docs/media per archive independently verified. [Read-back / 回验](../hall/verification/release-v0.9.1.json) · [Policy migration / 签名权限迁移](../hall/operations-v0.9.1-2026-12-03.md). Android 0.6/code6 private candidates retain actual source 89ea2af; phone/deployment gates remain user-deferred.

2026-12-03 earlier / 前一版本：[v0.9.0](v0.9.0.md), tag `08d662a`, retains its immutable [public receipt](../hall/verification/release-v0.9.0.json). v0.9.1 completes the signer game-declaration read scope without changing Android program behavior.

2026-12-02 historical / 历史正式版：[v0.8.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.8.0). Exact-tag unified Windows/macOS/POSIX publication and Android CI succeeded. Four public assets independently read back; exact VERSION, hashes, CRC, dependencies/SBOM and all 561 tagged docs/media per archive passed. [Receipt / 回验](../hall/verification/release-v0.8.0.json). Private Android candidates and deferred phone/deployment gates remain separate.


2026-12-02 previous / 前一正式版：[v0.7.0](https://github.com/wikigsroom/NsA-core/releases/tag/v0.7.0). Exact-tag Windows/macOS/POSIX jobs and the unified publisher succeeded. Four public assets independently read back; hashes, CRC, exact VERSION, dependency inventory/SBOM and all 493 tagged documentation/media files per archive passed. [Receipt / 回验记录](../hall/verification/release-v0.7.0.json). Android candidates remain private; phone/deployment gates stay user-deferred.


2026-12-02 previous / 前一版状态：[v0.6.1](https://github.com/wikigsroom/NsA-core/releases/tag/v0.6.1) published normally. All four public assets were independently downloaded; hashes, CRC, exact VERSION, dependency inventory/SBOM and 444 tagged documents/media per archive passed. [Receipt / 回验记录](../hall/verification/release-v0.6.1.json).

2026-12-02 · [v0.6.1](v0.6.1.md) was the previous source/tool batch. Platform workflows use hashed locks and retain artifacts; only release.yml can publish them. New-candidate device/deployment gates remain deferred. 本轮默认两款原创，内部 BotW 单独保留；[完整实施与验证](../hall/optimization-round-2026-12-02.zh-CN.md)。

Android is the primary deliverable. The current Android path is `android.yml` (internal two-original-game candidate), `android-production.yml` (protected real signing/configuration), then `android-publish.yml` (the exact accepted CI artifact). Production inputs are isolated and the delivery/per-rule ledger must pass; see [v0.6.1 notes](v0.6.1.md). The source/tool procedure below remains a companion process. 用户暂缓的真机与实际部署不因主机构建成功而放行。

2026-12-01 status / 状态：[v0.5.2 is published normally](https://github.com/wikigsroom/NsA-core/releases/tag/v0.5.2). Exact-tag Windows/macOS builds, mandatory native Linux cases, draft read-back and independent anonymous public downloads passed. Each archive matches all 396 tagged document/media files, including real-device screenshots/GIFs/MP4s. [Receipt / 回验记录](../hall/verification/release-v0.5.2.json). v0.4.0 preparation, the failed v0.5.0 attempt and the v0.5.1 Mac metadata issue remain recorded; previous tags/assets are unchanged. Formal Android APK publication and user-deferred physical/deployment gates remain open.

[Project](../../README.md) · [中文项目](../../README.zh-CN.md) · [v0.6.1 notes / 版本说明](v0.6.1.md)

The user-selected destination is **`wikigsroom/NsA-core`**, branch **`main`**. Every `gh` operation explicitly selects that repository. Do not push a release to an inherited upstream destination.

v0.6.0 built successfully on Windows/macOS/POSIX but stopped at pre-publication bundle validation. No formal assets were uploaded. Windows CRLF inventory output was reproduced with the production writer; v0.6.1 fixes canonical LF and adds a real writer-to-validator regression. The original v0.6.0 tag remains unchanged.

## Version and publication

1. Complete the source, bilingual README/manuals, reviewed real gameplay media, required checks and release notes. Preserve failed attempts and exact candidate identities.
2. Increment `porter/__init__.py` as `0.MINOR.PATCH`: fixes/new games only increment patch; a new behavior/feature increments minor. Commit the version with `chore(release): version <version>`.
3. Create an annotated `v<version>` tag at the completed clean source. Push `main` and the tag, preserving remote changes and existing tags.
4. `.github/workflows/release.yml` validates the existing tag/version/notes, then invokes the reusable Windows and macOS release workflows.
5. Both operating systems build their own desktop bundles from the exact tag, run the actual bundled CLI against its packaged profiles, then upload CI artifacts. The documentation packer includes both READMEs, all tracked docs, reviewed media and licenses; it does not copy private working directories. Generated work/dist paths must resolve inside the checkout before any clean/remove operation.
6. The publication job requires both bundles, scans paths/content exclusions, validates archive CRC/version and creates `SHA256SUMS.txt` plus `release-manifest.json`.
7. CI uploads to a draft, downloads all its assets again, verifies bytes and contents, then changes the completed draft to a normal published release. It does not set the prerelease flag.
8. Check actual job completion, both downloadable bundles and their checksums. A source tag or an incomplete draft is not a completed release.

The prepared v0.4.0 scope contains source and desktop authoring tools; a published downloadable release was not present in the 2026-12-01 audit. It does not publish the private two-game Android APK, commercial game programs, signing credentials or player saves. The historical installed app retains `0.1.0-dev`; the new host-built candidates are `0.3.0` / code 3 with their own verified hashes and no new device acceptance. A hosted public catalogue and production Android distribution have their own deployment/signing/content gates.

## Automation detail

The tag-triggered workflow calls Windows/macOS builds directly. A release created with `GITHUB_TOKEN` does not automatically trigger a second release-event workflow, so the pipeline must not depend on that event chain. See [GitHub's workflow-trigger rules](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow). The standalone platform workflows also check relevant `main` changes before another tag and remain manually runnable. They retain a structured test report on both success and failure, emit actual failure annotations, use explicit UTF-8 and JDK 21, and run the complete core suite. Release publication also requires the native Ubuntu suite with explicit execution checks for POSIX reader/memory cases. Native harnesses prefer the available GNU compiler before Clang; MSVC-target Clang does not supply the POSIX math/pthread environment used by those harnesses. POSIX-only cases are explicitly routed to their required Linux host; publication fails if any required case is skipped or missing. Portable cases continue to run on Windows/macOS, and Windows-loaded test DLLs are released before temporary directory cleanup. The host harnesses use committed Vulkan headers; no Android NDK is needed just to obtain those headers.

A manual retry takes an existing annotated tag. If publication already exists, inspect it before replacing anything; the workflow fails closed rather than overwriting a public release. If artifact bytes/source need correction, issue a new patch version and tag. Do not move a published tag or upload locally assembled bundle ZIPs by hand.

The release token is the workflow's repository-scoped `GITHUB_TOKEN`. Local publishing credentials are not copied into the repository. The successful SSH push triggers the authorized job even if an unrelated saved local GitHub API login is unavailable.

## 中文说明

先完成完整源码、双语文档、实机游戏素材和集中检查，再递增版本、提交、创建注释标签并推送 `main` 与标签。发布工作流先验证，再分别构建 Windows/macOS，检查两个压缩包和许可/文档/游戏素材，生成摘要，上传草稿并回读确认，最后公开为普通正式 Release。

公开范围是源码和桌面制作工具，内部双游戏 APK 和商业游戏程序继续本机保留。正式 GitHub 版本不等于公共游戏服务已上线，也不会自动把实验游戏标记为已验证。失败、中断、开放验收及准确 APK 身份必须保留。

维护者检查 [Actions](https://github.com/wikigsroom/NsA-core/actions) 和 [Releases](https://github.com/wikigsroom/NsA-core/releases) 的实际结果。已有正式版本不得覆盖；修正产物使用新补丁版本，不移动已发布标签。
