"""HF Papers daily feed: fetch and parse into plain records for the v2 ingest.

Endpoint and field names follow the read-only reference ``impl/backend/pipeline.py``
``HfPapers.daily`` (``https://huggingface.co/api/daily_papers``, field ``githubRepo``).
HF Papers-specific rate limits are UNVERIFIED in V0, so every request goes through a
``RequestBudget`` and the caller logs the assumed cap.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

HF_DAILY_PAPERS_URL = "https://huggingface.co/api/daily_papers"
HF_PAPER_URL = "https://huggingface.co/papers/{}"

# ASSUMPTION (V0: HF Papers-specific limits UNVERIFIED): one request per 3 s, at most 100 per run.
HF_MIN_INTERVAL_SECONDS = 3.0
HF_MAX_REQUESTS_PER_RUN = 100
HF_DEFAULT_LIMIT = 100

_ARXIV_ID = re.compile(r"^\d{4}\.\d{4,5}$")
_REPO_NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_GITHUB_URL = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/?#].*)?$")


@dataclass
class HfItem:
    arxiv_id: str
    title: str
    abstract: str = ""
    authors: List[str] = field(default_factory=list)
    published: str = ""
    github_repo: Optional[str] = None


def normalize_github_repo(value: Optional[str]) -> Optional[str]:
    """``owner/name`` from a GitHub URL or an ``owner/name`` string; None when it is neither."""
    if not value:
        return None
    text = value.strip()
    match = _GITHUB_URL.match(text)
    if match:
        owner, name = match.groups()
    elif _REPO_NAME.match(text):
        owner, _, name = text.partition("/")
        if name.endswith(".git"):
            name = name[:-4]
    else:
        return None
    candidate = "{}/{}".format(owner, name)
    # GitHub owners are alphanumeric plus hyphens, so "github.com/foo" is a host path, not a repo.
    if not name or "." in owner or not _REPO_NAME.match(candidate):
        return None
    return candidate


def parse_daily_papers(raw: bytes) -> List[HfItem]:
    """Parse a ``daily_papers`` response. Entries without an arXiv id or a title are skipped.

    Raises ValueError when the body is not a JSON list.
    """
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("daily_papers body is not JSON: {}".format(exc))
    if not isinstance(data, list):
        raise ValueError("daily_papers body is not a list")
    items: List[HfItem] = []
    for entry in data:
        paper = entry.get("paper") if isinstance(entry, dict) else None
        if not isinstance(paper, dict):
            continue
        arxiv_id = paper.get("id", "")
        title = " ".join((paper.get("title") or "").split())
        if not _ARXIV_ID.match(arxiv_id) or not title:
            continue
        items.append(HfItem(
            arxiv_id=arxiv_id,
            title=title,
            abstract=" ".join((paper.get("summary") or "").split()),
            authors=[a["name"].strip() for a in paper.get("authors", [])
                     if isinstance(a, dict) and (a.get("name") or "").strip()],
            published=paper.get("publishedAt") or "",
            github_repo=normalize_github_repo(paper.get("githubRepo")),
        ))
    return items


def daily_url(limit: int = HF_DEFAULT_LIMIT, date: Optional[_dt.date] = None) -> str:
    params: Dict[str, Any] = {"limit": limit}
    if date is not None:
        # UNVERIFIED in V0: the ``date`` query parameter is used only to page back one day per request.
        params["date"] = date.isoformat()
    return HF_DAILY_PAPERS_URL + "?" + urllib.parse.urlencode(params)


def fetch_daily(fetcher: Callable[[str], bytes], budget: Any, limit: int = HF_DEFAULT_LIMIT,
                date: Optional[_dt.date] = None) -> List[HfItem]:
    """One budgeted request. ``budget.acquire()`` runs first and raises when the cap is spent."""
    budget.acquire()
    return parse_daily_papers(fetcher(daily_url(limit, date)))
