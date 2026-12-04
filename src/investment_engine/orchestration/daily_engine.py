"""`run_daily_engine()`: the one production entry point that composes
already-existing, already-tested subsystems into a single daily run --
fresh inputs -> engine processing -> Thesis Watch / research state ->
Daily Attention Brief.

**Inventory performed before writing this module (see the task's own
"first inventory the existing pipeline" instruction).** Every subsystem
listed below already exists and is unchanged by this module; this module
adds ONLY composition, idempotent-replay checks, and failure-isolation
bookkeeping around calls that were already production-shaped:

    DETERMINISTIC, already callable, reused as-is:
      - `change_discovery.discovery_engine.ChangeDiscoveryEngine.evaluate()`
        -- already IS the Change-Discovery-materiality-determination ->
        promotion -> (optional) Thesis Watch ChangeCandidate-path
        orchestration for ONE (company, security, metric, change_family)
        evaluation; its own `thesis_watch=` constructor parameter is
        exactly `ThesisWatchPromotionIntegration`, already wired here.
        There is no separate "promote a candidate" call to make --
        promotion is a `MaterialityStatus.MATERIAL` determination made
        and acted on INSIDE `evaluate()` itself.
      - `thesis_watch.review_service.ExpectedEventReviewService.
        record_expected_event_resolution()` -- already IS the persist ->
        derive-effective-state -> (conditionally) invoke Thesis Watch
        ExpectedEvent-path orchestration for one caller-supplied
        resolution judgment.
      - `thesis_watch.daily_brief.build_daily_attention_brief()` --
        already IS the Attention Queue + Research Queue + decision
        linkage + holdings-scope composition; this module's own final
        output is exactly its return value, unmodified.
    ANALYST/LLM-ASSISTED, requiring free-text/semantic judgment already
    produced upstream by a human or a separate analyst/LLM process, and
    therefore NEVER constructed by this module (see "Core design
    principle" below): `CausalAnalysis`, `ExpectationsInterpretation`,
    `AdversarialChallenge`, `ValidatorRelationship`, `SurvivalAssessment`,
    `ResearchSynthesis`, `AlternativeHypothesis`, `ExpectationsMap`,
    `ThesisVariantPerceptionAssessment`. Confirmed by direct reading of
    `tests/thesis_watch/fixtures.py::_finish_thesis_from_causal_analysis`
    (the smallest legal `ThesisVersion` object graph still requires a
    real `CausalAnalysis`, `ScenarioSet`, `PayoffAssessment`,
    `SurvivalAssessment`, and `ValidatedAsymmetryAssessment` -- none of
    which this module has any basis to fabricate).
    HUMAN DECISION BOUNDARY, never invoked by this module at all:
    `ThesisVersion` creation/acceptance, `HumanDecision`, trade
    sizing/action. This module only ever READS existing `ThesisVersion`/
    `HumanDecision` state (via the read-only derivation stage) -- it
    contains no `ThesisVersionRepository.add()` or
    `HumanDecisionRepository.add()` call anywhere.

**No existing orchestration was found to duplicate.** `discovery_engine.
py`'s own docstring explicitly defers this: "Phase 2 deliberately does
NOT build a re-evaluation/orchestration mechanism... That responsibility
belongs to a future research-queue/prioritization phase." Every existing
test bundle (`tests/thesis_watch/fixtures.py`, `tests/thesis_watch/
attention_queue_fixtures.py`) wires these same collaborators together by
hand, once per test -- there is no single production-shaped callable that
does it. This module is that callable.

**Core design principle: never manufacture an output for a stage whose
real input does not exist.** This module accepts exactly three kinds of
"fresh input" (see `run_daily_engine`'s own parameters) and does nothing
else:

    new_research_claims                    -> ResearchClaimRepository.add()
    change_discovery_requests              -> ChangeDiscoveryEngine.evaluate()
    expected_event_resolution_requests     -> ExpectedEventReviewService.
                                               record_expected_event_resolution()

Deliberately absent from that list (and confirmed absent from the task's
own "Scope of the daily run" list): a new `ThesisVersion`, a new
`CausalAnalysis`, a new `AlternativeHypothesis`, a new `HumanDecision`,
or any other analyst/human-authored object -- these remain out-of-band,
created independently by whatever human/analyst/LLM process already
creates them today, and are simply READ as pre-existing repository state
by the final derivation stage. This module never guesses at their
content.

**Pipeline order actually implemented** (Stage D reads whatever Stage A/B
just wrote, so A/B necessarily execute first; A and B are mutually
independent and execute in the order given only for report
readability, never because one depends on the other):

    Stage 0 (Research Claim ingestion) -- `new_research_claims`, if any,
             persisted via `ResearchClaimRepository.add()`. A caller-
             supplied claim's CONTENT is never invented here -- an
             upstream evidence-extraction process (`research.evidence_
             extractor` or a human) already produced it; this stage only
             stores it, exactly `add_fact_claim`'s own test-fixture
             convention, made production-shaped.
    Stage A (Change Discovery)         -- `change_discovery_requests`,
             if any, each run through `ChangeDiscoveryEngine.evaluate()`
             (thesis_watch=`ThesisWatchPromotionIntegration` already
             wired -- promotion and the ChangeCandidate Thesis Watch
             path both happen INSIDE this one call).
    Stage B (ExpectedEvent resolution) -- `expected_event_resolution_
             requests`, if any, each run through `ExpectedEventReviewService.
             record_expected_event_resolution()` (effective-resolution
             derivation and the ExpectedEvent Thesis Watch path both
             happen INSIDE this one call).
    Stage D (current-state derivation) -- ALWAYS executes (it needs no
             fresh input; it reflects whatever the repositories now
             contain, including anything Stage 0/A/B just wrote), via
             `build_daily_attention_brief()`. Never skipped, never
             marked "no input" -- see `StageStatus`.

Thesis Watch itself (docs/ENGINE_SPEC.md §46.1) is never re-implemented
or broadened here: both stages call into it only through its own two
existing, unchanged production entry points
(`ThesisWatchPromotionIntegration.evaluate_promoted_candidate`,
`ThesisWatchResolutionIntegration.evaluate_resolution`), and this
module's job stops at "did the call happen and what did it return,"
never "should this signal count as relevant" -- that determination
remains entirely inside the existing, approved gate.

**Idempotency -- rely on subsystem identity, never invent a second
scheme.** Two subsystems here have genuinely different native
idempotency shapes (audited, not assumed):

  - `ExpectedEventResolutionRepository`/`ResearchClaimRepository`
    already enforce PERMANENT identity on their own caller-supplied id
    (`resolution_id`/`claim_id`) -- a repeat `add()` with the same id
    always raises, regardless of content. This module pre-checks
    `repository.get(id)` before calling `add()`/the review service (so
    a legitimate retry with the SAME id is a REUSED no-op, never a raised
    error reaching the caller), and ADDITIONALLY verifies the existing
    record's own natural-key content matches the incoming request
    (`_resolution_content_mismatch`) -- catching the one gap the
    repository's own existence check does NOT cover: a caller reusing an
    id for a genuinely DIFFERENT request is a real bug (`INVALID_INPUT`,
    isolated, never silently ignored or silently overwritten), not a
    replay.
  - `ChangeCandidateRepository` has NO natural-key identity at all --
    `candidate_id` is assigned internally by `ChangeDiscoveryEngine` from
    a per-instance sequence counter, and re-running an identical
    materiality question at a genuinely later date is legitimate,
    intended behavior (a new, real evaluation, correctly marked
    `NoveltyStatus.RECURRING`), not a duplicate to be suppressed. The
    dedup identity this module therefore uses is `(run_id, company_id,
    security_id, metric_id, change_family)` -- reusing `ChangeCandidate`'s
    own already-existing, already-queryable fields (exactly
    `_compute_novelty`'s own precedent, scoped additionally to `run_id`),
    never a new competing id scheme. A retried run MUST reuse the same
    `run_id` for this protection to apply -- a fresh `run_id` is, by
    definition, a new run, and is correctly allowed to produce a new,
    additional `ChangeCandidate` for the same metric/company/family.

**Failure isolation.** Each request in `change_discovery_requests`/
`expected_event_resolution_requests`/`new_research_claims` is processed
independently inside its own `try`/`except`; one request's failure never
prevents any other request, or the final derivation stage, from
executing (`DailyEngineRunResult.has_failures` / `.failures` surface
every isolated failure explicitly -- never swallowed silently).
`FailureCategory.INVALID_INPUT` covers every caught `ValueError` (a
validation rejection from the underlying repository -- malformed
reference, PIT-order violation, natural-key conflict, or this module's
own content-mismatch check); `FailureCategory.SUBSYSTEM_FAILURE` covers
any other caught `Exception`.

**One documented exception to per-request isolation, discovered by
reading `discovery_engine.py`'s own docstring, not invented here:**
`AmbiguousRevisionError` (raised by the Phase 1 metric-observation layer
when two revisions of the same logical key are tied for "current") is
explicitly documented at its own origin as something that "must
propagate to the caller, not be silently absorbed into a blocked
candidate." This module honors that existing invariant exactly: it is
the one exception type this module re-raises rather than isolating,
aborting the ENTIRE run (no partial `DailyEngineRunResult` at all) --
matching the task's own "unless an existing invariant requires global
abort" carve-out precisely, rather than inventing a softer containment
policy that would contradict an already-documented design decision.

**Intra-batch order sensitivity, discovered during testing and
documented rather than hidden.** When two `ExpectedEventResolutionRequest`s
for the SAME `expected_event_id` share one effective `as_of_time` (the
common case: neither sets its own, so both default to the run's own
`as_of`), they are still processed sequentially within one call to this
module. The FIRST one recorded is briefly the sole head at the instant
`ExpectedEventReviewService.record_expected_event_resolution` computes
its own post-write effective state, and therefore DOES reach Thesis
Watch (a real, permanent `ThesisWatchEvaluation` -- `evidence_extractor`'s
own "always fully populated, never a draft" convention applies; nothing
here is retracted). The second one does not, since the event is already
`AMBIGUOUS` by the time it is recorded. This is not a bug this module
works around: `attention_queue()`'s own fresh re-derivation (its own
"historical event vs. current attention state" distinction) correctly
reclassifies the first evaluation as `AMBIGUOUS_EVIDENCE` the instant a
caller reads the CURRENT state, so the FINAL brief is always order-
independent even though which specific resolution's id ended up
attached to a permanent `ThesisWatchEvaluation` record is not. Verified
directly (`tests/orchestration/test_daily_engine.py::
Case4AmbiguousExpectedEventTests`).

**PIT correctness.** Every stage is handed the same caller-supplied
`as_of`, and no stage reads `datetime.now()`. The caller's `mode` does NOT
reach every stage. The real per-stage semantics are:

  - Change Discovery (`ChangeDiscoveryEngine.evaluate()`, which takes no
    `mode`) reads facts and period identities with `RESEARCH_AS_OF(as_of)`:
    what was public by `as_of`, whether or not this system had recorded it
    by then. Each fact's metric definition is read `RESEARCH_AS_OF` that
    fact's own public time. Its other reads have fixed semantics of their
    own: the latest data-health run recorded by `as_of`, and prior
    candidates and rejections evaluated before `as_of`.
  - The Thesis Watch evaluation that Change Discovery triggers for a
    PROMOTED candidate always uses `OPERATIONAL_REPLAY`, as chosen inside
    `discovery_engine.py`.
  - Expected-event resolution, the thesis-head lookup behind each
    outcome's `thesis_watch_evaluation_ids`, and the final attention
    brief use the caller's `mode`.

So an `OPERATIONAL_REPLAY` run at `as_of` is not a faithful replay of what
this system could have known then: a fact that was public by `as_of` but
recorded only afterwards (a backfill) still feeds Change Discovery. This
is the current design, pinned by `tests/orchestration/test_daily_engine.py::
PerStagePointInTimeSemanticsTests`. Changing it is a point-in-time
semantics question for a Method Change RFC, not an implementation detail.

`mode` defaults to `AsOfMode.OPERATIONAL_REPLAY` (this module's
production-run default) rather than `AsOfMode.RESEARCH` (the query-layer
default `attention_queue`/`research_queue`/`build_daily_attention_brief`
use). A caller doing historical or counterfactual replay may pass
`AsOfMode.RESEARCH` explicitly.

**Methodology-version handling -- audited, not invented.** Direct
inspection of every repository this module touches confirms
`methodology_version` is validated ONLY as a non-empty string, everywhere
(`_validate_methodology_version_invariants` in `methodology/versions.py`
and every per-artifact `__post_init__` in this codebase) -- no existing
repository rule anywhere cross-checks one artifact's `methodology_version`
against another's, or rejects "mixing" two different values. This module
therefore does exactly what existing behavior already supports: it
accepts ONE explicit `methodology_version` for the run and threads it,
unchanged, into every NEW artifact it creates (`ChangeCandidate` via
`ChangeDiscoveryEngine`'s own constructor parameter, `ExpectedEventResolution`
via the review service's own parameter) -- it does NOT invent a new
cross-artifact compatibility check that no existing repository already
enforces, and it does NOT build a methodology migration system. If a
future Method-Change RFC adds real cross-artifact enforcement, this
module inherits it automatically (it calls the same constructors/
repositories a stricter version would validate against).

**Company/universe scope.** `company_id=None` runs the full universe
(every fresh-input request is still processed regardless of scope;
`company_id` scopes only the final Daily Attention Brief's own read,
exactly `build_daily_attention_brief`'s own existing `company_id`
parameter) -- `company_id="X"` additionally restricts the brief to one
company. `holdings_only=True` layers `build_daily_attention_brief`'s own
existing portfolio-scope filter on top, unchanged.

**Non-goals** (unchanged from every other Thesis Watch/Attention/
Research slice in this codebase): no new investment methodology, no
persisted review-action schema, no scheduler, no notifications, no web/
news scraping, no SEC ingestion, no brokerage integration, no automatic
resolution of an unstructured `ExpectedEvent`, no automatic
`HumanDecision`, no trade generation, no new ranking/scoring system, no
ReverseDCF change.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeCandidate,
    ChangeCandidateRepository,
    ChangeDiscoveryEngine,
    ChangeFamily,
    MaterialityRuleFn,
    RejectionMemoryRepository,
)
from investment_engine.decision.decision_thesis_context import DecisionThesisContextRepository
from investment_engine.decision.human_decision import HumanDecisionRepository
from investment_engine.forecasts.calendar import EventResolutionStatus, ExpectationCalendarRepository
from investment_engine.forecasts.expected_event_resolution import (
    EffectiveResolutionStatus,
    ExpectedEventResolution,
    ExpectedEventResolutionRepository,
    effective_resolution,
)
from investment_engine.point_in_time.data_health import DataHealthRunRepository
from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocumentRepository
from investment_engine.point_in_time.metrics import MetricDefinitionRepository, MetricObservationRepository
from investment_engine.point_in_time.period_identity import ReportedPeriodIdentityRepository
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.research.claims import ResearchClaim, ResearchClaimRepository
from investment_engine.research.document_derived_facts import DocumentDerivedMetricFactRepository, comparison_semantics_lookup
from investment_engine.thesis.thesis_version import ThesisVersionRepository
from investment_engine.thesis.variant_perception import ThesisVariantPerceptionAssessmentRepository
from investment_engine.thesis_watch.caller_integration import ThesisWatchPromotionIntegration
from investment_engine.thesis_watch.daily_brief import DailyAttentionBrief, build_daily_attention_brief
from investment_engine.thesis_watch.evaluation import ThesisWatchEvaluationRepository, ThesisWatchSignalType
from investment_engine.thesis_watch.head_selection import select_current_thesis_heads
from investment_engine.thesis_watch.resolution_integration import ThesisWatchResolutionIntegration
from investment_engine.thesis_watch.review_service import ExpectedEventReviewService
from investment_engine.underwriting.scenarios import ScenarioSetRepository

__all__ = [
    "StageName",
    "StageStatus",
    "StageExecutionRecord",
    "RequestOutcomeStatus",
    "FailureCategory",
    "ChangeDiscoveryRequest",
    "ExpectedEventResolutionRequest",
    "ResearchClaimIngestionOutcome",
    "ChangeDiscoveryOutcome",
    "ExpectedEventResolutionOutcomeRecord",
    "DailyEngineRepositories",
    "DailyEngineRunResult",
    "run_daily_engine",
]


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


class StageName(Enum):
    RESEARCH_CLAIM_INGESTION = "RESEARCH_CLAIM_INGESTION"
    CHANGE_DISCOVERY = "CHANGE_DISCOVERY"
    EXPECTED_EVENT_RESOLUTION = "EXPECTED_EVENT_RESOLUTION"
    CURRENT_STATE_DERIVATION = "CURRENT_STATE_DERIVATION"


class StageStatus(Enum):
    EXECUTED = "EXECUTED"
    SKIPPED_NO_INPUT = "SKIPPED_NO_INPUT"


@dataclass(frozen=True)
class StageExecutionRecord:
    stage: StageName
    status: StageStatus
    reason: str


class RequestOutcomeStatus(Enum):
    """`CREATED` -- a genuinely new artifact was persisted this call.
    `REUSED` -- an identical, already-persisted artifact from a prior
    call under the same identity was found; nothing new was written.
    `FAILED` -- this one request was rejected or errored; isolated,
    never aborting sibling requests (module docstring)."""

    CREATED = "CREATED"
    REUSED = "REUSED"
    FAILED = "FAILED"


class FailureCategory(Enum):
    INVALID_INPUT = "INVALID_INPUT"
    SUBSYSTEM_FAILURE = "SUBSYSTEM_FAILURE"


@dataclass(frozen=True)
class ChangeDiscoveryRequest:
    """One (company, security, metric, change_family) question to ask
    `ChangeDiscoveryEngine.evaluate()` -- NOT a pre-built `ChangeCandidate`
    (the engine, unchanged, produces that). Fresh MetricObservation/
    MetricDefinition/SourceDocument ingestion is an upstream concern
    (module docstring's own non-goals) -- this request only says WHICH
    already-ingested metric/company/family combination to (re-)evaluate
    today; `detected_at`/`current_effective_at` default to the run's own
    `as_of` and to the latest available period, exactly `evaluate()`'s
    own defaults."""

    company_id: str
    security_id: str
    metric_id: str
    change_family: ChangeFamily
    detected_at: Optional[dt.datetime] = None
    current_effective_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        _require_non_blank("company_id", self.company_id)
        _require_non_blank("security_id", self.security_id)
        _require_non_blank("metric_id", self.metric_id)
        if not isinstance(self.change_family, ChangeFamily):
            raise ValueError(f"change_family must be a ChangeFamily member, got {self.change_family!r}")


@dataclass(frozen=True)
class ExpectedEventResolutionRequest:
    """One caller-supplied event-resolution judgment -- the semantic
    determination (`result`/`rationale`/cited evidence) is ALREADY made
    by the caller (a human, or an already-reviewed upstream process);
    this module never infers it (module docstring's own non-goals: "no
    automatic resolution of an unstructured ExpectedEvent"). Mirrors
    `ExpectedEventReviewService.record_expected_event_resolution`'s own
    parameter set exactly. `as_of_time`/`detected_at`/`ingested_at`
    default to the run's own `as_of` when not given."""

    resolution_id: str
    expected_event_id: str
    result: EventResolutionStatus
    rationale: str
    company_id: str
    security_id: Optional[str]
    evidence_claim_ids: tuple[str, ...] = ()
    resolving_change_candidate_id: Optional[str] = None
    supersedes_resolution_ids: tuple[str, ...] = ()
    as_of_time: Optional[dt.datetime] = None
    detected_at: Optional[dt.datetime] = None
    ingested_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "evidence_claim_ids", tuple(self.evidence_claim_ids))
        object.__setattr__(self, "supersedes_resolution_ids", tuple(self.supersedes_resolution_ids))
        _require_non_blank("resolution_id", self.resolution_id)
        _require_non_blank("expected_event_id", self.expected_event_id)
        _require_non_blank("rationale", self.rationale)
        _require_non_blank("company_id", self.company_id)
        if not isinstance(self.result, EventResolutionStatus):
            raise ValueError(f"result must be an EventResolutionStatus member, got {self.result!r}")


@dataclass(frozen=True)
class ResearchClaimIngestionOutcome:
    claim_id: str
    outcome: RequestOutcomeStatus
    failure_category: Optional[FailureCategory]
    failure_message: Optional[str]


@dataclass(frozen=True)
class ChangeDiscoveryOutcome:
    request: ChangeDiscoveryRequest
    outcome: RequestOutcomeStatus
    candidate_id: Optional[str]
    candidate_status: Optional[CandidateStatus]
    thesis_watch_evaluation_ids: tuple[str, ...]
    failure_category: Optional[FailureCategory]
    failure_message: Optional[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "thesis_watch_evaluation_ids", tuple(self.thesis_watch_evaluation_ids))


@dataclass(frozen=True)
class ExpectedEventResolutionOutcomeRecord:
    request: ExpectedEventResolutionRequest
    outcome: RequestOutcomeStatus
    resolution_id: Optional[str]
    effective_status: Optional[EffectiveResolutionStatus]
    thesis_watch_evaluation_ids: tuple[str, ...]
    failure_category: Optional[FailureCategory]
    failure_message: Optional[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "thesis_watch_evaluation_ids", tuple(self.thesis_watch_evaluation_ids))


@dataclass(frozen=True)
class DailyEngineRepositories:
    """Every collaborator `run_daily_engine` needs, bundled into one
    small, concretely-typed object -- the same shape convention
    `ThesisWatchPromotionIntegration`/`ThesisWatchResolutionIntegration`/
    `ExpectedEventReviewService` already established, extended to the
    full pipeline this module composes. Every field is a REAL, already-
    existing repository interface; this dataclass introduces no new
    schema of its own."""

    # Phase 1/2 -- Change Discovery's own dependency set, unchanged.
    observations: MetricObservationRepository
    definitions: MetricDefinitionRepository
    documents: SourceDocumentRepository
    data_health: DataHealthRunRepository
    change_candidates: ChangeCandidateRepository
    rejections: RejectionMemoryRepository

    claims: ResearchClaimRepository

    expected_events: ExpectationCalendarRepository
    resolutions: ExpectedEventResolutionRepository

    thesis_versions: ThesisVersionRepository
    thesis_watch_evaluations: ThesisWatchEvaluationRepository
    scenario_sets: ScenarioSetRepository
    causal_analyses: CausalAnalysisRepository
    human_decisions: HumanDecisionRepository

    # research.document_derived_facts's own typed-fact store: the attention
    # brief's evidence linkage, and (audit M3) the ONLY place a
    # document-derived observation's unit/comparison basis lives. Required,
    # never defaulted: with no store, Change Discovery could not tell a
    # document-derived observation from a definition-governed one and would
    # compare it as a plain float.
    document_derived_facts: DocumentDerivedMetricFactRepository

    decision_thesis_contexts: Optional[DecisionThesisContextRepository] = None
    variant_perception_assessments: Optional[ThesisVariantPerceptionAssessmentRepository] = None

    portfolio_snapshots: Optional[object] = None
    positions: Optional[object] = None

    # Annual-period RFC stage 1 (D2-D4): the chunk store `observations`
    # validates against, and the period-identity store bound to the same
    # documents, chunks and observations. Without both, XBRL acquisition fails
    # visibly for every requested company (nothing is ingested), and Change
    # Discovery treats every governed observation's identity as missing
    # (UNKNOWN). Optional so that a caller that never ingests SEC XBRL facts
    # (e.g. Corpus V2's document-only cases) is unaffected.
    chunks: Optional[SourceChunkRepository] = None
    period_identities: Optional[ReportedPeriodIdentityRepository] = None


@dataclass(frozen=True)
class DailyEngineRunResult:
    """Everything a caller needs to inspect one daily run -- references/
    ids over copies wherever practical (module docstring). No investment
    score of any kind is introduced anywhere in this type."""

    run_id: str
    methodology_version: str
    as_of: dt.datetime
    mode: AsOfMode
    recorded_at: dt.datetime
    company_id: Optional[str]

    stages: tuple[StageExecutionRecord, ...]

    research_claim_outcomes: tuple[ResearchClaimIngestionOutcome, ...]
    change_discovery_outcomes: tuple[ChangeDiscoveryOutcome, ...]
    expected_event_resolution_outcomes: tuple[ExpectedEventResolutionOutcomeRecord, ...]

    daily_attention_brief: DailyAttentionBrief

    def __post_init__(self) -> None:
        require_timezone_aware("as_of", self.as_of)
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "stages", tuple(self.stages))
        object.__setattr__(self, "research_claim_outcomes", tuple(self.research_claim_outcomes))
        object.__setattr__(self, "change_discovery_outcomes", tuple(self.change_discovery_outcomes))
        object.__setattr__(self, "expected_event_resolution_outcomes", tuple(self.expected_event_resolution_outcomes))

    @property
    def failures(self) -> tuple:
        return tuple(
            o for o in (*self.research_claim_outcomes, *self.change_discovery_outcomes, *self.expected_event_resolution_outcomes)
            if o.outcome is RequestOutcomeStatus.FAILED
        )

    @property
    def has_failures(self) -> bool:
        return bool(self.failures)

    @property
    def created_change_candidate_ids(self) -> tuple[str, ...]:
        return tuple(o.candidate_id for o in self.change_discovery_outcomes if o.outcome is RequestOutcomeStatus.CREATED)

    @property
    def reused_change_candidate_ids(self) -> tuple[str, ...]:
        return tuple(o.candidate_id for o in self.change_discovery_outcomes if o.outcome is RequestOutcomeStatus.REUSED)

    @property
    def created_resolution_ids(self) -> tuple[str, ...]:
        return tuple(o.resolution_id for o in self.expected_event_resolution_outcomes if o.outcome is RequestOutcomeStatus.CREATED)

    @property
    def reused_resolution_ids(self) -> tuple[str, ...]:
        return tuple(o.resolution_id for o in self.expected_event_resolution_outcomes if o.outcome is RequestOutcomeStatus.REUSED)

    @property
    def thesis_watch_evaluation_ids(self) -> tuple[str, ...]:
        ids: set = set()
        for o in self.change_discovery_outcomes:
            ids.update(o.thesis_watch_evaluation_ids)
        for o in self.expected_event_resolution_outcomes:
            ids.update(o.thesis_watch_evaluation_ids)
        return tuple(sorted(ids))


