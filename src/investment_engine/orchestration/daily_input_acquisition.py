"""`assemble_daily_engine_inputs()`: the smallest production-grade daily
input acquisition layer immediately upstream of
`orchestration.daily_engine.run_daily_engine()` -- external/raw new
information -> normalized observations/evidence -> candidate changes /
event evidence -> existing engine input types -> `run_daily_engine()`.

**Audit performed first (see the task's own "first audit what already
exists" instruction).** This is NOT a schema-design exercise: every real
mechanism below already exists in this codebase and is reused unchanged.

    DETERMINISTIC, real, already network-capable, reused as-is:
      - `point_in_time.market_data.fetch_xbrl_concept()` /
        `fetch_filing_accepted_at()` -- real SEC EDGAR XBRL
        company-concept network fetchers (data.sec.gov). No fabricated
        substitute is built here.
      - `point_in_time.market_data.metric_observations_from_xbrl_facts()`
        -- the real, pure (no network I/O) transform from fetched XBRL
        facts to `MetricObservation`s, with its OWN already-built
        idempotent-replay guard (`if metric_observations.get(obs_id) is
        not None: return None`) -- re-fetching identical, already-seen
        XBRL facts produces ZERO new observations, for free, before this
        module does anything at all.
      - `point_in_time.corpus_import.import_corpus()` -- real,
        deterministic, already-idempotent local-manifest document
        ingestion. NOT called by this module (module docstring's own
        non-duplication finding, below) -- a caller already ran it
        before calling this module; `new_documents` here means
        "already-ingested via `import_corpus()`, not yet
        extraction-processed."
      - `research.claims.ResearchClaimRepository.research_as_of()` --
        used to detect a document already cited as evidence by an
        existing claim (this module's own "already extracted" dedup
        signal -- see `_document_already_extracted`).
    ANALYST/LLM-ASSISTED, real, existing, but CALLER-INJECTED (this
    codebase never wires an actual LLM call anywhere -- confirmed by
    direct reading of `causal_analyst.py`/`evidence_extractor.py`/
    `state_inception.py`'s own identical "opaque, caller-supplied
    semantic_fn" pattern):
      - `research.evidence_extractor.EvidenceExtractor.extract()` -- the
        real, existing interface for turning one already-ingested
        `SourceDocument` into structured `ResearchClaim`s (Step 6's own
        "if yes, wire to that interface" instruction). This module wires
        to it directly; it does NOT build a second, parallel extraction
        interface, and it does NOT itself call any LLM (`extraction_fn`
        is a caller-supplied parameter here exactly as it already is on
        `EvidenceExtractor` itself).
    HUMAN JUDGMENT, never automated by this module:
      - whether newly-surfaced `CandidateExpectedEventEvidence` actually
        resolves the `ExpectedEvent` it is attached to (Step 7 -- this
        module produces the candidate link only, never an
        `ExpectedEventResolutionRequest`, which would require fabricating
        `result`/`rationale`);
      - the `metric_id -> ChangeFamily` classification (see "Domain
        judgment, never inferred" below);
      - accepting a `ThesisVersion`, `HumanDecision`, or any trade action
        (this module constructs neither anywhere).

**No existing acquisition orchestration was found to duplicate.**
`market_data.py`'s own module docstring: "`ReverseDCFEngine`... and
closed-world `ChangeDiscoveryEngine` are both already real, deterministic,
and complete -- neither has ever been given real data to run on, because
no producer anywhere in this codebase writes a real `MetricObservation`/
`PriceObservation` from a real, public source. This module IS that
producer" -- i.e. `market_data.py` is the raw fetch/normalize layer, not
an orchestrator; nothing in this codebase already assembles it into
`ChangeDiscoveryRequest`s or wires it to `run_daily_engine()`. The one
real live-data end-to-end precedent (`docs/OPERATIONAL_V1_LIVE_RUN_001_VTGN.md`)
was a manually-scripted, one-off research exercise, explicitly not
production code ("No production code... was modified during this run"),
and used Open-World Discovery's `extract_state_inception_leads` (a
DIFFERENT, novel-observation extraction target, not `ResearchClaim`
generation for a known company/metric) -- not duplicated here, and out
of `run_daily_engine()`'s own three-input-type contract entirely.

**Domain judgment, never inferred: `metric_id -> ChangeFamily`.**
Direct inspection of `change_discovery.enums.ChangeFamily`'s own
docstring: "Which family a given metric's change belongs to is a
caller-supplied classification... Phase 2 does not infer it from the
metric_id, since that mapping is itself a domain judgment this module
does not make unilaterally." This module honors that exactly:
`metric_id_to_change_family` is a REQUIRED caller-supplied parameter,
never a hardcoded default -- a new `MetricObservation` for a metric_id
absent from that mapping is reported in `unmapped_metric_ids`, visible,
never silently dropped and never given a guessed family.

**Structured acquisition (Steps 1-5).** For each `(company_id, cik)` in
`company_ciks` (a caller-supplied mapping -- this codebase has no
`company_id -> CIK` field anywhere, and this module does not invent a
new persisted security-universe/identity model for it, per the task's
own "do not invent... unless absolutely necessary"), every concept in
`market_data.py`'s own disclosed concept families (`REVENUE_CONCEPTS`,
`DILUTED_SHARES_CONCEPTS`, `LONG_TERM_DEBT_CONCEPTS`,
`CURRENT_DEBT_CONCEPTS`, `TOTAL_DEBT_CONCEPTS`, `CASH_CONCEPTS`) is
fetched, every accession number encountered has its filing-acceptance
timestamp fetched, and the pure transform produces real, idempotent
`MetricObservation`s. Exactly one `ChangeDiscoveryRequest` is proposed
per distinct `(company_id, security_id, metric_id, change_family)` that
had a genuinely NEW observation this call -- never one per raw XBRL
fact (Step 5's own "not: is this stock attractive" framing; a filing
with 40 tagged facts across 3 mapped metric families produces at most 3
requests, never 40).

**Unstructured acquisition (Step 6).** `new_documents` are documents a
caller already ingested via `corpus_import.import_corpus()` (never
re-ingested here) that have not yet been extraction-processed --
`_document_already_extracted()` checks this deterministically via
`ResearchClaimRepository.research_as_of()` (does any existing,
PIT-valid claim for this company already cite this document as
evidence?), so re-passing the same document across two acquisition
calls is a safe, visible `REUSED` no-op, never a re-extraction. When
`extraction_fn` is `None` (the default -- this module never fabricates
one), every `new_documents` entry is reported
`UNSUPPORTED_NO_EXTRACTION_FN`: retained/flagged, never silently
dropped, and never given a fabricated deterministic `ChangeCandidate`
(acceptance case 6). **A real subtlety found and fixed, not left
latent:** `EvidenceExtractor` derives each `claim_id` from
`f"{run_id}-claim-{seq}"`, where `seq` resets to zero on every
`extract()` call -- calling it for two documents under the identical
`run_id` would collide on `claim_id` for the second document's first
claim. This module passes `f"{run_id}-{document.document_version_id}"`
as the per-document `run_id` into `extract()`, keeping every claim_id
globally unique within one acquisition call while remaining
deterministically reproducible from the real `run_id`.

**ExpectedEvent evidence handoff (Step 7).** For every newly-extracted
claim, every `ExpectedEvent` sharing its `company_id`/`security_id`
whose effective resolution (`forecasts.expected_event_resolution.
effective_resolution`, reused unchanged) is not already a real,
non-`UNKNOWN` `RESOLVED` state is surfaced as a
`CandidateExpectedEventEvidence` -- a structural fact ("this evidence
exists while this event remains open"), never an automatic resolution.
A human/caller reviews it and, if warranted, constructs a real
`ExpectedEventResolutionRequest` (with their own `result`/`rationale`)
separately -- this module never does that itself.

**Universe assembly (Step 2), portfolio-agnostic by default (owner-approved
architectural rule).** `assemble_universe()`'s default universe is every
thesis-covered company (`ThesisVersionRepository.all()`, already public)
-- or, when the caller supplies `company_ids` explicitly, that exact set
instead (a caller-supplied subset, per the task's own Step 2
requirement). Currently-held companies
(`thesis_watch.daily_brief.held_companies()`, made public alongside this
module specifically so this and `build_daily_attention_brief` never
re-derive "who do we hold" two different ways) are unioned in ONLY when
the caller explicitly opts in via `include_held_companies=True` --
portfolio membership alone must never silently determine discovery
relevance. No new persisted universe/watchlist schema is introduced.

**Failure isolation.** Every per-company structured-metric acquisition
and every per-document unstructured-evidence extraction is wrapped in
its own `try`/`except`, reusing `daily_engine.FailureCategory`
(`INVALID_INPUT` for `ValueError`, `SUBSYSTEM_FAILURE` otherwise) --
never a new, competing failure vocabulary. One company's malformed
filing data or one document's extraction failure never prevents any
other company/document, or the resulting bundle, from being produced.

**PIT -- an honest limitation, not papered over.** `fetch_xbrl_concept`/
`fetch_filing_accepted_at` are LIVE network calls with no "as of"
parameter at all -- SEC's companyconcept/submissions APIs always return
CURRENT real-world state, never a historical snapshot. This module does
NOT pretend otherwise. What IS point-in-time-correct, exactly as
`market_data.py`'s own module docstring already establishes: every
`MetricObservation` this module stores carries its own real
`publicly_available_at` (the real, fetched filing-acceptance instant),
so a LATER `as_of` query correctly sees it and an EARLIER one correctly
does not -- gating happens at READ time
(`MetricObservationRepository.research_as_of`/`operational_replay_as_of`),
never at fetch time. Genuine historical REPLAY of "what would today's
acquisition have looked like on a past date" therefore requires either
(a) having already run acquisition before that past date, so the
repository already holds the real, correctly-PIT-timestamped data, or
(b) supplying frozen/recorded fetch responses (exactly what this
module's own tests do, and exactly `test_market_data_integration.py`'s
own pre-existing convention) -- the live fetch functions cannot
themselves "go back in time," and this module invents no mechanism that
pretends they can.

**Composition, not fusion.** `assemble_daily_engine_inputs()` returns a
`DailyEngineInputBundle` whose `new_research_claims`/
`change_discovery_requests` are ready, as-is, for
`run_daily_engine(**...)`'s own identically-named parameters (passing an
already-persisted extracted claim into `run_daily_engine`'s
`new_research_claims` is a documented, safe, idempotent `REUSED`
no-op -- see `daily_engine.py`'s own `_ingest_research_claims`).
`candidate_expected_event_evidence` is deliberately NOT translated into
`expected_event_resolution_requests` anywhere in this module -- that
would require fabricating a judgment this module has no basis for."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Protocol, Sequence

from investment_engine.change_discovery import ChangeFamily
from investment_engine.forecasts.calendar import ExpectationCalendarRepository
from investment_engine.forecasts.expected_event_resolution import (
    EffectiveResolutionStatus,
    EventResolutionStatus,
    ExpectedEventResolutionRepository,
    effective_resolution,
)
from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest, FailureCategory, RequestOutcomeStatus
from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocument, SourceDocumentRepository
from investment_engine.point_in_time.market_data import (
    CASH_CONCEPTS,
    CURRENT_DEBT_CONCEPTS,
    DILUTED_SHARES_CONCEPTS,
    LONG_TERM_DEBT_CONCEPTS,
    REVENUE_CONCEPTS,
    TOTAL_DEBT_CONCEPTS,
    fetch_filing_accepted_at,
    fetch_xbrl_concept,
    metric_observations_from_xbrl_facts,
)
from investment_engine.point_in_time.metrics import MetricObservationRepository
from investment_engine.point_in_time.period_identity import ReportedPeriodIdentityRepository
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.research.claims import ResearchClaim, ResearchClaimRepository
from investment_engine.research.document_derived_facts import (
    ALLOWED_METRIC_TYPES,
    DevelopmentRejectionReason,
    DocumentDerivedMetricFactRepository,
    QuantitativeDevelopmentSemanticFn,
    extract_document_derived_facts,
    materialize_metric_observation,
)
from investment_engine.research.evidence_extractor import EvidenceExtractor, RawExtractionFn
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis_watch.daily_brief import held_companies
from investment_engine.thesis_watch.head_selection import thesis_version_timestamp_for_mode

__all__ = [
    "XbrlFetcher",
    "LiveXbrlFetcher",
    "assemble_universe",
    "StructuredMetricAcquisitionOutcome",
    "acquire_structured_metrics",
    "change_discovery_requests_from_new_observations",
    "UnstructuredEvidenceOutcomeStatus",
    "UnstructuredEvidenceOutcome",
    "acquire_unstructured_evidence",
    "acquire_document_derived_change_evidence",
    "CandidateExpectedEventEvidence",
    "surface_candidate_expected_event_evidence",
    "DailyEngineInputBundle",
    "assemble_daily_engine_inputs",
]

# Every concept this module will attempt for a company -- the union of every
# disclosed family `market_data.py` already exports. Order is preserved,
# duplicates removed, without altering any one family's own internal order
# (several families legitimately share a concept, e.g. LONG_TERM_DEBT_CONCEPTS'
# own members never appearing in another family here).
_ALL_XBRL_CONCEPTS: tuple[tuple[str, str], ...] = tuple(dict.fromkeys((
    *REVENUE_CONCEPTS, *DILUTED_SHARES_CONCEPTS, *LONG_TERM_DEBT_CONCEPTS,
    *CURRENT_DEBT_CONCEPTS, *TOTAL_DEBT_CONCEPTS, *CASH_CONCEPTS,
)))


class XbrlFetcher(Protocol):
    """Caller-injectable fetch boundary -- production code uses
    `LiveXbrlFetcher` (the real, unmodified network functions); tests
    inject a fake returning frozen/recorded responses, exactly
    `test_market_data_integration.py`'s own pre-existing convention."""

    def fetch_concept(self, cik: int, taxonomy: str, concept: str) -> Optional[dict]: ...

    def fetch_filing_accepted_at(self, cik: int, accession_number: str) -> Optional[dt.datetime]: ...


