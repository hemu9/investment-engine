"""The Corpus V2 -003 extraction contract: content-addressed, idempotent,
single-call extraction with the frozen retry rule, and deterministic
validation. Every test uses a scripted fake provider; no live call."""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_003,
    AttemptStatus,
    ExtractionStatus,
    FailureKind,
    FileExtractionStore,
    InMemoryExtractionStore,
    ItemDisposition,
    ItemReason,
    ProviderOutcome,
    ProviderResult,
    content_sha256,
    extract_document,
    extraction_identity,
    structural_schema_violation,
    validate_extraction,
)
from investment_engine.point_in_time.documents import RawDocumentContent
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

DOCUMENT = (
    "ACME REPORTS FOURTH QUARTER RESULTS. Fourth quarter orders were up 12% year over year. "
    "Organic orders rose 9% in the quarter. Backlog was $37.2 billion at quarter end. "
    "Comparable sales increased 3.8% for the quarter. Full-year orders grew 7%. "
    "Local price was down 8% versus the year-ago period and down 3% sequentially."
)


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

    def __init__(self, *results):
        self._results = list(results)
        self.calls = []

    def call(self, request):
        self.calls.append(request)
        return self._results.pop(0) if self._results else _response([_item()])


class _Clock:
    def __init__(self):
        self.now = dt.datetime(2026, 10, 3, tzinfo=dt.timezone.utc)

    def __call__(self):
        self.now += dt.timedelta(seconds=1)
        return self.now


def _extract(provider, store, *, text=DOCUMENT, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_003):
    return extract_document(
        document_text=text, prompt=prompt, config=config, provider=provider, store=store, clock=_Clock(),
        sleep=lambda seconds: None,
    )


class NoDuplicateCallTests(unittest.TestCase):
    def test_identical_document_and_configuration_make_one_provider_call_across_runs(self):
        provider, store = FakeProvider(), InMemoryExtractionStore()
        first = _extract(provider, store)
        for _ in range(3):
            again = _extract(provider, store)
            self.assertTrue(again.reused_recorded_success)
            self.assertEqual(again.provider_calls_made, 0)
            self.assertEqual(again.succeeded_attempt, first.succeeded_attempt)
        self.assertEqual(len(provider.calls), 1)

    def test_reuse_survives_a_new_store_instance_over_the_same_directory(self):
        with tempfile.TemporaryDirectory() as root:
            provider = FakeProvider()
            _extract(provider, FileExtractionStore(Path(root)))
            again = _extract(provider, FileExtractionStore(Path(root)))
            self.assertTrue(again.reused_recorded_success)
            self.assertEqual(len(provider.calls), 1)

    def test_changed_document_content_causes_a_new_call(self):
        provider, store = FakeProvider(), InMemoryExtractionStore()
        first = _extract(provider, store)
        amended = _extract(provider, store, text=DOCUMENT + " (Corrected.)")
        self.assertNotEqual(first.identity, amended.identity)
        self.assertEqual(len(provider.calls), 2)
        self.assertEqual(store.successful(first.identity), first.succeeded_attempt)  # the original is untouched

    def test_identity_follows_content_not_document_id(self):
        # The same content under any document id is the same extraction; any edit is a new one.
        self.assertEqual(content_sha256(DOCUMENT), RawDocumentContent(DOCUMENT).content_hash())
        same = extraction_identity(document_content_sha256=content_sha256(DOCUMENT), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_003)
        edited = extraction_identity(document_content_sha256=content_sha256(DOCUMENT + " "), prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_003)
        self.assertNotEqual(same, edited)

    def test_changed_frozen_prompt_version_causes_a_new_call(self):
        provider, store = FakeProvider(), InMemoryExtractionStore()
        first = _extract(provider, store)
        new_prompt = dataclasses.replace(EXTRACTION_PROMPT_003, prompt_id="CORPUS-V2-EXTRACTION-PROMPT-003-V2")
        reworded = dataclasses.replace(EXTRACTION_PROMPT_003, system=EXTRACTION_PROMPT_003.system + "\n")
        second = _extract(provider, store, prompt=new_prompt)
        third = _extract(provider, store, prompt=reworded)
        self.assertEqual(len({first.identity, second.identity, third.identity}), 3)
        self.assertEqual(len(provider.calls), 3)

    def test_changed_model_or_output_affecting_parameter_causes_a_new_call(self):
        provider, store = FakeProvider(*[_response([_item()], model=m) for m in ("claude-opus-5-5", "claude-sonnet-5-5")]), InMemoryExtractionStore()
        base = _extract(provider, store)
        identities = {base.identity}
        for changed in (
            dataclasses.replace(EXTRACTOR_CONFIG_003, model_id="claude-sonnet-5-5"),
            dataclasses.replace(EXTRACTOR_CONFIG_003, max_tokens=8000),
            dataclasses.replace(EXTRACTOR_CONFIG_003, effort="medium"),
        ):
            identities.add(_extract(provider, store, config=changed).identity)
        self.assertEqual(len(identities), 4)
        self.assertEqual(len(provider.calls), 4)

    def test_the_retry_count_is_not_part_of_the_identity(self):
        # It never changes a response, so changing it must not re-extract.
        provider, store = FakeProvider(), InMemoryExtractionStore()
        _extract(provider, store)
        again = _extract(provider, store, config=dataclasses.replace(EXTRACTOR_CONFIG_003, max_attempts_per_run=5))
        self.assertTrue(again.reused_recorded_success)
        self.assertEqual(len(provider.calls), 1)

    def test_failed_or_invalid_prior_responses_are_retried_never_reused(self):
        transport = ProviderResult(outcome=ProviderOutcome.TRANSPORT_ERROR, error_message="APIConnectionError")
        provider = FakeProvider(transport, _response(None, text="not json"), _response(None, text='{"developments": 3}'))
        store = InMemoryExtractionStore()
        failed = _extract(provider, store)
        self.assertIs(failed.status, ExtractionStatus.EXTRACTION_FAILED)
        self.assertEqual(
            [a.failure_kind for a in failed.attempts_this_run],
            [FailureKind.TRANSPORT, FailureKind.NON_JSON, FailureKind.SCHEMA_VIOLATION],
        )
        self.assertIsNone(store.successful(failed.identity))
        retried = _extract(provider, store)  # a later run: no success recorded, so it calls again
        self.assertIs(retried.status, ExtractionStatus.SUCCEEDED)
        self.assertFalse(retried.reused_recorded_success)
        self.assertEqual(retried.succeeded_attempt.attempt_number, 4)
        self.assertEqual(len(store.attempts(failed.identity)), 4)  # every failure preserved
        self.assertEqual(len(provider.calls), 4)


