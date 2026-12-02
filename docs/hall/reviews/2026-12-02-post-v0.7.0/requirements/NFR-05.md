# NFR-05 · Performance evidence review

Source: `138ec6abf22c541649f1af2a0102c1f5a7e4bcd0`. Published v0.7.0 product: `2cd581af9156dd66da65caad1b9d604884c65725`. Read-only source review; device/deployment acceptance remains deferred. No application or Git change.

All four subrules were traced. The freeze/import/assemble tooling is present, including explicit actual-presentation provenance, normative distributions, full-window coverage, independent logic timing and thermal inputs. One conditional P2 evidence-reproducibility defect is validated below. No old missing-tool conclusion is repeated.

| Rule | Source verdict | Scope |
| --- | --- | --- |
| NFR-05.01 | implemented | Normative 30/60 FPS formulas and authorized formal-entry thresholds; achieved device performance unverified. |
| NFR-05.02 | partial | Plan freeze, exclusions, provenance and capture identity work; calculations and retained raw bytes can come from different versions of a concurrently rewritten input. |
| NFR-05.03 | implemented | Separate logic observations, same-clock elapsed-time denominator and inclusive 0.95–1.05 ratio; actual observable validity requires human/device evidence. |
| NFR-05.04 | implemented | Cold/hot calculations, raw thermal records, status gate and documented human inspection of throttling/operability; physical acceptance unverified. |

These are source verdicts. Current requirement acceptance remains `unverified_current_candidate` for all four rules (`docs/hall/data/requirement-acceptance.json:2946–2976`). No physical threshold pass or failure is inferred.

## Normative basis

- Exact subrules: `docs/product/产品需求细则.md:1401–1404`; overall formal-playable restriction at 1395.
- Representative route, at least 30 minutes, advance loading markers, numerical targets, game-speed interpretation and sustained-overheat/operability policy: `docs/product/游戏大厅二次开发需求说明书.md:328–339`.
- Actual presentation interval, average, nearest-rank p95, slowest-ceil-1% mean, exclusions, independent game clock and device conditions: `docs/engineering/08-quality-governance.md:78–85`.
- Hashed pre-capture plan, explicit presentation provenance, artifact/logic/thermal binding and human acceptance boundary: `docs/engineering/decisions/0014-health-admission-signing-and-operations.md:23–25`.
- Current executable workflow, independent retained plan hash, CSV clocks, thermal inspection, coverage tolerance, immutable archive and manual formal registration: `docs/hall/completion-operations-2026-12-02.md:74–124`.

## Four complete call chains

1. **NFR-05.01 — presentation distribution and formal numerical gate.** `hall_perf.main assemble` (221–230) → `assemble` capture/source/order checks (154–176) → `frame_metrics` (139–151) → `expected_seconds`/`require_coverage` (23–31) → cold/hot numerical thresholds (189–201) → combined performance flag and always-pending report (202–217). Manual QA → `EvidenceRecord` verified conditional contract (`domain.schema.json:1249–1307`) → strict JSON/schema/role dispatch (`services/catalog/app.py:668–721`) → verified identity and numerical checks (513–526) → `evidence_for` (`compatibility.py:25–44`) → `compatibility` verified/unverified (`app.py:138–153`) → Android evaluation merge (`HallRepository.kt:188–193`) → `cardSupportState` (`CompatibilityCache.kt:19–23`) → actual support labels (`HallApp.kt:524–539`).

   Arithmetic: FPS = interval count / summed seconds; p95 = sorted interval at ceil(0.95*N); 1% low = 1000 / mean(slowest ceil(0.01*N) intervals in ms). Both targets match the normative table. Dropped observations do not remove elapsed time between consecutive presented timestamps. Exclusion intervals are sorted/non-overlapping and clipped against each window. Coverage allows only max(1 second, 1% expected duration), exactly as documented. No formula or coverage-denominator defect was established.

2. **NFR-05.02 — frozen scene, actual source and retained raw evidence.** Scene template/manual procedure → `freeze` → `read_json`/`plan_checked` → canonical SHA/exclusive frozen output (`hall_perf.py:54–80`) → independent QA hash retention before capture (`operations:76`). Android presentation ticket begins as fallback (`gfx_vk_present.c:27–30`), real `actualPresentTime` records set actual=1 (35–41,822–827), and `dm_android_presented_sample` locks source/time together (49–55). NVN writes paired integer-clock/source TSV (`hle_nvn.c:1992–2004`) → `import_nvn` pairing/order/source checks and explicit whole-file approximate downgrade (`hall_perf.py:99–136`) → exclusive normalized CSV → `assemble` frozen-hash/time/release/identity/condition/duration checks → CSV reads and calculations (154–202) → **later** ordinary-path copy/hash (203–210) → report (211–217). Human validates source trace/process/layer/route/loading semantics before formal entry (`operations:124`).

   The importer is present and rejects legacy relative timestamps, unknown/unpaired provenance and default hand-over samples. Approximate input can never satisfy the report's actual-presentation condition. The two software originals are explicitly routed to separately attributed Android frame-timeline data (`operations:90`). Local frozen timestamp/hash is a reproducibility aid, not trusted timestamp attestation (`operations:76`); no missing-attestation finding is raised.

