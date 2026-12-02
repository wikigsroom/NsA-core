# CAT-05 — Compatibility state and evidence scope

Source: `138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`.

Readable index of the dedicated first-pass record. Full caller/callee traces, searches, evidence and limits are in [CAT-05.json](CAT-05.json). These candidates still require independent code and specification challenges.

| Rule | Initial source verdict | Confidence |
|---|---|---|
| CAT-05.01 | partial | high |
| CAT-05.02 | partial | medium |
| CAT-05.03 | partial | high |
| CAT-05.04 | partial | high |

## Candidate findings

### CAT-05-F01 · P2 — Exact experimental evidence never produces experimental compatibility

**Trigger:** QA records result=experimental for the same release/APK/registry/slot/driver/capability combination and the player evaluates that release.

**Consequence:** The response is indistinguishable from a combination with no run evidence (unverified/current_combination_not_verified). The required experimental state is present in schema/UI vocabulary but unreachable from the service evaluator.

**Validation:** {"kind": "synthetic_host_http_and_static_call_chain", "result": "Reproduced through normal evidence-upload, evidence-create, and evaluate endpoints; all test objects are synthetic.", "artifact": "docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json"}

**Possible refutation:** ["An explicit approved replacement for CAT-05.01 that collapses experimental into unverified would change the requirement. No such replacement was found; the completion docs still claim distinct experimental states.", "The UI has an experimental label and filter, but these consume the evaluator output and do not create an experimental result."]

### CAT-05-F02 · P2 — Evidence matching and cache identity discard three recorded capability fields

**Trigger:** Keep release/APK/versionCode/registry/slot/driver and the five CAPABILITY_KEYS equal, but change ram_bytes, vulkan_api, or features while still meeting the release's declared minimum.

**Consequence:** The service reuses the old verified evidence_id, and the Android cache identity also remains equal for those capability-only changes. The demonstrated gap is condition attribution, not proof of physical failure or content authorization bypass.

**Validation:** {"kind": "synthetic_host_http_plus_static_cache_analysis", "result": "Reproduced with a fixture whose minimum only requires API31/arm64-v8a. Thus none of the three changed fields violated this manifest. Existing minimum-capability tests were read, not rerun. No physical device equivalence or regression was inferred.", "artifact": "docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json"}

**Possible refutation:** ["On real Android, Vulkan/features often correlate with the driver marker plus Build.FINGERPRINT; that narrows real-world reachability but does not add the omitted fields to the declared evidence or cache scope.", "If reviewed applicability explicitly treats these condition changes as equivalent, the service needs that record. The reviewed documents do not state that blanket equivalence.", "A manifest that declares the changed field as a minimum may already return unsupported; the finding is limited to combinations still satisfying the minimum."]

### CAT-05-F03 · P2 — List and detail do not apply the complete local hard-capability override

**Trigger:** The current APK lacks a release's compiled slot, or has the same slot ID with an incompatible profile/module/shader set; a service response is unverified or optimistic.

**Consequence:** Catalogue cards keep the service result, and detail only recognizes a missing slot ID. A known incompatible profile can therefore remain a download/support state until trust.slot throws at enqueue/preflight. A missing slot is shown as unverified in catalogue rather than immediately requiring an App update.

**Validation:** {"kind": "static_caller_callee_trace_with_http_negative_control", "result": "Read refresh/detail callers, full trust.slot callee and both enqueue/preflight protections. No resource transfer or physical unsupported-device experiment was run. The claim is about display/reclassification and delayed rejection; later guards prevent an incompatible launch."}

**Possible refutation:** ["An always-correct service may return unsupported for a declared minimum. CAT-05.03 separately requires local hard capability to override a conflict, so trusting that response does not implement the local boundary.", "Exact APK/registry evidence makes an honest current verified/profile mismatch unlikely; the missing-slot and unverified-profile paths still have no complete local reclassification.", "A future detail contract carrying full runtime/minimum facts and an actual local resolver would refute this observation; current detail only exposes runtime_slot_id."]

### CAT-05-F04 · P2 — An authoritative block or refusal can retain the cached verified label

**Trigger:** Cache a verified catalogue/detail for an installed game, then block the release or remove its access. On restart with unchanged execution identity, policy refresh learns the block; opening detail receives 404/403.

**Consequence:** The cached list/library can continue showing verified and the cached detail returns as a normal detail with cached=true and its previous verified status. Known policy blocks still stop launch and server grants still fail: this is stale support/recommendation, not an authorization bypass.

**Validation:** {"kind": "static_android_trace_and_synthetic_service_block_control", "result": "Confirmed server 404/empty-evaluation behavior through normal block API. Traced Android cache catch and label consumers; Android UI was not executed. No broader offline-availability or entitlement-bypass claim.", "artifact": "docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json"}

**Possible refutation:** ["Retaining cached descriptive metadata for offline browsing is intentional and permitted. This finding concerns retaining a current verified recommendation after an authoritative denial or a locally known serious block.", "The cached-data warning informs users about freshness, and launch/grant protections work; these reduce severity but do not reclassify the verified label.", "Ordinary unlisting with an owned unexpired grant differs from a serious block; the finding uses the latter and does not reject that documented exception."]

### CAT-05-F05 · P2 — Players cannot inspect the evidence range or date behind verified

**Trigger:** A player opens a release detail whose exact combination evaluated verified.

**Consequence:** The player sees a label and an empty limitations list but no evidence date, tested scene/duration/input/save range or working evidence action. The only evidence read endpoint is an admin endpoint and correctly rejects the installation token.

**Validation:** {"kind": "synthetic_host_http_and_static_ui_trace", "result": "Verified endpoint authorization with the installation token and read all detail/Compatibility rendering. This does not propose exposing private raw QA artifacts to players; a redacted summary/action could satisfy the requirement.", "artifact": "docs/hall/reviews/2026-12-02-post-v0.7.0/probes/cat05-probe-result.json"}

**Possible refutation:** ["A game description can manually contain limitations, but it is not tied by code to the matched evidence_id or latest test scope.", "The admin evidence page exists for operators. It is not reachable as a player and does not satisfy the player detail contract."]

## Not Checked

```json
[
  "No USB/physical Android, virtualization, browser, deployments, source edits, commits or pushes.",
  "No whole-suite rerun, native rebuild, new APK inspection, or performance/G0 acceptance. Existing relevant tests were read; one isolated synthetic HTTP probe was executed.",
  "Other requirements, complete operational-role audit, rendering correctness, actual driver initialization/failure injection, memory-variant hardware behavior and input-device matrix are outside this checker."
]
```

## Unverified

```json
[
  "All Android UI/cache observations are static call-chain results, not a device/UI execution.",
  "Synthetic evidence/APK hashes in the probe are fixtures; they certify no game playability or release eligibility.",
  "Capability-field applicability and failed-evidence supersession need policy clarification; no physical or authorization exploit is claimed.",
  "Independent code/spec refutation is delegated to the parent review workflow; this record is the initial dedicated checker result."
]
```
