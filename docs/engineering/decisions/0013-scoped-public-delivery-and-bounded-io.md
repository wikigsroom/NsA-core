# ADR 0013 — Public two-game scope, bounded indexes and recovery ownership

Date: 2026-12-02. Status: implementation decision under the user's instruction to complete the optimization backlog. Device and actual deployment acceptance remain deferred; no gate is declared passed.

The public reference distribution contains two original MIT games: 2048 and Fifteen (a sliding puzzle). Each has a unique compiled slot, library identity, content release and committed save. The public artifact must pass its own two-game G0 and same-artifact device cases. An internal BotW candidate is a separate experimental target and never supplies another APK's device evidence.

Preserve all U-001…075 and all 90 requirement identities. A checked-in release-profile policy defines applicability; a ledger cannot invent exclusions. U-044's explicitly BotW-only observations belong to the BotW experimental profile, while public sound/input/performance requirements remain mandatory under their normative RUN/NFR rules. Generic U-040…043/045…046 remain public requirements. Public profile selection cannot waive physical/deployment constraints, P0 rules, or U-032/U-033. The original whole-project ledger retains every pending/deferred BotW item. Target overlays identify precise artifact, scope and evidence. Legacy unscoped checks remain strict.

The public allowlist is extended only for the original Fifteen source and its MIT license, with a distinct SONAME and registry metadata. Bootstrap is not a second game. Commercial runtime libraries and private inputs remain excluded from the public build.

Content indexes keep their existing JSON schema and signed byte identity. Production producers and consumers stream entries into disposable, bounded SQLite indexes; no content-sized DOM is needed. Validate signed64 counts, exact 8 MiB chunk geometry, file-tree conflicts, control/portable path characters and all summary equalities before archive processing. Fixed-buffer hashing preserves both block and complete-object checks. ZIP64 central-directory budgets apply before the standard library allocates metadata.

Save import staging receives durable ownership before directory creation. Recovery and cancellation operate under the existing operation lock and runtime exclusion. Unreferenced pre-journal directories may be reclaimed; pending swaps, committed saves, backups and the sole old copy may not. Cleanup failures remain recoverable. Verified install candidates retain existing transactional protection; only unusable, owned pre-VERIFIED staging is eligible for failure reclamation.

Download failures add stable code/phase/request references through a non-destructive Room migration and an optional, whitelisted diagnostic extension. Never upload full runtime context, nonce, credentials, paths or raw exception messages. Retention health is independent of main worker health, has bounded history, safe failure codes and a persisted latest success/failure. Existing successful expired-state records are retained.

Catalogue optimization uses indexed projections and database snapshot entries. Visibility, rights, immutable pagination, later withdrawal and compare-and-swap semantics remain authoritative. Projection migrations/backfill must preserve existing facts and fail visibly rather than dropping data.

Desktop CI consumes platform-specific locked dependency graphs and includes dependency inputs in triggers. Only the unified release publisher uploads formal artifacts; standalone platform builds retain CI artifacts. Version/SBOM inventories identify actual tools and dependencies. Locking alone does not claim byte-for-byte reproducibility.

Complete this source batch, contract updates and meaningful regression cases before consolidated verification (ADR 0001). Host-scale measurements are distinct from device results. Preserve the review's original observations and narrowed findings; do not overwrite historical media or acceptance.
