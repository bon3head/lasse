"""A2a behavior tests: v2 ingest from arXiv and HF Papers into the A1 Store. No network."""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, List

import pytest

_CODE_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_CODE_ROOT))

from impl.backend.store import Store  # noqa: E402
from impl.poller import hf_papers, ingest_v2  # noqa: E402
from impl.poller.poller import ArxivPoller, AtomParseError  # noqa: E402
from impl.poller.rate_limits import BudgetExhausted, RequestBudget  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SAMPLE_ATOM = (FIXTURES / "sample_atom.xml").read_bytes()
HF_FIXTURE = (FIXTURES / "hf_daily_papers.json").read_bytes()
EMPTY_FEED = b'<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'
LOG_KEYS = {"run_id", "source", "started_at", "finished_at", "requests", "request_cap", "min_interval_s",
            "stopped_by_budget", "papers_new", "papers_dup", "assumptions"}


class FakeClock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


class Recorder:
    """Fetcher wrapper that records the fake-clock time of every call it receives."""

    def __init__(self, clock: FakeClock, respond: Callable[[str, int], bytes]) -> None:
        self.clock = clock
        self.respond = respond
        self.urls: List[str] = []
        self.times: List[float] = []

    def __call__(self, url: str) -> bytes:
        self.urls.append(url)
        self.times.append(self.clock())
        return self.respond(url, len(self.urls))

    @property
    def calls(self) -> int:
        return len(self.urls)

    def gaps(self) -> List[float]:
        return [b - a for a, b in zip(self.times, self.times[1:])]


WALL = lambda: dt.datetime(2026, 10, 25, 12, 0, 0, tzinfo=dt.timezone.utc)  # noqa: E731


def atom(*entries: tuple) -> bytes:
    """entries: (id_with_version, title, summary, category)."""
    body = "".join(
        '<entry><id>http://arxiv.org/abs/{0}</id><title>{1}</title><author><name>A. Author</name></author>'
        '<summary>{2}</summary><published>2024-02-01T00:00:00Z</published><updated>2024-02-01T00:00:00Z</updated>'
        '<category term="{3}"/><arxiv:primary_category term="{3}"/></entry>'.format(*entry)
        for entry in entries)
    return ('<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" '
            'xmlns:arxiv="http://arxiv.org/schemas/atom">{}</feed>'.format(body)).encode()


def paged_atom(url: str, call_no: int) -> bytes:
    """A never-ending feed: every call returns two fresh papers."""
    base = call_no * 10
    return atom(("2402.{:05d}v1".format(base), "Paper {}".format(base), "abs", "cs.LG"),
                ("2402.{:05d}v1".format(base + 1), "Paper {}".format(base + 1), "abs", "cs.AI"))


def hf_json(*ids: str) -> bytes:
    return json.dumps([{"paper": {"id": i, "title": "HF " + i, "summary": "s", "authors": [{"name": "H. Author"}],
                                  "publishedAt": "2024-02-01T00:00:00.000Z"}} for i in ids]).encode()


@pytest.fixture()
def store() -> Store:
    return Store(":memory:")


@pytest.fixture()
def log_path(tmp_path: Path) -> Path:
    return tmp_path / "ingest_runs.jsonl"


def run(store: Store, log_path: Path, arxiv_pages=None, hf_pages=None, arxiv_cap=5, hf_cap=5, clock=None):
    clock = clock or FakeClock()
    arxiv_pages = list(arxiv_pages if arxiv_pages is not None else [SAMPLE_ATOM])
    hf_pages = list(hf_pages if hf_pages is not None else [HF_FIXTURE])

    def pick(pages):
        return lambda url, n: pages[n - 1] if n <= len(pages) else (EMPTY_FEED if pages is arxiv_pages else b"[]")

    arxiv = Recorder(clock, pick(arxiv_pages))
    hf = Recorder(clock, pick(hf_pages))
    lines = ingest_v2.run_ingest(store, arxiv_cap, hf_cap, arxiv_fetcher=arxiv, hf_fetcher=hf, clock=clock,
                                 sleeper=clock.sleep, wall=WALL, log_path=log_path, run_id="run-test")
    return lines, arxiv, hf


def papers(store: Store) -> dict:
    return {p["id"]: p for p in store.list("paper")}


