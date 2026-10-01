"""`ExplicitTradingCalendar`'s per-session, daylight-saving-aware close
instants (independent audit M2).

The calendar previously applied one naive UTC time-of-day (21:00) to every
session, so during U.S. daylight saving time -- when the 4:00 PM New York
close is 20:00 UTC -- a 4:05 PM EDT release resolved to the SAME session,
whose close had already been set before the release (docs/ENGINE_SPEC.md
§81.3: "An after-hours release cannot be evaluated using a pre-release
price"). Every close here is resolved in the market's own timezone.

Exact-at-close boundary: the event session is "the first session whose close
is AT OR AFTER the event's exact timestamp" -- the approved Phase 3 round-6
rule (docs/PHASE_3_CHECKPOINT.md), unchanged here and pinned explicitly
below. The early-close override in `EarlyCloseOverrideTests` is caller-supplied
test data exercising the mechanism, not an authoritative exchange calendar
(this repository has none)."""

from __future__ import annotations

import datetime as dt
import unittest
from zoneinfo import ZoneInfo

from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar

from tests.repricing.fixtures import add_price, new_engine_bundle

_NEW_YORK = ZoneInfo("America/New_York")
_UTC = dt.timezone.utc


def _utc(*args) -> dt.datetime:
    return dt.datetime(*args, tzinfo=_UTC)


def _ny(*args) -> dt.datetime:
    return dt.datetime(*args, tzinfo=_NEW_YORK)


def _us_calendar(*sessions: dt.date, overrides=None) -> ExplicitTradingCalendar:
    return ExplicitTradingCalendar(sessions, dt.time(16, 0), market_timezone=_NEW_YORK, session_close_overrides=overrides)


# Consecutive U.S. weekdays straddling both 2026 daylight-saving transitions (Mar 8, Nov 1).
_JULY = (dt.date(2026, 7, 20), dt.date(2026, 7, 21), dt.date(2026, 7, 22))
_NOVEMBER = (dt.date(2026, 11, 16), dt.date(2026, 11, 17), dt.date(2026, 11, 18))


class SessionCloseInstantTests(unittest.TestCase):
    def test_the_same_local_close_is_21_utc_under_est_and_20_utc_under_edt(self) -> None:
        calendar = _us_calendar(dt.date(2026, 1, 29), dt.date(2026, 7, 21))
        self.assertEqual(calendar.session_close_at(dt.date(2026, 1, 29)), _utc(2026, 1, 29, 21, 0))
        self.assertEqual(calendar.session_close_at(dt.date(2026, 7, 21)), _utc(2026, 7, 21, 20, 0))

    def test_closes_follow_each_daylight_saving_transition(self) -> None:
        calendar = _us_calendar(dt.date(2026, 3, 6), dt.date(2026, 3, 9), dt.date(2026, 10, 30), dt.date(2026, 11, 2))
        self.assertEqual(calendar.session_close_at(dt.date(2026, 3, 6)), _utc(2026, 3, 6, 21, 0))  # Fri, EST
        self.assertEqual(calendar.session_close_at(dt.date(2026, 3, 9)), _utc(2026, 3, 9, 20, 0))  # Mon, EDT
        self.assertEqual(calendar.session_close_at(dt.date(2026, 10, 30)), _utc(2026, 10, 30, 20, 0))  # Fri, EDT
        self.assertEqual(calendar.session_close_at(dt.date(2026, 11, 2)), _utc(2026, 11, 2, 21, 0))  # Mon, EST

    def test_every_close_is_timezone_aware(self) -> None:
        close = _us_calendar(dt.date(2026, 7, 21)).session_close_at(dt.date(2026, 7, 21))
        self.assertIsNotNone(close.tzinfo)
        self.assertEqual(close.utcoffset(), dt.timedelta(0))


class AfterHoursSessionAssignmentTests(unittest.TestCase):
    def test_a_4_05_pm_edt_release_resolves_to_the_next_session(self) -> None:
        # The audit's summer case: 2026-07-21T20:05Z is AFTER that day's real 20:00Z close.
        # Pre-fix (one naive 21:00 UTC close): resolved to 2026-07-21 itself.
        calendar = _us_calendar(*_JULY)
        self.assertEqual(_ny(2026, 7, 21, 16, 5), _utc(2026, 7, 21, 20, 5))
        self.assertEqual(calendar.first_session_at_or_after(_ny(2026, 7, 21, 16, 5)), dt.date(2026, 7, 22))

    def test_a_4_05_pm_est_release_still_resolves_to_the_next_session(self) -> None:
        calendar = _us_calendar(*_NOVEMBER)
        self.assertEqual(calendar.first_session_at_or_after(_ny(2026, 11, 17, 16, 5)), dt.date(2026, 11, 18))

    def test_close_boundaries_under_edt_and_est(self) -> None:
        for sessions, day in ((_JULY, dt.date(2026, 7, 21)), (_NOVEMBER, dt.date(2026, 11, 17))):
            calendar = _us_calendar(*sessions)
            close = calendar.session_close_at(day)
            next_session = calendar.session_offset(day, 1)
            with self.subTest(day=day):
                self.assertEqual(calendar.first_session_at_or_after(close - dt.timedelta(seconds=1)), day)  # just before
                # Exactly at close: the approved Phase 3 round-6 rule ("close at or after
                # the event") -- the close is not set BEFORE an event at that same instant.
                self.assertEqual(calendar.first_session_at_or_after(close), day)
                self.assertEqual(calendar.first_session_at_or_after(close + dt.timedelta(seconds=1)), next_session)  # just after

    def test_a_pre_market_release_resolves_to_that_same_days_session(self) -> None:
        calendar = _us_calendar(*_JULY)
        self.assertEqual(calendar.first_session_at_or_after(_ny(2026, 7, 21, 7, 0)), dt.date(2026, 7, 21))


