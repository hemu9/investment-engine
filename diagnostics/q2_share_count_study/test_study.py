"""Focused synthetic checks for the Q2 share-count study tooling (no network, no observed data).

Run from the repository root:
    .venv/bin/python -m unittest diagnostics/q2_share_count_study/test_study.py
"""

from __future__ import annotations

import datetime as dt
import io
import json
import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402

INSTANCE = b"""<?xml version="1.0" encoding="utf-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi"
  xmlns:us-gaap="http://fasb.org/us-gaap/2024" xmlns:dei="http://xbrl.sec.gov/dei/2024"
  xmlns:iso4217="http://www.xbrl.org/2003/iso4217" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <xbrli:context id="FY"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000042</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate><xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period></xbrli:context>
  <xbrli:context id="E"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000042</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:instant>2025-12-31</xbrli:instant></xbrli:period></xbrli:context>
  <xbrli:context id="E_classA"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000042</xbrli:identifier>
    <xbrli:segment><xbrldi:explicitMember dimension="us-gaap:StatementClassOfStockAxis">us-gaap:CommonClassAMember</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
    <xbrli:period><xbrli:instant>2025-12-31</xbrli:instant></xbrli:period></xbrli:context>
  <xbrli:context id="OTHER"><xbrli:entity><xbrli:identifier scheme="http://www.sec.gov/CIK">0000000099</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:instant>2025-12-31</xbrli:instant></xbrli:period></xbrli:context>
  <xbrli:unit id="shares"><xbrli:measure>xbrli:shares</xbrli:measure></xbrli:unit>
  <xbrli:unit id="usd"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
  <xbrli:unit id="usdPerShare"><xbrli:divide><xbrli:unitNumerator><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unitNumerator>
    <xbrli:unitDenominator><xbrli:measure>xbrli:shares</xbrli:measure></xbrli:unitDenominator></xbrli:divide></xbrli:unit>
  <us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding contextRef="FY" unitRef="shares" decimals="-5">100000000</us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding>
  <us-gaap:WeightedAverageNumberOfSharesOutstandingBasic contextRef="FY" unitRef="shares" decimals="-5">97000000</us-gaap:WeightedAverageNumberOfSharesOutstandingBasic>
  <us-gaap:CommonStockSharesOutstanding contextRef="E" unitRef="shares" decimals="INF">100000000</us-gaap:CommonStockSharesOutstanding>
  <us-gaap:CommonStockSharesOutstanding contextRef="E_classA" unitRef="shares" decimals="INF">60000000</us-gaap:CommonStockSharesOutstanding>
  <us-gaap:CommonStockSharesIssued contextRef="OTHER" unitRef="shares" decimals="INF">5</us-gaap:CommonStockSharesIssued>
  <us-gaap:NetIncomeLossAvailableToCommonStockholdersDiluted contextRef="FY" unitRef="usd" decimals="-6">10000000</us-gaap:NetIncomeLossAvailableToCommonStockholdersDiluted>
  <us-gaap:EarningsPerShareDiluted contextRef="FY" unitRef="usdPerShare" decimals="2">0.10</us-gaap:EarningsPerShareDiluted>
  <us-gaap:TreasuryStockShares contextRef="E" unitRef="shares" xsi:nil="true"/>
  <us-gaap:Revenues contextRef="FY" unitRef="usd" decimals="-6">5</us-gaap:Revenues>
</xbrli:xbrl>"""


class ParsingChecks(unittest.TestCase):
    def setUp(self):
        self.contexts, self.units, self.facts = study.parse_instance(INSTANCE)

    def test_contexts_units_and_listed_elements_only(self):
        self.assertEqual(self.contexts["FY"]["start"], "2025-01-01")
        self.assertEqual(self.contexts["E"]["instant"], "2025-12-31")
        self.assertEqual(self.contexts["E_classA"]["dims"],
                         ("us-gaap:StatementClassOfStockAxis=us-gaap:CommonClassAMember",))
        self.assertEqual(self.units["usdPerShare"], "USD/shares")
        self.assertNotIn("us-gaap:Revenues", {f["element"] for f in self.facts})   # not a listed element

    def test_exact_values_and_attributes_preserved(self):
        eps = next(f for f in self.facts if f["element"] == "us-gaap:EarningsPerShareDiluted")
        self.assertEqual((eps["value"], eps["decimals"], eps["unit"]), ("0.10", "2", "USD/shares"))
        nil = next(f for f in self.facts if f["element"] == "us-gaap:TreasuryStockShares")
        self.assertTrue(nil["nil"])

    def test_entity_and_dimension_handling(self):
        other = next(f for f in self.facts if f["element"] == "us-gaap:CommonStockSharesIssued")
        self.assertFalse(study.entity_matches(other["entity"], 42))
        dim = [f for f in self.facts if f["element"] == "us-gaap:CommonStockSharesOutstanding" and f["dims"]]
        self.assertEqual(len(dim), 1)


