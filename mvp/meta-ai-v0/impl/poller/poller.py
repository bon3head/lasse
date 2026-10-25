"""arXiv API poller for the Paper Swipe Aggregator.

Polls arXiv as the canonical paper feed (spec section 2.1), filters to the
five target categories, deduplicates by arXiv ID, and enforces the polite
access delay mandated by the arXiv API documentation.

Official docs (see also spec section 7, MP-Q5):
- arXiv API User's Manual: https://info.arxiv.org/help/api/user-manual.html
- Semantic Scholar Academic Graph API: https://api.semanticscholar.org/api-docs/
- GitHub REST search endpoints: https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10

Clean-room implementation: written from the public API documentation above.
No code copied from any third-party repository.
"""

import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET  # nosec B405 - Element types only; parsing goes through defusedxml
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set

import defusedxml.ElementTree as SafeET
from defusedxml import DefusedXmlException

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# arXiv query endpoint. The API manual documents both http and https; we use
# https. https://info.arxiv.org/help/api/user-manual.html
ARXIV_API_URL = "https://export.arxiv.org/api/query"

# Polite delay between consecutive calls, in seconds. The arXiv API manual
# requests "a 3 second delay between consecutive calls" to avoid overloading
# the service. https://info.arxiv.org/help/api/user-manual.html
# Spec MP-Q3: MISSION-CRITICAL FLOOR - not hackable, never lower.
# https://info.arxiv.org/help/api/user-manual.html
POLITE_DELAY_SECONDS: float = 3.0  # do not reduce

# Target categories for the v1 feed (spec section 2.1 / 2.4).
# MP-B1: the poller must retrieve across all five without error.
TARGET_CATEGORIES = ("cs.LG", "cs.CL", "cs.CV", "cs.AI", "stat.ML")

# Page size for arXiv queries. The manual caps a single call's slices at 2000
# results (30,000 total in slices); we use small pages of 100 per the spec.
PAGE_SIZE = 100

# Retry policy for transient failures and malformed Atom feeds (MP-Q3).
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 2.0

# Atom 1.0 and arXiv extension namespaces, per the API manual's response format.
ATOM_NS = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"

# Matches the numeric arXiv ID inside an <id> URL such as
# http://arxiv.org/abs/2401.12345v2
_ARXIV_ID_RE = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?$")


class AtomParseError(Exception):
    """Raised when an arXiv Atom feed cannot be parsed."""


@dataclass
class Paper:
    """A single deduplicated paper record from the arXiv feed."""

    arxiv_id: str                      # versioned ID, e.g. "2401.12345v2"
    title: str
    authors: List[str] = field(default_factory=list)
    summary: str = ""
    published: str = ""
    updated: str = ""
    categories: List[str] = field(default_factory=list)
    primary_category: str = ""
    pdf_url: str = ""
    doi: str = ""

    @property
    def base_id(self) -> str:
        """Canonical dedup key: arXiv ID without the version suffix."""
        m = _ARXIV_ID_RE.search(self.arxiv_id)
        return m.group(1) if m else self.arxiv_id


def build_search_query(categories: List[str] = list(TARGET_CATEGORIES)) -> str:
    """Build an arXiv ``search_query`` filtering to the given categories.

    Uses the ``cat:`` prefix documented in the arXiv API manual:
    https://info.arxiv.org/help/api/user-manual.html
    """
    return " OR ".join("cat:{}".format(c) for c in categories)


def arxiv_id_from_entry_url(url: str) -> str:
    """Extract the versioned arXiv ID from an Atom entry <id> URL."""
    url = url.rstrip("/")
    m = _ARXIV_ID_RE.search(url)
    if not m:
        raise AtomParseError("cannot extract arXiv ID from entry id: {!r}".format(url))
    return m.group(1) + (m.group(2) or "")


