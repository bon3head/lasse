"""PLAN v1.2 rate-limit bars and the urlopen/XML hardening, all offline (QA-3b)."""

import json

import pytest

from impl.poller.enrichment import SemanticScholarClient
from impl.poller.poller import ArxivPoller, AtomParseError, Https, parse_atom_feed
from impl.poller.rate_limits import GithubRateLimits

EMPTY_FEED = b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'


class FakeTime:
    def __init__(self):
        self.now = 1000.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(round(seconds, 6))
        self.now += seconds


@pytest.mark.parametrize("requested", [0.0, 1.0, 2.999, 3.0, 4.5, 10.0])
def test_arxiv_delay_is_max_of_requested_and_three_seconds(requested):
    assert ArxivPoller(delay_seconds=requested).delay_seconds == max(requested, 3.0)


@pytest.mark.parametrize("requested,expected_gap", [(0.0, 3.0), (4.5, 4.5)])
def test_arxiv_calls_are_spaced_by_the_effective_delay(requested, expected_gap):
    t = FakeTime()
    call_times = []

    def fetcher(url):
        call_times.append(t.now)
        return EMPTY_FEED

    poller = ArxivPoller(delay_seconds=requested, fetcher=fetcher, clock=t.clock, sleeper=t.sleep)
    poller.fetch_ids(["2312.00752"])
    poller.fetch_ids(["2405.07987"])
    poller.fetch_page(0, 10)
    assert [b - a for a, b in zip(call_times, call_times[1:])] == [expected_gap, expected_gap]


def test_semantic_scholar_batches_never_exceed_500_ids():
    posted = []

    def post(url, payload):
        ids = json.loads(payload)
        posted.append(len(ids))
        return json.dumps([None] * len(ids)).encode()

    SemanticScholarClient(post=post, sleeper=lambda s: None).enrich(["2401.{:05d}".format(i) for i in range(1201)])
    assert posted == [500, 500, 201]


def _waits(limiter, n, t):
    before = len(t.sleeps)
    for _ in range(n):
        limiter.wait()
    return t.sleeps[before:]


def test_github_search_is_30_per_minute_authenticated():
    t = FakeTime()
    limits = GithubRateLimits(authenticated=True, clock=t.clock, sleeper=t.sleep)
    assert _waits(limits.for_path("/search/repositories"), 31, t) == [2.0] * 30
    assert t.now - 1000.0 == pytest.approx(60.0)


def test_github_code_search_is_10_per_minute_and_requires_auth():
    t = FakeTime()
    limits = GithubRateLimits(authenticated=True, clock=t.clock, sleeper=t.sleep)
    assert _waits(limits.for_path("/search/code"), 11, t) == [6.0] * 10
    with pytest.raises(PermissionError):
        GithubRateLimits(authenticated=False).for_path("/search/code")


def test_github_search_and_code_search_have_separate_counters():
    t = FakeTime()
    limits = GithubRateLimits(authenticated=True, clock=t.clock, sleeper=t.sleep)
    search, code = limits.for_path("/search/repositories"), limits.for_path("/search/code")
    assert search is not code
    search.wait()
    code.wait()
    assert t.sleeps == []
    search.wait()
    code.wait()
    assert t.sleeps == [2.0, 4.0]


def test_github_core_unauthenticated_allows_60_per_hour_then_waits_out_the_window():
    t = FakeTime()
    core = GithubRateLimits(authenticated=False, clock=t.clock, sleeper=t.sleep).for_path("/repos/a/b")
    assert _waits(core, 60, t) == []
    assert _waits(core, 1, t) == [3600.0]


@pytest.mark.parametrize("url", ["http://export.arxiv.org/api/query", "file:///etc/passwd", "ftp://example.org/x"])
def test_urlopen_refuses_non_https_schemes(url, monkeypatch):
    opened = []
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: opened.append(a))
    with pytest.raises(ValueError):
        Https.open(url)
    assert opened == []


def test_atom_parser_rejects_entity_expansion():
    bomb = (b'<?xml version="1.0"?><!DOCTYPE feed [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;">]>'
            b'<feed xmlns="http://www.w3.org/2005/Atom"><title>&b;</title></feed>')
    with pytest.raises(AtomParseError):
        parse_atom_feed(bomb)
    assert parse_atom_feed(EMPTY_FEED) == []
