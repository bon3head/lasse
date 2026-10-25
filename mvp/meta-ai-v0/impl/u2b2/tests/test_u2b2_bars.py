"""U2b.2 must-pass acceptance tests (PLAN v1.19 L31, QA-2b2 L136).

Bars:
- Seeded synthetic + adversarial personas (all-skip, all-save, cold start,
  single topic, timing extremes).
- Log coverage, diversity, feed-collapse speed, NDCG stability.
- Every run reproduces from its seed; summary carries sha256.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import pytest

from impl.u2b2.harness import QA_REPLAY_SEEDS, run_simulation

PLAN_SHA256 = "e2ad59cf21d978ed94e33a8d09f3942f123ad0e3c51a359051b6f2a4dc4ea0b0"

REQUIRED_PERSONA_KINDS = frozenset(
    {
        "synthetic",
        "all_skip",
        "all_save",
        "cold_start",
        "single_topic",
        "timing_extreme",
    }
)

METRIC_KEYS = frozenset(
    {
        "coverage",
        "diversity",
        "collapse_round",
        "ndcg_at_8",
    }
)


def _summary_digest(summary: dict[str, Any]) -> str:
    """Canonical sha256 of a summary (excludes the self-hash field)."""
    body = {k: v for k, v in summary.items() if k != "summary_sha256"}
    payload = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def _assert_summary_shape(summary: dict[str, Any]) -> None:
    assert summary.get("schema") == "u2b2/summary/1"
    assert summary.get("plan_sha256") == PLAN_SHA256
    assert isinstance(summary.get("run_seed"), int)
    assert isinstance(summary.get("personas"), list) and summary["personas"]
    kinds = {p["kind"] for p in summary["personas"]}
    assert REQUIRED_PERSONA_KINDS <= kinds
    agg = summary.get("aggregate")
    assert isinstance(agg, dict)
    assert METRIC_KEYS <= frozenset(agg.keys())
    ndcg = agg["ndcg_at_8"]
    assert isinstance(ndcg, dict)
    assert "mean" in ndcg and "std" in ndcg and "sigma_d" in ndcg
    assert isinstance(summary.get("summary_sha256"), str)
    assert len(summary["summary_sha256"]) == 64
    assert summary["summary_sha256"] == _summary_digest(summary)


@pytest.mark.parametrize("run_seed", QA_REPLAY_SEEDS)
def test_qa_2b2_seed_replay_matches_twice(run_seed: int) -> None:
    """QA-2b2: three seeded runs each reproduce on replay."""
    first = run_simulation(run_seed=run_seed, persona_kinds=REQUIRED_PERSONA_KINDS)
    second = run_simulation(run_seed=run_seed, persona_kinds=REQUIRED_PERSONA_KINDS)
    _assert_summary_shape(first)
    _assert_summary_shape(second)
    assert first["summary_sha256"] == second["summary_sha256"]


def test_full_sweep_all_personas_reproducible() -> None:
    """Full sweep: default catalog reproduces from its master seed."""
    master_seed = 20261012
    a = run_simulation(run_seed=master_seed)
    b = run_simulation(run_seed=master_seed)
    _assert_summary_shape(a)
    assert a["summary_sha256"] == b["summary_sha256"]
    assert len(a["personas"]) >= len(REQUIRED_PERSONA_KINDS)


def test_summary_metrics_are_numeric() -> None:
    summary = run_simulation(run_seed=QA_REPLAY_SEEDS[0])
    _assert_summary_shape(summary)
    agg = summary["aggregate"]
    assert 0.0 <= agg["coverage"] <= 1.0
    assert 0.0 <= agg["diversity"] <= 1.0
    assert agg["collapse_round"] is None or isinstance(agg["collapse_round"], int)
    assert agg["ndcg_at_8"]["std"] >= 0.0
