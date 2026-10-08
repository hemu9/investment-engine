"""The -004 acquisition boundary (F1).

Raw captures are immutable and interpreted by frozen rules. Every
announcement re-derives from its captures. Slots and baselines are recorded
before any body is fetched, and selection never reads a body. Acquisition
touches only SEC URLs, never a price.

The fixtures are invented; the DEVELOPMENT checks read the excluded Corpus V1
companies' index pages only."""

from __future__ import annotations

import dataclasses
import datetime as dt
import tempfile
import unittest
from pathlib import Path

from investment_engine.evaluation.corpus_v2.acquisition.captures import acquisition_stream
from investment_engine.evaluation.corpus_v2.acquisition.collector import (
    AcquisitionIncomplete,
    AcquisitionPlan,
    capture_bodies,
    capture_metadata,
    case_documents,
    load_announcements,
    load_slots,
    record_baseline_selection,
    record_slots,
    rederive_announcement,
)
from investment_engine.evaluation.corpus_v2.acquisition.edgar import (
    EdgarInterpretationError,
    accepted_instant,
    item_2_02_statement,
    parse_filing_index,
    permitted_exhibit_documents,
    primary_document,
)
from investment_engine.evaluation.corpus_v2.acquisition.text import decode_html, html_to_text
from investment_engine.evaluation.corpus_v2.availability import SlotStatus
from investment_engine.evaluation.corpus_v2.cases import record_case_run, run_corpus_v2_case_engine
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.corpus_v2.screening import ScreenDisposition, screen_candidate

from tests.evaluation.corpus_v2.acquisition_fixtures import CIK, COMPANY, FakeEdgarTransport, Filing, acme_filings
from tests.evaluation.corpus_v2.fixtures import BINDING, TEST_RUNTIME, comparable_sales_item, record_extraction, utc

WINDOW_START = utc(2026, 10, 5, 12)
WINDOW_END = WINDOW_START + dt.timedelta(days=270)
PLAN = AcquisitionPlan(company_id=COMPANY, issuer_cik=CIK, window_start=WINDOW_START, window_end=WINDOW_END)
_DEV_PAGES = Path(__file__).resolve().parents[3] / "data" / "corpus_v1" / "index_pages"


class _Collection(unittest.TestCase):
    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._directory.cleanup)
        self.store = RecordStore(Path(self._directory.name))
        self.filings = acme_filings()
        self.transport = FakeEdgarTransport(self.filings, now=utc(2027, 5, 10))

    def collect(self, *, store=None, transport=None, slots=True):
        store, transport = store or self.store, transport or self.transport
        capture_metadata(binding=BINDING, plan=PLAN, store=store, transport=transport)
        if slots:
            record_slots(binding=BINDING, plan=PLAN, store=store, recorded_at=transport.now)
        return store

    def kinds(self, store=None):
        return [r.kind for r in (store or self.store).records(acquisition_stream(BINDING, COMPANY))]


class MetadataInterpretationTests(_Collection):
    def test_only_original_item_2_02_8ks_are_interpreted(self):
        self.collect(slots=False)
        self.assertEqual(sorted(load_announcements(self.store, COMPANY, BINDING)), [
            "0001000001-26-000004", "0001000001-26-000007", "0001000001-26-000012", "0001000001-27-000002",
            "0001000001-27-000005",
        ])  # no 8-K/A, no Item 5.02 8-K

    def test_announcements_carry_frozen_evidence_from_their_captures(self):
        self.collect(slots=False)
        record, announcement = load_announcements(self.store, COMPANY, BINDING)["0001000001-26-000012"]
        envelope = announcement.envelope()
        self.assertEqual(envelope.latest, utc(2026, 10, 27, 20, 30, 5))  # 16:30:05 EDT
        self.assertEqual(envelope.earliest, utc(2026, 10, 27, 4))  # 27 Oct 00:00 Eastern: a US issuer (business address CA)
        self.assertEqual([r.exhibit_number for r in announcement.representations], ["EX-99.1"])
        self.assertEqual(record.payload["item_2_02_statement"]["date"], "2026-10-27")
        self.assertTrue(all(e.source_locator.startswith("capture:") for e in announcement.evidence))

    def test_every_announcement_re_derives_from_its_own_captures(self):
        self.collect(slots=False)
        for record, announcement in load_announcements(self.store, COMPANY, BINDING).values():
            self.assertEqual(rederive_announcement(store=self.store, binding=BINDING, company_id=COMPANY, issuer_cik=CIK, announcement_record=record),
                             announcement)

    def test_a_filing_by_another_filer_is_uninterpretable_q1(self):
        self.filings[4] = dataclasses.replace(self.filings[4], filer_cik=999)
        self.collect(slots=False)
        self.assertNotIn("0001000001-26-000012", load_announcements(self.store, COMPANY, BINDING))
        reasons = [r.payload["reason"] for r in self.store.records(acquisition_stream(BINDING, COMPANY)) if r.kind == "ANNOUNCEMENT_UNINTERPRETABLE"]
        self.assertTrue(any("Q1" in reason for reason in reasons))

    def test_only_official_exhibit_99_copies_are_permitted(self):
        self.filings[4] = dataclasses.replace(
            self.filings[4], exhibits=(("EX-99", "ex99.htm"),), extra_documents=(("EX-99.1", "ex991.pdf"), ("EX-10.1", "ex101.htm")),
        )
        self.collect(slots=False)
        record, announcement = load_announcements(self.store, COMPANY, BINDING)["0001000001-26-000012"]
        self.assertEqual([r.exhibit_number for r in announcement.representations], ["EX-99"])  # a bare EX-99 counts (-004)
        self.assertEqual({d["doc_type"] for d in record.payload["unread_documents"]}, {"EX-99.1", "EX-10.1"})  # PDF copy, other exhibit

    def test_a_non_us_business_address_keeps_the_widest_lower_bound(self):
        self.filings[4] = dataclasses.replace(self.filings[4], business_state="PR")
        self.collect(slots=False)
        _, announcement = load_announcements(self.store, COMPANY, BINDING)["0001000001-26-000012"]
        self.assertEqual(announcement.envelope().earliest, utc(2026, 10, 26, 10))  # 00:00 at UTC+14


