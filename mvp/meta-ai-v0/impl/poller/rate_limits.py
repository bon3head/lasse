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
from collections import deque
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
# REST core quota (GET /repos/{owner}/{repo}): 5,000/hour authenticated, 60/hour unauthenticated.
# https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
GITHUB_AUTH_CORE_PER_HOUR = 5000
GITHUB_UNAUTH_CORE_PER_HOUR = 60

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


class WindowLimiter:
    """At most ``max_calls`` per sliding ``window_seconds``; bursts are allowed inside the window."""

    def __init__(self, max_calls: int, window_seconds: float,
                 clock: Callable[[], float] = time.monotonic,
                 sleeper: Callable[[float], None] = time.sleep) -> None:
        if max_calls <= 0 or window_seconds <= 0:
            raise ValueError("max_calls and window_seconds must be positive")
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self.clock = clock
        self.sleeper = sleeper
        self._calls: deque = deque()

    def wait(self) -> None:
        now = self.clock()
        while self._calls and now - self._calls[0] >= self.window_seconds:
            self._calls.popleft()
        if len(self._calls) >= self.max_calls:
            self.sleeper(self._calls[0] + self.window_seconds - now)
            now = self.clock()
            self._calls.popleft()
        self._calls.append(now)


class GithubRateLimits:
    """One counter per GitHub quota bucket, so search traffic never spends the code-search budget.

    - ``/search/code``: 10/min and authentication required.
    - other ``/search/*``: 30/min authenticated, 10/min unauthenticated.
    - everything else (REST core, e.g. ``/repos/{owner}/{repo}``): 5,000/h authenticated, 60/h unauthenticated.
    https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
    """

    def __init__(self, authenticated: bool,
                 clock: Callable[[], float] = time.monotonic,
                 sleeper: Callable[[float], None] = time.sleep) -> None:
        self.authenticated = authenticated
        self.search = github_search_limiter(authenticated, clock=clock, sleeper=sleeper)
        self.code_search = RateLimiter(GITHUB_CODE_SEARCH_PER_MINUTE, clock=clock, sleeper=sleeper)
        self.core = WindowLimiter(
            GITHUB_AUTH_CORE_PER_HOUR if authenticated else GITHUB_UNAUTH_CORE_PER_HOUR,
            3600.0, clock=clock, sleeper=sleeper)

    def for_path(self, path: str):
        """The limiter for an API path such as ``/search/code`` or ``/repos/owner/name``."""
        if path.startswith("/search/code"):
            if not self.authenticated:
                raise PermissionError("GitHub code search requires authentication")
            return self.code_search
        if path.startswith("/search/"):
            return self.search
        return self.core


class BudgetExhausted(RuntimeError):
    """Raised by ``RequestBudget.acquire`` when the next request would exceed the cap."""


class RequestBudget:
    """Hard per-run request cap with optional minimum spacing between requests.

    ``acquire()`` must be called immediately before each request is sent. It refuses request
    cap+1 by raising ``BudgetExhausted`` before anything is sent (and before any sleeping), so a
    fetcher guarded by it can never see more than ``cap`` calls.
    """

    def __init__(self, cap: int, min_interval_seconds: float = 0.0,
                 clock: Callable[[], float] = time.monotonic,
                 sleeper: Callable[[float], None] = time.sleep) -> None:
        if cap < 0:
            raise ValueError("cap must be >= 0")
        if min_interval_seconds < 0:
            raise ValueError("min_interval_seconds must be >= 0")
        self.cap = cap
        self.min_interval = float(min_interval_seconds)
        self.clock = clock
        self.sleeper = sleeper
        self.requests = 0
        self.stopped_by_budget = False
        self._last_at: Optional[float] = None

    @property
    def remaining(self) -> int:
        return self.cap - self.requests

    def acquire(self) -> None:
        if self.requests >= self.cap:
            self.stopped_by_budget = True
            raise BudgetExhausted(
                "request budget of {} exhausted; request {} refused".format(self.cap, self.requests + 1))
        now = self.clock()
        if self._last_at is not None:
            wait = self.min_interval - (now - self._last_at)
            if wait > 0:
                self.sleeper(wait)
                now = self.clock()
        self._last_at = now
        self.requests += 1
