"""B2 behavior tests for impl.recommender.rec_v3 on synthetic clustered vectors.

`python -m impl.recommender.tests.test_rec_v3 --self-check <path>` (from mvp/meta-ai-v0)
runs behavior tests 1-7 and writes audit/data/B2/self_check.json.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pytest
from jsonschema import Draft202012Validator

from impl.backend.store import Store, canonical_json
from impl.backend.store import flags
from impl.recommender.embeddings import DIM, Embeddings
from impl.recommender.rec_v3 import RecV3, feed_for_user, swipe_labels
from impl.recommender.recommender import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate

_REPO_ROOT = Path(__file__).resolve().parents[5]
_CODE_ROOT = Path(__file__).resolve().parents[3]
FEED_SCHEMA = json.loads((_REPO_ROOT / "spec" / "schemas" / "feed.schema.json").read_text(encoding="utf-8"))

FIXTURE_SEED = 20261025
MODEL_SEED = 7
EXPLORE_SEEDS = list(range(20))
CLUSTERS = ("x", "y", "z")
PER_CLUSTER = 30
NOW = datetime(2026, 1, 20, tzinfo=timezone.utc)
USER = "u1"

_VOCAB = {
    "x": "lattice spinor gauge boson quark hadron",
    "y": "enzyme protein ligand kinase receptor genome",
    "z": "glacier basalt aquifer sediment tectonic magma",
}


def pid_of(cluster: str, j: int) -> str:
    return "9901.%05d" % (CLUSTERS.index(cluster) * 100 + j + 1)


def cluster_ids(cluster: str) -> List[str]:
    return [pid_of(cluster, j) for j in range(PER_CLUSTER)]


def synthetic_embeddings(seed: int = FIXTURE_SEED) -> Embeddings:
    """3 well-separated clusters on the 768-d unit sphere; ids ascending like a B1 cache."""
    rng = np.random.default_rng(seed)
    rows: Dict[str, np.ndarray] = {}
    for cluster in CLUSTERS:
        center = rng.standard_normal(DIM)
        center /= np.linalg.norm(center)
        for pid in cluster_ids(cluster):
            rows[pid] = center + rng.standard_normal(DIM) / np.sqrt(DIM)
    ids = sorted(rows)
    matrix = np.vstack([rows[pid] for pid in ids]).astype("<f4")
    return Embeddings(Path("/nonexistent-synthetic-cache"), ids, matrix, {})


def categories() -> Dict[str, List[str]]:
    return {pid: ["cat." + c] for c in CLUSTERS for pid in cluster_ids(c)}


def profile(seeds: List[str], topics: List[str] = (), feed_size: int = 10, exploration_on: bool = False) -> dict:
    return {
        "user_id": USER,
        "onboarding": {"topics": list(topics), "seed_paper_ids": list(seeds)},
        "settings": {
            "default_agent": "generic",
            "exploration_on": exploration_on,
            "feed_size": feed_size,
            "sources_on": ["arxiv"],
        },
    }


def event(paper_id: str, action: str, t: int) -> dict:
    return {
        "user_id": USER,
        "paper_id": paper_id,
        "action": action,
        "ts": (NOW + timedelta(seconds=t)).isoformat(),
        "feed_id": "f0",
        "rank": 1,
        "rec_version": "rec-v3",
    }


def fitted(events=(), seeds=None, topics=(), extra=(), seed=MODEL_SEED, emb=None) -> RecV3:
    seeds = seeds or cluster_ids("x")[:3]
    model = RecV3(emb or synthetic_embeddings(), seed, categories=categories())
    return model.fit(profile(seeds, topics), list(events), extra=extra)


def all_ids() -> List[str]:
    return sorted(pid for c in CLUSTERS for pid in cluster_ids(c))


def paper_doc(pid: str, cluster: str, j: int) -> dict:
    words = _VOCAB[cluster].split()
    body = {
        "id": pid,
        "version": 1,
        "title": "{} {} study {}".format(words[j % 6].title(), words[(j + 1) % 6], j),
        "authors": ["Synthetic Author"],
        "abstract": " ".join(words[(j + k) % 6] for k in range(12)) + " results number {}".format(j),
        "categories": ["cat." + cluster],
        "listed_at": (NOW - timedelta(days=j % 5)).isoformat(),
        "sources": {"arxiv": None, "hf": None, "openalex": None, "s2": None},
        "repo_ids": [],
        "embedding_ref": None,
    }
    body["ingest_sha256"] = hashlib.sha256(
        canonical_json({k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")})
    ).hexdigest()
    return body


def fixture_store(tmp_path, prof: dict, events=()) -> Store:
    store = Store(str(tmp_path / "s.db"))
    for cluster in CLUSTERS:
        for j, pid in enumerate(cluster_ids(cluster)):
            store.put("paper", paper_doc(pid, cluster, j))
    store.put("user_profile", prof)
    for e in events:
        store.put("swipe_event", e)
    return store


@pytest.fixture
def flags_off(monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)


@pytest.fixture
def rec_v3_on(monkeypatch):
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3")


# --- data shape -------------------------------------------------------------


def test_swipe_labels_follow_latest_like_state_and_saved():
    a, b, c, d, e, f = cluster_ids("x")[:6]
    events = [
        event(a, "like", 1), event(a, "save", 2),
        event(b, "like", 1), event(b, "dislike", 2),
        event(c, "dislike", 1), event(c, "save", 2), event(c, "unsave", 3),
        event(d, "like", 1), event(d, "skip", 2),
        event(e, "save", 1),
        event(f, "dislike", 2), event(f, "like", 1),
    ]
    assert swipe_labels(events) == [
        {"paper_id": a, "y": 1, "w": 2.0},
        {"paper_id": b, "y": 0, "w": 1.0},
        {"paper_id": c, "y": 0, "w": 1.0},
        {"paper_id": e, "y": 1, "w": 2.0},
        {"paper_id": f, "y": 0, "w": 1.0},
    ]


def test_seeds_are_y1_w1_and_n_counts_non_seed_events_with_positive_w():
    seeds = cluster_ids("x")[:3]
    extra = [{"paper_id": cluster_ids("z")[0], "y": 0, "w": 0.0}, {"paper_id": cluster_ids("z")[1], "y": 0, "w": 0.5}]
    model = fitted([event(cluster_ids("x")[5], "like", 1)], seeds=seeds, extra=extra)
    assert model.train_events[:3] == [{"paper_id": s, "y": 1, "w": 1.0} for s in seeds]
    assert model.n == 2 and model.beta == 2 / 12


def test_topic_bonus_is_0_1_on_category_overlap():
    ids = all_ids()
    delta = fitted(topics=["cat.y", "unrelated"]).cold_score(ids) - fitted(topics=[]).cold_score(ids)
    y = set(cluster_ids("y"))
    assert np.allclose(delta, [0.1 if pid in y else 0.0 for pid in ids], rtol=0, atol=1e-15)


def test_score_matches_pre_registered_formula():
    from sklearn.linear_model import LogisticRegression

    emb = synthetic_embeddings()
    events = WARM + [event(pid_of("x", 4), "save", 3), event(pid_of("z", 1), "dislike", 4)]
    model = fitted(events, topics=["cat.x"], emb=emb)
    unit = lambda pid: emb.vector(pid).astype(np.float64) / np.linalg.norm(emb.vector(pid).astype(np.float64))
    train = [(s, 1, 1.0) for s in cluster_ids("x")[:3]] + [
        (pid_of("x", 3), 1, 1.0), (pid_of("x", 4), 1, 2.0), (pid_of("y", 0), 0, 1.0), (pid_of("z", 1), 0, 1.0)]
    x = np.vstack([unit(p) for p, _, _ in train])
    u = x[[i for i, t in enumerate(train) if t[1] == 1]].mean(axis=0)
    u /= np.linalg.norm(u)
    lr = LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, random_state=MODEL_SEED).fit(
        x, [t[1] for t in train], sample_weight=[t[2] for t in train])
    beta = 4 / 14
    ids = all_ids()
    xs = np.vstack([unit(p) for p in ids])
    c = xs @ u + 0.1 * np.array([pid in set(cluster_ids("x")) for pid in ids])
    expected = (1 - beta) * c + beta * (2 * lr.predict_proba(xs)[:, 1] - 1)
    assert np.max(np.abs(model.score(ids) - expected)) <= 1e-12


def test_bad_extra_is_rejected():
    with pytest.raises(ValueError):
        fitted(extra=[{"paper_id": cluster_ids("x")[9], "y": 1, "w": -1.0}])
    with pytest.raises(ValueError):
        fitted(extra=[{"paper_id": cluster_ids("x")[9], "y": 2, "w": 1.0}])


def test_flag_rec_v3_is_off_by_default(flags_off):
    assert flags.enabled("rec_v3") is False
    assert flags.enabled("rec_v3_outcome") is False


def test_score_is_pure_and_ignores_flags(monkeypatch):
    ids = all_ids()
    model = fitted([event(cluster_ids("x")[5], "like", 1), event(cluster_ids("y")[0], "dislike", 2)])
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    off = model.score(ids)
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3,rec_v3_outcome")
    on = model.score(ids)
    model.feed(USER, ids, 16, True, "f1")
    assert np.array_equal(off, on) and np.array_equal(off, model.score(ids))
    assert np.array_equal(model.score(ids[::-1]), off[::-1])
    assert np.array_equal(model.score(ids[5:9]), off[5:9])
    assert np.array_equal(model.score([ids[42]]), off[42:43])


def test_outcome_hook_missing_module_means_no_extras(monkeypatch):
    ids = all_ids()
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    base = fitted().score(ids)
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3,rec_v3_outcome")
    monkeypatch.delitem(sys.modules, "impl.recommender.outcome_signal", raising=False)
    model = RecV3(synthetic_embeddings(), MODEL_SEED, categories=categories())
    model.fit(profile(cluster_ids("x")[:3]), [], store=object())
    assert np.array_equal(model.score(ids), base)


def test_outcome_hook_extras_are_used_when_flag_on(monkeypatch):
    calls = []
    fake = type(sys)("impl.recommender.outcome_signal")
    fake.outcome_events = lambda store, user_id: calls.append(user_id) or [
        {"paper_id": cluster_ids("y")[0], "y": 0, "w": 1.0}
    ]
    monkeypatch.setitem(sys.modules, "impl.recommender.outcome_signal", fake)
    sentinel = object()
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3")
    off = RecV3(synthetic_embeddings(), MODEL_SEED).fit(profile(cluster_ids("x")[:3]), [], store=sentinel)
    assert calls == [] and off.n == 0
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3,rec_v3_outcome")
    on = RecV3(synthetic_embeddings(), MODEL_SEED).fit(profile(cluster_ids("x")[:3]), [], store=sentinel)
    assert calls == [USER] and on.n == 1


# --- behavior test 1 ---------------------------------------------------------


def test_bt1_same_inputs_and_seed_give_identical_feed_bytes(tmp_path, rec_v3_on):
    events = [event(cluster_ids("x")[5], "like", 1), event(cluster_ids("y")[0], "dislike", 2)]
    outs = []
    for run in ("a", "b"):
        model = fitted(events)
        outs.append(canonical_json(model.feed(USER, all_ids(), 16, True, "feed-1")))
    assert outs[0] == outs[1]
    prof = profile(cluster_ids("x")[:3], ["cat.x"], feed_size=16, exploration_on=True)
    via_store = []
    for run in ("a", "b"):
        (tmp_path / run).mkdir()
        store = fixture_store(tmp_path / run, prof, events)
        feed = feed_for_user(store, USER, MODEL_SEED, "feed-1", embeddings=synthetic_embeddings())
        Draft202012Validator(FEED_SCHEMA).validate(feed)
        assert feed["rec_version"] == "rec-v3"
        store.put("feed", feed)
        via_store.append(canonical_json(feed))
    assert via_store[0] == via_store[1]
    assert len(json.loads(via_store[0])["items"]) == 16


# --- behavior test 2 ---------------------------------------------------------


@pytest.mark.parametrize("topics", [[], ["cat.x"]])
@pytest.mark.parametrize("exploration_on", [False, True])
def test_bt2_cold_start_puts_at_least_6_x_items_in_top_8(topics, exploration_on):
    seeds = cluster_ids("x")[:3]
    model = fitted(seeds=seeds, topics=topics)
    assert model.n == 0 and model._model is None
    candidates = [pid for pid in all_ids() if pid not in seeds]
    feed = model.feed(USER, candidates, 8, exploration_on, "f-cold")
    x = set(cluster_ids("x"))
    assert sum(item["paper_id"] in x for item in feed["items"][:8]) >= 6


# --- behavior test 3 ---------------------------------------------------------

WARM = [event(pid_of("x", 3), "like", 1), event(pid_of("y", 0), "dislike", 2)]
HELD_X = cluster_ids("x")[10:]
HELD_Y = cluster_ids("y")[10:]


def test_bt3_like_on_x_raises_held_aside_x():
    before = fitted(WARM).score(HELD_X).mean()
    after = fitted(WARM + [event(pid_of("x", 4), "like", 3)]).score(HELD_X).mean()
    assert after > before


def test_bt3_dislike_on_y_lowers_held_aside_y():
    before = fitted(WARM).score(HELD_Y).mean()
    after = fitted(WARM + [event(pid_of("y", 1), "dislike", 3)]).score(HELD_Y).mean()
    assert after < before


def test_bt3_w0_extra_changes_no_score():
    ids = all_ids()
    for events in ([], WARM):
        base = fitted(events).score(ids)
        for y in (0, 1):
            with_extra = fitted(events, extra=[{"paper_id": pid_of("z", 2), "y": y, "w": 0.0}]).score(ids)
            assert np.max(np.abs(with_extra - base)) <= 1e-12


# --- behavior test 4 ---------------------------------------------------------


def test_bt4_skip_on_unrated_paper_changes_no_score():
    ids = all_ids()
    for events in ([], WARM):
        base = fitted(events).score(ids)
        skipped = fitted(events + [event(pid_of("z", 3), "skip", 5)]).score(ids)
        assert np.max(np.abs(skipped - base)) <= 1e-12


def test_bt4_skip_after_like_returns_scores_to_pre_like():
    ids = all_ids()
    for events in ([], WARM):
        pre = fitted(events).score(ids)
        liked = fitted(events + [event(pid_of("x", 6), "like", 5)]).score(ids)
        unliked = fitted(events + [event(pid_of("x", 6), "like", 5), event(pid_of("x", 6), "skip", 6)]).score(ids)
        assert np.max(np.abs(liked - pre)) > 1e-6
        assert np.max(np.abs(unliked - pre)) <= 1e-12


# --- behavior test 5 ---------------------------------------------------------


def _explore_ranks(feed):
    return [item["rank"] for item in feed["items"] if item["is_explore"]]


def test_bt5_explore_slots_at_8_and_16_and_none_when_off():
    model = fitted(WARM)
    ids = all_ids()
    k8 = model.feed(USER, ids, 8, True, "f")
    k16 = model.feed(USER, ids, 16, True, "f")
    assert len(k8["items"]) == 8 and _explore_ranks(k8) == [8]
    assert len(k16["items"]) == 16 and _explore_ranks(k16) == [8, 16]
    for k in (8, 16):
        off = model.feed(USER, ids, k, False, "f")
        assert _explore_ranks(off) == [] and len(off["items"]) == k
    s = model.score(ids)
    order = [ids[i] for i in sorted(range(len(ids)), key=lambda i: (-s[i], ids[i]))]
    for k, feed in ((8, k8), (16, k16)):
        exploit = [item["paper_id"] for item in feed["items"] if not item["is_explore"]]
        assert exploit == order[: len(exploit)]
        assert all(item["paper_id"] in order[k:] for item in feed["items"] if item["is_explore"])
        below = order[k:]
        draws = np.random.default_rng(MODEL_SEED).choice(len(below), size=k // 8, replace=False)
        assert [i["paper_id"] for i in feed["items"] if i["is_explore"]] == [below[int(j)] for j in draws]


def test_bt5_same_seed_same_pick_and_20_seeds_give_at_least_2_picks():
    ids = all_ids()

    def pick(seed):
        feed = fitted(WARM, seed=seed).feed(USER, ids, 8, True, "f")
        return [item["paper_id"] for item in feed["items"] if item["is_explore"]][0]

    assert pick(MODEL_SEED) == pick(MODEL_SEED)
    picks = {pick(seed) for seed in EXPLORE_SEEDS}
    assert len(picks) >= 2


# --- behavior test 6 ---------------------------------------------------------

V1_EVENTS = [
    event(pid_of("x", 3), "like", 1),
    event(pid_of("x", 4), "save", 2),
    event(pid_of("y", 0), "dislike", 3),
    event(pid_of("z", 0), "skip", 4),
    event(pid_of("x", 4), "unsave", 5),
]


def _v1_reference(store_papers: List[dict], prof: dict, events: List[dict], seed: int):
    papers = [
        Paper(paper_id=d["id"], title=d["title"], abstract=d["abstract"], tags=list(d["categories"]),
              published_at=datetime.fromisoformat(d["listed_at"]))
        for d in store_papers
    ]
    vectorizer = TfidfPaperVectorizer().fit(papers)
    v1 = UserProfile(vectorizer.transform(papers[:1]).shape[1], vectorizer=vectorizer,
                     categories=prof["onboarding"]["topics"])
    by_id = {p.paper_id: p for p in papers}
    for e in sorted(events, key=lambda e: e["ts"]):
        if e["action"] != "unsave":
            v1.record(by_id[e["paper_id"]], e["action"])
    rated = {e["paper_id"] for e in events}
    return ranked_slate(v1, [p for p in papers if p.paper_id not in rated], seed, now=NOW)


@pytest.mark.parametrize("events", [[], V1_EVENTS], ids=["cold", "warm"])
def test_bt6_flag_off_order_equals_v1_ranked_slate(tmp_path, flags_off, events):
    prof = profile(cluster_ids("x")[:3], ["cat.x"], feed_size=16, exploration_on=True)
    store = fixture_store(tmp_path, prof, events)
    feed = feed_for_user(store, USER, MODEL_SEED, "feed-v1", now=NOW)
    Draft202012Validator(FEED_SCHEMA).validate(feed)
    assert feed["rec_version"] == "v1"
    slate = _v1_reference(store.list("paper"), prof, events, MODEL_SEED)
    assert [i["paper_id"] for i in feed["items"]] == [p.paper_id for p, _, _ in slate]
    assert [i["is_explore"] for i in feed["items"]] == [slot == "explore" for _, _, slot in slate]
    assert [i["score"] for i in feed["items"]] == [float(s) for _, s, _ in slate]
    assert len(feed["items"]) == 10


def test_bt6_flag_off_never_touches_embeddings(tmp_path, flags_off):
    class Boom:
        def vector(self, paper_id):
            raise AssertionError("v1 path read an embedding")

    store = fixture_store(tmp_path, profile(cluster_ids("x")[:3]), V1_EVENTS)
    assert feed_for_user(store, USER, MODEL_SEED, "f", embeddings=Boom(), now=NOW)["rec_version"] == "v1"


# --- FAIL-redo 1: zero seeds, missing categories ------------------------------

INTEREST = "enzyme kinetics"
_FIX1_WORDS = {
    "x": "lattice spinor gauge boson quark hadron",
    "y": "protein ligand kinase receptor genome folding",
    "z": "glacier basalt aquifer sediment tectonic magma",
}


def fix1_texts() -> Dict[str, str]:
    """Title + abstract per paper; only every third Y paper names the interest phrase."""
    out = {}
    for c in CLUSTERS:
        words = _FIX1_WORDS[c].split()
        for j, pid in enumerate(cluster_ids(c)):
            text = " ".join(words[(j + k) % 6] for k in range(10))
            if c == "y" and j % 3 == 0:
                text = "Enzyme Kinetics of " + text
            out[pid] = text
    return out


def zero_seed_profile(topics) -> dict:
    """Below the schema's 3-seed minimum on purpose: the shape Verdict reported personas arriving in."""
    return {"user_id": USER, "onboarding": {"topics": list(topics), "seed_paper_ids": []}, "settings": {}}


