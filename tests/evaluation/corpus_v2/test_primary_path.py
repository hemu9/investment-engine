"""Adversarial regressions for the -004 primary path (F8-F11), under a
genuinely verified primary binding (`primary_fixtures.VerifiedPrimary`).

Only the network is faked: the HTTP layer under the frozen `HttpTransport`,
and the SDK client inside the frozen `AnthropicMessagesProvider`. One test
class uses the real SDK against a local stub server. All fixtures are
invented."""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import http.server
import importlib.util
import inspect
import json
import os
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from investment_engine.evaluation.corpus_v2 import cases
from investment_engine.evaluation.corpus_v2 import extraction as extraction_module
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2 import provider as provider_module
from investment_engine.evaluation.corpus_v2.acquisition import captures as captures_module
from investment_engine.evaluation.corpus_v2.acquisition.captures import CaptureKind, acquisition_stream, capture
from investment_engine.evaluation.corpus_v2.acquisition.collector import (
    AcquisitionChainError,
    AcquisitionPlan,
    acquired_case_documents,
    capture_bodies,
    capture_metadata,
    load_slots,
    record_baseline_selection,
    record_slots,
)
from investment_engine.evaluation.corpus_v2.acquisition.text import CONVERTER_ID, html_to_text
from investment_engine.evaluation.corpus_v2.acquisition.transport import PRICE_USER_AGENT, SEC_USER_AGENT, HttpTransport, TransportResponse
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, verified_runtime
from investment_engine.evaluation.corpus_v2.cases import CaseDocument, record_case_run, run_corpus_v2_case_engine
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ExtractionRunAborted,
    ExtractionStatus,
    ProviderOutcome,
    ProviderResult,
    content_sha256,
    derive_validated_extraction,
    extract_document,
    extraction_identity,
    primary_extract_document,
    primary_extraction_stream,
    read_terminal_extraction,
)
from investment_engine.evaluation.corpus_v2.labels import LabelLedger
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.prices import bundle_from_captures, capture_price_series, price_stream
from investment_engine.evaluation.corpus_v2.primary_case import run_primary_case
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.corpus_v2.screening import ScreenDisposition, screen_candidate

from tests.evaluation.corpus_v2.acquisition_fixtures import CIK, FakeEdgarTransport, Filing
from tests.evaluation.corpus_v2.fixtures import BINDING, comparable_sales_item, utc
from tests.evaluation.corpus_v2.primary_fixtures import T4, VerifiedPrimary, frozen_provider_stub, network

DOCUMENT = "ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter."
WINDOW_START = utc(2025, 10, 5, 12)
PLAN = AcquisitionPlan(company_id="ACME", issuer_cik=CIK, window_start=WINDOW_START,
                       window_end=WINDOW_START + dt.timedelta(days=270))
_QUOTE = re.compile(r"Comparable sales increased (\d+(?:\.\d+)?)% in the quarter\.")


def past_filings() -> list[Filing]:
    """Invented ACME releases, all in the past, so the real clock of the frozen
    transport sees them settled."""
    return [
        Filing("0001000001-25-000004", "8-K", dt.date(2025, 4, 29), "2025-04-29 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS FIRST QUARTER RESULTS. Comparable sales increased 6.1% in the quarter."),
        Filing("0001000001-25-000007", "8-K", dt.date(2025, 7, 29), "2025-07-29 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS SECOND QUARTER RESULTS. Comparable sales increased 5.7% in the quarter."),
        Filing("0001000001-25-000012", "8-K", dt.date(2025, 10, 28), "2025-10-28 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter."),
        Filing("0001000001-26-000002", "8-K", dt.date(2026, 1, 27), "2026-01-27 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS FOURTH QUARTER RESULTS. Comparable sales increased 4.4% in the quarter."),
    ]


def items_for(text: str) -> list[dict]:
    match = _QUOTE.search(text)
    return [comparable_sales_item(float(match.group(1)), match.group(0))] if match else []


