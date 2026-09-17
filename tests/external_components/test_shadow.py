"""Tests for investment_engine.external_components.shadow.

Covers Phase 0.5 required behavior #3: a shadow comparison preserves
disagreements instead of averaging them away.

Plus the Phase 0.5 review's points 3, 4, 5:
  - rates over zero observations are None, never a fabricated 0.0
  - missingness (ResponseStatus.MISSING) is distinct from provider errors
  - the reference-vs-candidate flag asymmetry is named candidate_only_flag_rate,
    not false_change_rate, since the reference is not ground truth
"""

from __future__ import annotations

import unittest

from investment_engine.external_components.contracts import (
    ComponentRequest,
    ContractPayload,
    ContractSchema,
    ResponseStatus,
)
from investment_engine.external_components.errors import (
    ContractViolationError,
    MethodologyLeakageError,
)
from investment_engine.external_components.shadow import ShadowComparator
from tests.external_components.fakes import FakeAdapter, RawUnwrappedClient


class ShadowComparatorConstructionTests(unittest.TestCase):
    def test_rejects_non_adapter_reference_or_candidate(self) -> None:
        with self.assertRaises(ContractViolationError):
            ShadowComparator("demo", RawUnwrappedClient(), FakeAdapter("cand"))  # type: ignore[arg-type]
        with self.assertRaises(ContractViolationError):
            ShadowComparator("demo", FakeAdapter("ref"), RawUnwrappedClient())  # type: ignore[arg-type]