@dataclass(frozen=True)
class LiveXbrlFetcher:
    """The production default: a thin wrapper over the real,
    already-shipped `point_in_time.market_data.fetch_xbrl_concept`/
    `fetch_filing_accepted_at` -- no new network code, no new provider."""

    def fetch_concept(self, cik: int, taxonomy: str, concept: str) -> Optional[dict]:
        return fetch_xbrl_concept(cik, taxonomy, concept)

    def fetch_filing_accepted_at(self, cik: int, accession_number: str) -> Optional[dt.datetime]:
        return fetch_filing_accepted_at(cik, accession_number)


def assemble_universe(
    *,
    as_of: dt.datetime,
    thesis_versions: ThesisVersionRepository,
    mode: AsOfMode = AsOfMode.RESEARCH,
    portfolio_snapshots=None,
    positions=None,
    company_ids: Optional[Sequence[str]] = None,
    include_held_companies: bool = False,
) -> frozenset:
    """Architectural rule (owner-approved): the default discovery
    universe consists of thesis-covered companies plus companies
    explicitly supplied by the caller. Portfolio holdings may expand the
    discovery universe only through the explicit opt-in
    `include_held_companies=True` -- portfolio membership alone must
    never silently determine discovery relevance. `include_held_companies`
    defaults to `False`: passing `portfolio_snapshots`/`positions` alone,
    without also opting in, no longer expands the universe (a real
    behavior change from this function's own prior default -- previously
    held companies were always unioned in whenever both repositories
    were supplied).

    A caller-supplied `company_ids` subset is used exactly as given
    (Step 2's own "support a caller-supplied subset" requirement) and is
    unaffected by `include_held_companies`."""
    require_timezone_aware("as_of", as_of)
    if company_ids is not None:
        return frozenset(company_ids)
    thesis_covered = {
        tv.company_id for tv in thesis_versions.all()
        if thesis_version_timestamp_for_mode(tv, mode) <= as_of
    }
    held: set = set()
    if include_held_companies and portfolio_snapshots is not None and positions is not None:
        held = held_companies(as_of, portfolio_snapshots=portfolio_snapshots, positions=positions, mode=mode)
    return frozenset(thesis_covered | held)


