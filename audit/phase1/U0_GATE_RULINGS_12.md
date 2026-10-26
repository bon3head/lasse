# U0 GATE RULINGS 12 — B2r persona generator, re-pilot, re-size (Plan Auditor)
Written 2026-10-26 11:30 AM ET. Authority: Justin DECISION 11:28 AM ET verbatim "Yes, generate personas (~45 extra min)" (relayed by Grok Bot; budget word ~135 agent-min for B2r, i.e. B2r 90 + ≤60 extra; past 60 extra goes back to Justin). Supersedes RULINGS_11 (7e958dae) item 5 only. RULINGS_11 items 1-4 and 6 and the 11:05 AM ET B2r conditions 1-8 stand.
Inputs pinned: personas audit/phase1/U2B2_PERSONAS_v2.json 451598de86b272ae48eade45338572dca95efaa0fc6f3ab532e402d87d21e918; snapshot audit/phase1/U2B2_SNAPSHOT_v2.u2b2-only.json 2d1e802ae71a47b45b010e7ef20454eea80330f46c290b0132859889d92aefcb; pilot audit/data/B2r_pilot/ (PILOT_PREREG 21373955, pilot.py 3a62c0f6, out 9b7dbe8c) on main c370b712.

1. Estimand (Justin 11:03 + 11:28). B2r tests a generated persona population. Unit = per-persona mean over m=6 seeds; n_eff = J. Bars (a), (b), (c), secondary >= 0.7269 and VOID stay word for word (PLAN_V2_TRACK 8f1e711e L173-180); (a)/(b) bootstrap resamples personas. Bar (c) stays on syn_cs_cl and syn_cs_lg (catalog entries 1-2).

2. Generator, step 1 (owner Lingxi; 10 agent-min, kill at 20 or 3 FAILs). One script `audit/data/B2r_gen/gen_personas.py`, stdlib only, no network, no argv, writes `audit/data/B2r_gen/B2R_PERSONAS.json` (canonical JSON per spec) once. The builder has no free parameter; every choice below is fixed now:
   - Seed: rng = random.Random(int(sha256(b"lasse-b2r-personas-v1").hexdigest(), 16)). Fixed now, public, never changed after any number is seen.
   - E = snapshot tags with >= 20 papers, sorted ascending. At 2d1e802a this is [cs.AI, cs.CL, cs.IR, cs.LG, cs.SE] (counts 83, 72, 50, 72, 50); the script asserts it.
   - Entries 1-5 = the 5 non-degenerate personas of 451598de in catalog order (syn_cs_lg, syn_cs_cl, adv_all_save, adv_single_topic, adv_timing_extreme), byte-identical objects.
   - Entries 6-150 = g001..g145. Kind cycles [synthetic, synthetic, all_save, single_topic, timing_extreme], the same mix as entries 1-5. Per persona, in this RNG call order:
     - synthetic: categories [rng.choice(E)]; preference_seed rng.randrange(1, 10**6), redrawn on collision with any earlier seed.
     - all_save: categories sorted(rng.sample(E, 2)).
     - single_topic: t = rng.choice(E); categories [t]; topic_tag t.
     - timing_extreme: p = rng.choice(snapshot papers in file order); target_age_days = round((now - p.published_at) in days * 4) / 4, with now = the catalog's snapshot.now; categories [first tag of p that is in E, else rng.choice(E)].
   - The catalog keeps the other top-level fields of 451598de (schema, rounds_per_persona, collapse_share_threshold, query_seed_offsets, snapshot) and sets variant "B2R_PERSONAS v1 (RULINGS_12)".
   - No persona is dropped, edited or reordered after generation. Degenerate units are handled only by the seal's replacement rule, walking forward in catalog order.
   - Toys (all required, in script self-test, output saved):
     - T1 determinism: two runs give the same sha256 (PASS). The same check with seed string "lasse-b2r-personas-v2" gives a different sha, so an equality claim FAILS.
     - T2 validator: the generated catalog PASSES. A copy with a duplicate persona_id FAILS, a copy with a tag outside E FAILS, and a copy with entry 2 altered FAILS (entries 1-5 vs 451598de).
     - T3 count/mix: 150 entries and kind counts {synthetic 60, all_save 30, single_topic 30, timing_extreme 30} PASS; 149 entries FAILS.
   - Freeze: script and output sha256 are logged on main before step 2. After that, no regeneration. Any change means B2r FAILs (Justin 11:28 AM ET: unreachable means FAIL, no further ask).

3. Re-pilot, step 2 (owner Verdict). Sizing only; never a B2 score and never a kill count. Same design and code as PILOT_PREREG 21373955 (d17082f3, burned seal 88a24f42 seeds, arms rec-v3 vs random b0047741), with J = catalog entries 1-30 instead of the 5. Prereg is written and hashed before the run; it runs once. Output: sigma_P (29 df), sigma_unit, ICC(1), and hashes only.

4. Re-size, step 3 (owner Axiom). J* = ceil((2.4866 · sigma_P / 0.05)²), point estimate, as in RULINGS_11 item 4.
   - Reachable means J* <= 150, and Grok Bot's running B2r extra stays within 60 agent-min, with scoring projected from the pilot rate (30 units per 4 agent-min, per RUNLOG).
   - Not reachable means Grok Bot logs B2 CLOSED FAIL and v1 stays, with no ask. If 150 is reachable but the extra goes over 60, that is an ASK-JUSTIN.
   - Toy: sigma_P 0.17 gives 72 (reachable); 0.25 gives 155 (FAIL).

5. Gate, step 4. I gate the B2r launch prompt once, under the 11:05 AM ET conditions plus items 1-4 here. Seal (step 5, Verdict): a fresh seed list, never shown to the builder; the first J* non-degenerate catalog personas; m=6.
