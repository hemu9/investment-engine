"""Benchmark B (`docs/ENGINE_SPEC.md` §§22-23: "change + repricing") --
the real, deterministic `RepricingEngine`'s §22 raw repricing vector for
every candidate Benchmark A already promotes.

**Decision already resolved (owner instruction).** Benchmark B's
candidate population is exactly Benchmark A's promoted set
(`benchmark_a_promoted_candidate_ids`); its content is the raw,
unfiltered `EventRepricing` vector -- event-day/+1/+5 session returns,
market/sector excess return, blocking reasons, `EconomicInterpretabilityStatus`,
`RepricingClassification` -- with `UNKNOWN` classification a legitimate
answer and no threshold invented here or anywhere in this module. This
module adds no second detector, no filtering, no score: it is a read of
one more real, already-approved deterministic engine
(`repricing.repricing_engine.RepricingEngine`), applied to the exact
candidate identity Benchmark A already established, exactly as
Benchmark A itself is a read of one stage of the real pipeline one stage
earlier than the full engine's own output (`benchmark_a.py`'s own module
docstring).

**Same-run candidate identity, not a same-run price query.** Benchmark A
reads `run_result.run_result.change_discovery_outcomes` for free --
candidate identity was already produced by the one real engine run.
Resolving a promoted `candidate_id` back to its real `ChangeCandidate`
(for `company_id`/`security_id`/`event_time`/`detected_at`) needs the
run's own `ChangeCandidateRepository`, which `ChangeDiscoveryOutcome`
deliberately does not duplicate (it carries `candidate_id`/
`candidate_status` only) and which `HistoricalCaseRunResult` does not
expose either -- callers must supply it explicitly (see
`tests/evaluation/corpus_cases.py`'s `build_corpus_with_bundle()`), the
same explicit-dependency discipline `run_historical_case()` itself
already uses for `repos`.

**Real-world security mapping is never assumed, never fabricated.** Of
the 13 DEVELOPMENT cases' 5 Benchmark-A-promoted candidates, only two
(`MERCK`/`MRK`, `DOW-NARRATIVE-NUANCE`/`DOW`) have a real-world ticker at
all; the three "-BRIDGE" cases use synthetic security-id namespaces
(`HON-BRIDGE`, `MCD-BRIDGE`, `DOW-PRICING-BRIDGE`) built only to
demonstrate pipeline mechanics on real text with a synthetic numeric
baseline (`corpus_cases_bridge.py`'s own docstring) and have no
real-world market counterpart under any possible data source. A
candidate's `security_id` is attempted against real market data only if
the caller's own `real_world_ticker_by_security_id` mapping explicitly
names it; every other candidate is honestly reported as having no
real-world security mapping (`has_real_world_security_mapping=False`,
`event_repricing=None`) rather than silently skipped or fabricated
against a security no real price was ever wired for.

**Partial vectors are the existing `EventRepricing` semantics, not a new
completeness rule.** This module introduces no additional nullability
rule of its own: whichever fields `RepricingEngine.evaluate_event_repricing`
could not compute (e.g. `sector_excess_return`, when no
`UniverseSnapshot`/sector-benchmark mapping was wired for a security)
stay `None` with that engine's own typed `RepricingBlockingReason`,
exactly as for any other caller of that engine.

**Correction (independent review, found real): the repricing anchor was
wrong.** `ChangeCandidate.event_time` (per `discovery_engine.py`:
`event_time = current_state.effective_at`) is the underlying metric's own
fiscal/accounting effective date -- when the fact was TRUE, never when a
market participant could have known it. §22 is an "immediate repricing
gate" keyed to when information reaches the market, so the correct
`RepricingEngine.evaluate_event_repricing(event_time=...)` argument is
`ChangeCandidate.publicly_available_at` -- when a market participant
could actually know it -- not `event_time`. For `CASE-MERCK-SUCCESS-1`
these differ by nearly two months (`event_time=2025-12-31` fiscal
year-end vs. `publicly_available_at=2026-02-24T21:15:30Z`, the real
10-K filing's own disclosure instant); anchoring on `event_time` there
measured market behavior around a date with no public announcement at
all, not a genuine market reaction. `CASE-DOW-NARRATIVE-NUANCE-1`'s two
fields already coincide, so its own real repricing result is unchanged
by this fix.

`ChangeCandidate.event_time` itself is NOT modified anywhere by this
correction (the owner's own explicit instruction) -- only this module's
OWN choice of which field to pass as `RepricingEngine`'s `event_time`
argument changes. Both concepts remain visible and distinct on
`BenchmarkBRepricing`: `underlying_fact_effective_at`
(`ChangeCandidate.event_time`, the fiscal/accounting fact) and
`repricing_anchor_at` (`ChangeCandidate.publicly_available_at`, the
actual argument passed to `RepricingEngine`, and therefore also what
ends up on the nested `EventRepricing.event_time`). An after-hours
`publicly_available_at` (as MERCK's real 21:15:30 UTC filing instant is,
relative to this corpus's own ~21:00 UTC session-close convention) is
handled entirely by `RepricingEngine`'s own existing
`TradingCalendar.first_session_at_or_after` logic -- no new after-hours
handling is introduced here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

import datetime as dt

from investment_engine.change_discovery.change_candidate import ChangeCandidateRepository
from investment_engine.evaluation.benchmark_a import benchmark_a_promoted_candidate_ids
from investment_engine.evaluation.historical_case import EvaluationPartition, HistoricalCaseRunResult
from investment_engine.repricing.event_repricing import EventRepricing
from investment_engine.repricing.repricing_engine import RepricingEngine

__all__ = [
    "BenchmarkBRepricing",
    "BenchmarkBComparison",
    "compute_benchmark_b_repricings",
    "compute_benchmark_b_repricings_across_cases",
]


@dataclass(frozen=True)
class BenchmarkBRepricing:
    """One Benchmark-A-promoted candidate's raw repricing outcome -- or,
    honestly, the structural absence of one when no real-world market
    data source was ever wired for its security. Never a score, never a
    filter: every candidate `benchmark_a_promoted_candidate_ids` names
    appears here exactly once, whichever branch applies."""

    candidate_id: str
    company_id: str
    security_id: str
    underlying_fact_effective_at: dt.datetime
    """`ChangeCandidate.event_time`: when the underlying metric fact was
    true (e.g. a fiscal period end) -- never passed to `RepricingEngine`;
    kept here only so the distinction from `repricing_anchor_at` stays
    visible on the output, never silently collapsed into one timestamp."""
    repricing_anchor_at: dt.datetime
    """`ChangeCandidate.publicly_available_at`: when a market participant
    could actually know this information -- the real §22 repricing
    anchor, passed as `RepricingEngine.evaluate_event_repricing`'s own
    `event_time` argument (and therefore also `EventRepricing.event_time`
    on `event_repricing` below, when populated)."""
    has_real_world_security_mapping: bool
    event_repricing: Optional[EventRepricing]

    def __post_init__(self) -> None:
        if not self.has_real_world_security_mapping and self.event_repricing is not None:
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: event_repricing must be None when "
                "has_real_world_security_mapping is False -- Benchmark B never attempts, and never "
                "fabricates, a repricing computation for a security_id with no real-world market data source"
            )
        if self.has_real_world_security_mapping and self.event_repricing is None:
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: event_repricing must be populated whenever "
                "has_real_world_security_mapping is True -- RepricingEngine.evaluate_event_repricing() "
                "always returns a fully-formed EventRepricing (an UNKNOWN classification/blocking_reason "
                "is a legitimate answer, never represented as a missing record)"
            )


@dataclass(frozen=True)
class BenchmarkBComparison:
    """One case's Benchmark B output. `repricings` is a tuple, never a
    dict keyed for lookup convenience and never reordered by any
    completeness/severity judgment -- it is emitted in
    `benchmark_a_promoted_candidate_ids`'s own sorted candidate_id order,
    so Benchmark A's and Benchmark B's candidate identity for one case
    are trivially, structurally comparable."""

    case_id: str
    partition: EvaluationPartition
    repricings: tuple[BenchmarkBRepricing, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "repricings", tuple(self.repricings))

    @property
    def candidate_ids(self) -> tuple[str, ...]:
        return tuple(r.candidate_id for r in self.repricings)


def compute_benchmark_b_repricings(
    run_result: HistoricalCaseRunResult,
    *,
    change_candidates: ChangeCandidateRepository,
    repricing_engine: RepricingEngine,
    real_world_ticker_by_security_id: Mapping[str, str],
) -> BenchmarkBComparison:
    """Benchmark B's own output for one case: `repricing_engine`'s real
    §22 vector for every Benchmark-A-promoted candidate in `run_result` --
    same candidate identity as Benchmark A, no second detector, no
    filtering, no score, no new completeness rule.

    `change_candidates` must be the SAME run's `ChangeCandidateRepository`
    (e.g. `tests/evaluation/corpus_cases.py`'s `build_corpus_with_bundle()`
    -- `bundle["change_candidates"]`) -- never a second, independently
    constructed one, which could silently diverge from the candidates
    `run_result` itself was produced from.

    `real_world_ticker_by_security_id` is the caller's own explicit
    declaration of which `ChangeCandidate.security_id`s have a real,
    independently-verifiable market-data mapping wired into
    `repricing_engine`'s own `PriceObservationRepository`. A
    `security_id` absent from it is reported as having no real-world
    security mapping -- never silently attempted against a security the
    caller never actually wired real prices for, and never a KeyError.

    **Correction (independent review, found real): this function
    previously took an explicit, caller-supplied `as_of` parameter.**
    Benchmark A and the full engine are both evaluated at exactly
    `run_result.case.evaluation_date` -- the historical information
    boundary `historical_case.py`'s own module docstring establishes as
    this harness's central "what could a diligent researcher have known
    by T" question. An independently-chosen, later Benchmark B `as_of`
    (the removed parameter was tested with 2026-09-30, long after every
    DEVELOPMENT case's own `evaluation_date`) let FUTURE price sessions
    that had not yet occurred as of the historical cutoff leak into the
    comparison -- Benchmark A/B would then no longer be answering the
    same "what was knowable at the same cutoff" question, which is the
    entire point of comparing them. There is no longer a parameter to
    get this wrong: the `RepricingEngine.evaluate_event_repricing` cutoff
    is always `run_result.case.evaluation_date`, exactly matching Benchmark
    A's own boundary. A session genuinely still in the future as of that
    date correctly yields `None` with the engine's own existing
    `NO_PRICE_FOR_SESSION`/similar blocking reason -- never backfilled
    from this module's own later knowledge of what actually happened;
    that is `outcomes`/subsequent-evaluation's job, not Benchmark B's.
    """
    as_of = run_result.case.evaluation_date
    promoted_ids = benchmark_a_promoted_candidate_ids(run_result)
    repricings: list[BenchmarkBRepricing] = []
    for candidate_id in promoted_ids:
        candidate = change_candidates.get(candidate_id)
        if candidate is None:
            raise ValueError(
                f"candidate_id {candidate_id!r} is PROMOTED per Benchmark A but has no corresponding "
                "ChangeCandidate in the supplied change_candidates repository -- Benchmark A and "
                "Benchmark B must read the same real candidate identity from the same run"
            )
        ticker = real_world_ticker_by_security_id.get(candidate.security_id)
        if ticker is None:
            repricings.append(
                BenchmarkBRepricing(
                    candidate_id=candidate_id,
                    company_id=candidate.company_id,
                    security_id=candidate.security_id,
                    underlying_fact_effective_at=candidate.event_time,
                    repricing_anchor_at=candidate.publicly_available_at,
                    has_real_world_security_mapping=False,
                    event_repricing=None,
                )
            )
            continue
        # §22's repricing anchor is PUBLIC AVAILABILITY, not the
        # underlying fact's own effective date -- see this module's own
        # corrected docstring. candidate.event_time is read only for
        # underlying_fact_effective_at below, never passed to the engine.
        event_repricing = repricing_engine.evaluate_event_repricing(
            company_id=candidate.company_id,
            security_id=ticker,
            event_time=candidate.publicly_available_at,
            as_of=as_of,
            detected_at=candidate.detected_at,
            event_reference_id=candidate.candidate_id,
        )
        repricings.append(
            BenchmarkBRepricing(
                candidate_id=candidate_id,
                company_id=candidate.company_id,
                security_id=candidate.security_id,
                underlying_fact_effective_at=candidate.event_time,
                repricing_anchor_at=candidate.publicly_available_at,
                has_real_world_security_mapping=True,
                event_repricing=event_repricing,
            )
        )
    return BenchmarkBComparison(
        case_id=run_result.case.case_id,
        partition=run_result.case.partition,
        repricings=tuple(repricings),
    )


def compute_benchmark_b_repricings_across_cases(
    run_results: Sequence[HistoricalCaseRunResult],
    *,
    change_candidates: ChangeCandidateRepository,
    repricing_engine: RepricingEngine,
    real_world_ticker_by_security_id: Mapping[str, str],
) -> tuple[BenchmarkBComparison, ...]:
    """One `BenchmarkBComparison` per case -- never blended into an
    aggregate. Mirrors `compare_benchmark_a_across_cases`'s own hard
    single-partition invariant exactly, for the identical reason: mixing
    `DEVELOPMENT` and `VALIDATION`/`HIDDEN_TEST` results in one call would
    silently conflate methodologically distinct evaluation sets. Each
    case's own repricing cutoff is its own `run_result.case.evaluation_date`
    (see `compute_benchmark_b_repricings`'s own corrected docstring) --
    there is no single shared `as_of` across cases to pass here even in
    principle, since different cases legitimately have different
    evaluation dates."""
    partitions = {r.case.partition for r in run_results}
    if len(partitions) > 1:
        raise ValueError(
            "compute_benchmark_b_repricings_across_cases() received run_results spanning more than one "
            f"partition ({sorted(p.value for p in partitions)}) -- comparisons must be computed within a "
            "single partition at a time; mixing partitions would silently conflate methodologically "
            "distinct evaluation sets."
        )
    return tuple(
        compute_benchmark_b_repricings(
            r,
            change_candidates=change_candidates,
            repricing_engine=repricing_engine,
            real_world_ticker_by_security_id=real_world_ticker_by_security_id,
        )
        for r in run_results
    )
