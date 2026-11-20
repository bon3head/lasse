"""B2 rec-v3 ranker, behind the default-off flag rec_v3.

Cold start from onboarding seeds and topics; a per-user logistic model trained online
from SwipeEvents with a fixed seed; 1 exploration slot per 8. With rec_v3 off,
feed_for_user serves the v1 ranked_slate order unchanged.

TrainEvent = {paper_id, y: 0|1, w: float >= 0}; w = 0 means excluded.
"""

from __future__ import annotations

import importlib
import logging
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, TypedDict

import numpy as np
from sklearn.linear_model import LogisticRegression

from impl.backend.store.flags import enabled as flag_enabled
from impl.recommender.recommender import Paper, TfidfPaperVectorizer, UserProfile, ranked_slate

LOG = logging.getLogger(__name__)

FLAG = "rec_v3"
OUTCOME_FLAG = "rec_v3_outcome"
OUTCOME_MODULE = "impl.recommender.outcome_signal"
REC_VERSION = "rec-v3"
V1_VERSION = "v1"

# Pre-registered constants (spec/briefs/B2.md); changing one is a spec change.
TOPIC_BONUS = 0.1
BETA_HALF = 10
EXPLORE_EVERY = 8
LR_C = 1.0
LR_SOLVER = "lbfgs"
LR_MAX_ITER = 1000

DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[4] / "audit" / "data" / "B1"

_LIKE_STATE_ACTIONS = ("like", "dislike", "skip")
_V1_SIGNALS = ("like", "dislike", "save", "skip")


class TrainEvent(TypedDict):
    paper_id: str
    y: int
    w: float


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts[:-1] + "+00:00" if ts.endswith(("Z", "z")) else ts)


def _in_ts_order(swipe_events: Iterable[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    return sorted(swipe_events, key=lambda e: _parse_ts(e["ts"]))


def swipe_labels(swipe_events: Iterable[Mapping[str, Any]]) -> List[TrainEvent]:
    """Per-paper TrainEvents from one user's SwipeEvents, replayed in ts order, sorted by paper_id."""
    like_state: Dict[str, Optional[str]] = {}
    saved: Dict[str, bool] = {}
    for event in _in_ts_order(swipe_events):
        pid, action = event["paper_id"], event["action"]
        if action in _LIKE_STATE_ACTIONS:
            like_state[pid] = None if action == "skip" else action
        elif action == "save":
            saved[pid] = True
        elif action == "unsave":
            saved[pid] = False
        else:
            raise ValueError("unknown swipe action {!r}".format(action))
    out: List[TrainEvent] = []
    for pid in sorted(set(like_state) | set(saved)):
        is_saved = saved.get(pid, False)
        state = like_state.get(pid)
        if state == "like" or is_saved:
            out.append({"paper_id": pid, "y": 1, "w": 1.0 + float(is_saved)})
        elif state == "dislike":
            out.append({"paper_id": pid, "y": 0, "w": 1.0})
    return out


def seed_events(profile: Mapping[str, Any]) -> List[TrainEvent]:
    return [{"paper_id": pid, "y": 1, "w": 1.0} for pid in profile["onboarding"]["seed_paper_ids"]]


def _checked(event: Mapping[str, Any]) -> TrainEvent:
    pid, y, w = event["paper_id"], event["y"], event["w"]
    if not isinstance(pid, str) or not pid:
        raise ValueError("TrainEvent paper_id must be a non-empty string: {!r}".format(event))
    if isinstance(y, bool) or y not in (0, 1):
        raise ValueError("TrainEvent y must be 0 or 1: {!r}".format(event))
    w = float(w)
    if not math.isfinite(w) or w < 0:
        raise ValueError("TrainEvent w must be a finite float >= 0: {!r}".format(event))
    return {"paper_id": pid, "y": int(y), "w": w}


def outcome_events(store: Any, user_id: str) -> List[TrainEvent]:
    """Extras from B3's outcome hook; a missing module means no extras."""
    try:
        module = importlib.import_module(OUTCOME_MODULE)
    except ImportError as exc:
        if not (isinstance(exc, ModuleNotFoundError) and exc.name == OUTCOME_MODULE):
            LOG.warning("%s failed to import (%s: %s); no outcome extras", OUTCOME_MODULE, type(exc).__name__, exc)
        return []
    return list(module.outcome_events(store, user_id))


def _unit(v: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(v))
    return v / norm if norm > 0 else np.zeros_like(v)


def _phrase_pattern(topic: str) -> Optional["re.Pattern[str]"]:
    phrase = " ".join(topic.lower().split())
    if not phrase:
        return None
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in phrase.split(" ")) + r"(?!\w)")


