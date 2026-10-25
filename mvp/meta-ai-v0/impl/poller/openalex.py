"""OpenAlex client plus the request budget and paced fetcher shared by the A2b sources.

OpenAlex keyless use is 10 requests/s (V0 VERIFIED, https://help.openalex.org/api/authentication/).
The keyless daily budget is UNVERIFIED, so A2b runs on an ASSUMPTION: 1 request/s and at most
500 requests per run. Both numbers are written into the run log's ``assumptions[]``.

Works are looked up by their arXiv DOI (10.48550/arXiv.<id>).
"""

from __future__ import annotations

import urllib.error
import urllib.parse
from dataclasses import dataclass
from typing import Callable, List, Mapping, Optional

import json

from impl.poller.enrichment import RequestRefused
from impl.poller.poller import Https
from impl.poller.rate_limits import RateLimiter

OPENALEX_WORKS_URL = "https://api.openalex.org/works/"
OPENALEX_SELECT = "id,authorships,cited_by_count"
OPENALEX_MAX_REQUESTS = 500
OPENALEX_MIN_INTERVAL_S = 1.0

OPENALEX_ASSUMPTIONS = [
    "OpenAlex keyless 10 req/s is VERIFIED (V0) but the keyless daily budget is UNVERIFIED: "
    "ASSUMPTION cap of 1 request per 1 s and at most 500 requests per run",
]

Fetch = Callable[[str, Optional[Mapping[str, str]]], bytes]


def https_fetch(url: str, headers: Optional[Mapping[str, str]] = None) -> bytes:
    """GET through the repo's one https call site (``Https.open``)."""
    return Https.open(url, headers=headers)


class BudgetExhausted(RequestRefused):
    """The per-run request cap is spent; the request was not sent."""


class RequestBudget:
    """Counts requests and refuses number ``cap + 1`` before it is sent."""

    def __init__(self, cap: int) -> None:
        if cap < 0:
            raise ValueError("cap must be >= 0")
        self.cap = cap
        self.used = 0
        self.refused = False

    def acquire(self) -> None:
        if self.used >= self.cap:
            self.refused = True
            raise BudgetExhausted("request cap {} reached".format(self.cap))
        self.used += 1

    @property
    def stopped_by_budget(self) -> bool:
        return self.refused


class BudgetedFetcher:
    """Spend one budget unit, pace, then send: the order is what keeps the cap exact."""

    def __init__(self, fetch: Fetch, budget: RequestBudget,
                 wait: Optional[Callable[[str], None]] = None) -> None:
        self.fetch = fetch
        self.budget = budget
        self.wait = wait

    def __call__(self, url: str, headers: Optional[Mapping[str, str]] = None) -> bytes:
        self.budget.acquire()
        if self.wait is not None:
            self.wait(url)
        return self.fetch(url, headers)


def openalex_fetcher(fetch: Fetch, cap: int = OPENALEX_MAX_REQUESTS,
                     clock: Optional[Callable[[], float]] = None,
                     sleeper: Optional[Callable[[float], None]] = None) -> BudgetedFetcher:
    """A fetcher capped at ``cap`` requests and spaced at 1 request/s."""
    kwargs = {}
    if clock is not None:
        kwargs["clock"] = clock
    if sleeper is not None:
        kwargs["sleeper"] = sleeper
    limiter = RateLimiter(60.0 / OPENALEX_MIN_INTERVAL_S, **kwargs)
    return BudgetedFetcher(fetch, RequestBudget(cap), wait=lambda _url: limiter.wait())


@dataclass(frozen=True)
class OpenAlexWork:
    work_url: str
    authors: List[str]
    cited_by_count: Optional[int]


def _count(value: object) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def parse_work(doc: Mapping[str, object], fallback_url: str) -> OpenAlexWork:
    authors: List[str] = []
    for authorship in doc.get("authorships") or []:
        author = authorship.get("author") if isinstance(authorship, dict) else None
        name = author.get("display_name") if isinstance(author, dict) else None
        if isinstance(name, str) and name.strip():
            authors.append(name.strip())
    work_id = doc.get("id")
    return OpenAlexWork(
        work_url=work_id if isinstance(work_id, str) and work_id else fallback_url,
        authors=authors,
        cited_by_count=_count(doc.get("cited_by_count")),
    )


class OpenAlexClient:
    def __init__(self, fetch: Fetch, mailto: Optional[str] = None) -> None:
        self.fetch = fetch
        self.mailto = mailto

    def url_for(self, arxiv_id: str) -> str:
        doi = "doi:10.48550/arXiv." + urllib.parse.quote(arxiv_id, safe="/")
        url = "{}{}?select={}".format(OPENALEX_WORKS_URL, doi, OPENALEX_SELECT)
        if self.mailto:
            url += "&mailto=" + urllib.parse.quote(self.mailto)
        return url

    def work(self, arxiv_id: str) -> Optional[OpenAlexWork]:
        """The work for an arXiv id, or None when OpenAlex has no record (404)."""
        url = self.url_for(arxiv_id)
        try:
            raw = self.fetch(url, {"Accept": "application/json"})
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise
        doc = json.loads(raw.decode("utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("unexpected OpenAlex response shape")
        return parse_work(doc, fallback_url=url.split("?", 1)[0])


def authors_if_empty(current: List[str], fetched: List[str]) -> List[str]:
    """OpenAlex fills authors only when the paper has none; arXiv authors always win."""
    return list(current) if current else list(fetched)
