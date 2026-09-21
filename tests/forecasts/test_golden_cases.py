"""Golden cases for Phase 8's deterministic core: a `ScenarioSet` with
multiple `Forecast`s at genuinely different horizons and an
`ExpectedEvent` calendar, all cross-referencing the same subject
without collapsing distinct horizons into one value -- per
docs/ENGINE_SPEC.md §78 item 16, §81.13, and the approved Phase 8
design note.
"""

from __future__ import annotations

import unittest

from investment_engine.forecasts import EventResolutionStatus
from investment_engine.underwriting import ScenarioLabel
from tests.forecasts.fixtures import make_expected_event, make_forecast, make_ready_causal_analysis, make_scenario_set, new_forecasts_bundle, utc
from tests.underwriting.fixtures import make_bull_base_bear_branches


class MultiHorizonScenarioGoldenCaseTests(unittest.TestCase):
    """One company/security with: a real `CausalAnalysis`, a
    `ScenarioSet` with distinct per-branch horizons, three independent
    `Forecast`s at 30/90/180-day-style horizons referencing that
    scenario set, and an `ExpectedEvent` calendar entry -- proving the
    whole Phase 8 deterministic core composes without any component
    silently averaging, collapsing, or overriding another's horizon or
    probability.
    """

    def test_full_scenario_set_with_three_forecast_horizons_and_a_calendar_entry(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 1))
        import dataclasses
        bull, base, bear = make_bull_base_bear_branches(id_prefix="SS-1")
        bull = dataclasses.replace(bull, horizon_start=utc(2025, 3, 1), horizon_end=utc(2025, 9, 1))
        bear = dataclasses.replace(bear, horizon_start=utc(2025, 6, 1), horizon_end=utc(2026, 6, 1))
        scenario_set = make_scenario_set(
            bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 2),
            branches=(bull, base, bear),
        )

        # Each branch carries its own, independently-stated horizon --
        # never a single shared thesis-level date.
        bull, base, bear = scenario_set.branches
        self.assertNotEqual(bull.horizon_start, bear.horizon_start)

        thirty_day = make_forecast(
            bundle, "FCST-30D", subject_id="SS-1-SUBJECT", scenario_set_id="SS-1",
            created_at=utc(2025, 1, 2), target_date=utc(2025, 2, 1), probability=0.8,
            question="Will the near-term pipeline conversion milestone occur within 30 days?",
        )
        ninety_day = make_forecast(
            bundle, "FCST-90D", subject_id="SS-1-SUBJECT", scenario_set_id="SS-1",
            created_at=utc(2025, 1, 2), target_date=utc(2025, 4, 2), probability=0.55,
            question="Will Q1 revenue land within the base-case revenue_range?",
        )
        one_eighty_day = make_forecast(
            bundle, "FCST-180D", subject_id="SS-1-SUBJECT", scenario_set_id="SS-1",
            created_at=utc(2025, 1, 2), target_date=utc(2025, 7, 1), probability=0.35,
            question="Will the bull-case valuation_range be reached within 180 days?",
        )

        expected_event = make_expected_event(
            bundle, "EVT-1", subject_id="SS-1-SUBJECT", scenario_set_id="SS-1", as_of=utc(2025, 1, 2),
            expected_date=utc(2025, 4, 1), expected_event="Capacity expansion online.",
            resolution_status=EventResolutionStatus.UNKNOWN,
        )

        forecasts_by_subject = bundle["forecasts"].for_subject("ResearchSynthesis", "SS-1-SUBJECT")
        self.assertEqual(forecasts_by_subject, (thirty_day, ninety_day, one_eighty_day))
        # Three genuinely distinct horizons and probabilities survive
        # independently -- none was averaged into a single scalar.
        self.assertEqual([f.horizon_days for f in forecasts_by_subject], [30, 90, 180])
        self.assertEqual(len({f.probability for f in forecasts_by_subject}), 3)

        calendar_entries = bundle["calendar"].for_subject("ResearchSynthesis", "SS-1-SUBJECT")
        self.assertEqual(calendar_entries, (expected_event,))

        # Every object independently references the same real ScenarioSet
        # rather than duplicating its branch/probability content.
        for forecast in forecasts_by_subject:
            self.assertEqual(forecast.scenario_set_id, scenario_set.scenario_set_id)
        self.assertEqual(expected_event.scenario_set_id, scenario_set.scenario_set_id)

    def test_bull_case_and_bear_case_forecasts_are_independently_falsifiable(self) -> None:
        # A bull-case-tied forecast resolving FALSE does not retroactively
        # change the bear-case branch's own stored assumptions/ranges --
        # each branch and each forecast remains an independent, immutable
        # record.
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        bull_forecast = make_forecast(
            bundle, "FCST-BULL", scenario_set_id="SS-1", created_at=utc(2025, 1, 2), target_date=utc(2025, 7, 1),
            probability=0.25, question="Will the bull-case conditions_required be met?",
            status="RESOLVED", actual_outcome="Did not occur.", brier_score=0.0625,
        )
        bear_branch = scenario_set.branch(ScenarioLabel.BEAR)
        self.assertEqual(bear_branch.probability, 0.25)
        self.assertIsNotNone(bull_forecast.actual_outcome)


if __name__ == "__main__":
    unittest.main()
