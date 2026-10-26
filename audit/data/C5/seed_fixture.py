"""Seed the C5 screenshot database and run log.

Usage (cwd = mvp/meta-ai-v0, PYTHONPATH=.): python3 ../../audit/data/C5/seed_fixture.py <db> <lasse_home> normal|empty
normal writes a run log into <lasse_home>; empty writes none, so the settings screen says "Never run".
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from impl.backend.tests.test_api_feed import put_profile
from impl.backend.tests.test_api_settings import fixture_store

NOW = datetime.now(timezone.utc)


def stamp(hours_ago):
    return (NOW - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def line(source, hours_ago, **extra):
    base = {
        "run_id": "fixture-run-1", "source": source, "started_at": stamp(hours_ago + 0.1), "finished_at": stamp(hours_ago),
        "requests": 6, "request_cap": 20, "min_interval_s": 3.0, "stopped_by_budget": False,
        "papers_new": 14, "papers_dup": 3, "assumptions": [],
    }
    base.update(extra)
    return base


def main(db, home, kind):
    store = fixture_store(db, listed_at=(NOW - timedelta(days=1)).isoformat())
    put_profile(store)
    if kind == "normal":
        Path(home).mkdir(parents=True, exist_ok=True)
        lines = [
            line("arxiv", 26, papers_new=9, papers_dup=1),
            line("arxiv", 2, papers_new=14, papers_dup=3),
            line("hf", 2, papers_new=5, papers_dup=6, requests=20, stopped_by_budget=True),
            line("github", 1, papers_new=0, papers_dup=0, requests=2, error="HTTP 403 rate limited"),
        ]
        (Path(home) / "ingest_runs.jsonl").write_text("".join(json.dumps(l) + "\n" for l in lines), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
