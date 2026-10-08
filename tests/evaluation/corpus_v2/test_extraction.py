"""The Corpus V2 extraction contract (-004): content-addressed, single-call
extraction with one terminal outcome per identity, the frozen retry rule,
exclusive claims across threads and processes, and deterministic
validation. Every test uses a scripted fake provider; no live call."""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from investment_engine.evaluation.corpus_v2 import extraction as extraction_module
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_003,
    EXTRACTOR_CONFIG_004,
    AttemptStatus,
    ExtractionRunAborted,
    ExtractionStatus,
    FailureKind,
    ItemDisposition,
    ItemReason,
    ProviderOutcome,
    ProviderResult,
    RecordKind,
    content_sha256,
    declare_attempt_abandoned,
    extract_document,
    extraction_identity,
    extraction_stream,
    read_terminal_extraction,
    structural_schema_violation,
    validate_extraction,
)
from investment_engine.evaluation.corpus_v2.records import (
    ConcurrentWriterError,
    PublicationError,
    RecordIntegrityError,
    RecordStore,
    RecordStoreError,
)
from investment_engine.point_in_time.documents import RawDocumentContent

DOCUMENT = (
    "ACME REPORTS FOURTH QUARTER RESULTS. Fourth quarter orders were up 12% year over year. "
    "Organic orders rose 9% in the quarter. Backlog was $37.2 billion at quarter end. "
    "Comparable sales increased 3.8% for the quarter. Full-year orders grew 7%. "
    "Local price was down 8% versus the year-ago period and down 3% sequentially."
)
_REPO_ROOT = Path(__file__).resolve().parents[3]


def _item(**overrides):
    item = {
        "metric_type": "ORDERS", "value_kind": "RATE_OF_CHANGE", "unit": "PERCENT", "comparison_basis": "YOY",
        "period_scope": "QUARTER", "scope": "CONSOLIDATED", "stated_numeral": "12", "scale": "NONE", "value": 12,
        "direction": "INCREASE", "quote": "Fourth quarter orders were up 12% year over year.",
    }
    item.update(overrides)
    return item


def _response(items, *, model="claude-opus-5-5", stop_reason="end_turn", text=None):
    body = text if text is not None else json.dumps({"developments": items})
    return ProviderResult(
        outcome=ProviderOutcome.RESPONSE,
        raw_response={
            "id": "msg_test", "model": model, "stop_reason": stop_reason,
            "content": [{"type": "text", "text": body}],
            "usage": {"input_tokens": 1000, "output_tokens": 200},
        },
    )


class FakeProvider:
    provider_id = "fake-provider"

    def __init__(self, *results, delay=0.0):
        self._results = list(results)
        self._delay = delay
        self._lock = threading.Lock()
        self.calls = []

    def call(self, request):
        with self._lock:
            self.calls.append(request)
            result = self._results.pop(0) if self._results else _response([_item()])
        time.sleep(self._delay)
        return result


class _Clock:
    def __init__(self):
        self.now = dt.datetime(2026, 10, 3, tzinfo=dt.timezone.utc)
        self._lock = threading.Lock()

    def __call__(self):
        with self._lock:
            self.now += dt.timedelta(seconds=1)
            return self.now


class _StoreTest(unittest.TestCase):
    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._directory.cleanup)
        self.root = Path(self._directory.name) / "records"
        self.store = RecordStore(self.root)
        self.sleeps = []

    def _extract(self, provider, store=None, *, text=DOCUMENT, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004):
        return extract_document(
            document_text=text, prompt=prompt, config=config, provider=provider, store=store or self.store, clock=_Clock(),
            sleep=self.sleeps.append,
        )

    def _kinds(self, identity, store=None):
        return [r.kind for r in (store or self.store).records(extraction_stream(identity))]


