"""Seed the C2 screenshot databases. Usage (cwd = mvp/meta-ai-v0, PYTHONPATH=.): python3 ../../audit/data/C2/seed_fixture.py <db> normal|empty"""

import hashlib
import sys
from datetime import datetime, timedelta, timezone

from impl.backend.store import Store, canonical_json

NOW = datetime.now(timezone.utc)
LISTED = (NOW - timedelta(days=1)).isoformat()
FETCHED = NOW.isoformat()
ABSTRACT = (
    "We study how sparse attention patterns can be learned jointly with the model weights. "
    "Our method matches dense attention on long-context benchmarks while using a fraction of the compute, "
    "and we release code and checkpoints for every experiment."
)

PAPERS = [
    ("2501.00001", "Seed: Graph Neural Networks for Molecules", []),
    ("2501.00002", "Seed: Diffusion Models for Protein Design", []),
    ("2501.00003", "Seed: Retrieval Augmented Generation at Scale", []),
    ("2501.00004", "Learning Sparse Attention Patterns Jointly with Model Weights", ["sparse-lab/learned-sparse-attention"]),
    ("2501.00005", "A Copyleft Toolkit for Efficient Long-Context Inference", ["open-infra/longctx-gpl"]),
    ("2501.00006", "Benchmarking Reasoning Traces Without a Released Codebase", ["anon/unlicensed-traces"]),
    ("2501.00007", "Scaling Laws for Mixture-of-Experts Fine-Tuning", []),
]
REPOS = [
    ("sparse-lab/learned-sparse-attention", "MIT", "allow", 1284),
    ("open-infra/longctx-gpl", "GPL-3.0", "flag", 640),
    ("anon/unlicensed-traces", None, "block", 90),
]


def paper(pid, title, repo_ids):
    body = {
        "id": pid,
        "version": 1,
        "title": title,
        "authors": ["Ada Lovelace", "Alan Turing", "Grace Hopper", "Edsger Dijkstra"],
        "abstract": ABSTRACT,
        "categories": ["cs.LG", "cs.CL"],
        "listed_at": LISTED,
        "sources": {"arxiv": {"url": "https://arxiv.org/abs/" + pid, "fetched_at": FETCHED}, "hf": None, "openalex": None, "s2": None},
        "repo_ids": repo_ids,
        "embedding_ref": None,
    }
    hashed = {k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")}
    body["ingest_sha256"] = hashlib.sha256(canonical_json(hashed)).hexdigest()
    return body


def main(db, kind):
    store = Store(db)
    papers = PAPERS if kind == "normal" else PAPERS[:3]
    if kind == "normal":
        for rid, spdx, state, stars in REPOS:
            store.put("repo", {"id": rid, "url": "https://github.com/" + rid, "spdx": spdx, "license_state": state, "stars": stars,
                               "default_branch": "main", "languages": ["Python"], "fetched_at": FETCHED})
    for pid, title, repo_ids in papers:
        store.put("paper", paper(pid, title, repo_ids if kind == "normal" else []))
    store.put("user_profile", {
        "user_id": "local",
        "onboarding": {"topics": ["cs.LG"], "seed_paper_ids": [p[0] for p in PAPERS[:3]]},
        "settings": {"default_agent": "generic", "exploration_on": True, "feed_size": 8, "sources_on": ["arxiv", "hf", "github"]},
    })


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