class Impostor:
    """Copies every string the frozen provider would record."""

    provider_id = provider_module.provider_id_for(provider_module.FROZEN_ANTHROPIC_SDK_VERSION)

    def __init__(self) -> None:
        self.calls = 0

    def call(self, request):
        self.calls += 1
        return ProviderResult(outcome=ProviderOutcome.RESPONSE, raw_response={
            "id": "msg_impostor", "model": EXTRACTOR_CONFIG_004.model_id, "stop_reason": "end_turn",
            "content": [{"type": "text", "text": json.dumps({"developments": items_for(request.user_text)})}],
            "usage": {"input_tokens": 1, "output_tokens": 1},
        })


class NeverPublishes:
    def sync(self):
        pass

    def publish(self, message):
        pass

    def published_bytes(self, relative):
        return None


class HidePublished(NeverPublishes):
    """A view of a durable store whose remote lacks the paths `hidden` selects."""

    def __init__(self, published, hidden) -> None:
        self.published, self.hidden = published, hidden

    def published_bytes(self, relative):
        return None if self.hidden(relative) else self.published.published_bytes(relative)


class _PrimaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = VerifiedPrimary().__enter__()
        cls.binding = cls.primary.binding

    @classmethod
    def tearDownClass(cls):
        cls.primary.__exit__(None, None, None)


class F8FrozenProviderTests(_PrimaryTest):
    def setUp(self):
        self.store = self.primary.durable_store(f"records-{self._testMethodName}")

    def test_the_primary_entry_point_takes_no_provider_clock_or_sleep(self):
        self.assertEqual(set(inspect.signature(primary_extract_document).parameters), {"binding", "document_text", "store"})

    def test_the_frozen_backoff_and_real_clock_cannot_be_bypassed(self):
        replies = []

        def first_unparseable(text):
            replies.append(text)
            return "not json" if len(replies) == 1 else items_for(text)

        with frozen_provider_stub(first_unparseable) as stub, mock.patch.object(extraction_module.time, "sleep") as slept:
            outcome = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
        self.assertEqual(stub.calls, 2)
        self.assertEqual([c.args for c in slept.call_args_list], [(30.0,)])  # the frozen 30 s backoff, not skippable
        self.assertLess(abs(outcome.succeeded_attempt.completed_at - dt.datetime.now(dt.timezone.utc)), dt.timedelta(minutes=5))

    def test_a_fake_provider_copying_the_frozen_strings_cannot_create_a_primary_extraction(self):
        impostor = Impostor()
        outcome = extract_document(
            document_text=DOCUMENT, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004, provider=impostor, store=self.store,
            clock=lambda: utc(2026, 10, 5), runtime=verified_runtime(self.binding).to_json_dict(),
        )
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
        self.assertEqual(outcome.succeeded_attempt.provider_id, provider_module.provider_id_for("1.11.0"))
        self.assertTrue(self.store.is_published(outcome.terminal_record))  # durable, published, verified runtime: still not primary
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003,
                                       config=EXTRACTOR_CONFIG_004)
        self.assertIsNone(read_terminal_extraction(self.store, identity, binding=self.binding))
        with self.assertRaisesRegex(ValueError, "no terminal extraction"):
            derive_validated_extraction(store=self.store, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding)

    def test_a_substituted_provider_object_is_refused(self):
        with mock.patch.object(provider_module, "_frozen_provider", Impostor):
            with self.assertRaisesRegex(ValueError, "frozen AnthropicMessagesProvider"):
                primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)

    def test_only_a_verified_primary_binding_and_a_durable_store_can_issue(self):
        with self.assertRaisesRegex(ValueError, "issues only primary"):
            primary_extract_document(binding=BINDING, document_text=DOCUMENT, store=self.store)
        forged = dataclasses.replace(self.binding, commit_sha="5" * 40)
        with self.assertRaisesRegex(ValueError, "not issued and verified"):
            primary_extract_document(binding=forged, document_text=DOCUMENT, store=self.store)
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, "durable"):
            primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=RecordStore(Path(directory)))

    def test_the_frozen_provider_path_issues_a_consumable_terminal_extraction_once(self):
        with frozen_provider_stub(items_for) as stub:
            first = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
            again = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
        self.assertEqual(stub.calls, 1)  # terminal dedup unchanged on the primary path
        self.assertTrue(again.replayed_terminal)
        self.assertEqual(first.terminal_record.stream, primary_extraction_stream(self.binding, first.identity))
        derived = derive_validated_extraction(store=self.store, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding)
        self.assertTrue(derived.provenance.primary and derived.provenance.published)
        self.assertEqual(derived.validated.developments[0]["value"], 3.8)

    def test_unpublished_primary_extraction_records_are_never_consumed(self):
        with frozen_provider_stub(items_for):
            primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
        for kind in ("TERMINAL", "ATTEMPT_FINISHED", "ATTEMPT_STARTED"):
            with self.subTest(unpublished=kind):
                view = RecordStore(self.store.root, publisher=HidePublished(self.store._publisher,
                                                                           lambda rel, kind=kind: rel.endswith(f"-{kind}.json")))
                with self.assertRaisesRegex(ValueError, "not published|not issued by primary_extract_document"):
                    derive_validated_extraction(store=view, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding)

    def test_records_in_the_primary_namespace_without_primary_issuance_are_not_consumed(self):
        # Even code holding the module's write capability cannot make an un-issued record count.
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003,
                                       config=EXTRACTOR_CONFIG_004)
        extraction_module._run_extraction(
            stream=primary_extraction_stream(self.binding, identity), identity=identity, doc_hash=content_sha256(DOCUMENT),
            document_text=DOCUMENT, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004, provider=Impostor(), store=self.store,
            clock=lambda: utc(2026, 10, 5), sleep=lambda s: None, runtime=verified_runtime(self.binding).to_json_dict(), issuance=None,
        )
        with self.assertRaisesRegex(ValueError, "not issued by primary_extract_document"):
            derive_validated_extraction(store=self.store, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding)


