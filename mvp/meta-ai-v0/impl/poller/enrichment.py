"""Semantic Scholar batch enrichment client for the Paper Swipe Aggregator.

Takes arXiv IDs from the poller and enriches them with citation counts,
influential citations, and external IDs (DOI/code links) via the Semantic
Scholar Academic Graph API batch endpoint.

Official docs (see also spec section 7, MP-Q5):
- Semantic Scholar Academic Graph API: https://api.semanticscholar.org/api-docs/
- Batch requests accept up to 500 paper IDs per call (spec section 2.3).

Spec MP-B2: enrichment must cover >= 95% of ingested IDs. Use
``coverage_report`` to verify.

Clean-room implementation: written from the public API documentation above.
"""

import json
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

try:
    from .poller import Https
except ImportError:  # the poller tests import this file as a top-level module
    from poller import Https

# Batch paper endpoint. Docs: https://api.semanticscholar.org/api-docs/
S2_BATCH_URL = "https://api.semanticscholar.org/graph/v1/paper/batch"

# Maximum paper IDs per batch call, per the S2 API docs (spec section 2.3).
BATCH_SIZE = 500

# Fields requested on each paper. ``paperId`` and ``title`` are always
# returned; the rest supply the ranking/code-link signals in spec section 2.4.
# https://api.semanticscholar.org/api-docs/
DEFAULT_FIELDS = (
    "title,citationCount,influentialCitationCount,externalIds,openAccessPdf,url"
)

# Coverage target for MP-B2.
COVERAGE_TARGET = 0.95

MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 2.0


class RequestRefused(Exception):
    """Raised by an injected ``post`` that declines to send (e.g. a run budget is spent).

    The client never retries a refused request: a retry would be refused again.
    """


@dataclass
class Enrichment:
    """Enrichment record for one paper, keyed by arXiv ID."""

    arxiv_id: str
    s2_paper_id: Optional[str] = None
    title: str = ""
    citation_count: int = 0
    influential_citation_count: int = 0
    external_ids: Dict[str, str] = field(default_factory=dict)
    open_access_pdf: str = ""
    s2_url: str = ""


def _default_post(url: str, payload: bytes, timeout: float = 30.0) -> bytes:
    return Https.open(url, data=payload, headers={"Content-Type": "application/json"}, timeout=timeout)


def _chunk(ids: List[str], size: int = BATCH_SIZE) -> List[List[str]]:
    return [ids[i:i + size] for i in range(0, len(ids), size)]


class SemanticScholarClient:
    """Batch enrichment client (up to 500 IDs per call, per S2 docs)."""

    def __init__(
        self,
        fields: str = DEFAULT_FIELDS,
        api_key: Optional[str] = None,
        post: Optional[Callable[[str, bytes], bytes]] = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self.fields = fields
        self.api_key = api_key
        self.post = post or _default_post
        self.sleeper = sleeper

    def _batch_url(self) -> str:
        url = S2_BATCH_URL + "?fields=" + self.fields
        # An API key raises the S2 rate limit; still respected politely.
        # https://api.semanticscholar.org/api-docs/
        if self.api_key:
            url += "&api_key=" + self.api_key
        return url

    def _fetch_batch(self, arxiv_ids: List[str]) -> List[dict]:
        """POST one batch (<=500 IDs); retries on 429/transient errors."""
        payload = json.dumps(
            ["arXiv:" + aid for aid in arxiv_ids]).encode("utf-8")
        url = self._batch_url()
        last_exc: Optional[Exception] = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                raw = self.post(url, payload)
                data = json.loads(raw.decode("utf-8"))
            except RequestRefused:
                raise
            except Exception as exc:
                last_exc = exc
            else:
                if isinstance(data, list):
                    return data
                raise ValueError("unexpected batch response shape")
            if attempt < MAX_RETRIES:
                self.sleeper(RETRY_BACKOFF_SECONDS * attempt)
        raise RuntimeError(
            "S2 batch request failed after {} attempts: {}".format(
                MAX_RETRIES, last_exc))

    @staticmethod
    def _to_enrichment(arxiv_id: str, record: Optional[dict]) -> Optional[Enrichment]:
        if not record:
            return None  # S2 has no record for this ID -> counts as missed
        ext = record.get("externalIds") or {}
        oap = record.get("openAccessPdf") or {}
        return Enrichment(
            arxiv_id=arxiv_id,
            s2_paper_id=record.get("paperId"),
            title=record.get("title") or "",
            citation_count=record.get("citationCount") or 0,
            influential_citation_count=record.get("influentialCitationCount") or 0,
            external_ids={k: str(v) for k, v in ext.items() if v},
            open_access_pdf=oap.get("url") or "",
            s2_url=record.get("url") or "",
        )

    def enrich(self, arxiv_ids: List[str]) -> Dict[str, Enrichment]:
        """Enrich arXiv IDs in chunks of 500; returns {arxiv_id: Enrichment}.

        IDs with no S2 record are simply absent from the result; measure with
        ``coverage_report`` against MP-B2's 95% target.
        """
        # Preserve input order; drop exact duplicates to avoid wasted calls.
        unique_ids = list(dict.fromkeys(arxiv_ids))
        out: Dict[str, Enrichment] = {}
        for chunk in _chunk(unique_ids):
            records = self._fetch_batch(chunk)
            for aid, rec in zip(chunk, records):
                enr = self._to_enrichment(aid, rec)
                if enr is not None:
                    out[aid] = enr
        return out


def coverage_report(enriched: Dict[str, Enrichment],
                    requested: List[str]) -> Tuple[float, List[str]]:
    """Return (coverage_fraction, missing_ids) for the MP-B2 95% gate.

    Coverage = enriched / requested. A report passes MP-B2 when the fraction
    is >= 0.95.
    """
    requested_unique = list(dict.fromkeys(requested))
    if not requested_unique:
        return 1.0, []
    missing = [aid for aid in requested_unique if aid not in enriched]
    coverage = 1.0 - len(missing) / len(requested_unique)
    return coverage, missing


def passes_coverage_gate(enriched: Dict[str, Enrichment],
                         requested: List[str],
                         target: float = COVERAGE_TARGET) -> bool:
    """True when enrichment coverage meets the MP-B2 target (default 95%)."""
    coverage, _ = coverage_report(enriched, requested)
    return coverage >= target