def fit_zero_seed(topics, categories=None, texts=None) -> RecV3:
    return RecV3(synthetic_embeddings(), MODEL_SEED, categories=categories, texts=texts).fit(
        zero_seed_profile(topics), [])


def ndcg8(feed, relevant) -> float:
    from impl.recommender.recommender import RankingMetrics

    return RankingMetrics.ndcg_at_k([i["paper_id"] for i in feed["items"]], relevant, k=8)


def seeded_random_ndcg8(candidates, relevant, seeds=EXPLORE_SEEDS) -> float:
    from impl.recommender.recommender import RankingMetrics

    vals = []
    for s in seeds:
        order = [candidates[i] for i in np.random.default_rng(s).permutation(len(candidates))]
        vals.append(RankingMetrics.ndcg_at_k(order, relevant, k=8))
    return float(np.mean(vals))


def test_fix1_zero_seeds_missing_categories_is_not_constant():
    model = fit_zero_seed([INTEREST], categories={}, texts=fix1_texts())
    s = model.score(all_ids())
    assert model.cold_source == "interests"
    assert len(np.unique(s)) > 1 and np.any(s != 0)


def test_fix1_zero_seeds_no_interest_signal_falls_back_to_pool_mean_not_constant():
    for topics in ([], ["cat.y"], [INTEREST]):
        model = fit_zero_seed(topics, categories={}, texts=None)
        s = model.score(all_ids())
        assert model.cold_source == "pool_mean"
        assert len(np.unique(s)) > 1 and np.all(np.isfinite(s))