class InstanceIdentificationChecks(unittest.TestCase):
    def test_htm_xml_preferred(self):
        idx = {"directory": {"item": [{"name": "a-20251231.htm"}, {"name": "a-20251231_htm.xml"},
                                      {"name": "a-20251231_cal.xml"}, {"name": "FilingSummary.xml"}]}}
        self.assertEqual(study.identify_instance(idx), ("a-20251231_htm.xml", None))

    def test_legacy_single_xml(self):
        idx = {"directory": {"item": [{"name": "a-20211231.xml"}, {"name": "a-20211231_lab.xml"},
                                      {"name": "FilingSummary.xml"}]}}
        self.assertEqual(study.identify_instance(idx), ("a-20211231.xml", None))

    def test_ambiguous_or_inline_only_is_not_guessed(self):
        self.assertIsNone(study.identify_instance({"directory": {"item": [{"name": "a.htm"}]}})[0])
        idx = {"directory": {"item": [{"name": "a.xml"}, {"name": "b.xml"}]}}
        self.assertIsNone(study.identify_instance(idx)[0])


class TemporalChecks(unittest.TestCase):
    def test_bound_and_d2_are_timezone_aware_instants(self):
        b = study.bound_for("2022-03-18")
        self.assertEqual(b.isoformat(), "2022-03-18T23:59:59-05:00")
        self.assertEqual(study.d2_for("2025-12-31").isoformat(), "2026-06-29T23:59:59-05:00")

    def test_annual_windows(self):
        self.assertTrue(study.is_annual("2024-12-29", "2025-12-27"))      # 363 days
        self.assertTrue(study.is_annual("2024-09-29", "2025-10-04"))      # 370 days
        self.assertFalse(study.is_annual("2025-01-01", "2025-03-31"))

    def test_original_selection_rule(self):
        rows = [
            {"form": "10-K", "reportDate": "2024-12-31", "filingDate": "2025-02-20", "accessionNumber": "a"},
            {"form": "10-K", "reportDate": "2025-12-31", "filingDate": "2026-02-19", "accessionNumber": "b"},
            {"form": "10-K/A", "reportDate": "2025-12-31", "filingDate": "2026-03-01", "accessionNumber": "c"},
            {"form": "10-K", "reportDate": "2026-12-31", "filingDate": "2027-02-18", "accessionNumber": "d"},
        ]
        orig, problem = study.select_original(rows)
        self.assertEqual((orig["accessionNumber"], problem), ("b", None))   # d is after T0; c is an amendment
        dup = rows[:2] + [{"form": "10-K", "reportDate": "2025-12-31", "filingDate": "2026-02-20", "accessionNumber": "x"}]
        self.assertEqual(study.select_original(dup), (None, "AMBIGUOUS_ORIGINAL"))

    def test_in_scope_filings_respect_d2(self):
        rows = [
            {"form": "10-Q", "reportDate": "2026-03-31", "filingDate": "2026-04-30", "accessionNumber": "q1"},
            {"form": "10-Q", "reportDate": "2026-06-30", "filingDate": "2026-07-30", "accessionNumber": "q2"},
            {"form": "10-K/A", "reportDate": "2025-12-31", "filingDate": "2026-04-01", "accessionNumber": "ka"},
            {"form": "8-K", "reportDate": "", "filingDate": "2026-05-01", "accessionNumber": "k8"},
            {"form": "8-K", "reportDate": "", "filingDate": "2025-12-15", "accessionNumber": "k8old"},
        ]
        fetch, listed = study.in_scope_census_filings(rows, "2025-12-31", study.d2_for("2025-12-31"))
        self.assertEqual(sorted(r["accessionNumber"] for r in fetch), ["ka", "q1"])
        self.assertEqual([r["accessionNumber"] for r in listed], ["k8"])


