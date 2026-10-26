"""C3 saved library: GET /api/v2/library and POST /api/v2/library/unsave.

A paper is saved when the newest save/unsave SwipeEvent for the local user (Store insert order, every
feed_id) is a save. like, dislike and skip never change that. Repeated saves or repeated unsaves do not
change the state, and ``saved_at`` is the ts of the save that set the current saved state. Events are
read and written through Store's public API only; stored events are never deduped or deleted.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from impl.backend import api_profile
from impl.backend.store import Store, UnknownPaper, ValidationError

USER_ID = api_profile.USER_ID
SORTS = ("saved_at", "listed_at")
ORDERS = ("asc", "desc")
UNSAVE_FEED_ID = "library"
UNSAVE_RANK = 1

Response = Tuple[int, Any]


def _error(status: int, message: str) -> Response:
    return status, {"error": message}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _when(value: Any) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _saved_state(store: Store) -> Dict[str, Dict[str, str]]:
    """paper_id -> {"saved_at", "rec_version"} for every paper whose newest save/unsave is a save."""
    state: Dict[str, Dict[str, str]] = {}
    for event in store.list("swipe_event", user_id=USER_ID):
        action = event["action"]
        if action == "save":
            state.setdefault(event["paper_id"], {"saved_at": event["ts"], "rec_version": event["rec_version"]})
        elif action == "unsave":
            state.pop(event["paper_id"], None)
    return state


def _matches(paper: Dict[str, Any], needle: str) -> bool:
    haystacks = [paper.get("title", ""), paper.get("abstract", ""), *paper.get("authors", [])]
    return any(needle in str(text).casefold() for text in haystacks)


def get_library(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    query = req["query"]
    sort = query.get("sort", "saved_at")
    order = query.get("order", "desc")
    if sort not in SORTS:
        return _error(400, "sort must be one of {}".format(", ".join(SORTS)))
    if order not in ORDERS:
        return _error(400, "order must be one of {}".format(", ".join(ORDERS)))
    needle = query.get("q", "").casefold()

    items: List[Dict[str, Any]] = []
    for paper_id, saved in _saved_state(store).items():
        paper = store.get("paper", paper_id)
        if paper is None or (needle and not _matches(paper, needle)):
            continue
        items.append({"paper": paper, "saved_at": saved["saved_at"]})

    items.sort(key=lambda item: item["paper"]["id"])
    if sort == "saved_at":
        items.sort(key=lambda item: _when(item["saved_at"]), reverse=order == "desc")
    else:
        items.sort(key=lambda item: _when(item["paper"]["listed_at"]), reverse=order == "desc")
    return 200, {"items": items, "count": len(items)}


def post_unsave(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    body = req["body"]
    paper_id = body.get("paper_id") if isinstance(body, dict) else None
    if not isinstance(paper_id, str) or not paper_id:
        return _error(400, "paper_id must be a non-empty string")
    if store.get("paper", paper_id) is None:
        return _error(404, "unknown paper")
    saved = _saved_state(store).get(paper_id)
    if saved is None:
        return _error(404, "paper is not saved")
    event = {
        "user_id": USER_ID,
        "paper_id": paper_id,
        "action": "unsave",
        "ts": _utcnow().isoformat(),
        "feed_id": UNSAVE_FEED_ID,
        "rank": UNSAVE_RANK,
        "rec_version": saved["rec_version"],
    }
    try:
        store.put("swipe_event", event)
    except (ValidationError, UnknownPaper) as exc:
        return _error(400, str(exc))
    return 200, {"event": event}


ROUTES = (
    ("GET", r"^/api/v2/library$", get_library),
    ("POST", r"^/api/v2/library/unsave$", post_unsave),
)