def test_fix1_text_stands_in_for_missing_categories_only():
    texts = fix1_texts()
    no_cats = fit_zero_seed([INTEREST], categories={}, texts=texts)
    matched = {pid for pid, t in texts.items() if INTEREST in t.lower()}
    assert {pid for pid in all_ids() if no_cats.interest_match(pid)} == matched
    with_cats = fit_zero_seed([INTEREST], categories=categories(), texts=texts)
    assert not any(with_cats.interest_match(pid) for pid in all_ids())


def test_fix1_seeded_scores_unchanged_when_categories_present():
    ids = all_ids()
    seeds = cluster_ids("x")[:3]
    base = RecV3(synthetic_embeddings(), MODEL_SEED, categories=categories()).fit(profile(seeds, ["cat.x"]), WARM)
    with_text = RecV3(synthetic_embeddings(), MODEL_SEED, categories=categories(), texts=fix1_texts()).fit(
        profile(seeds, ["cat.x"]), WARM)
    assert base.cold_source == with_text.cold_source == "positives"
    assert np.array_equal(base.score(ids), with_text.score(ids))


@pytest.mark.parametrize("source", ["text", "categories"])
def test_fix1_interest_slice_with_zero_seeds_beats_seeded_random(source):
    ids = all_ids()
    relevant = cluster_ids("y")
    if source == "text":
        model = fit_zero_seed([INTEREST], categories={}, texts=fix1_texts())
    else:
        model = fit_zero_seed(["cat.y"], categories=categories(), texts=None)
    id_order_feed = {"items": [{"paper_id": pid} for pid in ids[:8]]}
    assert ndcg8(id_order_feed, relevant) == 0.0
    feed = model.feed(USER, ids, 8, False, "f-fix1")
    v3 = ndcg8(feed, relevant)
    rand = seeded_random_ndcg8(ids, relevant)
    assert v3 > 0 and v3 > rand
    if source == "text":
        named = {pid for pid, t in fix1_texts().items() if INTEREST in t.lower()}
        unnamed = [pid for pid in ids if pid not in named]
        unnamed_y = [pid for pid in relevant if pid not in named]
        held = model.feed(USER, unnamed, 8, False, "f-fix1-held")
        assert ndcg8(held, unnamed_y) > seeded_random_ndcg8(unnamed, unnamed_y)
        s = dict(zip(ids, model.score(ids)))
        others = [s[p] for p in ids if p not in relevant]
        assert np.mean([s[p] for p in unnamed_y]) > np.mean(others)