class MeasurementChecks(unittest.TestCase):
    def fact(self, value, decimals):
        return {"value": value, "decimals": decimals}

    def test_reconciliation_and_offsetting(self):
        r = study.reconcile(self.fact("100", "INF"), self.fact("97", "INF"), self.fact("100", "INF"))
        self.assertEqual(r["M-1_timing_drift"]["difference"], "-3")
        self.assertEqual(r["M-2_historical_dilution"]["difference"], "3")
        self.assertEqual(r["M-3_total_proxy_error"]["difference"], "0")
        self.assertTrue(r["offsetting"])
        self.assertEqual(Decimal(r["M-1_timing_drift"]["relative_to_S_E"]), Decimal("-0.03"))

    def test_precision_half_units(self):
        self.assertEqual(study.half_unit("-6"), Decimal("500000"))
        self.assertEqual(study.half_unit("2"), Decimal("0.005"))
        self.assertEqual(study.half_unit("INF"), Decimal(0))
        self.assertIsNone(study.half_unit(None))
        d = study.diff_with_precision(self.fact("100000000", "-6"), self.fact("99800000", "INF"))
        self.assertTrue(d["within_reported_precision"])
        unknown = study.diff_with_precision(self.fact("10", None), self.fact("9", "INF"))
        self.assertIsNone(unknown["within_reported_precision"])

    def test_eps_interval_asymmetric_and_inapplicable_cases(self):
        r = study.eps_interval(self.fact("10", "INF"), self.fact("0.10", "2"))
        lo, hi = (Decimal(x) for x in r["interval"])
        self.assertAlmostEqual(float(lo), 95.238095, places=5)
        self.assertAlmostEqual(float(hi), 105.263158, places=5)
        neg = study.eps_interval(self.fact("-10", "INF"), self.fact("-0.10", "2"))
        self.assertIsNotNone(neg["interval"])
        self.assertIn("contains zero", study.eps_interval(self.fact("1", "INF"), self.fact("0.00", "2"))["status"])
        self.assertIn("sign", study.eps_interval(self.fact("-1", "INF"), self.fact("0.10", "2"))["status"])
        self.assertEqual(study.eps_interval(self.fact("1", "INF"), self.fact("0.10", None))["status"], "EPS precision unknown")

    def test_m8_grid_and_inapplicability(self):
        g = study.m8_grid("-0.03", "100")
        self.assertEqual(g["effects"]["0.50"], "-0.0150")
        self.assertEqual(g["effects"]["2.00"], "-0.0600")
        self.assertEqual(study.m8_grid("-1", "100")["status"], "inapplicable")
        self.assertEqual(study.m8_grid("0.01", "0")["status"], "inapplicable")


class FreezeIntegrityChecks(unittest.TestCase):
    def test_committed_preregistration_matches_source_constants(self):
        prereg = study.load_frozen()            # exits if any frozen parameter differs
        self.assertEqual(prereg["design_commit"], study.DESIGN_COMMIT)
        self.assertEqual(len(prereg["arm_b"]["frozen_accessions"]["WMT-FY2022-DILUTED"]), 3)

    def test_changed_parameter_is_refused(self):
        original = study.MAX_REQUESTS
        study.MAX_REQUESTS = original + 1
        try:
            with self.assertRaises(SystemExit):
                study.load_frozen()
        finally:
            study.MAX_REQUESTS = original


def _row(accession, value, decimals, context="c1", element="us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"):
    return {"element": element, "start": "2025-01-01", "end": "2025-12-31", "instant": None, "unit": "shares",
            "nil": False, "entity_level": True, "dims": "", "value": value, "decimals": decimals,
            "context_id": context, "accession": accession, "form": "10-K"}


EL = "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"
KEY = dict(start="2025-01-01", end="2025-12-31", unit="shares")
CUT = dt.datetime(2026, 12, 31, tzinfo=dt.timezone.utc)
FILINGS = [{"accession": "A", "form": "10-K", "bound": "2026-02-01T23:59:59-05:00"},
           {"accession": "B", "form": "10-Q", "bound": "2026-04-01T23:59:59-05:00"}]


