"""Tests for `ExpectedEvent` (Expectation Calendar), per
docs/ENGINE_SPEC.md §38, Principle 7 ("absence is evidence").
"""

from __future__ import annotations

import unittest

from investment_engine.forecasts import EventResolutionStatus, ExpectedEvent
from tests.forecasts.fixtures import make_expected_event, make_ready_causal_analysis, make_scenario_set, new_forecasts_bundle, utc


def _event(**overrides) -> ExpectedEvent:
    defaults = dict(
        expected_event_id="EVT-STANDALONE", company_id="COMPANY-1", security_id="SEC-1",
        subject_kind="ResearchSynthesis", subject_id="SUBJECT-1", scenario_set_id=None,
        expected_event="Capacity expansion online.", expected_date=utc(2025, 6, 1),
        expected_window_start=None, expected_window_end=None,
        importance="HIGH", source="Q2 earnings call guidance.", resolution_status=EventResolutionStatus.UNKNOWN,
        as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
    )
    defaults.update(overrides)
    return ExpectedEvent(**defaults)


class ExpectedEventTests(unittest.TestCase):
    def test_valid_event_with_expected_date_is_accepted(self) -> None:
        event = _event()
        self.assertEqual(event.resolution_status, EventResolutionStatus.UNKNOWN)

    def test_valid_event_with_window_is_accepted(self) -> None:
        event = _event(expected_date=None, expected_window_start=utc(2025, 6, 1), expected_window_end=utc(2025, 9, 1))
        self.assertEqual(event.expected_window_start, utc(2025, 6, 1))

    def test_neither_date_nor_window_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(expected_date=None, expected_window_start=None, expected_window_end=None)

    def test_partial_window_start_only_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(expected_date=None, expected_window_start=utc(2025, 6, 1), expected_window_end=None)

    def test_partial_window_end_only_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(expected_date=None, expected_window_start=None, expected_window_end=utc(2025, 9, 1))

    def test_inverted_window_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(expected_date=None, expected_window_start=utc(2025, 9, 1), expected_window_end=utc(2025, 6, 1))

    def test_non_enum_resolution_status_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(resolution_status="UNKNOWN")

    def test_every_closed_resolution_status_is_constructible(self) -> None:
        for status in EventResolutionStatus:
            event = _event(expected_event_id=f"EVT-{status.value}", resolution_status=status)
            self.assertEqual(event.resolution_status, status)

    def test_blank_expected_event_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(expected_event="  ")

    def test_blank_importance_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(importance="")

    def test_blank_source_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _event(source="")

    def test_naive_expected_date_is_rejected(self) -> None:
        import datetime as dt
        with self.assertRaises(ValueError):
            _event(expected_date=dt.datetime(2025, 6, 1))

    def test_importance_accepts_arbitrary_free_text(self) -> None:
        # No ENGINE_SPEC-defined vocabulary for importance -- proves it
        # is not validated against an invented enum.
        event = _event(importance="mission-critical, board-level visibility")
        self.assertEqual(event.importance, "mission-critical, board-level visibility")


class ExpectationCalendarRepositoryTests(unittest.TestCase):
    def test_valid_event_persists_and_is_retrievable(self) -> None:
        bundle = new_forecasts_bundle()
        event = make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1))
        self.assertIs(bundle["calendar"].get("EVT-1"), event)

    def test_duplicate_expected_event_id_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1))

    def test_missing_scenario_set_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        with self.assertRaises(ValueError):
            make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), scenario_set_id="DOES-NOT-EXIST")

    def test_scenario_set_company_mismatch_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", company_id="COMPANY-1", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_expected_event(bundle, "EVT-1", company_id="COMPANY-2", as_of=utc(2025, 1, 3), scenario_set_id="SS-1")

    def test_valid_scenario_set_linkage_is_accepted(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        event = make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 3), scenario_set_id="SS-1")
        self.assertEqual(event.scenario_set_id, "SS-1")

    def test_pit_violation_before_scenario_set_is_rejected(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 20))
        with self.assertRaises(ValueError):
            make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 3), scenario_set_id="SS-1")

    def test_absence_is_evidence_failed_to_occur_is_a_first_class_stored_status(self) -> None:
        # Principle 7: "absence is evidence" -- a milestone that failed
        # to occur is stored explicitly, never silently dropped.
        bundle = new_forecasts_bundle()
        event = make_expected_event(bundle, "EVT-1", as_of=utc(2025, 6, 2), expected_date=utc(2025, 6, 1), resolution_status=EventResolutionStatus.FAILED_TO_OCCUR)
        self.assertEqual(bundle["calendar"].get("EVT-1").resolution_status, EventResolutionStatus.FAILED_TO_OCCUR)

    def test_for_subject_orders_by_expected_timing(self) -> None:
        bundle = new_forecasts_bundle()
        later = make_expected_event(bundle, "EVT-LATER", as_of=utc(2025, 1, 1), expected_date=utc(2025, 9, 1))
        earlier = make_expected_event(bundle, "EVT-EARLIER", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 1))
        self.assertEqual(bundle["calendar"].for_subject("ResearchSynthesis", "SUBJECT-1"), (earlier, later))

    def test_for_scenario_set_returns_only_events_referencing_that_scenario_set(self) -> None:
        bundle = new_forecasts_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_scenario_set(bundle, "SS-2", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        linked = make_expected_event(bundle, "EVT-LINKED", scenario_set_id="SS-1", as_of=utc(2025, 1, 3), expected_date=utc(2025, 6, 1))
        make_expected_event(bundle, "EVT-OTHER-SET", scenario_set_id="SS-2", as_of=utc(2025, 1, 3), expected_date=utc(2025, 6, 1))
        make_expected_event(bundle, "EVT-UNLINKED", scenario_set_id=None, as_of=utc(2025, 1, 3), expected_date=utc(2025, 6, 1))
        self.assertEqual(bundle["calendar"].for_scenario_set("SS-1"), (linked,))

    def test_for_scenario_set_with_no_matches_returns_empty(self) -> None:
        bundle = new_forecasts_bundle()
        self.assertEqual(bundle["calendar"].for_scenario_set("DOES-NOT-EXIST"), ())


class ExpectationCalendarTamperingTests(unittest.TestCase):
    def test_repository_rejects_an_event_tampered_after_construction(self) -> None:
        bundle = new_forecasts_bundle()
        event = _event(expected_event_id="EVT-1")
        object.__setattr__(event, "expected_window_start", utc(2025, 9, 1))
        object.__setattr__(event, "expected_window_end", None)
        # expected_date is still set, so this alone wouldn't fail the
        # "at least one" check -- but the partial-window check must
        # still catch a half-populated window even alongside a valid date.
        with self.assertRaises(ValueError):
            bundle["calendar"].add(event)

    def test_repository_rejects_a_resolution_status_tampered_to_a_non_member(self) -> None:
        bundle = new_forecasts_bundle()
        event = _event(expected_event_id="EVT-1")
        object.__setattr__(event, "resolution_status", "OCCURRED")
        with self.assertRaises(ValueError):
            bundle["calendar"].add(event)


if __name__ == "__main__":
    unittest.main()
