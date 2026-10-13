import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_blind import check  # noqa: E402

STREAM = {
    "stream_id": "s1",
    "prior_saves": [{"paper_id": "2305.20050", "title": "Let's Verify Step by Step"}],
    "cards": [
        {"paper_id": "2501.12948", "title": "DeepSeek-R1"},
        {"paper_id": "2401.10003", "title": "Synthetic corpus paper 3"},
    ],
}
REGISTRY = {
    "2305.20050": "Let's Verify Step by Step",
    "2501.12948": "DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning",
    "2401.10003": "An unrelated physics paper",
}


def good():
    return [
        {"stream_id": "s1", "paper_id": "2501.12948", "decision": "save", "reason": "RL reasoning like 2305.20050 (2501.12948)."},
        {"stream_id": "s1", "paper_id": "2401.10003", "decision": "skip", "reason": "Filler, nothing like 2305.20050."},
    ]


def test_grounded_judgments_pass():
    assert check([STREAM], good(), REGISTRY) == []


def test_reason_without_arxiv_id_fails():
    js = good()
    js[0]["reason"] = "Looks like a reasoning paper."
    assert any("cites no arXiv ID" in e for e in check([STREAM], js, REGISTRY))


def test_citing_synthetic_card_whose_id_is_another_paper_fails():
    js = good()
    js[1]["reason"] = "Skip 2401.10003."
    assert any("does not match arXiv" in e for e in check([STREAM], js, REGISTRY))


def test_citing_id_outside_stream_fails():
    js = good()
    js[0]["reason"] = "Like 2201.11903."
    assert any("neither a prior save" in e for e in check([STREAM], js, REGISTRY))


def test_reordered_or_missing_cards_fail():
    assert any("order or identity differs" in e for e in check([STREAM], good()[::-1], REGISTRY))
    assert any("expected 2 judgments" in e for e in check([STREAM], good()[:1], REGISTRY))


def test_bad_decision_fails():
    js = good()
    js[0]["decision"] = "like"
    assert any("decision must be" in e for e in check([STREAM], js, REGISTRY))