class SlotTests(_Collection):
    def test_the_first_two_settled_eligible_announcements_are_the_slots(self):
        self.collect()
        slots = load_slots(self.store, COMPANY, BINDING)
        self.assertEqual({n: s.announcement_id for n, (_, s) in slots.items()},
                         {1: "0001000001-26-000012", 2: "0001000001-27-000002"})
        self.assertTrue(all(s.status is SlotStatus.BODY_SELECTED for _, s in slots.values()))
        self.assertEqual(slots[1][1].t_eval, utc(2026, 10, 27, 20, 30, 5))

    def test_slots_are_never_reassigned_and_reruns_add_nothing(self):
        self.collect()
        before = self.kinds().count("SLOT")
        self.collect()
        self.assertEqual(self.kinds().count("SLOT"), before)

    def test_an_announcement_is_not_slotted_before_it_settles(self):
        early = FakeEdgarTransport(self.filings[:5], now=utc(2026, 10, 28, 12))  # one day after the Q3 release
        self.collect(transport=early)
        self.assertEqual(load_slots(self.store, COMPANY, BINDING), {})
        later = FakeEdgarTransport(self.filings[:5], now=utc(2026, 10, 30, 12))
        self.collect(transport=later)
        self.assertEqual(load_slots(self.store, COMPANY, BINDING)[1][1].announcement_id, "0001000001-26-000012")

    def test_slots_wait_while_a_settled_candidate_is_uninterpreted(self):
        broken = FakeEdgarTransport(self.filings, now=utc(2027, 5, 10), failing_urls={self.filings[4].index_url})
        capture_metadata(binding=BINDING, plan=PLAN, store=self.store, transport=broken)
        with self.assertRaises(AcquisitionIncomplete):
            record_slots(binding=BINDING, plan=PLAN, store=self.store, recorded_at=broken.now)
        self.collect()  # the index is reachable again on a later run
        self.assertEqual(load_slots(self.store, COMPANY, BINDING)[1][1].announcement_id, "0001000001-26-000012")

    def test_an_unknown_lower_bound_is_never_eligible(self):
        self.filings[4] = dataclasses.replace(self.filings[4], statement="ACME Corp today issued a press release.")
        self.collect()
        slots = load_slots(self.store, COMPANY, BINDING)
        self.assertEqual(slots[1][1].announcement_id, "0001000001-27-000002")


