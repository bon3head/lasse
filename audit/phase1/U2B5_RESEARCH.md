# U2B5_RESEARCH — primary-source check of U2b.5 design claims

- Source: /workspace/paper-swipe/audit/phase1/PLAN.md
- Expected sha256 prefix: bc32c104 (v1.12). Hash at first read: bc32c1042b3c94cca1eefb2852a57fe24c2a7e76cdc49863259b8366ec4c0f38 — **MATCH**.
- **PLAN moved mid-task to v1.13b:** current sha256 5e1cc704dafc3b2890cca4e7777c54dc02b12530e904f6497e917d11612ec704 — **does NOT match bc32c104**. Git HEAD 9eacb6a. The U2b.5 section (lines 84–90) is unchanged between the two versions; v1.13 only adds "execution mode" (U2b.5 = cheap/fast model). This audit uses the current file.
- Checked: Mon Oct 12, 2026 03:48 PM ET
- Verified by Research Arbiter, ROLES #7. Every URL was fetched live this session.

## Plan context (U2b.5, PLAN.md lines 84–90, plus line 32 and line 39)
- Raters: 5 "specialist mindsets" (IR researcher, domain specialist, newcomer, skeptic, serendipity critic).
- Labels: graded 0–3 for every (persona, paper) pair. **The persona count is not fixed:** U2b.3 says "3-5 research-backed personas" (line 32). **The snapshot size (papers per persona) is not stated anywhere in PLAN.** So the total label count and labels per persona are UNKNOWN.
- Hold-out: "20% of the labels are sealed into Verdict's hold-out." The gate (line 39) fails if hold-out NDCG@8 is more than 0.05 below visible NDCG@8.
- Canary: "A canary pair of 10 obviously off-topic papers must score 1 or less from at least 4 of the 5 mindsets." ("Pair" is ambiguous; read here as one set of 10 papers.)

## (1) Krippendorff's alpha (ordinal) for 0–3 labels from 5 raters
| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| Alpha handles 5 raters, a 4-point scale, and missing labels | VERIFIED | https://www.asc.upenn.edu/sites/default/files/2021-03/Computing%20Krippendorff%27s%20Alpha-Reliability.pdf | Krippendorff (2011) lists: "Any number of observers", "Any metric or level of measurement (nominal, ordinal, interval, ratio…)", "Incomplete or missing data", "Large and small sample sizes alike, not requiring a minimum". |
| Ordinal (not interval) is the right metric for 0–3 grades | VERIFIED (with caveat) | same PDF, §D ("Ordinal metric differences – Values have the meaning of ranks"; "Interval metric differences – Values differ algebraically") | Ordinal is the conservative choice when 0–3 are ranks. NDCG uses the grades as gains, which treats them as interval. Report both α_ordinal and α_interval so the gain assumption stays visible. |
| An acceptance threshold exists | VERIFIED (missing from plan) | https://repository.upenn.edu/server/api/core/bitstreams/b6ea3a5b-3dee-4f27-a159-e44393eda7d4/content | Krippendorff (2004): "require α ≥ .800, and where tentative conclusions are still acceptable, α ≥ .667"; also "confidence intervals should be consulted". **The plan only says alpha is "reported"; it sets no floor and no CI.** |
| Minimum sample guidance | VERIFIED (planning number) | https://repository.upenn.edu/server/api/core/bitstreams/86b17550-83f8-422c-9ff0-628df92e1120/content | Krippendorff, "Agreement and Information…", Table 1: with 4 values (Pc = .25), α_min = .800 and p = .05 need ≥139 pairable values; α_min = .667 needs ≥81. "No minimum" (2011) means alpha is *computable* at any n; Table 1 gives the n needed for an *informative* result. |

**Corrected version:** Use Krippendorff's α (ordinal, also report interval) with a bootstrap 95% CI, and require α ≥ .667 (tentative) or ≥ .800. Size the labeled set to at least 139 values per variable (4 categories, α_min .800, p .05).