def parse_atom_feed(feed_bytes: bytes) -> List[Paper]:
    """Parse an arXiv Atom 1.0 response into Paper records.

    Raises AtomParseError on malformed XML or missing required fields, so the
    caller can retry (MP-Q3 chaos test: malformed feed -> retry, not crash).
    """
    try:
        root = SafeET.fromstring(feed_bytes)
    except (ET.ParseError, DefusedXmlException) as exc:
        raise AtomParseError("feed is not well-formed or unsafe XML: {}".format(exc))

    if root.tag != ATOM_NS + "feed":
        raise AtomParseError(
            "expected Atom <feed> root, got {!r}".format(root.tag))

    papers: List[Paper] = []
    for entry in root.findall(ATOM_NS + "entry"):
        id_el = entry.find(ATOM_NS + "id")
        title_el = entry.find(ATOM_NS + "title")
        if id_el is None or not (id_el.text or "").strip():
            raise AtomParseError("entry missing required <id>")
        if title_el is None or not (title_el.text or "").strip():
            raise AtomParseError("entry missing required <title>")

        arxiv_id = arxiv_id_from_entry_url(id_el.text.strip())
        title = " ".join(title_el.text.split())
        summary_el = entry.find(ATOM_NS + "summary")
        summary = " ".join((summary_el.text or "").split()) if summary_el is not None else ""
        authors = [
            (a.find(ATOM_NS + "name").text or "").strip()
            for a in entry.findall(ATOM_NS + "author")
            if a.find(ATOM_NS + "name") is not None and a.find(ATOM_NS + "name").text
        ]
        published = _text(entry, ATOM_NS + "published")
        updated = _text(entry, ATOM_NS + "updated")
        categories = [c.get("term", "") for c in entry.findall(ATOM_NS + "category")
                      if c.get("term")]
        primary = entry.find(ARXIV_NS + "primary_category")
        primary_category = primary.get("term", "") if primary is not None else ""
        pdf_url = ""
        for link in entry.findall(ATOM_NS + "link"):
            if link.get("title") == "pdf" or link.get("type") == "application/pdf":
                pdf_url = link.get("href", "")
                break
        doi = _text(entry, ARXIV_NS + "doi")

        papers.append(Paper(
            arxiv_id=arxiv_id, title=title, authors=authors, summary=summary,
            published=published, updated=updated, categories=categories,
            primary_category=primary_category, pdf_url=pdf_url, doi=doi,
        ))
    return papers


def _text(entry: ET.Element, tag: str) -> str:
    el = entry.find(tag)
    return (el.text or "").strip() if el is not None else ""


def filter_categories(papers: List[Paper],
                      allowed: Set[str] = set(TARGET_CATEGORIES)) -> List[Paper]:
    """Keep only papers touching at least one target category (MP-B1)."""
    return [p for p in papers
            if set(p.categories) & allowed or p.primary_category in allowed]


class Deduplicator:
    """Deduplicates papers by canonical (version-stripped) arXiv ID.

    arXiv IDs are versioned (2401.12345v1, v2, ...); the base ID is the
    canonical dedup key so re-polls and version bumps do not duplicate cards.
    """

    def __init__(self) -> None:
        self._seen: Set[str] = set()

    def add(self, paper: Paper) -> bool:
        """Register a paper. Returns True if it is new, False if duplicate."""
        key = paper.base_id
        if key in self._seen:
            return False
        self._seen.add(key)
        return True

    def filter_new(self, papers: List[Paper]) -> List[Paper]:
        return [p for p in papers if self.add(p)]

    def __len__(self) -> int:
        return len(self._seen)


