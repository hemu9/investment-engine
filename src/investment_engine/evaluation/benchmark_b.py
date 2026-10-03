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

**Real-world security mapping is never assumed, never fabricated, and --
correction (independent review, found real) -- never an arbitrary loose
dictionary either.** Of the 13 DEVELOPMENT cases' 5 Benchmark-A-promoted
candidates, two (`MERCK`/`MRK`, `DOW-NARRATIVE-NUANCE`/`DOW`) already use
their own real ticker as `ChangeCandidate.security_id` -- an IDENTITY
mapping, declared via `real_world_identity_security_ids` (a plain
collection of security_ids this caller is asserting already equal their
own real ticker; nothing more to verify, since no remapping happens at
all). The three "-BRIDGE" cases use synthetic security-id namespaces
(`HON-BRIDGE`, `MCD-BRIDGE`, `DOW-PRICING-BRIDGE`) that are NOT
themselves real tickers (`corpus_cases_bridge.py`'s own docstring) --
remapping one of these to a real ticker requires an actual, evidence-
grounded `bridge_security_mapping.BridgeCandidateSecurityMapping` for
that EXACT `candidate_id`, never a bare string. A prior version of this
function took `real_world_ticker_by_security_id: Mapping[str, str]`, an
arbitrary caller-supplied dict that could assert e.g. `"HON-BRIDGE":
"TSLA"` with nothing to stop it -- the mapping PROOF
(`construct_bridge_candidate_security_mapping()`'s own fail-closed
evidence verification) existed but did not actually constrain what
reached `RepricingEngine`. It is now structurally impossible to supply
a non-identity remap without going through that proof: `candidate_id`
and `evaluation_security_id` are both re-checked against the candidate
actually being repriced (see `compute_benchmark_b_repricings`), and the
real ticker that ends up passed to `RepricingEngine` is always exactly
`mapping.real_world_repricing_security_id` -- visible on the output via
the new `repricing_security_id` field, never a value this function
invents. A candidate matching neither path is honestly reported as
having no real-world security mapping (`has_real_world_security_mapping=False`,
`repricing_security_id=None`, `event_repricing=None`) rather than
silently skipped or fabricated against a security no real price was ever
wired for.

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
gate" keyed to when information reaches the market, so `event_time` is
never the anchor (for `CASE-MERCK-SUCCESS-1` it is the 2025-12-31 fiscal
year-end, a date with no public announcement at all).
`ChangeCandidate.event_time` itself is NOT modified anywhere (the owner's
own explicit instruction); it stays visible, distinct from the anchor, as
`BenchmarkBRepricing.underlying_fact_effective_at`.

**Second correction (independent audit H1, found real): public
availability is not first disclosure.** That fix then passed
`ChangeCandidate.publicly_available_at` straight to `RepricingEngine`. For
an XBRL-derived candidate that timestamp is the periodic filing's own
acceptance instant (`market_data.py`'s `_ensure_filing_document`) -- a
LATEST plausible availability bound: the correct, conservative value for
point-in-time gating (a fact is never treated as known before the filing
carrying it was public), but the wrong market-reaction anchor whenever the
issuer published the same figures earlier. An earlier version of this
docstring called `CASE-MERCK-SUCCESS-1`'s anchor (its FY2025 10-K's
acceptance, 2026-02-24T21:15:30Z) "the real 10-K filing's own disclosure
instant". It was not the disclosure: per SEC EDGAR, Merck furnished its
FY2025 earnings release (Form 8-K, Item 2.02) on 2026-02-03, before the
U.S. open -- fifteen sessions earlier. The reported "immediate" reaction
(session 2026-02-25: -1.19% event-day, -2.03% vs. SPY) measured an
unrelated session after the market had already absorbed the news,
biasing Benchmark B toward "not yet repriced" on exactly the engine's
autonomous XBRL path.

Benchmark B therefore anchors ONLY on a verified issuer primary
disclosure (`RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED`):
the candidate's own current-period evidence document
(`current_state.source_id`) must resolve, through the caller-supplied
`real_evidence_lookup`, to a `RealEvidenceSource` whose `disclosure_role`
is `DisclosureRole.ISSUER_PRIMARY_DISCLOSURE` and whose own publication
instant equals the candidate's `publicly_available_at`. Anything else --
including every XBRL filing fact, even when an earlier release of the same
figures exists elsewhere in the same corpus -- is
`FIRST_DISCLOSURE_NOT_ESTABLISHED`: reported explicitly, with no repricing
vector computed at all, never dropped and never anchored on a guessed
earlier time. No filing-to-release linkage is inferred anywhere (building
one is separate, evidence-backed work), and there is no parameter through
which a caller could assert an anchor timestamp directly. Every timestamp
stays visible and distinct on `BenchmarkBRepricing`:
`underlying_fact_effective_at` (fiscal fact), `candidate_publicly_available_at`
(the PIT-gating availability), and `repricing_anchor_at` (the verified
first-disclosure instant actually passed to `RepricingEngine`, and
therefore also `EventRepricing.event_time`; `None` when not established).
Correction (audit F2): that verified disclosure must also identify, by its
own typed `real_security_id`, the very security about to be repriced --
on the identity path as well as the bridge path. A mismatch (e.g. a case
that wires another issuer's release to this candidate) is refused with a
`ValueError` before `RepricingEngine` is invoked, so no `EventRepricing` is
computed or persisted -- the same refusal convention as every other
source-identity mismatch in this module and in `bridge_security_mapping.py`.
After-hours/session resolution remains entirely `RepricingEngine`'s own
existing `TradingCalendar.first_session_at_or_after` logic -- unchanged
here (its single-close-time DST limitation is a separate, known finding).

**Evidence provenance (independent audit H3).** Every `BenchmarkBRepricing`
and `BenchmarkBComparison` carries its case's own
`HistoricalEvaluationCase.evidence_provenance` verbatim, so a repricing
vector computed for a candidate built on synthetic/fixture-authored inputs
says so on its own face. `evidence_realism_status` (a bridge mapping's
narrower, document-level statement about the comparison's SOURCE
documents) is kept alongside it, never instead of it; a case claiming
`GENUINE_HISTORICAL` while its own bridge mapping reports a synthetic
prior baseline is refused as contradictory.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Collection, Mapping, Optional, Sequence

import datetime as dt

from investment_engine.change_discovery.change_candidate import ChangeCandidate, ChangeCandidateRepository
from investment_engine.evaluation.benchmark_a import benchmark_a_promoted_candidate_ids
from investment_engine.evaluation.bridge_security_mapping import (
    BridgeCandidateSecurityMapping,
    DisclosureRole,
    EvidenceRealismStatus,
    RealEvidenceSource,
)
from investment_engine.evaluation.historical_case import CaseEvidenceProvenance, EvaluationPartition, HistoricalCaseRunResult
from investment_engine.evaluation.materiality_provenance import MaterialityRuleDescriptor
from investment_engine.repricing.event_repricing import EventRepricing
from investment_engine.repricing.repricing_engine import RepricingEngine

__all__ = [
    "RepricingAnchorStatus",
    "BenchmarkBRepricing",
    "BenchmarkBComparison",
    "compute_benchmark_b_repricings",
    "compute_benchmark_b_repricings_across_cases",
]


class RepricingAnchorStatus(Enum):
    """Whether a candidate has a verified §22 market-reaction anchor at all
    (module docstring, audit H1 correction). Never inferred from a
    timestamp's value, a document's id, or its type."""

    ISSUER_PRIMARY_DISCLOSURE_VERIFIED = "ISSUER_PRIMARY_DISCLOSURE_VERIFIED"
    """The candidate's own current-period evidence document resolves to the
    issuer's primary disclosure of that information, published at exactly
    the candidate's own `publicly_available_at` -- that instant is the
    anchor."""

    FIRST_DISCLOSURE_NOT_ESTABLISHED = "FIRST_DISCLOSURE_NOT_ESTABLISHED"
    """Nothing establishes the candidate's `publicly_available_at` as the
    first public disclosure of its information (e.g. an XBRL fact whose
    timestamp is a 10-K/10-Q acceptance, possibly weeks after the earnings
    release that published it). No repricing vector is computed: a
    latest-bound timestamp is right for point-in-time gating but would
    measure the wrong session as the market's reaction."""


@dataclass(frozen=True)
class BenchmarkBRepricing:
    """One Benchmark-A-promoted candidate's raw repricing outcome -- or,
    honestly, the structural absence of one: when no real-world market
    data source was ever wired for its security, or when no verified
    first-disclosure anchor exists for it (audit H1). Never a score, never
    a filter: every candidate `benchmark_a_promoted_candidate_ids` names
    appears here exactly once, whichever branch applies."""

    candidate_id: str
    company_id: str
    security_id: str
    underlying_fact_effective_at: dt.datetime
    """`ChangeCandidate.event_time`: when the underlying metric fact was
    true (e.g. a fiscal period end) -- never passed to `RepricingEngine`;
    kept here only so the distinction from the anchor stays visible on the
    output, never silently collapsed into one timestamp."""
    candidate_publicly_available_at: dt.datetime
    """`ChangeCandidate.publicly_available_at`: the point-in-time-gating
    availability of the candidate's fact -- possibly only a LATEST bound
    (e.g. a periodic filing's acceptance instant). Reported for visibility;
    never itself the reaction anchor unless verified (audit H1)."""
    repricing_anchor_status: RepricingAnchorStatus
    repricing_anchor_at: Optional[dt.datetime]
    """The verified issuer-primary-disclosure instant actually passed to
    `RepricingEngine.evaluate_event_repricing` as its `event_time` (and
    therefore also `EventRepricing.event_time`). `None` iff
    `repricing_anchor_status` is `FIRST_DISCLOSURE_NOT_ESTABLISHED`."""
    repricing_anchor_document_version_id: Optional[str]
    """The real source document whose own publication instant IS
    `repricing_anchor_at` -- traceability for the anchor. `None` iff the
    anchor is not established."""
    has_real_world_security_mapping: bool
    repricing_security_id: Optional[str]
    """The real ticker a repricing is (or, when no anchor is established,
    would be) computed against -- `candidate.security_id` itself for an
    identity mapping, or exactly `mapping.real_world_repricing_security_id`
    for a bridge mapping; `None` iff `has_real_world_security_mapping` is
    `False`. Exposed so the output itself proves which real security was
    used, rather than forcing a reader to re-join against whatever
    mapping inputs this function happened to be called with."""
    evidence_realism_status: Optional[EvidenceRealismStatus]
    """The bridge candidate's own `BridgeCandidateSecurityMapping.realism_status`
    -- a document-level statement about whether the comparison's SOURCE
    documents are real. `None` for an identity-mapped or unmapped candidate
    (neither went through that characterization) -- never a guessed status.
    Never a substitute for `evidence_provenance`."""
    evidence_provenance: CaseEvidenceProvenance
    """The case's own `HistoricalEvaluationCase.evidence_provenance`, carried
    verbatim (audit H3): whether ANY input behind this candidate's case is
    synthetic or fixture-authored."""
    event_repricing: Optional[EventRepricing]

    def __post_init__(self) -> None:
        if not isinstance(self.repricing_anchor_status, RepricingAnchorStatus):
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: repricing_anchor_status must be a RepricingAnchorStatus member, "
                f"got {self.repricing_anchor_status!r}"
            )
        if not isinstance(self.evidence_provenance, CaseEvidenceProvenance):
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: evidence_provenance must be a CaseEvidenceProvenance member, "
                f"got {self.evidence_provenance!r}"
            )
        anchor_verified = self.repricing_anchor_status is RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED
        if anchor_verified != (self.repricing_anchor_at is not None) or anchor_verified != (
            self.repricing_anchor_document_version_id is not None
        ):
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: repricing_anchor_at and repricing_anchor_document_version_id "
                "must both be populated iff repricing_anchor_status is ISSUER_PRIMARY_DISCLOSURE_VERIFIED -- a "
                "reaction anchor never exists without its verified source, and never without verification"
            )
        if self.repricing_anchor_at is not None and self.repricing_anchor_at > self.candidate_publicly_available_at:
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: repricing_anchor_at ({self.repricing_anchor_at!r}) is after the "
                f"candidate's own publicly_available_at ({self.candidate_publicly_available_at!r}) -- a first public "
                "disclosure can never be later than a latest-bound availability"
            )
        if self.has_real_world_security_mapping != (self.repricing_security_id is not None):
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: repricing_security_id must be populated iff "
                "has_real_world_security_mapping is True"
            )
        should_have_vector = self.has_real_world_security_mapping and anchor_verified
        if should_have_vector and self.event_repricing is None:
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: event_repricing must be populated whenever a real-world "
                "security mapping AND a verified first-disclosure anchor both exist -- "
                "RepricingEngine.evaluate_event_repricing() always returns a fully-formed EventRepricing (an UNKNOWN "
                "classification/blocking_reason is a legitimate answer, never represented as a missing record)"
            )
        if not should_have_vector and self.event_repricing is not None:
            raise ValueError(
                f"candidate_id {self.candidate_id!r}: event_repricing must be None without both a real-world security "
                "mapping and a verified first-disclosure anchor -- Benchmark B never attempts, and never fabricates, a "
                "repricing computation for a security with no real market data or for an unestablished anchor"
            )
        if self.event_repricing is not None:
            if self.event_repricing.security_id != self.repricing_security_id:
                raise ValueError(
                    f"candidate_id {self.candidate_id!r}: event_repricing.security_id "
                    f"({self.event_repricing.security_id!r}) does not match repricing_security_id "
                    f"({self.repricing_security_id!r}) -- these must always agree"
                )
            if self.event_repricing.event_time != self.repricing_anchor_at:
                raise ValueError(
                    f"candidate_id {self.candidate_id!r}: event_repricing.event_time ({self.event_repricing.event_time!r}) "
                    f"does not match the verified repricing_anchor_at ({self.repricing_anchor_at!r})"
                )