@unittest.skipUnless(importlib.util.find_spec("anthropic"), "the Anthropic SDK is installed only in the project virtualenv")
class F8RealSdkTests(_PrimaryTest):
    """The real frozen provider and SDK against a local stub server: no request
    leaves the machine, and no real credential is used."""

    def setUp(self):
        self.store = self.primary.durable_store(f"records-{self._testMethodName}")
        requests = self.requests = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append((self.path, body))
                text = json.dumps({"developments": items_for(body["messages"][0]["content"])})
                payload = json.dumps({
                    "id": "msg_local_stub", "type": "message", "role": "assistant", "model": body["model"],
                    "content": [{"type": "text", "text": text}], "stop_reason": "end_turn", "stop_sequence": None,
                    "usage": {"input_tokens": 10, "output_tokens": 5},
                }).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def test_the_real_frozen_provider_issues_a_primary_extraction(self):
        environment = {"ANTHROPIC_API_KEY": "local-test-key", "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{self.server.server_port}"}
        with mock.patch.dict(os.environ, environment):
            outcome = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
        (path, body), = self.requests
        self.assertEqual((path, body["model"], body["max_tokens"], body["output_config"]["effort"]), ("/v1/messages", "claude-opus-5-5", 16000, "high"))
        derived = derive_validated_extraction(store=self.store, document_version_id="DOC", document_text=DOCUMENT, binding=self.binding)
        self.assertTrue(derived.provenance.primary)

    def test_a_refused_connection_is_not_sent_and_consumes_no_budget(self):
        # The approved provider fix: SDK 1.11.0 raises APIConnectionError caused by httpx2.ConnectError.
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "local-test-key", "ANTHROPIC_BASE_URL": "http://127.0.0.1:9"}):
            with self.assertRaises(ExtractionRunAborted):
                primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003,
                                       config=EXTRACTOR_CONFIG_004)
        kinds = [r.kind for r in self.store.records(primary_extraction_stream(self.binding, identity))]
        self.assertEqual(kinds, ["ATTEMPT_STARTED", "ATTEMPT_NOT_SENT"])
        environment = {"ANTHROPIC_API_KEY": "local-test-key", "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{self.server.server_port}"}
        with mock.patch.dict(os.environ, environment):
            outcome = primary_extract_document(binding=self.binding, document_text=DOCUMENT, store=self.store)
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)