class Https:
    """The one urlopen call site for every live source (arXiv, Semantic Scholar, HF Papers, GitHub)."""

    @staticmethod
    def open(url: str, data: Optional[bytes] = None,
             headers: Optional[Mapping[str, str]] = None, timeout: float = 30.0) -> bytes:
        """GET (POST when ``data`` is given) and return the body. Non-https URLs are refused."""
        if urllib.parse.urlsplit(url).scheme != "https":
            raise ValueError("refusing non-https URL: {!r}".format(url))
        req = urllib.request.Request(
            url, data=data, headers={"User-Agent": "paper-swipe-poller/0.1", **(headers or {})},
            method="POST" if data is not None else "GET",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310 - https asserted above
            return resp.read()


def _default_fetcher(url: str, timeout: float = 30.0) -> bytes:
    return Https.open(url, timeout=timeout)


class ArxivPoller:
    """Polls the arXiv API with polite delay, parsing, filtering and dedup.

    - 3-second delay between calls (MP-Q3, arXiv API manual politeness rule)
    - Atom parse failures trigger retry with backoff instead of crashing
    - Category filter + base-ID dedup applied per page
    """

    def __init__(
        self,
        delay_seconds: float = POLITE_DELAY_SECONDS,
        page_size: int = PAGE_SIZE,
        categories: List[str] = list(TARGET_CATEGORIES),
        fetcher: Optional[Callable[[str], bytes]] = None,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
        budget: Optional[Any] = None,
    ) -> None:
        # MISSION-CRITICAL: not hackable - enforce arXiv politeness floor.
        # Even if caller passes 0, we clamp to POLITE_DELAY_SECONDS.
        # https://info.arxiv.org/help/api/user-manual.html
        self.delay_seconds = max(float(delay_seconds), POLITE_DELAY_SECONDS)
        self.page_size = page_size
        self.categories = categories
        self.fetcher = fetcher or _default_fetcher
        self.clock = clock
        self.sleeper = sleeper
        self.dedup = Deduplicator()
        # Optional request budget (rate_limits.RequestBudget): ``budget.acquire()`` runs before every
        # fetcher call, retries included, and raises when the cap would be exceeded.
        self.budget = budget
        self._last_call_at: Optional[float] = None

    # -- politeness ------------------------------------------------------
    def _polite_wait(self) -> None:
        """Sleep until POLITE_DELAY_SECONDS have elapsed since the last call."""
        if self._last_call_at is None:
            return
        wait = self.delay_seconds - (self.clock() - self._last_call_at)
        if wait > 0:
            self.sleeper(wait)

    # -- single page -----------------------------------------------------
    def _request_url(self, start: int, max_results: int) -> str:
        params = {
            "search_query": build_search_query(self.categories),
            # sortBy/sortOrder per the API manual; newest first.
            # https://info.arxiv.org/help/api/user-manual.html
            "start": start,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
        return ARXIV_API_URL + "?" + urllib.parse.urlencode(params)

    def fetch_entries(self, start: int, max_results: Optional[int] = None) -> List[Paper]:
        """Fetch one page with delay + retry; returns every parsed entry (no category filter, no dedup)."""
        return self._fetch(self._request_url(start, max_results or self.page_size))

    def fetch_page(self, start: int,
                   max_results: Optional[int] = None) -> List[Paper]:
        """Fetch one page with delay + retry; returns filtered, deduped papers."""
        return self.dedup.filter_new(filter_categories(self.fetch_entries(start, max_results)))

    def fetch_ids(self, arxiv_ids: Sequence[str]) -> List[Paper]:
        """Fetch specific papers by ``id_list`` (no category filter), deduped, same delay + retry."""
        if not arxiv_ids:
            return []
        url = ARXIV_API_URL + "?" + urllib.parse.urlencode(
            {"id_list": ",".join(arxiv_ids), "max_results": len(arxiv_ids)})
        return self.dedup.filter_new(self._fetch(url))

    def _fetch(self, url: str) -> List[Paper]:
        last_exc: Optional[Exception] = None
        for attempt in range(1, MAX_RETRIES + 1):
            if self.budget is not None:
                self.budget.acquire()
            self._polite_wait()
            try:
                # Stamp the send time before the call so a failed attempt still spaces the retry.
                self._last_call_at = self.clock()
                raw = self.fetcher(url)
                self._last_call_at = self.clock()
                papers = parse_atom_feed(raw)
            except AtomParseError as exc:
                last_exc = exc
            except Exception as exc:  # network errors etc. also retry
                last_exc = exc
            else:
                return papers
            if attempt < MAX_RETRIES:
                self.sleeper(RETRY_BACKOFF_SECONDS * attempt)
        raise AtomParseError(
            "failed to fetch/parse page after {} attempts: {}".format(
                MAX_RETRIES, last_exc))

    # -- full poll --------------------------------------------------------
    def poll(self, total: int = 500) -> List[Paper]:
        """Poll up to ``total`` new papers across all target categories.

        Task Sheet A acceptance: 500 papers ingested without rate-limit error
        (the 3s polite delay keeps us clear of arXiv throttling).
        """
        collected: List[Paper] = []
        start = 0
        while len(collected) < total:
            page = self.fetch_page(start, min(self.page_size, total - len(collected)))
            if not page:
                break  # feed exhausted (or page fully duplicate/filtered)
            collected.extend(page)
            start += self.page_size
        return collected[:total]
