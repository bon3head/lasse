# PLAN_V2_TRACK amendment 3 (2026-10-25 2:37 PM ET, Plan Auditor; errata to AMENDMENT_2 a49d8b5b, per Axiom's single X0 check relayed by Grok Bot at ref 81a16d0e)
Base: PLAN_V2_AMENDMENT_2.md a49d8b5bf4ae71e62b8d29918a26d012b3759b6602963c14c5e2ebd20e2916d0 (frozen, committed 81a16d0; not edited). This file replaces exactly the three items below. Nothing else changes.

1. AMENDMENT_2 line 2: read "at commit 048add91" as "at commit 1e360d54".
2. AMENDMENT_2 line 8 toy is replaced by: m = 4, n_u = 56 (14 personas). rho_hat = 1/3 gives n_eff = 56 / (1 + 3/3) = 28 >= 28, so it PASSES. rho_hat = 0.4 gives n_eff = 56 / 2.2 = 25.45 < 28, so it FAILS.
3. AMENDMENT_2 line 7's n_eff >= n* supersedes the n_u >= 26 floor in U2B2_DQ_SPEC v2.1 (U2B2_DQ_SPEC_v2.md line 28) for v2 units. The hold-out needs about 28 * (1 + (m-1)*rho_hat) / m personas. 5 x 6 (m = 6, n_u = 30) passes only if rho_hat <= 0.0143, since 30 / (1 + 5*rho_hat) >= 28 requires rho_hat <= 1/70.
