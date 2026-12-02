# NFR-01 — Interactive startup and catalogue performance

> 大厅在参考机有缓存时冷启动到可交互的 p95 目标不超过 3 秒；网络请求不能阻塞主线程。正式目录第一页正常网络下可见内容的 p95 目标不超过 2 秒，服务端响应与网络时间分别记录。
> — `docs/product/产品需求细则.md:L1331`; rules `L1337-L1340`.

**Verdict: partial; confidence: high for the source findings.** Reviewed commit: `98f2921d03681ce39f196d0c61ed43a18104cd3e`. Neither physical p95 target is established or disproved. AC-N01, T-22 and `not_accepted` remain unchanged.

| Rule | Exact text | Source verdict |
| --- | --- | --- |
| NFR-01.01 | 参考机缓存冷启动到可交互 p95≤3s；目录首屏正常网络 p95≤2s，分别记录网络和服务耗时。 | partial — F1 |
| NFR-01.02 | 性能测试注明样本数、冷热状态、网络与设备；缺少参考机和足够样本时不宣称达标。 | implemented for present reporting discipline; sampling unverified |
| NFR-01.03 | UI 主线程不得执行包校验、解包、长网络或同步 Vulkan 探测。 | implemented on traced paths |
| NFR-01.04 | 分页、惰性图片和尺寸匹配解码，进入游戏前释放无用大图和动画。 | partial — F2 |

The corresponding machine rules are `docs/product/data/requirements.json:L3181-L3194`. Engineering `08-quality-governance.md:L74-L75` defines desktop tap → interactive cached hall and request → operable first page, requiring at least 30 independent samples each; AC-N01 reiterates this at `开发计划与验收矩阵.md:L160`. Current coverage explicitly withholds p95 acceptance (`docs/hall/requirement-coverage.md:L99`), supporting rule .02 without certifying a measurement campaign.

**Paths and existing controls.** `HallApplication.kt:L13-L20` lazily supplies the repository. `MainActivity.kt:L95-L108` creates the model and composition; model initialization runs through `perform` on IO (`L45-L58`). Repository initialization starts asynchronous capabilities, restores bound cache, reconciles recovery, then sets `ready` (`HallRepository.kt:L107-L175`). The UI displays recovery until that flag and then exposes hall/navigation (`HallApp.kt:L206-L246`). Cached startup does not await catalogue HTTP: the cached branch launches policy refresh separately (`MainActivity.kt:L53-L55`). Recovery scans remain awaited; their elapsed cost is an open measurement question, not a demonstrated threshold failure.

Catalogue refresh and HTTP/body reading execute on IO (`HallRepository.kt:L180-L231`; `Api.kt:L131-L156`). Launch validation runs on IO (`SessionController.kt:L202-L246`), transfer/install work enters IO (`TransferRunner.kt:L30-L35,L258`), and native-library hashing runs in the preparation thread (`GameProcessService.kt:L48-L57`; `PreparedNativeLibrary.kt:L29-L42`). Vulkan instance/device queries (`bootstrap.c:L151-L170`) run through `DeviceCapabilities.kt:L28-L45`'s daemon thread; `read` merely returns base/captured fields (`L51-L60`). These controls refute a synchronous-main-thread probe finding.

**NFR-01-F1 · P2 · validation_gap — end-to-end timing is missing.** Trigger: attempt AC-N01 using the existing diagnostic timing. `Api.kt:L132-L146` stores only the latest catalogue HTTP elapsed time and optional parsed `Server-Timing` value. Server middleware measures its own request handling (`services/catalog/app.py:L709-L728`); its five-minute, process-local sample count/p95 is labelled server timing (`L513-L526`). Diagnostics copy that single client record (`HallApp.kt:L875-L880`). Client elapsed and server duration are distinct, useful observations, but client elapsed includes local setup and body reading; their difference is not an isolated network measurement.

The timer stops before compatibility evaluation, persistence, composition and visible interaction (`HallRepository.kt:L203-L225`). There is no cached-hall interaction endpoint or correlated request-to-visible endpoint. Consequently these records cannot answer the required p95 questions. Add those endpoints and correlated samples, keeping transport, server and post-response/UI intervals distinguishable. Future validation: at least 30 independent reference-device samples per specified cache/network condition, recording environment, failures and percentile calculation. No performance failure is inferred here.

**NFR-01-F2 · P2 · code_gap — search images are not loaded by viewport.** Trigger: search with multiple matching pages, select a matching status filter and repeatedly load more. The repository requests 24 entries, accumulates prior pages and persists the aggregate (`HallRepository.kt:L202-L225`). Search iterates every accumulated result (`HallApp.kt:L286-L294`) inside `ScrollPage`, a regular scrolling Column (`L585`); each row creates `Cover`/`AsyncImage` (`L685,L618-L625`). Offscreen rows therefore create image consumers and composition work as loaded pages grow, violating .04's lazy-image requirement.

Controls limit the claim: discovery/library use lazy lists; server pages cap at 50 (`services/catalog/app.py:L278`), and snapshots default to 10,000 entries/16 MiB with admission checks (`config.py:L53-L56`; `catalogue_query.py:L103-L105`). This is bounded accumulation, not evidence of OOM or current-device slowness. Replace search with keyed lazy items and preserve restoration. Future validation should compare composed rows/image requests at 24/240/1,000 loaded results. Cover frames supply bounded dimensions; handoff disables covers and clears memory cache before opening the game (`HallApp.kt:L122-L126,L203`; `SessionController.kt:L256-L264`). Actual decoder sizes and retained screenshot painters remain unverified.

**Searches and limits.** Exact searches/results are in the JSON: timing symbols found only HTTP/server/session diagnostics; hall/first-visible timing-marker searches returned zero hits. Rendering searches located the eager branch and its lazy siblings. No tests, builds, devices/ADB, browser, deployment, virtualization or private game/credential reads were performed. Only this requirement's two review files were written.
