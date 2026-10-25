# PLAN_V2_TRACK amendment 2 (2026-10-25 2:35 PM ET, Plan Auditor; re-gated once per v1.22g because it tightens locked bars)
Base: PLAN_V2_TRACK.md v2.3 8f1e711e plus AMENDMENT_1 5a0a6cd3. Source: Axiom X0 METRIC-BAD, audit/data/X0/stats_check.md at commit 048add91 (sha256 on disk c1c3a2e4ac44ecae421f35b11a5402b73cedcfa992f80c26be71db383eb17e94).
This amendment replaces the bar text below. Nothing else changes.

## B2 rec-v3 ranker (replaces the primary-gate sizing and bootstrap, bar (c), and the secondary bar)
1. Bootstrap: two-stage paired. Resample personas with replacement, then seeds within each drawn persona. Seed 616850301, B = 10,000, one-sided 95% LB.
2. Clustering: estimate rho_hat (the intraclass correlation of D within a persona) from the U2b.2 v2 outputs (PR #14, d71b642). Require n_eff = n_u / (1 + (m-1)*rho_hat) >= n*, where m is the number of seeds per persona.
   - Toy (Plan Auditor-derived): m = 3, n_u = 56, rho_hat = 0.5 gives n_eff = 28 >= 28, so it PASSES. rho_hat = 0.6 gives n_eff = 25.45 < 28, so it FAILS.
3. Sizing: n* = ceil(((1.645 + 0.8416) * sigma_D / 0.05)^2), using the paired-difference SD sigma_D, not sigma_h.
   - Provisional sigma_D = 0.1055 (from v1 vs random: mean +0.014, LB95 -0.0092, n = 56), which gives n* = 28.
   - After Verdict seals the hold-out, sigma_D is recomputed from the U2b.2 outputs for contrasts (a) and (b), and the max is used.
4. Bar (c) (replaces "each has mean hold-out NDCG@8 > 0"): for each p in {syn_cs_cl, syn_cs_lg}, the paired LB95 of (NDCG_v3 - NDCG_rand) over that persona's units must be > 0, using a seed-level bootstrap within the persona.
   - Toy: v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 on each gives all differences > 0, so it PASSES. v3 = rand on every unit gives LB = 0, so it FAILS.
5. Secondary bar: PASS iff NDCG_sealed(v3) >= 0.7269, strict no-regression, with no tolerance.
   - Toy: 0.7269 PASSES. 0.7268 FAILS.
   - Known false-fail rate if v3 truly equals v1: about 50%. This is accepted, and no tolerance may be added after sealing.
6. Bars (a), (b) and (c) are AND-ed as an intersection-union test at alpha 0.05, with no multiplicity correction (Axiom: SOUND).

## B3 handoff-outcome signal (replaces the gate)
1. Before sealing, pre-register a seeded HandoffOutcome generator per hold-out persona. The outcome mix, topic assignment and seed are hashed into receipts.
2. Non-inferiority: LB95 of (v3+B3 - v3) > -0.01, using the two-stage bootstrap from B2.1.
3. Effect presence (both must hold):
   - The fraction of units whose top-8 changes must be >= 0.2.
   - The paired LB95 of delta-NDCG on outcome-topic items must be > 0.
   - Toy (Plan Auditor-derived): 1 of 10 units changes, which is 0.1, so it FAILS. 3 of 10 change, which is 0.3, so that part PASSES.
4. ran_failed toy: feeding ran_failed on topic X leaves topic-X item scores unchanged within 1e-12. Any move FAILS.

## D1 handoff package (replaces bar 2's definition of a match)
- A transcription match is norm(v_pkg) == norm(v_pdf), exact after stripping whitespace, % and trailing zeros. tolerance applies only to reproduction outcomes in D4, never to bar 2.
- The toy is unchanged: 76.1 PASSES and 76.4 FAILS, regardless of tolerance.
- Scope: 3 papers at 100% is an existence check. No pass rate may be extrapolated from it.

## D2 environment adapter (replaces bar 3's denominator)
- Bar 3 is scored per repo over R >= 6 distinct repos: at least 2 Python, 2 non-Python, and 2 with no detectable test runner. Those last must populate gaps[].
- Bars 1 and 2 cover the agent axis.
- The toy is unchanged.

## Screenshot rule (replaces the expected-set definition)
- E = S_touched x {normal, empty, error} x {390x844, 1280x800}. Verdict derives S_touched from the phase's Area paths in U0, never from the manifest.
- PASS iff E is a subset of keys(manifest) and, for every k, sha256(file_k) == manifest_k.
- Recommender phases also need before/after pairs whose Feed records share (persona, seed), with rec_version in {v1, rec-v3} and feed_id in the manifest.
- Toy: when Library is in S_touched, a manifest missing (Library, empty, 390x844) FAILS. A before/after pair with differing seeds FAILS. The complete set PASSES.

## Process
- Axiom checks this file once against stats_check.md (METRIC-OK or METRIC-BAD). There is no second round. U0 may not lock until METRIC-OK.
