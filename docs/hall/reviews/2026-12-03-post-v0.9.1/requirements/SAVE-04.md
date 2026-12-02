# SAVE-04 — committed-save exchange

**Verdict: implemented, high confidence, source only.** Reviewed commit `98f2921d03681ce39f196d0c61ed43a18104cd3e` against the supplied compact input. No residual source divergence was established. The input's `not_accepted` status remains unchanged; this review does not supply device acceptance. No tests, builds, phone/ADB, browser, virtualization, deployment or private game materials were used, and no source, tests or ledger were edited.

The authoritative statement is: “提供导出已提交存档至系统选择的持久位置，以及导入相应游戏存档。导入前验证格式、大小与游戏标识，并备份旧档；不在游戏运行中直接替换存档。” — `docs/product/产品需求细则.md:L954`. Its four rules appear at L960–963. Related constraints are S15/S16 in `docs/product/页面与交互验收规格.md:L226–252,L472`, save transactions in `docs/engineering/04-transfer-install-save.md:L78–90`, and AC-S03/CON-03/CON-10 in `docs/product/开发计划与验收矩阵.md:L132,L249,L256`.

Client code citations below use the prefix `android/app/src/main/java/org/nsa/hall/`.

| Rule, quoted verbatim | Verdict | Enforcement |
| --- | --- | --- |
| SAVE-04.01 “导出只读取已提交快照，经系统选择器写到玩家选定位置；取消无副作用。” | implemented | `transfer/SaveManager.kt:L96–104,L119–162`; `transfer/SaveExchange.kt:L30–73`; `ui/HallApp.kt:L186–196` |
| SAVE-04.02 “导入校验格式、游戏、兼容组、大小、清单与每文件摘要，拒绝越界和非法链接。” | implemented | `transfer/SaveFormat.kt:L16–62`; `transfer/SaveManager.kt:L176–215,L220–255`; `security/Trust.kt:L52–66,L135–166`; `transfer/ZipMetadata.kt:L9–45` |
| SAVE-04.03 “导入前自动保留当前有效档，离线事务替换后更新索引，失败恢复原档。” | implemented | `transfer/SaveManager.kt:L164–175,L217–261`; `transfer/SaveImportDraft.kt:L7–32`; `transfer/SaveSwap.kt:L18–85` |
| SAVE-04.04 “游戏运行中不开放覆盖，明确先结束游戏；导入完成不直接启动或旋转。” | implemented | `data/HallRepository.kt:L398–414`; `runtime/RuntimeLease.kt:L9–22`; `MainActivity.kt:L58–72`; `ui/HallApp.kt:L459–474` |

## Enforcement and paths walked

S15 calls `HallViewModel.beginSave`, then `SaveExchange.begin`. Export creation takes `operationLock`, rejects runtime ownership, and resolves recovery before reading committed files. Both current original slots export only `state.dat`. Their writers use sibling temporary files, rename into committed, synchronize, then emit `save_committed` (`android/native-games/2048/game.c:L68–89`; `android/native-games/fifteen/game.c:L70–91`). The private ZIP is synchronized and pinned by operation id, size and SHA-256 before CreateDocument opens. The matching result writes that fixed snapshot. A null result clears owned draft state; it does not write a destination or change committed files. Stale operation callbacks are ignored.

OpenDocument results copy into a bounded private partial file, synchronize, rename, and inspect. The validator checks exact schema fields and types, identifiers, sequence, UTC time, file count, decimal sizes, digest syntax and exact total. Paths reject traversal, absolute/drive/UNC forms, controls, normalization differences, case collisions and file/parent conflicts. The ZIP directory scanner rejects encryption, links/special modes and malformed or oversized directory metadata. ZIP names and sizes must exactly match the declared file set. Admission binds selected game, `local_player_id=local` and the active installation's save group (`SaveManager.kt:L200–214`). Installed manifests originate from signed, identity-bound admission (`data/HallRepository.kt:L318–330`; `transfer/Installation.kt:L252–260`).

Preview is not presented here as complete integrity verification. Confirmation rechecks the private archive hash, then rechecks compatibility under `operationLock`. Expansion bounds each write against both per-file and aggregate budgets; every completed file is synchronized and hashed before publication. `SaveSwap.treeMatches` independently checks the staged tree (`SaveManager.kt:L232–255`; `SaveSwap.kt:L23–29,L72–78`). Thus a forged digest or decompression overrun cannot publish a replacement.

Before expansion, import checks space and retains a local ZIP of existing committed data. An owner record precedes staging creation. The swap journal captures old/new ownership, operation id, metadata and previous index before same-volume renames; Room index publication follows the new directory. Recovery keeps a complete, matching indexed new tree, otherwise restores the old directory/index, and preserves unresolved recovery records. Retry recognizes an already committed import id. Cold initialization recovers before readiness (`data/HallRepository.kt:L165–176`); launch recovers before preflight (`runtime/SessionController.kt:L202–215`). The other import caller, explicit rollback, uses the same validated transaction (`transfer/ContentRollback.kt:L59–87`).

Former pre-journal orphan and ancestor-durability concerns have current protections: `SaveImportDraft.kt:L11–32` registers and reclaims staging; `DurableDirectories.kt:L11–21,L54–57` synchronizes new directory entries and existing ancestors. These are not repeated as open findings.

Runtime exclusion checks unfinished sessions plus held or uncertain kernel ownership and explicitly requests that the player end the game. Session creation persists ownership under the same operation lock before native preparation. Confirmation processing disables duplicate/cancel actions. Successful import clears pending data and reports manual restart; its chain contains no launch or rotation call. MainActivity is portrait (`android/app/src/main/AndroidManifest.xml:L13`).

## Searches, findings and remaining evidence

Scoped searches found 8 entrypoint/callback lines, 33 schema/identity/hash lines, 18 journal/owner/phase lines and 26 lock/idle lines; their relevant bodies and callees were opened. `startActivity|requestedOrientation|SCREEN_ORIENTATION|\.launch\(` returned zero matches across SaveExchange/SaveManager/SaveSwap. The JSON records exact patterns, scopes and evidence. The separate preservation exporter explicitly marks `ordinary_save_import=false` (`transfer/RecoveryAccess.kt:L29–62`); it is not the normal backup format.

**Findings: none. Open source questions: none.** Actual SAF persistence/revocation behavior, interruption recovery on Android and native readback remain unexecuted acceptance evidence, not residual source defects. Experimental commercial-game save layouts and unrelated requirements were not reviewed.
