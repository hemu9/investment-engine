"""An observation's own typed comparison semantics -- unit and comparison
basis, as a document-derived fact states them -- gate comparability exactly
like its `MetricDefinition` does (independent audit M3, docs/ENGINE_SPEC.md
§19 "No fake comparison"): two floats are never an ordinary comparable pair
merely because both are numbers under one `metric_id`.

Semantics are supplied here by a plain lookup keyed by observation_id; in
production they come from the persisted `DocumentDerivedMetricFact`
(`research.document_derived_facts.comparison_semantics_lookup`)."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeDiscoveryEngine,
    ChangeFamily,
    ComparabilityStatus,
    MaterialityStatus,
    ObservationComparisonSemantics,
    comparison_semantics_compatibility,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation

_YOY = ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YoY")
_SEQUENTIAL = ObservationComparisonSemantics(unit="PERCENT", comparison_basis="sequential (QoQ)")
_YOY_POINTS = ObservationComparisonSemantics(unit="PERCENTAGE_POINTS", comparison_basis="YoY")
_UNSTATED_BASIS = ObservationComparisonSemantics(unit="PERCENT", comparison_basis=None)


def _scenario(prior, current):
    """`prior`/`current`: one `(observation_id, value, semantics)` per
    corroborating claim of that period (`semantics=None` = definition-
    governed). Returns the candidate the engine produces for the current period."""
    bundle = new_engine_bundle()
    add_definition(bundle["definitions"], "PRICING", unit="PERCENT", publicly_available_at=utc(2025, 1, 1))
    semantics_by_id = {}
    for effective_at, available_at, claims in ((utc(2025, 3, 31), utc(2025, 4, 1), prior), (utc(2025, 6, 30), utc(2025, 7, 1), current)):
        for observation_id, value, semantics in claims:
            bundle["documents"].add(make_document(
                f"DOC-{observation_id}", f"filing {observation_id}", publicly_available_at=available_at,
                ingested_at=available_at, recorded_at=available_at,
            ))
            bundle["observations"].add(make_fact_observation(
                observation_id, "PRICING", "COMPANY-1", value, effective_at=effective_at, publicly_available_at=available_at,
                ingested_at=available_at, recorded_at=available_at, source_id=f"DOC-{observation_id}",
            ))
            semantics_by_id[observation_id] = semantics
    engine = ChangeDiscoveryEngine(
        observations=bundle["observations"], definitions=bundle["definitions"], documents=bundle["documents"],
        data_health=bundle["data_health"], candidates=bundle["candidates"], rejections=bundle["rejections"],
        methodology_version="phase2-methodology-v0", run_id="run-0001",
        comparison_semantics=lambda observation: semantics_by_id[observation.observation_id],
    )
    return engine.evaluate(
        company_id="COMPANY-1", security_id="SEC-1", metric_id="PRICING", change_family=ChangeFamily.PRICING, as_of=utc(2025, 7, 2),
    )


class CompatibilityRuleTests(unittest.TestCase):
    def test_only_identical_complete_semantics_or_two_definition_governed_sides_match(self) -> None:
        cases = (
            (None, None, "MATCH"),
            (_YOY, ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YoY"), "MATCH"),
            (_YOY, _SEQUENTIAL, "MISMATCH"),  # year-over-year vs sequential
            (_YOY, _YOY_POINTS, "MISMATCH"),  # percent vs percentage points
            (_YOY, None, "UNKNOWN"),  # typed vs definition-governed: never established
            (None, _YOY, "UNKNOWN"),
            (_UNSTATED_BASIS, _UNSTATED_BASIS, "UNKNOWN"),  # an unstated basis is never assumed equal
            (_UNSTATED_BASIS, _YOY, "UNKNOWN"),
        )
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertEqual(comparison_semantics_compatibility(a, b), expected)

    def test_semantics_require_a_unit_and_a_non_blank_basis_when_present(self) -> None:
        for unit, basis in (("", "YoY"), ("  ", "YoY"), ("PERCENT", ""), ("PERCENT", "  ")):
            with self.subTest(unit=unit, basis=basis), self.assertRaises(ValueError):
                ObservationComparisonSemantics(unit=unit, comparison_basis=basis)


class EngineComparabilityTests(unittest.TestCase):
    def test_same_unit_and_basis_is_an_ordinary_comparison(self) -> None:
        candidate = _scenario(prior=[("Q1", -2.0, _YOY)], current=[("Q2", -3.0, _YOY)])
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual(candidate.prior_state.observation_id, "Q1")
        self.assertAlmostEqual(candidate.magnitude, -50.0)
        self.assertEqual(candidate.excluded_prior_periods, ())

    def test_different_basis_or_unit_is_never_compared(self) -> None:
        for label, prior_semantics, expected_status, expected_reason in (
            ("sequential vs YoY", _SEQUENTIAL, ComparabilityStatus.NOT_COMPARABLE, "COMPARISON_SEMANTICS_MISMATCH"),
            ("percentage points vs percent", _YOY_POINTS, ComparabilityStatus.NOT_COMPARABLE, "COMPARISON_SEMANTICS_MISMATCH"),
            ("definition-governed baseline", None, ComparabilityStatus.UNKNOWN, "COMPARISON_SEMANTICS_UNKNOWN"),
        ):
            with self.subTest(label):
                candidate = _scenario(prior=[("Q1", -2.0, prior_semantics)], current=[("Q2", -3.0, _YOY)])
                self.assertIs(candidate.comparability_status, expected_status)
                self.assertIsNone(candidate.prior_state)
                self.assertIsNone(candidate.magnitude)
                self.assertEqual([e.reason for e in candidate.excluded_prior_periods], [expected_reason])
                self.assertIs(candidate.status, CandidateStatus.PENDING)

    def test_an_unstated_basis_on_both_sides_is_never_assumed_equal(self) -> None:
        candidate = _scenario(prior=[("Q1", -2.0, _UNSTATED_BASIS)], current=[("Q2", -3.0, _UNSTATED_BASIS)])
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual([e.reason for e in candidate.excluded_prior_periods], ["COMPARISON_SEMANTICS_UNKNOWN"])

    def test_a_prior_period_whose_own_claims_disagree_on_semantics_is_not_a_baseline(self) -> None:
        candidate = _scenario(prior=[("Q1-A", -2.0, _YOY), ("Q1-B", -2.0, _SEQUENTIAL)], current=[("Q2", -3.0, _YOY)])
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertIsNone(candidate.magnitude)
        self.assertEqual([e.reason for e in candidate.excluded_prior_periods], ["INCONSISTENT_COMPARISON_SEMANTICS_WITHIN_PERIOD"])

    def test_a_current_period_whose_own_claims_disagree_on_semantics_is_not_comparable(self) -> None:
        # Reversing which claim sorts first changes nothing: every member is consulted.
        for current in ([("Q2-A", -3.0, _YOY), ("Q2-B", -3.0, _SEQUENTIAL)], [("Q2-A", -3.0, _SEQUENTIAL), ("Q2-B", -3.0, _YOY)]):
            with self.subTest(current=current):
                candidate = _scenario(prior=[("Q1", -2.0, _YOY)], current=current)
                self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
                self.assertIs(candidate.materiality_status, MaterialityStatus.NOT_COMPARABLE)
                self.assertIsNone(candidate.current_state)
                self.assertIsNone(candidate.magnitude)
                self.assertIn("comparison semantics", candidate.change_summary)

    def test_the_engine_requires_an_explicit_semantics_lookup(self) -> None:
        bundle = new_engine_bundle()
        repositories = dict(
            observations=bundle["observations"], definitions=bundle["definitions"], documents=bundle["documents"],
            data_health=bundle["data_health"], candidates=bundle["candidates"], rejections=bundle["rejections"],
            methodology_version="phase2-methodology-v0", run_id="run-0001",
        )
        with self.assertRaises(TypeError):
            ChangeDiscoveryEngine(**repositories)
        with self.assertRaises(ValueError):
            ChangeDiscoveryEngine(**repositories, comparison_semantics=None)



class FiscalPeriodSemanticsTests(unittest.TestCase):
    """Corpus V2 -003: when both sides state value_kind and period_scope, all
    four fields must be equal; legacy facts (neither field on either side)
    keep the unit/basis rule; any other mix is UNKNOWN."""

    def _typed(self, unit="PERCENT", basis="YOY", kind=None, period=None):
        from investment_engine.change_discovery import PeriodScope, ValueKind
        return ObservationComparisonSemantics(
            unit=unit, comparison_basis=basis, value_kind=kind or ValueKind.RATE_OF_CHANGE,
            period_scope=period or PeriodScope.QUARTER,
        )

    def test_four_equal_fields_match_and_any_difference_is_a_mismatch(self) -> None:
        from investment_engine.change_discovery import PeriodScope, ValueKind
        quarter = self._typed()
        self.assertEqual(comparison_semantics_compatibility(quarter, self._typed()), "MATCH")
        for other in (
            self._typed(period=PeriodScope.FULL_YEAR),  # quarter vs annual
            self._typed(period=PeriodScope.YEAR_TO_DATE),  # quarter vs year to date
            self._typed(unit="USD", basis="NONE", kind=ValueKind.FLOW_AMOUNT),  # rate vs flow
            self._typed(basis="SEQUENTIAL"),
        ):
            with self.subTest(other=other):
                self.assertEqual(comparison_semantics_compatibility(quarter, other), "MISMATCH")
        flow = self._typed(unit="USD", basis="NONE", kind=ValueKind.FLOW_AMOUNT)
        level = self._typed(unit="USD", basis="NONE", kind=ValueKind.STOCK_LEVEL, period=PeriodScope.POINT_IN_TIME)
        self.assertEqual(comparison_semantics_compatibility(flow, level), "MISMATCH")

    def test_typed_against_legacy_or_partially_typed_is_unknown(self) -> None:
        from investment_engine.change_discovery import ValueKind
        typed = self._typed(basis="YoY")
        legacy = ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YoY")
        partial = ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YoY", value_kind=ValueKind.RATE_OF_CHANGE)
        for a, b in ((typed, legacy), (legacy, typed), (partial, partial), (partial, typed), (legacy, partial)):
            with self.subTest(a=a, b=b):
                self.assertEqual(comparison_semantics_compatibility(a, b), "UNKNOWN")

    def test_legacy_facts_keep_the_unit_and_basis_rule(self) -> None:
        self.assertEqual(comparison_semantics_compatibility(_YOY, ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YoY")), "MATCH")
        self.assertEqual(comparison_semantics_compatibility(_YOY, _SEQUENTIAL), "MISMATCH")

    def test_the_new_fields_accept_only_their_closed_vocabularies(self) -> None:
        with self.assertRaises(ValueError):
            ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YOY", value_kind="RATE_OF_CHANGE")
        with self.assertRaises(ValueError):
            ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YOY", period_scope="QUARTER")


if __name__ == "__main__":
    unittest.main()