class IdentityTests(_StoreTest):
    def test_identity_follows_content_not_document_id(self):
        # The same content under any document id is the same extraction; any edit is a new one.
        self.assertEqual(content_sha256(DOCUMENT), RawDocumentContent(DOCUMENT).content_hash())
        same = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        edited = extraction_identity(document_content_sha256=content_sha256(DOCUMENT + " "), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        self.assertNotEqual(same, edited)

    def test_changed_content_prompt_model_or_parameter_is_a_new_identity_and_a_new_call(self):
        provider = FakeProvider(*[_response([_item()], model=m) for m in ("claude-opus-5-5",) * 4 + ("claude-sonnet-5-5",)])
        base = self._extract(provider)
        variants = [
            self._extract(provider, text=DOCUMENT + " (Corrected.)"),
            self._extract(provider, prompt=dataclasses.replace(EXTRACTION_PROMPT_003, prompt_id="CORPUS-V2-EXTRACTION-PROMPT-003-V2")),
            self._extract(provider, prompt=dataclasses.replace(EXTRACTION_PROMPT_003, system=EXTRACTION_PROMPT_003.system + "\n")),
            self._extract(provider, config=dataclasses.replace(EXTRACTOR_CONFIG_004, max_tokens=8000)),
            self._extract(provider, config=dataclasses.replace(EXTRACTOR_CONFIG_004, model_id="claude-sonnet-5-5")),
            self._extract(provider, config=dataclasses.replace(EXTRACTOR_CONFIG_004, effort="medium")),
        ]
        self.assertEqual(len({base.identity, *(v.identity for v in variants)}), 7)
        self.assertEqual(len(provider.calls), 7)
        # The original is untouched by every later identity.
        self.assertEqual(read_terminal_extraction(self.store, base.identity).terminal_record, base.terminal_record)

    def test_the_attempt_budget_is_not_part_of_the_identity(self):
        provider = FakeProvider()
        first = self._extract(provider)
        again = self._extract(provider, config=dataclasses.replace(EXTRACTOR_CONFIG_004, max_attempts=5))
        self.assertEqual(first.identity, again.identity)
        self.assertTrue(again.replayed_terminal)
        self.assertEqual(len(provider.calls), 1)


class TerminalPolicyTests(_StoreTest):
    """F4: the first completed run is terminal; later runs replay it."""

    def test_a_success_is_replayed_with_zero_calls(self):
        provider = FakeProvider()
        first = self._extract(provider)
        for _ in range(3):
            again = self._extract(provider)
            self.assertTrue(again.replayed_terminal)
            self.assertEqual(again.provider_calls_made, 0)
            self.assertEqual(again.terminal_record, first.terminal_record)
            self.assertEqual(again.succeeded_attempt, first.succeeded_attempt)
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(self._kinds(first.identity), ["ATTEMPT_STARTED", "ATTEMPT_FINISHED", "TERMINAL"])

    def test_replay_survives_a_new_store_instance_over_the_same_records(self):
        provider = FakeProvider()
        self._extract(provider)
        again = self._extract(provider, store=RecordStore(self.root))
        self.assertTrue(again.replayed_terminal)
        self.assertEqual(len(provider.calls), 1)

    def test_a_terminal_failure_after_the_budget_is_replayed_with_zero_calls(self):
        transport = ProviderResult(outcome=ProviderOutcome.TRANSPORT_ERROR, error_message="APIReadTimeout")
        provider = FakeProvider(transport, _response(None, text="not json"), _response(None, text='{"developments": 3}'))
        failed = self._extract(provider)
        self.assertIs(failed.status, ExtractionStatus.EXTRACTION_FAILED)
        self.assertEqual([a.failure_kind for a in failed.attempts_this_run],
                         [FailureKind.TRANSPORT, FailureKind.NON_JSON, FailureKind.SCHEMA_VIOLATION])
        self.assertEqual(failed.terminal_record.payload["reason"], "ATTEMPT_BUDGET_EXHAUSTED")
        self.assertEqual(self.sleeps, [30.0, 120.0])  # the frozen backoff
        for _ in range(2):
            replay = self._extract(provider)
            self.assertIs(replay.status, ExtractionStatus.EXTRACTION_FAILED)
            self.assertTrue(replay.replayed_terminal)
            self.assertEqual(replay.provider_calls_made, 0)
        self.assertEqual(len(provider.calls), 3)
        self.assertIsNone(read_terminal_extraction(self.store, failed.identity).succeeded_attempt)

    def test_a_non_retryable_failure_is_terminal_at_once_and_replayed(self):
        provider = FakeProvider(ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=400))
        failed = self._extract(provider)
        self.assertEqual(failed.terminal_record.payload["reason"], "NON_RETRYABLE_FAILURE")
        self.assertEqual(self._extract(provider).provider_calls_made, 0)
        self.assertEqual(len(provider.calls), 1)

    def test_the_budget_is_counted_across_an_interrupted_run(self):
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        stream = extraction_stream(identity)
        with self.store.lease(stream):  # a process of this store started attempt 1 and died
            self.store.append(stream, "ATTEMPT_STARTED", {"identity": identity, "attempt_number": 1}, capability=extraction_module._CAPABILITY)
        transport = ProviderResult(outcome=ProviderOutcome.TRANSPORT_ERROR, error_message="APIReadTimeout")
        provider = FakeProvider(transport, transport, transport)
        failed = self._extract(provider)
        self.assertEqual(len(provider.calls), 2)  # the abandoned attempt used one of the three
        self.assertEqual(self._kinds(identity), [
            "ATTEMPT_STARTED", "ATTEMPT_ABANDONED", "ATTEMPT_STARTED", "ATTEMPT_FINISHED", "ATTEMPT_STARTED",
            "ATTEMPT_FINISHED", "TERMINAL",
        ])
        self.assertIs(failed.status, ExtractionStatus.EXTRACTION_FAILED)

    def test_an_operator_error_aborts_the_run_without_consuming_the_budget(self):
        provider = FakeProvider(ProviderResult(outcome=ProviderOutcome.NOT_SENT, http_status=401, error_message="AuthenticationError"))
        with self.assertRaises(ExtractionRunAborted):
            self._extract(provider)
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        self.assertIsNone(read_terminal_extraction(self.store, identity))
        transport = ProviderResult(outcome=ProviderOutcome.TRANSPORT_ERROR, error_message="APIReadTimeout")
        provider = FakeProvider(transport, transport, transport)
        failed = self._extract(provider)
        self.assertEqual(len(provider.calls), 3)  # the full budget remained
        self.assertEqual([a.attempt_number for a in failed.attempts_this_run], [2, 3, 4])

    def test_an_open_attempt_from_another_host_stops_the_run_until_resolved(self):
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        other_host = RecordStore(self.root)
        other_host.host_id = "another-host"
        stream = extraction_stream(identity)
        with other_host.lease(stream):
            other_host.append(stream, "ATTEMPT_STARTED", {"identity": identity, "attempt_number": 1}, capability=extraction_module._CAPABILITY)
        provider = FakeProvider()
        with self.assertRaises(ConcurrentWriterError):
            self._extract(provider)
        self.assertEqual(len(provider.calls), 0)
        declare_attempt_abandoned(store=self.store, identity=identity, attempt_number=1, operator="hemu9",
                                  evidence="that workstation was decommissioned before finishing")
        outcome = self._extract(provider)
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
        self.assertEqual(outcome.succeeded_attempt.attempt_number, 2)

    def test_no_call_is_made_when_the_start_cannot_be_published(self):
        class FailingPublisher:
            def sync(self):
                pass

            def publish(self, message):
                raise PublicationError("remote unreachable")

        store = RecordStore(self.root, publisher=FailingPublisher())
        provider = FakeProvider()
        with self.assertRaises(ExtractionRunAborted):
            self._extract(provider, store=store)
        self.assertEqual(len(provider.calls), 0)
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        self.assertEqual(self._kinds(identity), ["ATTEMPT_STARTED", "ATTEMPT_NOT_SENT"])