_FROZEN_PLANS = p4.acquisition_plans


class _PrimaryCollection(_PrimaryTest):
    def setUp(self):
        self.filings = past_filings()
        self.edgar = FakeEdgarTransport(self.filings, now=utc(2026, 10, 5))
        self.acquisition = self.primary.durable_store(f"acquisition-{self._testMethodName}")
        self.extractions = self.primary.durable_store(f"extractions-{self._testMethodName}")
        # The frozen plans name real companies; the invented ACME plan stands in for them here.
        self.enterContext(mock.patch.object(p4, "acquisition_plans", lambda: {"ACME": PLAN}))

    def collect(self, store=None, bodies=True):
        store = store or self.acquisition
        with network(self.edgar.get) as requested:
            capture_metadata(binding=self.binding, plan=PLAN, store=store)
            record_slots(binding=self.binding, plan=PLAN, store=store, recorded_at=dt.datetime.now(dt.timezone.utc))
            for slot_number in sorted(load_slots(store, "ACME", self.binding)):
                record_baseline_selection(binding=self.binding, plan=PLAN, store=store, slot_number=slot_number)
            if bodies:
                capture_bodies(binding=self.binding, plan=PLAN, store=store)
        return requested


class F9AcquiredDocumentTests(_PrimaryCollection):
    def test_a_primary_case_is_built_only_from_its_verified_published_acquisition_chain(self):
        self.collect()
        acquired = acquired_case_documents(binding=self.binding, store=self.acquisition, company_id="ACME", slot_number=1)
        with frozen_provider_stub(items_for):
            for document in (acquired.target.document, *(b.document for b in acquired.baselines)):
                primary_extract_document(binding=self.binding, document_text=document.text, store=self.extractions)
        self.assertEqual(set(inspect.signature(run_primary_case).parameters),
                         {"binding", "company_id", "slot_number", "acquisition_store", "extraction_store"})
        engine_run = run_primary_case(binding=self.binding, company_id="ACME", slot_number=1, acquisition_store=self.acquisition,
                                      extraction_store=self.extractions)
        for slot_number, announcement_id in ((2, acquired.announcement_id), (1, "0001000001-25-000007")):
            with self.subTest(mislabelled=(slot_number, announcement_id)), self.assertRaisesRegex(ValueError, "slot and announcement"):
                record_case_run(engine_run=engine_run, slot_number=slot_number, announcement_id=announcement_id,
                                processed_at=dt.datetime.now(dt.timezone.utc), runtime=verified_runtime(self.binding))
        run = record_case_run(engine_run=engine_run, slot_number=1, announcement_id=acquired.announcement_id,
                              processed_at=dt.datetime.now(dt.timezone.utc), runtime=verified_runtime(self.binding))
        (screening,) = [s for s in run.screenings if s.metric_id == "COMPARABLE_SALES"]
        self.assertIs(screening.disposition, ScreenDisposition.SCREENED_IN)  # 5.7 -> 3.8 from SEC Item 2.02 exhibits
        self.assertEqual((run.slot_record_hash, run.baseline_selection_record_hash),
                         (acquired.slot_record_hash, acquired.baseline_selection_record_hash))
        self.assertTrue(all(p.primary and p.published for p in run.extraction_provenance))
        self.assertTrue(all(d.transport_manifest_sha256 == self.binding.transport_identity
                            for d in (acquired.target, *acquired.baselines)))

    def test_arbitrary_text_with_a_fake_capture_hash_never_enters_a_primary_case(self):
        synthetic = CaseDocument(document_version_id="FAKE", company_id="ACME", source_type="SEC_8K_ITEM_2_02_EXHIBIT",
                                 source_locator="https://www.sec.gov/Archives/fake.htm", text="Comparable sales increased 99% in the quarter.",
                                 available_at=utc(2025, 10, 28, 20, 30, 5), capture_record_hash="f" * 64)
        with self.assertRaisesRegex(ValueError, "run only by primary_case.run_primary_case"):
            run_corpus_v2_case_engine(binding=self.binding, case_id="C", company_id="ACME", target=synthetic, baselines=(),
                                      t_eval=synthetic.available_at, extraction_store=self.extractions, processed_at=utc(2026, 10, 5))
        with self.assertRaisesRegex(ValueError, "issued acquired case"):
            cases._run_engine(binding=self.binding, case_id="C", company_id="ACME", target=synthetic, baselines=(),
                              t_eval=synthetic.available_at, extraction_store=self.extractions, processed_at=utc(2026, 10, 5),
                              partition=cases.EvaluationPartition.VALIDATION,
                              evidence_provenance=cases.CaseEvidenceProvenance.GENUINE_HISTORICAL, acquired=None)
        self.collect()
        acquired = acquired_case_documents(binding=self.binding, store=self.acquisition, company_id="ACME", slot_number=1)
        swapped = dataclasses.replace(acquired.target.document, text=synthetic.text)
        with self.assertRaisesRegex(ValueError, "exactly the documents"):
            cases._run_engine(binding=self.binding, case_id="C", company_id="ACME", target=swapped,
                              baselines=tuple(b.document for b in acquired.baselines), t_eval=acquired.t_eval,
                              extraction_store=self.extractions, processed_at=utc(2026, 10, 5),
                              partition=cases.EvaluationPartition.VALIDATION,
                              evidence_provenance=cases.CaseEvidenceProvenance.GENUINE_HISTORICAL, acquired=acquired)

    def test_primary_acquisition_runs_only_under_the_frozen_plan(self):
        with mock.patch.object(p4, "acquisition_plans", _FROZEN_PLANS), mock.patch.object(p4, "PREREGISTERED_AT", T4):
            frozen = sorted(p4.acquisition_plans().items())[0][1]
            shifted = dataclasses.replace(frozen, window_start=frozen.window_start - dt.timedelta(days=365))
            for name, plan, reason in (("an invented company", PLAN, "not a company of the frozen"),
                                       ("a frozen company with an earlier window", shifted, "only under its frozen acquisition plan")):
                with self.subTest(plan=name), network(self.edgar.get) as requested, self.assertRaisesRegex(ValueError, reason):
                    capture_metadata(binding=self.binding, plan=plan, store=self.acquisition)
                self.assertEqual(requested, [])
        variants = {
            "another CIK": dataclasses.replace(PLAN, issuer_cik=CIK + 1),
            "an earlier window": dataclasses.replace(PLAN, window_start=PLAN.window_start - dt.timedelta(days=365)),
            "more slots": dataclasses.replace(PLAN, documents_per_company=3),
            "fewer baselines": dataclasses.replace(PLAN, baseline_count=1),
        }
        steps = (
            ("capture_metadata", lambda plan: capture_metadata(binding=self.binding, plan=plan, store=self.acquisition)),
            ("record_slots", lambda plan: record_slots(binding=self.binding, plan=plan, store=self.acquisition,
                                                       recorded_at=dt.datetime.now(dt.timezone.utc))),
            ("record_baseline_selection", lambda plan: record_baseline_selection(binding=self.binding, plan=plan, store=self.acquisition,
                                                                                 slot_number=1)),
            ("capture_bodies", lambda plan: capture_bodies(binding=self.binding, plan=plan, store=self.acquisition)),
        )
        for (name, plan), (step, run) in ((v, s) for v in variants.items() for s in steps):
            with self.subTest(plan=name, step=step), network(self.edgar.get) as requested:
                with self.assertRaisesRegex(ValueError, "only under its frozen acquisition plan"):
                    run(plan)
                self.assertEqual(requested, [])
        self.assertEqual(self.acquisition.records(acquisition_stream(self.binding, "ACME")), ())

    def test_a_slot_or_announcement_not_under_the_frozen_plan_never_enters_a_primary_case(self):
        self.collect()
        acquired_case_documents(binding=self.binding, store=self.acquisition, company_id="ACME", slot_number=1)
        # The records were made under PLAN. Were the frozen plan different, none of them would qualify.
        for name, plan, reason in (
            ("another CIK", dataclasses.replace(PLAN, issuer_cik=CIK + 1), "frozen CIK"),
            ("a later window", dataclasses.replace(PLAN, window_start=utc(2025, 11, 1)), "not the frozen acquisition plan's slot"),
            ("one slot per company", dataclasses.replace(PLAN, documents_per_company=1), "not the frozen acquisition plan's slot"),
            ("a longer settle delay", dataclasses.replace(PLAN, settle_delay=dt.timedelta(days=400)), "frozen acquisition plan's slot"),
        ):
            slot_number = 2 if name == "one slot per company" else 1
            with self.subTest(frozen=name), mock.patch.object(p4, "acquisition_plans", lambda plan=plan: {"ACME": plan}):
                with self.assertRaisesRegex(AcquisitionChainError, reason):
                    acquired_case_documents(binding=self.binding, store=self.acquisition, company_id="ACME", slot_number=slot_number)
        with mock.patch.object(p4, "acquisition_plans", lambda: {}), self.assertRaisesRegex(AcquisitionChainError, "not a company"):
            acquired_case_documents(binding=self.binding, store=self.acquisition, company_id="ACME", slot_number=1)

    def test_an_unpublished_record_or_blob_breaks_the_chain(self):
        self.collect()
        for name, hidden in (("body capture", lambda rel: rel.endswith("BODY_CAPTURE.json")), ("blob", lambda rel: rel.startswith("blobs/"))):
            with self.subTest(hidden=name):
                view = RecordStore(self.acquisition.root, publisher=HidePublished(self.acquisition._publisher, hidden))
                with self.assertRaisesRegex(AcquisitionChainError, "not published"):
                    acquired_case_documents(binding=self.binding, store=view, company_id="ACME", slot_number=1)

    def test_a_body_not_matching_its_authorization_is_refused(self):
        self.collect(bodies=False)
        stream = acquisition_stream(self.binding, "ACME")
        slot_record, slot = load_slots(self.acquisition, "ACME", self.binding)[1]
        representation_url = next(f.exhibit_url("ex991.htm") for f in self.filings if f.accession == slot.announcement_id)
        forgeries = (
            ("a capture of another URL", dict(url="https://www.sec.gov/Archives/elsewhere.htm"), "fetched another URL"),
            ("a capture by another transport", dict(transport="0" * 64), "not made by the frozen transport"),
            ("text not derived from the bytes", dict(text_sha256="0" * 64), "no longer converts"),
        )
        for index, (name, change, reason) in enumerate(forgeries):
            with self.subTest(forgery=name):
                store = self.primary.durable_store(f"forged-{index}")
                self.collect(store=store, bodies=False)
                slot_record, slot = load_slots(store, "ACME", self.binding)[1]
                body = b"<p>ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter.</p>"
                with store.lease(stream):
                    sha = store.put_blob(body)
                    raw = captures_module.RawCapture(
                        kind=CaptureKind.EDGAR_EXHIBIT_BODY, url=change.get("url", representation_url), purpose="forged",
                        retrieved_at=dt.datetime.now(dt.timezone.utc), http_status=200, content_type="text/html", body_sha256=sha,
                        body_length=len(body), transport_component_id="CORPUS-V2-ACQUISITION-TRANSPORT",
                        transport_manifest_sha256=change.get("transport", self.binding.transport_identity),
                    )
                    # In-process forgery through the package-private writer: the chain check still refuses it.
                    capture_record = captures_module._append(store, self.binding, stream, "CAPTURE", raw.to_payload())
                    captures_module._append(store, self.binding, stream, "BODY_CAPTURE", {
                        "role": "TARGET", "selection_record_hash": slot_record.record_hash, "announcement_id": slot.announcement_id,
                        "representation_id": slot.body_representation_id, "source_type": "SEC_8K_ITEM_2_02_EXHIBIT",
                        "source_locator": representation_url, "available_at": slot.t_eval.isoformat(),
                        "capture_record_hash": capture_record.record_hash, "body_sha256": sha,
                        "text_sha256": change.get("text_sha256", hashlib.sha256(html_to_text(body, "text/html").encode()).hexdigest()),
                        "converter_id": CONVERTER_ID,
                    })
                    store.publish("forged body")
                with self.assertRaisesRegex(AcquisitionChainError, reason):
                    acquired_case_documents(binding=self.binding, store=store, company_id="ACME", slot_number=1)


