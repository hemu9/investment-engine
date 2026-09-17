"""Stable company/security identity, per docs/ENGINE_SPEC.md §8 and the
Phase 1 requirement to never assume ticker == company identity.

Descriptive, time-varying attributes (ticker, exchange, name, sector,
is_active, ...) deliberately do NOT live here — they live on
UniverseSnapshot (see universe.py), matching §8's own field list. Company
and Security are permanent identity anchors: a security keeps its
security_id across ticker changes; two securities can share a company_id
(multiple share classes); CorporateAction records the discrete events
(ticker changes, mergers, acquisitions, spin-offs, delistings) that connect
identities over time.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    resolve_current_per_key,
    timestamp_for_mode,
    validate_temporal_fields,
)


@dataclass(frozen=True)
class Company:
    """A permanent, ticker-independent company identity."""

    company_id: str
    legal_name: str
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )


@dataclass(frozen=True)
class Security:
    """A permanent, ticker-independent security identity, linked to exactly
    one company. Multiple share classes are multiple Security rows sharing
    the same company_id."""

    security_id: str
    company_id: str
    cik: Optional[str]
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )


class CorporateActionType(Enum):
    TICKER_CHANGE = "TICKER_CHANGE"
    SYMBOL_REUSE = "SYMBOL_REUSE"
    MERGER = "MERGER"
    ACQUISITION = "ACQUISITION"
    SPIN_OFF = "SPIN_OFF"
    DELISTING = "DELISTING"


@dataclass(frozen=True)
class CorporateAction:
    """A discrete, dated event connecting one or two security identities.

    `related_security_id` is the acquirer (for MERGER/ACQUISITION), the
    spun-off child (for SPIN_OFF), or the new security_id a ticker moved to
    (for TICKER_CHANGE/SYMBOL_REUSE, if modeled as a distinct security_id);
    None for a DELISTING with no successor.
    """

    action_id: str
    action_type: CorporateActionType
    primary_security_id: str
    related_security_id: Optional[str]
    description: str
    effective_at: dt.datetime
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )


class CompanyRepository(ABC):
    @abstractmethod
    def add(self, company: Company) -> None: ...

    @abstractmethod
    def get(self, company_id: str) -> Optional[Company]: ...


class InMemoryCompanyRepository(CompanyRepository):
    def __init__(self) -> None:
        self._companies: dict[str, Company] = {}

    def add(self, company: Company) -> None:
        if company.company_id in self._companies:
            raise ValueError(f"company_id {company.company_id!r} already exists; identities are permanent")
        self._companies[company.company_id] = company

    def get(self, company_id: str) -> Optional[Company]:
        return self._companies.get(company_id)


class SecurityRepository(ABC):
    @abstractmethod
    def add(self, security: Security) -> None: ...

    @abstractmethod
    def get(self, security_id: str) -> Optional[Security]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[Security, ...]: ...


class InMemorySecurityRepository(SecurityRepository):
    def __init__(self) -> None:
        self._securities: dict[str, Security] = {}

    def add(self, security: Security) -> None:
        if security.security_id in self._securities:
            raise ValueError(f"security_id {security.security_id!r} already exists; identities are permanent")
        self._securities[security.security_id] = security

    def get(self, security_id: str) -> Optional[Security]:
        return self._securities.get(security_id)

    def for_company(self, company_id: str) -> tuple[Security, ...]:
        return tuple(s for s in self._securities.values() if s.company_id == company_id)


class CorporateActionRepository(ABC):
    @abstractmethod
    def add(self, action: CorporateAction) -> None: ...

    @abstractmethod
    def research_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[CorporateAction, ...]: ...

    @abstractmethod
    def operational_replay_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[CorporateAction, ...]: ...


class InMemoryCorporateActionRepository(CorporateActionRepository):
    """Corporate actions are an append-only event log — each action_id is
    its own key, so there is never more than one version per key; the
    shared temporal engine is used purely for its as-of visibility check."""

    def __init__(self) -> None:
        self._store = AppendOnlyStore(key_fn=lambda a: a.action_id)

    def add(self, action: CorporateAction) -> None:
        self._store.add(action)

    def _involving(self, security_id: str, as_of: dt.datetime, mode: AsOfMode) -> tuple[CorporateAction, ...]:
        # Correction (Phase 1 review round 5, point 1): the round-4 fix
        # filtered INDIVIDUAL VERSIONS by security before resolution — but
        # an action_id's correcting version (e.g. amended from involving A
        # to involving C) would then be filtered OUT of A's scope, leaving
        # only the stale original version to "resolve" against nothing,
        # incorrectly resurrecting a superseded version for A.
        #
        # Correct order: (1) select CANDIDATE action_ids using only
        # information eligible under `mode` by `as_of` — i.e. does SOME
        # knowable-by-T version of this action_id involve security_id;
        # (2) preserve each candidate's COMPLETE version history
        # (unfiltered by security, so a correction can properly supersede
        # its original); (3) resolve each candidate action_id's current
        # version the normal way; (4) filter the RESOLVED winners by
        # whether they still involve security_id. An action_id with no
        # knowable-by-T version ever involving security_id never becomes a
        # candidate at all, so an unrelated action's own ambiguity still
        # cannot block this query.
        all_actions = self._store.all()
        candidate_ids = {
            a.action_id  # type: ignore[attr-defined]
            for a in all_actions
            if timestamp_for_mode(a, mode) <= as_of  # type: ignore[arg-type]
            and (a.primary_security_id == security_id or a.related_security_id == security_id)  # type: ignore[attr-defined]
        }
        if not candidate_ids:
            return ()
        scoped = [a for a in all_actions if a.action_id in candidate_ids]  # type: ignore[attr-defined]
        resolved = resolve_current_per_key(scoped, lambda a: a.action_id, as_of, mode)
        return tuple(
            a
            for a in resolved
            if a.primary_security_id == security_id or a.related_security_id == security_id  # type: ignore[attr-defined]
        )

    def research_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[CorporateAction, ...]:
        return self._involving(security_id, as_of, AsOfMode.RESEARCH)

    def operational_replay_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[CorporateAction, ...]:
        return self._involving(security_id, as_of, AsOfMode.OPERATIONAL_REPLAY)
