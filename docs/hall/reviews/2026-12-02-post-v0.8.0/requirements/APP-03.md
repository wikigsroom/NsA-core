> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## APP-03 — First-use capability collection and bounded graphics probing

> "首次启动执行轻量能力采集并保留结果；昂贵图形探测以受控任务执行。主界面可先显示，不因探测长时间白屏。"
> — `docs/product/产品需求细则.md:L57-L70`; `docs/product/data/requirements.json:L85-L103`

**Verdict:** partial · confidence: high · source revision: `e0de62874c0b531a95901fbffb4ae9bc220d6264`

**What this demands of an implementation:** collect only relevant device capabilities, represent missing measurements conservatively, make the local library/actions available independently of a bounded expensive Vulkan probe, retain a dated App/OS-bound measurement record, and invalidate affected compatibility after execution conditions change.

This is a source review of APP-03 only. It is not Android acceptance. ADR 0003 and ADR 0013–0015 take precedence over historical implementation-state prose. Public scope remains exactly original MIT 2048/Fifteen; private BotW is experimental. No test, build, benchmark, network/browser/device operation or state-changing probe was run.

| Rule | Verdict | Candidate |
|---|---|---|
| APP-03.01 | implemented, high confidence | none |
| APP-03.02 | implemented, medium confidence; machine missing-value semantics | none |
| APP-03.03 | partial, high confidence | APP-03-F1 |
| APP-03.04 | partial, high confidence | APP-03-F2 |

Existing OPT-15/38 exact evidence/cache binding, OPT-39 local admission overrides, and OPT-40 block separation are present. OPT-25's scrollable welcome and OPT-50/51's runtime handoff improvements do not remove the earlier capability/readiness dependency. Other OPT-01–56 repairs are outside this requirement and are not reported again.

---

## APP-03.01 — Relevant collection only

> "基础采集只含 API、ABI、内存档位、GPU/驱动能力及页面大小，不收集 IMEI、通讯录或广告标识。"
> — `docs/product/产品需求细则.md:L65`; `docs/product/data/requirements.json:L90-L91`

**Verdict:** implemented · confidence: high

**What this demands of an implementation:** the first-use collector must read only the listed capability categories and must not collect personal device/contact/advertising identifiers.

**Where enforcement lives:** `DeviceCapabilities.kt:L19-L30` constructs API, ABI, page size, RAM, GPU family, system-driver digest, Vulkan version and features. ABI falls back to `unknown`. `bootstrap.c:L120-L164` opens the system Vulkan loader and reads physical-device properties/features, then destroys the instance and closes the library. It does not load a game slot or create a logical GPU device. Exact RAM bytes and the driver marker plus Android build fingerprint are the later ADR 0003 minimum/binding contract (`0003-windows-build-and-device-capabilities.md:L13-L24`), not unrelated identifiers.

**Paths walked:**

- `MainActivity.onCreate` → `HallViewModel.init/initialize/perform` → IO `HallRepository.initialize:L117` → `capability:L288` → `DeviceCapabilities.read` → lazy `nativeProbe`.
- `HallApp` S20 (`HallApp.kt:L343-L348`) displays manufacturer/model and Android release separately; these values are not added to the capability collection payload.
- Actual manifest permissions `AndroidManifest.xml:L2-L9` contain no phone/contact/advertising permission.

**Searched:**

- Pattern `IMEI|imei|TelephonyManager|READ_PHONE_STATE|READ_CONTACTS|ContactsContract|AdvertisingId|AD_ID`, scope `android/app/src/main`: **0 hits**, rg exit 1.
- Pattern `DeviceCapabilities|nativeProbe|vkCreateInstance|vkEnumeratePhysicalDevices`, scope `android` excluding build/.gradle: collector, JNI implementation and DeviceContractTest only. Both collector bodies were read.

**How the verdict was reached:** the enumerated payload and actual native probe are within capability scope, and the prohibited collection APIs/permissions were not found. No claim is made about auditing every external SDK or vendor driver.

