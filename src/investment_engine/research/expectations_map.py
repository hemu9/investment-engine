"""ExpectationsMap: the single, queryable per-company/as_of view tying
together what the market's valuation appears to require, the evidence
behind that inference, and the alternative ways it could be wrong.

Per the kickoff instruction, ReverseDCF ("Phase 4") is ONE source of
evidence about market expectations, never the sole definition of
consensus, and its own freshness/applicability limitations must remain
VISIBLE downstream rather than silently disappearing once wrapped in a
higher-level object. This module enforces that the same way every other
Phase 5+ object enforces its own "copy but verify" discipline
(`research.expectations.ExpectationsInterpretation`'s own precedent,
applied one hop further): `treated_as_meaningful_market_expectation`,
`reverse_dcf_gap_status`, `valuation_date_gap_days`, and
`fundamentals_effective_at` are all copied from the REAL, underlying
`ExpectationsGap` (reached via the cited `ExpectationsInterpretation`)
and RE-VERIFIED against it at repository storage time -- an
`ExpectationsMap` can never claim a fresher or more meaningful valuation
signal than the real Phase 4 record actually supports. A large gap
between the fundamentals snapshot and the market price used (e.g. 818
days) is carried forward explicitly as `valuation_date_gap_days`, never
laundered into an unqualified "SOLVED, therefore current" claim -- and,
per the Round-2 correction below, never classified as "stale" or "fresh"
by this module either. Whether a given gap is material depends on the
issuer's reporting cadence, delinquency, accounting period type, and
whether a newer point-in-time filing exists -- none of which this module
has visibility into. `describe_reverse_dcf_status()` reports the gap as
a plain fact (days) and stops there; a fixed day-count threshold (an
earlier version of this module used 180 days) is not justified by the
methodology and has been removed.

Purely an AGGREGATOR of already-existing, already-validated objects
(`ExpectationsInterpretation`, `ResearchSynthesis`, `AlternativeHypothesis`)
by reference -- mirrors `research.synthesis.ResearchSynthesis`'s own
"references + structured relationships, never a second database of every
prior component's fields" shape. No semantic function is needed to
construct one: which ids to include is an orchestration decision the
caller already made by running the upstream roles, not a judgment this
module makes.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.expectations.enums import GapStatus
from investment_engine.expectations.expectations_gap import ExpectationsGapRepository
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import context_association_mismatch_reason
from investment_engine.research.alternative_hypothesis import AlternativeHypothesisRepository
from investment_engine.research.expectations import ExpectationsInterpretationRepository
from investment_engine.research.synthesis import ResearchSynthesisRepository

__all__ = [
    "ExpectationsMap",
    "ExpectationsMapRepository",
    "InMemoryExpectationsMapRepository",
    "describe_reverse_dcf_status",
]


@dataclass(frozen=True)
class ExpectationsMap:
    """The per-company/as_of view: what the market appears to require
    (via `expectations_interpretation_id`), the broader evidence synthesis
    behind it (`research_synthesis_id`), and the open alternative ways
    that view could be wrong (`alternative_hypothesis_ids`). Always fully
    populated, whether or not any of the three is available -- a company
    with zero usable ReverseDCF evidence and zero synthesis but real
    alternative hypotheses is a legitimate, auditable
    `ExpectationsMap`, not an error.
    """

    map_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    expectations_interpretation_id: Optional[str]
    research_synthesis_id: Optional[str]
    alternative_hypothesis_ids: tuple[str, ...]

    # Copied verbatim from the real ExpectationsGap (reached via the cited
    # ExpectationsInterpretation) and re-verified at storage time -- see
    # module docstring. All four are None together exactly when
    # expectations_interpretation_id is None; never partially populated.
    treated_as_meaningful_market_expectation: Optional[bool]
    reverse_dcf_gap_status: Optional[GapStatus]
    valuation_date_gap_days: Optional[int]
    fundamentals_effective_at: Optional[dt.datetime]

    unresolved_ambiguities: tuple[str, ...]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if self.fundamentals_effective_at is not None:
            require_timezone_aware("fundamentals_effective_at", self.fundamentals_effective_at)

        object.__setattr__(self, "alternative_hypothesis_ids", tuple(self.alternative_hypothesis_ids))
        object.__setattr__(self, "unresolved_ambiguities", tuple(self.unresolved_ambiguities))

        reverse_dcf_fields = (
            self.treated_as_meaningful_market_expectation, self.reverse_dcf_gap_status,
        )
        if self.expectations_interpretation_id is None:
            if any(f is not None for f in reverse_dcf_fields) or self.valuation_date_gap_days is not None or self.fundamentals_effective_at is not None:
                raise ValueError(
                    "treated_as_meaningful_market_expectation/reverse_dcf_gap_status/valuation_date_gap_days/"
                    "fundamentals_effective_at must all be None when expectations_interpretation_id is None -- "
                    "there is no ReverseDCF-derived signal to describe"
                )
        else:
            if self.treated_as_meaningful_market_expectation is None or self.reverse_dcf_gap_status is None:
                raise ValueError(
                    "treated_as_meaningful_market_expectation and reverse_dcf_gap_status must be populated "
                    "whenever expectations_interpretation_id is set"
                )
            if not isinstance(self.reverse_dcf_gap_status, GapStatus):
                raise ValueError(f"reverse_dcf_gap_status must be a GapStatus member, got {self.reverse_dcf_gap_status!r}")
            # valuation_date_gap_days/fundamentals_effective_at are only
            # ever populated on a genuinely SOLVED (or otherwise numerically
            # evaluated) gap that actually resolved a fundamentals snapshot
            # -- an unsolved gap legitimately has neither, exactly mirroring
            # ExpectationsGap's own invariant (reverse_dcf.py).
            if (self.valuation_date_gap_days is None) != (self.fundamentals_effective_at is None):
                raise ValueError(
                    "valuation_date_gap_days and fundamentals_effective_at must be both None or both set"
                )


def describe_reverse_dcf_status(expectations_map: ExpectationsMap) -> str:
    """A plain, deterministic, always-accurate human-readable summary of
    what ReverseDCF does and does not establish for this map -- computed
    fresh from the map's own verified fields every time, never itself a
    stored field that could drift out of sync with them.

    Round-2 correction: this function reports `valuation_date_gap_days`
    as a FACT ("the valuation snapshot is N day(s) older than the market
    date used"), never as a semantic classification such as "stale" or
    "fresh"/"current." An earlier version applied a fixed 180-day cutoff;
    that threshold was not justified by the methodology -- freshness
    materiality depends on the issuer's reporting cadence, delinquency,
    accounting period type, and whether a newer point-in-time filing
    exists, none of which this function has visibility into. Deciding
    whether a given gap matters is left to the caller (or a future,
    issuer-cadence-aware component), never asserted here.
    """
    if expectations_map.expectations_interpretation_id is None:
        return "ReverseDCF: no interpretation available -- market expectations were not derived from Phase 4 for this map."
    status = expectations_map.reverse_dcf_gap_status.value
    if not expectations_map.treated_as_meaningful_market_expectation:
        return (
            f"ReverseDCF: {status}, but NOT treated as a meaningful market expectation "
            "(model inapplicable, underidentified, or never solved) -- no precise implied assumption is available."
        )
    gap_days = expectations_map.valuation_date_gap_days
    if gap_days is None:
        return f"ReverseDCF: {status}, meaningful, but no valuation-date freshness metadata was recorded."
    return (
        f"ReverseDCF: {status}, meaningful; the valuation snapshot is {gap_days} day(s) older than the market "
        "date used. Materiality of this gap depends on issuer reporting cadence, filing delinquency, and "
        "accounting period type, and is not assessed here."
    )


class ExpectationsMapRepository(ABC):
    @abstractmethod
    def add(self, expectations_map: ExpectationsMap) -> None: ...

    @abstractmethod
    def get(self, map_id: str) -> Optional[ExpectationsMap]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[ExpectationsMap, ...]: ...


class InMemoryExpectationsMapRepository(ExpectationsMapRepository):
    def __init__(
        self,
        expectations_interpretations: ExpectationsInterpretationRepository,
        expectations_gaps: ExpectationsGapRepository,
        research_syntheses: Optional[ResearchSynthesisRepository] = None,
        alternative_hypotheses: Optional[AlternativeHypothesisRepository] = None,
    ) -> None:
        self._interpretations = expectations_interpretations
        self._gaps = expectations_gaps
        self._syntheses = research_syntheses
        self._hypotheses = alternative_hypotheses
        self._by_id: dict[str, ExpectationsMap] = {}

    def add(self, expectations_map: ExpectationsMap) -> None:
        if expectations_map.map_id in self._by_id:
            raise ValueError(f"map_id {expectations_map.map_id!r} already exists; expectations maps are permanent")
        self._validate(expectations_map)
        self._by_id[expectations_map.map_id] = expectations_map

    def _validate(self, m: ExpectationsMap) -> None:
        if m.expectations_interpretation_id is not None:
            interpretation = self._interpretations.get(m.expectations_interpretation_id)
            if interpretation is None:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} references expectations_interpretation_id "
                    f"{m.expectations_interpretation_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=interpretation.company_id, context_security_id=interpretation.security_id,
                target_company_id=m.company_id, target_security_id=m.security_id,
                context_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ExpectationsMap {m.map_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=m.as_of_time, dependent_recorded_at=m.recorded_at,
                dependency_publicly_available_at=interpretation.as_of_time, dependency_recorded_at=interpretation.recorded_at,
                dependent_label=f"ExpectationsMap {m.map_id!r}",
                dependency_label=f"its cited ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )

            gap = self._gaps.get(interpretation.expectations_gap_id)
            if gap is None:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r}'s cited ExpectationsInterpretation "
                    f"{interpretation.interpretation_id!r} references expectations_gap_id "
                    f"{interpretation.expectations_gap_id!r}, which does not exist"
                )
            if m.reverse_dcf_gap_status != gap.gap_status:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} claims reverse_dcf_gap_status={m.reverse_dcf_gap_status}, "
                    f"which does not match the real ExpectationsGap {gap.expectations_gap_id!r}'s actual "
                    f"{gap.gap_status}"
                )
            if m.treated_as_meaningful_market_expectation != interpretation.treated_as_meaningful_market_expectation:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} claims "
                    f"treated_as_meaningful_market_expectation={m.treated_as_meaningful_market_expectation}, which "
                    f"does not match the real ExpectationsInterpretation's actual "
                    f"{interpretation.treated_as_meaningful_market_expectation}"
                )
            if m.valuation_date_gap_days != gap.valuation_date_gap_days:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} claims valuation_date_gap_days={m.valuation_date_gap_days}, "
                    f"which does not match the real ExpectationsGap {gap.expectations_gap_id!r}'s actual "
                    f"{gap.valuation_date_gap_days}"
                )
            if m.fundamentals_effective_at != gap.fundamentals_effective_at:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} claims fundamentals_effective_at={m.fundamentals_effective_at}, "
                    f"which does not match the real ExpectationsGap {gap.expectations_gap_id!r}'s actual "
                    f"{gap.fundamentals_effective_at}"
                )

        if m.research_synthesis_id is not None:
            if self._syntheses is None:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} references a research_synthesis_id but no "
                    "ResearchSynthesisRepository was supplied to validate it against"
                )
            synthesis = self._syntheses.get(m.research_synthesis_id)
            if synthesis is None:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} references research_synthesis_id {m.research_synthesis_id!r}, "
                    "which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=synthesis.company_id, context_security_id=synthesis.security_id,
                target_company_id=m.company_id, target_security_id=m.security_id,
                context_label=f"ResearchSynthesis {synthesis.synthesis_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ExpectationsMap {m.map_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=m.as_of_time, dependent_recorded_at=m.recorded_at,
                dependency_publicly_available_at=synthesis.as_of_time, dependency_recorded_at=synthesis.recorded_at,
                dependent_label=f"ExpectationsMap {m.map_id!r}",
                dependency_label=f"its cited ResearchSynthesis {synthesis.synthesis_id!r}",
            )

        if m.alternative_hypothesis_ids and self._hypotheses is None:
            raise ValueError(
                f"ExpectationsMap {m.map_id!r} references alternative_hypothesis_ids but no "
                "AlternativeHypothesisRepository was supplied to validate them against"
            )
        for hypothesis_id in m.alternative_hypothesis_ids:
            hypothesis = self._hypotheses.get(hypothesis_id)
            if hypothesis is None:
                raise ValueError(
                    f"ExpectationsMap {m.map_id!r} references alternative_hypothesis_id {hypothesis_id!r}, "
                    "which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=hypothesis.company_id, context_security_id=hypothesis.security_id,
                target_company_id=m.company_id, target_security_id=m.security_id,
                context_label=f"AlternativeHypothesis {hypothesis.hypothesis_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"ExpectationsMap {m.map_id!r}: {mismatch}")

    def get(self, map_id: str) -> Optional[ExpectationsMap]:
        return self._by_id.get(map_id)

    def for_company(self, company_id: str) -> tuple[ExpectationsMap, ...]:
        return tuple(m for m in self._by_id.values() if m.company_id == company_id)
