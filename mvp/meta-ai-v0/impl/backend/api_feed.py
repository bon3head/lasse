"""C2 feed and swipe routes: GET /api/v2/feed, POST /api/v2/events, POST /api/v2/events/undo.

The feed comes from C1's seam ``cold_start_feed``; this module only filters it by
``settings.sources_on``, stores it, and decorates the items into cards. Events are written
through Store's public API. ``event_id`` never enters a SwipeEvent doc: it is logged as meta.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from impl.backend import api_profile
from impl.backend.store import Store, UnknownPaper, ValidationError, canonical_json
from impl.license_gate import resolve_license, summarize_for_card

USER_ID = api_profile.USER_ID
ACTIONS = ("like", "dislike", "save", "skip", "unsave")
PAPER_SOURCES = ("arxiv", "hf", "openalex", "s2")
MAX_EVENT_ID_LEN = 128

Response = Tuple[int, Any]


def _error(status: int, message: str) -> Response:
    return status, {"error": message}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _paper_has_source(paper: Dict[str, Any], sources_on: List[str]) -> bool:
    sources = paper.get("sources") or {}
    for name in sources_on:
        if name == "github":
            if paper.get("repo_ids"):
                return True
        elif name in PAPER_SOURCES and sources.get(name) is not None:
            return True
    return False


def _feed_id(body: Dict[str, Any]) -> str:
    return "cold-{}-{}".format(body["user_id"], hashlib.sha256(canonical_json(body)).hexdigest()[:12])


def _filter_by_sources(store: Store, feed: Dict[str, Any], sources_on: List[str]) -> Dict[str, Any]:
    kept = []
    for item in feed["items"]:
        paper = store.get("paper", item["paper_id"])
        if paper is not None and _paper_has_source(paper, sources_on):
            kept.append(item)
    if len(kept) == len(feed["items"]):
        return feed
    items = [dict(item, rank=rank) for rank, item in enumerate(kept, start=1)]
    body = {"user_id": feed["user_id"], "rec_version": feed["rec_version"], "seed": feed["seed"], "items": items}
    return {"feed_id": _feed_id(body), **body}


def _repo_card(store: Store, paper: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for repo_id in paper["repo_ids"]:
        repo = store.get("repo", repo_id)
        if repo is None:
            continue
        spdx = repo["spdx"]
        license_doc = None if spdx is None else {"spdx_id": spdx, "key": spdx.lower(), "name": spdx}
        summary = summarize_for_card(resolve_license({"full_name": repo["id"], "license": license_doc}))
        return {"id": repo["id"], "url": repo["url"], "license": summary}
    return None


def _cards(store: Store, feed: Dict[str, Any]) -> List[Dict[str, Any]]:
    cards = []
    for item in feed["items"]:
        paper = store.get("paper", item["paper_id"])
        if paper is None:
            continue
        cards.append(
            {
                "paper": paper,
                "rank": item["rank"],
                "score": item["score"],
                "is_explore": item["is_explore"],
                "repo": _repo_card(store, paper),
            }
        )
    return cards


def _parse_seed(query: Dict[str, str]) -> Optional[str]:
    if "seed" not in query:
        return None
    raw = query["seed"].strip()
    digits = raw[1:] if raw[:1] in "+-" else raw
    if not digits or not digits.isascii() or not digits.isdigit():
        return "seed must be an integer"
    return None


def get_feed(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    problem = _parse_seed(req["query"])
    if problem:
        return _error(400, problem)
    profile = store.get("user_profile", USER_ID)
    if profile is None:
        return _error(404, "no profile")
    try:
        feed = api_profile.cold_start_feed(store, profile)
        feed = _filter_by_sources(store, feed, profile["settings"]["sources_on"])
        store.put("feed", feed)
    except (ValidationError, UnknownPaper) as exc:
        return _error(400, str(exc))
    return 200, {"feed": feed, "cards": _cards(store, feed)}


def _int_rank(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _clean_event(body: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(body, dict):
        return None, "body must be a JSON object"
    event_id = body.get("event_id")
    if not isinstance(event_id, str) or not event_id or len(event_id) > MAX_EVENT_ID_LEN:
        return None, "event_id must be a non-empty string"
    for name in ("paper_id", "feed_id"):
        if not isinstance(body.get(name), str) or not body[name]:
            return None, "{} must be a non-empty string".format(name)
    if body.get("action") not in ACTIONS:
        return None, "action must be one of {}".format(", ".join(ACTIONS))
    if not _int_rank(body.get("rank")):
        return None, "rank must be an integer >= 1"
    return {k: body[k] for k in ("event_id", "paper_id", "action", "feed_id", "rank")}, None


def _swipe(store: Store, feed: Dict[str, Any], paper_id: str, action: str, rank: int) -> Dict[str, Any]:
    event = {
        "user_id": USER_ID,
        "paper_id": paper_id,
        "action": action,
        "ts": _utcnow().isoformat(),
        "feed_id": feed["feed_id"],
        "rank": rank,
        "rec_version": feed["rec_version"],
    }
    store.put("swipe_event", event)
    return event


def post_event(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    clean, problem = _clean_event(req["body"])
    if clean is None:
        return _error(400, problem or "invalid body")
    feed = store.get("feed", clean["feed_id"])
    if feed is None:
        return _error(404, "unknown feed")
    item = next((i for i in feed["items"] if i["paper_id"] == clean["paper_id"]), None)
    if item is None:
        return _error(400, "paper is not in that feed")
    if item["rank"] != clean["rank"]:
        return _error(400, "rank does not match the feed")
    meta_key = "event_id:{}".format(clean["event_id"])
    seen = store.get_meta(clean["paper_id"], meta_key)
    if seen is not None:
        return 200, {"duplicate": True, "event": None, "logged": json.loads(seen)}
    try:
        event = _swipe(store, feed, clean["paper_id"], clean["action"], clean["rank"])
    except (ValidationError, UnknownPaper) as exc:
        return _error(400, str(exc))
    logged = {"feed_id": clean["feed_id"], "rank": clean["rank"]}
    store.set_meta(clean["paper_id"], meta_key, canonical_json(logged).decode("utf-8"))
    return 200, {"duplicate": False, "event": event, "logged": logged}


def _undo_marker_key(feed_id: str, index: int) -> str:
    return "undone:{}:{}".format(feed_id, index)


def _last_undoable(store: Store, feed_id: str) -> Tuple[List[dict], Optional[int]]:
    """Index of the newest event in the feed that is neither undone nor an undo's own reversal."""
    events = store.list("swipe_event", user_id=USER_ID, feed_id=feed_id)
    undone = set()
    reversals = set()
    for index, event in enumerate(events):
        raw = store.get_meta(event["paper_id"], _undo_marker_key(feed_id, index))
        if raw is None:
            continue
        undone.add(index)
        reversal = json.loads(raw).get("reversal_index")
        if reversal is not None:
            reversals.add(reversal)
    for index in range(len(events) - 1, -1, -1):
        if index not in undone and index not in reversals:
            return events, index
    return events, None