**Open questions / limits:** Android/framework/driver internals were not independently read or exercised; native cost and physical privacy behavior were not measured. `DeviceContractTest.kt:L14-L26` checks actual packaged wire types when run, but was only read here.

---

## APP-03.02 — Unknown measurements do not satisfy formal admission

> "读不到某项时标记 unknown，正式兼容判定不把 unknown 当作满足。"
> — `docs/product/产品需求细则.md:L66`; `docs/product/data/requirements.json:L94-L95`

**Verdict:** implemented · confidence: medium

**What this demands of an implementation:** an unavailable value must remain unknown, and unknown data cannot substitute for a declared release requirement or exact formal evidence.

**Where enforcement lives:**

- `DeviceCapabilities.kt:L13-L30`: native load/probe failure becomes an empty graphics object. ABI has a literal `unknown` fallback. Other optional measurements remain absent.
- The machine `Capability` DTO (`domain.schema.json:L454-L506`) requires API/ABI and permits absent optional measurements. This verdict interprets that absence as unknown; it does not require a literal string where the schema expects a hash, number or array.
- `Capability.kt:L5-L27` rejects missing/different declared page/GPU/driver requirements, absent/insufficient RAM, absent/malformed/unknown Vulkan and missing required feature members.
- `services/catalog/capability.py:L5-L22` applies corresponding checks. `compatibility.py:L49-L72` requires exact APK/version/registry/runtime/driver and capability scope; required recorded core fields cannot be missing. Optional absence is not a wildcard (`L12-L17`), consistent with ADR 0015.
- `app.py:L289-L296` re-evaluates a bound capability context before a formal download and requires verified evidence. Internal experimental consent has a separate authorization condition.

**Paths walked:**

- Browse refresh/detail → compatibility context → service evaluate → local `localSupport` (`HallRepository.kt:L194-L198,L220-L264`).
- Download grant → `compatibilityContext` → `evaluateCompatibility` → `createDownloadSession` (`HallRepository.kt:L283-L291`; `app.py:L266-L296`).
- Installed validation and launch preflight → the same `meetsMinimum` (`HallRepository.kt:L392-L418`).
- Service `compatibility:L151-L169` → `evidence_for` → `related_rows` (`db.py:L123-L124`) and `Record.data:L40-L41`; the actual lookup cannot relax the equality guards.
- Read `CapabilityTest.kt:L8-L23`, `DeviceContractTest.kt:L11-L27`, `services/tests/test_capability.py:L5-L19` and `test_consistent_recovery_round.py:L87-L124` as coverage definitions.

**Searched:**

- Pattern `\.initialize\(|fun initialize|DeviceCapabilities\.read|fun capability|compatibilityContext\(|meetsMinimum\(`, scope `android/app/src/main/java/*.kt`: actual capability/admission callers at `HallRepository.kt:L194,L224,L262,L283,L288,L290,L401,L418`; initialization callers listed under rule .03.
- Pattern `meets_minimum|evidence_for|capability_scope|capability_context|DeviceCapability|class.*Capabilit`, scope `services/catalog`, `services/tests`, OpenAPI: located the real service minimum/evidence/evaluation/download chain, which was read.
- Pattern `compatibilityCacheIdentity|invalidateCachedCompatibility|DeviceCapabilities|nativeProbe|probe_state|measured_at|capabilit`, scope Android test/androidTest: missing/unknown and cache-identity tests found; no injected probe timeout or capture-persistence tests found.

**How the verdict was reached:** returned missing optional measurements fail their declared requirements and cannot acquire exact formal evidence. This is not an absence of guards. Unknown state persistence is separately deficient under .04.

**Open questions / limits:** no sysconf/getMemoryInfo fault, native fatal error or blocked JNI call was injected. S20 does not currently display each missing GPU/driver field as a visible unknown label (`HallApp.kt:L343-L348`); this verdict is the machine representation/admission property, not acceptance of every S20 wording/detail. A literal-label interpretation is not raised as a separate cosmetic finding. Tests were not rerun.

---

## APP-03.03 — A bounded probe independent of local actions

> "耗时 Vulkan 探测在有截止时间的后台任务执行；界面先提供本地库及可操作入口。"
> — `docs/product/产品需求细则.md:L67`; `docs/product/data/requirements.json:L98-L99`