def _original_expected_event_ids(resolutions: ExpectedEventResolutionRepository) -> dict:
    """Derived fresh from repository state every call -- never a
    caller-maintained side dict (module docstring: `ExpectedEventResolutionRepository.all()`
    was added alongside this module specifically so this mapping never
    needs external bookkeeping across runs)."""
    return {f"{r.resolution_id}-EVENT": r.expected_event_id for r in resolutions.all()}


def _change_candidate_thesis_watch_evaluation_ids(
    repos: DailyEngineRepositories, candidate: ChangeCandidate, *, as_of: dt.datetime, mode: AsOfMode,
) -> tuple[str, ...]:
    if candidate.status is not CandidateStatus.PROMOTED:
        return ()
    heads = select_current_thesis_heads(
        repos.thesis_versions, company_id=candidate.company_id, security_id=candidate.security_id, as_of=as_of, mode=mode,
    )
    ids = []
    for head in heads:
        evaluation = repos.thesis_watch_evaluations.get_by_signal(
            head.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        )
        if evaluation is not None:
            ids.append(evaluation.thesis_watch_evaluation_id)
    return tuple(sorted(ids))


def _find_existing_candidate_for_run(
    change_candidates: ChangeCandidateRepository, *, run_id: str, request: ChangeDiscoveryRequest,
) -> Optional[ChangeCandidate]:
    """Idempotency identity for the Change Discovery path: `(run_id,
    company_id, security_id, metric_id, change_family)` -- see module
    docstring for why this, and not a new invented id, is the correct
    dedup key."""
    for candidate in change_candidates.for_company(request.company_id):
        if (
            candidate.run_id == run_id
            and candidate.security_id == request.security_id
            and candidate.metric_id == request.metric_id
            and candidate.change_family == request.change_family
        ):
            return candidate
    return None


