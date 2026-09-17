"""An explicit trading-session calendar, per the round-6 review.

Session identity must never be inferred solely from whatever dates happen
to have a price observation for one particular security: a data gap in
that one series would then silently change what "the next session" or "5
sessions later" means, and an after-hours event would incorrectly resolve
to a close that was set BEFORE the event happened. The calendar is the
single, explicit, caller-supplied source of truth for (a) which dates are
trading sessions and (b) when each session's regular session closes.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from typing import Optional, Sequence


class TradingCalendar(ABC):
    @abstractmethod
    def session_close_at(self, session: dt.date) -> dt.datetime:
        """The timezone-aware instant at which `session` closes. Used to
        decide whether an event happened before or after a given
        session's close — never inferred from when a price happened to
        become available in this engine's own repositories."""

    @abstractmethod
    def first_session_at_or_after(self, moment: dt.datetime) -> Optional[dt.date]:
        """The first session whose close is at or after `moment`: the
        first session an event AT `moment` could actually be reflected
        in. An event occurring after a session's close therefore resolves
        to the NEXT session, never that session's own already-set close."""

    @abstractmethod
    def session_before(self, session: dt.date) -> Optional[dt.date]:
        """The session immediately preceding `session` on the calendar."""

    @abstractmethod
    def session_offset(self, session: dt.date, offset: int) -> Optional[dt.date]:
        """The session `offset` positions after (or before, if negative)
        `session` on the calendar, or None past either end of the known
        calendar. A gap in one security's own price series never changes
        what this offset means — that is the entire point of this type
        existing separately from PriceObservationRepository."""

    @abstractmethod
    def session_on_or_before(self, target: dt.date) -> Optional[dt.date]:
        """The latest session on or before `target`."""


class ExplicitTradingCalendar(TradingCalendar):
    """A calendar built directly from a caller-supplied, explicit list of
    session dates. `session_close_time` is a single naive UTC time-of-day
    applied uniformly to every session — a documented Phase 3
    simplification (no per-exchange or daylight-saving-aware close time;
    see the Phase 3 checkpoint's known limitations)."""

    def __init__(self, sessions: Sequence[dt.date], session_close_time: dt.time) -> None:
        if session_close_time.tzinfo is not None:
            raise ValueError("session_close_time must be a naive time-of-day, interpreted as UTC")
        ordered = sorted(set(sessions))
        if not ordered:
            raise ValueError("a TradingCalendar must be given at least one session")
        self._sessions = ordered
        self._index = {session: i for i, session in enumerate(ordered)}
        self._close_time = session_close_time

    def session_close_at(self, session: dt.date) -> dt.datetime:
        return dt.datetime.combine(session, self._close_time, tzinfo=dt.timezone.utc)

    def first_session_at_or_after(self, moment: dt.datetime) -> Optional[dt.date]:
        for session in self._sessions:
            if self.session_close_at(session) >= moment:
                return session
        return None

    def session_before(self, session: dt.date) -> Optional[dt.date]:
        index = self._index.get(session)
        if index is None:
            earlier = [s for s in self._sessions if s < session]
            return earlier[-1] if earlier else None
        return self._sessions[index - 1] if index > 0 else None

    def session_offset(self, session: dt.date, offset: int) -> Optional[dt.date]:
        index = self._index.get(session)
        if index is None:
            return None
        target = index + offset
        if 0 <= target < len(self._sessions):
            return self._sessions[target]
        return None

    def session_on_or_before(self, target: dt.date) -> Optional[dt.date]:
        candidates = [s for s in self._sessions if s <= target]
        return candidates[-1] if candidates else None
