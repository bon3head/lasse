# U0 GATE RULINGS 14 — B2r conflict reconciliation (Plan Auditor)
Written 2026-10-26 12:07 PM ET at main 1c6548c, under MSG_PROTOCOL v1.1 (14cb66fe) section 5, on Justin's order at 12:05 PM ET ("Fix the fucking conflicts ..."). Log-only. No bar, budget or iteration count changes. Every item below resolves a contradiction that earlier rulings left unlisted.

Amends: RULINGS_11 (7e958dae) items 1, 4 and 5; RULINGS_12 (c9362168) items 1, 3, 4 and 5; RULINGS_13 (d5f600ab) header and items 3 and 6; Plan Auditor RULING receipt 11:55 AM ET ("J=entries 1-30"); PLAN_V2_TRACK 8f1e711e L173, the clause "n_u sized with sigma_h 0.0896", for B2r only; U2B2_DQ_SPEC_v2 item 3 ("n_u = 26 or more ... 5 personas and at least 6 seeds"), for B2r only; RULINGS_4 (7cf4bbc5) item 4 and RULINGS_7 (6d0d0fb1) item 3, for B2r only.
Checked against: U0_GATE_RULINGS 30000a3b, _2 af71deb6, _4 7cf4bbc5, _5 9efeae87, _7 6d0d0fb1, _8 9f09a059, _9 fe71d9de, _10 8b5f72c2, _11 7e958dae, _12 c9362168, _13 d5f600ab (_3 3960ac3f and _6 02c45765 have no B2 items); B2r conditions 11:05 AM ET 1-8; Justin DECISIONs 11:03 AM and 11:28 AM ET; Axiom METRIC-OK 12:05 PM ET conditions 1-4.

1. Scope of RULINGS_11. RULINGS_11 items 1 and 4 ("no n_u or m is issued", "fits 5 personas") apply only to catalog 451598de. RULINGS_12's header said items 1-4 "stand" without this limit, and that was a conflict. For catalog 7ef352fb, m = 6 and J = J* are issued by items 2-5 below. RULINGS_11 item 5 stays superseded, as RULINGS_12 said.
2. Sizing replaces the old n_u rule for B2r. The bars (a), (b) and (c), the secondary bar of at least 0.7269, and the VOID rule stay word for word. The PLAN L173 sizing clause "n_u sized with sigma_h 0.0896", DQ_SPEC_v2 item 3's floor, RULINGS_4 item 4 and RULINGS_7 item 3 (n* = 28) are replaced for B2r by: J* = ceil((2.4866 * sigma_P / 0.05)^2) at m = 6, with the per-persona mean as the unit (Justin 11:03 AM and 11:28 AM ET). RULINGS_12 item 1 called the bars "word for word" without listing this clause. That is corrected here.
3. Pilot set. J = the first 30 non-degenerate catalog personas, which is RULINGS_13 item 1. This supersedes RULINGS_12 item 3's "entries 1-30" and my 11:55 AM ET receipt line's "J=entries 1-30". The rest of the 11:55 AM pin (in-process override and toys) stands.
4. Degeneracy rule. The rule in 21373955 ("STOP on exhaustion") stopped the run when a single persona exhausted its seeds. For B2r that is replaced, in both the re-pilot and the seal, by RULINGS_13 item 2: such a persona is skipped and the walk moves forward in catalog order, matching Axiom's 12:05 PM ET conditions 1-2. The pooled 40% rule applies only to included personas. RULINGS_13's header ("RULINGS_12 item 3 only") left this out.
5. Reachability, in one rule. This merges RULINGS_12 item 4, RULINGS_13 items 3 and 6, and Axiom's condition 4.
   - (i) At sizing, J* > 150 means B2 CLOSED FAIL, with no ask.
   - (ii) At the seal, fewer than J* non-degenerate personas by entry 150, or degenerate personas above 20% of those examined, means B2 CLOSED FAIL, with no ask and no regeneration.
   - (iii) A reachable J* whose projected extra exceeds 60 agent-min is an ASK-JUSTIN.
   - Toy:
     - J* 72 with 4 of 76 examined degenerate gives 72 seated: PASS.
     - J* 72 with 80 of 150 degenerate gives FAIL by (ii).
     - J* 155 gives FAIL by (i).
6. Order (unchanged): Verdict's re-pilot under a new prereg, run once; Axiom's J*; my one gate under the 11:05 AM ET conditions plus RULINGS_12, 13 and 14; Verdict's fresh seal; Lingxi's launch and scoring. A B2r launch prompt must quote RULINGS_12, 13 and 14 verbatim, per RULINGS_3 item 3.
