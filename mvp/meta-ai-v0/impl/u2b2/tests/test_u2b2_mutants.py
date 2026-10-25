"""Mutant killers for the two probes that survived the previous U2b.2 run.

T8: d_q hardcoded to 0.
T9: the profile is trained on every event, including the hold-out split.
"""

from __future__ import annotations

import pytest

from impl.u2b2.harness import (
    QA_REPLAY_SEEDS,
    _attach_ndcg,
    _load_papers,
    _personas_from_catalog,
    _prepare_unit,
    _query_seed,
    run_simulation,
)


def test_t8_dq_is_not_fixed_at_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    import impl.u2b2.harness as harness

    calls = {"n": 0}

    def _fake(_ranked_ids, _relevant_ids, k=8):
        calls["n"] += 1
        return 0.91 if calls["n"] == 1 else 0.17

    monkeypatch.setattr(harness, "ndcg_at_k", _fake)
    personas = {spec.persona_id: spec for spec in _personas_from_catalog()}
    spec = personas["adv_single_topic"]
    snapshot, vectorizer = _load_papers()
    query_seed = _query_seed(QA_REPLAY_SEEDS[0], spec.persona_id, 0)
    prepared = _prepare_unit(spec, query_seed, 0, snapshot.papers, vectorizer, snapshot.now, 15)
    assert prepared["degenerate"] is False
    scored = _attach_ndcg(prepared, spec, snapshot.papers, vectorizer, snapshot.now)
    assert scored["ndcg_visible"] == pytest.approx(0.91)
    assert scored["ndcg_holdout"] == pytest.approx(0.17)
    assert scored["d_q"] == pytest.approx(0.74)
    assert scored["d_q"] != 0


def test_t9_training_uses_visible_events_only() -> None:
    summary = run_simulation(QA_REPLAY_SEEDS[0])
    checked = 0
    for unit in summary["aggregate"]["ndcg_at_8"]["query_units"]:
        if unit["degenerate"]:
            continue
        trained = set(unit["trained_ids"])
        visible = set(unit["visible_ids"])
        holdout = set(unit["holdout_ids"])
        assert holdout
        assert trained == visible
        assert trained.isdisjoint(holdout)
        checked += 1
    assert checked >= 1
