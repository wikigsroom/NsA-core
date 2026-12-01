> 归档说明：本稿保留独立源码审查/反证的原始判断；最终分类、降级和本轮动态样例以[汇总报告](../../optimization-review-2026-12-02.zh-CN.md)及同目录反证为准。规范与验收状态未因本稿改变。

# NFR-09 单项源码审查

审查日期：2026-12-02。源码基线：`95fe7a1ce8e6cc6a0e4abddefaa6a30555a1b2b0`。只读本地源码、规范、锁文件及已有记录；未执行依赖解析、测试、构建、发行、GitHub API、手机/USB、部署、虚拟化或浏览器，也未读取私人游戏输入、凭据值或设备配置。只写本报告，不更改程序和验收记录。

## 规范与逐条判定

读取 `docs/product/data/requirements.json` 的 NFR-09，逐字规则亦见 `docs/product/产品需求细则.md:1457-1468`。对应工程约束包括 `docs/engineering/07-build-release-operations.md:7-23` 的本地路径、工具链/依赖版本摘要与独立产物身份，以及 `08-quality-governance.md:11-27,41,95-97` 的变更追踪和证据边界。根 AGENTS/CLAUDE 及 ADR 0011 已核对。

| 细则与原文 | 判定 | 源码支持与实际边界 |
|---|---|---|
| NFR-09.01：所有工程、缓存、构建和文档位于游戏移植目录，禁止调度本地 Docker/WSL/虚拟机/模拟器。 | partial；已读入口支持，历史执行不可由源码完整判定 | `devtools/hall_bootstrap.ps1:3-16` 把 venv、pip、TEMP/TMP 放任务目录；`hall.ps1:3-13` 设置 task-local Gradle/Android/TEMP，`hall_setup.py:12-58` 下载/复制到项目 tools；打包器验证输出/work 解析后不越过 checkout（build_bundle:35-40，build_bootloader:31-34）。受查脚本/工作流未发现启动本地 Docker/WSL/模拟器命令。不能凭这一范围证明所有历史进程/外部调用与缓存都遵守路径；远端 GitHub hosted Linux/macOS 构建也不能误算成本地虚拟化违规。 |
| NFR-09.02：USB 真机用于设备验证；浏览器工作结束关闭不需要的标签。 | partial；USB 源码支持，浏览器清理行为 undecidable | `hall_device.py:16-20` 枚举授权设备、排除 emulator-、要求唯一设备；`:28-47` 用选择设备执行安装/实际截图录屏，保存于 ignored 私有根。Android CI `android.yml:65` 明示不做 USB/模拟器验收，正式交付门槛要求 physical_device 类型和精确 APK hash（hall_acceptance:21-34,45-50）。源码不能证明过去浏览器标签是否已关闭，也不能把 CI 编译当作真机测试；本轮完全未启动浏览器或访问设备。 |
| NFR-09.03：只提交本任务文件到 wikigsroom/NsA-core，保留其他工作改动，禁止混入密钥与游戏输入。 | partial；目的地与已读发行保护支持，未审全历史提交 | `AGENTS.md:5-9` 固定远端/主分支/显式目的地并要求保留其他改动；所有七个 workflow 中实际发行命令显式指定 wikigsroom/NsA-core。`.gitignore:16-24,32-51` 排除已知密钥、游戏、设备配置和本地生成物；build_bundle 只复制 tracked 引擎/文档，release_assets:53-68 检查私有路径和文件类型。正式 Android 使用独立受审输入/许可 allowlist 与凭据环境引用。未遍历全部 Git 历史或执行内容级秘密扫描，因此不宣称“从未混入任何敏感内容/无关提交”；本轮只新增本报告。 |
| NFR-09.04：每个变更给需求/规则/契约/测试证据关联；版本和依赖锁定可重现，保留上游来源。 | partial，且桌面依赖锁定子要求有明确矛盾 | 有需求/契约/验收账本及独立 App/core/content/ABI 身份、Android/服务锁与正式发行校验链；上游来源与许可保留。F01 确认公开桌面构建和 POSIX 检查实际使用未锁定依赖；F02 确认仅改 root requirements 不自动触发对应 main 检查。R01 是有条件的发行附件替换风险，不是当前发行已损坏。每个历史变更的逐项证据链没有在本次完整审计。 |

当前 `docs/hall/data/requirement-acceptance.json:3086-3116` 四条仍为 `unverified_current_candidate`、evidence=[]，本报告不将其改为通过。NFR-09 为 P0 需求，不代表下面每个缺陷都是 P0 严重性。

## F01 — 正式桌面构建实际消费浮动依赖，版本身份不能固定完整输入

