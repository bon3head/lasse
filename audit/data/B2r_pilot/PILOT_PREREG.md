# B2r SIZING PILOT PREREG (Verdict) — written 2026-10-26 11:23 AM ET, before the pilot run
Authority: RULINGS_11 item 3 (audit/phase1/U0_GATE_RULINGS_11.md sha256 7e958daee1e6136b3c58230c462df1eafc95e1f7f9e0c8647fd770c2e0590d52, on main 123043e5); receipts L396 DECISION, L397 METRIC-BAD, L398 RULINGS.
NOT A B2 SCORE. No bar (a)/(b)/(c)/sizing is computed; no bootstrap, no PASS/FAIL; never counts toward B2's kill counter.

## Code revision (the only change vs seal 88a24f42)
PR #30 head d17082f3f70b7f57a9cf2f3d80d88fa8e601dc98. compare e92a3237...d17082f3 = 1 commit, 3 files: rec_v3.py (blob 40b83831, sha256 f8506d38),
tests/test_rec_v3.py, audit/data/B2/self_check.json (the last two unused at runtime). Head tree = copy of the seal head with rec_v3.py replaced;
211 materialized files blob-verified vs the d17082f3 tree (tree json sha256 53a18446a101cc734cd08da1402f505c6eb393510acf56a229dd9f0cf8b6aab4); pilot.py re-verifies the blob sha of every repo module it imports.
RecV3 is called exactly as in the seal (categories=snapshot tags, no texts=): all 217 snapshot papers carry >=1 tag, so the new texts path is inert.

## Inputs (burned only; no fresh hold-out)
Seal PREREG 88a24f42 (read in memory: split_salt, 36-seed list; never printed). Snapshot 2d1e802a, personas 451598de, harness d9f34835 (d71b642 fixtures),
embeddings seal E1 index fad2bd19 / vectors a8ea6e46 (B1 vectors 7669804a, index b3aae6ee), schema a5f41aad, embeddings.py 33a3ed4c,
recommender.py 5038aec8, scoring_loop.py 6e9fc9a8; all pinned full-length in pilot.py and asserted before any unit is built.

## Design (= seal)
J=5 personas (seal catalog order), m=6; seal replacement rule (walk seed list, skip degenerate, STOP on exhaustion or pooled share >40%).
Arms: rec-v3 (seal call, profile, events, top-8 by (-score, id)) and random b0047741 (salt u2b2-v2-v122b). LASSE_FLAGS unset. v1 arm not run (not in D).

## Statistics
D = NDCG@8(v3) - NDCG@8(random) per unit on rel_holdout_eval (bar (a) definition).
sigma_P = SD ddof=1 of the 5 per-persona mean D. sigma_unit = SD ddof=1 of D over 30 units.
ICC(1) = one-way ANOVA (MSB-MSW)/(MSB+(k0-1)MSW), k0=(N-sum n_i^2/N)/(J-1) not floored (=6 here); report raw and floored max(0,rho).
Reference J* = ceil((2.4866*sigma_P/0.05)^2) (Axiom computes the official one). Toys in pilot.py: {0},{1,1,2} -> k0 1.5, rho 0.6667; J*(0.040)=4, J*(0.050)=7.

## Output and discipline
Output JSON: aggregates, degenerate-replaced count, examined count, hashes only. No per-persona values, names, seeds, paper ids or labels stored or printed.
pilot.py sha256 3a62c0f6becfc348f1aa60155ab01d4cd739b96de384655d865a0be4fd224499. Runs ONCE (venv-t python, env -i, HF_HUB_OFFLINE=1, temp HOME); output O_EXCL 0600. No re-run after any number.
