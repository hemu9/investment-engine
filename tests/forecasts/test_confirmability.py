"""Tests for `ConfirmabilityState`/`resolve_confirmability`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §6
(approved for this slice).
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.forecasts import ConfirmabilityResolution, ConfirmabilityState, resolve_confirmability
from tests.forecasts.fixtures import make_expected_event, make_forecast, make_ready_causal_analysis, make_scenario_set, new_forecasts_bundle, utc


class NoConfirmationPathTests(unittest.TestCase):
    def test_no_referencing_records_at_all_is_no_confirmation_path(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 6, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)
        self.assertEqual(resolution.contributing_forecast_ids, ())
        self.assertEqual(resolution.contributing_expected_event_ids, ())

    def test_nonexistent_scenario_set_id_is_no_confirmation_path(self) -> None:
        bundle = new_forecasts_bundle()
        resolution = resolve_confirmability(
            "DOES-NOT-EXIST", as_of=utc(2025, 6, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)

    def test_a_record_referencing_a_different_scenario_set_does_not_confirm(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_scenario_set(bundle, "SS-2", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_forecast(bundle, "FC-1", scenario_set_id="SS-2", created_at=utc(2025, 1, 3), target_date=utc(2025, 6, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 6, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)


class ConfirmationPathFromForecastTests(unittest.TestCase):
    def test_a_forecast_referencing_the_scenario_set_confirms(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        forecast = make_forecast(bundle, "FC-1", scenario_set_id="SS-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 6, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 12, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.CONFIRMATION_PATH_RECORDED)
        self.assertEqual(resolution.contributing_forecast_ids, (forecast.forecast_id,))
        self.assertEqual(resolution.contributing_expected_event_ids, ())


class ConfirmationPathFromExpectedEventTests(unittest.TestCase):
    def test_an_expected_event_referencing_the_scenario_set_confirms(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        event = make_expected_event(bundle, "EVT-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3), expected_date=utc(2025, 6, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 12, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.CONFIRMATION_PATH_RECORDED)
        self.assertEqual(resolution.contributing_expected_event_ids, (event.expected_event_id,))
        self.assertEqual(resolution.contributing_forecast_ids, ())

    def test_both_a_forecast_and_an_expected_event_are_preserved_together(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        forecast = make_forecast(bundle, "FC-1", scenario_set_id="SS-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 6, 1))
        event = make_expected_event(bundle, "EVT-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3), expected_date=utc(2025, 6, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 12, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.CONFIRMATION_PATH_RECORDED)
        self.assertEqual(resolution.contributing_forecast_ids, (forecast.forecast_id,))
        self.assertEqual(resolution.contributing_expected_event_ids, (event.expected_event_id,))


class HistoricalCutoffTests(unittest.TestCase):
    """§ task item 2: respect the assessment's historical cutoff --
    never a thesis-level horizon or an arbitrary date threshold, but a
    real point-in-time filter against each record's own `as_of_time`."""

    def test_a_forecast_recorded_after_the_cutoff_does_not_confirm(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_forecast(bundle, "FC-1", scenario_set_id="SS-1", created_at=utc(2025, 6, 1), target_date=utc(2025, 12, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)

    def test_an_expected_event_recorded_after_the_cutoff_does_not_confirm(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_expected_event(bundle, "EVT-1", scenario_set_id="SS-1", as_of=utc(2025, 6, 1), expected_date=utc(2025, 12, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)

    def test_a_forecast_recorded_exactly_at_the_cutoff_confirms(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_forecast(bundle, "FC-1", scenario_set_id="SS-1", created_at=utc(2025, 3, 1), target_date=utc(2025, 12, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.CONFIRMATION_PATH_RECORDED)

    def test_a_backfilled_forecast_with_earlier_as_of_time_but_later_recorded_at_does_not_confirm(self) -> None:
        # PIT audit fix: as_of_time alone is insufficient. A Forecast
        # entered into the system well AFTER the cutoff, but claiming
        # (via as_of_time) to describe a time before it, must not
        # retroactively confirm a classification made as of that cutoff
        # -- the engine did not actually possess this record at that time.
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_forecast(
            bundle, "FC-1", scenario_set_id="SS-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 12, 1),
            as_of_time=utc(2025, 1, 3), recorded_at=utc(2025, 9, 1),
        )
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)

    def test_a_backfilled_expected_event_with_earlier_as_of_time_but_later_recorded_at_does_not_confirm(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_expected_event(
            bundle, "EVT-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3), expected_date=utc(2025, 12, 1),
            recorded_at=utc(2025, 9, 1),
        )
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED)

    def test_a_record_qualifying_on_both_dimensions_exactly_at_the_cutoff_confirms(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_forecast(
            bundle, "FC-1", scenario_set_id="SS-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 12, 1),
            as_of_time=utc(2025, 1, 3), recorded_at=utc(2025, 3, 1),
        )
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.CONFIRMATION_PATH_RECORDED)

    def test_one_confirming_and_one_future_record_still_confirms_via_the_earlier_one(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        early = make_forecast(bundle, "FC-EARLY", scenario_set_id="SS-1", created_at=utc(2025, 1, 3), target_date=utc(2025, 6, 1))
        make_forecast(bundle, "FC-LATE", scenario_set_id="SS-1", created_at=utc(2025, 9, 1), target_date=utc(2026, 1, 1))
        resolution = resolve_confirmability(
            "SS-1", as_of=utc(2025, 3, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
        )
        self.assertEqual(resolution.state, ConfirmabilityState.CONFIRMATION_PATH_RECORDED)
        self.assertEqual(resolution.contributing_forecast_ids, (early.forecast_id,))


class InvalidInputTests(unittest.TestCase):
    def test_blank_scenario_set_id_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        with self.assertRaises(ValueError):
            resolve_confirmability("  ", as_of=utc(2025, 1, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"])

    def test_naive_as_of_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        with self.assertRaises(ValueError):
            resolve_confirmability(
                "SS-1", as_of=dt.datetime(2025, 1, 1), forecasts=bundle["forecasts"], calendar=bundle["calendar"],
            )


class ConfirmabilityResolutionConstructionTests(unittest.TestCase):
    def test_no_confirmation_path_with_a_contributing_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ConfirmabilityResolution(
                state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED,
                contributing_forecast_ids=("FC-1",), contributing_expected_event_ids=(),
            )

    def test_confirmation_path_with_no_contributing_ids_at_all_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ConfirmabilityResolution(
                state=ConfirmabilityState.CONFIRMATION_PATH_RECORDED,
                contributing_forecast_ids=(), contributing_expected_event_ids=(),
            )

    def test_non_state_member_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ConfirmabilityResolution(state="CONFIRMATION_PATH_RECORDED", contributing_forecast_ids=(), contributing_expected_event_ids=())


if __name__ == "__main__":
    unittest.main()