**确认问题；建议 P2；影响 NFR-09.04。** 源码置信度高，未进行第二次构建比较。

实际链为 `release.yml:38-52` 调用 Windows/macOS reusable workflow；Windows `release-windows.yml:41`、macOS `release-macos.yml:39` 执行 `python -m pip install -r requirements.txt pyinstaller`；POSIX 必需验证在 `core-posix.yml:35` 消费同一 root requirements。

`requirements.txt:2-10` 对 lz4、capstone、pillow、fonttools、pyyaml、pycryptodome、PySide6 和条件 backports.zstd 均没有 == 版本/约束文件，单独 pyinstaller 也未锁版本。实际打包 spec `packaging/nx2android.spec:15-19` 会收集这些已安装模块/二进制，因此这是进入交付物的真实依赖输入，不是无关开发工具。相同 tag 在未来重新解析可选取不同依赖版本；即使每次测试均通过，也不能据此声称输入锁定可重现。

Windows 还在 `build_bootloader.py:30-46` 读取当前安装的 PyInstaller 版本，访问对应 PyPI sdist，用同次 PyPI 元数据提供的 SHA-256 校验后以本机工具重编，再覆盖这个 Python 环境的 launcher。该校验支持传输完整性和“确实本机编译”的 marker，但版本由未锁 pip 解析决定，sdist 预期摘要未固定进该 tag 的 lock。脚本不是固定 PyInstaller 版本的补偿机制。

**主动反证。** 服务端确实存在 `services/requirements-windows.lock`、`requirements-dev-windows.lock`，均列具体 == 版本；`hall_bootstrap.ps1:16`、`android.yml:43`、`android-production.yml:58` 真实消费 dev Windows lock。它们不是桌面 workflow 的输入，未发现桌面 pip 命令附加 constraints 或随后记录并锁定全套冻结依赖。不能把本问题推广为“全仓库没有锁”。

Android `build.gradle.kts:2-5` 固定 AGP 8.13.2/Kotlin 2.2.21；app:63 开启 lockAllConfigurations，依赖显式版本/BOM（:78-102）及 `android/app/gradle.lockfile` 都存在。Python/Java 的 minor/major、Actions 的 vN 和 hosted runner 标签仍非精确补丁/不可变摘要，但这作为进一步输入可追溯优化，主要确认缺口已经由未锁 root 依赖成立。**固定版本不自动等于 ZIP/二进制字节完全可重复**：本次不声称已经做过 bit-for-bit reproducibility 试验，锁全依赖也不应先承诺该结果。

**后果。** 新版本依赖/构建器变化可使相同源码的 authoring 可执行内容、Qt 依赖或打包行为不同，排障与回退无法只由 tag 重建完整环境。这里没有证据表明 v0.5.2 的已审附件错误，也没有实际运行重建。

**最小修正/验证建议（未执行）。** 给 Windows/macOS/POSIX 分别固定兼容 Python 版本和全套依赖解析结果，包含 PyInstaller/相关 hooks、Qt 与传递依赖；发布前只从相应锁/约束安装。登记实际环境清单/锁摘要/工具链版本，绑定发布 manifest 或 provenance。以隔离的干净环境验证锁完整性，再按约定选择功能可重建或字节可重现目标，不用安装“最新版”来重做旧 tag。

## F02 — root requirements 的单独变更遗漏日常 main 检查触发

**确认问题；建议 P2；影响 NFR-09.04 的变更与验证关联。** 未触发任何实际 CI。

三个真正消费 root requirements 的工作流都设置 main push paths：

| 消费位置 | main paths 定义 | 缺失输入 |
|---|---|---|
| `release-windows.yml:41` | 同文件 `:5-7` | root `requirements.txt` |
| `release-macos.yml:39` | 同文件 `:5-7` | root `requirements.txt` |
| `core-posix.yml:35` | 同文件 `:4-6` | root `requirements.txt` |

全七份工作流检查后，`android.yml:5` 仅覆盖 android、指定 nxnative/devtools/services/contracts 等路径；production/publish 只支持 workflow_dispatch；release.yml:4-11 是 tag push/手动，并无另一个覆盖 root requirements 的日常 main push 入口。因而 **只修改 root requirements.txt 的 main push 不在现有这些路径条件内**，不会自动开始对应的三平台检查。

