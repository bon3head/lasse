# U0 GATE RULINGS 16 — B2r seal pins from Axiom METRIC-OK (Plan Auditor)
Written 2026-10-26 12:13 PM ET at main 5fcafb5, under MSG_PROTOCOL v1.1. Trigger: Axiom METRIC-OK seq Axiom-2, 12:14 PM ET: official J* = 43 at m = 6 from re-pilot cd5ad037 (sigma_P 0.13100, rho 0.40909). Log-only. No bar, budget or iteration count changes.

Amends: RULINGS_13 (d5f600ab) item 3 and RULINGS_14 (25585974) item 5(ii), only as to when the 20% guard is evaluated.
Checked against: RULINGS_11 7e958dae, _12 c9362168, _13 d5f600ab, _14 25585974, _15 267ec9a3; B2r conditions 11:05 AM ET 1-8; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET conditions 1-4 and seq Axiom-2 items 1-3.

1. J* = 43 at m = 6 is official (Axiom, Axiom-2). It is reachable under R14 5(i). The 5(iii) projection is about 33 agent-min, under 60; Verdict confirms it from the re-pilot's measured rate before the seal. Axiom's 29-df upper bounds (55 at 80% confidence, 63 at 90%) are logged as information only. They change no bar, and J stays 43.
2. Fill rule. Axiom-2 item 1 matches RULINGS_15 item 1: fill each persona to 6 usable units from its pre-registered seed list, in order. If the list runs out first, the persona is degenerate and is skipped forward. Read this way, Axiom-2 item 1 serves as Axiom's re-confirmation of R15.
3. 20% guard timing. The guard is evaluated once, when J = 43 is filled or the walk passes entry 150, whichever comes first. It is never a running check. Toy:
   - 2 degenerate of 45 examined at fill (4.4%) PASSES.
   - 10 degenerate of 53 examined at fill (18.9%) PASSES.
   - 11 degenerate of 54 examined at fill (20.4%) is a FAIL under R14 5(ii).
   - A running check that STOPs at the first exclusion (1 of 1) is itself a FAIL of this rule.
4. Kind mix. The catalog cycles kinds in fixed order (7ef352fb: synthetic, synthetic, all_save, single_topic, timing_extreme, repeated). It is not sorted by kind. Entries 31-45 hold 6 synthetic, 3 all_save, 3 single_topic and 3 timing_extreme. The seal logs the seated count and the excluded count per kind (counts only). ASK-JUSTIN if any of the four kinds has 0 seated personas. Toy: a seated mix of {synthetic 17, all_save 9, single_topic 9, timing_extreme 8} logs and PASSES; a mix with timing_extreme 0 is an ASK-JUSTIN.
5. The B2r launch prompt quotes RULINGS_12 through RULINGS_16 verbatim, together with the 11:05 AM ET conditions 1-8.
