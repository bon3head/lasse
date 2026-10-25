# U0 gate rulings 2 (Plan Auditor, 2026-10-25 3:09 PM ET), for spec/SPEC_V2.md 73cb396f, after Verdict's 3:08 PM ET FAIL
Log-only per v1.22g. Neither SPEC_V2 73cb396f nor U0_GATE_RULINGS 30000a3b is edited. Plan Auditor missed item 1 at the 3:02 PM gate. That line loosened AMENDMENT_2, and this file restores the amendment's text.

1. B2 rho_hat pin (binding, restores AMENDMENT_2 a49d8b5b line 7). SPEC_V2 line 175's phrase "estimated by Verdict from its prior U2b.2 records" is read as "estimated from the U2b.2 v2 outputs at PR #14, commit d71b642, only".
   - Verdict computes rho_hat once, before the seal.
   - It logs the value, the input file paths and their sha256 into receipts.
   - rho_hat is not re-estimated after the seal or from any other records. sigma_D is still recomputed after the seal per AMENDMENT_2 line 9.
   - Toy: rho_hat logged with source d71b642 and input hashes PASSES. rho_hat from any other commit or record set, or re-estimated after the seal, FAILS the B2 gate.
2. C2 event_id idempotency (log-only; schema swipe_event a5f41aad is unchanged, and it has additionalProperties false). event_id is not stored in the SwipeEvent doc.
   - C2 records it through the A1 Store meta API: set_meta(paper_id, "event_id:<uuid>", {"feed_id", "rank"}).
   - It checks get_meta before writing a SwipeEvent.
   - Toy: the same event_id posted twice writes 1 SwipeEvent and 1 meta row (PASS). It FAILS if it writes 2 events, or if event_id appears in a SwipeEvent doc (which also fails schema validation).
3. D3 download body (log-only; schema handoff_package 751446a4 is unchanged). The .json download is the package's hash body: the package without package_sha256, so its sha256 equals package_sha256. It is not a HandoffPackage instance and has no schema-validation bar. The stored package keeps package_sha256 and validates as before.
   - Toy: the download's sha256 equals package_sha256 and the stored package validates (PASS). A download with package_sha256 embedded whose sha256 still equals package_sha256 is impossible, so a claim of one FAILS.
