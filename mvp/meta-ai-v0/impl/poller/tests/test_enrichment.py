"""Tests for enrichment.py: 500-ID batching, mapping, 95% coverage gate.

MP-B2: enrichment covers >= 95% of ingested IDs via Semantic Scholar batch.
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from enrichment import (  # noqa: E402
    BATCH_SIZE,
    SemanticScholarClient,
    coverage_report,
    passes_coverage_gate,
)


def make_post(captured, fail_times=0, missing=()):
    """Fake S2 batch POST. Records batch sizes; can fail or omit records."""
    state = {"calls": 0}

    def post(url, payload):
        captured.append({"url": url, "n": len(json.loads(payload.decode()))})
        state["calls"] += 1
        if state["calls"] <= fail_times:
            raise IOError("transient 429")
        ids = json.loads(payload.decode("utf-8"))
        out = []
        for aid in ids:
            base = aid.replace("arXiv:", "")
            if base in missing:
                out.append(None)  # S2 has no record for this ID
            else:
                out.append({
                    "paperId": "s2-" + base,
                    "title": "Title " + base,
                    "citationCount": 10,
                    "influentialCitationCount": 2,
                    "externalIds": {"ArXiv": base, "DOI": "10.1/" + base},
                    "openAccessPdf": {"url": "https://pdf/" + base},
                    "url": "https://s2/" + base,
                })
        return json.dumps(out).encode("utf-8")

    return post


class TestBatching(unittest.TestCase):
    def test_batch_size_is_500(self):
        self.assertEqual(BATCH_SIZE, 500)

    def test_large_input_chunked_into_500s(self):
        captured = []
        client = SemanticScholarClient(
            post=make_post(captured), sleeper=lambda s: None)
        ids = ["2401.%05d" % i for i in range(1200)]
        out = client.enrich(ids)
        self.assertEqual([c["n"] for c in captured], [500, 500, 200])
        self.assertEqual(len(out), 1200)

    def test_ids_sent_as_arxiv_prefixed(self):
        captured = []
        payloads = []

        def post(url, payload):
            payloads.append(json.loads(payload.decode("utf-8")))
            return make_post(captured)(url, payload)

        client = SemanticScholarClient(post=post, sleeper=lambda s: None)
        client.enrich(["2401.00001"])
        self.assertEqual(payloads[0], ["arXiv:2401.00001"])

    def test_duplicate_ids_not_refetched(self):
        captured = []
        client = SemanticScholarClient(
            post=make_post(captured), sleeper=lambda s: None)
        out = client.enrich(["2401.00001", "2401.00001"])
        self.assertEqual(captured[0]["n"], 1)
        self.assertEqual(len(out), 1)


class TestMapping(unittest.TestCase):
    def test_fields_mapped(self):
        captured = []
        client = SemanticScholarClient(
            post=make_post(captured), sleeper=lambda s: None)
        out = client.enrich(["2401.00001"])
        e = out["2401.00001"]
        self.assertEqual(e.citation_count, 10)
        self.assertEqual(e.influential_citation_count, 2)
        self.assertEqual(e.external_ids["DOI"], "10.1/2401.00001")
        self.assertEqual(e.open_access_pdf, "https://pdf/2401.00001")

    def test_missing_records_absent(self):
        captured = []
        client = SemanticScholarClient(
            post=make_post(captured, missing=("2401.00002",)),
            sleeper=lambda s: None)
        out = client.enrich(["2401.00001", "2401.00002"])
        self.assertIn("2401.00001", out)
        self.assertNotIn("2401.00002", out)


class TestRetry(unittest.TestCase):
    def test_transient_failure_retried(self):
        captured = []
        client = SemanticScholarClient(
            post=make_post(captured, fail_times=2), sleeper=lambda s: None)
        out = client.enrich(["2401.00001"])
        self.assertEqual(len(out), 1)
        self.assertEqual(len(captured), 3)  # 2 failures + 1 success


class TestCoverageGate(unittest.TestCase):
    def _enriched(self, n, missing=()):
        captured = []
        client = SemanticScholarClient(
            post=make_post(captured, missing=missing), sleeper=lambda s: None)
        ids = ["2401.%05d" % i for i in range(n)]
        return client.enrich(ids), ids

    def test_full_coverage(self):
        enriched, ids = self._enriched(100)
        cov, missing = coverage_report(enriched, ids)
        self.assertEqual(cov, 1.0)
        self.assertEqual(missing, [])
        self.assertTrue(passes_coverage_gate(enriched, ids))

    def test_96_percent_passes_mp_b2(self):
        # 4 missing of 100 -> 96% >= 95% target.
        miss = tuple("2401.%05d" % i for i in range(4))
        enriched, ids = self._enriched(100, missing=miss)
        cov, missing = coverage_report(enriched, ids)
        self.assertAlmostEqual(cov, 0.96)
        self.assertEqual(len(missing), 4)
        self.assertTrue(passes_coverage_gate(enriched, ids))

    def test_below_target_fails_gate(self):
        miss = tuple("2401.%05d" % i for i in range(10))
        enriched, ids = self._enriched(100, missing=miss)
        cov, _ = coverage_report(enriched, ids)
        self.assertAlmostEqual(cov, 0.90)
        self.assertFalse(passes_coverage_gate(enriched, ids))

    def test_empty_request_is_vacuously_covered(self):
        cov, missing = coverage_report({}, [])
        self.assertEqual(cov, 1.0)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
