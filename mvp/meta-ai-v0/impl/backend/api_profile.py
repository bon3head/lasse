"""C1 onboarding routes: topics, seed-paper search, and the user profile with its first feed.

The routes are plain handlers plugged into api_v2 through ROUTES. The first feed is made by
one seam, ``cold_start_feed``: v1 ``cold_start_rank`` unless ``rec_v3`` is on and importable.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from impl.backend.store import Store, UnknownPaper, ValidationError, canonical_json, enabled

USER_ID = "local"
MIN_SEEDS = 3
MAX_SEEDS = 5
SEARCH_LIMIT = 20
DEFAULT_SETTINGS: Dict[str, Any] = {
    "default_agent": "generic",
    "exploration_on": True,
    "feed_size": 8,
    "sources_on": ["arxiv", "hf", "github"],
}

Response = Tuple[int, Any]


def _error(status: int, message: str) -> Response:
    return status, {"error": message}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _summary(paper: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": paper["id"],
        "title": paper["title"],
        "authors": paper["authors"],
        "categories": paper["categories"],
        "abstract": paper["abstract"],
    }


def get_topics(req: Dict[str, Any]) -> Response:
    categories = {c for paper in req["store"].list("paper") for c in paper["categories"]}
    return 200, {"topics": sorted(categories)}


def search_papers(req: Dict[str, Any]) -> Response:
    query = req["query"].get("q", "").strip().lower()
    wanted = {t for t in req["query"].get("topics", "").split(",") if t}
    matches: List[Dict[str, Any]] = []
    for paper in req["store"].list("paper"):
        if wanted and not wanted.intersection(paper["categories"]):
            continue
        if query and query not in paper["title"].lower() and query not in paper["abstract"].lower():
            continue
        matches.append(_summary(paper))
        if len(matches) == SEARCH_LIMIT:
            break
    return 200, {"q": req["query"].get("q", ""), "papers": matches}


def get_profile(req: Dict[str, Any]) -> Response:
    profile = req["store"].get("user_profile", USER_ID)
    if profile is None:
        return _error(404, "no profile")
    return 200, profile


def _v1_paper(doc: Dict[str, Any], store: Store) -> Any:
    from impl.recommender.recommender import Paper

    # The store keeps no velocity series; linked-repo stars stand in for star velocity.
    stars = 0
    for repo_id in doc["repo_ids"]:
        repo = store.get("repo", repo_id)
        if repo is not None:
            stars += int(repo["stars"])
    return Paper(
        paper_id=doc["id"],
        title=doc["title"],
        abstract=doc["abstract"],
        tags=list(doc["categories"]),
        published_at=datetime.fromisoformat(doc["listed_at"]),
        citation_velocity=0.0,
        star_velocity=float(stars),
    )


def _v1_cold_start(
    store: Store, exclude: Sequence[str], top_n: int, now: datetime
) -> List[Dict[str, Any]]:
    # Imported here so a missing scientific stack fails the request loudly instead of
    # making api_v2 skip this whole module on ImportError.
    from impl.recommender.recommender import cold_start_rank

    papers = [_v1_paper(doc, store) for doc in store.list("paper") if doc["id"] not in exclude]
    ranked = cold_start_rank(papers, top_n=top_n, now=now)
    return [
        {"paper_id": paper.paper_id, "rank": rank, "score": float(score), "is_explore": False}
        for rank, (paper, score) in enumerate(ranked, start=1)
    ]


def _rec_v3_feed_for_user() -> Optional[Callable[..., Dict[str, Any]]]:
    if not enabled("rec_v3"):
        return None
    try:
        from impl.recommender import rec_v3  # type: ignore[attr-defined]
    except ImportError:
        return None
    return getattr(rec_v3, "feed_for_user", None)


def cold_start_feed(store: Store, profile: Dict[str, Any], now: Optional[datetime] = None) -> Dict[str, Any]:
    """The one seam for the first feed. Returns a Feed doc (feed.schema.json) that is not yet stored."""
    feed_for_user = _rec_v3_feed_for_user()
    if feed_for_user is not None:
        return feed_for_user(store, profile)
    items = _v1_cold_start(
        store,
        profile["onboarding"]["seed_paper_ids"],
        profile["settings"]["feed_size"],
        now or _utcnow(),
    )
    body = {"user_id": profile["user_id"], "rec_version": "v1", "seed": 0, "items": items}
    feed_id = "cold-{}-{}".format(profile["user_id"], hashlib.sha256(canonical_json(body)).hexdigest()[:12])
    return {"feed_id": feed_id, **body}


def _clean_body(body: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(body, dict):
        return None, "body must be a JSON object"
    topics = body.get("topics", [])
    seeds = body.get("seed_paper_ids")
    for name, value in (("topics", topics), ("seed_paper_ids", seeds)):
        if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
            return None, "{} must be a list of non-empty strings".format(name)
    if len(set(topics)) != len(topics):
        return None, "topics must be unique"
    if len(set(seeds)) != len(seeds):
        return None, "seed_paper_ids must be unique"
    if not MIN_SEEDS <= len(seeds) <= MAX_SEEDS:
        return None, "pick {} to {} seed papers, got {}".format(MIN_SEEDS, MAX_SEEDS, len(seeds))
    return {"topics": topics, "seed_paper_ids": seeds}, None


def post_profile(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    onboarding, problem = _clean_body(req["body"])
    if onboarding is None:
        return _error(400, problem or "invalid body")
    missing = [pid for pid in onboarding["seed_paper_ids"] if store.get("paper", pid) is None]
    if missing:
        return _error(400, "unknown seed papers: {}".format(", ".join(missing)))
    existing = store.get("user_profile", USER_ID)
    settings = existing["settings"] if existing else dict(DEFAULT_SETTINGS, sources_on=list(DEFAULT_SETTINGS["sources_on"]))
    profile = {"user_id": USER_ID, "onboarding": onboarding, "settings": settings}
    try:
        first_feed = cold_start_feed(store, profile)
        store.put("user_profile", profile)
        store.put("feed", first_feed)
    except (ValidationError, UnknownPaper) as exc:
        return _error(400, str(exc))
    return 200, {"profile": profile, "first_feed": first_feed}


ROUTES = (
    ("GET", r"^/api/v2/topics$", get_topics),
    ("GET", r"^/api/v2/papers/search$", search_papers),
    ("GET", r"^/api/v2/profile$", get_profile),
    ("POST", r"^/api/v2/profile$", post_profile),
)