**Verdict:** partial · confidence: high

**What this demands of an implementation:** the expensive graphics probe needs a deadline and its completion must not be a prerequisite for safe library browsing/entry actions.

**Where enforcement lives:**

```kotlin
// MainActivity.kt:L44-L57: initialize is run through perform -> Dispatchers.IO.
// HallRepository.kt:L99-L118:
suspend fun initialize(transferDelivery: Boolean = false) = withContext(Dispatchers.IO) {
    // initializationLock, recovery and operationLock...
    val measured = capability() // synchronous first graphics access
    // ...
}
// HallRepository.kt:L163-L165:
initialized = true
ready.value = true; initializationError.value = ""
```

`DeviceCapabilities.kt:L13-L17` uses a synchronous lazy `System.loadLibrary`/`nativeProbe`; `bootstrap.c:L124-L163` contains loader/create/enumerate/property/feature calls without a deadline or cancellation check. `HallApp.kt:L190-L215` requires `ready` before navigation, welcome and library pages; otherwise it shows local-recovery progress/error. Thus using IO protects drawing but does not establish early local actions.

**Paths walked:**

- UI startup: `onCreate:L104-L107` creates the model and then content; model initialization is on IO. The UI can draw. It cannot expose the local-library branch until `initialize:L164`.
- Ordinary native probe failures return `{}` (`bootstrap.c:L123-L138,L160-L163`; `DeviceCapabilities.kt:L14-L17`) and may let recovery proceed.
- Initialization exceptions set `initializationError` (`HallRepository.kt:L165`); UI retry exists (`HallApp.kt:L209-L214`). A probe that has not returned reaches neither the catch nor completion branch.
- Legacy `TransferWorker.doWork:L15-L39` and API34+ `TransferJobService:L33-L66` → `TransferRunner.run:L30-L41` → the same initialization. Cancellation bookkeeping has a separate 2s timeout after unwind; it does not bound the JNI call.
- `MaintenanceWorker.doWork:L14-L29` also awaits the same initialization on IO.
- The shared initialization lock means a scheduled initializer already awaiting the probe is also ahead of the UI initializer; no caller bypasses the readiness dependency.

**Searched:**

- Pattern `withTimeout|withTimeoutOrNull|deadline|timeout|CoroutineScope|launch\(`, scopes `DeviceCapabilities.kt`, `HallRepository.kt`, `MainActivity.kt`, `bootstrap.c`: **4 unrelated hits**, `MainActivity.kt:L54,L63,L69,L71`; no probe/startup deadline.
- Pattern `\.initialize\(|fun initialize|DeviceCapabilities\.read|fun capability|compatibilityContext\(|meetsMinimum\(`, scope app main Java: UI initializer `MainActivity.kt:L45`, transfer initializer `TransferRunner.kt:L33`, maintenance initializer `MaintenanceWorker.kt:L20`, UI retry `HallApp.kt:L212`. Full relevant wrappers were read.
- Pattern `DeviceCapabilities|nativeProbe|vkCreateInstance|vkEnumeratePhysicalDevices`, Android source: no alternative capability worker/service found.

**How the verdict was reached:** background execution is implemented; the specified deadline and local-action independence are absent in the inspected startup path. This is **APP-03-F1**.

**Counterevidence:** the probe avoids a logical GPU device/game slot, cleans up ordinary returns and runs once per process through the lazy. The UI renders progress rather than necessarily white-screening. Existing recovery retry is real. None supplies a bound while a native call is still outstanding.

**Open questions / limits:** a slow/hung Vulkan loader/driver was not observed or simulated. No startup seconds, ANR, task-stop duration, memory or FPS conclusion is claimed. Android/WorkManager external lifetime limits are not an application-controlled probe deadline for direct UI startup.

---

## APP-03.04 — Dated persisted measurements and invalidation

> "记录采集时间和 App/系统版本；系统或驱动改变后重验对应结果，不继承旧可玩标签。"
> — `docs/product/产品需求细则.md:L68`; `docs/product/data/requirements.json:L102-L103`