@dataclass(frozen=True)
class BenchmarkBComparison:
    """One case's Benchmark B output. `repricings` is a tuple, never a
    dict keyed for lookup convenience and never reordered by any
    completeness/severity judgment -- it is emitted in
    `benchmark_a_promoted_candidate_ids`'s own sorted candidate_id order,
    so Benchmark A's and Benchmark B's candidate identity for one case
    are trivially, structurally comparable. `evidence_provenance` is the
    case's own (audit H3), and every repricing must carry the same value.
    `materiality_rule` is the run's own (audit M3): every row is a
    Benchmark A promotion, i.e. a candidate that rule made MATERIAL --
    `None` = no rule supplied, never a canonical rule."""

    case_id: str
    partition: EvaluationPartition
    evidence_provenance: CaseEvidenceProvenance
    repricings: tuple[BenchmarkBRepricing, ...]
    materiality_rule: Optional[MaterialityRuleDescriptor]

    def __post_init__(self) -> None:
        object.__setattr__(self, "repricings", tuple(self.repricings))
        if not isinstance(self.evidence_provenance, CaseEvidenceProvenance):
            raise ValueError(f"evidence_provenance must be a CaseEvidenceProvenance member, got {self.evidence_provenance!r}")
        if self.materiality_rule is not None and not isinstance(self.materiality_rule, MaterialityRuleDescriptor):
            raise ValueError(f"materiality_rule must be a MaterialityRuleDescriptor or None, got {self.materiality_rule!r}")
        for repricing in self.repricings:
            if repricing.evidence_provenance is not self.evidence_provenance:
                raise ValueError(
                    f"case {self.case_id!r}: repricing {repricing.candidate_id!r} carries evidence_provenance "
                    f"{repricing.evidence_provenance!r}, not the case's own {self.evidence_provenance!r}"
                )

    @property
    def candidate_ids(self) -> tuple[str, ...]:
        return tuple(r.candidate_id for r in self.repricings)