@dataclass(frozen=True)
class StructuredMetricAcquisitionOutcome:
    """One `(company_id, cik)` acquisition attempt. `CREATED` -- at least
    one genuinely new `MetricObservation` was produced. `REUSED` -- the
    fetch succeeded but produced zero new observations (everything
    fetched was already known -- `metric_observations_from_xbrl_facts`'s
    own idempotent-replay guard, module docstring). `FAILED` -- isolated;
    never aborts any other company. `cik` is `None` for a `source=
    "DOCUMENT"` outcome (`research.document_derived_facts`'s own bridge
    has no CIK concept at all) -- this is the SAME outcome type both
    producers return specifically so `change_discovery_requests_from_new_observations`
    handles either origin identically, with zero new code path (module
    docstring's own "no alternate daily-engine path")."""

    company_id: str
    cik: Optional[int]
    outcome: RequestOutcomeStatus
    new_observation_ids: tuple
    skipped: tuple
    failure_category: Optional[FailureCategory]
    failure_message: Optional[str]
    source: str = "XBRL"

    def __post_init__(self) -> None:
        object.__setattr__(self, "new_observation_ids", tuple(self.new_observation_ids))
        object.__setattr__(self, "skipped", tuple(self.skipped))


def acquire_structured_metrics(
    *,
    company_ciks: Mapping[str, int],
    fetcher: XbrlFetcher,
    documents: SourceDocumentRepository,
    metric_observations: MetricObservationRepository,
    run_id: str,
    methodology_version: str,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    chunks: Optional[SourceChunkRepository] = None,
    period_identities: Optional[ReportedPeriodIdentityRepository] = None,
) -> tuple:
    """One real SEC XBRL acquisition attempt per `(company_id, cik)` in
    `company_ciks`, sorted for determinism. See module docstring for the
    concept-family union, the idempotent-replay guarantee, and the
    honest "fetch is always current, PIT is enforced at read time" limit.

    Annual-period RFC stage 1: the producer source-binds every covered fact,
    so it needs the chunk store `metric_observations` validates against and a
    period-identity store bound to the same repositories. Without either,
    every company's attempt is FAILED (INVALID_INPUT) before any fetch:
    nothing is ingested, and nothing unverifiable is written."""
    outcomes = []
    for company_id, cik in sorted(company_ciks.items()):
        if chunks is None or period_identities is None:
            outcomes.append(StructuredMetricAcquisitionOutcome(
                company_id=company_id, cik=cik, outcome=RequestOutcomeStatus.FAILED,
                new_observation_ids=(), skipped=(), failure_category=FailureCategory.INVALID_INPUT,
                failure_message=(
                    "no chunk or period-identity repository: covered SEC XBRL facts cannot be source-bound "
                    "(annual-period RFC D2/D3), so nothing was fetched or ingested"
                ),
            ))
            continue
        try:
            concept_responses: dict = {}
            accns: set = set()
            for taxonomy, concept in _ALL_XBRL_CONCEPTS:
                response = fetcher.fetch_concept(cik, taxonomy, concept)
                concept_responses[(taxonomy, concept)] = response
                if response is not None:
                    for unit_facts in response.get("units", {}).values():
                        for fact in unit_facts:
                            accn = fact.get("accn")
                            if accn:
                                accns.add(accn)
            filing_accepted_at: dict = {}
            for accn in sorted(accns):
                accepted = fetcher.fetch_filing_accepted_at(cik, accn)
                if accepted is not None:
                    filing_accepted_at[accn] = accepted

            result = metric_observations_from_xbrl_facts(
                company_id=company_id, cik=cik, concept_responses=concept_responses,
                filing_accepted_at=filing_accepted_at, documents=documents,
                metric_observations=metric_observations, chunks=chunks, period_identities=period_identities,
                run_id=run_id, methodology_version=methodology_version, ingested_at=ingested_at,
                recorded_at=recorded_at,
            )
        except ValueError as exc:
            outcomes.append(StructuredMetricAcquisitionOutcome(
                company_id=company_id, cik=cik, outcome=RequestOutcomeStatus.FAILED,
                new_observation_ids=(), skipped=(), failure_category=FailureCategory.INVALID_INPUT,
                failure_message=str(exc),
            ))
            continue
        except Exception as exc:  # noqa: BLE001 -- isolate, never abort sibling companies
            outcomes.append(StructuredMetricAcquisitionOutcome(
                company_id=company_id, cik=cik, outcome=RequestOutcomeStatus.FAILED,
                new_observation_ids=(), skipped=(), failure_category=FailureCategory.SUBSYSTEM_FAILURE,
                failure_message=str(exc),
            ))
            continue

        outcome_status = RequestOutcomeStatus.CREATED if result.observations else RequestOutcomeStatus.REUSED
        outcomes.append(StructuredMetricAcquisitionOutcome(
            company_id=company_id, cik=cik, outcome=outcome_status,
            new_observation_ids=tuple(sorted(o.observation_id for o in result.observations)),
            skipped=tuple(result.skipped), failure_category=None, failure_message=None,
        ))
    return tuple(outcomes)


