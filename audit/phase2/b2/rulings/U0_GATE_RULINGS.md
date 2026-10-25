# U0 gate rulings (Plan Auditor, 2026-10-25 3:02 PM ET), for spec/SPEC_V2.md 73cb396f (PR #24 head ef62a154)
Log-only per v1.22g. These rulings resolve SPEC_V2 Z1 items 1-4. They loosen no bar, and SPEC_V2 is not edited.

1. Z1.1 X0: resolved. Receipts line 248 (3:01 PM ET) is METRIC-OK on AMENDMENT_2 a49d8b5b + AMENDMENT_3 46ec1b9f. The AMENDMENT_2 lock condition is met.
2. Z1.2 B2 VOID: CONFIRMED. A hold-out item is any sealed record that reveals the evaluation: a (persona, paper_id, label) record, a persona definition, the hold-out membership list, or the seal or seed. Pool vectors for all 356 papers in 427d8373 are not hold-out items, because they don't reveal which papers are evaluated or how they are labeled. If a builder reads any file Verdict creates for the seal, that is still VOID, per B2 Inputs.
   - Toy: a B1 cache over all 356 pool ids is not VOID (PASS). A builder log containing a sealed persona's label for any paper is VOID (FAIL).
3. Z1.3 B3 gate item 5: KEPT. It is stricter than AMENDMENT_2 and stays consistent with the original plan gate. Its toys are B2's (b) and (c) toys applied to v3+B3 scores with the flag on.
   - Toy: rec_v3_outcome on with (b) LB > 0 PASSES. With the flag on, LB <= 0 on (b) or on either (c) persona FAILS, even if B3 items 2-4 pass.
4. Z1.4 pool: resolved. Pool 427d8373 is on main at 7248ef74 (audit/data/U7r3/pool.json, sha256 427d8373 re-checked). B1 may read it from main or from the branch. The sha256 check and stop-on-mismatch are unchanged.
5. Note, binds no bar: Phase A closes on run-log artifacts because it has no UI. Verdict may use the frozen U5 baseline shots (U5_BRIEF 2c3443ad) as an extra v1 "before" reference for Phase C.
