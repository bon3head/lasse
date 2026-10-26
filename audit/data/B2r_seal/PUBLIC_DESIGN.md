# B2r seal: public design summary, rev3 (Verdict). Contains no salt, no seed and no hold-out id.

Rev3 sealed 2026-10-26 ~12:53 PM ET under RULINGS_18 and RULINGS_19. NOT RUN. It needs the Plan-Auditor-gated B2r build head.
- SEAL_PREREG.md sha256 3134b2b80c7882e3d8145a8268a01043fb25dd6bea45013d155fdc7b4bada253
- seal.py        sha256 cd9e43a739b146e1002bf85d096186e21de83947286b035d81aedcb6bc02322c
- SELFTEST.txt   sha256 90b550411d7e40a759cfd303e0d1ad5e282749a6d1eb839e20b3b84723a33c21 (SELFTEST PASS)
- Blindness term list (private, 600): BLIND_TERM_LIST.txt sha256 41759b1e645451ded0ab91ca855dcc57aba1d3c05da1efd23500c5f0f394eb2d
  (secrets part e0c56fee..., hold-out-id part cc528651...); procedure CONFIRM_BLINDNESS_PROCEDURE.md 5d515e35...
- Superseded rev1 (12:27 PM ET): SEAL_PREREG.md 7c495f9c..., seal.py 3c60eb45..., public design 0024db46...
- Superseded rev2 (12:40 PM ET): SEAL_PREREG.md d86c0fea..., seal.py 666ef632..., public design 6e596bc7...
- Rulings applied: R11 7e958dae, R12 c9362168, R13 d5f600ab, R14 25585974, R15 267ec9a3, R16 e035aaeb (main 8f24f1cb); R17 dd1ecf3a (main 1143ef04); R18 9271d8ab (main 6ba4f718); R19 7efaf568 (main 4ff8400f).
- Binding text: PLAN_V2_TRACK 8f1e711e L169-185 and spec/briefs/B2.md d33becc6 L20-32, quoted word for word in the prereg.
- Changelog: rev2 under R17: adapter removed, constructor pinned, Axiom-6 toy. rev3 under R18 + R19: bars quoted word for word (C5), C2 disjointness counts, C3 blindness scan and term list, C4 pre-scoring STOP, B2.md L30 (c) toys. Bar logic unchanged. The salt and seeds are the same as rev1. They have never been used by any scoring run and were not regenerated.

## Design
- Population: B2R_PERSONAS 7ef352fb (150 entries), loaded through the Plan Auditor 11:55 AM ET in-process override.
- J = 43 personas, m = 6 units each, unit = per-persona mean, n_eff = J (R12, R14, R16). Axiom METRIC-OK, 12:15 PM ET: J* = 43 at m = 6, σ_P 0.13100, ρ 0.40909 (cd5ad037).
- Secrets: a fresh split salt and a fresh list of 36 seeds, both from Python `secrets`. The builder never sees them.
- C2 (R18 item 1 as amended by R19 item 1): a shared salt or any shared seed with the burned seal 88a24f42 VOIDs the run before any unit is examined (measured now: 0 and 0). Hold-out overlap with 88a24f42 is recorded as counts only, never a VOID; nothing is excluded and the salt is not redrawn. Measured before hashing on syn_cs_cl and syn_cs_lg: 20 shared pairs / 57 shared paper ids (chance level for a 20% per-pair split over the same 217 papers).
- C4 (R18 item 3): before scoring, any head-tree category or paper-metadata path other than the five present at d17082f3 (at their d17082f3 blobs) STOPs the run and returns it to the Plan Auditor. Empty at d17082f3 and at main 4ff8400f. RecV3 categories and texts come from snapshot 2d1e802a and their sha256 is logged.
- Walk: go forward through the catalog from entry 1, never past entry 150. Each seated persona gets its first 6 usable seeds in pre-registered list order (R15, R17 item 5 / Axiom-6). A persona with fewer than 6 usable seeds out of 36 is skipped and logged as excluded under its kind. Partial units are never scored.
- 20% guard: checked once, when 43 personas are seated or when the walk passes entry 150.
- Outcomes before scoring:
  - Fewer than 43 personas seated by entry 150, or a guard result above 20%: B2 CLOSED FAIL.
  - Pooled degenerate-unit share above 40%: STOP.
  - A kind with 0 seated personas: ASK-JUSTIN.
  - A STOP or ASK-JUSTIN leaves B2 open until Justin decides (R17 item 6).