def _security_id_from_thesis(thesis_versions: ThesisVersionRepository, company_id: str, as_of: dt.datetime) -> Optional[str]:
    versions = [
        tv for tv in thesis_versions.for_company(company_id)
        if tv.recorded_at <= as_of and tv.security_id is not None
    ]
    if not versions:
        return None
    latest = max(versions, key=lambda tv: (tv.as_of_time, tv.thesis_version_id))
    return latest.security_id


def change_discovery_requests_from_new_observations(
    outcomes: Sequence[StructuredMetricAcquisitionOutcome],
    *,
    metric_observations: MetricObservationRepository,
    metric_id_to_change_family: Mapping[str, ChangeFamily],
    company_securities: Optional[Mapping[str, str]] = None,
    thesis_versions: Optional[ThesisVersionRepository] = None,
    as_of: dt.datetime,
) -> tuple:
    """Exactly one `ChangeDiscoveryRequest` per distinct `(company_id,
    security_id, metric_id, change_family)` that had a genuinely new
    observation this call -- never one per raw fact. `metric_id_to_
    change_family` absent entries are reported in the returned
    `unmapped` tuple (module docstring's own "domain judgment, never
    inferred" finding) rather than guessed. `security_id` is resolved
    from `company_securities` first (an explicit caller mapping), falling
    back to the company's own most recent `ThesisVersion.security_id`
    when `thesis_versions` is supplied -- never invented.

    Returns `(requests, unmapped)`."""
    require_timezone_aware("as_of", as_of)
    company_securities = company_securities or {}
    seen: set = set()
    requests = []
    unmapped: set = set()

    for outcome in outcomes:
        if outcome.outcome is not RequestOutcomeStatus.CREATED:
            continue
        for observation_id in outcome.new_observation_ids:
            observation = metric_observations.get(observation_id)
            if observation is None:
                continue
            metric_id = observation.metric_id
            change_family = metric_id_to_change_family.get(metric_id)
            if change_family is None:
                unmapped.add(metric_id)
                continue

            security_id = company_securities.get(outcome.company_id)
            if security_id is None and thesis_versions is not None:
                security_id = _security_id_from_thesis(thesis_versions, outcome.company_id, as_of)
            if security_id is None:
                unmapped.add(f"{metric_id} (no known security_id for {outcome.company_id!r})")
                continue

            key = (outcome.company_id, security_id, metric_id, change_family)
            if key in seen:
                continue
            seen.add(key)
            requests.append(ChangeDiscoveryRequest(
                company_id=outcome.company_id, security_id=security_id, metric_id=metric_id, change_family=change_family,
            ))
    return tuple(requests), tuple(sorted(unmapped))