def test_fix1_self_check_counts_skip_as_skip():
    ok = summarize({"a": "passed", "b": "skipped"})
    assert ok["pass"] is True and ok["cases_skipped"] == ["b"] and ok["cases_failed"] == []
    assert summarize({"a": "passed", "b": "failed"})["pass"] is False
    assert summarize({"a": "skipped"})["pass"] is False


# --- self-check writer --------------------------------------------------------

BEHAVIOR_TESTS = {
    1: ("same inputs and seed give identical Feed canonical bytes", ["test_bt1_"]),
    2: ("cold start with seeds in cluster X puts >= 6 X items in the top 8", ["test_bt2_"]),
    3: ("like on X raises held-aside X; dislike on Y lowers held-aside Y; w=0 extra changes no score (<=1e-12)",
        ["test_bt3_"]),
    4: ("skip on unrated paper changes no score; skip after like returns to pre-like (<=1e-12)", ["test_bt4_"]),
    5: ("K=8 explore at rank 8, K=16 at 8 and 16, off gives 0; same seed same pick; 20 seeds >= 2 picks",
        ["test_bt5_"]),
    6: ("flag off: order equals v1 ranked_slate on the same fixture", ["test_bt6_"]),
}
EXISTING_TESTS = ["test_embeddings.py", "test_recommender.py", "test_recsys_spec.py"]


