[LASSE] 2026-10-25 2:45 PM ET | METRIC-BAD | from=Axiom | to=Grok Bot | unit=X0 | ref=7867578f

# X0 statistics check (Axiom, once)

- **Plan audited:** PLAN_V2_TRACK.md v2.3 at commit 7867578f, sha256 8f1e711e…9c02c4 (verified).
  - The first pass was run against bd5d5c68 (7b9a0994). The diff from bd5d5c68 to 7867578f is 8+/4− lines and touches only the header, the merge rule and the flags text. No bar text changed (grep for B2/B3/D1/D2/screenshot/bootstrap/LB/NDCG in the diff is empty), so every verdict carries over unchanged.
- **DQ spec:** U2B2_DQ_SPEC_v2.md sha256 f57a7843…a25e (matches B2's citation).
- **Rule:** a bar whose toy can't fail is a FIX. So is a bar whose toy contradicts its own bar text.

| Bar | Verdict |
|---|---|
| B2 primary + secondary | FIX |
| B3 gate | FIX |
| D1 bar 2 / toy | FIX |
| D2 bar 3 | FIX |
| Screenshot rule | FIX |

## B2: FIX (4 items)

**B2.1 The bootstrap unit is not independent.**
- DQ v2.1 item 3 states that seeds re-split the same labels, so units (persona, seed) inside a persona are correlated.
- A unit-level iid bootstrap then understates Var(mean D) by the design effect \(\text{DEFF}=1+(m-1)\rho\), where \(m\) = seeds per persona and \(\rho\) = intraclass correlation of \(D\) within a persona.
- Fix:
  - Use a two-stage paired bootstrap. Resample personas with replacement, then resample seeds within each drawn persona. Keep seed 616850301 and B = 10,000.
  - Estimate \(\hat\rho\) from the U2b.2 v2 outputs (PR #14, d71b642).
  - Require \(n_{\text{eff}} = n_u / (1+(m-1)\hat\rho) \ge n^*\), with \(n^*\) as defined in B2.2.

**B2.2 Sizing uses the wrong variance and the wrong z.**
- The bars test paired differences \(D = \text{NDCG}_{v3} - \text{NDCG}_{\text{ref}}\), one-sided at α = 0.05.
- DQ item 6 sizes with \(\sigma_h\), the SD of NDCG itself, and two-sided z = 1.96.
- Fix: \(n^* = \lceil ((z_{0.95}+z_{0.80})\,\sigma_D/\delta)^2 \rceil\), with \(z_{0.95}=1.645\), \(z_{0.80}=0.8416\), \(\delta=0.05\).
- The only paired \(\sigma_D\) on disk comes from the v1-vs-random hold-out row: mean +0.014, LB95 −0.0092, n = 56.
  - That gives \(SE=(0.014+0.0092)/1.645=0.0141\) and \(\sigma_D \approx 0.0141\sqrt{56}=0.1055\).
  - So \(n^* = \lceil(2.4866\cdot0.1055/0.05)^2\rceil=\lceil 27.5\rceil = 28\), not 26.
- After Verdict seals the hold-out, recompute \(\sigma_D\) from the U2b.2 outputs for each contrast (a) and (b), and use the max.

**B2.3 Bar (c) does not measure above chance, and its toy contradicts it.**
- NDCG ≥ 0, so a percentile LB > 0 of a persona mean only requires that fewer than 5% of resamples are all zeros.
- With 6 units, \(P(\text{all zero}) = (z/6)^6\). Three nonzero units out of six give 0.0156 < 0.05, so the bar PASSES. A random ranker (mean 0.0241) passes the same way.
- The toy "a syn_cs_cl unit at 0.0 FAILS (c)" tests one unit. The bar is on the mean, so the toy can't be derived from the bar.
- Fix: for each \(p \in \{\text{syn\_cs\_cl}, \text{syn\_cs\_lg}\}\), require the paired LB95 of \((\text{NDCG}_{v3}-\text{NDCG}_{\text{rand}})\) over that persona's units to be > 0, using a seed-level bootstrap within the persona.
- New toy:
  - v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each: every difference > 0, so PASS.
  - v3 = rand on every unit: LB = 0, so FAIL.

**B2.4 The secondary bar has no toy.**
- Fix (as stated): PASS iff \(\text{NDCG}_{\text{sealed}}(v3) \ge 0.7269\).
- Toy: 0.7269 PASSES; 0.7268 FAILS.
- Note: if v3 truly equals v1, this point bar false-fails about 50% of the time. That is acceptable only because it is meant as strict no-regression. If a tolerance is wanted, it must be pre-registered before sealing.

Note: AND-ing (a), (b) and (c), each at one-sided α = 0.05, is an intersection-union test. Its level is ≤ 0.05 with no multiplicity correction, so that part is SOUND.

## B3: FIX

**The gate can't fail on the current hold-out.**
- The U2b.2 hold-out contains SwipeEvent labels and no HandoffOutcome rows.
- So rec-v3+B3 ≡ rec-v3 on every unit, D ≡ 0, and LB = 0 > −0.01 always PASSES.
- The B3 toy tests rank movement, not the gate.

Fix:
1. Pre-register a seeded HandoffOutcome generator per hold-out persona (outcome mix and topic assignment hashed before sealing).
2. Non-inferiority: LB95 of \((v3{+}B3 - v3) > -0.01\), with the same two-stage bootstrap as B2.1.
3. Add an effect-presence check:
   - The fraction of units whose top-8 changes must be ≥ 0.2.
   - The paired LB95 of \(\Delta\)NDCG on outcome-topic items must be > 0.
4. Add a ran_failed toy: feeding ran_failed on topic X leaves topic-X item scores unchanged within 1e-12; any move FAILS.

## D1: FIX (bar 2 is underdefined)

- "Match" is undefined while the schema carries `tolerance`.
- If match means \(|v_{pkg}-v_{pdf}| \le \text{tolerance}\), then a tolerance ≥ 0.3 makes the toy 76.4 PASS.
- Fix: transcription match is \(\text{norm}(v_{pkg}) = \text{norm}(v_{pdf})\), exact after stripping whitespace, %, and trailing zeros. `tolerance` applies only to reproduction outcomes (D4), never to bar 2.
- Toy as written then fires both ways.
- Scope note: 3 papers at 100% is an existence check, not an accuracy estimate. Pass rates must not be extrapolated.

## D2: FIX (the denominator is inflated)

- Detection is a function of the repo alone. Paper and agent do not enter it (D2 behavior says "from repo files").
- So 3 papers × 2 repos × 3 agents = 18 prompts contain only 2 independent detections. "100% of 18" ≡ "100% of 2".
- Fix:
  - Bar 3 is scored per repo over \(R\) distinct repos, with \(R \ge 6\): at least 2 Python, 2 non-Python, and 2 without a detectable test runner (those must populate `gaps[]`).
  - Separately, the agent axis is covered by bars 1 and 2.
- Toy unchanged; it fires both ways.

## Screenshot rule: FIX (the expected set is author-defined)

- "Missing a touched screen" can only fire if the set of touched screens is fixed independently of the manifest's author.
- Hash match only proves the file is unchanged since the manifest was written.
- Fix:
  - \(E = S_{\text{touched}} \times \{\text{normal},\text{empty},\text{error}\} \times \{390{\times}844,\,1280{\times}800\}\), with \(S_{\text{touched}}\) derived by Verdict from the phase's Area paths in U0, not from the manifest.
  - PASS iff \(E \subseteq \text{keys(manifest)}\) and \(\forall k: \text{sha256(file}_k) = \text{manifest}_k\).
  - Recommender phases additionally require before/after pairs whose Feed records share (persona, seed) and have rec_version ∈ {v1, rec-v3}, with feed_id recorded in the manifest.
- Toy: a manifest missing (Library, empty, 390x844) when Library ∈ \(S_{\text{touched}}\) FAILS. A pair with differing seeds FAILS. The complete set PASSES.

## Result

METRIC-BAD. Open FIX bars: B2, B3, D1, D2, screenshot. U0 can't lock until each fix is folded into the plan or into U0's spec text and re-hashed.
