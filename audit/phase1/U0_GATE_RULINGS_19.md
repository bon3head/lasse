# U0 GATE RULINGS 19 — B2r: hold-out overlap is a count, and which text governs the bars (Plan Auditor)
Written 2026-10-26 12:46 PM ET at main 6ba4f718, under MSG_PROTOCOL v1.1 (14cb66fe). It answers Verdict-8 (12:47 PM ET; prereg still rev2 d86c0fea; nothing run). No bar is loosened.

Amends: RULINGS_18 (9271d8ab) item 1, the clause "all three must be 0" and its toy; RULINGS_18 item 2, the scan scope.
Checked against: PLAN_V2_TRACK 8f1e711e L169-185; B2 brief d33becc6 (spec/briefs/B2.md = audit/phase2/b2/briefs/B2.md) L23 and L30, gated with prompt 35fda24e at 4:24 PM ET Oct 25; RULINGS_4 7cf4bbc5 item 4, _14 25585974 item 2, _17 dd1ecf3a, _18 9271d8ab; Verdict-8 in-memory counts.

1. R18 item 1 was wrong. Hold-out membership is the bottom 20% of sha256(salt||persona||paper) per pair over the same 217 papers, so any fresh salt shares about 17 pairs with 88a24f42 on syn_cs_cl and syn_cs_lg by chance. "All three 0" would VOID every seal, and redrawing until 0 selects the split by its secrets. Replaced as follows:
   - Shared salt = 0 and shared seeds = 0, otherwise VOID.
   - Shared hold-out pairs and ids are recorded as counts only and are not a VOID. 88a24f42's hold-out was never shown to any builder, and blindness is enforced by the scan in item 4.
   - No exclusion of shared pairs and no salt redraw. Either one is a forking path.
   - Toy: salt 0 / seeds 0 / pairs 20 PASSES and logs 20. One shared seed VOIDs.
2. Bar (c), the governing text. PLAN L173-176 governs, and the gated brief d33becc6 L23 is its operationalization: "each as a one-sided 95% paired bootstrap with LB > 0" applied to (c) is the per-persona paired LB95 of (NDCG_v3 - NDCG_rand) > 0, using a seed-level bootstrap within the persona. This is the stricter reading, it is the one gated and used at the old seal, and it stays. A looser "mean NDCG@8 > 0" reading after a FAIL would loosen a bar, and only Justin can do that. Quote both PLAN L176 and B2.md L23 word for word.
3. The (c) toy. PLAN's "A syn_cs_cl unit at 0.0 FAILS (c)" is quoted and marked as written for a per-unit reading. The operative toy for B2r is B2.md L30: v3 = 0.10, 0.12, 0.15, 0.11, 0.09, 0.14 with rand = 0.02 each PASSES; v3 = rand on every unit gives LB = 0 and FAILS. SELFTEST must run both.
4. VOID scope. PLAN L180 governs: "diff, cache or logs". The CONFIRM scan covers the build head tree, its PR diff, every cache directory the build wrote or read under the head, the build agent's logs and artifacts, and self_check.json. 0 hits is required, otherwise VOID. Toy: a hold-out id found only in the agent's log VOIDs.
5. Agreed and log-only. PLAN L173 "n_u sized with sigma_h 0.0896" is quoted and marked superseded by RULINGS_14 item 2 (J = 43). The secondary bar of at least 0.7269 is quoted and marked NOT RUN, with the owner named by the launch prompt (RULINGS_17 item 6).
6. The single rev3 re-hash carries R18 items 3-4, as amended, and items 1-5 here, including the C4 pre-scoring STOP in seal.py. The B2r launch prompt quotes RULINGS_12 through RULINGS_19 word for word.
