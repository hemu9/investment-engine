"""Tests for `Forecast` (Forecast Ledger), per docs/ENGINE_SPEC.md §37,
§78 item 16, §81.13.
"""

from __future__ import annotations

import unittest

from investment_engine.forecasts import Forecast
from tests.forecasts.fixtures import make_forecast, make_ready_causal_analysis, make_scenario_set, new_forecasts_bundle, utc


def _forecast(**overrides) -> Forecast:
    defaults = dict(
        forecast_id="FCST-STANDALONE", run_id="r", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1", subject_kind="ResearchSynthesis", subject_id="SUBJECT-1",
        scenario_set_id=None, created_at=utc(2025, 1, 1), target_date=utc(2025, 4, 1),
        question="Will Q1 revenue exceed $100M?", probability=0.6, predicted_range=None,
        resolution_rule="Resolves YES if the 10-Q reports revenue >= $100M.", resolution_source="SEC 10-Q filing.",
        as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
    )
    defaults.update(overrides)
    return Forecast(**defaults)


class ForecastTests(unittest.TestCase):
    def test_valid_forecast_is_accepted(self) -> None:
        forecast = _forecast()
        self.assertEqual(forecast.horizon_days, (utc(2025, 4, 1).date() - utc(2025, 1, 1).date()).days)

    def test_predicted_range_alone_is_accepted(self) -> None:
        forecast = _forecast(probability=None, predicted_range=(90.0, 110.0))
        self.assertIsNone(forecast.probability)

    def test_neither_probability_nor_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(probability=None, predicted_range=None)

    def test_probability_out_of_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(probability=1.2)

    def test_inverted_predicted_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(probability=None, predicted_range=(110.0, 90.0))

    def test_target_date_before_created_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(created_at=utc(2025, 4, 1), target_date=utc(2025, 1, 1))

    def test_target_date_equal_to_created_at_is_accepted(self) -> None:
        forecast = _forecast(created_at=utc(2025, 1, 1), target_date=utc(2025, 1, 1))
        self.assertEqual(forecast.horizon_days, 0)

    def test_blank_question_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(question="  ")

    def test_blank_resolution_rule_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(resolution_rule="")

    def test_blank_resolution_source_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(resolution_source="")

    def test_naive_target_date_is_rejected(self) -> None:
        import datetime as dt
        with self.assertRaises(ValueError):
            _forecast(target_date=dt.datetime(2025, 4, 1))

    def test_out_of_band_resolution_fields_are_accepted_without_a_status_vocabulary(self) -> None:
        # status has no ENGINE_SPEC-defined closed vocabulary -- stored
        # as free text, never validated against an invented enum.
        forecast = _forecast(status="closed-out", actual_outcome="Revenue reported at $104M.", brier_score=0.16)
        self.assertEqual(forecast.status, "closed-out")

    def test_out_of_range_brier_score_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(brier_score=1.5)

    def test_blank_status_is_rejected_when_present(self) -> None:
        with self.assertRaises(ValueError):
            _forecast(status="   ")


class ForecastRepositoryTests(unittest.TestCase):
    def test_valid_forecast_persists_and_is_retrievable(self) -> None:
        bundle = new_forecasts_bundle()
        forecast = make_forecast(bundle, "FCST-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 4, 1))
        self.assertIs(bundle["forecasts"].get("FCST-1"), forecast)

    def test_duplicate_forecast_id_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        make_forecast(bundle, "FCST-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 4, 1))
        with self.assertRaises(ValueError):
            make_forecast(bundle, "FCST-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 4, 1))

    def test_missing_scenario_set_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        with self.assertRaises(ValueError):
            make_forecast(bundle, "FCST-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 4, 1), scenario_set_id="DOES-NOT-EXIST")

    def test_scenario_set_company_mismatch_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_forecast(
                bundle, "FCST-1", company_id="COMPANY-2", created_at=utc(2025, 1, 3), target_date=utc(2025, 4, 1),
                scenario_set_id="SS-1",
            )

    def test_valid_scenario_set_linkage_is_accepted(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        forecast = make_forecast(bundle, "FCST-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 4, 1), scenario_set_id="SS-1")
        self.assertEqual(forecast.scenario_set_id, "SS-1")

    def test_pit_violation_before_scenario_set_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 20))
        with self.assertRaises(ValueError):
            make_forecast(bundle, "FCST-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 4, 1), scenario_set_id="SS-1", as_of_time=utc(2025, 1, 3))

    def test_multiple_horizons_for_the_same_subject_are_all_preserved(self) -> None:
        # golden case: 30d/90d/180d-style forecasts about the same
        # subject must coexist, never collapsed into one record/value.
        bundle = new_forecasts_bundle()
        thirty = make_forecast(bundle, "FCST-30D", subject_id="SUBJECT-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 1, 31), probability=0.7)
        ninety = make_forecast(bundle, "FCST-90D", subject_id="SUBJECT-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 4, 1), probability=0.5)
        one_eighty = make_forecast(bundle, "FCST-180D", subject_id="SUBJECT-1", created_at=utc(2025, 1, 1), target_date=utc(2025, 6, 30), probability=0.3)
        by_subject = bundle["forecasts"].for_subject("ResearchSynthesis", "SUBJECT-1")
        self.assertEqual(by_subject, (thirty, ninety, one_eighty))
        self.assertEqual([f.horizon_days for f in by_subject], [30, 90, 180])
        # Distinct probabilities at distinct horizons are never averaged
        # or forced to agree.
        self.assertEqual([f.probability for f in by_subject], [0.7, 0.5, 0.3])

    def test_for_scenario_set_returns_only_forecasts_referencing_that_scenario_set(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_scenario_set(bundle, "SS-2", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        linked = make_forecast(bundle, "FCST-LINKED", scenario_set_id="SS-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 4, 1))
        make_forecast(bundle, "FCST-OTHER-SET", scenario_set_id="SS-2", created_at=utc(2025, 1, 3), target_date=utc(2025, 4, 1))
        make_forecast(bundle, "FCST-UNLINKED", scenario_set_id=None, created_at=utc(2025, 1, 3), target_date=utc(2025, 4, 1))
        self.assertEqual(bundle["forecasts"].for_scenario_set("SS-1"), (linked,))

    def test_for_scenario_set_with_no_matches_returns_empty(self) -> None:
        bundle = new_forecasts_bundle()
        self.assertEqual(bundle["forecasts"].for_scenario_set("DOES-NOT-EXIST"), ())


class ForecastRepositoryTamperingTests(unittest.TestCase):
    def test_repository_rejects_a_forecast_tampered_after_construction(self) -> None:
        bundle = new_forecasts_bundle()
        forecast = _forecast(forecast_id="FCST-1")
        object.__setattr__(forecast, "target_date", utc(2024, 1, 1))  # now before created_at
        with self.assertRaises(ValueError):
            bundle["forecasts"].add(forecast)

    def test_repository_rejects_a_probability_tampered_out_of_range(self) -> None:
        bundle = new_forecasts_bundle()
        forecast = _forecast(forecast_id="FCST-1")
        object.__setattr__(forecast, "probability", 5.0)
        with self.assertRaises(ValueError):
            bundle["forecasts"].add(forecast)


if __name__ == "__main__":
    unittest.main()
