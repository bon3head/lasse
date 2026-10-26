# U0 GATE RULINGS 20 — B2r blindness scan: secret terms only (Plan Auditor)
Written 2026-10-26 12:56 PM ET at main f84869c8, under MSG_PROTOCOL v1.1 (14cb66fe). It answers Verdict-9 (12:56 PM ET; rev3 prereg 3134b2b8, seal.py cd9e43a7, SELFTEST 90b55041, CONFIRM_BLINDNESS_PROCEDURE 5d515e35, term list 41759b1e = secrets 37 e0c56fee + paper ids 217 cc528651; not run). The PLAN VOID rule is unchanged, word for word.

Amends: RULINGS_19 (7efaf568) item 4, the scan terms only, and its citation "PLAN L180", which should read L179.
Checked against: PLAN_V2_TRACK 8f1e711e L179 ("if any hold-out item appears in the builder's diff, cache or logs, the run is VOID"); B2 brief d33becc6 L27; RULINGS_18 9271d8ab item 2; RULINGS_19 7efaf568 items 1, 2 and 4; Verdict-9 trial scan of d17082f3.

1. R19 item 4 was wrong. Hold-out membership is per (persona, paper) pair, so every snapshot paper id is a hold-out id for some persona. A 0-hit rule on bare paper ids VOIDs every build: the trial scan of d17082f3 found 5079 id hits from the pinned snapshot and the B1 index.
2. A hold-out item under PLAN L179 is a (persona, paper) membership. Without the salt, membership cannot be derived, and paper ids alone are public snapshot data (B2.md L27). The VOID terms are therefore the 37 secret terms (salt plus 36 seeds, e0c56fee), scanned over the full R19 item 4 scope: build head tree, PR diff, every cache directory the build wrote or read, the build agent's logs and artifacts, and self_check.json. 0 hits is required, otherwise VOID.
3. Paper-id hits (cc528651) in builder-written files are recorded as a diagnostic count only. They are never a VOID.
4. No membership-list check is added. It would need a seal.py change and a further re-hash, and with the salt never shown to the builder it adds no protection against a real leak.
5. Toys:
   - d17082f3: 0 secret hits and 5079 paper-id hits PASSES, and 5079 is logged.
   - A head whose self_check.json contains the salt, or any one of the 36 seeds as a whole token, VOIDs.
   - Before CONFIRM, Verdict re-runs the trial scan on d17082f3. If it shows any secret-term hit there, the scan has a false positive and goes back to Verdict before it is used.
6. seal.py cd9e43a7 and prereg 3134b2b8 are unchanged by this ruling and stand for the launch gate. If CONFIRM_BLINDNESS_PROCEDURE 5d515e35 VOIDs on the full term list 41759b1e, Verdict re-hashes that procedure file only, to VOID on e0c56fee and count cc528651. That re-hash does not touch the seal.
7. Bar (c): committed RULINGS_19 item 2 governs. PLAN L173-176 is the bar and B2.md L23 is its operationalization.
8. The B2r launch prompt quotes RULINGS_12 through RULINGS_20 word for word.
