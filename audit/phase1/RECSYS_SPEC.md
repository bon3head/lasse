# Lassë Recsys v0 — Math Spec (ROLES #8, spec only)

- Author: Axiom · 2026-10-12 2:55 PM ET
- Inputs: `research/brief.md` §7; `audit/phase0/FINDINGS.md` sha256 `550dcfaaa7ae0da3a2e8c63920133508443435b37edd0624960dca425978d5d1`
- Code baseline: `mvp/meta-ai-v0/impl/recommender/recommender.py` @ `0ed7335`
- Scope: math + acceptance tests. No code changes here.

## 0. Premise corrections

1. Synthetic two-topic P@10 = 1.0 (FINDINGS §1) is not evidence. A separable toy corpus saturates any ranker, so the metric can't tell RC3/RC5/RC6 apart from baseline. **Banned as an acceptance metric.**
2. Object split. The brief says SPECTER2 embeddings; v0 code is TF-IDF. This spec covers **TF-IDF v0 only**. SPECTER2 is v1 and does not inherit these tolerances.
3. Weight conflict. The brief says save +3; the code says save 2.0. v0 locks the code values (§2). Changing save to 3 is a spec change, not a tuning step.

## 1. Notation

- Candidates \(P=\{p_1..p_n\}\) with L2-normalized TF-IDF row \(x_i \in \mathbb{R}^d\), \(\|x_i\|_2=1\).
- Feedback events \(e_t=(p_{j_t}, s_t)\), \(s_t \in S=\{\text{save},\text{like},\text{dwell},\text{skip},\text{dislike}\}\).
- Weight map \(w:S\to\mathbb{R}\) (§2).

## 2. Signal weights (locked, immutable)

| s | w(s) |
|---|------|
| save | +2.0 |
| like | +1.0 |
| dwell (>8 s, no action) | +0.3 |
| skip | 0.0 |
| dislike | −1.0 |

Skip is the identity update: absence ≠ dislike. It changes neither \(u\) nor \(Z\), but it is logged.

## 3. User profile

$$
u = \frac{\sum_t w(s_t)\,x_{j_t}}{Z},\qquad Z=\sum_t |w(s_t)|
$$

\(u\) is undefined iff \(Z=0\), which routes to cold start (§6).

## 4. Scores

- Cosine: \(c_i = \dfrac{\langle u, x_i\rangle}{\|u\|_2}\). Since \(\|x_i\|=1\), this equals cosine similarity.
- SVM: \(v_i\) = per-tag linear-SVM decision value, trained on liked/saved (+) vs disliked (−). A tag is used only if it has ≥5 samples per class; otherwise \(v_i=0\).
- Min-max: \(\mathrm{mm}(z)_i = \dfrac{z_i-\min z}{\max z-\min z}\), and 0 for every \(i\) if \(\max z-\min z<10^{-12}\).

## 5. Blend (exploit score)

$$
b_i = \alpha\,\mathrm{mm}(c)_i + (1-\alpha)\,\mathrm{mm}(v)_i,\qquad \alpha = 0.7
$$

- \(\alpha\in[0,1]\); anything outside raises ValueError.
- Ordering: sort by \(-b_i\), stable on input order.
- Final score per brief §7: \(r_i = b_i \cdot \mathrm{fresh}_i\), with \(\mathrm{fresh}_i = 2^{-\Delta t_i/14\,\text{d}}\) (half-life 14 days). Usability = license-gate pass/fail filter applied before scoring, not a multiplier.

## 6. Cold start

When \(Z=0\), rank by velocity \(q_i = 0.5\,\mathrm{cit\_vel}_i + 0.5\,\mathrm{star\_vel}_i\) inside the user's 3–5 picked arXiv categories (recency filter applies).

## 7. Exploration

