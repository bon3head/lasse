"""Phase A live run for A2b: caps of 2 requests per source, flag ingest_v2 on, real network.

Seed step (not an A2b source, so not in the run log): one arXiv API request through the repo's
ArxivPoller turns two real arXiv ids into Paper records in a fresh temp store. Everything after
that is `run_a2b` against the live GitHub, OpenAlex, HF Papers and Semantic Scholar endpoints.

Usage, from mvp/meta-ai-v0:  python3 ../../audit/data/A2b/live_run.py OUT_DIR
Writes OUT_DIR/run_log_sample.jsonl (raw bytes of the run's ingest_runs.jsonl), OUT_DIR/live_summary.json
and OUT_DIR/store_after.json (the stored Papers, Repos and meta rows).
"""

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["LASSE_FLAGS"] = "ingest_v2"

from impl.backend.store import Store  # noqa: E402
from impl.poller.links import ingest_sha256, iso, now_utc, run_a2b  # noqa: E402
from impl.poller.poller import ArxivPoller  # noqa: E402

ARXIV_IDS = ["2203.02155", "1706.03762"]
CAP = 2


def paper_record(arxiv_paper, fetched_at):
    base = arxiv_paper.base_id
    version = int(arxiv_paper.arxiv_id.rsplit("v", 1)[1]) if "v" in arxiv_paper.arxiv_id[len(base):] else 1
    record = {
        "id": base,
        "version": version,
        "title": arxiv_paper.title,
        "authors": list(arxiv_paper.authors),
        "abstract": arxiv_paper.summary,
        "categories": list(arxiv_paper.categories),
        "listed_at": arxiv_paper.published,
        "sources": {"arxiv": {"url": "https://arxiv.org/abs/" + arxiv_paper.arxiv_id, "fetched_at": fetched_at},
                    "hf": None, "openalex": None, "s2": None},
        "repo_ids": [],
        "embedding_ref": None,
    }
    record["ingest_sha256"] = ingest_sha256(record)
    return record


def main(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="a2b_live_"))
    os.environ["LASSE_HOME"] = str(work / "home")
    store = Store(str(work / "a2b_live.db"))

    fetched_at = iso(now_utc())
    seeded = ArxivPoller().fetch_ids(ARXIV_IDS)
    for arxiv_paper in seeded:
        store.put("paper", paper_record(arxiv_paper, fetched_at))

    token = os.environ.get("GITHUB_TOKEN") or None
    summary = run_a2b(store, github_cap=CAP, openalex_cap=CAP, s2_cap=CAP, hf_cap=CAP, token=token)

    log_bytes = (work / "home" / "ingest_runs.jsonl").read_bytes()
    (out / "run_log_sample.jsonl").write_bytes(log_bytes)
    (out / "live_summary.json").write_text(
        json.dumps({k: v for k, v in summary.items() if k != "run_log"}, sort_keys=True, indent=2) + "\n",
        encoding="utf-8")
    after = {
        "papers": store.list("paper"),
        "repos": store.list("repo"),
        "meta": [
            {"paper_id": r["paper_id"], "key": r["key"], "value_json": r["value_json"]}
            for r in store.db.execute("SELECT paper_id, key, value_json FROM meta ORDER BY paper_id, key")
        ],
    }
    (out / "store_after.json").write_text(
        json.dumps(after, sort_keys=True, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"seeded": [p.arxiv_id for p in seeded], "authenticated_github": bool(token),
                      "summary": {k: v for k, v in summary.items() if k != "run_log"}}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
