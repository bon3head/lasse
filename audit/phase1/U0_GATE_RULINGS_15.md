# U0 GATE RULINGS 15 — B2r partially usable persona (Plan Auditor)
Written 2026-10-26 12:12 PM ET at main 723553bc, under MSG_PROTOCOL v1.1. Trigger: Verdict PILOT seq Verdict-2 at 12:12 PM ET (out cd5ad037, prereg 9f37d177), which asks for a rule for a persona with 1-5 usable units. Log-only. No bar, budget or iteration count changes.

Amends: RULINGS_13 (d5f600ab) item 2, the sentence "A persona counts as degenerate when every seed in the pre-registered list is degenerate"; RULINGS_14 (25585974) item 4, as to what counts as a degenerate persona; Axiom METRIC-OK 12:05 PM ET condition 1 ("0 usable units"), which is extended and needs Axiom's re-confirmation (item 3).
Checked against: RULINGS_11 7e958dae, _12 c9362168, _13 d5f600ab, _14 25585974; B2r conditions 11:05 AM ET 1-8; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET conditions 1-4; Verdict prereg 9f37d177 (STOP on 1-5).

1. Rule. A persona that cannot reach m = 6 usable units over the whole pre-registered seed list is degenerate, whether it reaches 0 or anywhere from 1 to 5. It is skipped exactly as in RULINGS_13 item 2: the walk moves forward in catalog order, the persona stays in the catalog, and it is counted as excluded per kind. Its partial units are never scored and never enter sigma_P, J* or any bar. Every seated persona contributes exactly m = 6 units.
2. Why this is valid. Whether a unit is usable depends only on labels and the split, never on rankings, so skipping on it is the same label-only selection Axiom accepted for a persona with 0 usable units. Keeping a short persona would make m unequal, and the n_eff formula assumes it isn't.
3. Toy:
   - A persona with 4 usable units out of 36 is skipped, and the next catalog entry reaching 6 out of 6 is seated (PASS).
   - Seating it with 4 units FAILS.
   - Extending its seed list past 36 FAILS.
   - A skipped persona whose units appear in sigma_P FAILS.
4. The re-pilot needs no re-run. cd5ad037 had no persona with 1-5 usable units, so this rule gives the same set. The rule binds at the seal and in the 20% guard of RULINGS_14 item 5(ii), where a persona with 1-5 usable units counts as degenerate.
5. Before the seal, Axiom re-confirms condition 1 as extended here, alongside J*.