class UnstructuredEvidenceOutcomeStatus(Enum):
    EXTRACTED = "EXTRACTED"
    REUSED_ALREADY_EXTRACTED = "REUSED_ALREADY_EXTRACTED"
    UNSUPPORTED_NO_EXTRACTION_FN = "UNSUPPORTED_NO_EXTRACTION_FN"
    FAILED = "FAILED"


@dataclass(frozen=True)
class UnstructuredEvidenceOutcome:
    document_version_id: str
    status: UnstructuredEvidenceOutcomeStatus
    claim_ids: tuple
    rejected_count: int
    failure_category: Optional[FailureCategory]
    failure_message: Optional[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "claim_ids", tuple(self.claim_ids))


def _document_already_extracted(document: SourceDocument, *, company_id: str, claims: ResearchClaimRepository, as_of: dt.datetime) -> bool:
    """Deterministic dedup signal, grounded in an existing query
    (`ResearchClaimRepository.research_as_of`) -- never a new tracking
    schema: has any PIT-valid claim for this company already cited this
    exact document as evidence?"""
    existing = claims.research_as_of(company_id, as_of)
    for claim in existing:
        for ref in (*claim.supporting_evidence, *claim.counterevidence):
            if ref.source_id == document.document_version_id:
                return True
    return False


def acquire_unstructured_evidence(
    *,
    new_documents: Sequence[SourceDocument],
    document_company_ids: Mapping[str, str],
    document_security_ids: Optional[Mapping[str, Optional[str]]] = None,
    claims: ResearchClaimRepository,
    extraction_fn: Optional[RawExtractionFn],
    run_id: str,
    methodology_version: str,
    as_of: dt.datetime,
    extracted_at: dt.datetime,
    model_name: str = "unspecified",
    model_version: str = "unspecified",
    prompt_version: str = "unspecified",
) -> tuple:
    """Wires to the real, existing `EvidenceExtractor.extract()` -- see
    module docstring for the per-document `run_id` fix that keeps
    `claim_id`s unique across documents in one call, and for
    `_document_already_extracted`'s dedup rule. `extraction_fn=None`
    (the default) never fabricates one -- every document is reported
    `UNSUPPORTED_NO_EXTRACTION_FN`, retained/flagged, no
    `ChangeCandidate`/claim invented (acceptance case 6)."""
    require_timezone_aware("as_of", as_of)
    require_timezone_aware("extracted_at", extracted_at)
    document_security_ids = document_security_ids or {}
    outcomes = []

    for document in new_documents:
        company_id = document_company_ids.get(document.document_version_id)
        if company_id is None:
            outcomes.append(UnstructuredEvidenceOutcome(
                document_version_id=document.document_version_id, status=UnstructuredEvidenceOutcomeStatus.FAILED,
                claim_ids=(), rejected_count=0, failure_category=FailureCategory.INVALID_INPUT,
                failure_message="no company_id supplied for this document -- identity is an explicit, "
                                "caller-asserted judgment (discovery_bridge.py's own identical precedent), "
                                "never inferred from document content",
            ))
            continue

        if _document_already_extracted(document, company_id=company_id, claims=claims, as_of=as_of):
            outcomes.append(UnstructuredEvidenceOutcome(
                document_version_id=document.document_version_id, status=UnstructuredEvidenceOutcomeStatus.REUSED_ALREADY_EXTRACTED,
                claim_ids=(), rejected_count=0, failure_category=None, failure_message=None,
            ))
            continue

        if extraction_fn is None:
            outcomes.append(UnstructuredEvidenceOutcome(
                document_version_id=document.document_version_id, status=UnstructuredEvidenceOutcomeStatus.UNSUPPORTED_NO_EXTRACTION_FN,
                claim_ids=(), rejected_count=0, failure_category=None, failure_message=None,
            ))
            continue

        extractor = EvidenceExtractor(claims=claims, extraction_fn=extraction_fn)
        try:
            result = extractor.extract(
                document, as_of=as_of, extracted_at=extracted_at,
                company_id=company_id, security_id=document_security_ids.get(document.document_version_id),
                change_candidate_id=None,
                # A distinct run_id per document -- module docstring's own "real subtlety found and
                # fixed" -- keeps EvidenceExtractor's own per-call claim_id sequence globally unique
                # across every document processed in one acquisition call.
                run_id=f"{run_id}-{document.document_version_id}",
                methodology_version=methodology_version,
                model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            )
        except ValueError as exc:
            outcomes.append(UnstructuredEvidenceOutcome(
                document_version_id=document.document_version_id, status=UnstructuredEvidenceOutcomeStatus.FAILED,
                claim_ids=(), rejected_count=0, failure_category=FailureCategory.INVALID_INPUT, failure_message=str(exc),
            ))
            continue
        except Exception as exc:  # noqa: BLE001 -- isolate, never abort sibling documents
            outcomes.append(UnstructuredEvidenceOutcome(
                document_version_id=document.document_version_id, status=UnstructuredEvidenceOutcomeStatus.FAILED,
                claim_ids=(), rejected_count=0, failure_category=FailureCategory.SUBSYSTEM_FAILURE, failure_message=str(exc),
            ))
            continue

        outcomes.append(UnstructuredEvidenceOutcome(
            document_version_id=document.document_version_id, status=UnstructuredEvidenceOutcomeStatus.EXTRACTED,
            claim_ids=tuple(c.claim_id for c in result.claims), rejected_count=len(result.rejected_items),
            failure_category=None, failure_message=None,
        ))
    return tuple(outcomes)