def _ingest_research_claims(
    claims: ResearchClaimRepository, new_claims: tuple[ResearchClaim, ...],
) -> tuple[ResearchClaimIngestionOutcome, ...]:
    outcomes = []
    for claim in new_claims:
        if claims.get(claim.claim_id) is not None:
            outcomes.append(ResearchClaimIngestionOutcome(
                claim_id=claim.claim_id, outcome=RequestOutcomeStatus.REUSED, failure_category=None, failure_message=None,
            ))
            continue
        try:
            claims.add(claim)
        except ValueError as exc:
            outcomes.append(ResearchClaimIngestionOutcome(
                claim_id=claim.claim_id, outcome=RequestOutcomeStatus.FAILED,
                failure_category=FailureCategory.INVALID_INPUT, failure_message=str(exc),
            ))
            continue
        except Exception as exc:  # noqa: BLE001 -- module docstring: never swallow silently, isolate instead
            outcomes.append(ResearchClaimIngestionOutcome(
                claim_id=claim.claim_id, outcome=RequestOutcomeStatus.FAILED,
                failure_category=FailureCategory.SUBSYSTEM_FAILURE, failure_message=str(exc),
            ))
            continue
        outcomes.append(ResearchClaimIngestionOutcome(
            claim_id=claim.claim_id, outcome=RequestOutcomeStatus.CREATED, failure_category=None, failure_message=None,
        ))
    return tuple(outcomes)