**Verdict:** partial · confidence: high

**What this demands of an implementation:** retain a capture record including time and App/system version; detect changed system/driver conditions and refuse to inherit stale playable labels.

**Where enforcement lives:** the latter protection is substantial:

- `CompatibilityCache.kt:L7-L11` hashes actual APK/registry, capability fields and execution bindings; feature order is normalized.
- `Trust.kt:L89-L112` resolves actual APK/registry and system/custom driver bindings.
- `DeviceCapabilities.kt:L27` includes `Build.FINGERPRINT` in a successful system-driver digest.
- `HallRepository.kt:L116-L146` compares the persisted hash and atomically invalidates game summaries/detail and catalogue/snapshot compatibility before restoring/exposing them. `invalidateCachedCompatibility:L14-L17` clears evidence and returns unverified.
- `compatibility.py:L49-L72` also requires exact current evidence scope. These are credited OPT-15/38 controls, not an absence finding.

The missing part is a durable capture record: `DeviceCapabilities.kt:L11-L32` has only a process-lifetime lazy and transient JSON, and `initialize:L129` stores only the opaque compatibility hash. It records no capture time, App/OS capture version, per-field unknown state or probe state. The minimum data contract explicitly requires these at `05-data-state.md:L23-L35`.

**Paths walked:**

- First use/offline → collector → cache identity check/write → normal recovery: no startup snapshot writer.
- Process restart → new graphics lazy and reconstructed basic values: no previous collection/time restored.
- S20 → direct `repository.capability()` (`HallApp.kt:L343-L348`), without latest-capture time/status.
- `Database.kt:L9-L26,L73-L82`: generic Fact storage exists, but no capability entity or matching writer was found. `Preferences.kt:L11-L18` lists general settings only.
- `compatibilityContext:L283-L288` wraps transient measurements with App version/build. Online evaluate optionally persists this request for an hour (`app.py:L266-L276`); first-use offline does not make that request.
- Voluntary diagnostics `HallApp.kt:L661-L687,L691-L700` create a temporary current-capability/App-version ZIP only after the user chooses an attachment. Opt-in usage `UsageObservations.kt:L49-L75` stores coarse buckets/event time, not captured measurements. Neither is the default capture record.
- `CompatibilityCacheTest.kt:L12-L41` defines identity/invalidation and field-change coverage. It was read, not rerun.

**Searched:**

- Pattern `measured_at|probe_state|collected_at|device_capability|device-capability|capability-captured|capability-snapshot`, scope `android/app/src/main`: **0 hits**, rg exit 1.
- Pattern `Build\.VERSION|Build\.FINGERPRINT|compatibility-cache-identity|\.put\("capability"`, app main Java: driver/cache bindings, the one hash fact, transient compatibility context and voluntary diagnostic report. No persisted capture metadata.
- The broader `DeviceCapability|DeviceCapabilities|captured_at|collected_at|measured_at|capture.*time|capability.*[Tt]ime|capability.*[Vv]ersion|gpu_driver_digest|gpu_family|nativeProbe|withTimeout|deadline` search over app source and engineering contracts found the normative device_capability row in `05-data-state.md:L35`; no app capture writer.
- `device_capability|measured_at|probe_state` in `contracts/local-records.schema.json`: **0 hits**; no alternative record format was found there.

**How the verdict was reached:** revalidation/invalidation is implemented for changed measured execution identity, but first-use capture persistence/time/version provenance is incomplete. This is **APP-03-F2**. An opaque compatibility identity and conditional network/diagnostic records do not retain the required offline measurement record.

**Open questions / limits:** no actual local database dump or App/OS/driver upgrade was performed. There is no demonstrated stale verified label after a newly measured driver change. Same-process driver changes or OS changes with failed GPU measurement were not established as additional bugs.

---

## Candidate findings for independent challenge

### APP-03-F1 — Unbounded probe gates startup actions

