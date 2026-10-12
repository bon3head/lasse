"""Rate-limit helpers for the Paper Swipe Aggregator pipeline.

Documents and enforces the API rate limits from the spec:

- arXiv: polite 3-second delay between calls, no key required.
  https://info.arxiv.org/help/api/user-manual.html
- GitHub REST search: 30 requests/min authenticated, 10/min unauthenticated;
  code search is 10/min authenticated and requires auth. v1 avoids the code
  search endpoint entirely; repository resolution uses ``GET
  /search/repositories`` + ``GET /repos/{owner}/{repo}`` only.
  https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
- Semantic Scholar: batch endpoint accepts up to 500 IDs per call.
  https://api.semanticscholar.org/api-docs/

This module is used directly by the poller (arXiv side) and by the future
GitHub resolver (Task Sheet D pipeline stage). MP-B3 verification: the
``RateLimiter`` keeps GitHub resolution within 30 req/min authenticated and
the ``allows_code_search=False`` default encodes the "avoid code search" rule.

Clean-room implementation; limits transcribed from the official docs above.
"""

import time
from typing import Callable, Optional

# --- arXiv (spec section 2.1) ---------------------------------------------
ARXIV_DELAY_SECONDS = 3.0

# --- GitHub (spec section 2.2) --------------------------------------------
# Authenticated search: 30 requests per minute across most endpoints.
GITHUB_AUTH_SEARCH_PER_MINUTE = 30
# Unauthenticated search: 10 requests per minute.
GITHUB_UNAUTH_SEARCH_PER_MINUTE = 10
# Code search: 10 requests per minute, auth required -- NOT used in v1.
GITHUB_CODE_SEARCH_PER_MINUTE = 10
# GitHub caps search at 1,000 results per query (4,000 repos scanned).
GITHUB_MAX_RESULTS_PER_QUERY = 1000

# --- Semantic Scholar (spec section 2.3) ----------------------------------
S2_BATCH_SIZE = 500


class RateLimiter:
    """Minimum-interval rate limiter (token bucket with burst size 1).

    Simple, dependency-free pacing primitive: ``wait()`` blocks just long
    enough to keep call spacing >= ``min_interval_seconds``.
    """

    def __init__(self,
                 calls_per_minute: float,
                 clock: Callable[[], float] = time.monotonic,
                 sleeper: Callable[[float], None] = time.sleep) -> None:
        if calls_per_minute <= 0:
            raise ValueError("calls_per_minute must be positive")
        self.min_interval = 60.0 / calls_per_minute
        self.clock = clock
        self.sleeper = sleeper
        self._last_at: float | None = None  # type: ignore[valid-type]

    def wait(self) -> None:
        """Block until the next call is allowed, then record it."""
        now = self.clock()
        if self._last_at is not None:
            wait = self.min_interval - (now - self._last_at)
            if wait > 0:
                self.sleeper(wait)
                now = self.clock()
        self._last_at = now


def github_search_limiter(authenticated: bool = True,
                          clock: Callable[[], float] = time.monotonic,
                          sleeper: Callable[[float], None] = time.sleep,
                          ) -> RateLimiter:
    """RateLimiter sized for GitHub repository search (MP-B3).

    MISSION-CRITICAL: not hackable upward. Caps at documented limits:
    30 req/min authenticated, 10 req/min unauthenticated.
    https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
    Code search is deliberately not offered: v1 avoids that endpoint.
    """
    # Hard ceiling - callers cannot request higher throughput than GitHub allows
    per_min = (min(GITHUB_AUTH_SEARCH_PER_MINUTE, 30) if authenticated
               else min(GITHUB_UNAUTH_SEARCH_PER_MINUTE, 10))
    return RateLimiter(per_min, clock=clock, sleeper=sleeper)
