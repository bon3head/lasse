"""Recommender v2 (flag `v2=True`): cold-start parity with v1 and swipe response.

Runs on the frozen U7r3 pool (audit/data/U7r3/pool.json, sha256 427d8373...).
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from datetime import datetime
from pathlib import Path

import numpy as np

from impl.recommender import recommender as rec
from impl.recommender.recommender import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate

POOL_PATH = Path(__file__).resolve().parents[5] / "audit" / "data" / "U7r3" / "pool.json"
POOL_SHA256 = "427d83730aeeb114ed01049016fe75dfbec954fff6df70386e1f5e092d4e37fa"
PERSONAS = ("P1", "P2", "P3", "P4", "P5")
SEEDS = (42, 7, 123)
TOPIC_KEYWORDS = ("agent", "diffusion", "reasoning", "reinforcement learning", "robot", "video", "3d")
N_SWIPED, N_HELD = 8, 6
N_SAVED = 2


def load_pool() -> tuple[list[Paper], datetime]:
    raw = POOL_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == POOL_SHA256
    data = json.loads(raw)
    now = datetime.fromisoformat(data["pulled_at"])
    papers = [
        Paper(
            paper_id=c["arxiv_id"],
            title=c["title"],
            abstract=c["abstract"],
            tags=list(c["categories"]),
            published_at=datetime.fromisoformat(c["published"].replace("Z", "+00:00")),
        )
        for c in data["cards"]
    ]
    return papers, now


def _title_has(paper: Paper, keyword: str) -> bool:
    return re.search(r"\b" + re.escape(keyword) + r"\b", paper.title.lower()) is not None


def choose_topics(papers: list[Paper]) -> tuple[str, str]:
    """X and Y are the two keywords with the most title matches (ties: alphabetical)."""
    counts = sorted(((-sum(_title_has(p, k) for p in papers), k) for k in TOPIC_KEYWORDS))
    return counts[0][1], counts[1][1]


def swipe_plan(papers: list[Paper], seed: int) -> dict:
    """Seeded split of each topic's exclusive cards into swiped and held-aside."""
    x_kw, y_kw = choose_topics(papers)
    rng = np.random.default_rng(seed)
    cards = {}
    for name, kw, other in (("x", x_kw, y_kw), ("y", y_kw, x_kw)):
        ids = sorted(p.paper_id for p in papers if _title_has(p, kw) and not _title_has(p, other))
        order = [ids[i] for i in rng.permutation(len(ids))]
        cards[name] = order
    return {
        "topic_x": x_kw,
        "topic_y": y_kw,
        "x_swiped": cards["x"][:N_SWIPED],
        "x_held": cards["x"][N_SWIPED : N_SWIPED + N_HELD],
        "y_swiped": cards["y"][:N_SWIPED],
        "y_held": cards["y"][N_SWIPED : N_SWIPED + N_HELD],
    }


def _signals(plan: dict) -> list[tuple[str, str]]:
    seq = [(pid, "like" if i < N_SWIPED - N_SAVED else "save") for i, pid in enumerate(plan["x_swiped"])]
    seq += [(pid, "dislike") for pid in plan["y_swiped"]]
    return seq


def _mean_rank(ranking, ids) -> float:
    rank_of = {p.paper_id: i + 1 for i, (p, _) in enumerate(ranking)}
    return float(np.mean([rank_of[i] for i in ids]))


def swipe_response(seed: int) -> dict:
    """Mean ranks of held-aside X/Y cards under v1 and v2, both after the same swipes."""
    papers, now = load_pool()
    by_id = {p.paper_id: p for p in papers}
    plan = swipe_plan(papers, seed)
    vectorizer = TfidfPaperVectorizer().fit(papers)
    profile = UserProfile(dim=len(vectorizer._vectorizer.vocabulary_), vectorizer=vectorizer)
    for pid, signal in _signals(plan):
        profile.record(by_id[pid], signal)
    swiped = {pid for pid, _ in _signals(plan)}
    candidates = [p for p in papers if p.paper_id not in swiped]
    v1 = rec.rank_candidates(profile, candidates, now=now, v2=False)
    v2 = rec.rank_candidates(profile, candidates, now=now, v2=True)
    out = {
        "seed": seed,
        "topic_x": plan["topic_x"],
        "topic_y": plan["topic_y"],
        "x_swiped": plan["x_swiped"],
        "y_swiped": plan["y_swiped"],
        "x_held_aside": plan["x_held"],
        "y_held_aside": plan["y_held"],
        "n_candidates": len(candidates),
        "mean_rank_x_v1": _mean_rank(v1, plan["x_held"]),
        "mean_rank_x_v2": _mean_rank(v2, plan["x_held"]),
        "mean_rank_y_v1": _mean_rank(v1, plan["y_held"]),
        "mean_rank_y_v2": _mean_rank(v2, plan["y_held"]),
    }
    out["x_up"] = out["mean_rank_x_v2"] < out["mean_rank_x_v1"]
    out["y_down"] = out["mean_rank_y_v2"] > out["mean_rank_y_v1"]
    out["pass"] = bool(out["x_up"] and out["y_down"])
    return out