def _run_change_discovery(
    repos: DailyEngineRepositories, *, run_id: str, methodology_version: str, as_of: dt.datetime, mode: AsOfMode,
    recorded_at: dt.datetime, materiality_rule: Optional[MaterialityRuleFn], max_baseline_periods: int,
    requests: tuple[ChangeDiscoveryRequest, ...],
) -> tuple[ChangeDiscoveryOutcome, ...]:
    thesis_watch_integration = ThesisWatchPromotionIntegration(
        thesis_versions=repos.thesis_versions, scenario_sets=repos.scenario_sets,
        causal_analyses=repos.causal_analyses, thesis_watch_evaluations=repos.thesis_watch_evaluations,
    )
    # Audit M3: document-derived observations carry typed unit/comparison-basis
    # semantics on their persisted fact; Change Discovery must compare on them.
    comparison_semantics = comparison_semantics_lookup(repos.document_derived_facts)
    engine = ChangeDiscoveryEngine(
        observations=repos.observations, definitions=repos.definitions, documents=repos.documents,
        data_health=repos.data_health, candidates=repos.change_candidates, rejections=repos.rejections,
        methodology_version=methodology_version, run_id=run_id, comparison_semantics=comparison_semantics,
        materiality_rule=materiality_rule, max_baseline_periods=max_baseline_periods,
        thesis_watch=thesis_watch_integration, period_identities=repos.period_identities,
    )

    outcomes = []
    for request in requests:
        existing = _find_existing_candidate_for_run(repos.change_candidates, run_id=run_id, request=request)
        if existing is not None:
            tw_ids = _change_candidate_thesis_watch_evaluation_ids(repos, existing, as_of=as_of, mode=mode)
            outcomes.append(ChangeDiscoveryOutcome(
                request=request, outcome=RequestOutcomeStatus.REUSED, candidate_id=existing.candidate_id,
                candidate_status=existing.status, thesis_watch_evaluation_ids=tw_ids,
                failure_category=None, failure_message=None,
            ))
            continue

        try:
            candidate = engine.evaluate(
                company_id=request.company_id, security_id=request.security_id, metric_id=request.metric_id,
                change_family=request.change_family, as_of=as_of,
                detected_at=request.detected_at, current_effective_at=request.current_effective_at,
            )
        except AmbiguousRevisionError:
            # Module docstring: this specific invariant is documented at its own origin as
            # something that must propagate to the caller, never be isolated per-request.
            raise
        except ValueError as exc:
            outcomes.append(ChangeDiscoveryOutcome(
                request=request, outcome=RequestOutcomeStatus.FAILED, candidate_id=None, candidate_status=None,
                thesis_watch_evaluation_ids=(), failure_category=FailureCategory.INVALID_INPUT, failure_message=str(exc),
            ))
            continue
        except Exception as exc:  # noqa: BLE001
            outcomes.append(ChangeDiscoveryOutcome(
                request=request, outcome=RequestOutcomeStatus.FAILED, candidate_id=None, candidate_status=None,
                thesis_watch_evaluation_ids=(), failure_category=FailureCategory.SUBSYSTEM_FAILURE, failure_message=str(exc),
            ))
            continue

        tw_ids = _change_candidate_thesis_watch_evaluation_ids(repos, candidate, as_of=as_of, mode=mode)
        outcomes.append(ChangeDiscoveryOutcome(
            request=request, outcome=RequestOutcomeStatus.CREATED, candidate_id=candidate.candidate_id,
            candidate_status=candidate.status, thesis_watch_evaluation_ids=tw_ids,
            failure_category=None, failure_message=None,
        ))
    return tuple(outcomes)


