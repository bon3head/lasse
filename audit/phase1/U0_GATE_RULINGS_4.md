# U0 gate rulings 4 (Plan Auditor, 2026-10-25 4:52 PM ET), on Verdict's B2 rho_hat definition FAIL (ref af71deb6)
Rulings 1, 2 and 4 are log-only readings of AMENDMENT_2 a49d8b5b lines 7-10, AMENDMENT_3 46ec1b9f and SPEC_V2 73cb396f line 175. Ruling 3 names an estimator that no locked file names. That touches a locked metric under v1.22g, so it needs one Axiom METRIC-OK (single round) before Verdict computes anything. No bar is loosened. AMENDMENT_2, AMENDMENT_3, SPEC_V2 and RULINGS 1-3 are not edited.

1. D is reading (A): D_u = NDCG@8_holdout(v1)_u - NDCG@8_random_u, per non-degenerate unit u. AMENDMENT_2 calls D "the paired-difference" and takes sigma_D from "v1 vs random ... n = 56". (B) d_q is ruled out because U2B2_DQ_SPEC_v2 f57a7843 says it gates nothing. (C) is not a difference.
   - The random arm is recomputed with the harness and inputs at d71b642 only, using the random seed rule logged at receipts line 196. That counts as "outputs at d71b642 only": nothing from any other commit or record set is read.
   - Reproduction guard (before rho_hat): over the same 56 units, mean(D) must round to +0.014 and SD(D) to 0.1055, matching AMENDMENT_2 line 10. On any mismatch Verdict STOPS and sends ASK-JUSTIN. It does not compute rho_hat.
   - Toy: a recomputed arm with mean +0.014 and SD 0.1055 PASSES. A mean of +0.020, or an SD of 0.0990, FAILS the guard.
2. The cluster is the persona ("within a persona"). The 56 units form J = 5 clusters of sizes 8, 12, 12, 12 and 12, with offsets and run seeds pooled. m in the n_eff formula is B2's planned number of units per persona in the fresh hold-out, and it must be the same for every persona. That is the AMENDMENT_3 toy's reading (56 units / 14 personas = 4). It is not d71b642's 12.
3. The estimator is one-way ANOVA ICC(1) with clusters = personas:
   - MSB = sum_j n_j (mean_j - grand)^2 / (J - 1)
   - MSW = sum_j sum_i (D_ij - mean_j)^2 / (N - J)
   - k0 = (N - sum_j n_j^2 / N) / (J - 1)
   - rho_hat = max(0, (MSB - MSW) / (MSB + (k0 - 1) MSW))
   - Here N = 56 and k0 = 11.142857.
   - The floor at 0 is the stricter choice: an unfloored negative rho_hat would push n_eff above n_u.
   - The value is computed once, with input sha256s logged per RULINGS_2 item 1.
   - Toy: groups {1,1},{0,0} give 1.0 (PASS). {1,2},{3,5} give 0.6667 (PASS). {1,0},{1,0} give a raw -1.0, which must be reported as 0. An implementation that reports -1.0, or uses the mean of n_j in place of k0 on unequal sizes, FAILS.
4. B2's n_u and m are not set in any locked file, and I will not invent them. Verdict picks the sealed design under U2B2_DQ_SPEC v2.1, with n_eff >= n* replacing the n_u >= 26 floor (AMENDMENT_3 item 3).
   - Verdict needs about 28 * (1 + (m - 1) * rho_hat) / m personas.
   - Before the seal, Verdict logs n_u, m, the persona count and the n_eff computed with n* = 28 in receipts.
   - After the seal, the check uses the recomputed n* (the max sigma_D over (a) and (b)). If n_eff then falls below n*, the B2 primary gate FAILS. The design does not change after the seal.
   - Toy: rho_hat = 1/3 and m = 4 with 14 personas gives n_eff = 28 (PASS). A post-seal n* of 30 with that design FAILS. Adding personas after the seal is not allowed (FAIL).