def _resolve_repricing_security(
    candidate: ChangeCandidate,
    *,
    real_world_identity_security_ids: Collection[str],
    bridge_security_mappings: Mapping[str, BridgeCandidateSecurityMapping],
) -> tuple[Optional[str], Optional[EvidenceRealismStatus]]:
    """Resolves the real ticker (if any) to reprice `candidate` against,
    and the `EvidenceRealismStatus` to surface alongside it. Returns
    `(None, None)` when neither path applies -- never a guess, never a
    fabricated ticker."""
    if candidate.security_id in real_world_identity_security_ids:
        return candidate.security_id, None

    mapping = bridge_security_mappings.get(candidate.candidate_id)
    if mapping is None:
        return None, None

    # Correction (independent review, found real): the proof a
    # BridgeCandidateSecurityMapping represents is only meaningful if it
    # is actually FOR the candidate being repriced -- both checks below
    # are re-verified here, not merely assumed from the dict key, so a
    # caller cannot smuggle in a mapping built for a different candidate
    # (or a different security namespace) under this candidate_id's key.
    if mapping.candidate_id != candidate.candidate_id:
        raise ValueError(
            f"bridge_security_mappings[{candidate.candidate_id!r}] has its own candidate_id "
            f"{mapping.candidate_id!r}, which does not match the key it was supplied under -- refusing a "
            "mismatched mapping"
        )
    if mapping.evaluation_security_id != candidate.security_id:
        raise ValueError(
            f"candidate_id {candidate.candidate_id!r}'s own security_id {candidate.security_id!r} does not "
            f"match its supplied BridgeCandidateSecurityMapping's evaluation_security_id "
            f"{mapping.evaluation_security_id!r} -- refusing a mismatched mapping"
        )
    return mapping.real_world_repricing_security_id, mapping.realism_status


