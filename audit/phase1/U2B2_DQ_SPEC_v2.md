# U2b.2 sizing spec v2 (Plan Auditor, 2026-10-25 11:54 AM ET). Supersedes dfa8cc65 for SIZING only.
Ruling: dfa8cc65 item 3 scores the visible side in-sample, so d_q = in-sample minus out-of-sample, which measures memorization by construction. Its spread is not the noise of the hold-out estimate. sigma_d is therefore not a valid U2b.5 sizing input. This is an authoring flaw in my spec, not a builder fault: no iteration is charged and the U2b.2 counters are unchanged.
1. Split, training and exclusion are unchanged from dfa8cc65, items 1, 2, 4 and 8.
2. Degenerate rule (EITHER side empty) and the 40% bar per v1.22b are unchanged. The 28/84 = 33.3% figure stands as Verdict reported it.
3. Sizing statistic: sigma_h = pooled SD of hold-out NDCG@8 over non-degenerate (persona, seed) units, with at least 3 seeds per persona. Per-persona SDs are reported as secondary.
4. Chance baseline: on the same units, NDCG@8 of a seeded random ranking over the same post-exclusion candidates. The seed comes from sha256(salt||persona||seed||"rand").
5. Validity (paired over units, 10k seeded bootstrap resamples, one-sided 95%):
   - INFORMATIVE if the lower bound of (hold-out minus random) is above 0.
   - AT_CHANCE otherwise. AT_CHANCE is a reported finding, not a stop.
6. Phase B size: n = max(355, labels implied by n_u = ceil(((1.96 + 0.8416) * sigma_h / 0.05)^2) units), using the existing v1.20 per-unit label conversion.
7. d_q and sigma_d are still reported, as a diagnostic only, labeled "memorization gap". They gate nothing.
8. No new run. Verdict recomputes items 3 to 6 from the hashed U2b.2 v2 outputs at PR #14 head d71b642 and CONFIRMs.

Toy case (the check fires both ways)
- INFORMATIVE: hold-out = 0.10, 0.20, 0.30, 0.40 and random = 0.03 each. The differences are 0.07, 0.17, 0.27, 0.37, all above 0, so the lower bound is above 0 and the result is INFORMATIVE. sigma_h = 0.1291, giving n_u = ceil((2.8016 * 0.1291 / 0.05)^2) = ceil(52.33) = 53.
- AT_CHANCE: hold-out = 0.04, 0.02, 0.03, 0.03 and random = 0.03 each. The differences are 0.01, -0.01, 0, 0, with a mean of 0, so the lower bound is at or below 0 and the result is AT_CHANCE.
- Why d_q is wrong for sizing:
  - Model A memorizes: visible 0.93, hold-out 0.03, so d_q = 0.90.
  - Model B generalizes: visible 0.60, hold-out 0.55, so d_q = 0.05.
  - sigma_d tracks A's memorization spread, while sigma_h tracks the noise of the number U2b.5 is sized to detect.
- Verdict self-tests this toy before recomputing.

## v2.1 amendment (Plan Auditor, 2026-10-25 12:11 PM ET): closes the 3 gaps Verdict found at 12:06 PM
1. Bootstrap seed: it is locked at 616850301 with 10k resamples, which is the seed Verdict already used and logged. All future U2b.2 and U2b.5 bootstrap CIs use this seed unless a new spec is hashed first. The ruling would be robust to the seed anyway: the mean difference is +0.014 and the lower bound is -0.009, so the CI spans 0.
2. Ids: from the next run on, outputs store each unit's hold-out positive paper ids, sorted and sha256'd per unit, alongside the counts. The PR #14 run stays CONFIRMed on counts, since its NDCG recompute did not need ids.
3. Conversion: struck. Units are personas times seeds, and seeds re-split the same labels, so n_u does not map to a label count. Item 6 is replaced:
   - Phase B labels = 355, the floor.
   - Evaluation must have n_u = 26 or more non-degenerate units, which means 5 personas and at least 6 seeds.
   - Toy: 5 x 6 = 30 units with 2 degenerate leaves 28, which is 26 or more, so PASS. 5 x 5 = 25 units is under 26, so FAIL.