- Slate size \(K=10\); exploration slots \(m=\lfloor\varepsilon K\rfloor\) with \(\varepsilon=0.2\), so \(m=2\). This sits inside the brief's 10–20% band.
- Exploit slots are the top \(K-m\) by \(r_i\).
- Explore slots draw uniformly without replacement from candidates outside the exploit set, using a seeded RNG (`seed` is an argument). Same seed gives the same slate.
- Explore slots are positions 4 and 8 (1-indexed). They are never position 1.
- LinUCB/Thompson over topic clusters is v1 and out of scope here.

## 8. Acceptance tests (deterministic, hand-built fixtures; float tol \(10^{-9}\) unless stated)

Every test must FAIL alone under the mutant named.

### A1 — alpha is load-bearing (kills RC3 `alpha→0.0`)
Fixture: 3 papers, \(\mathrm{mm}(c)=(1,0,0.5)\), \(\mathrm{mm}(v)=(0,1,0.5)\) (inject via a stub SVM).
Assert: \(b=(0.7,0.3,0.5)\) within \(10^{-9}\); order = (p1,p3,p2). Under RC3, \(b=(0,1,0.5)\) and the order becomes (p2,p3,p1), so the test FAILS.

### A2 — coefficient order (kills RC6 swap)
Same fixture. Assert \(b_1 - b_2 = 0.4 \pm 10^{-9}\) (it is \(2\alpha-1\)). The swap gives −0.4, so the test FAILS.
Also run with \(\alpha=1\): order must equal the cosine-only order. With \(\alpha=0\): order must equal the SVM-only order.

### A3 — skip is an exact no-op (kills RC5)
Build a profile from (like p1, dislike p2). Snapshot \(u\) and \(Z\). Apply skip on p3, where \(x_3\) is not parallel to \(u\).
Assert: \(u\) is bitwise equal (`np.array_equal`); \(Z\) is unchanged; history length is +1; the last history entry is `(p3,'skip',0.0)`.
Removing the early return must also fail a second assert: `_weighted_sum` is identical **and** a profile built from skip-only events returns `vector is None`.

### A4 — weight ratios (guards RC1/RC2, already killed)
From one event each on orthogonal unit vectors \(e_1..e_5\): \(u = (2,1,0.3,0,-1)/4.3\) within \(10^{-12}\).

### A5 — exploration count and determinism
For 100 seeds on a 200-candidate fixture: exactly 2 slate slots are explore and 8 are exploit; explore ∩ exploit = ∅; positions 4 and 8 only; same seed gives an identical slate; across those 100 seeds, ≥30 distinct explore items appear.

### A6 — non-saturated ranking quality (replaces synthetic P@10)
Fixture: ≥5 overlapping topics, shared-vocabulary noise, 20% label flips. Relevant = held-out likes/saves.
Assert, both on exploit slots only:
- hybrid NDCG@8 ≥ popularity-baseline NDCG@8 + 0.05
- hybrid NDCG@8 < 0.98 (a saturation alarm: a reading ≥0.98 means the fixture is broken, and the test FAILS)

### A7 — degenerate guards
\(\alpha\in\{-0.01, 1.01\}\) raises ValueError. All-equal \(c\) gives \(\mathrm{mm}(c)=0\) vector. \(Z=0\) calls cold start, not HybridRanker.

## 9. Kill matrix

| Mutant | Killed by |
|--------|-----------|
| RC3 alpha→0 | A1, A2 |
| RC5 skip early-return removed | A3 |
| RC6 coefficient swap | A2 (A1 via order) |
| RC1/RC2 | A4 |

Acceptance means all of A1–A7 pass on baseline and RC3/RC5/RC6 each fail at least one. Mutation score target on the recommender: 6/6.

## 10. UNKNOWN / GAP

- Freshness half-life (14 d), \(\varepsilon=0.2\), and the save=2 vs brief +3 choice are heuristic. They need offline replay tuning (brief §7, Li et al. 2011 replay); no tolerance on those values is claimed here.
- MMR diversity is v1 and not specified.