class CorrectionChecks(unittest.TestCase):
    """Deviation 4: each Stage 1 defect reproduced in repro_stage1_defects.py must be absent here."""

    def test_within_filing_disagreement_is_kept_in_v2(self):
        pf = {"X|A": [_row("A", "100", "0", "c1"), _row("A", "200", "0", "c2")]}
        m, status = study.measure(pf["X|A"], EL, **KEY)
        self.assertIsNone(m)
        self.assertEqual(status, "AMBIGUOUS_CONTEXT")
        v2 = study.enumerate_visible(pf, "X", FILINGS[:1], CUT, EL, **KEY)
        self.assertEqual([r["value_token"] for r in v2["records"]], ["100", "200"])
        self.assertEqual([r["context_id"] for r in v2["records"]], ["c1", "c2"])
        self.assertEqual(v2["distinct_numeric_values"], ["100", "200"])
        self.assertTrue(v2["conflict"])
        self.assertEqual(v2["within_filing_disagreement"], ["A"])

    def test_equal_numeric_spellings_are_not_a_conflict_and_tokens_are_kept(self):
        pf = {"X|A": [_row("A", "100", "0")], "X|B": [_row("B", "100.0", "0")]}
        v2 = study.enumerate_visible(pf, "X", FILINGS, CUT, EL, **KEY)
        self.assertFalse(v2["conflict"])
        self.assertEqual(v2["distinct_numeric_values"], ["100"])
        self.assertEqual(sorted(r["value_token"] for r in v2["records"]), ["100", "100.0"])
        self.assertEqual(len(v2["records"]), 2)              # never merged into one record
        self.assertIn("not independent corroboration", v2["note"])

    def test_reversed_precision_order_gives_identical_result_and_no_chosen_precision(self):
        a, b = _row("A", "100", "0", "c1"), _row("A", "100", "-2", "c2")
        m1, s1 = study.measure([a, b], EL, **KEY)
        m2, s2 = study.measure([b, a], EL, **KEY)
        self.assertEqual((m1, s1), (m2, s2))
        self.assertEqual(m1["precision_status"], "DIFFERING_PRECISION_DECLARATIONS")
        self.assertIsNone(m1["decimals"])
        self.assertEqual(m1["decimals_declared"], ["-2", "0"])
        d = study.diff_with_precision(m1, {"value": "90", "decimals": "INF"})
        self.assertEqual(d["difference"], "10")
        self.assertIsNone(d["half_width"])
        self.assertIsNone(d["within_reported_precision"])
        self.assertIn("differing precision", d["precision_note"])

    def test_overlapping_increment_concepts_are_never_summed(self):
        concepts = {"Q-3 IncrementalCommonSharesAttributableToShareBasedPaymentArrangements": {"value": "3000000"},
                    "Q-3 WeightedAverageNumberDilutedSharesOutstandingAdjustment": {"value": "3000000"}}
        r = study.tagged_increment_comparison(concepts, "3000000")
        self.assertEqual({v["derived_minus_tagged"] for v in r["per_concept"].values()}, {"0"})
        self.assertNotIn("tagged_sum", json.dumps(r))
        self.assertIn("never summed", r["note"])

    def test_original_outputs_are_never_overwritten(self):
        with self.assertRaises(SystemExit):
            study._output_dir(str(study.HERE))


class _FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class BudgetChecks(unittest.TestCase):
    def test_request_limit_counts_every_attempt(self):
        b = study.Budget(2, 10**9, 3600)
        b.before_request()
        b.before_request()
        with self.assertRaises(study.StopCollection) as cm:
            b.before_request()
        self.assertIn("request limit", cm.exception.detail)

    def test_byte_limit_enforced_while_streaming(self):
        b = study.Budget(10, 100_000, 3600)
        with self.assertRaises(study.StopCollection) as cm:
            study.read_streaming(_FakeResponse(b"x" * 200_000), b)
        self.assertIn("byte limit", cm.exception.detail)
        self.assertLessEqual(b.bytes, 100_000)

    def test_elapsed_limit(self):
        t = [0.0]
        b = study.Budget(10, 10**9, 5, clock=lambda: t[0])
        b.before_request()
        t[0] = 6.0
        with self.assertRaises(study.StopCollection):
            b.before_request()

    def test_access_denied_stops_without_retry(self):
        import urllib.error

        def opener(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)
        col = study.Collector(study.Budget(10, 10**9, 3600), opener=opener, sleep=lambda s: None)
        with self.assertRaises(study.StopCollection) as cm:
            col.get("https://example.invalid/x", "test")
        self.assertEqual(cm.exception.reason, "ACCESS_DENIED")
        self.assertEqual(col.manifest[0]["attempts"], 1)

    def test_retries_count_against_request_budget(self):
        import urllib.error
        calls = []

        def opener(req, timeout):
            calls.append(1)
            raise urllib.error.HTTPError(req.full_url, 503, "Unavailable", {}, None)
        col = study.Collector(study.Budget(2, 10**9, 3600), opener=opener, sleep=lambda s: None)
        with self.assertRaises(study.StopCollection):
            col.get("https://example.invalid/x", "test")
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