**主动反证。** 最终 tag 驱动的 `release.yml:20-61` 仍强制三平台通过才 publish；workflow_dispatch 也允许明确补跑。因此它不是“依赖变更可以完全绕过最终正式发行测试”，而是开发阶段的消费输入/触发路由不完整：要到其他相关路径变化、手动或打 tag 才检验。现有 tests/**、packaging/** 等触发不能覆盖只有 requirements 变化的情形。

**最小建议（未执行）。** 将实际消费的 root requirements/新平台 lock 文件列入对应 paths，保持测试矩阵与构建输入同步；可用静态规则断言本仓 workflow 中直接 `-r`/constraints 输入都被日常触发路径或明确全量调用涵盖。无需触发真实发行或上传来验证这项配置。

## R01 — legacy release-event 直接上传仍可绕过受审 manifest 链

**条件性风险；建议 P2；不是当前发行损坏或已复现替换。** 以下代码关系确定，事件投递、权限、仓库设置和远端附件状态未外部核实。

**正常正式路径应予保留。** `release.yml:21-36` → `release_assets.validate_tag:21-36` 核对 annotated tag、porter 版本、HEAD、无 tracked 修改和双语 notes；三个必需构建成功后，`:78-94` inspect/prepare、拒绝已存在 release、先 draft、回读、verify-download、最后公开。`release_assets.py:76-87` 为两个 ZIP 记录字节/摘要、生成 release-manifest 和覆盖 ZIP+manifest 的 SHA256SUMS；`:121-140` 拒绝 hash、资产集合与 manifest 不符。`:91-117,151-159` 将完整文档/媒体字节绑定 audited tag。不能说现有正式总流程没有 manifest/hash/draft/readback。

**仍存在另一条代码入口。** Windows/macOS workflow 除 workflow_call 外还声明 `release: types:[published]`（各文件 :8-9）。在 `github.event_name == 'release'` 条件成立、前置构建/测试完成且 token 有相应权限时，Windows `:57-60`、Mac `:53-56` 直接 `gh release upload ...zip --clobber --repo wikigsroom/NsA-core`，明确请求覆盖同名附件。该分支没有调用 validate-tag、prepare/verify-download，没有既有 release 拒绝步骤，也没有同步更新或回读 release-manifest.json/SHA256SUMS.txt。不能用 release.yml 的 existing-release 拒绝来保护没有经过它的这个入口。

打包文件名由 `build_bundle.py:60-62` 的 git describe + 平台构成；如果平台为已审标签提供相同 tag checkout，构建产物名就可能与同标签已存在 ZIP 相同。若生成字节不同且覆盖获准执行，旧 manifest/checksums 保持旧 hash，发布附件和受审记录不再相符。即使当次字节恰好相同，也没有源码检查证明相同；另一个平台失败时还可能形成只替换一个平台的状态。这里陈述的是条件因果，不是已经观察到一次远端故障。

**明确尝试推翻/限缩：**

1. **默认 GITHUB_TOKEN 是否必然递归触发此分支？不作此假设。** `CLAUDE.md:26` 明确说 token-created release event 不能依赖触发其他 workflow；ADR 0011:23 也说明该限制。正常 release.yml 用 github.token（:65-66），不能把它发布后必然重复重建覆盖当作事实。
2. **workflow_dispatch 是否会上传？不会。** 分支检查 event_name 为 release；普通 dispatch/push/workflow_call 只生成 Actions artifact，不进入这些直接上传行。风险仅在仓库确实收到符合条件的 release:published 事件，例如 UI/另一被授权 API 凭据发布或其他平台允许的独立 release 事件路径；具体投递机制未联网核实。
3. **CI 成功/精准源码是否等于附件不变？不等于。** 两个 legacy jobs 仍跑 core tests 和 bundled CLI（Win:44,52-54，Mac:40,48-50），这是有效检查；但不比较现存受审 hash，也没有锁全部依赖，不能反证新的 ZIP 字节与旧 manifest 相同。
4. **本地 hook 是否禁止 Actions 覆盖？不会。** `.claude/hooks/release_guard.py:28-42` 校验本地 release 命令目的地和手工 ZIP；其 :35-36 还保留“发布后两平台自动 --clobber”的旧提示，与当前总流程约束不一致。该 hook 只对启用它的客户端调用有效，没有在 Actions 上传前运行；不能当作远端不可变保护。
5. **当前 v0.5.2 是否已坏？本审查未发现也未检验这种事实。** 本地 `docs/releases/v0.5.2.md:51-58` 及 `docs/hall/verification/release-v0.5.2.json` 保留历史公开回读成功；不得以这项入口风险否定其已记录结果。

**最小建议（未执行）。** 统一公开附件的唯一发布入口：保留 reusable CI 构建和 artifact，移除 legacy release-event 的直接 clobber；同时修正旧 hook 提示。如果业务必须允许手动 release 事件，改为拒绝已存在同名附件/manifest，且先完成全套准备、manifest/hash 绑定与 draft/readback，修复产物走新 patch tag。静态验证应断言正式附件上传不使用 clobber，也不存在未受审旁路；不需要为检查风险去覆盖任何线上附件。

## 已实现的版本、来源与交付绑定

- `porter/__init__.py:3` 是工具版本 0.5.2；`android/version.properties:1-2` 是 Android code2/name0.2.0；ABI、Room schema、内容 release 与原生 revision 分开，符合 `CLAUDE.md:23` / ADR 0011:11，**两者版本号不同不是缺陷**。`docs/hall/development-round-2026-12-01.md:9-11` 也记录独立身份和生成输入隔离。
- Android Gradle app:13,26-27 消费统一版本文件；`hall_native.py:26-31` 在采集前验证库内真实 compiled identity，`:38-52` 绑定 app version、slot 和库hash；`hall_verify_apk.py:68-88,96-119` 核对打包 registry、实际 ELF 身份、包名/版本/签名、APK hash 和来源记录。不能以记录中 Android source 与复用 native source 不同就判伪造；应检查其真实编译身份。
- 生产输入 `hall_distribution.py:24-75` 核对 public scope、版本、registry/trust摘要、明确原生许可 allowlist、已编译身份、输入文件集合；`:79-96` 在独立 ignored 根拒绝覆盖已存在 staging。production workflow:69-83 仅上传三条明确受审路径并清临时 keystore；没有输出秘密值，本轮也没有读取它们。
- `packaging/android_release.py:16-32` 调用 `hall_acceptance.check_release`，对照精确APK、ledger source/public/application，再生成独立 Android manifest/checksum；android-publish:51-68 检查成功受保护构建、普通 core release，上传不含 --clobber，然后回读匹配 Android hash。它是单独受门槛限制的 Android 附件流程，不能因桌面风险就称它绕过真机门槛。
- `hall_acceptance.py:16-50` 要求完整稳定交付ID、90需求及全部P0细则与证据hash，设备/部署类型及精确APK；`core_tests.py:63-93` 记录源码、diff摘要、工具、已执行/跳过案例和失败。这些支持追踪，但未自动证明每一个历史提交都具备规则/契约/测试关联，不能用已有账本的存在代替全部规则验收。
- `README.md:198-202` / 中文 :200-202 明确 NsA-core main、shirai91/nx2android、seedds/nxnative，保留 nxnative/LICENSE 和原创2048许可；`build_bundle.py:46-59` 携带 tracked 上游树、许可和完整文档。未进行第三方全成分法律/许可充分性审计，源码引用也不等于每个依赖已完整生成SBOM。

## 仅待核实/后续优化

1. **Android release 锁覆盖。** app:63 启用所有 configuration 锁；已读 `android/app/gradle.lockfile` 共220行，解析条目右侧名称得到39种 configuration，含 debug/candidate，无包含 release 的名称。正式 workflow 用 testReleaseUnitTest/lintRelease/assembleRelease（production:64）。这提示应独立核对正式变体锁状态；**本次未运行 Gradle解析，也未确认其实际 fallback/默认锁模式行为，故不判“正式依赖已漂移/构建一定失败”**。
2. **完整输入摘要。** Python Windows lock 已版本固定但没有轮子hash；Gradle 版本固定且下载时校验同源 checksum（hall_setup:29-37）；SDK/NDK固定包标识，但 hosted image、Python补丁、工具包、Action tags 等仍可变化。后续应明确复现目标、固定并登记实际工具/依赖工件摘要；不是本轮再扩大为已发生供应链问题。
3. **每变更映射。** 契约/规范校验器与 ledger 路径存在，工程08:23-27规定PR需关联需求与验证；本次没有逐一追踪全部Git历史提交、PR或每个代码分支，也不通过本地源码声称全部历史操作已满足规则。

## 搜索范围和未执行边界

实际阅读了所有七份 `.github/workflows/*.yml`、root/services requirements及Windows locks、Android Gradle版本/依赖/lock、build_bundle/build_bootloader/spec、release_assets/android_release、hall_bootstrap/hall/ci_sdk/setup、native采集与APK/production输入/验收检查的实际调用、release guard、root指令与忽略规则、对应工程规范、ADR0011、既有release说明/追踪记录和 release asset 测试体。核对了 paths 与实际 `pip -r` 消费关系、workflow_call/dispatch/release分支、manifest/hash读回和实际版本来源；不是只按函数名或关键词判定。

未执行/未检查：没有依赖安装/解析、测试、重建重复性实验、workflow触发或远端设置查询；没有外部核实GitHub release事件/token权限/不可变Release设置；没有读实际秘密、设备序号、私人游戏/存档，没有审核全Git历史的敏感数据和无关改动。未重新下载当前发行附件，历史已验证记录保留原日期/身份，不被本报告升级或推翻。所有未验收状态保持原样。