class BodyOrderingTests(_Collection):
    def _full(self, store=None, transport=None):
        store = self.collect(store=store, transport=transport)
        for slot_number in (1, 2):
            record_baseline_selection(binding=BINDING, plan=PLAN, store=store, slot_number=slot_number)
        capture_bodies(binding=BINDING, plan=PLAN, store=store, transport=transport or self.transport)
        return store

    def test_no_body_is_fetched_before_its_authorizing_record(self):
        self._full()
        records = self.store.records(acquisition_stream(BINDING, COMPANY))
        by_hash = {r.record_hash: r for r in records}
        exhibit_captures = [r for r in records if r.kind == "CAPTURE" and r.payload["kind"] == "EDGAR_EXHIBIT_BODY"]
        self.assertTrue(exhibit_captures)
        for body in (r for r in records if r.kind == "BODY_CAPTURE"):
            authorizing = by_hash[body.payload["selection_record_hash"]]
            capture_record = by_hash[body.payload["capture_record_hash"]]
            self.assertIn(authorizing.kind, ("SLOT", "BASELINE_SELECTION"))
            self.assertLess(authorizing.sequence, capture_record.sequence)
        metadata_requests = self.transport.requests[: self.transport.requests.index(exhibit_captures[0].payload["url"])]
        self.assertFalse(any(url.endswith("ex991.htm") for url in metadata_requests))

    def test_a_durable_store_fetches_bodies_only_after_the_selection_is_published(self):
        class NeverPublishes:
            def sync(self):
                pass

            def publish(self, message):
                pass

            def published_bytes(self, relative):
                return None

        store = RecordStore(Path(self._directory.name) / "durable", publisher=NeverPublishes())
        self.collect(store=store)
        for slot_number in (1, 2):
            record_baseline_selection(binding=BINDING, plan=PLAN, store=store, slot_number=slot_number)
        with self.assertRaises(AcquisitionIncomplete):
            capture_bodies(binding=BINDING, plan=PLAN, store=store, transport=self.transport)
        self.assertFalse(any(url.endswith("ex991.htm") for url in self.transport.requests))

    def test_selection_never_depends_on_body_content(self):
        first = self._full()
        other_store = RecordStore(Path(self._directory.name) / "other")
        altered = FakeEdgarTransport(self.filings, now=utc(2027, 5, 10),
                                     body_override={f.accession: "ENTIRELY DIFFERENT TEXT 99%" for f in self.filings})
        second = self._full(store=other_store, transport=altered)

        def selections(store):
            return [(r.kind, r.payload.get("slot", r.payload.get("baselines")))
                    for r in store.records(acquisition_stream(BINDING, COMPANY)) if r.kind in ("SLOT", "BASELINE_SELECTION")]

        self.assertEqual([k for k, _ in selections(first)], [k for k, _ in selections(second)])
        self.assertEqual(
            [[b["announcement_id"] for b in p] for k, p in selections(first) if k == "BASELINE_SELECTION"],
            [[b["announcement_id"] for b in p] for k, p in selections(second) if k == "BASELINE_SELECTION"],
        )
        self.assertEqual(
            [p["announcement_id"] for k, p in selections(first) if k == "SLOT"],
            [p["announcement_id"] for k, p in selections(second) if k == "SLOT"],
        )

    def test_acquisition_requests_only_sec_urls_and_never_a_price(self):
        self._full()
        for url in self.transport.requests:
            self.assertTrue(url.startswith("https://www.sec.gov/Archives/") or url.startswith("https://data.sec.gov/submissions/"), url)

    def test_case_documents_rebuild_from_the_captured_bytes(self):
        self._full()
        target, baselines = case_documents(binding=BINDING, store=self.store, company_id=COMPANY, slot_number=1)
        self.assertEqual(target.text, "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter.")
        self.assertEqual(target.source_type, "SEC_8K_ITEM_2_02_EXHIBIT")
        self.assertEqual(target.available_at, utc(2026, 10, 27, 20, 30, 5))
        self.assertIsNotNone(target.capture_record_hash)
        self.assertEqual([b.available_at for b in baselines], [utc(2026, 7, 28, 20, 30, 5), utc(2026, 4, 28, 20, 30, 5)])

    def test_collection_to_a_screened_case_end_to_end(self):
        self._full()
        target, baselines = case_documents(binding=BINDING, store=self.store, company_id=COMPANY, slot_number=1)
        extractions = RecordStore(Path(self._directory.name) / "extractions")
        quotes = {"3.8": "Comparable sales increased 3.8% in the quarter.", "5.7": "Comparable sales increased 5.7% in the quarter.",
                  "6.1": "Comparable sales increased 6.1% in the quarter."}
        for document in (target, *baselines):
            value = next(v for v in quotes if v in document.text)
            record_extraction(extractions, document.text, [comparable_sales_item(float(value), quotes[value])])
        engine_run = run_corpus_v2_case_engine(
            binding=BINDING, case_id="CASE-ACME-SLOT-1", company_id=COMPANY, target=target, baselines=baselines,
            t_eval=target.available_at, extraction_store=extractions, processed_at=utc(2027, 5, 11),
        )
        run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id="0001000001-26-000012",
                              processed_at=utc(2027, 5, 11), runtime=TEST_RUNTIME)
        (screening,) = [s for s in run.screenings if s.metric_id == "COMPARABLE_SALES"]
        self.assertIs(screening.disposition, ScreenDisposition.SCREENED_IN)  # 5.7 -> 3.8 under HIGH-tier evidence
        self.assertTrue(all(h for _, h in run.document_capture_record_hashes))


