"""Valid v2 shape fixtures for A1 tests (canonical hashes precomputed)."""

from __future__ import annotations

import copy
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict

from impl.backend.store.store import canonical_json

_TS = "2026-01-15T12:00:00+00:00"


def _paper_body() -> Dict[str, Any]:
    return {
        "id": "2401.00001",
        "version": 1,
        "title": "Fixture Paper",
        "authors": ["Ada Lovelace"],
        "abstract": "An abstract.",
        "categories": ["cs.LG"],
        "listed_at": _TS,
        "sources": {
            "arxiv": {"url": "https://arxiv.org/abs/2401.00001", "fetched_at": _TS},
            "hf": None,
            "openalex": None,
            "s2": None,
        },
        "repo_ids": [],
        "embedding_ref": None,
    }


def paper() -> Dict[str, Any]:
    body = _paper_body()
    digest = hashlib.sha256(
        canonical_json({k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")})
    ).hexdigest()
    body["ingest_sha256"] = digest
    return body


def repo() -> Dict[str, Any]:
    return {
        "id": "org/fixture",
        "url": "https://github.com/org/fixture",
        "spdx": "MIT",
        "license_state": "allow",
        "stars": 10,
        "default_branch": "main",
        "languages": ["Python"],
        "fetched_at": _TS,
    }


def user_profile(user_id: str = "u1") -> Dict[str, Any]:
    return {
        "user_id": user_id,
        "onboarding": {
            "topics": ["ml"],
            "seed_paper_ids": ["2401.00001", "2401.00002", "2401.00003"],
        },
        "settings": {
            "default_agent": "cursor",
            "exploration_on": True,
            "feed_size": 10,
            "sources_on": ["arxiv"],
        },
    }


def swipe_event(paper_id: str = "2401.00001", user_id: str = "u1") -> Dict[str, Any]:
    return {
        "user_id": user_id,
        "paper_id": paper_id,
        "action": "like",
        "ts": _TS,
        "feed_id": "f1",
        "rank": 1,
        "rec_version": "v1",
    }


def feed(paper_id: str = "2401.00001", user_id: str = "u1") -> Dict[str, Any]:
    return {
        "feed_id": "feed-1",
        "user_id": user_id,
        "rec_version": "v1",
        "seed": 0,
        "items": [{"paper_id": paper_id, "rank": 1, "score": 0.9, "is_explore": False}],
    }


def _handoff_body(paper_id: str = "2401.00001") -> Dict[str, Any]:
    locator = {"page": 1, "anchor": "Abstract"}
    return {
        "paper": {
            "id": paper_id,
            "title": "Fixture Paper",
            "version": 1,
            "url": "https://arxiv.org/abs/2401.00001",
            "pdf_sha256": "a" * 64,
        },
        "claims": [{"text": "claim", "locator": locator}],
        "min_experiment": {"goal": "g", "steps": ["s"], "expected_output": "o"},
        "data": [{"name": "d", "size": "1GB", "license": "MIT", "access": "public"}],
        "compute": {"cpu_or_gpu": "cpu", "vram": None, "est_time": "1h"},
        "eval_targets": [
            {"metric": "acc", "value": "0.9", "locator": locator, "tolerance": 0.01}
        ],
        "provenance": {
            "licenses": [{"spdx": "MIT", "source_url": "https://example.com"}],
            "code_reuse": "ALLOWED_WITH_ATTRIBUTION",
            "clean_room_rules": "none",
        },
        "repro_checklist": [
            {
                "source": "neurips_paper_checklist_2026_page",
                "item": "code",
                "status": "yes",
                "locator": locator,
            }
        ],
        "gaps": [],
    }


def handoff_package(paper_id: str = "2401.00001") -> Dict[str, Any]:
    body = _handoff_body(paper_id)
    digest = hashlib.sha256(canonical_json(body)).hexdigest()
    body["package_sha256"] = digest
    return body


def handoff_outcome(package_sha256: str, user_id: str = "u1") -> Dict[str, Any]:
    return {
        "package_sha256": package_sha256,
        "user_id": user_id,
        "target_agent": "cursor",
        "status": "not_run",
        "eval_match": "unknown",
        "ts": _TS,
    }


def paper_missing_required_field() -> Dict[str, Any]:
    bad = paper()
    del bad["id"]
    return bad
