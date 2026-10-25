"""Seed the C4 screenshot fixture db. Usage (cwd = mvp/meta-ai-v0): python3 ../../audit/data/C4/seed_fixture.py <db>"""

import hashlib
import sys

from impl.backend.store import Store, canonical_json

TS = "2026-01-15T12:00:00+00:00"
ABSTRACT = (
    "We study how sparse attention patterns can be learned jointly with the model weights. "
    "Our method matches dense attention on long-context benchmarks while using a fraction of the compute, "
    "and we release code and checkpoints."
)


def paper(pid, repo_ids, title, sources):
    body = {
        "id": pid,
        "version": 1,
        "title": title,
        "authors": ["Ada Lovelace", "Alan Turing", "Grace Hopper"],
        "abstract": ABSTRACT,
        "categories": ["cs.LG", "cs.CL"],
        "listed_at": TS,
        "sources": sources,
        "repo_ids": repo_ids,
        "embedding_ref": None,
    }
    hashed = {k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")}
    body["ingest_sha256"] = hashlib.sha256(canonical_json(hashed)).hexdigest()
    return body


def main(db):
    store = Store(db)
    store.put(
        "repo",
        {
            "id": "sparse-lab/learned-sparse-attention",
            "url": "https://github.com/sparse-lab/learned-sparse-attention",
            "spdx": "MIT",
            "license_state": "allow",
            "stars": 1284,
            "default_branch": "main",
            "languages": ["Python", "CUDA", "C++"],
            "fetched_at": "2026-01-16T09:30:00+00:00",
        },
    )
    store.put(
        "paper",
        paper(
            "2401.00001",
            ["sparse-lab/learned-sparse-attention"],
            "Learning Sparse Attention Patterns Jointly with Model Weights",
            {
                "arxiv": {"url": "https://arxiv.org/abs/2401.00001", "fetched_at": TS},
                "hf": {"url": "https://huggingface.co/papers/2401.00001", "fetched_at": "2026-01-16T08:30:00+00:00"},
                "openalex": None,
                "s2": None,
            },
        ),
    )
    store.put(
        "paper",
        paper(
            "2401.00002",
            [],
            "A Theory of Sparse Attention Without Reference Code",
            {"arxiv": {"url": "https://arxiv.org/abs/2401.00002", "fetched_at": TS}, "hf": None, "openalex": None, "s2": None},
        ),
    )
    print("seeded", db)


if __name__ == "__main__":
    main(sys.argv[1])
