# Recommender v1 — TF-IDF with Cosine and Per-Tag SVM

Task Sheet B implementation of the Paper Swipe Aggregator spec
(`/mnt/data/paper-swipe-aggregator-spec.md`, sections 2, 3, 6, 7).

## What it is

Content-based v1 ranker (spec §3.3, step 1):

1. **Vectorizer** — TF-IDF over paper title + abstract
   (`TfidfPaperVectorizer`; wraps scikit-learn's `TfidfVectorizer`).
2. **Profile updater** — weighted centroid of feedback vectors
   (`UserProfile`) with spec §3.2 weights:
   `save +2.0`, `like +1.0`, `dwell +0.3`, `skip 0.0`, `dislike −1.0`.
3. **Ranker** — cosine similarity between profile and candidates
   (`CosineRanker`, the NewsIO pattern) blended with per-tag linear SVM
   decision scores (`PerTagSvmRanker`, the arXiv-Sanity pattern) in
   `HybridRanker` (default 70/30 blend).
4. **Cold-start baseline** — last-7-days papers ranked by
   citation-velocity + GitHub-star-velocity blend (`cold_start_rank`).
5. **Evaluation** — `evaluation.py` builds a synthetic two-topic corpus
   with a fixed seed and reports **precision@10** for the recommender vs.
   a popularity baseline on held-out likes.

Clean-room implementation: no code copied from GPL repositories.
scikit-learn usage follows scikit-learn's own (BSD-3-Clause) documented
patterns. Design follows only the *public descriptions* in the spec.

## Layout

```
impl/recommender/
├── README.md
├── __init__.py            # public re-exports
├── recommender.py         # vectorizer, profile, rankers, cold start, detail, P@k
├── evaluation.py          # synthetic offline eval reporting precision@10 (MP-D1)
├── requirements.txt
└── tests/
    └── test_recommender.py
```

## Quick start

```bash
pip install -r requirements.txt
python -m impl.recommender.evaluation        # offline P@10 eval (MP-D1)
pytest impl/recommender/tests/ -v            # full test suite
```

Minimal usage:

```python
from impl.recommender import (
    Paper, TfidfPaperVectorizer, UserProfile, CosineRanker, cold_start_rank,
)

papers = [Paper(paper_id="a", title="...", abstract="..."), ...]

vec = TfidfPaperVectorizer()
X = vec.fit_transform(papers)
index = {p.paper_id: i for i, p in enumerate(papers)}

# Cold start for a new user (MP-D3: works with zero history)
for paper, score in cold_start_rank(papers, top_n=10):
    print(paper.paper_id, round(score, 3))

# After feedback arrives, build the weighted profile (MP-D2)
profile = UserProfile(dim=X.shape[1])
profile.update(X[index["a"]], signal="save", paper_id="a")   # +2.0
profile.update(X[index["b"]], signal="like", paper_id="b")  # +1.0
profile.update(X[index["c"]], signal="dislike", paper_id="c")  # −1.0

ranked = CosineRanker().rank(profile.vector, papers, X)
```

Per-tag SVMs activate after 50 rated papers (spec §3.4); below that
`PerTagSvmRanker` returns zeros and `HybridRanker` falls back to cosine.

## Must-pass coverage

| ID | Criterion | Where verified |
|----|-----------|----------------|
| MP-D1 | precision@10 beats popularity baseline by ≥ 20% | `evaluation.py` (fixed seed 42) + `test_mp_d1_precision_beats_baseline_by_20_percent` |
| MP-D2 | save > like > dwell, dislike demotes | `SIGNAL_WEIGHTS`, `UserProfile.update`, rank-order/demotion unit tests |
| MP-D3 | cold start ranks recent papers by citation/star velocity with zero history | `cold_start_rank` + `test_cold_start_with_empty_profile` |
| MP-D4 | detail exposes abstract, key results, code link, license, citation velocity | `get_paper_detail` + `test_get_paper_detail_exposes_required_fields` |
| MP-Q5 | official docs linked in code comments | docstrings/comments in `recommender.py` and `evaluation.py` |

## Official docs (also linked in code comments)

- arXiv API user manual: https://info.arxiv.org/help/api/user-manual.html
- GitHub REST search: https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
- Semantic Scholar Academic Graph API: https://api.semanticscholar.org/api-docs/
- NewsIO TF-IDF + cosine pattern: https://github.com/cmshebeeb/newsio

## Notes / limits

- v1 is lexical (TF-IDF). Spec §3.3 v2 upgrades to SPECTER v2 embeddings
  from Semantic Scholar; v3 moves to implicit-feedback ranking (LightFM/WARP
  or ALS) after ~500 interaction events.
- `skip` is intentionally 0.0: absence is not dislike (spec §3.2).
- Synthetic evaluation is a gate, not a guarantee: rerun on real held-out
  likes before claiming production precision.