class RetryRuleTests(unittest.TestCase):
    def test_retries_cover_only_transport_json_and_schema_failures(self):
        for result, kind in (
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=429), FailureKind.RATE_LIMITED),
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=529), FailureKind.SERVER_ERROR),
            (_response(None, stop_reason="refusal", text=""), FailureKind.REFUSAL),
        ):
            with self.subTest(kind=kind):
                provider = FakeProvider(result)
                outcome = _extract(provider, InMemoryExtractionStore())
                self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
                self.assertEqual(outcome.attempts_this_run[0].failure_kind, kind)
                self.assertEqual(len(provider.calls), 2)

    def test_a_rejected_request_or_substituted_model_is_not_retried(self):
        for result, kind in (
            (ProviderResult(outcome=ProviderOutcome.HTTP_ERROR, http_status=400), FailureKind.REQUEST_REJECTED),
            (_response([_item()], model="claude-opus-5"), FailureKind.MODEL_MISMATCH),
        ):
            with self.subTest(kind=kind):
                provider = FakeProvider(result)
                outcome = _extract(provider, InMemoryExtractionStore())
                self.assertIs(outcome.status, ExtractionStatus.EXTRACTION_FAILED)
                self.assertEqual([a.failure_kind for a in outcome.attempts_this_run], [kind])
                self.assertEqual(len(provider.calls), 1)

    def test_unfavourable_or_invalid_content_is_never_retried(self):
        # Structurally valid output with content that fails every check is still the one result.
        provider = FakeProvider(_response([_item(metric_type="REVENUE"), _item(quote="not in the document")]))
        outcome = _extract(provider, InMemoryExtractionStore())
        self.assertIs(outcome.status, ExtractionStatus.SUCCEEDED)
        self.assertEqual(len(provider.calls), 1)
        validated = validate_extraction(outcome.succeeded_attempt.parsed_output, DOCUMENT, identity=outcome.identity)
        self.assertEqual({i.disposition for i in validated.items}, {ItemDisposition.REJECTED})

    def test_attempts_are_immutable_and_a_success_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as root:
            store = FileExtractionStore(Path(root))
            outcome = _extract(FakeProvider(), store)
            replay = dataclasses.replace(outcome.succeeded_attempt, attempt_number=2)
            with self.assertRaisesRegex(ValueError, "never replaced"):
                store.add(replay)
            with self.assertRaises(ValueError):
                store.add(outcome.succeeded_attempt)  # out of order / duplicate number
            self.assertEqual(len(store.attempts(outcome.identity)), 1)

    def test_records_carry_raw_response_provenance_and_usage(self):
        outcome = _extract(FakeProvider(), InMemoryExtractionStore())
        attempt = outcome.succeeded_attempt
        self.assertIs(attempt.status, AttemptStatus.SUCCEEDED)
        self.assertEqual(attempt.raw_response["id"], "msg_test")
        self.assertEqual(attempt.usage, {"input_tokens": 1000, "output_tokens": 200})
        self.assertAlmostEqual(attempt.cost_estimate_usd, 1000 * 4e-6 + 200 * 20e-6)
        self.assertEqual(attempt.model_id, "claude-opus-5-5")
        self.assertEqual(attempt.document_content_sha256, content_sha256(DOCUMENT))
        self.assertEqual(attempt.prompt_sha256, EXTRACTION_PROMPT_003.prompt_sha256)

    def test_structural_schema_is_types_and_keys_only(self):
        self.assertIsNone(structural_schema_violation({"developments": [_item(metric_type="ANYTHING")]}))
        self.assertIsNotNone(structural_schema_violation({"developments": [_item(value="12")]}))
        self.assertIsNotNone(structural_schema_violation({"developments": [dict(_item(), extra=1)]}))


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
