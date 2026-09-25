"""Tests for `DecisionOutcome`/`InMemoryDecisionOutcomeRepository`, per
docs/OUTCOME_POSTMORTEM_V1_DESIGN.md §2-5 and docs/ENGINE_SPEC.md §56.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.outcomes import DecisionOutcome, OutcomeHorizon
from investment_engine.repricing import PriceAdjustmentBasis
from tests.counterfactuals.test_ledger import _build_real_decision
from tests.forecasts.fixtures import make_expected_event, make_forecast
from tests.outcomes.fixtures import add_price, make_decision_outcome, new_outcomes_bundle, utc
from tests.thesis.fixtures import make_thesis_version
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _build_decision_with_prices(bundle, decision_id="HD-1", *, as_of=utc(2025, 6, 1)):
    decision = _build_real_decision(bundle, decision_id, as_of=as_of)
    add_price(
        bundle, f"ENTRY-{decision_id}", "SEC-1", dt.date(2025, 6, 1), 100.0,
        publicly_available_at=utc(2025, 6, 1),
    )
    add_price(
        bundle, f"HORIZON-{decision_id}", "SEC-1", dt.date(2025, 7, 1), 110.0,
        publicly_available_at=utc(2025, 7, 1),
    )
    return decision


class DecisionOutcomeConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            decision_outcome_id="DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            run_id="r", methodology_version="methodology_v2.4",
            entry_price_observation_id=None, horizon_price_observation_id=None, absolute_return=None,
            benchmark_security_id=None, benchmark_entry_price_observation_id=None,
            benchmark_horizon_price_observation_id=None, market_relative_return=None,
            referenced_forecast_ids=(), referenced_expected_event_ids=(), later_thesis_version_id=None,
            as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_minimal_outcome_with_no_price_or_benchmark_data_is_accepted(self) -> None:
        outcome = DecisionOutcome(**self._kwargs())
        self.assertIsNone(outcome.absolute_return)
        self.assertIsNone(outcome.market_relative_return)

    def test_blank_decision_outcome_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(decision_outcome_id="  "))

    def test_non_enum_horizon_label_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(horizon_label="HORIZON_30D"))

    def test_entry_price_without_horizon_price_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(entry_price_observation_id="P-1"))

    def test_horizon_price_without_entry_price_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(horizon_price_observation_id="P-1"))

    def test_absolute_return_without_price_pair_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(absolute_return=0.1))

    def test_partial_benchmark_fields_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(
                entry_price_observation_id="P-E", horizon_price_observation_id="P-H", absolute_return=0.1,
                benchmark_security_id="BENCH",
            ))

    def test_benchmark_without_absolute_return_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(
                benchmark_security_id="BENCH", benchmark_entry_price_observation_id="B-E",
                benchmark_horizon_price_observation_id="B-H", market_relative_return=0.05,
            ))

    def test_naive_as_of_time_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionOutcome(**self._kwargs(as_of_time=dt.datetime(2025, 7, 1)))


class DecisionOutcomeRepositoryHappyPathTests(unittest.TestCase):
    def test_valid_30d_outcome_is_accepted_and_retrievable(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1",
            absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        self.assertIs(bundle["decision_outcomes"].get("DO-1"), outcome)
        self.assertEqual(bundle["decision_outcomes"].for_decision("HD-1"), (outcome,))

    def test_valid_90d_and_180d_outcomes_for_same_decision_are_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        add_price(bundle, "H90", "SEC-1", dt.date(2025, 8, 30), 120.0, publicly_available_at=utc(2025, 8, 30))
        add_price(bundle, "H180", "SEC-1", dt.date(2025, 11, 28), 130.0, publicly_available_at=utc(2025, 11, 28))
        thirty = make_decision_outcome(
            bundle, "DO-30", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1",
            absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        ninety = make_decision_outcome(
            bundle, "DO-90", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_90D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="H90",
            absolute_return=0.20, as_of=utc(2025, 8, 30),
        )
        one_eighty = make_decision_outcome(
            bundle, "DO-180", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_180D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="H180",
            absolute_return=0.30, as_of=utc(2025, 11, 28),
        )
        self.assertEqual(set(bundle["decision_outcomes"].for_decision("HD-1")), {thirty, ninety, one_eighty})

    def test_duplicate_decision_and_horizon_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1",
            absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-2", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
                entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1",
                absolute_return=0.10, as_of=utc(2025, 7, 2),
            )

    def test_same_horizon_for_different_decisions_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        _build_real_decision(bundle, "HD-2", company_id="COMPANY-2", security_id="SEC-2")
        add_price(bundle, "ENTRY-HD-2", "SEC-2", dt.date(2025, 6, 1), 50.0, publicly_available_at=utc(2025, 6, 1))
        add_price(bundle, "HORIZON-HD-2", "SEC-2", dt.date(2025, 7, 1), 55.0, publicly_available_at=utc(2025, 7, 1))
        first = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1",
            absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        second = make_decision_outcome(
            bundle, "DO-2", decision_id="HD-2", horizon_label=OutcomeHorizon.HORIZON_30D,
            entry_price_observation_id="ENTRY-HD-2", horizon_price_observation_id="HORIZON-HD-2",
            absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        self.assertEqual(bundle["decision_outcomes"].for_decision("HD-1"), (first,))
        self.assertEqual(bundle["decision_outcomes"].for_decision("HD-2"), (second,))

    def test_as_of_time_exactly_at_nominal_horizon_boundary_is_accepted(self) -> None:
        # decision_timestamp is utc(2025, 6, 1); HORIZON_30D's nominal 30
        # days lands exactly on utc(2025, 7, 1) -- the >= boundary must
        # accept equality, not merely strictly-later.
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1",
            absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        self.assertEqual(outcome.as_of_time, utc(2025, 7, 1))

    def test_for_decision_returns_empty_tuple_when_no_outcome_recorded(self) -> None:
        bundle = new_outcomes_bundle()
        self.assertEqual(bundle["decision_outcomes"].for_decision("DOES-NOT-EXIST"), ())


class DecisionOutcomeReferentialIntegrityTests(unittest.TestCase):
    def test_missing_decision_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        with self.assertRaises(ValueError):
            make_decision_outcome(bundle, "DO-1", decision_id="DOES-NOT-EXIST", as_of=utc(2025, 7, 1))

    def test_missing_entry_price_observation_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="DOES-NOT-EXIST",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
            )

    def test_missing_horizon_price_observation_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="DOES-NOT-EXIST", absolute_return=0.10, as_of=utc(2025, 7, 1),
            )

    def test_outcome_before_decision_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 5))
        with self.assertRaises(ValueError):
            make_decision_outcome(bundle, "DO-1", decision_id="HD-1", as_of=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))

    def test_horizon_not_yet_nominally_elapsed_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1", as_of=utc(2025, 6, 1))
        with self.assertRaises(ValueError):
            make_decision_outcome(bundle, "DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D, as_of=utc(2025, 6, 15))

    def test_price_observation_not_yet_publicly_available_by_as_of_time_is_rejected(self) -> None:
        # A horizon price whose publicly_available_at is AFTER this
        # outcome's own as_of_time cannot be referenced -- future
        # knowledge must never populate a historical horizon.
        bundle = new_outcomes_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 1))
        add_price(bundle, "ENTRY-HD-1", "SEC-1", dt.date(2025, 6, 1), 100.0, publicly_available_at=utc(2025, 6, 1))
        add_price(bundle, "HORIZON-HD-1", "SEC-1", dt.date(2025, 7, 1), 110.0, publicly_available_at=utc(2025, 7, 15))
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
            )

    def test_entry_price_security_mismatch_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 1))
        add_price(bundle, "ENTRY-WRONG", "SEC-OTHER", dt.date(2025, 6, 1), 100.0, publicly_available_at=utc(2025, 6, 1))
        add_price(bundle, "HORIZON-HD-1", "SEC-1", dt.date(2025, 7, 1), 110.0, publicly_available_at=utc(2025, 7, 1))
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-WRONG",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
            )

    def test_entry_price_after_decision_date_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 1))
        add_price(bundle, "ENTRY-LATE", "SEC-1", dt.date(2025, 6, 10), 100.0, publicly_available_at=utc(2025, 6, 10))
        add_price(bundle, "HORIZON-HD-1", "SEC-1", dt.date(2025, 7, 1), 110.0, publicly_available_at=utc(2025, 7, 1))
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-LATE",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
            )

    def test_incompatible_adjustment_basis_between_entry_and_horizon_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 1))
        add_price(
            bundle, "ENTRY-HD-1", "SEC-1", dt.date(2025, 6, 1), 100.0, publicly_available_at=utc(2025, 6, 1),
            adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "HORIZON-HD-1", "SEC-1", dt.date(2025, 7, 1), 110.0, publicly_available_at=utc(2025, 7, 1),
            adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
        )
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
            )


class DecisionOutcomeReturnCorrectnessTests(unittest.TestCase):
    def test_correct_absolute_return_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        self.assertAlmostEqual(outcome.absolute_return, 0.10)

    def test_inconsistent_absolute_return_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.50, as_of=utc(2025, 7, 1),
            )

    def test_no_benchmark_is_permitted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        self.assertIsNone(outcome.market_relative_return)
        self.assertIsNone(outcome.benchmark_security_id)

    def test_correct_benchmark_relative_return_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        add_price(bundle, "BENCH-ENTRY", "BENCH-1", dt.date(2025, 6, 1), 200.0, publicly_available_at=utc(2025, 6, 1))
        add_price(bundle, "BENCH-HORIZON", "BENCH-1", dt.date(2025, 7, 1), 204.0, publicly_available_at=utc(2025, 7, 1))
        # security return = 0.10, benchmark return = 0.02 -> excess = 0.08
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
            benchmark_security_id="BENCH-1", benchmark_entry_price_observation_id="BENCH-ENTRY",
            benchmark_horizon_price_observation_id="BENCH-HORIZON", market_relative_return=0.08,
            as_of=utc(2025, 7, 1),
        )
        self.assertAlmostEqual(outcome.market_relative_return, 0.08)

    def test_inconsistent_benchmark_relative_return_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        add_price(bundle, "BENCH-ENTRY", "BENCH-1", dt.date(2025, 6, 1), 200.0, publicly_available_at=utc(2025, 6, 1))
        add_price(bundle, "BENCH-HORIZON", "BENCH-1", dt.date(2025, 7, 1), 204.0, publicly_available_at=utc(2025, 7, 1))
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                benchmark_security_id="BENCH-1", benchmark_entry_price_observation_id="BENCH-ENTRY",
                benchmark_horizon_price_observation_id="BENCH-HORIZON", market_relative_return=0.50,
                as_of=utc(2025, 7, 1),
            )

    def test_missing_benchmark_never_fabricates_zero_excess_return(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10, as_of=utc(2025, 7, 1),
        )
        self.assertIsNone(outcome.market_relative_return)
        self.assertNotEqual(outcome.market_relative_return, 0.0)


class DecisionOutcomeForecastAndEventReferenceTests(unittest.TestCase):
    def test_valid_forecast_reference_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        make_forecast(bundle, "F-1", company_id="COMPANY-1", security_id="SEC-1", created_at=utc(2025, 6, 1), target_date=utc(2025, 7, 1))
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
            referenced_forecast_ids=("F-1",), as_of=utc(2025, 7, 1),
        )
        self.assertEqual(outcome.referenced_forecast_ids, ("F-1",))

    def test_invalid_forecast_reference_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                referenced_forecast_ids=("DOES-NOT-EXIST",), as_of=utc(2025, 7, 1),
            )

    def test_forecast_reference_company_mismatch_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        make_forecast(bundle, "F-1", company_id="COMPANY-OTHER", security_id="SEC-OTHER", created_at=utc(2025, 6, 1), target_date=utc(2025, 7, 1))
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                referenced_forecast_ids=("F-1",), as_of=utc(2025, 7, 1),
            )

    def test_valid_expected_event_reference_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        make_expected_event(bundle, "EE-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 6, 15))
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
            referenced_expected_event_ids=("EE-1",), as_of=utc(2025, 7, 1),
        )
        self.assertEqual(outcome.referenced_expected_event_ids, ("EE-1",))

    def test_invalid_expected_event_reference_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                referenced_expected_event_ids=("DOES-NOT-EXIST",), as_of=utc(2025, 7, 1),
            )


class DecisionOutcomeLaterThesisVersionTests(unittest.TestCase):
    def test_optional_later_thesis_version_reference_is_accepted(self) -> None:
        bundle = new_outcomes_bundle()
        decision = _build_decision_with_prices(bundle, "HD-1")
        original_thesis = bundle["thesis_versions"].get(decision.current_thesis_version_id)
        later = make_thesis_version(
            bundle, "TV-LATER", thesis_id=original_thesis.thesis_id,
            scenario_set_id=original_thesis.scenario_set_id,
            validated_asymmetry_assessment_id=original_thesis.validated_asymmetry_assessment_id,
            as_of=utc(2025, 6, 20),
        )
        outcome = make_decision_outcome(
            bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
            horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
            later_thesis_version_id="TV-LATER", as_of=utc(2025, 7, 1),
        )
        self.assertEqual(outcome.later_thesis_version_id, "TV-LATER")

    def test_missing_later_thesis_version_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                later_thesis_version_id="DOES-NOT-EXIST", as_of=utc(2025, 7, 1),
            )

    def test_later_thesis_version_with_different_thesis_id_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        ingredients = _build_minimal_thesis_ingredients(
            bundle, ca_id="CA-OTHER", ss_id="SS-OTHER", survival_id="SURV-OTHER", vaa_id="VAA-OTHER",
        )
        make_thesis_version(
            bundle, "TV-UNRELATED", thesis_id="TV-UNRELATED", scenario_set_id="SS-OTHER",
            validated_asymmetry_assessment_id="VAA-OTHER", as_of=ingredients["as_of"],
        )
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                later_thesis_version_id="TV-UNRELATED", as_of=utc(2025, 7, 1),
            )

    def test_later_thesis_version_not_actually_later_is_rejected(self) -> None:
        bundle = new_outcomes_bundle()
        decision = _build_decision_with_prices(bundle, "HD-1")
        with self.assertRaises(ValueError):
            make_decision_outcome(
                bundle, "DO-1", decision_id="HD-1", entry_price_observation_id="ENTRY-HD-1",
                horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
                later_thesis_version_id=decision.current_thesis_version_id, as_of=utc(2025, 7, 1),
            )


class DecisionOutcomeTamperingTests(unittest.TestCase):
    def test_repository_rejects_horizon_label_tampered_after_construction(self) -> None:
        bundle = new_outcomes_bundle()
        _build_decision_with_prices(bundle, "HD-1")
        outcome = DecisionOutcome(
            decision_outcome_id="DO-1", decision_id="HD-1", horizon_label=OutcomeHorizon.HORIZON_30D,
            run_id="r", methodology_version="methodology_v2.4",
            entry_price_observation_id="ENTRY-HD-1", horizon_price_observation_id="HORIZON-HD-1", absolute_return=0.10,
            benchmark_security_id=None, benchmark_entry_price_observation_id=None,
            benchmark_horizon_price_observation_id=None, market_relative_return=None,
            referenced_forecast_ids=(), referenced_expected_event_ids=(), later_thesis_version_id=None,
            as_of_time=utc(2025, 7, 1), detected_at=utc(2025, 7, 1), ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
        object.__setattr__(outcome, "horizon_label", "not-a-real-horizon")
        with self.assertRaises(ValueError):
            bundle["decision_outcomes"].add(outcome)


if __name__ == "__main__":
    unittest.main()