class ConcurrencyTests(_StoreTest):
    """F3: one provider-call owner per identity, across threads and processes."""

    def test_two_threads_racing_on_one_identity_make_one_call(self):
        provider = FakeProvider(delay=0.5)
        barrier = threading.Barrier(2)
        outcomes = []

        def race():
            barrier.wait()
            outcomes.append(self._extract(provider, store=RecordStore(self.root)))

        threads = [threading.Thread(target=race) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(provider.calls), 1)
        self.assertEqual(sorted(o.provider_calls_made for o in outcomes), [0, 1])
        self.assertEqual(sorted(o.replayed_terminal for o in outcomes), [False, True])
        self.assertEqual(len({o.terminal_record.record_hash for o in outcomes}), 1)

    def test_two_processes_racing_on_one_identity_make_one_call(self):
        calls_file = Path(self._directory.name) / "calls.txt"
        start_at = time.time() + 1.5
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(_REPO_ROOT / "src"), str(_REPO_ROOT)]))
        results = [Path(self._directory.name) / f"result-{i}.json" for i in range(2)]
        processes = [
            subprocess.Popen(
                [sys.executable, "-m", "tests.evaluation.corpus_v2.concurrency_worker", str(self.root), str(calls_file), str(result), str(start_at)],
                env=env, cwd=str(_REPO_ROOT),
            )
            for result in results
        ]
        for process in processes:
            self.assertEqual(process.wait(timeout=60), 0)
        self.assertEqual(len(calls_file.read_text().splitlines()), 1)
        outcomes = [json.loads(r.read_text()) for r in results]
        self.assertEqual(sorted(o["provider_calls_made"] for o in outcomes), [0, 1])
        self.assertEqual(len({o["terminal_record_hash"] for o in outcomes}), 1)
        self.assertTrue(all(o["status"] == "SUCCEEDED" for o in outcomes))