def _resolve_repricing_anchor(
    candidate: ChangeCandidate,
    *,
    real_evidence_lookup: Callable[[str], Optional[RealEvidenceSource]],
) -> tuple[RepricingAnchorStatus, Optional[RealEvidenceSource]]:
    """Establishes `candidate`'s §22 market-reaction anchor, or reports that
    none is established (module docstring, audit H1 correction). VERIFIED
    only when the candidate's OWN current-period evidence document resolves
    to the issuer's primary disclosure of that information, published at
    exactly the candidate's own `publicly_available_at`. Every other case --
    no current state, an unresolvable source (e.g. an XBRL filing document),
    or a source not established as the primary disclosure -- is
    `FIRST_DISCLOSURE_NOT_ESTABLISHED`; nothing here ever reaches for an
    earlier document, a guessed time, or the candidate's own timestamp as a
    fallback. A lookup that answers for a different alias, or a primary
    disclosure whose own publication instant disagrees with the candidate's,
    is an integrity failure and raises -- never a silent substitution."""
    if candidate.current_state is None:
        return RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED, None
    source_id = candidate.current_state.source_id
    evidence = real_evidence_lookup(source_id)
    if evidence is None:
        return RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED, None
    if evidence.requested_source_id != source_id:
        raise ValueError(
            f"candidate {candidate.candidate_id!r}: real_evidence_lookup({source_id!r}) returned a RealEvidenceSource "
            f"whose own requested_source_id is {evidence.requested_source_id!r} -- refusing a lookup result that does "
            "not claim to resolve the exact alias it was asked for"
        )
    if evidence.disclosure_role is not DisclosureRole.ISSUER_PRIMARY_DISCLOSURE:
        return RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED, None
    if evidence.source_publicly_available_at != candidate.publicly_available_at:
        raise ValueError(
            f"candidate {candidate.candidate_id!r}'s own publicly_available_at ({candidate.publicly_available_at!r}) "
            f"does not match its primary-disclosure source's own publication instant "
            f"({evidence.source_publicly_available_at!r}) -- refusing an inconsistent anchor"
        )
    return RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED, evidence


