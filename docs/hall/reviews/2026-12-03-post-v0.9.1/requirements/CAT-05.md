# CAT-05 — Exact compatibility and measurement freshness

> 本机状态至少区分“已验证可玩、实验运行、未验证、不支持、需要更新 App”；必须绑定内容版本、运行模块、驱动与设备条件，而非只按手机品牌判断。
> — `docs/product/产品需求细则.md:L220-L233`

**Verdict: partial; confidence: high.** Reviewed source `98f2921d03681ce39f196d0c61ed43a18104cd3e`, using the assigned `docs/hall/reviews/2026-12-03-post-v0.9.1/inputs/requirements/CAT-05.json`. This is a source review; `not_accepted`, AC-C03 and CON-14 remain unchanged. No tests, device operations, deployment or application changes were performed.

## Four rules

| Rule and exact specification | Verdict | Enforcement |
| --- | --- | --- |
| CAT-05.01: 兼容结果最少区分 verified、experimental、unverified、unsupported、app_update_required。 | implemented | `domain.schema.json:L53-L61`; `services/catalog/app.py:L159-L177`; `HallApp.kt:L694-L696` |
| CAT-05.02: 结果绑定 release、App 构建、模块、驱动、GPU/系统及能力条件，不能只按手机品牌判定。 | implemented | `services/catalog/compatibility.py:L49-L72`; `Trust.kt:L89-L128`; `DeviceCapabilities.kt:L51-L59` |
| CAT-05.03: 未命中规则默认 unverified；服务结果仍由本地硬能力检查覆盖，二者冲突保守处理。 | implemented | `app.py:L159-L177`; `HallRepository.kt:L257-L283,L318-L327,L416-L443` |
| CAT-05.04: 证据失效或设备条件改变后重新判定；详情可查看限制及最近验证范围。 | partial | Identity invalidation and evidence disclosure exist, but completed probes do not invalidate existing results: CAT-05-F1. |

Kotlin filenames above resolve under `android/app/src/main/java/org/nsa/hall/`, with `Trust.kt` in `security/`, `HallRepository.kt` and `DeviceCapabilities.kt` in `data/`, and `HallApp.kt` in `ui/`; the schema is `docs/engineering/contracts/domain.schema.json`.

## Enforcement and paths walked

The actual OpenAPI routes enter the shared request parser and schema validator before dispatch (`services/catalog/app.py:L741-L758,L836-L839`). Evaluation stores an installation-owned, one-hour context. Download admission checks its owner, expiry, release membership, APK version/hash and registry identity, recomputes compatibility, and admits experimental/unverified combinations only with internal scope and explicit consent (`L300-L330`). A declared device profile grants no content authority; visibility and exact manifest/object identity are checked independently (`L317-L335`). This implements the separation required by `docs/engineering/06-services-api.md:L55-L61`.

Server precedence is App update, minimum capability failure, blocked release, then matching evidence or unverified. `evidence_for` joins the precise release, APK hash/version, registry hash, runtime fingerprint, approved slot/driver ID and digest, and normalized API/ABI/GPU/system-driver/page/RAM/Vulkan/features. It prefers matching verified evidence, otherwise the newest matching experimental record; failed records do not independently revoke a prior proof (`compatibility.py:L8-L17,L49-L72`; `db.py:L126-L127`). CAT-05 supplies no separate failed-record supersession rule, so that behavior is recorded without an additional finding.

Content is tied to registered release/build facts and archive/index hashes (`services/worker/main.py:L73-L89`). Android hashes the installed APK and registry, verifies execution libraries, and checks module IDs, profile, shader versions and approved drivers (`Trust.kt:L89-L128`). Both catalogue refresh and detail evaluation call `localSupport`, which applies block/runtime/minimum checks over server labels (`HallRepository.kt:L203-L210,L233-L283`). Download workers obtain fresh evaluation through `grant`; launch follows `SessionController.kt:L203-L214` into signed installed-manifest, slot and current minimum-capability checks (`HallRepository.kt:L416-L443`). An installed predecessor cannot borrow a newer release's proof (`security/CompatibilityCache.kt:L20-L24`).

GPU probing runs off-thread. Live `read()` uses only in-process graphics plus current base facts, hashing the native driver marker with `Build.FINGERPRINT`; persisted `latest` captures are separate records (`DeviceCapabilities.kt:L20-L60`; `android/app/src/main/cpp/bootstrap.c:L151-L193`). S20 labels capture App, OS, time and status and explicitly calls the record historical (`HallApp.kt:L502-L517`). Public evidence exposes server recording time, applicable capability, test duration/scene and input/save results; S03 displays those with limitations and evidence ID (`compatibility.py:L24-L32`; `HallApp.kt:L703-L725`). Verified evidence creation additionally enforces exact identities and performance/input/save thresholds (`app.py:L568-L579`; schema `L1329-L1388`).

## CAT-05-F1 — P2 · implementation gap

**Trigger:** Load a verified catalogue after a successful probe, then use S20's retry. If that completed attempt fails, `DeviceCapabilities.kt:L39-L44` replaces live graphics with `{}` and publishes `failed`. Already loaded catalogue/detail JSON retains its earlier verified label. The only probe-state consumer updates the capture UI; neither the detail effect (`HallApp.kt:L197-L200`) nor repository cache invalidation observes measurement completion. Cache identity is checked only in first initialization, after the initialized early return (`HallRepository.kt:L116-L140`).

**Consequence:** The current support label can contradict the newest measurement until refresh/reopening. Initial pending probing alone is not a defect. Manual catalogue refresh and reopening detail re-evaluate; fresh grant and launch minimum checks prevent this display issue from establishing runtime admission.

**Recommendation:** On each terminal probe result, compare execution identity, invalidate catalogue/detail proof, and re-evaluate the current selection while preserving search/navigation state. **Validation proposed, not run:** exercise a delayed completion and successful-to-failed retry; assert old proof disappears and admission remains conservative before any network refresh completes.

## Searches and limits

Sweeps covered `probeState`, `capability-capture`, `compatibility-cache-identity`, `localSupport`, `meetsMinimum`, `evidence_for`, `runtime_bindings`, and all `DeviceCapabilities.record/read` callers in production Kotlin/Python. Only initialization writes the cache identity; no completion observer was found. Existing `CompatibilityCacheTest.kt` was read and covers identity changes and predecessor isolation, not asynchronous completion. Native timing and physical acceptance were not checked; their absence is not a code finding. No absolute evidence expiry beyond context lifetime is specified here.
