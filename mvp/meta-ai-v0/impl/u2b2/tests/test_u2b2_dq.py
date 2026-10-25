"""Locked d_q and degeneracy checks (PLAN v1.22b, U2B2_DQ_SPEC).

Degenerate means no positives on either side after exclusion: visible == 0 OR
hold-out == 0. A unit with visible positives and zero hold-out positives is
degenerate. Share above 40% stops the run and emits no sigma_d.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from impl.u2b2.harness import (
    PERSONAS_PATH,
    PERSONAS_SHA256,
    QA_REPLAY_SEEDS,
    SNAPSHOT_PATH,
    SNAPSHOT_SHA256,
    degeneracy_dry_run,
    degeneracy_share_stops,
    is_degenerate,
    run_simulation,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_locked_fixtures_unchanged() -> None:
    assert _sha256(SNAPSHOT_PATH) == SNAPSHOT_SHA256
    assert _sha256(PERSONAS_PATH) == PERSONAS_SHA256


def test_either_side_toy() -> None:
    """visible=2, hold-out=0 is degenerate. Both-empty is degenerate. Both sides positive is not."""
    assert is_degenerate(2, 0) is True
    assert is_degenerate(0, 2) is True
    assert is_degenerate(0, 0) is True
    assert is_degenerate(2, 1) is False


def test_share_gate_toy() -> None:
    """4/10 passes. 5/10 and 6/10 stop, so no sigma_d is emitted for those shares."""
    assert degeneracy_share_stops(10, 4) is False
    assert degeneracy_share_stops(10, 5) is True
    assert degeneracy_share_stops(10, 6) is True


def test_dry_run_counts_either_rule_and_does_not_score() -> None:
    report = degeneracy_dry_run(QA_REPLAY_SEEDS)
    assert report["n_units"] == 7 * 3 * len(QA_REPLAY_SEEDS)
    assert report["n_degenerate"] * 100 <= report["n_units"] * 40
    assert report["stops"] is False
    assert "sigma_d" not in report
    assert report["units"]
    assert "ndcg_visible" not in report["units"][0]
    assert "d_q" not in report["units"][0]
    one_sided = 0
    for unit in report["units"]:
        visible = unit["visible_positives_after_exclusion"]
        holdout = unit["holdout_positives_after_exclusion"]
        assert unit["papers_in_both_splits"] == 0
        assert unit["degenerate"] is (visible == 0 or holdout == 0)
        if (visible == 0) ^ (holdout == 0):
            one_sided += 1
    # The both-empty rule misses a one-sided unit. This fixture has some.
    assert one_sided > 0


def test_stop_emits_no_sigma_d(monkeypatch: pytest.MonkeyPatch) -> None:
    import impl.u2b2.harness as harness

    monkeypatch.setattr(harness, "degeneracy_share_stops", lambda _n, _d: True)
    calls = {"n": 0}
    real = harness.ndcg_at_k

    def _wrapped(*args, **kwargs):
        calls["n"] += 1
        return real(*args, **kwargs)

    monkeypatch.setattr(harness, "ndcg_at_k", _wrapped)
    summary = run_simulation(QA_REPLAY_SEEDS[0])
    block = summary["aggregate"]["ndcg_at_8"]
    assert "sigma_d" not in block
    assert block["metric_valid"] is False
    assert calls["n"] == 0


def test_dq_is_visible_minus_holdout_on_kept_units() -> None:
    summary = run_simulation(QA_REPLAY_SEEDS[0])
    block = summary["aggregate"]["ndcg_at_8"]
    assert block["query_seeds_per_persona"] >= 3
    assert block["n_degenerate"] * 100 <= block["n_units"] * 40
    assert "sigma_d" in block
    assert isinstance(block["sigma_d"], float)
    assert "sigma_d_by_seed" in block
    kept = 0
    for unit in block["query_units"]:
        visible = unit["visible_positives_after_exclusion"]
        holdout = unit["holdout_positives_after_exclusion"]
        assert unit["degenerate"] is (visible == 0 or holdout == 0)
        if unit["degenerate"]:
            assert unit["d_q"] is None
            continue
        assert unit["ndcg_visible"] is not None
        assert unit["ndcg_holdout"] is not None
        assert unit["d_q"] == pytest.approx(unit["ndcg_visible"] - unit["ndcg_holdout"])
        kept += 1
    assert kept >= 2