class RecordAndProvenanceTests(_StoreTest):
    def test_records_carry_the_request_raw_response_provenance_and_usage(self):
        outcome = self._extract(FakeProvider())
        attempt = outcome.succeeded_attempt
        self.assertIs(attempt.status, AttemptStatus.SUCCEEDED)
        self.assertEqual(attempt.raw_response["id"], "msg_test")
        self.assertEqual(attempt.usage, {"input_tokens": 1000, "output_tokens": 200})
        self.assertAlmostEqual(attempt.cost_estimate_usd, 1000 * 4e-6 + 200 * 20e-6)
        self.assertEqual((attempt.model_id, attempt.document_content_sha256, attempt.prompt_sha256),
                         ("claude-opus-5-5", content_sha256(DOCUMENT), EXTRACTION_PROMPT_003.prompt_sha256))
        started = self.store.records(extraction_stream(outcome.identity))[0]
        self.assertEqual(started.kind, "ATTEMPT_STARTED")
        self.assertEqual(len(started.payload["request_sha256"]), 64)
        self.assertEqual(outcome.terminal_record.payload["succeeded_attempt_record_hash"], outcome.succeeded_attempt_record.record_hash)

    def test_a_fabricated_extraction_record_cannot_be_written_through_the_store(self):
        identity = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
        stream = extraction_stream(identity)
        with self.store.lease(stream):
            with self.assertRaises(RecordStoreError):
                self.store.append(stream, "TERMINAL", {"identity": identity, "status": "SUCCEEDED"})

    def test_an_edited_record_breaks_the_chain_and_cannot_be_read(self):
        outcome = self._extract(FakeProvider())
        finished = self.store.record_path(outcome.succeeded_attempt_record)
        data = json.loads(finished.read_text())
        data["payload"]["attempt"]["parsed_output"]["developments"][0]["value"] = 99
        finished.write_text(json.dumps(data))
        with self.assertRaises(RecordIntegrityError):
            read_terminal_extraction(self.store, outcome.identity)
        with self.assertRaises(RecordIntegrityError):
            self._extract(FakeProvider())


