"""D1 behavior tests for impl.handoff.package (fixtures under tests/fixtures/d1)."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from impl.handoff import package as P

FIX = Path(__file__).resolve().parent / "fixtures" / "d1"
REPO_ROOT = Path(__file__).resolve().parents[5]
COPIED = "We propose Fixture Net, a small image classifier that is easy to train and evaluate."
SCHEMA_SHA = "751446a4f49f779bbe4ceda66edcfe6f1457e8817d5dba8e5f72e343c3236c7a"


def _load(name):
    return json.loads((FIX / name).read_text())


@pytest.fixture(scope="module")
def paper():
    return _load("paper.json")


@pytest.fixture(scope="module")
def repos():
    return _load("repos.json")


@pytest.fixture(scope="module")
def repo_files():
    return _load("repo_files.json")


@pytest.fixture(scope="module")
def pdf():
    return (FIX / "fixture_paper.pdf").read_bytes()


@pytest.fixture(scope="module")
def validator():
    return Draft202012Validator(json.loads((P.SCHEMA_PATH).read_text()))


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def _page_texts(pdf_bytes):
    return P.extract_pages(pdf_bytes)


# --- schema copy ---------------------------------------------------------

def test_schema_copy_is_byte_identical_and_pinned():
    local = (Path(P.__file__).parent / "schema.json").read_bytes()
    spec = (REPO_ROOT / "spec" / "schemas" / "handoff_package.schema.json").read_bytes()
    assert hashlib.sha256(local).hexdigest() == SCHEMA_SHA
    assert local == spec


# --- bar 1: schema validity, determinism ----------------------------------

@pytest.mark.parametrize("kind", ["allow", "block", "flag"])
def test_fixture_pdf_and_repo_give_schema_valid_package(kind, paper, repos, repo_files, pdf, validator):
    pkg = P.build_package(paper, [repos[kind]], pdf, repo_files)
    assert list(validator.iter_errors(pkg)) == []
    assert pkg["paper"]["pdf_sha256"] == hashlib.sha256(pdf).hexdigest()


def test_same_inputs_same_package_sha256(paper, repos, repo_files, pdf):
    a = P.build_package(paper, [repos["allow"], repos["flag"]], pdf, repo_files)
    b = P.build_package(copy.deepcopy(paper), [repos["flag"], repos["allow"]], pdf, copy.deepcopy(repo_files))
    assert a["package_sha256"] == b["package_sha256"]
    assert P.canonical_json(a) == P.canonical_json(b)
    body = {k: v for k, v in a.items() if k != "package_sha256"}
    assert hashlib.sha256(P.canonical_json(body)).hexdigest() == a["package_sha256"]


def test_package_sha256_changes_when_pdf_changes(paper, repos, repo_files, pdf):
    a = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    b = P.build_package(paper, [repos["flag"]], pdf, repo_files)
    assert a["package_sha256"] != b["package_sha256"]


def test_canonical_json_matches_store_definition():
    from impl.backend.store import canonical_json

    obj = {"b": "é", "a": [1, {"z": 1, "y": None}]}
    assert P.canonical_json(obj) == canonical_json(obj)
    assert P.canonical_json(obj) == b'{"a":[1,{"y":null,"z":1}],"b":"\xc3\xa9"}'


# --- norm -----------------------------------------------------------------

def test_norm_cases():
    assert P.norm("76.10") == P.norm("76.1")
    assert P.norm("76.1 %") == P.norm("76.1")
    assert P.norm("76.4") != P.norm("76.1")
    assert P.norm("76.1%") == "76.1"
    assert P.norm("76.0") == "76"
    assert P.norm("100") == "100"
    assert P.norm(" 7 6 . 1 0 ") == "76.1"
    assert P.norm("0.50") == "0.5"


# --- eval targets ---------------------------------------------------------

def test_target_whose_value_is_not_on_its_page_is_dropped(pdf):
    texts = _page_texts(pdf)
    loc2 = {"page": 2, "anchor": "Table 2"}
    cands = [
        {"metric": "top-1 accuracy", "value": "76.1", "locator": loc2, "tolerance": "UNSPECIFIED"},
        {"metric": "top-1 accuracy", "value": "76.4", "locator": loc2, "tolerance": "UNSPECIFIED"},
        {"metric": "top-1 accuracy", "value": "76.1", "locator": {"page": 3, "anchor": "Section 5"}, "tolerance": "UNSPECIFIED"},
        {"metric": "top-1 accuracy", "value": "76.1", "locator": {"page": 9, "anchor": "Table 2"}, "tolerance": "UNSPECIFIED"},
    ]
    kept = P.filter_targets(cands, texts)
    assert [(t["value"], t["locator"]["page"]) for t in kept] == [("76.1", 2)]
    assert "76.4" in texts[2] and "76.4" not in texts[1]


def test_value_must_match_a_whole_number_token():
    assert P.value_on_page("76.1", "got 76.1 here")
    assert P.value_on_page("76.1%", "got 76.1% here")
    assert not P.value_on_page("76.1", "got 176.1 here")
    assert not P.value_on_page("76.1", "got 76.15 here")
    assert not P.value_on_page("76.1", "got 76.1.2 here")
    assert P.value_on_page("76.1", "ends 76.1.")


def test_every_emitted_target_is_on_its_page_and_transcribes_exactly(paper, repos, repo_files, pdf):
    texts = _page_texts(pdf)
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    assert pkg["eval_targets"], "fixture must yield at least 1 target"
    for t in pkg["eval_targets"]:
        page = texts[t["locator"]["page"] - 1]
        assert t["value"] in page
        printed = re.search(r"(?<![\w.])" + re.escape(t["value"]) + r"(?![\w])", page).group(0)
        assert P.norm(t["value"]) == P.norm(printed)
        assert t["tolerance"] == "UNSPECIFIED"


def test_table_2_top1_76_1_is_extracted_not_76_4(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    t2 = [t for t in pkg["eval_targets"] if t["locator"]["anchor"] == "Table 2" and t["locator"]["page"] == 2]
    values = {P.norm(t["value"]) for t in t2}
    assert "76.1" in values
    assert "76.4" not in {P.norm(t["value"]) for t in pkg["eval_targets"]}


def test_deltas_and_years_are_not_targets(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    values = {P.norm(t["value"]) for t in pkg["eval_targets"]}
    assert "2.3" not in values
    assert "2020" not in values


# --- claims ---------------------------------------------------------------

def test_every_claim_has_a_locator_within_the_page_count(paper, repos, repo_files, pdf):
    n_pages = len(_page_texts(pdf))
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    assert pkg["claims"]
    for c in pkg["claims"]:
        assert isinstance(c["locator"]["page"], int) and 1 <= c["locator"]["page"] <= n_pages
        assert c["locator"]["anchor"]
        assert c["text"]
    assert "Abstract" in {c["locator"]["anchor"] for c in pkg["claims"]}


# --- code reuse -----------------------------------------------------------

def _no_copied_window(pkg, repo_files, window=40):
    corpus = []
    for files in repo_files.values():
        for text in files.values():
            corpus.append(text)
            corpus.append(re.sub(r"\s+", " ", text))
    body = {k: v for k, v in pkg.items() if k != "paper"}
    for s in _strings(body):
        for v in {s, re.sub(r"\s+", " ", s)}:
            for i in range(0, max(0, len(v) - window + 1)):
                if any(v[i:i + window] in t for t in corpus):
                    return False
    return True


def test_block_repo_gives_no_code_reuse_without_copied_text(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["block"]], pdf, repo_files)
    assert pkg["provenance"]["code_reuse"] == "NO_CODE_REUSE"
    assert _no_copied_window(pkg, repo_files)
    assert not any("```" in s for s in _strings(pkg))
    assert COPIED not in {c["text"] for c in pkg["claims"]}


def test_unknown_license_plus_copied_code_is_removed(paper, repos, repo_files, pdf):
    with_copy = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    assert COPIED in {c["text"] for c in with_copy["claims"]}
    blocked = P.build_package(paper, [repos["block"]], pdf, repo_files)
    assert COPIED not in {c["text"] for c in blocked["claims"]}
    assert any("dropped" in g for g in blocked["gaps"])


def test_flag_repo_gives_dependency_or_clean_room_without_copy_or_fences(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["flag"]], pdf, repo_files)
    assert pkg["provenance"]["code_reuse"] == "DEPENDENCY_OR_CLEAN_ROOM"
    assert _no_copied_window(pkg, repo_files)
    assert not any("```" in s for s in _strings(pkg))
    assert "org/flag-repo" in pkg["provenance"]["clean_room_rules"]
    assert pkg["provenance"]["licenses"] == [{"spdx": "GPL-3.0", "source_url": "https://github.com/org/flag-repo"}]


def test_allow_only_gives_allowed_with_attribution(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    assert pkg["provenance"]["code_reuse"] == "ALLOWED_WITH_ATTRIBUTION"


def test_precedence_block_over_flag_over_allow(paper, repos, repo_files, pdf):
    assert P.decide_code_reuse([repos["allow"], repos["flag"]]) == "DEPENDENCY_OR_CLEAN_ROOM"
    assert P.decide_code_reuse([repos["allow"], repos["flag"], repos["block"]]) == "NO_CODE_REUSE"
    assert P.decide_code_reuse([repos["allow"], repos["block"]]) == "NO_CODE_REUSE"


def test_no_repo_gives_no_code_reuse(paper, pdf, validator):
    pkg = P.build_package(paper, [], pdf, {})
    assert pkg["provenance"]["code_reuse"] == "NO_CODE_REUSE"
    assert pkg["provenance"]["licenses"] == []
    assert list(validator.iter_errors(pkg)) == []
    assert any("no repo linked" in g for g in pkg["gaps"])


@pytest.mark.parametrize("spdx", [None, "", "NOASSERTION", "OTHER"])
def test_missing_or_unknown_license_gives_no_code_reuse_even_if_state_says_allow(spdx, paper, repos, repo_files, pdf):
    lying = dict(repos["allow"], spdx=spdx, license_state="allow")
    pkg = P.build_package(paper, [lying], pdf, repo_files)
    assert pkg["provenance"]["code_reuse"] == "NO_CODE_REUSE"


def test_stored_state_stricter_than_spdx_wins(paper, repos, repo_files, pdf):
    stricter = dict(repos["allow"], license_state="flag")
    assert P.decide_code_reuse([stricter]) == "DEPENDENCY_OR_CLEAN_ROOM"
    assert P.decide_code_reuse([dict(repos["allow"], license_state="bogus")]) == "NO_CODE_REUSE"


def test_copy_window_is_exactly_40_chars():
    text = "x" * 100
    assert P.copies_repo_text("x" * 40, [text])
    assert not P.copies_repo_text("x" * 39, [text])
    assert not P.copies_repo_text("y" * 40, [text])
    assert P.copies_repo_text("a b  c " * 8, ["a b c " * 20])


# --- checklist and gaps ---------------------------------------------------

def test_checklist_yes_always_has_evidence_and_covers_three_sources(paper, repos, repo_files, pdf):
    for kind in ("allow", "block", "flag"):
        pkg = P.build_package(paper, [repos[kind]], pdf, repo_files)
        by_source = {}
        for item in pkg["repro_checklist"]:
            by_source.setdefault(item["source"], []).append(item)
            assert item["status"] in ("yes", "unknown")
            if item["status"] == "yes":
                assert item["locator"] is not None or "(evidence: " in item["item"]
                if item["locator"] is not None:
                    assert 1 <= item["locator"]["page"] <= 3
        assert len(by_source[P.NEURIPS_SOURCE]) == 16
        assert len(by_source[P.PINEAU_SOURCE]) == 5
        assert len(by_source[P.PWC_SOURCE]) == 5
        assert all(i["item"].startswith(P.NEURIPS_CITE) for i in by_source[P.NEURIPS_SOURCE])


def test_pwc_items_need_repo_file_evidence(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    pwc = {i["item"].split(": ", 1)[1].split(" (evidence")[0]: i for i in pkg["repro_checklist"] if i["source"] == P.PWC_SOURCE}
    assert pwc["Training code"]["status"] == "yes" and "org/allow-repo:train.py" in pwc["Training code"]["item"]
    assert pwc["Evaluation code"]["status"] == "yes" and "eval.py" in pwc["Evaluation code"]["item"]
    bare = P.build_package(paper, [repos["allow"]], pdf, {"org/allow-repo": {}})
    assert all(i["status"] == "unknown" for i in bare["repro_checklist"] if i["source"] == P.PWC_SOURCE)


def test_every_unspecified_field_has_a_gap(paper, repos, repo_files, pdf):
    pkg = P.build_package(paper, [repos["allow"]], pdf, repo_files)
    gaps = "\n".join(pkg["gaps"])
    for i, _ in enumerate(pkg["eval_targets"]):
        assert "eval_targets[{}].tolerance UNSPECIFIED".format(i) in gaps
    assert "compute.vram UNSPECIFIED" in gaps and pkg["compute"]["vram"] is None
    assert "compute.est_time UNSPECIFIED" in gaps and pkg["compute"]["est_time"] == "UNSPECIFIED"
    for d in pkg["data"]:
        assert "data[{}].size UNSPECIFIED".format(d["name"]) in gaps
        assert "data[{}].access UNSPECIFIED".format(d["name"]) in gaps
    assert len(pkg["gaps"]) == len(set(pkg["gaps"]))


def test_pdf_without_targets_gets_unspecified_goal_and_gap(paper, repos, repo_files, validator):
    words_only = (FIX / "words_only.pdf").read_bytes()
    pkg = P.build_package(paper, [repos["allow"]], words_only, repo_files)
    assert pkg["eval_targets"] == []
    assert pkg["min_experiment"]["goal"] == "UNSPECIFIED"
    assert any(g.startswith("eval_targets: none found") for g in pkg["gaps"])
    assert list(validator.iter_errors(pkg)) == []


# --- fetch_pdf ------------------------------------------------------------

def test_fetch_pdf_url_and_three_second_pacing(paper):
    now = [100.0]
    sleeps = []
    urls = []

    def sleeper(s):
        sleeps.append(s)
        now[0] += s

    pacer = P._Pacer(3.0, lambda: now[0], sleeper)

    def get(url):
        urls.append(url)
        return b"%PDF"

    P.fetch_pdf(paper, get, pacer)
    now[0] += 1.0
    P.fetch_pdf(paper, get, pacer)
    now[0] += 5.0
    P.fetch_pdf(paper, get, pacer)
    assert urls == ["https://arxiv.org/pdf/2401.00001v1"] * 3
    assert sleeps == [pytest.approx(2.0)]


# --- flag gate and store --------------------------------------------------

def _store_with_paper(tmp_path, paper, repos):
    from impl.backend.store import Store

    store = Store(str(tmp_path / "d1.sqlite"))
    store.put("paper", _hashed_paper(paper))
    for r in repos.values():
        store.put("repo", r)
    return store


def _hashed_paper(paper):
    body = {k: v for k, v in paper.items() if k not in ("ingest_sha256", "embedding_ref")}
    out = dict(paper)
    out["ingest_sha256"] = hashlib.sha256(P.canonical_json(body)).hexdigest()
    return out


def test_generate_package_is_off_by_default(tmp_path, monkeypatch, paper, repos, repo_files, pdf):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    store = _store_with_paper(tmp_path, paper, repos)
    with pytest.raises(P.HandoffDisabled):
        P.generate_package(store, paper["id"], lambda p: pdf, lambda r: repo_files[r["id"]])
    assert store.list("handoff_package") == []


def test_generate_package_stores_valid_package_and_download_hash_body(tmp_path, monkeypatch, paper, repos, repo_files, pdf):
    monkeypatch.setenv("LASSE_FLAGS", "handoff")
    store = _store_with_paper(tmp_path, paper, repos)
    pkg = P.generate_package(store, paper["id"], lambda p: pdf, lambda r: repo_files[r["id"]])
    stored = store.get("handoff_package", pkg["package_sha256"])
    assert stored == pkg
    body = {k: v for k, v in stored.items() if k != "package_sha256"}
    assert hashlib.sha256(P.canonical_json(body)).hexdigest() == stored["package_sha256"]
    assert pkg["provenance"]["code_reuse"] == "NO_CODE_REUSE"
    again = P.generate_package(store, paper["id"], lambda p: pdf, lambda r: repo_files[r["id"]])
    assert again["package_sha256"] == pkg["package_sha256"]
    assert len(store.list("handoff_package")) == 1


def test_unknown_paper_in_store_raises(tmp_path, monkeypatch, paper, repos):
    monkeypatch.setenv("LASSE_FLAGS", "handoff")
    store = _store_with_paper(tmp_path, paper, repos)
    with pytest.raises(KeyError):
        P.generate_package(store, "2401.99999", lambda p: b"", lambda r: {})


# --- generalization checks added after the first real-PDF acceptance run ----

@pytest.mark.parametrize("sentence,expected", [
    ("TabPFN achieves an 82.2% win rate over all evaluated pairs.", [("win rate", "82.2%")]),
    ("The population reached a fitness of 0.9 in fewer than 40 generations.", [("fitness", "0.9")]),
    ("The cost falls to 0.04 bits per symbol by a million digits.", [("bits per symbol", "0.04")]),
    ("We reach an ROC-AUC of 0.91 on the test set.", [("ROC-AUC", "0.91")]),
    ("Accuracy falls from 0.97 to 0.68 as the ratio shrinks.", []),
    ("The aligned student improves accuracy by 2.3% over the baseline.", []),
    ("We evaluate on 38 datasets with 5 repeats in 2026.", []),
])
def test_sentence_target_extraction_cases(sentence, expected):
    got = [(t["metric"], t["value"]) for t in P._sentence_targets(sentence, "Section 4", 1)]
    assert got == expected


def test_uppercase_abstract_heading_splits_front_matter_from_first_claim():
    assert P._heading_anchor("ABSTRACT") == "Abstract"
    assert P._heading_anchor("Abstract") == "Abstract"
    assert P._heading_anchor("INTRODUCTION") == "Introduction"
    pages = P._build_pages(["TITLE LINE\nAuthor Name\nABSTRACT\nWe present a thing that works well in practice here.\n"])
    claims = P.extract_claims(pages)
    assert claims and claims[0]["text"].startswith("We present") and claims[0]["locator"]["anchor"] == "Abstract"


def test_clean_room_rules_do_not_carry_the_paper_title(paper, repos, pdf):
    long_title = "A Very Long Descriptive Paper Title About Tabular In-Context Learning"
    p2 = dict(paper, title=long_title)
    files = {"org/block-repo": {"README.md": "# " + long_title + "\n"}, "org/flag-repo": {"README.md": long_title}}
    for kind in ("block", "flag"):
        pkg = P.build_package(p2, [repos[kind]], pdf, files)
        assert long_title not in pkg["provenance"]["clean_room_rules"]
        assert pkg["paper"]["title"] == long_title


@pytest.mark.parametrize("sentence", [
    "TabPFN has a win rate of 82.2% with significant gains (p<0.0001) overall.",
    "The runs do not differ in fitness (p > 0.38 in all paired comparisons).",
    "The runs do not differ in fitness, p = 0.38 in all paired comparisons.",
])
def test_p_values_are_not_targets(sentence):
    values = [t["value"] for t in P._sentence_targets(sentence, "Section 4", 1)]
    assert "0.0001" not in values and "0.38" not in values


def test_figure_axis_tick_lines_do_not_pair_with_a_metric_label():
    text = "Intro line.\n0.0\n0.2\n0.4\n0.6\n0.8\n1.0\nbits per symbol\nprimes\n"
    pages = P._build_pages([text])
    assert P.extract_eval_targets(pages, [text]) == []