def _resolution_content_mismatch(existing: ExpectedEventResolution, request: ExpectedEventResolutionRequest) -> Optional[str]:
    """`None` if `existing` (found via `resolution_id`) is exactly what
    `request` would have produced; otherwise a human-readable description
    of every differing field -- the one check `ExpectedEventResolutionRepository.
    add()`'s own existence guard does not perform (module docstring)."""
    fields = (
        ("expected_event_id", existing.expected_event_id, request.expected_event_id),
        ("result", existing.result, request.result),
        ("company_id", existing.company_id, request.company_id),
        ("security_id", existing.security_id, request.security_id),
        ("resolving_change_candidate_id", existing.resolving_change_candidate_id, request.resolving_change_candidate_id),
        ("evidence_claim_ids", tuple(sorted(existing.evidence_claim_ids)), tuple(sorted(request.evidence_claim_ids))),
        ("supersedes_resolution_ids", tuple(sorted(existing.supersedes_resolution_ids)), tuple(sorted(request.supersedes_resolution_ids))),
    )
    mismatches = [f"{name} (existing={existing_val!r}, requested={requested_val!r})" for name, existing_val, requested_val in fields if existing_val != requested_val]
    return "; ".join(mismatches) if mismatches else None


def _run_expected_event_resolutions(
    repos: DailyEngineRepositories, *, run_id: str, methodology_version: str, as_of: dt.datetime, mode: AsOfMode,
    recorded_at: dt.datetime, requests: tuple[ExpectedEventResolutionRequest, ...],
) -> tuple[ExpectedEventResolutionOutcomeRecord, ...]:
    resolution_integration = ThesisWatchResolutionIntegration(
        thesis_versions=repos.thesis_versions, expected_events=repos.expected_events,
        resolutions=repos.resolutions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
    )
    review_service = ExpectedEventReviewService(resolutions=repos.resolutions, thesis_watch_integration=resolution_integration)

    outcomes = []
    for request in requests:
        existing = repos.resolutions.get(request.resolution_id)
        if existing is not None:
            mismatch = _resolution_content_mismatch(existing, request)
            if mismatch is not None:
                outcomes.append(ExpectedEventResolutionOutcomeRecord(
                    request=request, outcome=RequestOutcomeStatus.FAILED, resolution_id=None, effective_status=None,
                    thesis_watch_evaluation_ids=(), failure_category=FailureCategory.INVALID_INPUT,
                    failure_message=f"resolution_id {request.resolution_id!r} already exists with different content: {mismatch}",
                ))
                continue
            # Same id, same content -- a legitimate retry. Re-derive idempotently rather than
            # re-deriving the lookup logic here: evaluate_resolution() is already a no-op replay.
            replayed = resolution_integration.evaluate_resolution(
                request.expected_event_id, as_of=as_of, mode=mode, recorded_at=recorded_at,
            )
            effective = effective_resolution(request.expected_event_id, as_of, resolutions=repos.resolutions, mode=mode)
            outcomes.append(ExpectedEventResolutionOutcomeRecord(
                request=request, outcome=RequestOutcomeStatus.REUSED, resolution_id=existing.resolution_id,
                effective_status=effective.status, thesis_watch_evaluation_ids=tuple(sorted(e.thesis_watch_evaluation_id for e in replayed)),
                failure_category=None, failure_message=None,
            ))
            continue

        try:
            review_outcome = review_service.record_expected_event_resolution(
                resolution_id=request.resolution_id, expected_event_id=request.expected_event_id,
                result=request.result, evidence_claim_ids=request.evidence_claim_ids,
                resolving_change_candidate_id=request.resolving_change_candidate_id,
                supersedes_resolution_ids=request.supersedes_resolution_ids,
                rationale=request.rationale, run_id=run_id, methodology_version=methodology_version,
                company_id=request.company_id, security_id=request.security_id,
                as_of_time=request.as_of_time if request.as_of_time is not None else as_of,
                detected_at=request.detected_at if request.detected_at is not None else as_of,
                ingested_at=request.ingested_at if request.ingested_at is not None else as_of,
                recorded_at=recorded_at, mode=mode,
            )
        except ValueError as exc:
            outcomes.append(ExpectedEventResolutionOutcomeRecord(
                request=request, outcome=RequestOutcomeStatus.FAILED, resolution_id=None, effective_status=None,
                thesis_watch_evaluation_ids=(), failure_category=FailureCategory.INVALID_INPUT, failure_message=str(exc),
            ))
            continue
        except Exception as exc:  # noqa: BLE001
            outcomes.append(ExpectedEventResolutionOutcomeRecord(
                request=request, outcome=RequestOutcomeStatus.FAILED, resolution_id=None, effective_status=None,
                thesis_watch_evaluation_ids=(), failure_category=FailureCategory.SUBSYSTEM_FAILURE, failure_message=str(exc),
            ))
            continue

        outcomes.append(ExpectedEventResolutionOutcomeRecord(
            request=request, outcome=RequestOutcomeStatus.CREATED, resolution_id=review_outcome.resolution.resolution_id,
            effective_status=review_outcome.effective.status,
            thesis_watch_evaluation_ids=tuple(sorted(e.thesis_watch_evaluation_id for e in review_outcome.thesis_watch_evaluations)),
            failure_category=None, failure_message=None,
        ))
    return tuple(outcomes)


