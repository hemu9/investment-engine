"""The frozen NYSE trading calendar for Corpus V2 -003 outcome measurement.

Captured from NYSE's own published "Holidays & Trading Hours" page, not from
memory or price data. Every holiday and early close below is copied from
that page's table and footnotes; the page's full HTML hash is recorded so
the capture can be checked. Regular close 4:00 p.m., early close 1:00 p.m.,
all times Eastern (America/New_York); the calendar resolves each close to
its real UTC instant (audit M2)."""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from investment_engine._immutable import canonical_hash
from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar

__all__ = [
    "SOURCE_URL",
    "CAPTURED_AT",
    "SOURCE_HTML_SHA256",
    "NYSE_HOLIDAYS",
    "NYSE_EARLY_CLOSES",
    "COVERAGE_START",
    "COVERAGE_END",
    "nyse_trading_calendar",
    "calendar_content_hash",
]

SOURCE_URL = "https://www.nyse.com/markets/hours-calendars"
CAPTURED_AT = dt.datetime(2026, 10, 3, 3, 5, tzinfo=dt.timezone.utc)
SOURCE_HTML_SHA256 = "79602f7be5a8f1d39c2b1cac4dd02c4c07f18cf9f92d70602834069154719bad"

_d = dt.date
NYSE_HOLIDAYS: tuple[dt.date, ...] = (
    # 2026
    _d(2026, 1, 1), _d(2026, 1, 19), _d(2026, 2, 16), _d(2026, 4, 3), _d(2026, 5, 25), _d(2026, 6, 19),
    _d(2026, 7, 3), _d(2026, 9, 7), _d(2026, 11, 26), _d(2026, 12, 25),
    # 2027
    _d(2027, 1, 1), _d(2027, 1, 18), _d(2027, 2, 15), _d(2027, 3, 26), _d(2027, 5, 31), _d(2027, 6, 18),
    _d(2027, 7, 5), _d(2027, 9, 6), _d(2027, 11, 25), _d(2027, 12, 24),
    # 2028 (no New Year's Day holiday: January 1, 2028 is a Saturday)
    _d(2028, 1, 17), _d(2028, 2, 21), _d(2028, 4, 14), _d(2028, 5, 29), _d(2028, 6, 19), _d(2028, 7, 4),
    _d(2028, 9, 4), _d(2028, 11, 23), _d(2028, 12, 25),
)
NYSE_EARLY_CLOSES: tuple[dt.date, ...] = (
    _d(2026, 11, 27), _d(2026, 12, 24), _d(2027, 11, 26), _d(2028, 7, 3), _d(2028, 11, 24),
)
_REGULAR_CLOSE = dt.time(16, 0)
_EARLY_CLOSE = dt.time(13, 0)
COVERAGE_START = _d(2026, 1, 2)
COVERAGE_END = _d(2028, 12, 29)


def _sessions() -> tuple[dt.date, ...]:
    holidays = set(NYSE_HOLIDAYS)
    day, sessions = COVERAGE_START, []
    while day <= COVERAGE_END:
        if day.weekday() < 5 and day not in holidays:
            sessions.append(day)
        day += dt.timedelta(days=1)
    return tuple(sessions)


def nyse_trading_calendar() -> ExplicitTradingCalendar:
    return ExplicitTradingCalendar(
        _sessions(), _REGULAR_CLOSE, market_timezone=ZoneInfo("America/New_York"),
        session_close_overrides={day: _EARLY_CLOSE for day in NYSE_EARLY_CLOSES},
    )


def calendar_content_hash() -> str:
    return canonical_hash({
        "source_url": SOURCE_URL, "captured_at": CAPTURED_AT.isoformat(), "source_html_sha256": SOURCE_HTML_SHA256,
        "holidays": [d.isoformat() for d in NYSE_HOLIDAYS], "early_closes": [d.isoformat() for d in NYSE_EARLY_CLOSES],
        "regular_close": _REGULAR_CLOSE.isoformat(), "early_close": _EARLY_CLOSE.isoformat(),
        "market_timezone": "America/New_York", "coverage": [COVERAGE_START.isoformat(), COVERAGE_END.isoformat()],
    })
