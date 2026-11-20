"""Writes audit/data/U7r3/self_check.json. Run: cd mvp/meta-ai-v0 && python3 ../../audit/data/U7r3/self_check.py"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "mvp" / "meta-ai-v0"))

from impl.recommender import evaluation as ev  # noqa: E402
from impl.recommender import recommender as rec  # noqa: E402
from impl.recommender.recommender import (  # noqa: E402
    CosineRanker,
    TfidfPaperVectorizer,
    UserProfile,
    precision_at_k,
    ranked_slate,
)
from impl.recommender.tests import test_recommender_v2 as T  # noqa: E402

OUT = Path(__file__).resolve().parent / "self_check.json"
COMMAND = "cd mvp/meta-ai-v0 && python3 ../../audit/data/U7r3/self_check.py"


def cold_start_parity() -> dict:
    papers, now = T.load_pool()
    vectorizer = TfidfPaperVectorizer().fit(papers)
    dim = len(vectorizer._vectorizer.vocabulary_)
    seeds = T.SEEDS + (1, 2, 3)
    identical = total = 0
    for persona in T.PERSONAS:
        for seed in seeds:
            a = ranked_slate(UserProfile(dim, vectorizer), papers, seed, now=now)
            b = ranked_slate(UserProfile(dim, vectorizer), papers, seed, now=now, v2=True)
            total += 1
            identical += [(p.paper_id, s, slot) for p, s, slot in a] == [(p.paper_id, s, slot) for p, s, slot in b]
    return {
        "personas": list(T.PERSONAS),
        "seeds": list(seeds),
        "comparisons": total,
        "identical_order_score_slot": identical,
        "all_identical": identical == total,
        "pool_cards": len(papers),
        "now": now.isoformat(),
    }


def mp_d1_v2(seed: int) -> dict:
    """Locked evaluation.evaluate() flow with v2 scoring in place of CosineRanker (likes only)."""
    papers, relevant = ev.build_synthetic_corpus(seed)
    rng = np.random.default_rng(seed)
    ids = sorted(relevant)
    rng.shuffle(ids)
    train_ids, test_ids = ids[: ev.N_LIKED_TRAIN], ids[ev.N_LIKED_TRAIN :]
    vectorizer = TfidfPaperVectorizer(max_features=2000)
    X = vectorizer.fit_transform(papers)
    by_id = {p.paper_id: p for p in papers}
    index = {p.paper_id: i for i, p in enumerate(papers)}
    profile = UserProfile(dim=X.shape[1], vectorizer=vectorizer)
    for pid in train_ids:
        profile.record(by_id[pid], "like")
    train = set(train_ids)
    candidates = [p for p in papers if p.paper_id not in train]
    X_cand = X[[index[p.paper_id] for p in candidates]]
    scores = CosineRanker.score(profile.vector, X_cand) + rec._v2_shift(profile, X_cand)
    order = np.argsort(-scores, kind="stable")
    rec_ids = [candidates[i].paper_id for i in order]
    return {"precision@k_v2": round(precision_at_k(rec_ids, test_ids, k=ev.K), 4)}


def mp_d1() -> dict:
    rows = []
    for seed in ev.REQUIRED_SEEDS:
        v1 = ev.evaluate(seed=seed)
        v2 = mp_d1_v2(seed)
        rows.append(
            {
                "seed": seed,
                "precision@k_v1": v1["precision@k_recommender"],
                "precision@k_v2": v2["precision@k_v2"],
                "v2_ge_v1": v2["precision@k_v2"] >= v1["precision@k_recommender"],
            }
        )
    return {
        "label": "no_regression_only",
        "note": "cannot fail under cold-start parity and likes-only parity; not a gate",
        "per_seed": rows,
        "all_v2_ge_v1": all(r["v2_ge_v1"] for r in rows),
    }


def swipe_response() -> dict:
    results = [T.swipe_response(seed) for seed in T.SEEDS]
    original = rec.V2_UPDATE_WEIGHT
    rec.V2_UPDATE_WEIGHT = 0.0
    try:
        control = [T.swipe_response(seed) for seed in T.SEEDS]
    finally:
        rec.V2_UPDATE_WEIGHT = original
    return {
        "criterion": "versus v1 after v1 applies the same swipes via UserProfile.record; strict inequalities; "
        "X up = mean rank number of held-aside X cards smaller under v2; Y down = larger under v2",
        "v2_update_weight": original,
        "swipes": {
            "x_like": T.N_SWIPED - T.N_SAVED,
            "x_save": T.N_SAVED,
            "y_dislike": T.N_SWIPED,
            "held_aside_per_topic": T.N_HELD,
        },
        "per_seed": results,
        "all_seeds_pass": all(r["pass"] for r in results),
        "negative_control": {
            "v2_update_weight": 0.0,
            "per_seed": control,
            "fails_on_every_seed": all(not r["pass"] for r in control),
        },
    }


def main() -> None:
    doc = {
        "unit": "U7r3",
        "command": COMMAND,
        "pool_sha256": hashlib.sha256((Path(__file__).resolve().parent / "pool.json").read_bytes()).hexdigest(),
        "cold_start_parity": cold_start_parity(),
        "mp_d1": mp_d1(),
        "swipe_response": swipe_response(),
        "design_search_disclosure": (
            "Committed design: additive centroid shift, minmax-normalised, weight 0.5 (first design written). "
            "After it failed seed 7 X-up, these were tried on the same gate seeds and none passed all three: "
            "update weights 0.1-4.0; max/top3/mean kNN similarity; difference-of-centroids direction; "
            "positive-weighted vs negative-weighted ratios 0-1; LinearSVC and logistic-regression decision "
            "shifts; z-score and rank normalisation. Seed 7 held-aside X moved down under every variant. "
            "Topic rule and swipe plan were not changed after the first run."
        ),
    }
    OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: doc[k] for k in ("cold_start_parity",)}, sort_keys=True)[:300])
    print("mp_d1 all_v2_ge_v1:", doc["mp_d1"]["all_v2_ge_v1"])
    print("swipe_response all_seeds_pass:", doc["swipe_response"]["all_seeds_pass"])
    print("negative control fails on every seed:", doc["swipe_response"]["negative_control"]["fails_on_every_seed"])


if __name__ == "__main__":
    main()
