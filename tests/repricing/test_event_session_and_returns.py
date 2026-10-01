"""Event-session timing (round-5 decision 4) and exact return-window
arithmetic (round-5 decision 5)."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import RepricingBlockingReason, RepricingClassification
from tests.repricing.fixtures import add_price, new_engine_bundle, utc

_TRADING_CLOSES = {
    dt.date(2025, 5, 30): 100.0,  # Friday (prior session)
    dt.date(2025, 6, 2): 110.0,  # Monday (event session)
    dt.date(2025, 6, 3): 111.0,  # Tue, +1 session
    dt.date(2025, 6, 4): 112.0,  # Wed, +2
    dt.date(2025, 6, 5): 113.0,  # Thu, +3
    dt.date(2025, 6, 6): 114.0,  # Fri, +4
    dt.date(2025, 6, 9): 115.0,  # Mon, +5 sessions
}


def _seed_series(bundle, security_id="SEC-1") -> None:
    for trading_date, close in _TRADING_CLOSES.items():
        available_at = dt.datetime.combine(trading_date, dt.time(21, 0), tzinfo=dt.timezone.utc)
        add_price(
            bundle, f"OBS-{security_id}-{trading_date.isoformat()}", security_id, trading_date, close,
            publicly_available_at=available_at,
        )


class ExactWeekdayEventTests(unittest.TestCase):
    def test_event_on_a_trading_day_resolves_to_that_same_session(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.event_session_date, dt.date(2025, 6, 2))
        self.assertEqual(result.prior_session_date, dt.date(2025, 5, 30))
        self.assertEqual(result.prior_close, 100.0)
        self.assertEqual(result.event_close, 110.0)
        self.assertAlmostEqual(result.event_day_return, 110.0 / 100.0 - 1.0)
        self.assertEqual(result.one_day_session_date, dt.date(2025, 6, 3))
        self.assertAlmostEqual(result.one_day_return, 111.0 / 110.0 - 1.0)
        self.assertEqual(result.five_day_session_date, dt.date(2025, 6, 9))
        self.assertAlmostEqual(result.five_day_return, 115.0 / 110.0 - 1.0)
        self.assertIsNone(result.blocking_reason)


class AfterHoursAndWeekendEventTests(unittest.TestCase):
    def test_a_weekend_event_resolves_forward_to_the_next_trading_session(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 5, 31, 12, 0),  # Saturday
            as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.event_session_date, dt.date(2025, 6, 2))
        self.assertEqual(result.prior_session_date, dt.date(2025, 5, 30))
        self.assertAlmostEqual(result.event_day_return, 110.0 / 100.0 - 1.0)

    def test_an_after_hours_event_resolves_forward_to_the_next_trading_session(self) -> None:
        # Round-6 review, issue 2: an event AFTER a session's close must
        # resolve to the NEXT session, never use that session's own close
        # (which was set BEFORE the event happened). The test calendar's
        # sessions close at 21:00 UTC (tests/repricing/fixtures.py); an
        # event at 23:00 UTC on 6/2 happens after 6/2's own close, so it
        # must resolve to 6/3, not 6/2.
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 23, 0),  # after the 21:00 close on 6/2
            as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.event_session_date, dt.date(2025, 6, 3))
        self.assertEqual(result.prior_session_date, dt.date(2025, 6, 2))
        # The event close is 6/3's own close (111.0), NOT a close that
        # predates the event (110.0 on 6/2).
        self.assertEqual(result.event_close, 111.0)
        self.assertAlmostEqual(result.event_day_return, 111.0 / 110.0 - 1.0)

    def test_an_event_shortly_before_close_still_uses_that_same_session(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 20, 59),  # 1 minute before the 21:00 close
            as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.event_session_date, dt.date(2025, 6, 2))
        self.assertEqual(result.event_close, 110.0)

    def test_an_explicit_event_session_override_bypasses_calendar_resolution(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 23, 0),  # would normally resolve to 6/3
            as_of=utc(2025, 6, 10),
            event_session_override=dt.date(2025, 6, 2),
        )

        self.assertEqual(result.event_session_date, dt.date(2025, 6, 2))
        self.assertEqual(result.event_close, 110.0)


class ReturnArithmeticEdgeCaseTests(unittest.TestCase):
    def test_no_prior_session_blocks_with_no_prior_close(self) -> None:
        bundle = new_engine_bundle()
        # Only the event-day price exists — no prior session at all.
        add_price(
            bundle, "OBS-ONLY", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21, 0),
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        # The calendar always has a session before 6/2 (it spans
        # 2015-2035); that session simply has no price observation, which
        # is NO_PRICE_FOR_SESSION, not "no session available".
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)
        self.assertIsNone(result.event_day_return)

    def test_no_price_at_all_blocks_with_no_price_for_session(self) -> None:
        bundle = new_engine_bundle()
        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 10),
        )
        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        # The calendar resolves an event session (6/2 is a weekday) even
        # though no PriceObservation exists there at all.
        self.assertEqual(result.event_session_date, dt.date(2025, 6, 2))
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

    def test_a_calendar_with_no_session_at_all_before_the_event_reports_no_trading_session(self) -> None:
        from investment_engine.repricing import ExplicitTradingCalendar

        # A calendar that starts ON the event day — there is no session
        # before it at all, which is a distinct condition from "a session
        # exists but has no price".
        narrow_calendar = ExplicitTradingCalendar([dt.date(2025, 6, 2)], dt.time(21, 0), market_timezone=dt.timezone.utc)
        bundle = new_engine_bundle(trading_calendar=narrow_calendar)
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE)

    def test_missing_one_and_five_day_sessions_carry_explicit_blocking_reasons(self) -> None:
        # Round-6 review, issue 6: 1d/5d being unavailable must still carry
        # an explicit, specific reason of their own — even though the
        # overall event repricing is NOT blocked (event_day_return
        # succeeded, so the top-level blocking_reason stays None).
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21, 0))
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21, 0))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 10),
        )

        self.assertIsNotNone(result.event_day_return)
        self.assertIsNone(result.one_day_return)
        self.assertIsNone(result.five_day_return)
        self.assertIsNone(result.blocking_reason)
        # 6/2 is a Monday, so 6/3 (Tue, +1 session) and 6/9 (Mon, +5
        # sessions) both exist on the calendar but have no price data —
        # NO_PRICE_FOR_SESSION, not silently None with no explanation.
        self.assertEqual(result.one_day_session_date, dt.date(2025, 6, 3))
        self.assertEqual(result.one_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)
        self.assertEqual(result.five_day_session_date, dt.date(2025, 6, 9))
        self.assertEqual(result.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

    def test_a_calendar_edge_with_no_session_available_for_five_day_is_reported_distinctly(self) -> None:
        from investment_engine.repricing import ExplicitTradingCalendar

        # A calendar that ends 2 sessions after the event — the 5-day
        # session simply doesn't exist on the calendar at all, which is
        # NO_TRADING_SESSION_AVAILABLE, distinct from NO_PRICE_FOR_SESSION.
        narrow_calendar = ExplicitTradingCalendar(
            [dt.date(2025, 5, 30), dt.date(2025, 6, 2), dt.date(2025, 6, 3), dt.date(2025, 6, 4)],
            dt.time(21, 0), market_timezone=dt.timezone.utc,
        )
        bundle = new_engine_bundle(trading_calendar=narrow_calendar)
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))
        add_price(bundle, "OBS-1D", "SEC-1", dt.date(2025, 6, 3), 111.0, publicly_available_at=utc(2025, 6, 3, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0),
            as_of=utc(2025, 6, 10),
        )

        self.assertIsNotNone(result.one_day_return)
        self.assertIsNone(result.five_day_session_date)
        self.assertIsNone(result.five_day_return)
        self.assertEqual(result.five_day_blocking_reason, RepricingBlockingReason.NO_TRADING_SESSION_AVAILABLE)


if __name__ == "__main__":
    unittest.main()
