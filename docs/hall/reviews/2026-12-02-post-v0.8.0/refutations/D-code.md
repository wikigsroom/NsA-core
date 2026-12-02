> Independent challenge / 独立反证。Final disposition / 最终处置：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md).

**D — independent code challenge**

Current source: `e0de62874c0b531a95901fbffb4ae9bc220d6264`. Perspective: code. CAT-07-F1 and DL-08-F2 are narrowed; CAT-07-F2 and DL-08-F1 are retained. Caller/initialization/migration/lease guards and OPT-49 session accounting are credited below. Historical references carry their own explicit revision. No tests, state-changing probes, device, network/browser, virtualization or delegation were used; no program/specification/ledger/Git edits were made.

**CAT-07-F1 — narrow**

Same-release repair→redownload reentry can show the existing-task error instead of returning/focusing the already-owned task. The normal detail route already reuses the task and no duplicate resource is created. [C1–C5]

Reason: The ordinary detail action already opens downloads when selectedTransfer exists. The separate repair action clears/loads detail while opening the download dialog, whose confirm calls enqueue without that reuse branch. enqueue throws on any active owner before persisting a new row or returning an existing ID. [C1–C4] Keep only the same-target reentry case: changed-target rejection is required protection, not this defect. [S1]

Preconditions:

- A nonterminal owner exists for the same game AND same requested release; a changed release is excluded. [C4,C5,S1]
- The user enters manage→repair→redownload, detail loads, and the compatibility/working checks allow confirmation. [C1–C3]

Counterevidence credited:

- Normal detail routes to downloads; installed/ready selection and transfer identity come from observed repository records. This is not an all-entry-point failure. [C1,C2]
- operationLock plus the unique owner index prevent a second live owner/resource. Ownership survives pause/failure/cancellation until cleanup/complete; conditional SQL fences executor updates. [C4–C6]
- The dialog disables confirmation while working, and ViewModel actions are serialized/catch errors into notice. The problem survives a later deliberate repair reentry, without assuming simultaneous clicks. [C3,C7]

Limits:

- Unverified by execution: exact dialog/notice presentation and focus. No device or UI probe was run.
- Do not report duplicate task insertion, duplicate installed resources, or unsafe retargeting; the throw prevents those actions. [C4–C6]

Search/history records:

- Pattern/operation `suspend fun enqueue|enqueue\(`; scopes: `android/app/src/main/java (all *.kt)`. One repository implementation and the shared dialog call were found; their ordinary-detail and repair callers were inspected. [C1–C4]

Code references:

