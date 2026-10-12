import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validate_citations import persona_seeds, snapshot_titles, validate  # noqa: E402

SEEDS = persona_seeds()
CARDS = snapshot_titles()
REGISTRY = {
    "2305.20050": "Let's Verify Step by Step",
    "2501.12948": "DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning",
    "2401.10003": "An unrelated physics paper",
    "2205.14135": "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness",
}
SLATES = [{"persona": "P1", "round": 1, "cards": ["2501.12948", "2401.10003"]}]


def judgment(paper_id, cites, persona="P1", decision="save", reason="matches seed"):
    return {"persona": persona, "round": 1, "paper_id": paper_id, "decision": decision, "reason": reason, "cites": cites}


def good():
    return [judgment("2501.12948", ["2501.12948", "2305.20050"]), judgment("2401.10003", ["2305.20050"], decision="skip")]


def test_builder_copy_parses_five_personas_with_six_seeds():
    assert sorted(SEEDS) == ["P1", "P2", "P3", "P4", "P5"]
    assert all(len(s) == 6 for s in SEEDS.values())


def test_grounded_judgments_pass():
    assert validate(SLATES, good(), SEEDS, CARDS, REGISTRY) == []


def test_missing_citation_fails():
    js = good()
    js[0]["cites"] = []
    assert any("no arXiv citation" in e for e in validate(SLATES, js, SEEDS, CARDS, REGISTRY))


def test_synthetic_card_whose_id_belongs_to_another_paper_fails():
    js = good()
    js[1]["cites"] = ["2401.10003"]
    assert any("does not match arXiv" in e for e in validate(SLATES, js, SEEDS, CARDS, REGISTRY))


def test_id_absent_from_arxiv_fails():
    js = good()
    js[0]["cites"] = ["2201.11903"]
    assert any("no arXiv record" in e for e in validate(SLATES, js, SEEDS, CARDS, REGISTRY))


def test_another_personas_seed_fails():
    js = good()
    js[0]["cites"] = ["2205.14135"]
    assert any("neither a seed of P1" in e for e in validate(SLATES, js, SEEDS, CARDS, REGISTRY))


def test_malformed_id_fails():
    js = good()
    js[0]["cites"] = ["2513.00001"]
    assert any("not an arXiv ID" in e for e in validate(SLATES, js, SEEDS, CARDS, REGISTRY))


def test_judging_an_unshown_card_or_skipping_a_shown_one_fails():
    js = [good()[0], judgment("2412.19437", ["2305.20050"])]
    errors = validate(SLATES, js, SEEDS, CARDS, REGISTRY)
    assert any("never shown" in e for e in errors)
    assert any("2401.10003 shown to P1 r1 has no judgment" in e for e in errors)


def test_bad_decision_and_empty_reason_fail():
    js = good()
    js[0]["decision"] = "like"
    js[1]["reason"] = " "
    errors = validate(SLATES, js, SEEDS, CARDS, REGISTRY)
    assert any("decision must be" in e for e in errors)
    assert any("empty reason" in e for e in errors)
