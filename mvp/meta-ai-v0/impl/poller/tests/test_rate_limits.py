"""Tests for rate_limits.py: GitHub budgets (MP-B3) and pacing."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rate_limits import (  # noqa: E402
    GITHUB_AUTH_SEARCH_PER_MINUTE,
    GITHUB_UNAUTH_SEARCH_PER_MINUTE,
    RateLimiter,
    github_search_limiter,
)


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.slept = []

    def clock(self):
        return self.now

    def sleeper(self, secs):
        self.slept.append(secs)
        self.now += secs


class TestGitHubBudgets(unittest.TestCase):
    def test_auth_budget_is_30_per_minute(self):
        # MP-B3: stays within 30 req/min authenticated.
        self.assertEqual(GITHUB_AUTH_SEARCH_PER_MINUTE, 30)

    def test_unauth_budget_is_10_per_minute(self):
        self.assertEqual(GITHUB_UNAUTH_SEARCH_PER_MINUTE, 10)

    def test_limiter_paces_auth_search(self):
        fc = FakeClock()
        lim = github_search_limiter(authenticated=True,
                                   clock=fc.clock, sleeper=fc.sleeper)
        lim.wait()  # first call free
        lim.wait()  # second must wait ~2s (60/30)
        self.assertTrue(any(s >= 1.9 for s in fc.slept))

    def test_limiter_paces_unauth_search(self):
        fc = FakeClock()
        lim = github_search_limiter(authenticated=False,
                                   clock=fc.clock, sleeper=fc.sleeper)
        lim.wait()
        lim.wait()
        self.assertTrue(any(s >= 5.9 for s in fc.slept))  # 60/10 = 6s

    def test_rate_limiter_rejects_nonpositive(self):
        with self.assertRaises(ValueError):
            RateLimiter(0)


if __name__ == "__main__":
    unittest.main()