def acquire_document_derived_change_evidence(
    *,
    new_documents: Sequence[SourceDocument],
    document_company_ids: Mapping[str, str],
    document_security_ids: Optional[Mapping[str, Optional[str]]] = None,
    claims: ResearchClaimRepository,
    metric_observations: MetricObservationRepository,
    document_derived_facts: Optional[DocumentDerivedMetricFactRepository] = None,
    quantitative_development_extraction_fn: Optional[QuantitativeDevelopmentSemanticFn] = None,
    run_id: str,
    methodology_version: str,
    as_of: dt.datetime,
    extracted_at: dt.datetime,
    model_name: str = "unspecified",
    model_version: str = "unspecified",
    prompt_version: str = "unspecified",
) -> tuple:
    """The document-evidence -> Change Discovery bridge's own acquisition
    wrapper -- see `research.document_derived_facts`'s own module
    docstring for the full methodology reasoning. Returns the SAME
    `StructuredMetricAcquisitionOutcome` type `acquire_structured_metrics`
    returns (`source="DOCUMENT"`, `cik=None`), so
    `change_discovery_requests_from_new_observations` needs no new code
    path to handle either origin. `quantitative_development_extraction_fn=
    None` (the default) is a structural no-op -- this module never
    fabricates one, exactly `acquire_unstructured_evidence`'s own
    `extraction_fn=None` precedent.

    `document_derived_facts`: every ACCEPTED fact is persisted here, with
    its `MetricObservation`, keyed for later lookup by that observation's
    own `observation_id` (`DocumentDerivedMetricFactRepository.for_observation_id`)
    -- what lets `attention_queue()` recover `attribution_claim_ids`/
    `grounding_claim_id`, and (audit M3) what lets Change Discovery reach
    the fact's own `unit`/`comparison_basis` at comparison time. Correction
    (audit M3): it is now REQUIRED whenever a
    `quantitative_development_extraction_fn` is supplied -- previously
    `None` silently materialized observations whose semantics were then
    unreachable, so a year-over-year figure could be compared against a
    sequential one as if both were plain floats. A missing repository is a
    configuration error and raises; nothing is materialized."""
    require_timezone_aware("as_of", as_of)
    require_timezone_aware("extracted_at", extracted_at)
    document_security_ids = document_security_ids or {}
    outcomes: list[StructuredMetricAcquisitionOutcome] = []

    if quantitative_development_extraction_fn is None:
        return ()
    if document_derived_facts is None:
        raise ValueError(
            "document-derived observations cannot be materialized without a DocumentDerivedMetricFactRepository: "
            "their unit and comparison basis would be unreachable when Change Discovery compares them"
        )

    for document in new_documents:
        company_id = document_company_ids.get(document.document_version_id)
        if company_id is None:
            outcomes.append(StructuredMetricAcquisitionOutcome(
                company_id="UNKNOWN", cik=None, outcome=RequestOutcomeStatus.FAILED,
                new_observation_ids=(), skipped=(), failure_category=FailureCategory.INVALID_INPUT,
                failure_message=f"no company_id supplied for document {document.document_version_id!r}",
                source="DOCUMENT",
            ))
            continue
        try:
            result = extract_document_derived_facts(
                document, claims=claims, semantic_fn=quantitative_development_extraction_fn,
                as_of=as_of, extracted_at=extracted_at, company_id=company_id,
                security_id=document_security_ids.get(document.document_version_id),
                run_id=f"{run_id}-{document.document_version_id}", methodology_version=methodology_version,
                model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            )
        except ValueError as exc:
            outcomes.append(StructuredMetricAcquisitionOutcome(
                company_id=company_id, cik=None, outcome=RequestOutcomeStatus.FAILED,
                new_observation_ids=(), skipped=(), failure_category=FailureCategory.INVALID_INPUT,
                failure_message=str(exc), source="DOCUMENT",
            ))
            continue
        except Exception as exc:  # noqa: BLE001 -- isolate, never abort sibling documents
            outcomes.append(StructuredMetricAcquisitionOutcome(
                company_id=company_id, cik=None, outcome=RequestOutcomeStatus.FAILED,
                new_observation_ids=(), skipped=(), failure_category=FailureCategory.SUBSYSTEM_FAILURE,
                failure_message=str(exc), source="DOCUMENT",
            ))
            continue

        new_observation_ids = []
        for fact in result.facts:
            observation = materialize_metric_observation(
                fact, metric_observations=metric_observations, document_derived_facts=document_derived_facts,
            )
            if observation is not None:
                new_observation_ids.append(observation.observation_id)
        skipped = tuple(f"development[{r.index}]: {r.reason.value} -- {r.detail}" for r in result.rejected_items)
        outcomes.append(StructuredMetricAcquisitionOutcome(
            company_id=company_id, cik=None,
            outcome=RequestOutcomeStatus.CREATED if new_observation_ids else RequestOutcomeStatus.REUSED,
            new_observation_ids=tuple(new_observation_ids), skipped=skipped,
            failure_category=None, failure_message=None, source="DOCUMENT",
        ))
    return tuple(outcomes)


