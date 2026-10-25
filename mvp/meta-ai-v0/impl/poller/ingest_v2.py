"""V2 daily ingest of arXiv and HF Papers into the A1 Store (flag ``ingest_v2``, default off).

    python -m impl.poller.ingest_v2 --db PATH --arxiv-max-requests N --hf-max-requests M

Run from ``mvp/meta-ai-v0``. Paper records follow ``spec/schemas/paper.schema.json``; dedup key is
(arXiv id, version). One run-log line per source is appended to ``$LASSE_HOME/ingest_runs.jsonl``.
"""

from __future__ import annotations

import argparse
import copy
import datetime as _dt
import hashlib
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from impl.backend.store import Store, ValidationError, canonical_json, enabled
from impl.poller import hf_papers
from impl.poller.hf_papers import HfItem
from impl.poller.poller import (
    POLITE_DELAY_SECONDS,
    ArxivPoller,
    Https,
    Paper,
    filter_categories,
)
from impl.poller.rate_limits import BudgetExhausted, RequestBudget

RUN_LOG_NAME = "ingest_runs.jsonl"
EXIT_FLAG_OFF = 2

Fetcher = Callable[[str], bytes]
Wall = Callable[[], _dt.datetime]


def _utc_now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def _iso(moment: _dt.datetime) -> str:
    return moment.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lasse_home() -> Path:
    return Path(os.environ.get("LASSE_HOME") or Path.home() / ".lasse")


def compute_ingest_sha256(record: Dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k not in ("ingest_sha256", "embedding_ref")}
    return hashlib.sha256(canonical_json(body)).hexdigest()


def _seal(record: Dict[str, Any]) -> Dict[str, Any]:
    record["ingest_sha256"] = compute_ingest_sha256(record)
    return record


def _empty_sources() -> Dict[str, Any]:
    return {"arxiv": None, "hf": None, "openalex": None, "s2": None}


def _version_of(arxiv_id: str) -> int:
    _, sep, tail = arxiv_id.rpartition("v")
    return int(tail) if sep and tail.isdigit() else 1


def arxiv_record(paper: Paper, fetched_at: str) -> Dict[str, Any]:
    version = _version_of(paper.arxiv_id)
    categories = list(paper.categories) or ([paper.primary_category] if paper.primary_category else [])
    return _seal({
        "id": paper.base_id,
        "version": version,
        "title": paper.title,
        "authors": list(paper.authors),
        "abstract": paper.summary,
        "categories": categories,
        "listed_at": paper.published,
        "sources": {**_empty_sources(),
                    "arxiv": {"url": "https://arxiv.org/abs/{}v{}".format(paper.base_id, version),
                              "fetched_at": fetched_at}},
        "repo_ids": [],
        "embedding_ref": None,
        "ingest_sha256": "",
    })


def _union(first: List[str], second: List[str]) -> List[str]:
    return list(first) + [item for item in second if item not in first]


def upsert_arxiv(store: Store, record: Dict[str, Any]) -> str:
    """Returns "new" (stored, or a higher version replaced the stored record) or "dup"."""
    current = store.get("paper", record["id"])
    if current is None:
        store.put("paper", record)
        return "new"
    provisional = current["sources"]["arxiv"] is None
    if not provisional and record["version"] <= current["version"]:
        return "dup"
    merged = copy.deepcopy(record)
    merged["sources"]["hf"] = current["sources"]["hf"]
    merged["sources"]["openalex"] = current["sources"]["openalex"]
    merged["sources"]["s2"] = current["sources"]["s2"]
    merged["repo_ids"] = list(current["repo_ids"])
    if (current["title"], current["abstract"]) == (merged["title"], merged["abstract"]):
        merged["embedding_ref"] = current["embedding_ref"]
    store.put("paper", _seal(merged))
    return "new"


def upsert_hf(store: Store, item: HfItem, fetched_at: str) -> str:
    """Returns "new" (HF-only paper stored) or "dup" (already stored; HF fields merged in)."""
    source = {"url": hf_papers.HF_PAPER_URL.format(item.arxiv_id), "fetched_at": fetched_at}
    repos = [item.github_repo] if item.github_repo else []
    current = store.get("paper", item.arxiv_id)
    if current is None:
        # HF carries no version; version 1 is provisional until arXiv ingests the paper (arXiv then wins).
        store.put("paper", _seal({
            "id": item.arxiv_id,
            "version": 1,
            "title": item.title,
            "authors": list(item.authors),
            "abstract": item.abstract,
            "categories": [],
            "listed_at": item.published,
            "sources": {**_empty_sources(), "hf": source},
            "repo_ids": repos,
            "embedding_ref": None,
            "ingest_sha256": "",
        }))
        return "new"
    merged = copy.deepcopy(current)
    merged["sources"]["hf"] = source
    merged["repo_ids"] = _union(current["repo_ids"], repos)
    store.put("paper", _seal(merged))
    return "dup"


def _log_line(run_id: str, source: str, started_at: str, finished_at: str, budget: RequestBudget,
              papers_new: int, papers_dup: int, assumptions: List[str],
              error: Optional[str]) -> Dict[str, Any]:
    line: Dict[str, Any] = {
        "run_id": run_id,
        "source": source,
        "started_at": started_at,
        "finished_at": finished_at,
        "requests": budget.requests,
        "request_cap": budget.cap,
        "min_interval_s": budget.min_interval,
        "stopped_by_budget": budget.stopped_by_budget,
        "papers_new": papers_new,
        "papers_dup": papers_dup,
        "assumptions": assumptions,
    }
    if error:
        line["error"] = error
    return line


