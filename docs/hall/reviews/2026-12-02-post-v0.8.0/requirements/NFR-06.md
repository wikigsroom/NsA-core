> First-pass source record / 一审源码记录。Final classification and scope / 最终分类与范围：[English](../../../post-release-review-v0.8.0-2026-12-02.md) · [简体中文](../../../post-release-review-v0.8.0-2026-12-02.zh-CN.md). These records do not accept a game/APK/deployment.

## NFR-06 — Transport, signing and staff identity

> 采用 HTTPS、发行清单验签、完整性校验和后台身份验证。发布私钥、prod.keys、APK 签名材料不下发到玩家端；用户提交的诊断先脱敏，上传由用户主动选择。
> — requirements.json:3372–3390; 产品需求细则.md:1409–1422

**Verdict:** partial · source confidence high; two candidates await independent challenge. Revision: `e0de62874c0b531a95901fbffb4ae9bc220d6264` (HEAD verified). ADR 0013–0015 apply; public scope is original MIT 2048/Fifteen, private BotW separate. No deployment/device acceptance inferred.

**What this demands:** authenticated HTTPS, trusted signatures/byte integrity, protected credentials/logs, versioned root recovery, and explicitly previewed optional diagnostics without private inputs.

---

**Where enforcement lives / paths walked** (paths relative to repository; full references/search records in JSON):

- Android `Api.kt:36–78,130–170`: encrypted AndroidKeyStore vault, HTTPS, default certificates, redirects off; debug CA only loopback. Server `config.py:74–98` requires production HTTPS/OIDC/S3/independent signer; API/signer bind loopback behind operator TLS.
- Manifest/grant `app.py:277–304` → shared `approvals.py:14–70`; staff → OIDC/contract role/action/record/object scopes. Signer resolves committed approved facts and requested digest (`signing/main.py:48–69,122–141`). No production API private-key object.
- Enqueue → bundled-key/purpose/revocation/digest/signature (`Trust.kt:69–82`) → index/archive/file hashes (`TransferRunner.kt:147–170,247–255`; `Installation.kt:168–195`) → recovery. Installed exception remains exact-digest/policy bound; pending updates reverify retained envelopes and APK certificates.
- Signed monotonic policy/revocations persist and reload (`PolicyState.kt:7–33`; `HallRepository.kt:152,352–374`); active root requires replacement before revocation (`app.py:417–428`). New-App trust replacement and separate signer escrow/same-pin restoration are documented.
- Feedback unchecked option → full preview → explicit confirm → same ZIP hash (`HallApp.kt:661–711`) → owner/expiry/hash/closed-schema checks (`app.py:317–340`; `diagnostics.py:9–25`). Whitelists and public release input allowlist isolate private data.

---

| Rule (verbatim) | Verdict |
| --- | --- |
| NFR-06.01 生产全部 API/对象传输使用 HTTPS，内容受可信签名及完整性约束，管理端独立鉴权。 | partial / high: core controls present; F1/F2 below. |
| NFR-06.02 随机凭证存安全本地存储，日志默认脱敏，不使用证书校验关闭或硬编码管理 token。 | implemented / high: hashed random server credentials, encrypted vault, memory-only staff token, reference-only audit/logging; no disabled certificate check found. |
| NFR-06.03 签名根、轮换和撤销有版本与恢复流程；不接受 payload 自带未知根直接建立信任。 | implemented / high: fixed roots/purposes, persistent epochs/revocations and documented replacement/recovery. Offline unseen revocations remain unavailable. |
| NFR-06.04 用户可预览诊断并选择上传，私钥和原始游戏数据不进入玩家端或 Git。 | implemented / medium: same previewed report, explicit choice, closed attachment validation, isolated signing and public allowlist. No complete Git-history/APK audit. |

---

**Candidates / how partial was reached:**

**F1, code_gap:** Create applicable Eold, later review with another nonempty evidence list, then block. Restoration review may reselect Eold: `app.py:623` replaces links, `653–654` snapshots only linked IDs, `approvals.py:64–68` checks ID absence/result/runtime but no creation time. ADR 0015:5 requires newly recorded applicable evidence. The shared API/signer guard can accept this pre-block record. Requires scoped independent reviewer plus publisher, current rights and qualifying result; exact fact hashes, owner/blocker separation and normal download checks remain. Suggested fix: server-assigned block generation/evidence ordering. No actual unblock/signature was performed.

**F2, conditional_risk:** An issuer subject `org/Staff-A` is looked up exactly (`auth.py:73–80`), but UI encodes it into ordinary single-segment role routes (`admin/app.js:26,53`; `app.py:793–796`). After normal percent decoding, slash is not representable; no subject-in-body assignment alternative exists. Expected limitation: assigning/revoking this issuer subject, not privilege escalation. Colon/uppercase work in the existing fixture; path Id-schema drift alone does not prove rejection. Suggested fix: bounded opaque subject in body or reversible path-safe reference. Actual issuer and harmless route fixture remain unverified.

---

**Searched:** `blocked_at|blocked_revision|blocked_evidence_ids|require_release_approval|reviewed_facts` found no temporal freshness comparison; `subject_id|principal_id|StaffSubject|OIDC` found exact lookup/one-segment routes; TLS-override searches found only restricted debug CA. Diagnostic searches found closed whitelists. Selected tracked secret/private path names: zero matches. Failed Windows wildcard/missing-path searches were corrected; noisy broad document search is not absence evidence. No ignored probe was opened/used.

**Coverage:** Read approval/restoration, opaque URN, credential, diagnostic, endpoint/revocation/roles, isolated signer, signature and pending-envelope tests; none rerun. Existing tests omit pre-block unlinked evidence and slash subjects. Full identities/locations are in JSON. Existing OPT-01–56 controls remain credited.

**Open questions / limits:** Source only; no probes, signing, app mutations, network/browser/device/VM or private inputs. Only this pair written. Proxy/S3/JWKS redirects, real subjects, OS/DB/RLS grants, secret history, actual APK/phone/rotation recovery unverified. RLS SQL is a deployment example. Third-party TLS/JWT/routing internals, native logs and complete archive/cancellation/recovery transactions not recursively audited. Local invited publisher accepts its supplied endpoint with certificate checks/no redirects; not reported as a production-path defect. User-deferred gates stay open.