- **Rule/category/confidence:** APP-03.03 · code_gap · high.
- **Concrete trigger:** cold process; a synchronous system Vulkan loader/instance/physical-device query is slow or does not return.
- **Confirmed result:** `initialize` cannot reach `ready=true` before that return; local-library/navigation/welcome actions remain behind the recovery/progress branch. Actual occurrence/duration is unproved.
- **Source:** `DeviceCapabilities.kt:L11-L24`; `bootstrap.c:L124-L163`; `HallRepository.kt:L99-L118,L163-L165`; `MainActivity.kt:L43-L57`; `HallApp.kt:L190-L215`; shared transfer/maintenance callers above.
- **Normative basis:** APP-03.03; S00 nonblocking/failed-probe browsing at `03-screen-specs.md:L57-L63`; S20 timeout/return at `页面与交互验收规格.md:L302-L305`; `05-data-state.md:L35`.
- **Counterevidence:** IO drawing, no logical-device/game loading, once-per-process lazy, ordinary empty-result fallback and explicit exception retry all exist. This is not an observed UI-thread ANR/white screen.
- **Suggested fix:** separate local recovery/light collection from a deduplicated bounded graphics task; expose safe local actions while graphics is pending/unknown, retain timeout/error state and a retry route, and re-evaluate compatibility on completion. A wrapper timeout around noncooperative JNI alone does not prove bounded waiting.
- **Probe needed later:** after independent challenge, an injected slow/late probe can check readiness/action/deadline behavior without touching a device. Physical timing remains deferred.

### APP-03-F2 — No durable dated collection snapshot

- **Rule/category/confidence:** APP-03.04 · code_gap · high.
- **Concrete trigger:** first offline launch with default diagnostics/usage choices, then process restart.
- **Confirmed result:** collection produces transient JSON and stores only a compatibility hash; no capture/time/App/OS/probe-state record is written. Next process reconstructs/reprobes and S20 has no stored capture age/status. This does not prove stale playable admission.
- **Source:** `DeviceCapabilities.kt:L11-L32`; `HallRepository.kt:L116-L146,L283-L288`; `Database.kt:L9-L26,L73-L82`; `Preferences.kt:L11-L18`; `HallApp.kt:L343-L348,L691-L700`; `UsageObservations.kt:L49-L75`; `app.py:L266-L276`.
- **Normative basis:** statement and APP-03.04; `05-data-state.md:L23-L35`; latest-capture/probe state in S20 page contract.
- **Counterevidence:** in-memory retention, actual APK/registry/driver/cache invalidation, exact service evidence, transient versioned requests and opt-in versioned diagnostic reports all exist. They must be retained while adding the missing local record.
- **Suggested fix:** store a bounded versioned local capture with measured_at, App/build and OS identity, individual known/unknown fields and probe status; recover/display it, invalidate affected fields on identity change and preserve the current strict compatibility/evidence rules.
- **Probe needed later:** after independent challenge, a harmless offline first-use/restart metadata test and changed-identity/failed-probe variants. No player data or physical upgrade is needed to test the record contract.

---

## Review coverage and limits

Relevant tests were **read only**, never rerun: CapabilityTest, DeviceContractTest, CompatibilityCacheTest, service test_capability and the exact-scope test in test_consistent_recovery_round. Their assertions do not establish device timing, memory, ANR, graphics durability, FPS, audio or physical G0.

The structured companion `APP-03.json` records every rule's entry points, walked paths, exact searches, references and limits, plus documents/sections read. Failed initial inventory scopes (`app/` and literal Windows wildcard documentation paths) were corrected to `android/` and explicit files; no absence claim relies on the failed searches.

Unread/unverified callees: Android framework and vendor Vulkan implementations; full internal save/install/storage/session recovery semantics beyond their position around the capability/readiness barrier; downstream archive/range/install work after transfer initialization; unrelated HTTP routing/schema and service endpoints. These are not expanded into other-requirement findings. Evidence lookup's query/payload reader and the relevant UI/worker/job/cancellation wrappers were read. No private inputs, ignored historical probes, acceptance ledgers or other reviewers' outputs were used or changed.

The two candidates describe reviewable source behavior and remain for independent code/specification challenge. Phone/deployment gates stay user-deferred.
