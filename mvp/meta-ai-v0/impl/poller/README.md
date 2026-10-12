# Task Sheet A — API Poller: arXiv ingestion + Semantic Scholar enrichment

Clean-room implementation of the Paper Swipe Aggregator ingestion pipeline
(spec sections 2.1, 2.3, 2.4; Task Sheet A in section 6). Written from the
official API documentation linked below; no third-party code copied.

## Official docs

- arXiv API User's Manual — https://info.arxiv.org/help/api/user-manual.html
- Semantic Scholar Academic Graph API — https://api.semanticscholar.org/api-docs/
- GitHub REST search endpoints — https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
- OpenAlex (downstream enrichment, not yet implemented) — https://docs.openalex.org/

## Layout

| File | Purpose |
|---|---|
| `poller.py` | `ArxivPoller`: 3s polite delay, Atom 1.0 parser, category filter, base-ID dedup, retry |
| `enrichment.py` | `SemanticScholarClient`: batch enrichment, 500 IDs/call, 95% coverage gate |
| `rate_limits.py` | `RateLimiter` + GitHub search budgets (30 auth / 10 unauth req/min); code search deliberately excluded in v1 |
| `tests/` | 32 unit/integration tests incl. chaos test with malformed Atom feed |
| `fixtures/sample_atom.xml` | Recorded Atom feed spanning all five categories |

## Quick start

```bash
pip install -r requirements.txt   # stdlib only; nothing to install
python -m unittest discover -s tests -v -t .
```

Ingest 500 papers and enrich them:

```python
from poller import ArxivPoller
from enrichment import SemanticScholarClient, coverage_report, passes_coverage_gate

poller = ArxivPoller()                      # 3s delay, 5 categories, dedup
papers = poller.poll(total=500)             # Task Sheet A acceptance volume

client = SemanticScholarClient()
enriched = client.enrich([p.base_id for p in papers])

cov, missing = coverage_report(enriched, [p.base_id for p in papers])
print(f"coverage: {cov:.1%}")               # MP-B2 gate: >= 95%
assert passes_coverage_gate(enriched, [p.base_id for p in papers])
```

## Design notes

- **Polling cadence**: full re-poll every 6 hours per spec 2.4; pages of 100,
  `sortBy=submittedDate` descending.
- **Dedup key**: base arXiv ID (version stripped), so v1/v2 re-polls and
  version bumps never duplicate cards. The versioned ID is retained on the record.
- **Category filter**: keeps entries touching any of
  `cs.LG, cs.CL, cs.CV, cs.AI, stat.ML` (primary or cross-listed).
- **Failure handling**: Atom parse failures and transient network errors retry
  with linear backoff (3 attempts); persistent failure raises `AtomParseError`
  rather than poisoning the queue.
- **GitHub**: not called by this stage (lazy resolution on card view, spec 2.4);
  `rate_limits.github_search_limiter()` provides the MP-B3 pacing for the
  downstream resolver, and the code-search endpoint is intentionally unoffered.

## Must-pass coverage

| ID | Criterion | Artifact |
|---|---|---|
| MP-B1 | arXiv poller retrieves across cs.LG, cs.CL, cs.CV, cs.AI, stat.ML | `tests/test_poller.py::TestAtomParser::test_breadth_all_five_categories_present` + recorded `fixtures/sample_atom.xml` |
| MP-B2 | Enrichment covers 95% of ingested IDs via S2 batch | `enrichment.coverage_report` / `passes_coverage_gate`; `tests/test_enrichment.py::TestCoverageGate` |
| MP-B3 | GitHub resolution within 30 req/min auth, avoids code search | `rate_limits.github_search_limiter`; `tests/test_rate_limits.py` (code search has no helper by design) |
| MP-Q3 | Poller respects arXiv 3s delay; Atom parse failures retried | `poller.POLITE_DELAY_SECONDS`, `_polite_wait`; `tests/test_poller.py::TestPoliteDelay`, `TestRetry` (chaos) |
| MP-Q5 | Official docs linked in code comments | Docstring headers of `poller.py`, `enrichment.py`, `rate_limits.py` |

## License / clean-room notice

All modules written from the public API docs above. No GPL-licensed code was
referenced or copied; per spec section 5, any future MIT/Apache-2.0 adaptation
must preserve attribution, and GPL-3.0 code is never copied into this codebase.