## (2) A 20% hold-out gives enough labels per persona for an NDCG@8 gap test at 0.05
| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| The plan's counts support the test | UNKNOWN | (PLAN.md lines 32, 39, 88) | The plan does not give the persona count (only "3-5") or the snapshot size, so the hold-out size can't be computed. |
| A gap test over 3–5 personas is reliable | REFUTED (by the reference class) | https://www.nist.gov/publications/effect-topic-set-size-retrieval-experiment-error | Voorhees & Buckley (SIGIR 2002): error rates computed directly "for topic sets up to size 25" were "larger than anticipated…especially if few topics are used." In NDCG@8, the persona is the topic/query unit, so 3–5 personas falls far below 25. More labels per persona do not substitute for more personas/queries. |
| Required n (variance reasoning) | UNKNOWN → formula given | (derivation; the IR basis is the V&B URL above) | Paired test: n ≈ (z_α/2 + z_β)² · σ_d² / δ². With δ = 0.05, α = .05, power .80 → n ≈ 7.84 · σ_d² / 0.0025. **Assumed** σ_d = 0.15 (not sourced; estimate it from U2b.2 runs) → n ≈ 71 query units (persona × seed/session) in the hold-out alone, which means ~355 total at 20%. Sakai's topic-set-size design was not fetched (Springer blocked the request), so it is not cited. |

**Corrected version:** Define the hold-out unit as a (persona, seed/session) query rather than individual labels. Get n from a measured σ_d (U2b.2 gives the NDCG variance), and report a CI on the gap instead of a point comparison. With 3–5 personas and no replication, the 0.05 gate is a noisy point check, not a test.

## (3) A 10-paper off-topic canary is a sound sanity check for LLM labelers
| Claim as stated | Verdict | Primary URL | Note |
|---|---|---|---|
| Known-answer items are an established check for LLM relevance labelers | VERIFIED (related practice) | https://arxiv.org/abs/2309.10621 | Thomas et al., "Large language models can accurately predict searcher preferences": "we use gold labels to select LLMs and prompts"; "unpredictability reinforces the need for high-quality 'gold' labels." Those are gold-labeled items, not off-topic canaries specifically. I did not fetch any source that uses an off-topic canary for LLM judges. |
| UMBRELA as LLM-assessor reference | VERIFIED (exists) | https://arxiv.org/abs/2406.06519 | Title page only; I did not confirm whether it uses canaries. |
| 10 items is enough to detect labeler failure | REFUTED (as a general detector) | (binomial; no URL) | If the panel passes 10/10, the exact 95% upper bound on its true failure rate is 1−0.05^(1/10) ≈ 25.9%. P(10/10 pass) is 0.60 at a 5% true failure rate, 0.35 at 10%, 0.11 at 20%, and 0.03 at 30%. A 10-item check catches only gross failure (prompt broken, labels inverted, constant output). It also says nothing about errors among on-topic papers, which is where the 0–3 grades matter. |

**Corrected version:** Keep the 10 off-topic papers as a smoke test for gross failure. Add 20–30 gold items that span all of grades 0–3, including near-miss on-topic papers. Compare per-mindset accuracy against those gold items, following Thomas et al.'s gold-label practice.

## Summary
- Rows: VERIFIED 7, REFUTED 2, UNKNOWN 2
- Claim-level: (1) VERIFIED with corrections; (2) UNKNOWN (counts absent), and the reliability premise is REFUTED at 3–5 personas; (3) partly right: valid as a gross smoke test, REFUTED as sufficient.

## Must NOT reach the spec
1. "Alpha reported" with no floor: add α ≥ .667/.800 plus a CI.
2. Any claim that a 20% hold-out is "enough" before the snapshot size and persona count are fixed.
3. Treating labels (not personas/queries) as the sample size for the NDCG@8 gap test.
4. σ_d = 0.15. It is an assumption, to be replaced with a measured value.
5. "10 canaries detect labeler failure" without saying it catches gross failure only.
