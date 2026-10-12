"""U2 iteration-2 diagnostic: hybrid NDCG@8 under capped TF-IDF vocabularies.

Reuses the visible A6 fixture generator on fresh corpus seeds (not A6_SEED) and compares the
shipped recommender with the arXiv-Sanity-lite reference regularization
(LinearSVC C=0.01, class_weight="balanced"; TfidfVectorizer sublinear_tf=True;
github.com/karpathy/arxiv-sanity-lite @ d7a303b4, serve.py:152,230 and compute.py:25-31).
Variants are applied by patching constructors in a subprocess; recommender.py is not edited.

Run: python3 audit/tools/u2_cap_diag.py   # writes audit/data/U2_iter2_cap_diag.json
"""

from __future__ import annotations

import hashlib
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mvp" / "meta-ai-v0"))
OUT = ROOT / "audit" / "data" / "U2_iter2_cap_diag.json"
CORPUS_SEEDS = (11, 12, 13, 14, 15)
USERS_PER_CORPUS = 40
CAPS = (None, 1000, 300, 100, 50, 30)
VARIANTS = {
    "current": {},
    "reference_svm_and_tfidf": {"svm": {"C": 0.01, "class_weight": "balanced"}, "tfidf": {"sublinear_tf": True}},
    "reference_svm_only": {"svm": {"C": 0.01, "class_weight": "balanced"}},
    "sublinear_tf_only": {"tfidf": {"sublinear_tf": True}},
}


class CapDiag:
    @staticmethod
    def evaluate(variant: str) -> dict:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.svm import LinearSVC

        from impl.recommender import recommender as rec
        from impl.recommender.tests import test_recsys_spec as t

        patch = VARIANTS[variant]
        if "svm" in patch:
            rec.LinearSVC = lambda **kw: LinearSVC(**patch["svm"], **kw)
        if "tfidf" in patch:
            rec.TfidfVectorizer = lambda **kw: TfidfVectorizer(**patch["tfidf"], **kw)

        scores: dict[str, list[float]] = {str(c): [] for c in CAPS}
        for corpus_seed in CORPUS_SEEDS:
            for cap in CAPS:
                rng = np.random.default_rng(corpus_seed)
                papers, primary = t._a6_corpus(rng)
                vec = rec.TfidfPaperVectorizer(**({} if cap is None else {"max_features": cap})).fit(papers)
                dim = vec.transform(papers[:1]).shape[1]
                for user in range(USERS_PER_CORPUS):
                    labels, train, held = t._a6_user_split(rng, primary)
                    profile = rec.UserProfile(dim=dim, vectorizer=vec)
                    for i in train:
                        signal = ("save" if rng.random() < t.A6_SAVE_RATE else "like") if labels[i] else "dislike"
                        profile.record(papers[i], signal)
                    candidates = [papers[i] for i in held]
                    relevant = [papers[i].paper_id for i in held if labels[i]]
                    slate = rec.ranked_slate(profile, candidates, user, now=t.NOW)
                    exploit = [p.paper_id for p, _, kind in slate if kind == "exploit"]
                    scores[str(cap)].append(rec.RankingMetrics.ndcg_at_k(exploit, relevant, k=8))
        return {"variant": variant, "scores": scores}

    @staticmethod
    def main() -> None:
        with Pool(len(VARIANTS)) as pool:
            runs = {r["variant"]: r["scores"] for r in pool.map(CapDiag.evaluate, VARIANTS)}
        base = {c: np.array(v) for c, v in runs["current"].items()}
        summary = {}
        for variant, scores in runs.items():
            arr = {c: np.array(v) for c, v in scores.items()}
            summary[variant] = {
                c: {
                    "mean_ndcg8": round(float(a.mean()), 4),
                    "se": round(float(a.std(ddof=1) / np.sqrt(len(a))), 4),
                    "paired_diff_vs_current": round(float((a - base[c]).mean()), 4),
                    "paired_diff_se": round(float((a - base[c]).std(ddof=1) / np.sqrt(len(a))), 4),
                }
                for c, a in arr.items()
            }
            summary[variant]["drop_default_to_cap"] = {
                c: round(float(arr["None"].mean() - arr[c].mean()), 4) for c in arr if c != "None"
            }
        payload = {
            "unit": "U2",
            "iteration": 2,
            "purpose": "STALL evidence: does spec/reference-justified regularization make hybrid NDCG@8 robust to capped TF-IDF?",
            "fixture": "test_recsys_spec._a6_corpus/_a6_user_split on corpus seeds != A6_SEED",
            "corpus_seeds": list(CORPUS_SEEDS),
            "users_per_corpus": USERS_PER_CORPUS,
            "caps": [str(c) for c in CAPS],
            "variants": VARIANTS,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "summary": summary,
        }
        OUT.write_text(json.dumps(payload, indent=2) + "\n")
        for variant, s in summary.items():
            cells = " ".join(f"{c}:{s[c]['mean_ndcg8']:.4f}({s[c]['paired_diff_vs_current']:+.4f})" for c in payload["caps"])
            print(f"{variant:24} {cells} | drop->30={s['drop_default_to_cap']['30']:.4f}")
        print(f"wrote {OUT.relative_to(ROOT)} sha256={hashlib.sha256(OUT.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    CapDiag.main()