def compute_benchmark_b_repricings(
    run_result: HistoricalCaseRunResult,
    *,
    change_candidates: ChangeCandidateRepository,
    repricing_engine: RepricingEngine,
    real_world_identity_security_ids: Collection[str],
    bridge_security_mappings: Mapping[str, BridgeCandidateSecurityMapping],
    real_evidence_lookup: Callable[[str], Optional[RealEvidenceSource]],
) -> BenchmarkBComparison:
    """Benchmark B's own output for one case: `repricing_engine`'s real
    §22 vector for every Benchmark-A-promoted candidate in `run_result`
    that has both a real-world security mapping and a verified
    first-disclosure anchor -- same candidate identity as Benchmark A, no
    second detector, no filtering, no score, no new completeness rule. A
    candidate lacking either is still reported, with its own explicit
    reason and no vector.

    `change_candidates` must be the SAME run's `ChangeCandidateRepository`
    (e.g. `tests/evaluation/corpus_cases.py`'s `build_corpus_with_bundle()`
    -- `bundle["change_candidates"]`) -- never a second, independently
    constructed one, which could silently diverge from the candidates
    `run_result` itself was produced from.

    **Correction (independent review, found real): a real security is now
    resolved through exactly two paths, neither an arbitrary dict
    entry.** `real_world_identity_security_ids` is a plain collection of
    `ChangeCandidate.security_id`s the caller asserts ALREADY equal their
    own real ticker (e.g. `{"MRK", "DOW"}`) -- an identity mapping, with
    nothing to remap and therefore nothing further to verify.
    `bridge_security_mappings` (keyed by `candidate_id`) supplies an
    actual, evidence-grounded `bridge_security_mapping.BridgeCandidateSecurityMapping`
    for any candidate whose real repricing security differs from its own
    `security_id` -- the ONLY way such a remap can happen at all, since
    that type can only be constructed via
    `construct_bridge_candidate_security_mapping()`'s own fail-closed
    real-evidence verification. A candidate matching neither path is
    reported as having no real-world security mapping -- never silently
    attempted against a security the caller never actually wired real
    prices for, and never a KeyError. See `bridge_security_mapping.py`'s
    own module docstring for the full mapping-construction discipline.

    **Correction (independent audit H1): the anchor must be a verified
    first disclosure.** `real_evidence_lookup` (the same caller-supplied,
    corpus-specific lookup `construct_bridge_candidate_security_mapping()`
    takes) is required: it is the only way an anchor can be established
    (`_resolve_repricing_anchor`). A lookup that resolves nothing leaves
    every candidate `FIRST_DISCLOSURE_NOT_ESTABLISHED` -- fail closed. For a
    bridge candidate, the anchor's source must also be the very document
    its own mapping verified as its current-period evidence.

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
    evidence_provenance = run_result.case.evidence_provenance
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
        ticker, realism_status = _resolve_repricing_security(
            candidate,
            real_world_identity_security_ids=real_world_identity_security_ids,
            bridge_security_mappings=bridge_security_mappings,
        )
        if (
            realism_status is EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE
            and evidence_provenance is CaseEvidenceProvenance.GENUINE_HISTORICAL
        ):
            raise ValueError(
                f"case {run_result.case.case_id!r} declares evidence_provenance=GENUINE_HISTORICAL, but candidate "
                f"{candidate_id!r}'s own bridge mapping reports a synthetic prior-period baseline -- refusing "
                "contradictory realism claims"
            )
        anchor_status, anchor_evidence = _resolve_repricing_anchor(candidate, real_evidence_lookup=real_evidence_lookup)
        # realism_status is non-None exactly when the bridge-mapping path supplied the ticker.
        mapping = bridge_security_mappings[candidate_id] if realism_status is not None else None
        if (
            anchor_evidence is not None and mapping is not None
            and anchor_evidence.source_document_version_id != mapping.current_period_source.source_document_version_id
        ):
            raise ValueError(
                f"candidate {candidate_id!r}: anchor source {anchor_evidence.source_document_version_id!r} is not the "
                f"current-period source its own bridge mapping verified "
                f"({mapping.current_period_source.source_document_version_id!r})"
            )
        # Correction (audit F2): the verified disclosure must be the repriced
        # security's own -- on BOTH paths, before RepricingEngine is ever
        # invoked. Compared on the typed real_security_id only; never inferred
        # from company names or symbols.
        if anchor_evidence is not None and ticker is not None and anchor_evidence.real_security_id != ticker:
            raise ValueError(
                f"candidate {candidate_id!r}: its verified primary disclosure "
                f"{anchor_evidence.source_document_version_id!r} belongs to real security "
                f"{anchor_evidence.real_security_id!r}, not to {ticker!r}, the security Benchmark B would reprice -- "
                "refusing a cross-security reaction anchor"
            )
        anchor_at = anchor_evidence.source_publicly_available_at if anchor_evidence is not None else None

        event_repricing = None
        if ticker is not None and anchor_at is not None:
            event_repricing = repricing_engine.evaluate_event_repricing(
                company_id=candidate.company_id,
                security_id=ticker,
                event_time=anchor_at,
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
                candidate_publicly_available_at=candidate.publicly_available_at,
                repricing_anchor_status=anchor_status,
                repricing_anchor_at=anchor_at,
                repricing_anchor_document_version_id=(
                    anchor_evidence.source_document_version_id if anchor_evidence is not None else None
                ),
                has_real_world_security_mapping=ticker is not None,
                repricing_security_id=ticker,
                evidence_realism_status=realism_status,
                evidence_provenance=evidence_provenance,
                event_repricing=event_repricing,
            )
        )
    return BenchmarkBComparison(
        case_id=run_result.case.case_id,
        partition=run_result.case.partition,
        evidence_provenance=evidence_provenance,
        repricings=tuple(repricings),
        materiality_rule=run_result.materiality_rule,
    )


def compute_benchmark_b_repricings_across_cases(
    run_results: Sequence[HistoricalCaseRunResult],
    *,
    change_candidates: ChangeCandidateRepository,
    repricing_engine: RepricingEngine,
    real_world_identity_security_ids: Collection[str],
    bridge_security_mappings: Mapping[str, BridgeCandidateSecurityMapping],
    real_evidence_lookup: Callable[[str], Optional[RealEvidenceSource]],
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
    evaluation dates. Each comparison carries its own case's
    `evidence_provenance` (audit H3); nothing here aggregates across it."""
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
            real_world_identity_security_ids=real_world_identity_security_ids,
            bridge_security_mappings=bridge_security_mappings,
            real_evidence_lookup=real_evidence_lookup,
        )
        for r in run_results
    )