class EdgarRuleTests(unittest.TestCase):
    def test_accepted_times_are_eastern_and_dst_aware(self):
        self.assertEqual(accepted_instant("2026-01-27 06:02:29"), utc(2026, 1, 27, 11, 2, 29))  # EST
        self.assertEqual(accepted_instant("2026-07-28 16:30:05"), utc(2026, 7, 28, 20, 30, 5))  # EDT
        with self.assertRaises(EdgarInterpretationError):
            accepted_instant("2027-03-14 02:30:00")  # does not exist
        with self.assertRaises(EdgarInterpretationError):
            accepted_instant("2026-11-01 01:30:00")  # occurs twice

    def test_item_2_02_statement_variants(self):
        cases = {
            "Item 2.02 Results. On October 21, 2026, X issued a press release.": dt.date(2026, 10, 21),
            "ITEM 2.02. The press release dated October 21, 2026 is furnished.": dt.date(2026, 10, 21),
            "Item 2.02 The release dated as of Oct. 21, 2026 is attached.": dt.date(2026, 10, 21),
            "Item 2.02 X today issued a press release. Item 9.01 On May 1, 2026, something else.": None,
            "Item 2.02 For the quarter ended September 30, 2026, results were released.": None,
            "No item heading at all. On October 21, 2026, X issued a press release.": None,
            "Item 2.02 X issued a release. SIGNATURES On January 5, 2027, signed.": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                statement = item_2_02_statement(text)
                self.assertEqual(statement.date if statement else None, expected)


@unittest.skipUnless(_DEV_PAGES.is_dir(), "DEVELOPMENT Corpus V1 index pages are local-only")
class DevelopmentIndexPageTests(unittest.TestCase):
    """Real index pages of excluded companies (DEVELOPMENT data)."""

    def _index(self, name):
        return parse_filing_index((_DEV_PAGES / name).read_bytes())

    def test_unh_acceptance_and_documents(self):
        index = self._index("731766_000073176626000025_0000731766-26-000025-index.htm")
        self.assertEqual((index.accession, index.form_type, index.items, index.filer_ciks),
                         ("0000731766-26-000025", "8-K", ("2.02", "9.01"), (731766,)))
        self.assertEqual(accepted_instant(index.accepted_local), utc(2026, 1, 27, 11, 2, 29))
        self.assertEqual(primary_document(index).filename, "unh-20260127.htm")  # the /ix?doc= link resolves to the raw document
        self.assertEqual([d.doc_type for d in permitted_exhibit_documents(index)], ["EX-99.1", "EX-99.2"])

    def test_an_unofficial_pdf_copy_is_never_the_primary_document(self):
        index = self._index("63908_000006390826000032_0000063908-26-000032-index.htm")
        self.assertEqual(primary_document(index).filename, "mcd-20260211.htm")

    def test_a_bare_ex_99_is_a_permitted_copy(self):
        # The DEVELOPMENT finding behind the owner's -004 decision: HON furnished its Q1 FY2026 release as a bare EX-99.
        index = self._index("773840_000077384026000055_0000773840-26-000055-index.htm")
        self.assertEqual([d.doc_type for d in permitted_exhibit_documents(index)], ["EX-99"])
        self.assertEqual(index.business_address_state, "NC")


class TextConversionTests(unittest.TestCase):
    def test_hidden_markup_is_dropped_and_blocks_become_lines(self):
        raw = (b"<html><head><title>T</title><style>p{}</style></head><body><div style='display:none'><ix:header>HIDDEN"
               b"</ix:header></div><p>Orders&nbsp;rose&#160;12%&nbsp;&amp; more.</p><script>x()</script>"
               b"<table><tr><td>Revenue</td><td>$1,234</td></tr><tr><td>Margin</td><td>12.5 %</td></tr></table></body></html>")
        self.assertEqual(html_to_text(raw), "Orders rose 12% & more.\nRevenue $1,234\nMargin 12.5 %")

    def test_decoding_is_deterministic(self):
        self.assertEqual(decode_html("café".encode("utf-8")), "café")
        self.assertEqual(decode_html("café ’".encode("cp1252")), "café ’")  # not valid UTF-8 -> cp1252
        self.assertEqual(decode_html(b'<meta charset="iso-8859-1">\xe9'), '<meta charset="iso-8859-1">é')
        self.assertEqual(decode_html("é".encode("utf-8"), "text/html; charset=utf-8"), "é")


if __name__ == "__main__":
    unittest.main()
