"""An explicit trading-session calendar, per the round-6 review.

Session identity must never be inferred solely from whatever dates happen
to have a price observation for one particular security: a data gap in
that one series would then silently change what "the next session" or "5
sessions later" means, and an after-hours event would incorrectly resolve
to a close that was set BEFORE the event happened. The calendar is the
single, explicit, caller-supplied source of truth for (a) which dates are
trading sessions and (b) when each session's regular session closes.

Correction (independent audit M2): each session's close is now a real,
daylight-saving-aware instant resolved in the market's own timezone (see
`ExplicitTradingCalendar`), never one naive UTC time-of-day applied to
every date.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from typing import Mapping, Optional, Sequence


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
    session dates and an explicit market timezone. Each session's close is a
    real, timezone-aware instant: `regular_close_time` -- a naive wall-clock
    time IN `market_timezone` -- on that session's own date, converted through
    the zone's own UTC offset for that date (a 4:00 PM `America/New_York`
    close is 21:00 UTC under EST and 20:00 UTC under EDT); or, for a session
    listed in `session_close_overrides` (e.g. an early close), that session's
    own explicitly supplied local close time.

    **Correction (independent audit M2).** This class previously took one
    naive UTC time-of-day applied to every session -- a documented Phase 3
    simplification that put the U.S. close at 21:00 UTC year-round. During
    daylight saving time a 4:05 PM EDT release (20:05 UTC) therefore
    resolved to the SAME session, whose 4:00 PM close had already been set
    before the release (docs/ENGINE_SPEC.md §81.3: "An after-hours release
    cannot be evaluated using a pre-release price"). `market_timezone` has
    no default: a caller must state which zone its close times are
    expressed in, so no existing naive-UTC call can silently be
    reinterpreted. A fixed-offset zone (e.g. `datetime.timezone.utc`) is a
    legitimate explicit choice for a synthetic test market.

    No close time is ever inferred from observed price timestamps, and no
    early close is invented: a session without an override closes at the
    regular time. This repository holds no authoritative early-close
    (half-day) data source; `session_close_overrides` exists so a caller
    that has one can state it explicitly, per session. A local close time
    that does not exist, or is ambiguous, on its own date (a daylight-saving
    transition) is refused rather than guessed."""

    def __init__(
        self,
        sessions: Sequence[dt.date],
        regular_close_time: dt.time,
        *,
        market_timezone: dt.tzinfo,
        session_close_overrides: Optional[Mapping[dt.date, dt.time]] = None,
    ) -> None:
        if not isinstance(regular_close_time, dt.time) or regular_close_time.tzinfo is not None:
            raise ValueError(
                "regular_close_time must be a naive wall-clock time-of-day, interpreted in market_timezone"
            )
        if not isinstance(market_timezone, dt.tzinfo):
            raise ValueError(
                f"market_timezone must be a datetime.tzinfo (e.g. zoneinfo.ZoneInfo('America/New_York')), "
                f"got {market_timezone!r}"
            )
        ordered = sorted(set(sessions))
        if not ordered:
            raise ValueError("a TradingCalendar must be given at least one session")
        overrides = dict(session_close_overrides or {})
        session_set = set(ordered)
        for session, close_time in overrides.items():
            if session not in session_set:
                raise ValueError(f"session_close_overrides names {session!r}, which is not a session on this calendar")
            if not isinstance(close_time, dt.time) or close_time.tzinfo is not None:
                raise ValueError(f"session_close_overrides[{session!r}] must be a naive local time-of-day")
        self._sessions = ordered
        self._index = {session: i for i, session in enumerate(ordered)}
        self._regular_close_time = regular_close_time
        self._market_timezone = market_timezone
        self._overrides = overrides
        # Resolved (and validated) once per session, up front.
        self._close_at = {session: self._resolve_close(session) for session in ordered}

    def _resolve_close(self, day: dt.date) -> dt.datetime:
        local_time = self._overrides.get(day, self._regular_close_time)
        wall_clock = dt.datetime.combine(day, local_time)
        # Both readings of the wall-clock time; only those that map back to it exist.
        instants = {
            instant
            for instant in (
                wall_clock.replace(tzinfo=self._market_timezone, fold=fold).astimezone(dt.timezone.utc) for fold in (0, 1)
            )
            if instant.astimezone(self._market_timezone).replace(tzinfo=None) == wall_clock
        }
        if not instants:
            raise ValueError(f"the local close {wall_clock.isoformat()} does not exist in {self._market_timezone} on {day}")
        if len(instants) > 1:
            raise ValueError(f"the local close {wall_clock.isoformat()} is ambiguous in {self._market_timezone} on {day}")
        return instants.pop()

    def session_close_at(self, session: dt.date) -> dt.datetime:
        if session in self._close_at:
            return self._close_at[session]
        return self._resolve_close(session)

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