def post_undo(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    body = req["body"]
    feed_id = body.get("feed_id") if isinstance(body, dict) else None
    if not isinstance(feed_id, str) or not feed_id:
        return _error(400, "feed_id must be a non-empty string")
    feed = store.get("feed", feed_id)
    if feed is None:
        return _error(404, "unknown feed")
    events, target_index = _last_undoable(store, feed_id)
    if target_index is None:
        return 200, {"undone": None, "event": None}
    target = events[target_index]
    reversal_action = {"save": "unsave", "like": "skip", "dislike": "skip"}.get(target["action"])
    reversal = None
    reversal_index = None
    if reversal_action is not None:
        try:
            reversal = _swipe(store, feed, target["paper_id"], reversal_action, target["rank"])
        except (ValidationError, UnknownPaper) as exc:
            return _error(400, str(exc))
        reversal_index = len(events)
    marker = canonical_json({"reversal_index": reversal_index}).decode("utf-8")
    store.set_meta(target["paper_id"], _undo_marker_key(feed_id, target_index), marker)
    return 200, {"undone": target, "event": reversal}


ROUTES = (
    ("GET", r"^/api/v2/feed$", get_feed),
    ("POST", r"^/api/v2/events$", post_event),
    ("POST", r"^/api/v2/events/undo$", post_undo),
)