class EndToEndAfterHoursRepricingTests(unittest.TestCase):
    """Through the real `RepricingEngine`: a 4:05 PM EDT disclosure is never
    measured against the close that was set five minutes before it."""

    def test_the_summer_after_hours_event_is_measured_from_the_next_sessions_close(self) -> None:
        calendar = _us_calendar(*_JULY)
        bundle = new_engine_bundle(trading_calendar=calendar)
        for observation_id, day, close in (("P-20", 20, 100.0), ("P-21", 21, 110.0), ("P-22", 22, 99.0)):
            session = dt.date(2026, 7, day)
            add_price(bundle, observation_id, "SEC-1", session, close, publicly_available_at=calendar.session_close_at(session))
        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1", event_time=_ny(2026, 7, 21, 16, 5), as_of=_utc(2026, 7, 31),
        )
        self.assertEqual(result.event_session_date, dt.date(2026, 7, 22))
        self.assertEqual(result.prior_session_date, dt.date(2026, 7, 21))
        self.assertEqual(result.event_close, 99.0)  # never 110.0, set before the release
        self.assertAlmostEqual(result.event_day_return, 99.0 / 110.0 - 1.0)


class EarlyCloseOverrideTests(unittest.TestCase):
    """A caller-supplied per-session override (e.g. a known 1:00 PM early
    close) -- test data exercising the mechanism, not an authoritative
    exchange calendar."""

    def test_an_overridden_session_closes_at_its_own_local_time(self) -> None:
        early = dt.date(2026, 11, 27)
        calendar = _us_calendar(dt.date(2026, 11, 25), early, dt.date(2026, 11, 30), overrides={early: dt.time(13, 0)})
        self.assertEqual(calendar.session_close_at(early), _utc(2026, 11, 27, 18, 0))
        self.assertEqual(calendar.session_close_at(dt.date(2026, 11, 25)), _utc(2026, 11, 25, 21, 0))  # unaffected
        self.assertEqual(calendar.first_session_at_or_after(_ny(2026, 11, 27, 12, 59)), early)
        self.assertEqual(calendar.first_session_at_or_after(_ny(2026, 11, 27, 13, 30)), dt.date(2026, 11, 30))

    def test_no_early_close_is_ever_invented(self) -> None:
        # Without an explicit override, the day after Thanksgiving closes at the regular time.
        calendar = _us_calendar(dt.date(2026, 11, 27))
        self.assertEqual(calendar.session_close_at(dt.date(2026, 11, 27)), _utc(2026, 11, 27, 21, 0))


class CalendarConstructionTests(unittest.TestCase):
    def test_market_timezone_is_required_never_assumed(self) -> None:
        with self.assertRaises(TypeError):
            ExplicitTradingCalendar([dt.date(2026, 7, 21)], dt.time(16, 0))  # pre-M2 call shape

    def test_market_timezone_must_be_a_tzinfo(self) -> None:
        with self.assertRaises(ValueError):
            ExplicitTradingCalendar([dt.date(2026, 7, 21)], dt.time(16, 0), market_timezone="America/New_York")

    def test_close_time_must_be_naive_local_wall_clock(self) -> None:
        with self.assertRaises(ValueError):
            ExplicitTradingCalendar([dt.date(2026, 7, 21)], dt.time(16, 0, tzinfo=_UTC), market_timezone=_NEW_YORK)

    def test_an_override_for_a_non_session_or_with_a_zone_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            _us_calendar(dt.date(2026, 7, 21), overrides={dt.date(2026, 7, 22): dt.time(13, 0)})
        with self.assertRaises(ValueError):
            _us_calendar(dt.date(2026, 7, 21), overrides={dt.date(2026, 7, 21): dt.time(13, 0, tzinfo=_UTC)})

    def test_a_local_close_that_does_not_exist_or_is_ambiguous_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not exist"):  # 2:30 AM never happens on 2026-03-08 (spring forward)
            ExplicitTradingCalendar([dt.date(2026, 3, 8)], dt.time(2, 30), market_timezone=_NEW_YORK)
        with self.assertRaisesRegex(ValueError, "ambiguous"):  # 1:30 AM happens twice on 2026-11-01 (fall back)
            ExplicitTradingCalendar([dt.date(2026, 11, 1)], dt.time(1, 30), market_timezone=_NEW_YORK)


if __name__ == "__main__":
    unittest.main()
