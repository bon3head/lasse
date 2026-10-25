"""A2b behavior tests: repo links, license state, budgets, OpenAlex/S2 metadata. No network."""

import json
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from impl.backend.store import Store, canonical_json
from impl.license_gate import CODE_ACTIONS, allowed_code_actions, resolve_license
from impl.poller import links
from impl.poller.enrichment import RequestRefused, SemanticScholarClient
from impl.poller.links import FlagOff, build_repo, extract_github_candidates, ingest_sha256, run_a2b
from impl.poller.openalex import BudgetedFetcher, OpenAlexClient, RequestBudget, openalex_fetcher

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SCHEMAS = Path(__file__).resolve().parents[5] / "spec" / "schemas"
FIXED_NOW = datetime(2026, 10, 25, 12, 0, 0, tzinfo=timezone.utc)
A2A_LOG_KEYS = {
    "run_id", "source", "started_at", "finished_at", "requests", "request_cap", "min_interval_s",
    "stopped_by_budget", "papers_new", "papers_dup", "assumptions",
}


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def validator(kind):
    return Draft202012Validator(json.loads((SCHEMAS / (kind + ".schema.json")).read_text(encoding="utf-8")))


def http_error(url, code):
    return urllib.error.HTTPError(url, code, "fixture", {}, None)