def append_run_log(path: Path, line: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(canonical_json(line) + b"\n")


def _skip(what: str, exc: Exception) -> None:
    print("skipped {}: {}".format(what, exc), file=sys.stderr)


def run_arxiv(store: Store, run_id: str, cap: int, log_path: Path, fetcher: Optional[Fetcher] = None,
              clock: Callable[[], float] = time.monotonic,
              sleeper: Callable[[float], None] = time.sleep, wall: Wall = _utc_now,
              page_size: int = 100) -> Dict[str, Any]:
    started = _iso(wall())
    budget = RequestBudget(cap, POLITE_DELAY_SECONDS, clock=clock, sleeper=sleeper)
    poller = ArxivPoller(page_size=page_size, fetcher=fetcher, clock=clock, sleeper=sleeper, budget=budget)
    new = dup = 0
    error: Optional[str] = None
    start = 0
    try:
        while True:
            entries = poller.fetch_entries(start, page_size)
            if not entries:
                break
            fetched_at = _iso(wall())
            for paper in filter_categories(entries):
                try:
                    outcome = upsert_arxiv(store, arxiv_record(paper, fetched_at))
                except ValidationError as exc:
                    _skip(paper.arxiv_id, exc)
                    continue
                if outcome == "new":
                    new += 1
                else:
                    dup += 1
            start += page_size
    except BudgetExhausted:
        pass
    except Exception as exc:
        error = "{}: {}".format(type(exc).__name__, exc)
    line = _log_line(run_id, "arxiv", started, _iso(wall()), budget, new, dup, [
        "arXiv 1 request per 3 s, single connection (V0 VERIFIED, https://info.arxiv.org/help/api/tou.html)",
        "retries count against request_cap; end of feed is the first empty page",
        "papers_new counts a higher version that replaced a stored record",
    ], error)
    append_run_log(log_path, line)
    return line


def run_hf(store: Store, run_id: str, cap: int, log_path: Path, fetcher: Optional[Fetcher] = None,
           clock: Callable[[], float] = time.monotonic,
           sleeper: Callable[[float], None] = time.sleep, wall: Wall = _utc_now,
           limit: int = hf_papers.HF_DEFAULT_LIMIT) -> Dict[str, Any]:
    started_dt = wall()
    cap = min(cap, hf_papers.HF_MAX_REQUESTS_PER_RUN)
    budget = RequestBudget(cap, hf_papers.HF_MIN_INTERVAL_SECONDS, clock=clock, sleeper=sleeper)
    fetch = fetcher or (lambda url: Https.open(url))
    new = dup = 0
    error: Optional[str] = None
    day = 0
    try:
        while True:
            date = None if day == 0 else started_dt.date() - _dt.timedelta(days=day)
            items = hf_papers.fetch_daily(fetch, budget, limit, date)
            fetched_at = _iso(wall())
            for item in items:
                if not item.published:
                    _skip(item.arxiv_id, ValueError("no publishedAt"))
                    continue
                try:
                    outcome = upsert_hf(store, item, fetched_at)
                except ValidationError as exc:
                    _skip(item.arxiv_id, exc)
                    continue
                if outcome == "new":
                    new += 1
                else:
                    dup += 1
            day += 1
    except BudgetExhausted:
        pass
    except Exception as exc:
        error = "{}: {}".format(type(exc).__name__, exc)
    line = _log_line(run_id, "hf", _iso(started_dt), _iso(wall()), budget, new, dup, [
        "ASSUMPTION (V0: HF Papers-specific limits UNVERIFIED): 1 request per 3 s, at most 100 requests per run",
        "UNVERIFIED in V0: daily_papers 'date' query parameter pages back one day per request after the first",
        "HF-only papers are stored as provisional version 1 until arXiv ingests them",
    ], error)
    append_run_log(log_path, line)
    return line


def run_ingest(store: Store, arxiv_max_requests: int, hf_max_requests: int,
               arxiv_fetcher: Optional[Fetcher] = None, hf_fetcher: Optional[Fetcher] = None,
               clock: Callable[[], float] = time.monotonic,
               sleeper: Callable[[float], None] = time.sleep, wall: Wall = _utc_now,
               log_path: Optional[Path] = None, run_id: Optional[str] = None,
               arxiv_page_size: int = 100) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """arXiv first, so HF fields merge into arXiv records of the same run."""
    path = log_path or lasse_home() / RUN_LOG_NAME
    rid = run_id or uuid.uuid4().hex
    arxiv = run_arxiv(store, rid, arxiv_max_requests, path, arxiv_fetcher, clock, sleeper, wall, arxiv_page_size)
    hf = run_hf(store, rid, hf_max_requests, path, hf_fetcher, clock, sleeper, wall)
    return arxiv, hf


def _nonneg(text: str) -> int:
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be >= 0")
    return value


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m impl.poller.ingest_v2", description=__doc__.splitlines()[0])
    parser.add_argument("--db", required=True, help="path of the A1 SQLite store")
    parser.add_argument("--arxiv-max-requests", type=_nonneg, default=5)
    parser.add_argument("--hf-max-requests", type=_nonneg, default=1)
    args = parser.parse_args(argv)
    if not enabled("ingest_v2"):
        print("ingest_v2 is off: set LASSE_FLAGS=ingest_v2 to run the v2 ingest", file=sys.stderr)
        return EXIT_FLAG_OFF
    store = Store(args.db)
    arxiv, hf = run_ingest(store, args.arxiv_max_requests, args.hf_max_requests)
    for line in (arxiv, hf):
        print(json.dumps(line, sort_keys=True))
    return 1 if "error" in arxiv or "error" in hf else 0


if __name__ == "__main__":
    sys.exit(main())