def test_fixture_feeds_ingest_and_validate(store, log_path):
    (arxiv_line, hf_line), _, _ = run(store, log_path)
    stored = papers(store)
    assert sorted(stored) == ["2401.00001", "2401.00002", "2401.00003", "2401.00004", "2401.00005", "2401.00077"]
    for doc in stored.values():
        store.put("paper", doc)  # re-validates against the paper schema
    assert arxiv_line["papers_new"] == 5 and arxiv_line["papers_dup"] == 1
    assert hf_line["papers_new"] == 1 and hf_line["papers_dup"] == 3
    assert "2401.00099" not in stored  # quant-ph is outside the target categories


def test_integrity_ingest_sha256_recomputes(store, log_path):
    run(store, log_path)
    for doc in papers(store).values():
        assert doc["ingest_sha256"] == ingest_v2.compute_ingest_sha256(doc)
        stripped = {k: v for k, v in doc.items() if k not in ("ingest_sha256", "embedding_ref")}
        expected = __import__("hashlib").sha256(
            json.dumps(stripped, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        assert doc["ingest_sha256"] == expected


def test_dedup_same_paper_twice_stores_one_record(store, log_path):
    feed = atom(("2402.00001v1", "Same", "abs", "cs.LG"), ("2402.00001v1", "Same", "abs", "cs.LG"))
    (arxiv_line, _), _, _ = run(store, log_path, arxiv_pages=[feed], hf_pages=[b"[]"])
    assert len(store.list("paper")) == 1
    assert (arxiv_line["papers_new"], arxiv_line["papers_dup"]) == (1, 1)


def test_dedup_across_runs(store, log_path):
    feed = atom(("2402.00001v1", "Same", "abs", "cs.LG"))
    run(store, log_path, arxiv_pages=[feed], hf_pages=[b"[]"])
    (arxiv_line, _), _, _ = run(store, log_path, arxiv_pages=[feed], hf_pages=[b"[]"])
    assert len(store.list("paper")) == 1
    assert (arxiv_line["papers_new"], arxiv_line["papers_dup"]) == (0, 1)


def test_higher_version_replaces_stored_record(store, log_path):
    run(store, log_path, arxiv_pages=[atom(("2402.00001v1", "Old title", "old abs", "cs.LG"))], hf_pages=[b"[]"])
    (arxiv_line, _), _, _ = run(
        store, log_path, arxiv_pages=[atom(("2402.00001v2", "New title", "new abs", "cs.LG"))], hf_pages=[b"[]"])
    (doc,) = store.list("paper")
    assert (doc["version"], doc["title"], doc["abstract"]) == (2, "New title", "new abs")
    assert doc["ingest_sha256"] == ingest_v2.compute_ingest_sha256(doc)
    assert arxiv_line["papers_new"] == 1


def test_lower_version_never_replaces(store, log_path):
    feed = atom(("2402.00001v2", "Newest", "abs", "cs.LG"), ("2402.00001v1", "Older", "abs", "cs.LG"))
    run(store, log_path, arxiv_pages=[feed], hf_pages=[b"[]"])
    (doc,) = store.list("paper")
    assert (doc["version"], doc["title"]) == (2, "Newest")


def test_version_replace_keeps_hf_fields_and_same_abstract_embedding(store, log_path):
    run(store, log_path, arxiv_pages=[atom(("2401.00001v1", "T", "abs", "cs.LG"))], hf_pages=[HF_FIXTURE])
    stored = store.get("paper", "2401.00001")
    stored["embedding_ref"] = "a" * 64
    store.put("paper", stored)
    run(store, log_path, arxiv_pages=[atom(("2401.00001v2", "T", "abs", "cs.LG"))], hf_pages=[b"[]"])
    doc = store.get("paper", "2401.00001")
    assert doc["version"] == 2
    assert doc["sources"]["hf"] is not None and doc["repo_ids"] == ["acme/tabnet-plus"]
    assert doc["embedding_ref"] == "a" * 64
    run(store, log_path, arxiv_pages=[atom(("2401.00001v3", "T", "different abstract", "cs.LG"))], hf_pages=[b"[]"])
    assert store.get("paper", "2401.00001")["embedding_ref"] is None


def test_hf_merge_arxiv_wins_and_hf_adds_sources_and_repos(store, log_path):
    run(store, log_path)
    doc = store.get("paper", "2401.00001")
    assert doc["title"] == "Deep Learning for Tabular Data"
    assert doc["authors"] == ["Alice Smith", "Bob Jones"]
    assert doc["abstract"] == "We study deep learning on tabular data."
    assert doc["sources"]["arxiv"]["url"] == "https://arxiv.org/abs/2401.00001v2"
    assert doc["sources"]["hf"]["url"] == "https://huggingface.co/papers/2401.00001"
    assert doc["sources"]["hf"]["fetched_at"] == "2026-10-25T12:00:00Z"
    assert doc["repo_ids"] == ["acme/tabnet-plus"]
    assert doc["listed_at"] == "2024-01-01T00:00:00Z"
    assert store.get("paper", "2401.00002")["repo_ids"] == ["acme/nmt-attention"]


def test_hf_only_paper_is_overridden_by_later_arxiv_ingest(store, log_path):
    run(store, log_path, arxiv_pages=[EMPTY_FEED], hf_pages=[HF_FIXTURE])
    provisional = store.get("paper", "2401.00001")
    assert provisional["sources"]["arxiv"] is None and provisional["version"] == 1
    assert "HF listing" in provisional["title"]
    run(store, log_path, arxiv_pages=[SAMPLE_ATOM], hf_pages=[b"[]"])
    doc = store.get("paper", "2401.00001")
    assert doc["title"] == "Deep Learning for Tabular Data" and doc["version"] == 2
    assert doc["sources"]["hf"] is not None and doc["repo_ids"] == ["acme/tabnet-plus"]


def test_arxiv_same_version_still_overrides_an_hf_only_record(store, log_path):
    run(store, log_path, arxiv_pages=[EMPTY_FEED], hf_pages=[HF_FIXTURE])
    assert store.get("paper", "2401.00002")["sources"]["arxiv"] is None
    run(store, log_path, arxiv_pages=[atom(("2401.00002v1", "arXiv title", "arXiv abstract", "cs.CL"))],
        hf_pages=[b"[]"])
    doc = store.get("paper", "2401.00002")
    assert (doc["version"], doc["title"], doc["abstract"]) == (1, "arXiv title", "arXiv abstract")
    assert doc["sources"]["arxiv"] is not None and doc["sources"]["hf"] is not None


@pytest.mark.parametrize("cap", [1, 3])
def test_budget_stops_at_cap_arxiv(store, log_path, cap):
    clock = FakeClock()
    arxiv = Recorder(clock, paged_atom)
    line = ingest_v2.run_arxiv(store, "r", cap, log_path, arxiv, clock, clock.sleep, WALL)
    assert arxiv.calls == cap
    assert line["requests"] == cap and line["request_cap"] == cap and line["stopped_by_budget"] is True
    assert len(store.list("paper")) == 2 * cap


def test_budget_stops_at_cap_hf(store, log_path):
    clock = FakeClock()
    hf = Recorder(clock, lambda url, n: hf_json("2402.{:05d}".format(n)))
    line = ingest_v2.run_hf(store, "r", 3, log_path, hf, clock, clock.sleep, WALL)
    assert hf.calls == 3 and line["stopped_by_budget"] is True and line["papers_new"] == 3


def test_hf_cap_is_clamped_to_100_requests(store, log_path):
    clock = FakeClock()
    hf = Recorder(clock, lambda url, n: hf_json("2402.{:05d}".format(n)))
    line = ingest_v2.run_hf(store, "r", 500, log_path, hf, clock, clock.sleep, WALL)
    assert hf.calls == 100 and line["request_cap"] == 100 and line["stopped_by_budget"] is True


def test_feed_ending_before_cap_is_not_stopped_by_budget(store, log_path):
    (arxiv_line, hf_line), arxiv, _ = run(store, log_path, hf_pages=[b"[]"], arxiv_cap=5, hf_cap=1)
    assert arxiv.calls == 2  # sample page, then the empty page
    assert arxiv_line["stopped_by_budget"] is False
    assert hf_line["stopped_by_budget"] is True


def test_budget_refuses_cap_plus_one_before_sending():
    sent = []
    clock = FakeClock()
    budget = RequestBudget(2, 3.0, clock=clock, sleeper=clock.sleep)
    for _ in range(2):
        budget.acquire()
        sent.append(clock())
    with pytest.raises(BudgetExhausted):
        budget.acquire()
    assert len(sent) == 2 and budget.requests == 2 and budget.stopped_by_budget is True


def test_budget_zero_cap_sends_nothing(store, log_path):
    clock = FakeClock()
    arxiv = Recorder(clock, paged_atom)
    line = ingest_v2.run_arxiv(store, "r", 0, log_path, arxiv, clock, clock.sleep, WALL)
    assert arxiv.calls == 0 and line["requests"] == 0 and line["stopped_by_budget"] is True


def test_retries_count_against_the_budget(store, log_path):
    clock = FakeClock()
    arxiv = Recorder(clock, lambda url, n: b"<feed>broken")
    line = ingest_v2.run_arxiv(store, "r", 2, log_path, arxiv, clock, clock.sleep, WALL)
    assert arxiv.calls == 2 and line["requests"] == 2
    assert line["stopped_by_budget"] is True


def test_arxiv_spacing_is_at_least_3s_on_fake_clock(store, log_path):
    clock = FakeClock()
    arxiv = Recorder(clock, paged_atom)
    ingest_v2.run_arxiv(store, "r", 6, log_path, arxiv, clock, clock.sleep, WALL)
    assert arxiv.calls == 6
    assert all(gap >= 3.0 for gap in arxiv.gaps()), arxiv.gaps()


def test_arxiv_spacing_holds_across_retries_after_failures(log_path):
    clock = FakeClock()
    responses = [b"<feed>broken", b"<feed>broken", paged_atom("", 3)]
    arxiv = Recorder(clock, lambda url, n: responses[n - 1])
    poller = ArxivPoller(fetcher=arxiv, clock=clock, sleeper=clock.sleep)
    assert len(poller.fetch_entries(0, 100)) == 2
    assert arxiv.calls == 3
    assert all(gap >= 3.0 for gap in arxiv.gaps()), arxiv.gaps()


def test_arxiv_spacing_holds_when_the_fetcher_raises(log_path):
    clock = FakeClock()

    def respond(url: str, n: int) -> bytes:
        if n <= 2:
            raise OSError("connection reset")
        return paged_atom(url, n)

    arxiv = Recorder(clock, respond)
    poller = ArxivPoller(fetcher=arxiv, clock=clock, sleeper=clock.sleep)
    assert len(poller.fetch_entries(0, 100)) == 2
    assert arxiv.calls == 3
    assert all(gap >= 3.0 for gap in arxiv.gaps()), arxiv.gaps()


def test_arxiv_spacing_holds_when_budget_is_absent_and_requests_are_slow():
    clock = FakeClock()

    def slow(url: str, n: int) -> bytes:
        clock.t += 1.5
        return paged_atom(url, n)

    arxiv = Recorder(clock, slow)
    poller = ArxivPoller(fetcher=arxiv, clock=clock, sleeper=clock.sleep)
    for start in (0, 100, 200):
        poller.fetch_entries(start, 100)
    assert all(gap >= 3.0 for gap in arxiv.gaps()), arxiv.gaps()


def test_hf_spacing_is_at_least_3s_on_fake_clock(store, log_path):
    clock = FakeClock()
    hf = Recorder(clock, lambda url, n: hf_json("2402.{:05d}".format(n)))
    ingest_v2.run_hf(store, "r", 4, log_path, hf, clock, clock.sleep, WALL)
    assert hf.calls == 4 and all(gap >= 3.0 for gap in hf.gaps()), hf.gaps()


def test_hf_pages_back_one_day_per_request(store, log_path):
    clock = FakeClock()
    hf = Recorder(clock, lambda url, n: b"[]")
    ingest_v2.run_hf(store, "r", 3, log_path, hf, clock, clock.sleep, WALL)
    assert "date=" not in hf.urls[0]
    assert "date=2026-10-24" in hf.urls[1] and "date=2026-10-23" in hf.urls[2]
    assert all(url.startswith(hf_papers.HF_DAILY_PAPERS_URL + "?limit=") for url in hf.urls)


def test_run_log_lines_have_the_right_counts_and_shape(store, log_path):
    (arxiv_line, hf_line), arxiv, hf = run(store, log_path, hf_pages=[HF_FIXTURE], arxiv_cap=5, hf_cap=1)
    lines = [json.loads(raw) for raw in log_path.read_text(encoding="utf-8").splitlines()]
    assert [line["source"] for line in lines] == ["arxiv", "hf"]
    for line in lines:
        assert set(line) == LOG_KEYS
        assert line["run_id"] == "run-test"
        assert line["started_at"] == line["finished_at"] == "2026-10-25T12:00:00Z"
        assert line["min_interval_s"] == 3.0
        assert isinstance(line["assumptions"], list) and line["assumptions"]
    a, h = lines
    assert (a["requests"], a["request_cap"], a["papers_new"], a["papers_dup"]) == (2, 5, 5, 1)
    assert (h["requests"], h["request_cap"], h["papers_new"], h["papers_dup"]) == (1, 1, 1, 3)
    assert a == arxiv_line and h == hf_line
    assert any("UNVERIFIED" in text and "1 request per 3 s" in text and "100 requests" in text
               for text in h["assumptions"])


def test_run_log_appends_and_failures_are_logged(store, log_path):
    run(store, log_path)
    clock = FakeClock()
    line = ingest_v2.run_arxiv(store, "r2", 3, log_path, Recorder(clock, lambda u, n: b"<feed>broken"),
                               clock, clock.sleep, WALL)
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert "AtomParseError" in line["error"] and line["papers_new"] == 0


def test_run_log_default_location_is_lasse_home(monkeypatch, tmp_path):
    monkeypatch.setenv("LASSE_HOME", str(tmp_path / "home"))
    assert ingest_v2.lasse_home() / ingest_v2.RUN_LOG_NAME == tmp_path / "home" / "ingest_runs.jsonl"
    monkeypatch.delenv("LASSE_HOME")
    assert ingest_v2.lasse_home() == Path.home() / ".lasse"


def test_normalize_github_repo():
    n = hf_papers.normalize_github_repo
    assert n("https://github.com/acme/tabnet-plus") == "acme/tabnet-plus"
    assert n("https://github.com/acme/tabnet-plus.git") == "acme/tabnet-plus"
    assert n("https://github.com/acme/tabnet-plus/tree/main") == "acme/tabnet-plus"
    assert n("github.com/acme/x") == "acme/x"
    assert n("acme/x") == "acme/x"
    assert n("acme/x.git") == "acme/x"
    assert n("") is None and n(None) is None
    assert n("https://example.com/acme/x") is None
    assert n("github.com/acme") is None


def test_parse_daily_papers_skips_non_arxiv_entries_and_rejects_non_lists():
    items = hf_papers.parse_daily_papers(HF_FIXTURE)
    assert [i.arxiv_id for i in items] == ["2401.00001", "2401.00002", "2401.00077", "2401.00001"]
    with pytest.raises(ValueError):
        hf_papers.parse_daily_papers(b'{"not": "a list"}')
    with pytest.raises(ValueError):
        hf_papers.parse_daily_papers(b"nope")


def test_cli_exits_2_with_message_unless_flag_on(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "LASSE_FLAGS"}
    env["LASSE_HOME"] = str(tmp_path)
    cmd = [sys.executable, "-m", "impl.poller.ingest_v2", "--db", str(tmp_path / "x.db"),
           "--arxiv-max-requests", "0", "--hf-max-requests", "0"]
    off = subprocess.run(cmd, cwd=_CODE_ROOT, env=env, capture_output=True, text=True)
    assert off.returncode == 2 and "ingest_v2" in off.stderr
    assert not (tmp_path / "x.db").exists() and not (tmp_path / "ingest_runs.jsonl").exists()
    other = subprocess.run(cmd, cwd=_CODE_ROOT, env={**env, "LASSE_FLAGS": "ui_v2"}, capture_output=True, text=True)
    assert other.returncode == 2
    on = subprocess.run(cmd, cwd=_CODE_ROOT, env={**env, "LASSE_FLAGS": "ingest_v2"}, capture_output=True, text=True)
    assert on.returncode == 0, on.stderr
    assert len((tmp_path / "ingest_runs.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_existing_names_in_rate_limits_and_poller_still_exist():
    import impl.poller.rate_limits as rl
    import impl.poller.poller as pl
    for name in ("RateLimiter", "WindowLimiter", "GithubRateLimits", "github_search_limiter", "ARXIV_DELAY_SECONDS",
                 "GITHUB_AUTH_SEARCH_PER_MINUTE", "S2_BATCH_SIZE"):
        assert hasattr(rl, name)
    for name in ("ArxivPoller", "parse_atom_feed", "Deduplicator", "AtomParseError", "Https", "POLITE_DELAY_SECONDS"):
        assert hasattr(pl, name)
    assert AtomParseError is pl.AtomParseError