class RecV3:
    """Per-user rec-v3 model. fit, then score (pure) or feed.

    A paper matches the user's interests when its categories intersect the topics; a paper
    with no categories matches when a topic occurs as a phrase in its text (title + abstract).
    With no y=1 TrainEvent (zero seeds, no likes or saves), the centroid u falls back to the
    interest-matched papers, and with none of those to the mean of every cached vector.
    """

    def __init__(
        self,
        embeddings: Any,
        seed: int,
        categories: Optional[Mapping[str, Iterable[str]]] = None,
        texts: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.embeddings = embeddings
        self.seed = int(seed)
        self._categories = {pid: frozenset(cats) for pid, cats in (categories or {}).items()}
        self._texts = {pid: " ".join(str(t).lower().split()) for pid, t in (texts or {}).items()}
        self._fitted = False

    def interest_match(self, paper_id: str) -> bool:
        cats = self._categories.get(paper_id)
        if cats:
            return bool(cats & self.topics)
        text = self._texts.get(paper_id)
        return text is not None and any(p.search(text) for p in self._topic_patterns)

    def _known_ids(self) -> List[str]:
        ids = getattr(self.embeddings, "ids", None)
        if ids is not None:
            return sorted(ids)
        return sorted(pid for pid in set(self._categories) | set(self._texts) if pid in self.embeddings)

    def _fallback_centroid(self) -> Optional[np.ndarray]:
        known = self._known_ids()
        matched = [pid for pid in known if self.interest_match(pid)]
        if matched:
            self.cold_source = "interests"
            return _unit(self._x(matched).mean(axis=0))
        if known:
            self.cold_source = "pool_mean"
            return _unit(self._x(known).mean(axis=0))
        self.cold_source = "none"
        return None

    def _x(self, paper_ids: Sequence[str]) -> np.ndarray:
        rows = [_unit(np.asarray(self.embeddings.vector(pid), dtype=np.float64)) for pid in paper_ids]
        if not rows:
            return np.zeros((0, 0), dtype=np.float64)
        return np.vstack(rows)

    def fit(
        self,
        profile: Mapping[str, Any],
        swipe_events: Iterable[Mapping[str, Any]],
        extra: Iterable[Mapping[str, Any]] = (),
        store: Any = None,
    ) -> "RecV3":
        """Train from onboarding seeds, the user's SwipeEvents, extras, and (flag rec_v3_outcome) B3 outcomes."""
        user_id = profile["user_id"]
        events = [e for e in swipe_events if e["user_id"] == user_id]
        extras = [_checked(e) for e in extra]
        if flag_enabled(OUTCOME_FLAG):
            if store is None:
                LOG.warning("%s is on but fit() got no store; no outcome extras", OUTCOME_FLAG)
            else:
                extras.extend(_checked(e) for e in outcome_events(store, user_id))
        seeds = seed_events(profile)
        rest = [t for t in swipe_labels(events) + extras if t["w"] > 0]
        train = seeds + rest
        self.train_events: List[TrainEvent] = train
        self.topics = frozenset(profile["onboarding"]["topics"])
        self._topic_patterns = [p for p in (_phrase_pattern(t) for t in sorted(self.topics)) if p is not None]
        self.n = len(rest)
        self.beta = self.n / (self.n + BETA_HALF)

        x = self._x([t["paper_id"] for t in train])
        y = np.array([t["y"] for t in train], dtype=np.int64)
        w = np.array([t["w"] for t in train], dtype=np.float64)
        positives = x[y == 1]
        self.cold_source = "positives"
        self._u = _unit(positives.mean(axis=0)) if len(positives) else self._fallback_centroid()
        self._model: Optional[LogisticRegression] = None
        if len(set(y.tolist())) == 2:
            self._model = LogisticRegression(
                C=LR_C, solver=LR_SOLVER, max_iter=LR_MAX_ITER, random_state=self.seed
            ).fit(x, y, sample_weight=w)
        self._fitted = True
        return self

    def cold_score(self, paper_ids: Sequence[str]) -> np.ndarray:
        self._require_fit()
        ids = list(paper_ids)
        if not ids:
            return np.zeros(0, dtype=np.float64)
        x = self._x(ids)
        # Row at a time so a paper's score does not depend on which other ids share the call.
        cos = np.array([float(np.dot(row, self._u)) if self._u is not None else 0.0 for row in x], dtype=np.float64)
        bonus = np.array([self.interest_match(pid) for pid in ids], dtype=np.float64)
        return cos + TOPIC_BONUS * bonus

    def score(self, paper_ids: Sequence[str]) -> np.ndarray:
        """s_i for each id. Pure: no exploration, no flag check."""
        c = self.cold_score(paper_ids)
        if self._model is None or len(c) == 0:
            return c
        col = list(self._model.classes_).index(1)
        x = self._x(list(paper_ids))
        p = np.array([self._model.predict_proba(row[None, :])[0, col] for row in x], dtype=np.float64)
        return (1.0 - self.beta) * c + self.beta * (2.0 * p - 1.0)

    def feed(
        self,
        user_id: str,
        candidate_ids: Sequence[str],
        feed_size: int,
        exploration_on: bool,
        feed_id: str,
    ) -> Dict[str, Any]:
        """Feed (schema e04c6df5): exploit by -s then paper_id; explore at ranks 8, 16, ... when on."""
        ids = list(dict.fromkeys(candidate_ids))
        s = self.score(ids)
        order = sorted(range(len(ids)), key=lambda i: (-s[i], ids[i]))
        k = int(feed_size)
        slots = list(range(EXPLORE_EVERY, k + 1, EXPLORE_EVERY)) if exploration_on else []
        below = order[k:]
        n_explore = min(len(slots), len(below))
        rows = [(i, False) for i in order[: k - n_explore]]
        if n_explore:
            picks = np.random.default_rng(self.seed).choice(len(below), size=n_explore, replace=False)
            for rank, j in zip(slots, picks):
                rows.insert(rank - 1, (below[int(j)], True))
        items = [
            {"paper_id": ids[i], "rank": r, "score": float(s[i]), "is_explore": explore}
            for r, (i, explore) in enumerate(rows, start=1)
        ]
        return {"feed_id": feed_id, "user_id": user_id, "rec_version": REC_VERSION, "seed": self.seed, "items": items}

    def _require_fit(self) -> None:
        if not self._fitted:
            raise RuntimeError("RecV3.fit() must be called before score() or feed()")


def _v1_paper(doc: Mapping[str, Any]) -> Paper:
    return Paper(
        paper_id=doc["id"],
        title=doc["title"],
        abstract=doc["abstract"],
        tags=list(doc["categories"]),
        published_at=_parse_ts(doc["listed_at"]),
    )


def _v1_feed(
    papers: Sequence[Mapping[str, Any]],
    profile: Mapping[str, Any],
    swipe_events: Sequence[Mapping[str, Any]],
    seed: int,
    feed_id: str,
    now: Optional[datetime],
) -> Dict[str, Any]:
    """v1 ranked_slate over stored papers, replaying the user's events as v1 signals (unsave has none)."""
    feed = {"feed_id": feed_id, "user_id": profile["user_id"], "rec_version": V1_VERSION, "seed": int(seed), "items": []}
    by_id = {doc["id"]: _v1_paper(doc) for doc in papers}
    rated = {e["paper_id"] for e in swipe_events}
    candidates = [p for pid, p in by_id.items() if pid not in rated]
    if not candidates:
        return feed
    vectorizer = TfidfPaperVectorizer().fit(list(by_id.values()))
    dim = vectorizer.transform(list(by_id.values())[:1]).shape[1]
    v1_profile = UserProfile(dim, vectorizer=vectorizer, categories=profile["onboarding"]["topics"])
    for event in _in_ts_order(swipe_events):
        if event["action"] in _V1_SIGNALS and event["paper_id"] in by_id:
            v1_profile.record(by_id[event["paper_id"]], event["action"])
    slate = ranked_slate(v1_profile, candidates, int(seed), now=now)
    feed["items"] = [
        {"paper_id": p.paper_id, "rank": r, "score": float(score), "is_explore": slot == "explore"}
        for r, (p, score, slot) in enumerate(slate, start=1)
    ]
    return feed


def feed_for_user(
    store: Any,
    user_id: str,
    seed: int,
    feed_id: str,
    embeddings: Any = None,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """The user's Feed: rec-v3 when flag rec_v3 is on, else the v1 ranked_slate order (rec_version "v1").

    embeddings defaults to the B1 pool cache; now is only used by the v1 path (freshness).
    """
    profile = store.get("user_profile", user_id)
    if profile is None:
        raise KeyError(user_id)
    events = store.list("swipe_event", user_id=user_id)
    papers = store.list("paper")
    if not flag_enabled(FLAG):
        return _v1_feed(papers, profile, events, seed, feed_id, now)
    from impl.recommender.embeddings import Embeddings

    emb = embeddings if embeddings is not None else Embeddings.load(DEFAULT_CACHE_DIR)
    swiped = {e["paper_id"] for e in events}
    candidates = [doc["id"] for doc in papers if doc["id"] not in swiped]
    model = RecV3(
        emb,
        seed,
        categories={doc["id"]: doc["categories"] for doc in papers},
        texts={doc["id"]: doc["title"] + " " + doc["abstract"] for doc in papers},
    )
    model.fit(profile, events, store=store)
    settings = profile["settings"]
    return model.feed(user_id, candidates, settings["feed_size"], settings["exploration_on"], feed_id)