class _Collector:
    def __init__(self) -> None:
        self.results: Dict[str, str] = {}

    def pytest_runtest_logreport(self, report: Any) -> None:
        if report.when == "call" or report.outcome != "passed":
            prior = self.results.get(report.nodeid)
            if prior is None or prior == "passed":
                self.results[report.nodeid] = report.outcome


def _run(paths: List[str]) -> Dict[str, str]:
    collector = _Collector()
    code = pytest.main(["-q", "-p", "no:cacheprovider", *paths], plugins=[collector])
    if code not in (0, 1):
        raise SystemExit("pytest exited {}".format(code))
    return collector.results


def _cold_first_dislike_diagnostic() -> Dict[str, Any]:
    before = fitted([]).score(HELD_Y).mean()
    after = fitted([event(pid_of("y", 0), "dislike", 1)]).score(HELD_Y).mean()
    return {
        "gates_nothing": True,
        "what": "from pure cold start (3 X seeds, no swipes) one dislike on Y; mean score of held-aside Y",
        "before": float(before),
        "after": float(after),
        "direction": "raised" if after > before else "lowered",
        "why": "first non-seed y=0 event turns on s=(1-b)c+b(2p-1); the 3:1 class ratio puts p>0.5 on Y",
    }


def summarize(outcomes: Dict[str, str]) -> Dict[str, Any]:
    """A skip (e.g. torch missing) is reported as a skip, not a failure; any non-pass, non-skip fails."""
    failed = sorted(k for k, v in outcomes.items() if v not in ("passed", "skipped"))
    skipped = sorted(k for k, v in outcomes.items() if v == "skipped")
    passed = sum(v == "passed" for v in outcomes.values())
    return {"cases_total": len(outcomes), "cases_passed": passed, "cases_skipped": skipped,
            "cases_failed": failed, "pass": passed > 0 and not failed}