- C1 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:140–184](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L140>)
- C2 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:282–286](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L282>)
- C3 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:390–422](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L390>)
- C4 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:293–310](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L293>)
- C5 [android/app/src/main/java/org/nsa/hall/data/Database.kt:11–18](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/Database.kt#L11>)
- C6 [android/app/src/main/java/org/nsa/hall/data/Database.kt:40–54](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/Database.kt#L40>)
- C7 [android/app/src/main/java/org/nsa/hall/MainActivity.kt:43–57](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/MainActivity.kt#L43>)

Specification references:

- S1 [docs/product/产品需求细则.md:254–263](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L254>)
- S2 [docs/product/页面与交互验收规格.md:78–81](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E9%A1%B5%E9%9D%A2%E4%B8%8E%E4%BA%A4%E4%BA%92%E9%AA%8C%E6%94%B6%E8%A7%84%E6%A0%BC.md#L78>)

**CAT-07-F2 — retain**

With R1 active/ready and a distinct R2 task queued/downloading/paused, library/detail do not show R2 progress alongside a clearly identified R1 continue action. Progress remains available in the task centre; this is a presentation gap. [C1–C5]

Reason: The library cards receive GameRecord/current-install-derived labels but no pending TransferRecord. Detail separates an old-version continue action from a generic view-task action, without rendering the new task's stage/bytes there. The task centre renders actual progress but does not pair its release with the active installed version. [C1–C5] This leaves the subscribed pendingTask/progress and old/new presentation requirement unmet. [S1,S2]

Preconditions:

- R1 is the active ready install; a same-game owned task targets R2; both records exist and policy/admission permit the relevant actions. [C1,C2,C6]
- Scope is queued/downloading/paused coexistence before exclusive verifying/installing; preflight explicitly rejects those exclusive phases. [C6]

Counterevidence credited:

- Room flows already supply games, installs and transfers; installed readiness is based on the active-release install, not a UI-local installed Boolean. Activation updates the pointer inside a Room transaction. [C1,C7,C8]
- The old continue and view-task actions are separate. Actual stage, bytes, ratio, speed and retry controls exist in TransferCard. Do not call progress absent everywhere. [C2,C4,C5]
- CardSupport retains genre/support labels, checks known blocks and avoids borrowing newer-release support for an installed predecessor; ordinary detail also gates unsupported/blocked/update-required downloads. OPT-24/39/40 are credited. [C2,C3]
- Preflight resolves game.activeRelease and its manifest, and blocks verifying/installing. Nothing here establishes a wrong-version launch or resource overwrite. [C6,C7]

Limits:

- No synthetic UI state, device render, timing or interaction was executed; visual severity is unverified.
- The retained claim concerns joining and labeling existing facts on cards/detail, not missing persistence, missing task-centre progress, or an unconditional requirement to disable old-version play during every download. [C1–C8,S1]

Search/history records:

- Pattern/operation `pendingTask|selectedTransfer|task\.releaseId|activeRelease|TransferCard\(`; scopes: `android/app/src/main/java/org/nsa/hall/ui/HallApp.kt`. Read library/detail, Featured/CompactGame/GameRow/CardSupport, Downloads and TransferCard. No per-card pending-task progress or R1/R2 pairing appears in those complete bodies. [C1–C5]

Code references:

- C1 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:231–250](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L231>)
- C2 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:270–286](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L270>)
- C3 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:503–551](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L503>)
- C4 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:589–616](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L589>)
- C5 [android/app/src/main/java/org/nsa/hall/ui/HallApp.kt:633–654](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/ui/HallApp.kt#L633>)
- C6 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:403–421](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L403>)
- C7 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:208–216](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L208>)
- C8 [android/app/src/main/java/org/nsa/hall/MainActivity.kt:35–40](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/MainActivity.kt#L35>)

Specification references:

- S1 [docs/product/产品需求细则.md:262–263](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L262>)
- S2 [docs/engineering/02-android-client.md:11–18](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/02-android-client.md#L11>)
- S3 [docs/design/obsidian-portrait/03-screen-specs.md:291–311](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/design/obsidian-portrait/03-screen-specs.md#L291>)

**DL-08-F1 — retain**

If cancellation deletion partly fails, the task retains cleanup/retry state but no measured residual-file-byte record (or explicit unknown measurement). This is a cancellation-accounting gap; OPT-49 session-log accounting is already implemented. [C1–C7]

Reason: The task cancellation helpers return Unit or throw, and persist abandonment/recovery text and retryable cancel intent rather than measured remaining file bytes. The pre-VERIFIED draft receipt stores reclaimed_bytes only after deletion succeeds; runner failure fallback stores pending/code. No other per-task residual-size writer was found in the bounded main-source search. [C1–C5] DL-08.03 requires residual size on failure. [S1,S2]

Preconditions:

- A cancelled task owns temporary download/staging data and its deletion or parent-directory sync fails. This is a source trigger, not an injected/reproduced filesystem fault. [C1–C3]
- Count only owned cancellation leftovers; do not substitute downloaded verified bytes for actual archive/index/staging residual size. [C4,C8]

Counterevidence credited:

- Deletion/barrier errors raise instead of claiming successful reclamation. Validated-journal cancellation records abandonment/recovery warnings, and its catch retains ownership while the known workspace/stage remains; maintenance retries pending cancels. [C1–C5,C9,C10]
- reclaimDraft calculates a size and writes reclaimed_bytes only after its removal/barrier succeeds. This is a success receipt, not failure-residual measurement. [C3]
- OPT-49 collectSessionLogs DOES remeasure remaining bytes and failed/expired files; trimSessionLogs persists actual deleted/remaining bytes, completion and bounded receipts. Its root is sessions, so it does not account for this transfer's leftovers. [C6,C7,S3]
- Storage reconciliation records verified archive-chunk progress, not total residual temporary-tree size; that existing progress mechanism is not missing. [C8]

Limits:

- No filesystem deletion/sync failure was injected. Actual leftover size and incident frequency are unverified.
- Do not claim falsely reported freed space, missing log receipts, deleted installs/saves, or a blanket absence of cleanup/retry protection. [C1–C10]

Search/history records:

- Pattern/operation `remaining_bytes|remainingBytes|residual|reclaimed_bytes|deleted_bytes|cleanup.*pending`; scopes: `android/app/src/main/java/org/nsa/hall (all *.kt)`. Residual/deleted-byte records resolve to session-log collection; the task-side matches are successful draft reclamation or pending/code fallback. Cancellation/recovery/maintenance callers and helpers were read. [C1–C10]

Code references:

- C1 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:24–34](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L24>)
- C2 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:66–75](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L66>)
- C3 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:247–316](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L247>)
- C4 [android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt:51–65](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferRunner.kt#L51>)
- C5 [android/app/src/main/java/org/nsa/hall/transfer/DurableDirectories.kt:20–26](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/DurableDirectories.kt#L20>)
- C6 [android/app/src/main/java/org/nsa/hall/transfer/SessionLogRetention.kt:6–32](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/SessionLogRetention.kt#L6>)
- C7 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:449–463](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L449>)
- C8 [android/app/src/main/java/org/nsa/hall/transfer/StorageReconciliation.kt:52–79](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/StorageReconciliation.kt#L52>)
- C9 [android/app/src/main/java/org/nsa/hall/data/Database.kt:43–56](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/Database.kt#L43>)
- C10 [android/app/src/main/java/org/nsa/hall/transfer/MaintenanceWorker.kt:14–29](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/MaintenanceWorker.kt#L14>)

Specification references:

- S1 [docs/product/产品需求细则.md:433–442](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L433>)
- S2 [docs/engineering/04-transfer-install-save.md:90](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/04-transfer-install-save.md#L90>)
- S3 [docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md:7](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/decisions/0015-recovery-approval-and-evidence-consistency.md#L7>)

**DL-08-F2 — narrow**

Conditional legacy-upgrade risk only: two same-manifest schema-1 journals alias a complete VERIFIED stage; A is the retained paused owner, B becomes an ownerless cancellation, and the old installed release is different. B's sequential cancellation can delete the stage A would otherwise recover. Fresh schema-2 collisions and installed/save loss are excluded. [C1–C7]

Reason: Fresh tasks are schema 2 and unique ownership plus leases reject a fresh-task collision. However migration explicitly retains legacy duplicate rows as ownerless cancel requests; recover skips a paused owner at VERIFIED but routes the other row into cancel→abandon, whose staging deletion does not compare other journals. The ownsPublication condition does not rescue an ownerless VERIFIED attempt while staging still exists and the active release differs. [C1–C7] This is not supported only by a private-helper fixture: the tracked schema-1 producer used per-task journals with one release stage, allowed a new attempt after a failed predecessor, and allowed retry/pause without owner fencing while warm initialize skipped recovery. [H1–H6]

Preconditions:

- Both legacy journals and persisted task manifests pass current ID/digest validation; the shared stage passes the current full candidate checks and is still needed by paused A. Mere arbitrary JSON accepted by a private method is insufficient. [C1,C2]
- A is the earliest nonterminal owner; B is the migration-retained duplicate cancel; A is paused at VERIFIED, staging exists, and the target is not already a valid published replacement. [C2–C5]
- A static historical producer path exists at e6ee168: retain failed post-VERIFIED attempt A; repair/redownload creates B after A is failed; a further post-VERIFIED failure retains B; the old retry→queued→pause commands can leave A paused before upgrade. Warm recovery/maintenance must not first consume these journals. [H1–H6] Actual historical execution of this sequence is unverified.
- Current startup/maintenance gets idle/exclusive recovery access and processes B while A is skipped. This is a sequential alias problem, not a reproduced concurrency race. [C3,C5–C7]

Counterevidence credited:

- New journals have task-hashed staging/replaced paths; the owner index, generation checks, serial queue and kernel TransferLease rule out this claimed collision for ordinary fresh schema-2 tasks. No fresh-task finding is retained. [C2,C4,C9]
- Migration does not create a second runnable owner: B becomes cancel, not run. That is credited; cleanup is nevertheless reachable because recover and maintenance expressly handle cancel rows, and the queue also admits ownerless pending cancellations. [C3–C7,C9]
- Initialization is a material guard, not a bypass: it runs recovery before ready, and may publish/consume a runnable valid owner first. The narrowed case specifically requires paused A, which recover skips, and an existing shared stage, which defeats B's already-published completion branch. [C3,C5,C6,C10]
- CREATED/EXTRACTED failed drafts are intentionally reclaimable and ordinary install retry already rebuilds them; deletion of such a draft alone does not establish the claimed extra recovery loss. Keep only a still-usable VERIFIED candidate. [C2,C8,C11]
- Publication/sole-old-copy and installed-target protections remain. Neither abandon nor this reasoning establishes removal of active installed content or saves. [C5,S3]

Limits:

- Unverified: occurrence in any actual old installation, shipment/upgrade population, exact disk state, frequency and user-visible re-extraction. No migration or filesystem probe was run.
- Historical H references are tracked Git source at the explicit revision, not current-line claims and not old ignored probes. They establish producer/control-flow possibility, not a measured incident.
- If actual legacy journals cannot satisfy the stated VERIFIED/paused/same-manifest/ordering conditions, reject this candidate for that installation; do not generalize a constructible compatibility input into a reproduced production defect.

Search/history records:

- Pattern/operation `journal_schema|"install-journals"|\.staging|restorePrevious|validateJournal|reclaimFailed|hasPending`; scopes: `android/app/src/main/java/org/nsa/hall/transfer (all *.kt)`. Read all current journal producers/path derivation, restore/validate/recover/cancel/reclaim calls and pending-operation guards; no cross-journal staging-reference check occurs in the deletion bodies. [C1–C8]
- Pattern/operation `git log --follow -- Installation.kt; git show e6ee168:<source path>`; scopes: `tracked Installation.kt history; e6ee168 Installation.kt, HallRepository.kt, TransferWorker.kt, ui/HallApp.kt`. Inspected the actual pre-schema-2 writer, enqueue/retry/pause, warm initialization, worker error handling and UI callers instead of assuming dual legacy journals from a private helper. [H1–H6]

Code references:

- C1 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:48–65](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L48>)
- C2 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:126–160](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L126>)
- C3 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:218–238](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L218>)
- C4 [android/app/src/main/java/org/nsa/hall/data/Database.kt:86–93](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/Database.kt#L86>)
- C5 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:266–316](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L266>)
- C6 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:99–105](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L99>)
- C7 [android/app/src/main/java/org/nsa/hall/transfer/MaintenanceWorker.kt:14–29](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/MaintenanceWorker.kt#L14>)
- C8 [android/app/src/main/java/org/nsa/hall/transfer/Installation.kt:247–257](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/Installation.kt#L247>)
- C9 [android/app/src/main/java/org/nsa/hall/transfer/TransferQueue.kt:11–35](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/TransferQueue.kt#L11>)
- C10 [android/app/src/main/java/org/nsa/hall/data/HallRepository.kt:154–164](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/data/HallRepository.kt#L154>)
- C11 [android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt:27–37](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/android/app/src/main/java/org/nsa/hall/transfer/InstallCommit.kt#L27>)
- H1 tracked source `android/app/src/main/java/org/nsa/hall/transfer/Installation.kt` at `e6ee168bd9f733023f3338949df9f283555120fb`, lines 27–100 (read with git show; these are historical line numbers)
- H2 tracked source `android/app/src/main/java/org/nsa/hall/data/HallRepository.kt` at `e6ee168bd9f733023f3338949df9f283555120fb`, lines 144–175 (read with git show; these are historical line numbers)
- H3 tracked source `android/app/src/main/java/org/nsa/hall/data/HallRepository.kt` at `e6ee168bd9f733023f3338949df9f283555120fb`, lines 59–88 (read with git show; these are historical line numbers)
- H4 tracked source `android/app/src/main/java/org/nsa/hall/transfer/TransferWorker.kt` at `e6ee168bd9f733023f3338949df9f283555120fb`, lines 32–50 (read with git show; these are historical line numbers)
- H5 tracked source `android/app/src/main/java/org/nsa/hall/ui/HallApp.kt` at `e6ee168bd9f733023f3338949df9f283555120fb`, lines 338–363 (read with git show; these are historical line numbers)
- H6 tracked source `android/app/src/main/java/org/nsa/hall/ui/HallApp.kt` at `e6ee168bd9f733023f3338949df9f283555120fb`, lines 413–458 (read with git show; these are historical line numbers)

Specification references:

- S1 [docs/product/产品需求细则.md:433–442](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/product/%E4%BA%A7%E5%93%81%E9%9C%80%E6%B1%82%E7%BB%86%E5%88%99.md#L433>)
- S2 [docs/engineering/decisions/0008-transfer-ownership-and-install-recovery.md:7–11](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/decisions/0008-transfer-ownership-and-install-recovery.md#L7>)
- S3 [docs/engineering/decisions/0008-transfer-ownership-and-install-recovery.md:23–33](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/decisions/0008-transfer-ownership-and-install-recovery.md#L23>)
- S4 [docs/engineering/04-transfer-install-save.md:70](<https://github.com/wikigsroom/NsA-core/blob/e0de62874c0b531a95901fbffb4ae9bc220d6264/docs/engineering/04-transfer-install-save.md#L70>)