- Arms:
  - v1 is the harness `_attach_ndcg`.
  - random is the pinned b0047741 arm.
  - rec-v3 (R17 item 4) is built exactly as feed_for_user L334-340: `RecV3(E1 embeddings, seed, categories=..., texts=title + " " + abstract)` from the pinned snapshot, then `.fit(profile, events, store=None)` with rec_v3_outcome off, then `.score(ids)`. There is no adapter. If `RecV3.__init__` is not exactly (self, embeddings, seed, categories, texts), the run STOPs before examining any unit.
  - All three report NDCG@8 on the hold-out.
- Bars. PLAN_V2_TRACK L173-179 governs and B2.md L20-27 is its operationalization (R19 item 2):
  - (a) v3 beats random and (b) v3 beats v1. Each uses a two-stage paired percentile bootstrap (personas, then seeds within each persona), B = 10,000, seed 616850301, one-sided LB95 > 0.
  - (c) is per persona for syn_cs_lg and syn_cs_cl: paired LB95 of (NDCG_v3 - NDCG_rand) > 0, seed-level bootstrap (B2.md L23, R19 item 2). PLAN's per-unit (c) toy is quoted, not run; B2.md L30's PASS and FAIL toys run in SELFTEST (R19 item 3). If either persona is skipped, (c) is NOT EVALUABLE and the result is ASK-JUSTIN, not a FAIL (R17 item 2).
  - Sizing: FAIL if n_eff < 43. J*_post is logged as a diagnostic and never FAILs (R17 item 3). PLAN's "sigma_h 0.0896" sizing is quoted and marked superseded by R14 item 2.
  - Secondary bar (at least 0.7269): quoted, NOT RUN by Verdict; the launch prompt names the owner (R17 item 6, R19 item 5).
  - VOID (PLAN: "diff, cache or logs"): at CONFIRM Verdict scans the build head tree, the PR diff, every cache dir the build wrote or read, the build agent's logs and artifacts, and self_check.json against the pre-computed term list (salt, seeds, hold-out paper ids). 0 hits required, otherwise VOID (R19 item 4). Only hit counts and the term-list hash are reported.
  - Open gap G7: every snapshot paper id is a hold-out id for some catalog persona, so pinned pre-existing files (the snapshot, the B1 index) hit by construction (proxy scan of d17082f3: 0 secret hits, 5079 paper-id hits). This needs a Plan Auditor ruling before CONFIRM.
- Head binding: the build head SHA, plus its commit and tree json, are passed at run time; the prereg does not change. Pinned inputs must match both their sha256 and their head-tree blob. The run refuses the d17082f3 build.

## Checks done (no scoring run; fresh secrets read in memory only for the C2 counts and the term-list files)
- `--selftest` rev3: PASS. Rev3 adds these toys: C2 (salt 0 / seeds 0 / 20 shared pairs PASSES and logs 20; one shared seed or a shared salt VOIDs); C4 (empty list PASSES; adding audit/data/B2r/category_fill.json, a paper_metadata.json, or a changed snapshot STOPs); B2.md L30 (c) PASS and FAIL; blindness scan (0 hits PASSES; a hold-out id in the agent's log or in test_rec_v3.py VOIDs).
- Rev2 toys, still run:
  - R17 item 5: usable seeds 1,2,4,5,7,8,9 seat 1,2,4,5,7,8; seating 2,4,5,7,8,9 FAILS.
  - R17 item 4: the pinned signature PASSES; no categories or an extra keyword STOPs; d17082f3 blob 40b83831 PASSES.
  - R17 item 3: n_eff 43 with J*_post > 43 goes on to the bars; n_eff 42 FAILS.
- A toy-profile smoke check of the rev2 RecV3 construction on the 217 snapshot papers ran with no secret.
- The rev1 burned-input plumbing run on d17082f3 (4.0 wall-min, not a B2 score) was not repeated.

## Projection
About 4 wall-min of compute (2.38 wall-min per 218 units, about 330 units; the rev1 plumbing run measured 4.0). The seal pass is about 15-20 agent-min, within R16's ~33 and the 60-min cap.

## Gaps
- G2, G4 and G5: closed by R17.
- G1: confirmed by R17.
- G3 and G6: log-only (R17 item 6).
- G7: open, blindness-scan paper-id scope (above).