class RetryRuleTests(_StoreTest):
    def test_retries_cover_only_transport_json_and_schema_failures(self):
        for result, kind in (
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=429), FailureKind.RATE_LIMITED),
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=529), FailureKind.SERVER_ERROR),
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=408), FailureKind.SERVER_ERROR),
            (_response(None, stop_reason="refusal", text=""), FailureKind.REFUSAL),
        ):
            with self.subTest(kind=kind):
                store = RecordStore(Path(self._directory.name) / kind.value / str(result.http_status))
                provider = FakeProvider(result)
                outcome = self._extract(provider, store=store)
                self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
                self.assertEqual(outcome.attempts_this_run[0].failure_kind, kind)
                self.assertEqual(len(provider.calls), 2)

    def test_a_rejected_request_or_substituted_model_is_not_retried(self):
        for result, kind in (
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=400), FailureKind.REQUEST_REJECTED),
            (_response([_item()], model="claude-opus-5"), FailureKind.MODEL_MISMATCH),
        ):
            with self.subTest(kind=kind):
                store = RecordStore(Path(self._directory.name) / kind.value)
                provider = FakeProvider(result)
                outcome = self._extract(provider, store=store)
                self.assertIs(outcome.status, ExtractionStatus.EXTRACTION_FAILED)
                self.assertEqual([a.failure_kind for a in outcome.attempts_this_run], [kind])
                self.assertEqual(len(provider.calls), 1)

    def test_unfavourable_or_invalid_content_is_never_retried(self):
        # Structurally valid output with content that fails every check is still the one result.
        provider = FakeProvider(_response([_item(metric_type="REVENUE"), _item(quote="not in the document")]))
        outcome = self._extract(provider)
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
        self.assertEqual(len(provider.calls), 1)
        validated = validate_extraction(outcome.succeeded_attempt.parsed_output, DOCUMENT, identity=outcome.identity)
        self.assertEqual({i.disposition for i in validated.items}, {ItemDisposition.REJECTED})

    def test_structural_schema_is_types_and_keys_only(self):
        self.assertIsNone(structural_schema_violation({"developments": [_item(metric_type="ANYTHING")]}))
        self.assertIsNotNone(structural_schema_violation({"developments": [_item(value="12")]}))
        self.assertIsNotNone(structural_schema_violation({"developments": [dict(_item(), extra=1)]}))

    def test_the_003_extractor_is_preserved_verbatim(self):
        self.assertEqual((EXTRACTOR_CONFIG_003.model_id, EXTRACTOR_CONFIG_003.max_tokens, EXTRACTOR_CONFIG_003.effort,
                          EXTRACTOR_CONFIG_003.max_attempts), ("claude-opus-5-5", 16000, "high", 3))


