"""C5 settings routes: settings, ingest status, export and delete.

GET/PUT /api/v2/settings read and write ``settings`` inside the ``user_profile`` doc for the one local
user; GET /api/v2/ingest/status reads the A2 run log (read only); POST /api/v2/export returns the
user's rows as canonical JSON; POST /api/v2/delete {"confirm": "DELETE"} calls ``Store.delete_user``.
Everything goes through Store's public API. ``delete_user`` keeps papers and repos and leaves the
``meta`` rows C2 writes (``event_id:`` and ``undone:``), because Store has no public meta delete.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from impl.backend import api_profile
from impl.backend.store import Store, ValidationError, canonical_json

USER_ID = api_profile.USER_ID
RUN_LOG_NAME = "ingest_runs.jsonl"
INGEST_SOURCES = ("arxiv", "hf", "openalex", "s2", "github")
STALE_AFTER = timedelta(hours=48)
SETTING_KEYS = ("default_agent", "exploration_on", "feed_size", "sources_on")
DELETE_CONFIRM = "DELETE"

Response = Tuple[int, Any]


def _error(status: int, message: str) -> Response:
    return status, {"error": message}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def lasse_home() -> Path:
    return Path(os.environ.get("LASSE_HOME") or Path.home() / ".lasse")


def get_settings(req: Dict[str, Any]) -> Response:
    profile = req["store"].get("user_profile", USER_ID)
    if profile is None:
        return _error(404, "no profile")
    return 200, profile["settings"]


def _clean_settings(body: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not isinstance(body, dict):
        return None, "body must be a JSON object"
    missing = [k for k in SETTING_KEYS if k not in body]
    if missing:
        return None, "settings must include {}".format(", ".join(missing))
    settings = dict(body)
    size = settings["feed_size"]
    if isinstance(size, float) and size.is_integer():
        settings["feed_size"] = int(size)
    return settings, None


def put_settings(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    settings, problem = _clean_settings(req["body"])
    if settings is None:
        return _error(400, problem or "invalid body")
    profile = store.get("user_profile", USER_ID)
    if profile is None:
        return _error(404, "no profile")
    try:
        store.put("user_profile", {**profile, "settings": settings})
    except ValidationError as exc:
        return _error(400, str(exc))
    return 200, settings


def _parse_moment(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value:
        return None
    text = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment


def read_run_log(path: Path) -> Tuple[List[Tuple[datetime, Dict[str, Any]]], int]:
    """Usable run lines as (finished_at, line) in file order, and how many lines were skipped.

    A line is skipped when it is not valid JSON, not a JSON object, names a source outside
    INGEST_SOURCES, or has no parseable ``finished_at``. Blank lines are not counted.
    """
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return [], 0
    runs: List[Tuple[datetime, Dict[str, Any]]] = []
    skipped = 0
    for chunk in raw.split(b"\n"):
        if not chunk.strip():
            continue
        try:
            line = json.loads(chunk.decode("utf-8"))
        except (ValueError, RecursionError):
            skipped += 1
            continue
        finished = _parse_moment(line.get("finished_at")) if isinstance(line, dict) else None
        if finished is None or line.get("source") not in INGEST_SOURCES:
            skipped += 1
            continue
        runs.append((finished, line))
    return runs, skipped


def ingest_status(path: Path, now: datetime) -> Dict[str, Any]:
    runs, _skipped = read_run_log(path)
    newest: Dict[str, Tuple[datetime, Dict[str, Any]]] = {}
    for finished, line in runs:
        current = newest.get(line["source"])
        if current is None or finished >= current[0]:
            newest[line["source"]] = (finished, line)
    by_source = {source: (newest[source][1] if source in newest else None) for source in INGEST_SOURCES}
    stale = not any(finished >= now - STALE_AFTER for finished, _line in newest.values())
    return {"by_source": by_source, "stale": stale}


def get_ingest_status(req: Dict[str, Any]) -> Response:
    try:
        return 200, ingest_status(lasse_home() / RUN_LOG_NAME, _utcnow())
    except OSError as exc:
        return _error(500, "could not read the ingest run log: {}".format(exc.__class__.__name__))


def post_export(req: Dict[str, Any]) -> Response:
    store: Store = req["store"]
    export = {
        "profile": store.get("user_profile", USER_ID),
        "swipe_events": store.list("swipe_event", user_id=USER_ID),
        "feeds": store.list("feed", user_id=USER_ID),
        "handoff_outcomes": store.list("handoff_outcome", user_id=USER_ID),
    }
    return 200, canonical_json(export)


def post_delete(req: Dict[str, Any]) -> Response:
    body = req["body"]
    confirm = body.get("confirm") if isinstance(body, dict) else None
    if not isinstance(confirm, str) or confirm != DELETE_CONFIRM:
        return _error(400, 'send {"confirm": "DELETE"} to delete your data')
    req["store"].delete_user(USER_ID)
    return 200, {"deleted": True, "user_id": USER_ID}


ROUTES = (
    ("GET", r"^/api/v2/settings$", get_settings),
    ("PUT", r"^/api/v2/settings$", put_settings),
    ("GET", r"^/api/v2/ingest/status$", get_ingest_status),
    ("POST", r"^/api/v2/export$", post_export),
    ("POST", r"^/api/v2/delete$", post_delete),
)