@dataclass(frozen=True)
class CandidateExpectedEventEvidence:
    """A structural fact -- "this evidence exists while this event
    remains open" -- never an automatic resolution (module docstring's
    own Step 7 boundary)."""

    expected_event_id: str
    company_id: str
    security_id: Optional[str]
    claim_ids: tuple
    reason: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "claim_ids", tuple(self.claim_ids))


def surface_candidate_expected_event_evidence(
    *,
    new_claim_ids: Sequence[str],
    claims: ResearchClaimRepository,
    expected_events: ExpectationCalendarRepository,
    resolutions: ExpectedEventResolutionRepository,
    as_of: dt.datetime,
) -> tuple:
    """For every newly-extracted claim, every `ExpectedEvent` sharing its
    company/security whose effective resolution is not already a real,
    non-`UNKNOWN` `RESOLVED` state -- deterministic structural matching
    only, never a semantic judgment about whether the evidence actually
    settles the event."""
    require_timezone_aware("as_of", as_of)
    grouped: dict = {}

    for claim_id in new_claim_ids:
        claim = claims.get(claim_id)
        if claim is None:
            continue
        for event in expected_events.all():
            if event.as_of_time > as_of:
                continue
            if event.company_id != claim.company_id:
                continue
            if event.security_id is not None and claim.security_id is not None and event.security_id != claim.security_id:
                continue
            effective = effective_resolution(event.expected_event_id, as_of, resolutions=resolutions)
            already_settled = (
                effective.status is EffectiveResolutionStatus.RESOLVED
                and effective.resolution.result is not EventResolutionStatus.UNKNOWN
            )
            if already_settled:
                continue
            grouped.setdefault(event.expected_event_id, set()).add(claim_id)

    outcomes = []
    for expected_event_id in sorted(grouped):
        event = expected_events.get(expected_event_id)
        outcomes.append(CandidateExpectedEventEvidence(
            expected_event_id=expected_event_id, company_id=event.company_id, security_id=event.security_id,
            claim_ids=tuple(sorted(grouped[expected_event_id])),
            reason=(
                f"New evidence exists for {event.company_id!r}/{event.security_id!r} while ExpectedEvent "
                f"{expected_event_id!r} remains unresolved -- requires human/semantic review, never "
                "auto-resolved by this module."
            ),
        ))
    return tuple(outcomes)


@dataclass(frozen=True)
class DailyEngineInputBundle:
    """Everything `assemble_daily_engine_inputs()` produced -- references/
    ids over copies where practical, mirroring `DailyEngineRunResult`'s
    own shape. `new_research_claims`/`change_discovery_requests` compose
    directly into `run_daily_engine()`'s own identically-named
    parameters; `candidate_expected_event_evidence` deliberately does
    NOT (module docstring)."""

    run_id: str
    methodology_version: str
    as_of: dt.datetime
    companies_evaluated: tuple
    sources_checked: tuple

    structured_metric_outcomes: tuple
    unstructured_evidence_outcomes: tuple
    unmapped_metric_ids: tuple

    new_research_claims: tuple
    change_discovery_requests: tuple
    candidate_expected_event_evidence: tuple

    def __post_init__(self) -> None:
        require_timezone_aware("as_of", self.as_of)
        object.__setattr__(self, "companies_evaluated", tuple(self.companies_evaluated))
        object.__setattr__(self, "sources_checked", tuple(self.sources_checked))
        object.__setattr__(self, "structured_metric_outcomes", tuple(self.structured_metric_outcomes))
        object.__setattr__(self, "unstructured_evidence_outcomes", tuple(self.unstructured_evidence_outcomes))
        object.__setattr__(self, "unmapped_metric_ids", tuple(self.unmapped_metric_ids))
        object.__setattr__(self, "new_research_claims", tuple(self.new_research_claims))
        object.__setattr__(self, "change_discovery_requests", tuple(self.change_discovery_requests))
        object.__setattr__(self, "candidate_expected_event_evidence", tuple(self.candidate_expected_event_evidence))

    @property
    def failures(self) -> tuple:
        return tuple(
            o for o in (*self.structured_metric_outcomes, *self.unstructured_evidence_outcomes)
            if o.failure_category is not None
        )

    @property
    def has_failures(self) -> bool:
        return bool(self.failures)