FIX1_PREFIX = "test_fix1_"


def write_self_check(out: Path) -> int:
    here = Path(__file__).resolve()
    tests_dir = here.parent
    own = _run([str(here)])
    existing = _run([str(tests_dir / name) for name in EXISTING_TESTS])
    short = {k.split("::", 1)[1]: v for k, v in sorted(own.items())}
    entries = []
    for n, (desc, prefixes) in BEHAVIOR_TESTS.items():
        cases = {k: v for k, v in short.items() if any(k.startswith(p) for p in prefixes)}
        entries.append({"test": n, "description": desc, "cases": cases, **summarize(cases)})
    entries.append({"test": 7, "description": "existing impl/recommender/tests pass", "files": EXISTING_TESTS,
                    **summarize(existing)})
    fix1 = {k: v for k, v in short.items() if k.startswith(FIX1_PREFIX)}
    grouped = [p for _, ps in BEHAVIOR_TESTS.values() for p in ps] + [FIX1_PREFIX]
    other = {k: v for k, v in short.items() if not any(k.startswith(p) for p in grouped)}
    report = {
        "unit": "B2",
        "behavior_tests": entries,
        "all_behavior_tests_pass": all(e["pass"] for e in entries),
        "fix1_tests": {"description": "zero seeds, missing categories, interest-slice NDCG vs seeded random",
                       "cases": fix1, **summarize(fix1)},
        "acceptance_flag_off_by_default": other.get("test_flag_rec_v3_is_off_by_default") == "passed",
        "other_tests": other,
        "seeds": {
            "fixture_vectors": FIXTURE_SEED,
            "model": MODEL_SEED,
            "explore_sweep": EXPLORE_SEEDS,
            "note": "model seed is RecV3 seed: LogisticRegression random_state and numpy default_rng for explore picks",
        },
        "fixtures": "synthetic only: 3 clusters x 30 papers, 768-d, center + N(0, 1/768) noise; ids 9901.00001-9901.00230",
        "diagnostics": {"cold_first_dislike_on_y": _cold_first_dislike_diagnostic()},
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False).encode("utf-8") + b"\n")
    print(json.dumps({"all_behavior_tests_pass": report["all_behavior_tests_pass"],
                      "fix1_tests_pass": report["fix1_tests"]["pass"]}))
    ok = report["all_behavior_tests_pass"] and report["fix1_tests"]["pass"] and report["acceptance_flag_off_by_default"]
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--self-check":
        raise SystemExit("usage: python -m impl.recommender.tests.test_rec_v3 --self-check <out.json>")
    sys.exit(write_self_check(Path(sys.argv[2])))
