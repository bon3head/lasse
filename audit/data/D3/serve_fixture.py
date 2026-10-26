"""Run api_v2 offline for D3: D1's fixture paper and repos in a SQLite file, fake fetchers, no network.

Usage (cwd = mvp/meta-ai-v0, PYTHONPATH=.):
  python3 ../../audit/data/D3/serve_fixture.py --db <sqlite> --port <n> [--agent codex] [--no-profile] [--calls <file>]
Every fetcher call appends one line ("pdf" or "files <repo id>") to the --calls file, so a test can count them.
LASSE_FLAGS must carry handoff (and ui_v2 for the router); LASSE_HOME is not read by anything D3 runs.
"""

import argparse
import hashlib
import json
from pathlib import Path

from impl.backend import api_handoff
from impl.backend.api_v2 import ApiV2
from impl.backend.store import Store, canonical_json

FIX = Path(__file__).resolve().parents[3] / "mvp" / "meta-ai-v0" / "impl" / "handoff" / "tests" / "fixtures" / "d1"


def load(name):
    return json.loads((FIX / name).read_text())


def seed(store, agent, with_profile):
    paper = load("paper.json")
    for repo in load("repos.json").values():
        store.put("repo", repo)
    others = [dict(paper, id="2401.0000{}".format(n), title="Seed paper {}".format(n), repo_ids=[]) for n in (2, 3)]
    for doc in [paper] + others:
        body = {k: v for k, v in doc.items() if k not in ("ingest_sha256", "embedding_ref")}
        doc["ingest_sha256"] = hashlib.sha256(canonical_json(body)).hexdigest()
        store.put("paper", doc)
    if with_profile:
        store.put("user_profile", {
            "user_id": "local",
            "onboarding": {"topics": ["cs.LG"], "seed_paper_ids": [d["id"] for d in [paper] + others]},
            "settings": {"default_agent": agent, "exploration_on": True, "feed_size": 8, "sources_on": ["arxiv", "hf"]},
        })


def install_fakes(calls_path):
    pdf = (FIX / "fixture_paper.pdf").read_bytes()
    files = load("repo_files.json")

    def log(line):
        if calls_path:
            with open(calls_path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")

    def pdf_fetcher(paper):
        log("pdf")
        return pdf

    def files_fetcher(repo):
        log("files " + repo["id"])
        return files[repo["id"]]

    api_handoff.PDF_FETCHER = pdf_fetcher
    api_handoff.FILES_FETCHER = files_fetcher


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--agent", default="generic")
    parser.add_argument("--no-profile", action="store_true")
    parser.add_argument("--calls", default=None)
    args = parser.parse_args()
    store = Store(args.db)
    seed(store, args.agent, not args.no_profile)
    install_fakes(args.calls)
    server = ApiV2.server(store, "127.0.0.1", args.port)
    print("serving v2 on http://127.0.0.1:{}".format(server.server_port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