def assemble_daily_engine_inputs(
    *,
    repos,
    run_id: str,
    methodology_version: str,
    as_of: dt.datetime,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    company_ids: Optional[Sequence[str]] = None,
    company_ciks: Optional[Mapping[str, int]] = None,
    metric_id_to_change_family: Optional[Mapping[str, ChangeFamily]] = None,
    company_securities: Optional[Mapping[str, str]] = None,
    fetcher: Optional[XbrlFetcher] = None,
    new_documents: Sequence[SourceDocument] = (),
    document_company_ids: Optional[Mapping[str, str]] = None,
    document_security_ids: Optional[Mapping[str, Optional[str]]] = None,
    extraction_fn: Optional[RawExtractionFn] = None,
    quantitative_development_extraction_fn: Optional[QuantitativeDevelopmentSemanticFn] = None,
    model_name: str = "unspecified",
    model_version: str = "unspecified",
    prompt_version: str = "unspecified",
    include_held_companies: bool = False,
) -> DailyEngineInputBundle:
    """The stable composition path: `assemble_daily_engine_inputs(...)`
    -> `run_daily_engine(...)`. `repos` is the SAME
    `orchestration.daily_engine.DailyEngineRepositories` bundle
    `run_daily_engine()` itself takes -- one shared repository set, never
    a second, competing one. See module docstring for the full pipeline,
    idempotency, and PIT-limitation design.

    `include_held_companies` (default `False`, portfolio-agnostic):
    forwarded to `assemble_universe()` verbatim -- passing
    `repos.portfolio_snapshots`/`repos.positions` alone no longer expands
    the discovery universe on its own; portfolio holdings only expand it
    when this is explicitly `True` (owner-approved architectural rule,
    module docstring's own "Universe assembly" section)."""
    require_timezone_aware("as_of", as_of)
    company_ciks = company_ciks or {}
    metric_id_to_change_family = metric_id_to_change_family or {}
    document_company_ids = document_company_ids or {}
    fetcher = fetcher or LiveXbrlFetcher()

    universe = assemble_universe(
        as_of=as_of, thesis_versions=repos.thesis_versions,
        portfolio_snapshots=repos.portfolio_snapshots, positions=repos.positions, company_ids=company_ids,
        include_held_companies=include_held_companies,
    )
    eligible_ciks = {cid: cik for cid, cik in company_ciks.items() if cid in universe}

    structured_outcomes = acquire_structured_metrics(
        company_ciks=eligible_ciks, fetcher=fetcher, documents=repos.documents, metric_observations=repos.observations,
        run_id=run_id, methodology_version=methodology_version, ingested_at=ingested_at, recorded_at=recorded_at,
        chunks=repos.chunks, period_identities=repos.period_identities,
    )
    document_derived_outcomes = acquire_document_derived_change_evidence(
        new_documents=new_documents, document_company_ids=document_company_ids, document_security_ids=document_security_ids,
        claims=repos.claims, metric_observations=repos.observations,
        document_derived_facts=repos.document_derived_facts,
        quantitative_development_extraction_fn=quantitative_development_extraction_fn,
        run_id=run_id, methodology_version=methodology_version, as_of=as_of, extracted_at=ingested_at,
        model_name=model_name, model_version=model_version, prompt_version=prompt_version,
    )
    all_structured_outcomes = structured_outcomes + document_derived_outcomes
    # research.document_derived_facts.ALLOWED_METRIC_TYPES is its own closed, already-approved
    # metric_id -> ChangeFamily allowlist (module docstring's own "no LLM-invented families");
    # merged in here so a caller doesn't have to redundantly restate it, never overriding
    # anything the caller supplies for XBRL-sourced metric_ids (disjoint id spaces).
    effective_metric_id_to_change_family = {
        metric_id: change_family for _, (metric_id, change_family) in ALLOWED_METRIC_TYPES.items()
    }
    effective_metric_id_to_change_family.update(metric_id_to_change_family)
    change_requests, unmapped = change_discovery_requests_from_new_observations(
        all_structured_outcomes, metric_observations=repos.observations, metric_id_to_change_family=effective_metric_id_to_change_family,
        company_securities=company_securities, thesis_versions=repos.thesis_versions, as_of=as_of,
    )

    unstructured_outcomes = acquire_unstructured_evidence(
        new_documents=new_documents, document_company_ids=document_company_ids, document_security_ids=document_security_ids,
        claims=repos.claims, extraction_fn=extraction_fn, run_id=run_id, methodology_version=methodology_version,
        as_of=as_of, extracted_at=ingested_at, model_name=model_name, model_version=model_version, prompt_version=prompt_version,
    )
    new_claim_ids = tuple(
        claim_id for outcome in unstructured_outcomes if outcome.status is UnstructuredEvidenceOutcomeStatus.EXTRACTED
        for claim_id in outcome.claim_ids
    )
    new_claims = tuple(repos.claims.get(claim_id) for claim_id in new_claim_ids)

    candidate_evidence = surface_candidate_expected_event_evidence(
        new_claim_ids=new_claim_ids, claims=repos.claims, expected_events=repos.expected_events,
        resolutions=repos.resolutions, as_of=as_of,
    )

    sources_checked = tuple(sorted(
        (f"XBRL:{o.company_id}" for o in structured_outcomes)
    )) + tuple(sorted(
        f"DOCUMENT_DEVELOPMENTS:{o.company_id}" for o in document_derived_outcomes
    )) + tuple(sorted(
        f"DOCUMENT:{o.document_version_id}" for o in unstructured_outcomes
    ))

    return DailyEngineInputBundle(
        run_id=run_id, methodology_version=methodology_version, as_of=as_of,
        companies_evaluated=tuple(sorted(universe)), sources_checked=sources_checked,
        structured_metric_outcomes=all_structured_outcomes, unstructured_evidence_outcomes=unstructured_outcomes,
        unmapped_metric_ids=unmapped, new_research_claims=new_claims,
        change_discovery_requests=change_requests, candidate_expected_event_evidence=candidate_evidence,
    )