class TestV2ColdStartParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.papers, cls.now = load_pool()
        cls.vectorizer = TfidfPaperVectorizer().fit(cls.papers)

    def _profile(self):
        return UserProfile(dim=len(self.vectorizer._vectorizer.vocabulary_), vectorizer=self.vectorizer)

    def test_cold_start_order_equals_v1_for_every_persona_and_seed(self):
        for persona in PERSONAS:
            for seed in SEEDS + (1, 2, 3):
                with self.subTest(persona=persona, seed=seed):
                    a = ranked_slate(self._profile(), self.papers, seed, now=self.now)
                    b = ranked_slate(self._profile(), self.papers, seed, now=self.now, v2=True)
                    self.assertEqual([(p.paper_id, s, slot) for p, s, slot in a], [(p.paper_id, s, slot) for p, s, slot in b])
                    self.assertEqual(len(b), rec.SlateBuilder.K)

    def test_skip_only_feedback_stays_cold_start(self):
        profile = self._profile()
        profile.record(self.papers[0], "skip")
        a = ranked_slate(profile, self.papers[1:], 42, now=self.now)
        b = ranked_slate(profile, self.papers[1:], 42, now=self.now, v2=True)
        self.assertEqual([p.paper_id for p, _, _ in a], [p.paper_id for p, _, _ in b])

    def test_v1_is_the_default(self):
        profile = self._profile()
        for p in self.papers[:5]:
            profile.record(p, "like")
        for p in self.papers[5:9]:
            profile.record(p, "dislike")
        rest = self.papers[9:]
        default = ranked_slate(profile, rest, 7, now=self.now)
        explicit = ranked_slate(profile, rest, 7, now=self.now, v2=False)
        self.assertEqual([(p.paper_id, s, slot) for p, s, slot in default], [(p.paper_id, s, slot) for p, s, slot in explicit])

    def test_likes_only_keeps_v1_order(self):
        profile = self._profile()
        for p in self.papers[:6]:
            profile.record(p, "like")
        a = rec.rank_candidates(profile, self.papers[6:], now=self.now)
        b = rec.rank_candidates(profile, self.papers[6:], now=self.now, v2=True)
        self.assertEqual([p.paper_id for p, _ in a], [p.paper_id for p, _ in b])


class TestV2SwipeResponse(unittest.TestCase):
    def test_topics_and_held_aside_are_disjoint_and_deterministic(self):
        papers, _ = load_pool()
        for seed in SEEDS:
            plan = swipe_plan(papers, seed)
            self.assertEqual(plan, swipe_plan(papers, seed))
            groups = [plan["x_swiped"], plan["x_held"], plan["y_swiped"], plan["y_held"]]
            flat = [i for g in groups for i in g]
            self.assertEqual(len(flat), len(set(flat)))
            self.assertEqual([len(g) for g in groups], [N_SWIPED, N_HELD, N_SWIPED, N_HELD])
            self.assertNotEqual(plan["topic_x"], plan["topic_y"])

    def test_v2_moves_held_aside_x_up_and_y_down_versus_v1_on_every_seed(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                r = swipe_response(seed)
                self.assertTrue(r["x_up"], r)
                self.assertTrue(r["y_down"], r)

    def test_negative_control_zero_update_weight_fails_on_every_seed(self):
        original = rec.V2_UPDATE_WEIGHT
        rec.V2_UPDATE_WEIGHT = 0.0
        try:
            results = [swipe_response(seed) for seed in SEEDS]
        finally:
            rec.V2_UPDATE_WEIGHT = original
        self.assertEqual([r["pass"] for r in results], [False, False, False], results)
        for r in results:
            self.assertEqual(r["mean_rank_x_v1"], r["mean_rank_x_v2"])
            self.assertEqual(r["mean_rank_y_v1"], r["mean_rank_y_v2"])
        self.assertEqual(rec.V2_UPDATE_WEIGHT, original)


if __name__ == "__main__":
    unittest.main()