class FakeClock:
    def __init__(self):
        self.t = 1000.0
        self.sleeps = []

    def time(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


class Net:
    """Fake fetchers over the a2b_* fixtures; every call is recorded."""

    def __init__(self, clock=None):
        self.repos = {k.lower(): v for k, v in load("a2b_github_repos.json")["repos"].items()}
        self.works = load("a2b_openalex.json")["works"]
        self.hf_docs = load("a2b_hf.json")["papers"]
        self.s2 = load("a2b_s2.json")["papers"]
        self.clock = clock
        self.calls = {"github": [], "openalex": [], "hf": [], "s2": []}
        self.times = {"github": [], "openalex": [], "hf": [], "s2": []}
        self.github_status = None
        self.s2_failures = 0

    def _note(self, source, url):
        self.calls[source].append(url)
        if self.clock:
            self.times[source].append(self.clock.t)

    def github(self, url, headers=None):
        self._note("github", url)
        if self.github_status:
            raise http_error(url, self.github_status)
        path = url.split("api.github.com/repos/", 1)[1].lower()
        if path not in self.repos:
            raise http_error(url, 404)
        return json.dumps(self.repos[path]).encode()

    def openalex(self, url, headers=None):
        self._note("openalex", url)
        aid = url.split("arXiv.", 1)[1].split("?", 1)[0]
        if aid not in self.works:
            raise http_error(url, 404)
        return json.dumps(self.works[aid]).encode()

    def hf(self, url, headers=None):
        self._note("hf", url)
        aid = url.rsplit("/", 1)[1]
        if aid not in self.hf_docs:
            raise http_error(url, 404)
        return json.dumps(self.hf_docs[aid]).encode()

    def s2_post(self, url, payload):
        self._note("s2", url)
        if self.s2_failures > 0:
            self.s2_failures -= 1
            raise IOError("transient")
        ids = [i.replace("arXiv:", "") for i in json.loads(payload.decode())]
        return json.dumps([self.s2.get(i) for i in ids]).encode()


@pytest.fixture(autouse=True)
def flag_on(monkeypatch, tmp_path):
    monkeypatch.setenv("LASSE_FLAGS", "ingest_v2")
    monkeypatch.setenv("LASSE_HOME", str(tmp_path / "home"))


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def net(clock):
    return Net(clock)


def make_paper(aid, authors=("A. Author",), abstract="", hf=None):
    paper = {
        "id": aid, "version": 1, "title": "Title " + aid, "authors": list(authors), "abstract": abstract,
        "categories": ["cs.LG"], "listed_at": "2026-10-24T00:00:00Z",
        "sources": {"arxiv": {"url": "https://arxiv.org/abs/" + aid, "fetched_at": "2026-10-25T12:00:00Z"},
                    "hf": hf, "openalex": None, "s2": None},
        "repo_ids": [], "embedding_ref": None,
    }
    paper["ingest_sha256"] = ingest_sha256(paper)
    return paper


def seeded_store(tmp_path, papers=None):
    store = Store(str(tmp_path / "a2b.db"))
    for paper in papers if papers is not None else load("a2b_papers.json")["papers"]:
        paper = dict(paper)
        paper["ingest_sha256"] = ingest_sha256(paper)
        store.put("paper", paper)
    return store


def run(store, net, clock, **kw):
    kw.setdefault("github_cap", 30)
    return run_a2b(
        store, github_fetch=net.github, openalex_fetch=net.openalex, hf_fetch=net.hf, s2_post=net.s2_post,
        clock=clock.time, sleeper=clock.sleep, now=lambda: FIXED_NOW, **kw)


def stored(store, kind, key):
    doc = store.get(kind, key)
    assert doc is not None, (kind, key)
    return doc


def line(summary, source):
    return next(l for l in summary["run_log"] if l["source"] == source)


# --- candidates -------------------------------------------------------------------------------

def test_extract_candidates_from_abstract_and_comment_text():
    text = (
        "Code at https://github.com/Acme/Lib. Also (github.com/acme/other.git), see "
        "https://www.github.com/acme/lib/tree/main, https://gist.github.com/x/y, "
        "https://github.com/orgs/acme, github.com/sponsors/x and https://notgithub.com/a/b."
    )
    assert extract_github_candidates(text) == ["Acme/Lib", "acme/other"]
    assert extract_github_candidates("") == []
    assert extract_github_candidates(None) == []


def test_normalize_repo_ref_accepts_url_or_owner_name():
    assert links.normalize_repo_ref("https://github.com/openai/following-instructions-human-feedback") == \
        "openai/following-instructions-human-feedback"
    assert links.normalize_repo_ref("acme/lib") == "acme/lib"
    assert links.normalize_repo_ref("") is None
    assert links.normalize_repo_ref(None) is None
    assert links.normalize_repo_ref("https://example.com/a/b") is None


# --- toy: license state -------------------------------------------------------------------------

@pytest.mark.parametrize("repo_key, spdx, state, actions", [
    ("acme/mit-lib", "MIT", "allow", list(CODE_ACTIONS)),
    ("acme/gpl-lib", "GPL-3.0", "flag", []),
    ("acme/no-license", None, "block", []),
    ("acme/noassertion-lib", "NOASSERTION", "block", []),
    ("acme/other-license", "LicenseRef-custom", "block", []),
])
def test_license_state_and_code_actions(repo_key, spdx, state, actions):
    payload = load("a2b_github_repos.json")["repos"][repo_key]
    record, result = build_repo(payload, "2026-10-25T12:00:00Z")
    assert record["spdx"] == spdx
    assert record["license_state"] == state
    assert result.state.value == state
    assert allowed_code_actions(resolve_license(payload)) == actions
    assert allowed_code_actions(result) == actions
    assert list(validator("repo").iter_errors(record)) == []


def test_mit_repo_is_allow_and_null_spdx_repo_is_block_with_no_actions(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    mit = stored(store, "repo", "acme/mit-lib")
    assert (mit["spdx"], mit["license_state"]) == ("MIT", "allow")
    assert allowed_code_actions(resolve_license(net.repos["acme/mit-lib"])) == list(CODE_ACTIONS)
    null = stored(store, "repo", "acme/no-license")
    assert (null["spdx"], null["license_state"]) == (None, "block")
    assert allowed_code_actions(resolve_license(net.repos["acme/no-license"])) == []
    assert stored(store, "repo", "acme/gpl-lib")["license_state"] == "flag"
    assert stored(store, "repo", "acme/noassertion-lib")["license_state"] == "block"
    assert stored(store, "repo", "acme/noassertion-lib")["spdx"] == "NOASSERTION"


# --- linking ------------------------------------------------------------------------------------

def test_fixture_paper_with_known_repo_is_linked_and_valid_repo_stored(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    summary = run(store, net, clock)
    paper = stored(store, "paper", "2501.00001")
    assert paper["repo_ids"] == ["acme/mit-lib"]
    repo = stored(store, "repo", "acme/mit-lib")
    assert repo == {
        "id": "acme/mit-lib", "url": "https://github.com/acme/mit-lib", "spdx": "MIT",
        "license_state": "allow", "stars": 120, "default_branch": "main", "languages": ["Python"],
        "fetched_at": "2026-10-25T12:00:00Z",
    }
    assert list(validator("repo").iter_errors(repo)) == []
    assert summary["invalid"] == []
    assert stored(store, "paper", "2501.00003")["repo_ids"] == ["acme/no-license", "acme/noassertion-lib"]


def test_hf_github_repo_becomes_a_candidate(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    assert stored(store, "paper", "2501.00002")["repo_ids"] == ["acme/gpl-lib"]
    assert any(u.endswith("/api/papers/2501.00002") for u in net.calls["hf"])


def test_hf_is_not_asked_about_papers_that_already_have_hf_data(tmp_path, net, clock):
    hf_source = {"url": "https://huggingface.co/papers/2501.00002", "fetched_at": "2026-10-25T12:00:00Z"}
    paper = make_paper("2501.00002", hf=hf_source)
    paper["repo_ids"] = ["acme/gpl-lib"]
    store = seeded_store(tmp_path, [paper])
    summary = run(store, net, clock)
    assert net.calls["hf"] == []
    assert line(summary, "hf")["requests"] == 0
    assert stored(store, "repo", "acme/gpl-lib")["license_state"] == "flag"


def test_comment_text_supplies_candidates(tmp_path, net, clock):
    store = seeded_store(tmp_path, [make_paper("2501.00001")])
    run(store, net, clock, comments={"2501.00001": "10 pages. Code: https://github.com/acme/mit-lib"})
    assert stored(store, "paper", "2501.00001")["repo_ids"] == ["acme/mit-lib"]


def test_dead_link_is_not_linked_and_not_stored(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    assert stored(store, "paper", "2501.00006")["repo_ids"] == []
    assert store.get("repo", "acme/gone-repo") is None


def test_rename_redirect_stores_the_new_owner_name_and_remembers_it(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    paper = stored(store, "paper", "2501.00004")
    assert paper["repo_ids"] == ["acme/new-name"]
    assert store.get("repo", "acme/old-name") is None
    assert stored(store, "repo", "acme/new-name")["url"] == "https://github.com/acme/new-name"
    assert json.loads(store.get_meta("2501.00004", "repo_alias:acme/old-name")) == {"repo_id": "acme/new-name"}
    net.calls["github"].clear()
    run(store, net, clock)
    assert not any("old-name" in u or "new-name" in u for u in net.calls["github"])
    assert stored(store, "paper", "2501.00004")["repo_ids"] == ["acme/new-name"]


def test_shared_repo_is_fetched_once_and_known_repos_are_not_refetched(tmp_path, net, clock):
    papers = [make_paper("2501.0000" + str(i), abstract="Code: github.com/acme/mit-lib") for i in (1, 3, 5)]
    store = seeded_store(tmp_path, papers)
    run(store, net, clock)
    assert [u for u in net.calls["github"] if "mit-lib" in u] == ["https://api.github.com/repos/acme/mit-lib"]
    assert all(stored(store, "paper", p["id"])["repo_ids"] == ["acme/mit-lib"] for p in papers)
    extra = make_paper("2501.00009", abstract="Code: GITHUB.com/ACME/MIT-LIB")
    store.put("paper", extra)
    net.calls["github"].clear()
    run(store, net, clock)
    assert not any("mit-lib" in u.lower() for u in net.calls["github"])
    assert stored(store, "paper", "2501.00009")["repo_ids"] == ["acme/mit-lib"]


def test_github_rate_limit_response_stops_further_github_calls(tmp_path, net, clock):
    net.github_status = 403
    store = seeded_store(tmp_path)
    summary = run(store, net, clock)
    assert len(net.calls["github"]) == 1
    assert store.list("repo") == []
    assert any("403/429" in n for n in summary["notes"])


# --- budgets ------------------------------------------------------------------------------------

def many_papers(n, abstract_for=lambda i: ""):
    return [make_paper("2502.%05d" % i, abstract=abstract_for(i)) for i in range(1, n + 1)]


@pytest.mark.parametrize("cap", [0, 1, 3])
def test_github_budget_stops_at_the_cap(tmp_path, net, clock, cap):
    for i in range(1, 7):
        net.repos["acme/lib%d" % i] = load("a2b_github_repos.json")["repos"]["acme/mit-lib"] | {
            "full_name": "acme/lib%d" % i, "html_url": "https://github.com/acme/lib%d" % i}
    store = seeded_store(tmp_path, many_papers(6, lambda i: "Code: github.com/acme/lib%d" % i))
    summary = run(store, net, clock, github_cap=cap, openalex_cap=0, s2_cap=0, hf_cap=0)
    assert len(net.calls["github"]) == cap
    gh = line(summary, "github")
    assert gh["requests"] == cap and gh["request_cap"] == cap and gh["stopped_by_budget"] is True
    assert len(store.list("repo")) == cap


def test_github_budget_not_tripped_when_work_fits(tmp_path, net, clock):
    store = seeded_store(tmp_path, [make_paper("2501.00001", abstract="github.com/acme/mit-lib")])
    summary = run(store, net, clock, github_cap=1)
    assert len(net.calls["github"]) == 1
    assert line(summary, "github")["stopped_by_budget"] is False


def test_github_cap_is_clamped_to_half_the_hourly_quota(tmp_path, net, clock):
    store = seeded_store(tmp_path, [make_paper("2501.00001")])
    summary = run(store, net, clock, github_cap=10_000)
    assert line(summary, "github")["request_cap"] == 30
    summary = run(store, net, clock, github_cap=10_000, token="t")
    assert line(summary, "github")["request_cap"] == 2500


@pytest.mark.parametrize("cap", [0, 2])
def test_openalex_budget_stops_at_the_cap(tmp_path, net, clock, cap):
    store = seeded_store(tmp_path, many_papers(5))
    summary = run(store, net, clock, openalex_cap=cap, hf_cap=0, s2_cap=0)
    assert len(net.calls["openalex"]) == cap
    oa = line(summary, "openalex")
    assert oa["requests"] == cap and oa["request_cap"] == cap and oa["stopped_by_budget"] is True


def test_hf_budget_stops_at_the_cap(tmp_path, net, clock):
    store = seeded_store(tmp_path, many_papers(5))
    summary = run(store, net, clock, hf_cap=2, openalex_cap=0, s2_cap=0)
    assert len(net.calls["hf"]) == 2
    assert line(summary, "hf")["stopped_by_budget"] is True


def test_s2_budget_stops_at_the_cap_and_counts_retries(tmp_path, net, clock):
    store = seeded_store(tmp_path, many_papers(502))
    summary = run(store, net, clock, s2_cap=1, openalex_cap=0, hf_cap=0)
    assert len(net.calls["s2"]) == 1
    assert line(summary, "s2")["stopped_by_budget"] is True

    net2 = Net(clock)
    net2.s2_failures = 5
    small = Store(str(tmp_path / "small.db"))
    small.put("paper", make_paper("2501.00001"))
    summary = run(small, net2, clock, s2_cap=2, openalex_cap=0, hf_cap=0)
    assert len(net2.calls["s2"]) == 2
    assert line(summary, "s2")["requests"] == 2 and line(summary, "s2")["stopped_by_budget"] is True


def test_caps_above_the_spec_ceilings_are_clamped(tmp_path, net, clock, monkeypatch):
    monkeypatch.setattr(links, "BATCH_SIZE", 1)
    store = seeded_store(tmp_path, many_papers(600))
    summary = run(store, net, clock, openalex_cap=10_000, hf_cap=10_000, s2_cap=10_000)
    assert len(net.calls["openalex"]) == links.OPENALEX_MAX_REQUESTS == 500
    assert len(net.calls["hf"]) == links.HF_MAX_REQUESTS == 100
    assert len(net.calls["s2"]) == links.S2_MAX_REQUESTS
    for source, ceiling in (("openalex", 500), ("hf", 100), ("s2", links.S2_MAX_REQUESTS)):
        entry = line(summary, source)
        assert entry["request_cap"] == ceiling and entry["requests"] == ceiling
        assert entry["stopped_by_budget"] is True


def test_request_budget_refuses_cap_plus_one_before_sending():
    sent = []
    budget = RequestBudget(2)
    fetch = BudgetedFetcher(lambda url, headers=None: sent.append(url) or b"{}", budget)
    fetch("u1")
    fetch("u2")
    with pytest.raises(RequestRefused):
        fetch("u3")
    assert sent == ["u1", "u2"] and budget.used == 2 and budget.stopped_by_budget


def test_refused_request_is_not_retried_by_the_s2_client():
    calls = []

    def post(url, payload):
        calls.append(1)
        raise RequestRefused("spent")

    slept = []
    client = SemanticScholarClient(post=post, sleeper=slept.append)
    with pytest.raises(RequestRefused):
        client.enrich(["2501.00001"])
    assert calls == [1] and slept == []


def test_openalex_spacing_is_one_second_and_hf_spacing_is_three_seconds(tmp_path, net, clock):
    store = seeded_store(tmp_path, many_papers(4))
    run(store, net, clock, s2_cap=0)
    for source, floor in (("openalex", 1.0), ("hf", 3.0)):
        times = net.times[source]
        assert len(times) == 4
        assert all(b - a >= floor for a, b in zip(times, times[1:])), (source, times)


def test_openalex_fetcher_helper_spaces_and_caps(clock):
    sent = []
    fetch = openalex_fetcher(lambda url, headers=None: sent.append(clock.t) or b"{}", cap=3,
                             clock=clock.time, sleeper=clock.sleep)
    for _ in range(3):
        fetch("https://api.openalex.org/works/x")
    assert all(b - a >= 1.0 for a, b in zip(sent, sent[1:]))
    with pytest.raises(RequestRefused):
        fetch("https://api.openalex.org/works/x")
    assert len(sent) == 3


# --- OpenAlex and S2 metadata -------------------------------------------------------------------

def test_openalex_fills_empty_authors_only(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    assert stored(store, "paper", "2501.00002")["authors"] == ["Eve Filled", "Fay Filled"]
    assert stored(store, "paper", "2501.00005")["authors"] == ["Existing Author"]
    assert stored(store, "paper", "2501.00001")["authors"] == ["Ada Author"]
    assert stored(store, "paper", "2501.00004")["authors"] == ["Cy Coder"]


def test_openalex_with_no_authorships_leaves_authors_empty(tmp_path, net, clock):
    net.works["2501.00002"] = {"id": "https://openalex.org/W9", "cited_by_count": 4, "authorships": []}
    store = seeded_store(tmp_path, [make_paper("2501.00002", authors=())])
    run(store, net, clock)
    assert stored(store, "paper", "2501.00002")["authors"] == []


def test_sources_and_citation_counts_are_written(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    paper = stored(store, "paper", "2501.00001")
    assert paper["sources"]["openalex"] == {"url": "https://openalex.org/W1001", "fetched_at": "2026-10-25T12:00:00Z"}
    assert paper["sources"]["s2"] == {"url": "https://www.semanticscholar.org/paper/s2-1",
                                      "fetched_at": "2026-10-25T12:00:00Z"}
    assert paper["sources"]["hf"] is None
    assert stored(store, "paper", "2501.00004")["sources"]["openalex"] is None
    assert stored(store, "paper", "2501.00004")["sources"]["s2"] is None


def test_citation_counts_round_trip_as_the_same_int(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    for pid, oa_count, s2_count in (("2501.00001", 12, 21), ("2501.00002", 0, 0)):
        raw = store.get_meta(pid, "openalex.cited_by_count")
        assert isinstance(raw, str)
        value = json.loads(raw)
        assert value == oa_count and type(value) is int
        assert raw == canonical_json(oa_count).decode("utf-8")
        s2_raw = store.get_meta(pid, "s2.citation_count")
        assert isinstance(s2_raw, str) and json.loads(s2_raw) == s2_count and type(json.loads(s2_raw)) is int
    assert store.get_meta("2501.00004", "openalex.cited_by_count") is None


def test_openalex_client_looks_up_the_arxiv_doi_and_maps_404_to_none():
    seen = []

    def fetch(url, headers=None):
        seen.append(url)
        raise http_error(url, 404)

    client = OpenAlexClient(fetch)
    assert client.work("2501.00001") is None
    assert seen[0].startswith("https://api.openalex.org/works/doi:10.48550/arXiv.2501.00001?select=")


# --- integrity, flag, log -----------------------------------------------------------------------

def test_every_stored_record_validates_and_ingest_hash_recomputes(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    summary = run(store, net, clock)
    assert summary["invalid"] == []
    paper_v, repo_v = validator("paper"), validator("repo")
    assert len(store.list("paper")) == 6 and len(store.list("repo")) == 6
    for paper in store.list("paper"):
        assert list(paper_v.iter_errors(paper)) == []
        assert paper["ingest_sha256"] == ingest_sha256(paper)
        assert paper["embedding_ref"] is None
        for rid in paper["repo_ids"]:
            assert store.get("repo", rid) is not None
    for repo in store.list("repo"):
        assert list(repo_v.iter_errors(repo)) == []


def test_second_run_does_not_ask_openalex_or_s2_again(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    run(store, net, clock)
    before = store.list("paper")
    for source in ("openalex", "s2"):
        net.calls[source].clear()
    summary = run(store, net, clock)
    seen_openalex = {u.split("arXiv.", 1)[1].split("?", 1)[0] for u in net.calls["openalex"]}
    assert seen_openalex == {"2501.00004", "2501.00006"}
    assert len(net.calls["s2"]) == 1
    assert store.list("paper") == before
    assert line(summary, "github")["papers_new"] == 0


def test_flag_off_refuses_before_any_request(monkeypatch, tmp_path, net, clock, capsys):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    store = seeded_store(tmp_path)
    with pytest.raises(FlagOff):
        run(store, net, clock)
    assert all(v == [] for v in net.calls.values())
    assert links.main(["--db", str(tmp_path / "a2b.db")]) == 2
    assert "ingest_v2" in capsys.readouterr().err
    assert not (tmp_path / "home").exists()


def test_run_log_lines_use_the_a2a_shape(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    summary = run(store, net, clock, run_id="run-1")
    log_path = tmp_path / "home" / "ingest_runs.jsonl"
    lines = [json.loads(l) for l in log_path.read_text(encoding="utf-8").splitlines()]
    assert [l["source"] for l in lines] == ["hf", "github", "openalex", "s2"]
    for l in lines:
        assert set(l) == A2A_LOG_KEYS
        assert l["run_id"] == "run-1"
        assert l["started_at"] and l["finished_at"]
        assert isinstance(l["assumptions"], list) and l["assumptions"]
    by = {l["source"]: l for l in lines}
    assert by["github"]["requests"] == len(net.calls["github"])
    assert by["openalex"]["requests"] == len(net.calls["openalex"]) and by["openalex"]["request_cap"] == 500
    assert by["openalex"]["min_interval_s"] == 1.0 and by["hf"]["min_interval_s"] == 3.0
    assert by["hf"]["request_cap"] == 100 and by["s2"]["requests"] == 1
    assert any("UNVERIFIED" in a and "ASSUMPTION" in a for a in by["openalex"]["assumptions"])
    assert any("UNVERIFIED" in a and "ASSUMPTION" in a for a in by["hf"]["assumptions"])
    assert by["github"]["min_interval_s"] == 60.0
    assert summary["run_log"] == lines


def test_unknown_paper_ids_are_ignored(tmp_path, net, clock):
    store = seeded_store(tmp_path)
    summary = run(store, net, clock, paper_ids=["2501.00001", "2599.99999"])
    assert summary["papers"] == 1
    assert [p["id"] for p in store.list("paper") if p["repo_ids"]] == ["2501.00001"]
