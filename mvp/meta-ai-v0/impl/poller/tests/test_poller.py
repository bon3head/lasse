"""Tests for poller.py: parsing, filtering, dedup, delay, retry.

MP-B1: breadth across cs.LG, cs.CL, cs.CV, cs.AI, stat.ML (recorded fixture).
MP-Q3: 3-second polite delay respected; malformed Atom feeds retried.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from poller import (  # noqa: E402
    ArxivPoller,
    AtomParseError,
    Deduplicator,
    TARGET_CATEGORIES,
    build_search_query,
    filter_categories,
    parse_atom_feed,
)

FIXTURE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "fixtures", "sample_atom.xml")

EMPTY_FEED = (b'<?xml version="1.0" encoding="UTF-8"?>'
              b'<feed xmlns="http://www.w3.org/2005/Atom"></feed>')
MALFORMED = b"<feed><entry><id>not-closed"


class FakeClock:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def clock(self):
        return self.now

    def sleeper(self, secs):
        self.slept.append(secs)
        self.now += secs


def load_fixture():
    with open(FIXTURE, "rb") as fh:
        return fh.read()


class TestSearchQuery(unittest.TestCase):
    def test_all_five_categories_in_query(self):
        q = build_search_query()
        for cat in ("cs.LG", "cs.CL", "cs.CV", "cs.AI", "stat.ML"):
            self.assertIn("cat:" + cat, q)

    def test_target_categories_constant(self):
        self.assertEqual(set(TARGET_CATEGORIES),
                         {"cs.LG", "cs.CL", "cs.CV", "cs.AI", "stat.ML"})


class TestAtomParser(unittest.TestCase):
    def test_parses_all_entries(self):
        papers = parse_atom_feed(load_fixture())
        self.assertEqual(len(papers), 7)

    def test_entry_fields(self):
        papers = parse_atom_feed(load_fixture())
        p = papers[0]
        self.assertEqual(p.arxiv_id, "2401.00001v2")
        self.assertEqual(p.title, "Deep Learning for Tabular Data")
        self.assertEqual(p.authors, ["Alice Smith", "Bob Jones"])
        self.assertEqual(p.primary_category, "cs.LG")
        self.assertIn("stat.ML", p.categories)
        self.assertEqual(p.pdf_url, "http://arxiv.org/pdf/2401.00001v2")
        self.assertEqual(p.doi, "10.1000/xyz123")

    def test_breadth_all_five_categories_present(self):
        # MP-B1: recorded feed spans the full category set.
        papers = parse_atom_feed(load_fixture())
        seen = set()
        for p in papers:
            seen.update(p.categories)
        for cat in TARGET_CATEGORIES:
            self.assertIn(cat, seen)

    def test_malformed_feed_raises(self):
        with self.assertRaises(AtomParseError):
            parse_atom_feed(MALFORMED)

    def test_wrong_root_raises(self):
        with self.assertRaises(AtomParseError):
            parse_atom_feed(b"<html></html>")

    def test_entry_missing_id_raises(self):
        bad = (b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
               b"<entry><title>No id here</title></entry></feed>")
        with self.assertRaises(AtomParseError):
            parse_atom_feed(bad)


class TestCategoryFilter(unittest.TestCase):
    def test_off_target_category_removed(self):
        papers = parse_atom_feed(load_fixture())
        kept = filter_categories(papers)
        ids = [p.arxiv_id for p in kept]
        self.assertNotIn("2401.00099v1", ids)
        self.assertEqual(len(kept), 6)


class TestDeduplicator(unittest.TestCase):
    def test_version_variants_dedup(self):
        d = Deduplicator()
        papers = parse_atom_feed(load_fixture())
        v2 = next(p for p in papers if p.arxiv_id == "2401.00001v2")
        v1 = next(p for p in papers if p.arxiv_id == "2401.00001v1")
        self.assertTrue(d.add(v2))
        self.assertFalse(d.add(v1))  # same base ID -> duplicate

    def test_distinct_ids_kept(self):
        d = Deduplicator()
        papers = parse_atom_feed(load_fixture())
        kept = d.filter_new(papers)
        base_ids = [p.base_id for p in kept]
        self.assertEqual(len(base_ids), len(set(base_ids)))
        self.assertEqual(len(kept), 6)  # 7 entries, one version-duplicate


class TestPoliteDelay(unittest.TestCase):
    def test_three_second_delay_between_calls(self):
        # MP-Q3: consecutive fetches are spaced by the polite delay.
        fc = FakeClock()
        calls = []

        def fetcher(url):
            calls.append(url)
            return EMPTY_FEED

        poller = ArxivPoller(delay_seconds=3.0, fetcher=fetcher,
                            clock=fc.clock, sleeper=fc.sleeper)
        poller.fetch_page(0)
        poller.fetch_page(100)
        self.assertEqual(len(calls), 2)
        self.assertTrue(any(s >= 3.0 for s in fc.slept),
                        "expected a >=3s polite wait, got %r" % (fc.slept,))

    def test_first_call_not_delayed(self):
        fc = FakeClock()
        poller = ArxivPoller(fetcher=lambda url: EMPTY_FEED,
                            clock=fc.clock, sleeper=fc.sleeper)
        poller.fetch_page(0)
        self.assertEqual(fc.slept, [])


class TestRetry(unittest.TestCase):
    def test_malformed_feed_retried_then_succeeds(self):
        # MP-Q3 chaos test: malformed feed -> retry -> success.
        fc = FakeClock()
        feed = load_fixture()
        responses = [MALFORMED, MALFORMED, feed]

        def fetcher(url):
            return responses.pop(0)

        poller = ArxivPoller(delay_seconds=0, fetcher=fetcher,
                            clock=fc.clock, sleeper=fc.sleeper)
        papers = poller.fetch_page(0)
        self.assertEqual(len(responses), 0)
        self.assertEqual(len(papers), 5)  # 6 in-category minus 1 version-dup

    def test_persistent_malformed_raises(self):
        fc = FakeClock()
        poller = ArxivPoller(delay_seconds=0,
                            fetcher=lambda url: MALFORMED,
                            clock=fc.clock, sleeper=fc.sleeper)
        with self.assertRaises(AtomParseError):
            poller.fetch_page(0)


class TestPoll(unittest.TestCase):
    def test_poll_dedups_across_pages(self):
        fc = FakeClock()
        feed = load_fixture()
        pages = {0: feed, 100: feed}  # second page repeats the first

        def fetcher(url):
            import re
            m = re.search(r"start=(\d+)", url)
            return pages.get(int(m.group(1)), EMPTY_FEED)

        poller = ArxivPoller(delay_seconds=0, fetcher=fetcher,
                            clock=fc.clock, sleeper=fc.sleeper)
        papers = poller.poll(total=500)
        base_ids = [p.base_id for p in papers]
        self.assertEqual(len(base_ids), len(set(base_ids)))
        self.assertEqual(len(papers), 5)


if __name__ == "__main__":
    unittest.main()
