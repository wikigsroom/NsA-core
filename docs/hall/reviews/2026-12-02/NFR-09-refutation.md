> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# NFR-09 独立反证

日期 2026-12-02；基线 `95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。在原报告落盘前，独立阅读真实构建图和触发/发布分支；随后逐项对照 [NFR-09.md](NFR-09.md)。只读源文件与历史记录，只新增本报告；没有解析/安装依赖、运行测试/构建、访问 GitHub/外部服务、操作 USB/手机/部署/虚拟化或浏览器。

## 裁决

| 原项 | 裁决 | 必须保留的限制 |
| --- | --- | --- |
| F01 · 桌面依赖未锁实际构建图 | **保留，P2，高置信配置缺口** | 服务端与 Android 的锁确实存在并使用，不能泛化为全仓无锁；相同源码依赖解析可能漂移，不等于已观察到发布坏包或已经做过字节重现试验。 |
| F02 · 单独改 root requirements 漏 main 检查 | **保留，P2，高置信触发覆盖缺口** | 精确条件是 main push 仅改变根 requirements.txt 且无其他匹配文件；最终 tag 发行仍强制三平台，不是绕过所有发行测试。没有查询远端组织级检查/分支保护，结论限仓库内七份 workflow。 |
| R01 · legacy release-event clobber | **保留为条件性风险，P2；不升为当前线上损坏** | 需要确实收到 published release 事件、作业成功且远端允许覆盖。普通 push/dispatch/workflow_call 不走此上传分支；正常 GITHUB_TOKEN 主发行不能假定递归触发。当前 v0.5.2 无本轮损坏证据。 |
| Android release variant 锁覆盖、各工具工件摘要等建议 | **保持待核实，不升级确认缺陷** | 看到缺 release configuration 名称不等于已经证明 Gradle 解析失败/漂移；未做依赖解析。Python/Action/runner 的完整工件固定可另列优化，不混入本轮三个主要判断。 |

## F01：尝试用既有锁文件推翻，未成立

真实发行调用是 [release.yml:38](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/release.yml#L38) 至 `:52` → Win/mac reusable jobs；分别在 [release-windows.yml:41](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/release-windows.yml#L41)、[release-macos.yml:39](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/release-macos.yml#L39) 执行 `pip install -r requirements.txt pyinstaller`。root [requirements.txt:2](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/requirements.txt#L2) 至 `:10` 是无版本要求，PyInstaller 单独浮动；POSIX [core-posix.yml:35](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/core-posix.yml#L35) 同样消费 root 清单。已逐段核对三个 workflow，没有 constraints/另一 lock 安装覆盖这个解析结果。

既有反证确实成立于其他图：`services/requirements-windows.lock`、`requirements-dev-windows.lock` 使用具体 `==`，[android.yml:43](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/android.yml#L43)、android-production.yml:58、hall_bootstrap.ps1:16 真实消费后者；[android/app/build.gradle.kts:63](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/android/app/build.gradle.kts#L63) 开启 lockAllConfigurations，gradle.lockfile 有实际锁记录。这些不能反证桌面图已锁：桌面没有消费服务锁，服务锁也没有 PySide6/PyInstaller；Windows 桌面选 Python 3.14，服务锁说明是 Windows Python 3.13，不能直接当成同一兼容解析图。

[nx2android.spec:15](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/packaging/nx2android.spec#L15) 至 `:19` 将当前安装的 capstone/lz4/Pillow/yaml/fontTools/Crypto 等收集入交付物，GUI 也实际 import PySide6（gui/app.py:11–13）；[build_bundle.py:45](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/packaging/build_bundle.py#L45) 调用当前环境 PyInstaller。因此这不是没有进入交付物的闲置 requirements。Windows [build_bootloader.py:30](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/packaging/build_bootloader.py#L30) 至 `:46` 使用当前 PyInstaller 版本、从其 PyPI 元数据获得同次 sdist SHA 再本机编译；它校验本次下载，不把版本或已知摘要锁进源码标签。

进一步反证也不成立：core_tests.py:68–74 记录 Python/平台/工具路径和 source，release_assets.py:80–87 记录产物大小/SHA/source；这些帮助追溯一次结果，不能代替事前锁定整个解析图。规范 [requirements.json:3516](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/product/data/requirements.json#L3516) 明确要求“版本和依赖锁定可重现”；工程07:18禁止浮动依赖。保留 F01，但不以 ZIP 字节可能因时间戳等原因不同为额外确认缺陷，也不承诺加锁后天然 bit-for-bit 一致。

## F02：尝试用其他 main 或最终发行检查推翻，只能限缩影响

Win/mac 的 main `paths` 各在 `:7`，POSIX 在 `:6`，都不包含 root requirements.txt。Android main [android.yml:5](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/android.yml#L5) 不含该路径；production/publish 是手动入口，主发行 [release.yml:4](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/release.yml#L4) 至 `:11` 是 tag/手动入口。七份 workflow 中没有一个默认 main push 能补上仅 root requirements 变化的消费检查。

**真正有效的反证**：[release.yml:60](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/release.yml#L60) 至 `:61` 的 publish 依赖 validate/windows/macos/posix，手动也能补跑。所以只能判 main 日常输入/触发映射漏项，不能判“仅改依赖就可不测试直接正式发行”。原报告对此限定准确。新平台锁文件引入后也应把其真实消费关系加入 paths，不应只修当前一个文件名。

## R01：尝试用主发行、事件判断和本地 hook 推翻，结论仍是条件风险

**主发行保护完整存在**：[release.yml:31](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.github/workflows/release.yml#L31) 至 `:35` 核对 tag/version/notes；`:61` 要求三个构建；`:78–94` prepare、拒绝已存在 release、创建 draft、下载核验、最终公开。[release_assets.py:76](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/packaging/release_assets.py#L76) 至 `:87` 要求两 ZIP 并生成 manifest/checksums，`:121–140` 验证下载字节/资产集合/manifest。CLAUDE.md:24–26 与 ADR0011:21–23 的正式流程因此有代码落实。不能把整条主流程说成无完整性验证。

**但该保护不支配 legacy 分支**：Win/mac 各 `:8–9` 另注册 release published，Win `:57–60` / Mac `:53–56` 在 `event_name == 'release'` 时请求 `gh release upload ...zip --clobber`。该分支只上传当前 ZIP，不调用聚合发布的 prepare/verify-download，也不更新 `release-manifest.json`/`SHA256SUMS.txt`；工作流声明 contents:write。打包器 `build_bundle.py:60–62` 由 git describe/tag 与平台命名，因而有条件与现有附件同名。若远端允许替换且新 bytes 不同，旧的 manifest/checksums 将与新 ZIP 不一致；这是代码允许的条件因果，不是已发生事实。

关键反证限制：

1. **GITHUB_TOKEN 递归说法应推翻。** CLAUDE.md:26、ADR0011:23、docs/releases/README.md:26 明确不能依赖 token 发布事件再触发其他 workflow。普通 release.yml 使用 github.token，不能假定它成功后必然又运行 legacy 上传。
2. **手动 workflow_dispatch 会上传的说法应推翻。** event_name 条件为 release；push、dispatch 或主发行调用 reusable jobs 不满足。风险条件是仓库另外收到 release published 事件，例如人工/UI 或其他获准 API 凭据发布；没有访问远端核实事件/权限/不可变 release 设置。
3. **精准源码/测试可证明 ZIP 不变的说法不成立。** legacy jobs 仍做 core tests 与 bundled CLI，这是有效质量检查；但既没有对比现存受审 SHA，也未锁全部依赖。不能证明重建结果与旧附件 bytes 相同，更没有跨两个独立作业保证同时替换/同时拒绝。
4. **本地 hook 可阻止 Actions 的说法不成立。** [.claude/hooks/release_guard.py:28](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/.claude/hooks/release_guard.py#L28) 至 `:42` 管的是启用该 hook 的本地工具命令；在工作流/打包器没有调用命中。`:35–36` 还保留发布后自动 attach --clobber 的旧提示。它不是 GitHub 资产权限或 Actions 上传前置门槛。
5. **当前 v0.5.2 损坏的推断应排除。** 既有 [release-v0.5.2.json:9](https://github.com/wikigsroom/NsA-core/blob/95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0/docs/hall/verification/release-v0.5.2.json#L9) 至 `:33` 记录四附件的历史公开回读 hash，`:35–48` 记录归档及396文档/媒体审核成功。该记录保留原日期，本轮未重新下载，既不宣称现在损坏，也不把历史通过升级为今天再次验证。

建议仍是统一附件发布入口、撤掉 legacy clobber/旧 hook 提示；或以拒绝同名资产、全套 prepare/draft/readback 明确替代。它是避免误操作的条件性改进，不需要、也不应以实际覆盖公开附件来“验证”风险。

## 搜索、边界与整体结论

读过全部七个 workflow 的事件、实际 pip 输入、checkout/ref、permissions、job needs、artifact 与 gh 命令，root/services requirements 和两个 Windows snapshot、Android Gradle锁调用及锁样例、PyInstaller spec/bootloader/bundle、release_assets、core_tests provenance、CLAUDE/ADR0011/发行流程和本地 hook。检索 constraints/require-hashes/freeze/依赖锁消费及 hook 调用没有发现所述补偿。最初带 shell wildcard 的个别 rg 路径报错后已用明确目录/文件重查，未以报错为缺失依据。

原报告对 F01/F02/R01 的结论、条件和优先级均有充分源码支持，**无需推翻确认项；保持“两个确认配置缺口 + 一个条件性风险”**。NFR-09.01–.03 的全历史操作、浏览器清理与敏感历史提交不在本次独立反证覆盖内，保留原报告 undecidable/未审范围；不凭 CI 配置推定本地使用过虚拟化。Android正式变体锁待核实项不升级为缺陷。需求账本及真实发行/设备/部署验收状态均未更改。
