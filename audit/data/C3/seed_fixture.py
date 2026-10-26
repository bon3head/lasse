"""Seed the C3 screenshot fixture db. Usage (cwd = mvp/meta-ai-v0): python3 ../../audit/data/C3/seed_fixture.py <db>

Four papers are saved, one is saved then unsaved, one only liked, so the library shows exactly four."""

import hashlib
import sys

from impl.backend.store import Store, canonical_json

PAPERS = [
    ("2401.00001", "Learning Sparse Attention Patterns Jointly with Model Weights", ["Ada Lovelace", "Alan Turing", "Grace Hopper"], "2026-01-15T12:00:00+00:00",
     "We study how sparse attention patterns can be learned jointly with the model weights. Our method matches dense attention on long-context benchmarks while using a fraction of the compute."),
    ("2401.00002", "A Theory of Sparse Attention Without Reference Code", ["Katherine Johnson"], "2026-01-17T09:00:00+00:00",
     "We give a convergence analysis for sparse attention and show where the usual dense-attention guarantees break down."),
    ("2401.00003", "Retrieval-Augmented Fine-Tuning for Small Language Models", ["Barbara Liskov", "Donald Knuth"], "2026-01-12T08:30:00+00:00",
     "Small language models gain the most from retrieval when fine-tuning exposes them to noisy retrieved passages."),
    ("2401.00004", "Efficient Diffusion Sampling with Learned Step Schedules", ["Edsger Dijkstra", "Margaret Hamilton", "Claude Shannon", "Dennis Ritchie"], "2026-01-19T16:45:00+00:00",
     "A learned schedule cuts the number of diffusion sampling steps by four times with no measurable loss in sample quality."),
    ("2401.00005", "A Paper That Was Saved and Then Unsaved", ["Tim Berners-Lee"], "2026-01-18T10:00:00+00:00", "This one is not in the library."),
    ("2401.00006", "A Paper That Was Only Liked", ["Vint Cerf"], "2026-01-16T10:00:00+00:00", "Liking is not saving."),
]

# (paper, action, ts). Saved order, oldest first: 00003, 00001, 00004, 00002.
EVENTS = [
    ("2401.00003", "save", "2026-02-01T09:00:00+00:00"),
    ("2401.00005", "save", "2026-02-02T09:00:00+00:00"),
    ("2401.00001", "save", "2026-02-03T09:00:00+00:00"),
    ("2401.00005", "unsave", "2026-02-04T09:00:00+00:00"),
    ("2401.00006", "like", "2026-02-05T09:00:00+00:00"),
    ("2401.00004", "save", "2026-02-06T09:00:00+00:00"),
    ("2401.00002", "save", "2026-02-07T09:00:00+00:00"),
]


def paper(pid, title, authors, listed_at, abstract):
    body = {
        "id": pid,
        "version": 1,
        "title": title,
        "authors": authors,
        "abstract": abstract,
        "categories": ["cs.LG"],
        "listed_at": listed_at,
        "sources": {"arxiv": {"url": "https://arxiv.org/abs/" + pid, "fetched_at": listed_at}, "hf": None, "openalex": None, "s2": None},
        "repo_ids": [],
        "embedding_ref": None,
    }
    hashed = {k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")}
    body["ingest_sha256"] = hashlib.sha256(canonical_json(hashed)).hexdigest()
    return body


def main(db):
    store = Store(db)
    for row in PAPERS:
        store.put("paper", paper(*row))
    for index, (pid, action, ts) in enumerate(EVENTS, start=1):
        store.put(
            "swipe_event",
            {"user_id": "local", "paper_id": pid, "action": action, "ts": ts, "feed_id": "fixture-feed", "rank": index, "rec_version": "v1"},
        )
    print("seeded", db)


if __name__ == "__main__":
    main(sys.argv[1])