class ValidationTests(unittest.TestCase):
    def _validate(self, *items):
        return validate_extraction({"developments": list(items)}, DOCUMENT, identity="ID")

    def _single(self, item):
        return self._validate(item).items[0]

    def test_the_first_canonical_form_present_is_materialized_once_per_metric(self):
        result = self._validate(
            _item(),  # ORDERS RATE YOY QUARTER +12
            _item(comparison_basis="YOY_ORGANIC", stated_numeral="9", value=9, quote="Organic orders rose 9% in the quarter."),
            _item(period_scope="FULL_YEAR", stated_numeral="7", value=7, quote="Full-year orders grew 7%."),
        )
        self.assertEqual([i.reason for i in result.items], [
            ItemReason.CANONICAL_FORM_SELECTED, ItemReason.LOWER_PRECEDENCE_FORM, ItemReason.NON_QUARTER_PERIOD,
        ])
        (development,) = result.developments
        self.assertEqual((development["metric_type"], development["value"], development["comparison_basis"]), ("ORDERS", 12, "YOY"))
        self.assertEqual((development["value_kind"], development["period_scope"]), ("RATE_OF_CHANGE", "QUARTER"))

    def test_levels_carry_no_direction_and_are_scaled_deterministically(self):
        backlog = _item(
            metric_type="BACKLOG", value_kind="STOCK_LEVEL", unit="USD", comparison_basis="NONE", period_scope="POINT_IN_TIME",
            stated_numeral="37.2", scale="BILLION", value=37.2e9, direction=None,
            quote="Backlog was $37.2 billion at quarter end.",
        )
        self.assertIs(self._single(backlog).disposition, ItemDisposition.MATERIALIZED)
        self.assertEqual(self._single(dict(backlog, direction="INCREASE")).reason, ItemReason.DIRECTION_INCONSISTENT)
        self.assertEqual(self._single(dict(backlog, scale="NONE", value=37.2)).reason, ItemReason.SCALE_MISMATCH)
        self.assertEqual(self._single(dict(backlog, value=37.2e6)).reason, ItemReason.VALUE_MISMATCH)

    def test_rate_direction_must_match_the_sign(self):
        price = _item(
            metric_type="PRICING", stated_numeral="8", value=-8, direction="DECREASE",
            quote="Local price was down 8% versus the year-ago period and down 3% sequentially.",
        )
        self.assertIs(self._single(price).disposition, ItemDisposition.MATERIALIZED)
        self.assertEqual(self._single(dict(price, direction="INCREASE")).reason, ItemReason.DIRECTION_INCONSISTENT)

    def test_each_deterministic_check_rejects_with_its_own_reason(self):
        cases = (
            (dict(metric_type="REVENUE"), ItemReason.UNSUPPORTED_METRIC_TYPE),
            (dict(comparison_basis="yoy"), ItemReason.INVALID_VOCABULARY),
            (dict(unit="USD"), ItemReason.INVALID_SEMANTIC_COMBINATION),
            (dict(unit="PERCENTAGE_POINTS"), ItemReason.INVALID_SEMANTIC_COMBINATION),
            (dict(scope="SEGMENT"), ItemReason.NOT_CONSOLIDATED),
            (dict(quote="orders were up 12 percent"), ItemReason.QUOTE_NOT_VERIFIED),
            (dict(stated_numeral="+12"), ItemReason.INVALID_NUMERAL),
            (dict(stated_numeral="13", value=13), ItemReason.NUMERAL_NOT_IN_QUOTE),
            (dict(scale="MILLION", value=12e6), ItemReason.SCALE_MISMATCH),
            (dict(value=11.9), ItemReason.VALUE_MISMATCH),
            (dict(direction=None), ItemReason.DIRECTION_INCONSISTENT),
        )
        for overrides, reason in cases:
            with self.subTest(reason=reason):
                result = self._single(_item(**overrides))
                self.assertIs(result.disposition, ItemDisposition.REJECTED)
                self.assertIs(result.reason, reason)

    def test_conflicting_values_at_the_selected_form_materialize_nothing(self):
        result = self._validate(
            _item(),
            _item(stated_numeral="9", value=9, quote="Organic orders rose 9% in the quarter."),  # mislabelled as YOY
        )
        self.assertEqual({i.reason for i in result.items}, {ItemReason.CONFLICTING_CANONICAL_VALUES})
        self.assertEqual(result.developments, ())

    def test_claim_only_types_are_preserved_never_materialized(self):
        guidance = _item(metric_type="GUIDANCE")
        self.assertIs(self._single(guidance).disposition, ItemDisposition.CLAIM_ONLY)
        self.assertEqual(self._validate(guidance).developments, ())

    def test_a_percent_value_needs_a_percent_cue(self):
        text = "Orders were up 12 year over year."
        result = validate_extraction(
            {"developments": [_item(quote=text)]}, text, identity="ID",
        ).items[0]
        self.assertIs(result.reason, ItemReason.UNIT_CUE_MISSING)


if __name__ == "__main__":
    unittest.main()
