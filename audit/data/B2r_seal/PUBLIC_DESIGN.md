# B2r seal: public design summary (Verdict). Contains no salt, no seed and no hold-out id.

Sealed 2026-10-26 ~12:27 PM ET. NOT RUN. It needs the Plan-Auditor-gated B2r build head.
- SEAL_PREREG.md sha256 7c495f9c6a18ec6d8fc44f1469a2e997332575c3cbf9806170bf568c07065b7d
- seal.py        sha256 3c60eb451c04274effd7f680b11047dacdc98f3e8f6abe8a6cbf1f2edfe3613e
- Rulings applied (main 8f24f1cb): R11 7e958dae, R12 c9362168, R13 d5f600ab, R14 25585974, R15 267ec9a3, R16 e035aaeb.

## Design
- Population: B2R_PERSONAS 7ef352fb (150 entries), loaded through the Plan Auditor 11:55 AM ET in-process override.
- J = 43 personas, m = 6 units each, unit = per-persona mean, n_eff = J (R12, R14, R16).
- Secrets: a fresh split salt and a fresh list of 36 seeds, both from Python `secrets`. The code asserts they share nothing with the burned seal 88a24f42 (the same list the pilot and both re-pilots used). The builder never sees them.
- Walk: go forward through the catalog from entry 1, never past entry 150. For each persona, keep the first 6 usable units in seed-list order. A persona with fewer than 6 usable units out of 36 is skipped and logged as excluded under its kind. Partial units are never scored.
- 20% guard: checked once, when 43 personas are seated or when the walk passes entry 150.
- Outcomes before scoring:
  - Fewer than 43 personas seated by entry 150, or a guard result above 20%: B2 CLOSED FAIL.
  - Pooled degenerate-unit share above 40%: STOP.
  - A kind with 0 seated personas: ASK-JUSTIN.
  - The run logs seated and excluded counts per kind.
- Arms:
  - v1 is the harness `_attach_ndcg`.
  - random is the pinned b0047741 arm.
  - rec-v3 is the build head's RecV3 with seal E1 embeddings fad2bd19/a8ea6e46.
  - All three report NDCG@8 on the hold-out.
- Bars (unchanged wording):
  - (a) v3 beats random and (b) v3 beats v1. Each uses a two-stage paired percentile bootstrap: resample personas, then seeds within each persona. B = 10,000, seed 616850301, one-sided LB95 > 0.
  - (c) is per persona for syn_cs_lg and syn_cs_cl, using a seed-level bootstrap. It is NOT EVALUABLE, and the result goes to ASK-JUSTIN, if either persona is not seated.
  - Sizing re-check: FAIL if n_eff < 43. J*_post is logged as a diagnostic only.
  - Secondary bar: not run by Verdict. VOID is checked at CONFIRM against a private hold-out manifest; only that manifest's hash is published.
- Head binding: the build head SHA, plus its commit and tree json, are passed at run time. The prereg does not change. Pinned inputs must match both their sha256 and their head-tree blob. The run refuses the d17082f3 build.

## Checks done (no fresh secret used)
- `--selftest`: PASS (SELFTEST.txt 10cd64e4). It covers the R13, R14, R15 and R16 toys, the ICC and J* toys, the kind-mix ASK-JUSTIN toy and the B2.md bar toys.
- Burned-input plumbing run on d17082f3 with the burned 88a24f42 inputs: 4.0 wall-min. This is not a B2 score.

## Projection
About 4 wall-min of compute. At the re-pilot's measured rate (2.38 wall-min per 218 units), about 330 examined units take about 3.6 min; the plumbing run measured 4.0 min with all three arms. The whole seal pass is roughly 15-20 agent-min, within R16's ~33 and the 60-min cap.

## Open gaps (for the Plan Auditor / Axiom)
- G1: bar (c) when one of its personas is skipped.
- G2: whether the post-seal J* should gate.
- G3: the secondary bar is not run by Verdict.
- G4: the 11:05 AM ET conditions 1-8 are not on main, and Axiom's R15 item 5 re-confirmation is not logged.
- G5: the RecV3 API should be pinned in the launch prompt.
- G6: outcome classes for STOP and ASK-JUSTIN.