def run_daily_engine(
    repos: DailyEngineRepositories,
    *,
    run_id: str,
    methodology_version: str,
    as_of: dt.datetime,
    recorded_at: dt.datetime,
    mode: AsOfMode = AsOfMode.OPERATIONAL_REPLAY,
    company_id: Optional[str] = None,
    holdings_only: bool = False,
    new_research_claims: tuple[ResearchClaim, ...] = (),
    change_discovery_requests: tuple[ChangeDiscoveryRequest, ...] = (),
    expected_event_resolution_requests: tuple[ExpectedEventResolutionRequest, ...] = (),
    materiality_rule: Optional[MaterialityRuleFn] = None,
    max_baseline_periods: int = 8,
) -> DailyEngineRunResult:
    """Run one daily orchestration pass. See module docstring for the
    full pipeline, idempotency, and failure-isolation design.

    Raises `AmbiguousRevisionError` (propagated, never isolated) if the
    Change Discovery stage hits a genuine simultaneous-revision tie --
    the one existing invariant that requires aborting the whole run
    rather than isolating a single request's failure (module docstring).
    Every other per-request failure is isolated into that request's own
    outcome record; the run itself always returns a `DailyEngineRunResult`
    in every other case."""
    require_timezone_aware("as_of", as_of)
    require_timezone_aware("recorded_at", recorded_at)
    _require_non_blank("run_id", run_id)
    _require_non_blank("methodology_version", methodology_version)

    stages: list[StageExecutionRecord] = []

    if new_research_claims:
        research_claim_outcomes = _ingest_research_claims(repos.claims, new_research_claims)
        stages.append(StageExecutionRecord(
            stage=StageName.RESEARCH_CLAIM_INGESTION, status=StageStatus.EXECUTED,
            reason=f"{len(new_research_claims)} new_research_claims supplied",
        ))
    else:
        research_claim_outcomes = ()
        stages.append(StageExecutionRecord(
            stage=StageName.RESEARCH_CLAIM_INGESTION, status=StageStatus.SKIPPED_NO_INPUT,
            reason="no new_research_claims supplied",
        ))

    if change_discovery_requests:
        change_discovery_outcomes = _run_change_discovery(
            repos, run_id=run_id, methodology_version=methodology_version, as_of=as_of, mode=mode,
            recorded_at=recorded_at, materiality_rule=materiality_rule, max_baseline_periods=max_baseline_periods,
            requests=change_discovery_requests,
        )
        stages.append(StageExecutionRecord(
            stage=StageName.CHANGE_DISCOVERY, status=StageStatus.EXECUTED,
            reason=f"{len(change_discovery_requests)} change_discovery_requests supplied",
        ))
    else:
        change_discovery_outcomes = ()
        stages.append(StageExecutionRecord(
            stage=StageName.CHANGE_DISCOVERY, status=StageStatus.SKIPPED_NO_INPUT,
            reason="no change_discovery_requests supplied",
        ))

    if expected_event_resolution_requests:
        expected_event_resolution_outcomes = _run_expected_event_resolutions(
            repos, run_id=run_id, methodology_version=methodology_version, as_of=as_of, mode=mode,
            recorded_at=recorded_at, requests=expected_event_resolution_requests,
        )
        stages.append(StageExecutionRecord(
            stage=StageName.EXPECTED_EVENT_RESOLUTION, status=StageStatus.EXECUTED,
            reason=f"{len(expected_event_resolution_requests)} expected_event_resolution_requests supplied",
        ))
    else:
        expected_event_resolution_outcomes = ()
        stages.append(StageExecutionRecord(
            stage=StageName.EXPECTED_EVENT_RESOLUTION, status=StageStatus.SKIPPED_NO_INPUT,
            reason="no expected_event_resolution_requests supplied",
        ))

    original_expected_event_ids = _original_expected_event_ids(repos.resolutions)
    brief = build_daily_attention_brief(
        as_of=as_of, company_id=company_id, mode=mode,
        thesis_versions=repos.thesis_versions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
        human_decisions=repos.human_decisions, decision_thesis_contexts=repos.decision_thesis_contexts,
        resolutions=repos.resolutions, original_expected_event_ids=original_expected_event_ids,
        variant_perception_assessments=repos.variant_perception_assessments,
        holdings_only=holdings_only, portfolio_snapshots=repos.portfolio_snapshots, positions=repos.positions,
        claims=repos.claims, change_candidates=repos.change_candidates, document_derived_facts=repos.document_derived_facts,
    )
    stages.append(StageExecutionRecord(
        stage=StageName.CURRENT_STATE_DERIVATION, status=StageStatus.EXECUTED,
        reason="always executed -- reflects current repository state regardless of fresh inputs this run",
    ))

    return DailyEngineRunResult(
        run_id=run_id, methodology_version=methodology_version, as_of=as_of, mode=mode, recorded_at=recorded_at,
        company_id=company_id, stages=tuple(stages),
        research_claim_outcomes=research_claim_outcomes,
        change_discovery_outcomes=change_discovery_outcomes,
        expected_event_resolution_outcomes=expected_event_resolution_outcomes,
        daily_attention_brief=brief,
    )