class ShadowComparatorCompareTests(unittest.TestCase):
    def test_disagreements_are_preserved_not_averaged_away(self) -> None:
        reference = FakeAdapter("ref", native_fn=lambda req: {"value": req.payload["n"]})
        candidate = FakeAdapter(
            "cand",
            native_fn=lambda req: {"value": req.payload["n"] + (1 if req.payload["n"] == 2 else 0)},
        )
        requests = [ComponentRequest("noop", {"n": n}) for n in range(5)]

        comparator = ShadowComparator("demo", reference, candidate)
        result = comparator.compare(requests)

        self.assertEqual(result.total, 5)
        self.assertAlmostEqual(result.disagreement_rate, 1 / 5)
        self.assertAlmostEqual(result.provider_disagreement_rate, result.disagreement_rate)
        self.assertEqual(len(result.disagreements), 1)
        self.assertEqual(result.disagreements[0].request.payload["n"], 2)
        self.assertFalse(result.disagreements[0].agree)

    def test_errors_are_counted_and_kept_out_of_disagreement_denominator(self) -> None:
        reference = FakeAdapter("ref", native={"value": 1})
        candidate = FakeAdapter("cand", raise_on_fetch=RuntimeError("provider down"))
        requests = [ComponentRequest("noop", {"n": 1})]

        comparator = ShadowComparator("demo", reference, candidate)
        result = comparator.compare(requests)

        self.assertEqual(result.error_rate, 1.0)
        self.assertEqual(len(result.comparable_records), 0)
        # no comparable records -> unknown, not a fabricated agreement:
        self.assertIsNone(result.disagreement_rate)
        self.assertIsNone(result.records[0].agree)
        self.assertIn("provider down", result.records[0].candidate_error or "")
        # candidate never successfully responded -> missingness undeterminable:
        self.assertIsNone(result.missingness_rate)

    def test_empty_comparison_returns_none_everywhere_not_zero(self) -> None:
        reference = FakeAdapter("ref")
        candidate = FakeAdapter("cand")
        comparator = ShadowComparator("demo", reference, candidate)
        result = comparator.compare([])

        self.assertEqual(result.total, 0)
        self.assertIsNone(result.error_rate)
        self.assertIsNone(result.missingness_rate)
        self.assertIsNone(result.disagreement_rate)
        self.assertIsNone(result.provider_disagreement_rate)
        self.assertIsNone(result.candidate_only_flag_rate)

    def test_missingness_is_distinct_from_error(self) -> None:
        # The candidate succeeds (no exception) on every call, but its
        # translate() explicitly reports MISSING for one of two requests —
        # this must show up as missingness, not as an error.
        reference = FakeAdapter("ref", native={"value": 1})

        def candidate_native(request: ComponentRequest):
            return None if request.payload["n"] == 1 else {"value": 1}

        candidate = FakeAdapter("cand", native_fn=candidate_native)
        requests = [ComponentRequest("noop", {"n": n}) for n in (1, 2)]

        comparator = ShadowComparator("demo", reference, candidate)
        result = comparator.compare(requests)

        self.assertEqual(result.error_rate, 0.0)  # no exceptions anywhere
        self.assertEqual(result.missingness_rate, 0.5)  # 1 of 2 candidate calls was MISSING
        missing_record = next(r for r in result.records if r.request.payload["n"] == 1)
        self.assertIsNone(missing_record.candidate_error)
        self.assertEqual(missing_record.candidate_response.status, ResponseStatus.MISSING)  # type: ignore[union-attr]
        # MISSING vs. OK counts as disagreement, not silently ignored:
        self.assertFalse(missing_record.agree)

    def test_latency_is_captured_per_side(self) -> None:
        reference = FakeAdapter("ref", native={"value": 1})
        candidate = FakeAdapter("cand", native={"value": 1})
        comparator = ShadowComparator("demo", reference, candidate)
        result = comparator.compare([ComponentRequest("noop", {"n": 1})])
        record = result.records[0]
        self.assertIsNotNone(record.reference_latency_ms)
        self.assertIsNotNone(record.candidate_latency_ms)
        self.assertIsNotNone(result.average_latency_ms["reference"])
        self.assertIsNotNone(result.average_latency_ms["candidate"])

    def test_candidate_only_flag_rate_is_none_when_no_flag_fn_supplied(self) -> None:
        reference = FakeAdapter("ref", native={"value": 1})
        candidate = FakeAdapter("cand", native={"value": 1})
        comparator = ShadowComparator("demo", reference, candidate)
        result = comparator.compare([ComponentRequest("noop", {"n": 1})])
        self.assertIsNone(result.candidate_only_flag_rate)

    def test_candidate_only_flag_rate_computed_when_flag_fn_supplied(self) -> None:
        reference = FakeAdapter("ref", native={"value": 1, "flag": False})
        candidate = FakeAdapter("cand", native={"value": 1, "flag": True})
        comparator = ShadowComparator(
            "demo", reference, candidate, flag_fn=lambda resp: bool(resp.payload.fields["flag"])
        )
        result = comparator.compare([ComponentRequest("noop", {})])
        self.assertEqual(result.candidate_only_flag_rate, 1.0)

    def test_contract_violation_in_shadow_comparison_is_not_swallowed_as_an_error(self) -> None:
        reference = FakeAdapter("ref", native={"value": 1})
        leaky_candidate = FakeAdapter("cand", native={"value": 1, "materiality": "HIGH"})
        comparator = ShadowComparator("demo", reference, leaky_candidate)
        with self.assertRaises(ContractViolationError):
            # rejected by the schema allowlist before methodology-leakage
            # scanning even runs, since "materiality" isn't a declared
            # field of DEMO_SCHEMA — and this must propagate, not be
            # folded into candidate_error like an ordinary provider failure.
            comparator.compare([ComponentRequest("noop", {})])

    def test_methodology_leakage_in_shadow_comparison_is_not_swallowed_as_an_error(self) -> None:
        # A schema permissive enough to let a reserved key through nested
        # inside an allowed field — the defense-in-depth scan must still
        # catch it, and ShadowComparator must not swallow that as an
        # ordinary per-request error either.
        permissive_schema = ContractSchema(
            schema_id="permissive", schema_version="1", allowed_fields=frozenset({"nested"})
        )
        reference = FakeAdapter(
            "ref",
            native={"nested": {}},
            translate_fn=lambda native: ContractPayload(schema=permissive_schema, fields=native),
        )
        leaky_candidate = FakeAdapter(
            "cand",
            native={"nested": {"materiality": "HIGH"}},
            translate_fn=lambda native: ContractPayload(schema=permissive_schema, fields=native),
        )
        comparator = ShadowComparator("demo", reference, leaky_candidate)
        with self.assertRaises(MethodologyLeakageError):
            comparator.compare([ComponentRequest("noop", {})])


if __name__ == "__main__":
    unittest.main()