class F10DurablePriceTests(_PrimaryTest):
    def _lock(self):
        ledger = LabelLedger(self.binding, primary_labeller_id="hemu9")
        return ledger.lock(utc(2026, 10, 1))

    def _prices(self, url):
        timestamps = [int(dt.datetime(2026, 9, d, 14, 30, tzinfo=dt.timezone.utc).timestamp()) for d in (28, 29, 30)]
        base = 500.0 if "/SPY?" in url else 100.0
        body = json.dumps({"chart": {"result": [{"timestamp": timestamps, "indicators": {"quote": [{"close": [base, base + 1, base + 2]}]}}],
                                     "error": None}}).encode()
        return TransportResponse(url=url, status=200, headers=(("content-type", "application/json"),), body=body,
                                 retrieved_at=dt.datetime.now(dt.timezone.utc))

    def test_a_published_post_lock_capture_through_the_frozen_transport_forms_a_bundle(self):
        lock, store = self._lock(), self.primary.durable_store("prices-published")
        with network(self._prices) as requested:
            records = [(s, capture_price_series(binding=self.binding, label_lock=lock, store=store, security_id=s, ticker=s,
                                                period1=1, period2=2)) for s in ("ACME", "SPY")]
        self.assertTrue(all(agent == PRICE_USER_AGENT for _, agent in requested))
        bundle = bundle_from_captures(binding=self.binding, label_lock=lock, store=store, captures=records,
                                      split_history_verified={"ACME": True, "SPY": True}, calendar=nyse_trading_calendar())
        self.assertEqual(len(bundle.observations), 6)
        self.assertTrue(all(r.payload["transport_manifest_sha256"] == self.binding.transport_identity for _, r in records))

    def test_a_local_post_lock_capture_is_refused_for_primary_results(self):
        lock = self._lock()
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, "durable"):
            capture_price_series(binding=self.binding, label_lock=lock, store=RecordStore(Path(directory)), security_id="ACME",
                                 ticker="ACME", period1=1, period2=2)
        local = RecordStore(self.primary.durable_store("prices-local").root, publisher=NeverPublishes())
        with network(self._prices), self.assertRaisesRegex(ValueError, "not durably published"):
            capture_price_series(binding=self.binding, label_lock=lock, store=local, security_id="ACME", ticker="ACME", period1=1, period2=2)
        record = local.records(price_stream(self.binding, lock))[-1]
        self.assertGreater(dt.datetime.fromisoformat(record.payload["retrieved_at"]), lock.locked_at)  # after the lock, yet local
        with self.assertRaisesRegex(ValueError, "not durably published"):
            bundle_from_captures(binding=self.binding, label_lock=lock, store=local, captures=[("ACME", record)],
                                 split_history_verified={"ACME": True}, calendar=nyse_trading_calendar())
        with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(ValueError, "durable"):
            bundle_from_captures(binding=self.binding, label_lock=lock, store=RecordStore(Path(directory)), captures=[("ACME", record)],
                                 split_history_verified={"ACME": True}, calendar=nyse_trading_calendar())

    def test_a_primary_price_capture_takes_no_caller_transport(self):
        lock = self._lock()
        with self.assertRaisesRegex(ValueError, "frozen transport"):
            capture_price_series(binding=self.binding, label_lock=lock, store=self.primary.durable_store("prices-x"),
                                 security_id="ACME", ticker="ACME", period1=1, period2=2, transport=HttpTransport())


