"""Tests for `CatalystAlignmentState`/`resolve_catalyst_alignment`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §8
(approved, Revision 4).
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.forecasts import CatalystAlignmentState, resolve_catalyst_alignment
from investment_engine.research import (
    ConcernLevel,
    DimensionAssessment,
    RunwayVsCatalystStatus,
    SurvivalAssessment,
    SurvivalDimension,
    SurvivalFinancialFacts,
    SurvivalStatus,
)
from tests.forecasts.fixtures import make_expected_event, new_forecasts_bundle, utc


def _survival_assessment(
    *, company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    cash_runway_months=None, financial_facts: SurvivalFinancialFacts = None,
) -> SurvivalAssessment:
    return SurvivalAssessment(
        assessment_id="SURV-1", run_id="r", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        survival_status=SurvivalStatus.UNKNOWN, status_rationale=None,
        dimensions=tuple(
            DimensionAssessment(
                dimension=dimension, concern_level=ConcernLevel.UNKNOWN, rationale=None,
                supporting_evidence_claim_ids=(), counterevidence_claim_ids=(),
            )
            for dimension in SurvivalDimension
        ),
        financial_facts=financial_facts, financial_facts_publicly_available_at=None,
        cash_runway_months=cash_runway_months, is_self_funding=None, near_term_debt_maturities=(),
        runway_vs_catalyst_status=RunwayVsCatalystStatus.UNKNOWN,
        referenced_validator_relationship_ids=(), unknowns=(), falsifier=None, confidence=None,
        as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
    )


def _facts(*, facts_as_of: dt.date, catalyst_subject_kind="ExpectedEvent", catalyst_subject_id="EVT-1", catalyst_horizon_months=6.0) -> SurvivalFinancialFacts:
    return SurvivalFinancialFacts(
        facts_as_of=facts_as_of, catalyst_horizon_months=catalyst_horizon_months,
        catalyst_subject_kind=catalyst_subject_kind, catalyst_subject_id=catalyst_subject_id,
    )


class NotEstablishedTests(unittest.TestCase):
    def test_no_financial_facts_is_not_established(self) -> None:
        bundle = new_forecasts_bundle()
        assessment = _survival_assessment(financial_facts=None)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.NOT_ESTABLISHED)

    def test_financial_facts_without_a_reference_is_not_established(self) -> None:
        bundle = new_forecasts_bundle()
        facts = SurvivalFinancialFacts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=12.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.NOT_ESTABLISHED)

    def test_missing_cash_runway_months_is_not_established(self) -> None:
        # A real reference exists, but there is nothing computed to
        # compare (e.g. missing cash/burn facts, or a self-funding
        # company) -- this mechanism has nothing to bracket.
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=None)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.NOT_ESTABLISHED)

    def test_backward_compatible_default_construction_is_not_established(self) -> None:
        # A SurvivalAssessment built exactly the way every pre-existing
        # test/fixture in this codebase already does -- with no awareness
        # of the new fields at all.
        bundle = new_forecasts_bundle()
        assessment = _survival_assessment()
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.NOT_ESTABLISHED)


class ReferenceUnresolvedTests(unittest.TestCase):
    def test_wrong_subject_kind_is_unresolved(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_subject_kind="Forecast", catalyst_subject_id="EVT-1")
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=12.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.REFERENCE_UNRESOLVED)

    def test_nonexistent_expected_event_id_is_unresolved(self) -> None:
        bundle = new_forecasts_bundle()
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_subject_id="DOES-NOT-EXIST")
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=12.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.REFERENCE_UNRESOLVED)

    def test_company_mismatch_is_unresolved(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-2", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(company_id="COMPANY-1", financial_facts=facts, cash_runway_months=12.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.REFERENCE_UNRESOLVED)

    def test_security_mismatch_is_unresolved(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-1", security_id="SEC-2", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(company_id="COMPANY-1", security_id="SEC-1", financial_facts=facts, cash_runway_months=12.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.REFERENCE_UNRESOLVED)

    def test_matching_security_is_resolved(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(company_id="COMPANY-1", security_id="SEC-1", financial_facts=facts, cash_runway_months=12.0)
        self.assertNotEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.REFERENCE_UNRESOLVED)

    def test_none_security_on_either_side_is_optional_tolerant(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-1", security_id=None, as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(company_id="COMPANY-1", security_id="SEC-1", financial_facts=facts, cash_runway_months=12.0)
        self.assertNotEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.REFERENCE_UNRESOLVED)


class GroundedComparisonTests(unittest.TestCase):
    """Exact-date events, windows, and the floor/ceiling bracket."""

    def test_exact_date_event_within_whole_month_runway_is_consistent(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 6, 30))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        # facts_as_of (2025-01-01) + floor(6.0)=6 months = 2025-07-01 >= 2025-06-30
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_CONSISTENT)

    def test_exact_date_event_beyond_runway_is_inconsistent(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2026, 6, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        # ceil(6.0)=6 months -> 2025-07-01 < 2026-06-01
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_INCONSISTENT)

    def test_windowed_event_uses_window_end_not_window_start(self) -> None:
        bundle = new_forecasts_bundle()
        # Window start is comfortably within runway; window end is not.
        make_expected_event(
            bundle, "EVT-1", as_of=utc(2025, 1, 1),
            expected_window_start=utc(2025, 2, 1), expected_window_end=utc(2027, 1, 1),
        )
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_INCONSISTENT)

    def test_windowed_event_consistent_when_window_end_is_within_runway(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(
            bundle, "EVT-1", as_of=utc(2025, 1, 1),
            expected_window_start=utc(2025, 2, 1), expected_window_end=utc(2025, 6, 1),
        )
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_CONSISTENT)

    def test_floor_boundary_exact_match_is_consistent(self) -> None:
        bundle = new_forecasts_bundle()
        # facts_as_of 2025-01-01 + floor(6.0)=6 months = 2025-07-01 exactly.
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_CONSISTENT)

    def test_one_day_past_floor_boundary_is_inconsistent(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 2))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1))
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_INCONSISTENT)

    def test_ceiling_boundary_exact_match_is_inconsistent(self) -> None:
        # cash_runway_months=6.5 -> floor=6 (2025-07-01), ceil=7 (2025-08-01).
        # An event exactly at the ceiling date is NOT proven sufficient by
        # the floor, but IS proven insufficient only when strictly beyond
        # the ceiling -- exactly at the ceiling is the indeterminate band's
        # own upper edge, still indeterminate (ceil < required_date is the
        # INCONSISTENT test, so equality falls to indeterminate).
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 8, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_horizon_months=6.5)
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.5)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_INDETERMINATE)

    def test_one_day_past_ceiling_boundary_is_inconsistent(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 8, 2))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_horizon_months=6.5)
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.5)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_INCONSISTENT)

    def test_indeterminate_rounding_band(self) -> None:
        # cash_runway_months=6.5 -> floor=6 (2025-07-01), ceil=7 (2025-08-01).
        # An event strictly between the two is neither provably sufficient
        # nor provably insufficient without inventing a days-per-month
        # convention.
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 15))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_horizon_months=6.5)
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.5)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_INDETERMINATE)

    def test_whole_number_runway_never_produces_an_indeterminate_band(self) -> None:
        # floor == ceil whenever cash_runway_months is a whole number, so
        # there is no rounding band to fall into at all.
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 7, 1))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_horizon_months=6.0)
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        self.assertIn(
            resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]),
            (CatalystAlignmentState.GROUNDED_CONSISTENT, CatalystAlignmentState.GROUNDED_INCONSISTENT),
        )

    def test_end_of_month_clamping_is_handled_without_an_invented_day_count(self) -> None:
        # Jan 31 + 1 month = Feb 28 (non-leap year) -- standard calendar
        # arithmetic, not a days-per-month assumption.
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 2, 28))
        facts = _facts(facts_as_of=dt.date(2025, 1, 31), catalyst_horizon_months=1.0)
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=1.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_CONSISTENT)

    def test_does_not_require_catalyst_horizon_months_to_equal_the_grounded_distance(self) -> None:
        # The historical, ungrounded catalyst_horizon_months assumption
        # (here wildly wrong: 1 month) is never compared against the
        # grounded event's own implied distance -- only cash_runway_months
        # (independent of catalyst_horizon_months) is compared against
        # the real event date.
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 6, 30))
        facts = _facts(facts_as_of=dt.date(2025, 1, 1), catalyst_horizon_months=1.0)
        assessment = _survival_assessment(financial_facts=facts, cash_runway_months=6.0)
        self.assertEqual(resolve_catalyst_alignment(assessment, calendar=bundle["calendar"]), CatalystAlignmentState.GROUNDED_CONSISTENT)


if __name__ == "__main__":
    unittest.main()