3. **NFR-05.03 — independent game speed.** Measured game-clock/event CSV (`operations:97–103`) → `assemble` → `csv_rows` → finite game progression/strict wall ordering and same capture clock (`hall_perf.py:177–181`) → per-window observations → exclude intervals crossing predeclared loading → >=60 seconds and full expected coverage → sum(game delta) / sum(real wall seconds) (191–198) → inclusive 0.95–1.05 bound with frame gates (199–202) → pending report and logic CSV archive (205–217). Human validates the observable → verified `EvidenceRecord` requires the ratio → service independently rejects out-of-range speed (`app.py:518–522`) → exact matching compatibility. Existing wrong-speed control uses 30 FPS with speed=0.8 and expects failure (`test_isolated_signer_and_evidence_tools.py:97–106`), read rather than rerun.

   Rendering FPS is not used to derive logic speed. Sparse logic endpoints establish an aggregate ratio, not every transient fluctuation; neither a per-tick tolerance nor exact sampling cadence is specified. This is recorded as a measurement limit, not an invented defect.

4. **NFR-05.04 — cold/hot and thermal/manual review.** Frozen nonoverlapping cold/hot windows and power/ambient/cooling settings (`hall_perf.py:58–68`) → capture condition agreement (165–169) → thermal CSV ordering/status/temperature/frequency validation and initial/final boundaries within 30 seconds (182–187) → both frame/logic windows (189–201) → all windows pass AND max sampled status<3 AND actual source (202) → raw thermal artifact plus initial/final/maximum summary, always pending (205–217). Human inspects intermediate heating samples, frequency availability, sustained throttling and actual operability (`operations:103,124`) → failures stay experimental → reviewed attachment/manual authorized evidence result → formal source/identity/numerical admission → exact matching compatibility.

   The service is not an automated classifier of thermal trajectories or operation problems; its schema holds controlled attachment references and authorized QA assertions (`domain.schema.json:1147–1307`). The manual workflow explicitly supplies that judgment, the admin template starts experimental (`services/admin/app.js:14`), and generating the tool report never performs formal registration. Two endpoint samples alone do not prove sustained thermal safety. The any-status>=3 tool rejection is conservative and documented, not an undocumented new universal temperature threshold.

## NFR-05-F01 · P2 · Calculate metrics from the archived snapshot

**Trigger.** An ordinary source path changes after `assemble` reads and calculates it (`devtools/hall_perf.py:154–202`) but before it copies and hashes that path (`205–210`). The CLI accepts five normal input paths. The procedure's private run directory does not lock them, and no consumed-byte digest check binds the calculations to the copied bytes.

**Consequence.** A bundle can carry a passing summary and valid artifact hashes even though replaying its retained raw data fails the threshold. The manifest hashes describe the later copies; hash verification by itself does not detect the mismatch. This is a reproducibility defect affecting the evidence that feeds human QA. It is not proof of automatic formal promotion: the calculator still says `pending_human_review`, and replay can catch the discrepancy.

**Normative link.** NFR-05.02 (`产品需求细则.md:1402`) requires advance scene/method/exclusion commitment and raw evidence, `08-quality-governance.md:83` fixes raw-interval calculations, ADR0014:23 binds the distributions and artifact evidence, and the current operating procedure explicitly promises an immutable output containing the original inputs with hashes (`completion-operations-2026-12-02.md:120`). This finding is about agreement between consumed and retained evidence, not trusted timestamps or physical write protection.

**Validation.** Only synthetic CSV/JSON was used. A separate thread rewrote complete synthetic frames from 30 FPS to 10 FPS after calculation, when the probe paused the first archival copy. Production `hall_perf.py` was not edited. The hook restored the original copy function, then the same assembler replayed the retained files normally.

| Observation | Original report | Replay of retained inputs |
| --- | --- | --- |
| Cold/hot FPS | 29.999999999999996 | 10.0 |
| `performance_thresholds_passed` | true | false |
| Acceptance | pending_human_review | pending_human_review |

The retained frame hash matches the report's artifact manifest. The input used for calculation and retained input have different hashes. Exact result: `docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr05-input-snapshot-race-verified/result.json:4–17`. Probe: `docs/hall/reviews/2026-12-02-post-v0.7.0/probes/nfr05-input-snapshot-race.py:54–95`. Definitive run exited 0. An initial probe-only exact-float assertion was replaced with a tolerance; its synthetic directory is retained separately and is not the definitive result.

Existing tests check hashes and reject overwriting, changed frozen plans, missing tails and bad provenance (`services/tests/test_isolated_signer_and_evidence_tools.py:98–139`). They use stable sources and do not replay archived bytes or exercise this read/copy boundary.

**Possible refutation and scope.** Stable source files avoid the issue. An enforced caller guarantee that every input is an immutable snapshot throughout assembly, or a mandatory checked replay before admission, could refute workflow reachability; neither was found in the CLI, callers, procedure or tests. Manual review and private paths lower impact but do not establish byte equality. No real-world occurrence frequency, false production promotion or hostile actor is claimed. Independent code and specification challenge remains the parent review's next step.

An eventual correction should calculate from the retained snapshot or detect any difference between bytes consumed and archived. This review makes no such application change.

## Limits

- No device, game, emulator, USB/ADB, browser, Docker/WSL/VM, deployment, publication or Git operation. No application files or acceptance ledgers were edited.
- Existing tests were read, not rerun; no full suite. The only execution was the isolated standard-library synthetic race probe under this review's output directory.
- Physical thresholds, real logic observables, exact-APK trace attribution, thermal stability, input/audio/video/save/reload/return and dual-game G0 remain deferred, not missing implementation findings.
- Source identity comes from the parent and existing scope record; `devtools/hall_perf.py` SHA-256 was `9c54d90806f6d43185b9064c3a862096354e4aad5fc0e76bdc87bc137bda0e9a`.
- Structured exact references, per-rule searches, all call paths, candidate/refutation conditions and unverified claims are in `NFR-05.json`.