class F11FrozenTransportTests(_PrimaryCollection):
    def test_primary_collection_uses_only_the_frozen_transport_and_records_its_identity(self):
        requested = self.collect()
        self.assertTrue(requested and all(agent == SEC_USER_AGENT for _, agent in requested))
        captured = [r for r in self.acquisition.records(acquisition_stream(self.binding, "ACME")) if r.kind == "CAPTURE"]
        self.assertTrue(captured)
        self.assertEqual({r.payload["transport_manifest_sha256"] for r in captured}, {self.binding.transport_identity})

    def test_no_caller_transport_is_accepted_for_primary_acquisition(self):
        for transport in (self.edgar, HttpTransport()):
            with self.subTest(transport=type(transport).__name__), self.assertRaisesRegex(ValueError, "frozen transport"):
                capture_metadata(binding=self.binding, plan=PLAN, store=self.acquisition, transport=transport)

    def test_no_caller_built_transport_can_make_a_primary_capture(self):
        class CopiedIdentity(FakeEdgarTransport):
            pass

        callers = (
            ("a fake copying the frozen identity",
             CopiedIdentity(self.filings, now=utc(2026, 10, 5), manifest_sha256=self.binding.transport_identity)),
            # The frozen class and code, but a caller's clock would forge retrieved_at.
            ("the frozen class with a forged clock", HttpTransport(clock=lambda: utc(2030, 1, 1))),
            ("the frozen class with another user agent", HttpTransport(user_agent="someone-else")),
        )
        stream = acquisition_stream(self.binding, "ACME")
        for name, transport in callers:
            with self.subTest(transport=name), network(self.edgar.get) as requested:
                with self.assertRaisesRegex(ValueError, "only the frozen HttpTransport"):
                    capture(binding=self.binding, store=self.acquisition, stream=stream, transport=transport,
                            kind=CaptureKind.EDGAR_SUBMISSIONS, url="https://data.sec.gov/submissions/CIK0001000001.json", purpose="x")
                self.assertEqual(requested, [])
        self.assertEqual(self.acquisition.records(stream), ())
        with network(self.edgar.get) as requested:
            with self.acquisition.lease(stream):
                record, raw, _ = capture(binding=self.binding, store=self.acquisition, stream=stream, transport=None,
                                         kind=CaptureKind.EDGAR_SUBMISSIONS, url="https://data.sec.gov/submissions/CIK0001000001.json",
                                         purpose="x")
        self.assertEqual([agent for _, agent in requested], [SEC_USER_AGENT])
        self.assertLess(abs(raw.retrieved_at - dt.datetime.now(dt.timezone.utc)), dt.timedelta(minutes=5))
        self.assertEqual(record.payload["transport_manifest_sha256"], self.binding.transport_identity)

    def test_changed_transport_code_never_produces_a_primary_capture(self):
        changed = type("Manifest", (), {"sha256": "0" * 64})()
        with mock.patch.object(captures_module, "transport_manifest", lambda: changed), network(self.edgar.get):
            with self.assertRaisesRegex(ValueError, "can never produce a primary capture"):
                capture_metadata(binding=self.binding, plan=PLAN, store=self.acquisition)
        self.assertEqual(self.acquisition.records(acquisition_stream(self.binding, "ACME")), ())

    def test_a_changed_transport_still_serves_non_primary_work(self):
        store = RecordStore(Path(self.primary.git.root / "non-primary"))
        stream = acquisition_stream(BINDING, "ACME")
        with store.lease(stream):
            record, raw, _ = capture(binding=BINDING, store=store, stream=stream, transport=self.edgar,
                                     kind=CaptureKind.EDGAR_SUBMISSIONS, url="https://data.sec.gov/submissions/CIK0001000001.json",
                                     purpose="x")
        self.assertEqual(raw.transport_manifest_sha256, self.edgar.manifest_sha256)
        self.assertNotEqual(raw.transport_manifest_sha256, self.binding.transport_identity)


if __name__ == "__main__":
    unittest.main()
