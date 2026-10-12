"""The Change Discovery engine, per docs/ENGINE_SPEC.md §§19-21, 63.

Deterministic only: no LLM reasoning, no agent orchestration, no
valuation/reverse-expectations, no portfolio optimization, no automated
trading. `ChangeDiscoveryEngine.evaluate()` answers one narrow question for
one (company, security, metric) at a time — "has this reliable signal
changed, relative to a comparable historical baseline, in a way that is
material?" — and always returns a fully-populated ChangeCandidate: PROMOTED
(a positive determination), REJECTED (a genuine negative determination —
materiality was actually assessed and found NOT_MATERIAL), or PENDING
(assessment was blocked or inconclusive — missing/conflicting/unhealthy
data, an unresolved metric-definition change, or a materiality rule that
itself reports NEEDS_RESEARCH). Only REJECTED is written to rejection
memory (docs/ENGINE_SPEC.md §63: rejection memory exists to prevent
repeated wasted research on ideas already found NOT to matter — a PENDING
outcome hasn't been assessed yet, so recording it as a "rejection" would
wrongly suppress a future, better-informed re-evaluation).

A REJECTED candidate is not an error path: it is the recorded, auditable
answer "no", carrying exactly the same evidentiary detail as a PROMOTED one
(CLAUDE.md: "Preserve negative evidence").

Two further invariants (independent review, round 3):

  - Every history-dependent computation (novelty; rejection-memory lookups)
    is point-in-time correct: it depends only on the current evaluation's
    own `as_of` and on other evaluations' `evaluation_as_of`, never on the
    wall-clock order `evaluate()` calls happened to be made in.
  - The baseline scan never silently substitutes an older prior period for
    one that was skipped (due to disagreement, a metric-definition change,
    or corroborating claims that don't even agree on which definition
    applies). The first such skip stops the scan; anything it prevented is
    named explicitly on the candidate (`excluded_prior_periods`), and if
    the skip happened before ANY usable period was found, the whole
    evaluation is PENDING rather than presenting a comparison that never
    happened.

One further decision (independent review, round 4):

  - `PENDING` is not a "settled" outcome for novelty purposes. Only
    `PROMOTED` and `REJECTED` — cases where materiality was actually
    determined one way or the other — make a later evaluation of the same
    (company, metric, change_family) `RECURRING`. A run of `PENDING`
    evaluations (blocked by missing data, an unresolved definition
    conflict, etc.) never accumulates into a false "we've seen this
    before": each one is `NOVEL` until something actually gets resolved.
    This is a closed methodology decision, not an open item — see the
    Phase 2 checkpoint report.
  - Phase 2 deliberately does NOT build a re-evaluation/orchestration
    mechanism that automatically revisits `PENDING` candidates when new
    evidence arrives. That responsibility belongs to a future research-
    queue/prioritization phase (docs/ENGINE_SPEC.md §30-31, Phase 7),
    which decides *when and whether* to re-run `evaluate()` for a company
    whose prior evaluation was inconclusive. What Phase 2 guarantees today
    is only the data that phase will need: every `PENDING` candidate is
    stored exactly like a `PROMOTED`/`REJECTED` one (queryable via
    `ChangeCandidateRepository.get()` / `for_company()` /
    `for_company_as_of()`) and is never written to rejection memory, so a
    future orchestrator can find and retry it without any additional
    plumbing or migration.

Scope deliberately excluded from this module (see the Phase 2 completion
report for the full list): batch/multi-company scanning, change-family
inference from metric_id, any DERIVED-category baselining (only FACT
observations are used — see the note below), any numeric materiality
threshold (see materiality.MaterialityRuleFn), and any automatic
re-evaluation of PENDING candidates (see above).
"""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING, Optional

from investment_engine.change_discovery.change_candidate import (
    ChangeCandidate,
    ChangeCandidateRepository,
    ExcludedPriorPeriod,
)
from investment_engine.change_discovery.enums import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
)
from investment_engine.change_discovery.comparison_semantics import (
    ComparisonSemanticsLookup,
    ObservationComparisonSemantics,
    comparison_semantics_compatibility,
)
from investment_engine.change_discovery.errors import MaterialityRuleContractError
from investment_engine.change_discovery.materiality import (
    MaterialityInputs,
    MaterialityRuleFn,
    evidence_quality_for_source_type,
    weakest_evidence_quality,
)
from investment_engine.change_discovery.rejection_memory import (
    RejectionMemoryRepository,
    RejectionRecord,
)
from investment_engine.point_in_time.data_health import DataHealthRunRepository, DataHealthStatus
from investment_engine.point_in_time.documents import SourceDocumentRepository
from investment_engine.point_in_time.metrics import (
    MetricDefinition,
    MetricDefinitionRepository,
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.period_identity import (
    GroupPeriodIdentity,
    GroupPeriodIdentityStatus,
    PeriodComparability,
    ReportedPeriodIdentityRepository,
    assess_group_period_identity,
    compare_reported_periods,
    requires_period_identity,
)
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware

# Deferred to TYPE_CHECKING only: investment_engine.thesis_watch ->
# thesis_watch.caller_integration -> investment_engine.research.causal ->
# investment_engine.change_discovery.change_candidate closes a real import
# cycle back to this package. `from __future__ import annotations` (above)
# already makes every annotation in this module a lazy string, so the type
# is never needed at runtime -- only a real ThesisWatchPromotionIntegration
# instance is ever used (via duck typing), never the class object itself.
if TYPE_CHECKING:
    from investment_engine.thesis_watch import ThesisWatchPromotionIntegration


def _is_numeric(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _direction(current: float, prior: float) -> Direction:
    if current > prior:
        return Direction.INCREASE
    if current < prior:
        return Direction.DECREASE
    return Direction.UNCHANGED


def _definition_content_key(definition: Optional[MetricDefinition]):
    """A comparable, content-based identity for a metric definition. `None`
    (no definition registered) gets its own distinct key rather than being
    treated as equal OR automatically unequal to anything — see
    `_group_definition` and `_definition_compatibility`."""
    if definition is None:
        return None
    return (definition.name, definition.unit, definition.description)


def _definition_compatibility(a: Optional[MetricDefinition], b: Optional[MetricDefinition]) -> str:
    """Three-way, not two-way: whether `a` and `b` can be treated as the
    same methodology is "MATCH", "MISMATCH", or — when either side has no
    registered definition at all — "UNKNOWN". Collapsing the missing-
    definition case into "MISMATCH" (as an earlier version of this
    function did, via `a is None or b is None -> False`) would claim to
    have detected an actual methodology difference between two periods
    when in fact nothing is known about either one's definition — that is
    a comparability answer of UNKNOWN, not NOT_COMPARABLE (independent
    review, round 3)."""
    if a is None or b is None:
        return "UNKNOWN"
    return "MATCH" if _definition_content_key(a) == _definition_content_key(b) else "MISMATCH"


def _group_definition(
    definitions: MetricDefinitionRepository, metric_id: str, group: list[MetricObservation]
) -> tuple[Optional[MetricDefinition], bool]:
    """Resolves the metric definition in force for EVERY observation in a
    corroborating group and returns `(definition, all_agree)`.

    Independent review, round 3: previously, a single "representative"
    observation was chosen from a corroborating group (by observation_id
    ordering, or before that, by insertion order) and ONLY that
    representative's definition was consulted. If the group's members
    straddled a metric-definition/unit change — an internal
    inconsistency, not a difference between periods — the comparability
    outcome ended up depending purely on which observation_id happened to
    sort first, an arbitrary and non-substantive property. This function
    checks every member, not just one, so that fact can never happen:
    `all_agree` is False whenever the group's own corroborating claims do
    not all resolve to the identical definition (content-wise). A group
    where every member resolves to `None` (no definition ever registered)
    counts as agreeing (there is exactly one shared "we don't know" state);
    a group with a MIX of `None` and a real definition does not.
    """
    resolved = [definitions.research_as_of(metric_id, o.publicly_available_at) for o in group]
    keys = {_definition_content_key(d) for d in resolved}
    return resolved[0], len(keys) == 1


def _group_comparison_semantics(
    lookup: ComparisonSemanticsLookup, group: list[MetricObservation]
) -> tuple[Optional[ObservationComparisonSemantics], bool]:
    """`(semantics, all_agree)` for a corroborating group -- exactly
    `_group_definition`'s discipline applied to an observation's own typed
    comparison semantics (audit M3): every member is consulted, and a group
    whose members do not all carry identical semantics (including a mix of
    definition-governed and explicitly-typed members) does not agree."""
    resolved = [lookup(o) for o in group]
    return resolved[0], len(set(resolved)) == 1


def _values_conflict(group: list[MetricObservation]) -> bool:
    """True if `group` (all observations sharing one effective_at, already
    individually independent claim_ids per Phase 1's supersession rule)
    disagree on reported_value. Independent claims that happen to agree are
    corroboration, not conflict (docs/ENGINE_SPEC.md §3.4)."""
    if len(group) <= 1:
        return False
    first = group[0].reported_value
    return any(o.reported_value != first for o in group[1:])


def _sorted_by_observation_id(group: list[MetricObservation]) -> list[MetricObservation]:
    """A stable, deterministic ordering for a group of corroborating
    (agreeing) independent observations, keyed on `observation_id` — a
    structural identifier every observation already has, not an invented
    source-quality/trust ranking, and (per `_group_definition` above) never
    used to decide which METHODOLOGY applies — only to pick a single
    canonical representative where the schema requires one MetricObservation
    (e.g. `current_state`), and to produce an insertion-order-independent
    ordering when flattening a group into `historical_baselines` or a
    source-id tuple. Never used to decide which value "wins" — the group's
    members already agree on `reported_value` by the time this is called
    (see _values_conflict)."""
    return sorted(group, key=lambda o: o.observation_id)


def _source_ids(observations: list[MetricObservation]) -> tuple[str, ...]:
    """All distinct source_ids for `observations`, sorted for determinism.
    Never truncates to "the first" or "the best" source — every
    corroborating claim's evidence anchor is preserved."""
    return tuple(sorted({o.source_id for o in observations if o.source_id is not None}))


def _observation_ids(group: list[MetricObservation]) -> tuple[str, ...]:
    return tuple(sorted(o.observation_id for o in group))


# Annual-period RFC stage 1 (D4/D5): engine-enforced period identity for
# governed observations (`period_identity.requires_period_identity`). Each
# reason maps to the comparability status a blocked comparison reports. The RFC
# names PERIOD_IDENTITY_MISSING and INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD;
# the other names label outcomes the RFC states without naming.
_PERIOD_IDENTITY_BLOCK_STATUS = {
    "PERIOD_IDENTITY_MISSING": ComparabilityStatus.UNKNOWN,
    "MIXED_PERIOD_IDENTITY_GOVERNANCE": ComparabilityStatus.UNKNOWN,
    "INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD": ComparabilityStatus.NOT_COMPARABLE,
    "TTM_COMPARISON_NOT_APPROVED": ComparabilityStatus.UNKNOWN,
    "PERIOD_KIND_MISMATCH": ComparabilityStatus.NOT_COMPARABLE,
    "UNIT_MISMATCH": ComparabilityStatus.NOT_COMPARABLE,
    "ANNUAL_LENGTH_CLASS_NOT_COMPARABLE": ComparabilityStatus.NOT_COMPARABLE,
}


class ChangeDiscoveryEngine:
    """Orchestrates one deterministic Change Discovery evaluation.

    Holds only repository dependencies plus run-level identity
    (methodology_version, run_id) and the caller-supplied materiality rule
    — no state about any specific company/metric is held between calls, so
    `evaluate()` calls are independent and their result depends only on
    what is currently stored in the repositories as of the query's `as_of`
    and on other evaluations' own `evaluation_as_of` (never on the
    wall-clock order `evaluate()` was actually called in).

    `period_identities` (annual-period RFC stage 1, D4): the engine resolves
    period identity itself for every governed observation (SEC XBRL duration
    facts of the covered metrics), at this evaluation's `as_of` under
    RESEARCH_AS_OF, the only mode this engine reads. `None` -- or no visible
    verified record -- means the identity is MISSING: a governed observation
    is then never compared (UNKNOWN), and there is no both-missing match.
    Governed observations use the engine-resolved period identity
    exclusively: the caller's `comparison_semantics` lookup is never invoked
    for them, only for non-governed observations (owner clarification of D4,
    2026-10-11), so no lookup -- including one that raises or claims
    semantics -- can affect a governed comparison. Within a period,
    governed members must share period start, end, kind and unit; across
    periods, kind and unit must match and ANNUAL periods follow the approved
    length-class matrix. Non-governed observations behave exactly as before.

    `thesis_watch` (optional, `None` by default) is the narrowest correct
    Thesis Watch integration boundary (docs/THESIS_VERSION_SELECTION_DESIGN.md,
    ChangeCandidate path only): when supplied, every candidate this engine
    itself determines to be `PROMOTED` -- and only that determination, never
    re-derived or second-guessed here -- is evaluated against every current
    structural `ThesisVersion` head for its own company/security, via
    `ThesisWatchPromotionIntegration.evaluate_promoted_candidate`. `None`
    (the default) means Thesis Watch is not wired in at all -- every
    existing caller/test that constructs this class without the parameter
    is unaffected.
    """

    def __init__(
        self,
        *,
        observations: MetricObservationRepository,
        definitions: MetricDefinitionRepository,
        documents: SourceDocumentRepository,
        data_health: DataHealthRunRepository,
        candidates: ChangeCandidateRepository,
        rejections: RejectionMemoryRepository,
        methodology_version: str,
        run_id: str,
        comparison_semantics: ComparisonSemanticsLookup,
        materiality_rule: Optional[MaterialityRuleFn] = None,
        max_baseline_periods: int = 8,
        thesis_watch: Optional[ThesisWatchPromotionIntegration] = None,
        period_identities: Optional[ReportedPeriodIdentityRepository] = None,
    ) -> None:
        self._observations = observations
        self._definitions = definitions
        self._documents = documents
        self._data_health = data_health
        self._candidates = candidates
        self._rejections = rejections
        self._methodology_version = methodology_version
        self._run_id = run_id
        if not callable(comparison_semantics):
            raise ValueError("comparison_semantics must be a ComparisonSemanticsLookup (e.g. definition_governed_only)")
        self._comparison_semantics = comparison_semantics
        self._materiality_rule = materiality_rule
        self._max_baseline_periods = max_baseline_periods
        self._thesis_watch = thesis_watch
        self._period_identities = period_identities
        self._candidate_seq = 0

    def evaluate(
        self,
        *,
        company_id: str,
        security_id: str,
        metric_id: str,
        change_family: ChangeFamily,
        as_of: dt.datetime,
        detected_at: Optional[dt.datetime] = None,
        current_effective_at: Optional[dt.datetime] = None,
    ) -> ChangeCandidate:
        require_timezone_aware("as_of", as_of)
        detected_at = detected_at if detected_at is not None else as_of
        require_timezone_aware("detected_at", detected_at)

        novelty = self._compute_novelty(company_id, metric_id, change_family, as_of)

        # --- Data-health gate --------------------------------------------
        # AmbiguousRevisionError from any repository call below is
        # deliberately never caught here: a genuine simultaneous-revision
        # ambiguity must propagate to the caller, not be silently absorbed
        # into a blocked candidate (per the Phase 1 tie-breaking rule this
        # phase must preserve).
        health_run = self._data_health.latest_as_of(as_of)
        data_health_status = health_run.status if health_run is not None else None
        if data_health_status is DataHealthStatus.INVALID:
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=None,
                prior_state=None,
                historical_baselines=(),
                excluded_prior_periods=(),
                comparability_status=ComparabilityStatus.DATA_UNHEALTHY,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=(),
                secondary_source_ids=(),
                evidence_quality=EvidenceQuality.UNKNOWN,
                materiality_status=MaterialityStatus.DATA_UNHEALTHY,
                data_health_status=data_health_status,
                change_summary=(
                    f"blocked: latest data-health run is INVALID as of {as_of.isoformat()} "
                    "(docs/ENGINE_SPEC.md §15)"
                ),
            )

        # --- Gather FACT-only history --------------------------------------
        # Only FACT observations are used as change-discovery signals
        # (a documented Phase 2 simplification, not a resolved methodology
        # position — see the completion report): a DERIVED value's own
        # formula/inputs could themselves be revised independently of the
        # underlying facts, and mixing derived and source-reported values
        # into one baseline would hide that distinction rather than
        # preserving it (CLAUDE.md: "Separate raw facts / derived metrics").
        facts = tuple(
            o
            for o in self._observations.research_as_of(metric_id, company_id, as_of)
            if o.category is MetricValueCategory.FACT
        )
        if not facts:
            return self._insufficient_evidence(
                company_id, security_id, metric_id, change_family, as_of, detected_at,
                novelty, data_health_status,
                reason="no FACT observations are visible for this metric/company as of the query time",
            )

        periods: dict[dt.datetime, list[MetricObservation]] = {}
        for fact in facts:
            periods.setdefault(fact.effective_at, []).append(fact)

        chosen_current_at = current_effective_at if current_effective_at is not None else max(periods.keys())
        if chosen_current_at not in periods:
            return self._insufficient_evidence(
                company_id, security_id, metric_id, change_family, as_of, detected_at,
                novelty, data_health_status,
                reason=f"no observation exists for the requested current_effective_at {chosen_current_at!r}",
            )

        current_group = periods[chosen_current_at]
        if _values_conflict(current_group):
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=None,
                prior_state=None,
                historical_baselines=(),
                excluded_prior_periods=(),
                comparability_status=ComparabilityStatus.CONFLICTING_EVIDENCE,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=_source_ids(current_group),
                secondary_source_ids=(),
                evidence_quality=weakest_evidence_quality(
                    [self._evidence_quality_for(o) for o in current_group]
                ),
                materiality_status=MaterialityStatus.CONFLICTING_EVIDENCE,
                data_health_status=data_health_status,
                change_summary=(
                    f"blocked: {len(current_group)} independent FACT claims disagree for "
                    f"{metric_id}/{company_id} at effective_at {chosen_current_at.isoformat()}"
                ),
            )

        # Annual-period RFC stage 1 (D4): a governed current period must carry
        # verified period identity, consistent across its members, before any
        # comparison. Value conflicts above keep their precedence.
        current_identity, current_identity_block = self._period_identity_block(current_group, as_of)
        if current_identity_block is not None:
            reason, affected_ids = current_identity_block
            comparability_status = _PERIOD_IDENTITY_BLOCK_STATUS[reason]
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=None,
                prior_state=None,
                historical_baselines=(),
                excluded_prior_periods=(),
                comparability_status=comparability_status,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=_source_ids(current_group),
                secondary_source_ids=(),
                evidence_quality=weakest_evidence_quality(
                    [self._evidence_quality_for(o) for o in current_group]
                ),
                materiality_status=MaterialityStatus(comparability_status.value),
                data_health_status=data_health_status,
                change_summary=(
                    f"blocked: the current period's governed observations cannot be compared ({reason}; "
                    f"observations {list(affected_ids)}): period identity is resolved by this engine from verified "
                    "records only (annual-period RFC D4)"
                ),
            )

        # All members of current_group agree on reported_value (no value
        # conflict, checked above). But agreeing on a VALUE is not the same
        # as agreeing on the DEFINITION that value was reported under — if
        # the group's own members straddle a metric-definition/unit change,
        # there is no single "the current period's definition" to use, and
        # picking one via observation_id (or any other ordering) would be
        # exactly the arbitrary substitution this phase must refuse to make.
        current_definition, current_definition_consistent = _group_definition(
            self._definitions, metric_id, current_group
        )
        if not current_definition_consistent:
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=None,
                prior_state=None,
                historical_baselines=(),
                excluded_prior_periods=(),
                comparability_status=ComparabilityStatus.NOT_COMPARABLE,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=_source_ids(current_group),
                secondary_source_ids=(),
                evidence_quality=weakest_evidence_quality(
                    [self._evidence_quality_for(o) for o in current_group]
                ),
                materiality_status=MaterialityStatus.NOT_COMPARABLE,
                data_health_status=data_health_status,
                change_summary=(
                    "blocked: the current period's own corroborating FACT claims do not agree on "
                    "which metric definition applies to them (a methodology decision, not something "
                    "this phase resolves by observation identity)"
                ),
            )

        # Audit M3: the same consistency requirement for an observation's own
        # typed comparison semantics (unit/comparison basis) -- a current period
        # whose corroborating members disagree on them has no single meaning to
        # compare against anything.
        current_semantics, current_semantics_consistent = _group_comparison_semantics(
            self._lookup_semantics, current_group
        )
        if not current_semantics_consistent:
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=None,
                prior_state=None,
                historical_baselines=(),
                excluded_prior_periods=(),
                comparability_status=ComparabilityStatus.NOT_COMPARABLE,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=_source_ids(current_group),
                secondary_source_ids=(),
                evidence_quality=weakest_evidence_quality(
                    [self._evidence_quality_for(o) for o in current_group]
                ),
                materiality_status=MaterialityStatus.NOT_COMPARABLE,
                data_health_status=data_health_status,
                change_summary=(
                    "blocked: the current period's own corroborating FACT claims do not agree on their "
                    "comparison semantics (unit / comparison basis)"
                ),
            )

        # A single canonical representative is still needed for the schema
        # (`current_state` holds exactly one MetricObservation) — chosen
        # deterministically, never by insertion order. Since the group is
        # confirmed to agree on both value and definition, any member would
        # do; `_sorted_by_observation_id` just makes the pick reproducible.
        current_representative = _sorted_by_observation_id(current_group)[0]

        # --- Build comparable baseline -------------------------------------
        # Future information exclusion is inherited, not reimplemented: the
        # `facts` tuple above already came from research_as_of(as_of), so no
        # observation whose publicly_available_at is after `as_of` can ever
        # appear here.
        #
        # The scan proceeds from the nearest prior period outward, and STOPS
        # at the first period it cannot use — for ANY reason (value
        # conflict, an internal definition inconsistency, or a definition
        # mismatch against the current period). It never skips past an
        # unusable period to reach an older one: doing so would silently
        # substitute a more distant baseline for the one that should have
        # been the comparison, which is itself an undefined methodology
        # choice (independent review, round 3). Whatever periods were never
        # reached because of an earlier stop are — by construction — not
        # "excluded", merely never considered; only the period that
        # actually stopped the scan needs to be named.
        prior_period_keys = sorted((k for k in periods if k < chosen_current_at), reverse=True)
        baseline_representatives: list[MetricObservation] = []
        included_baseline_keys: list[dt.datetime] = []
        excluded_prior_periods: list[ExcludedPriorPeriod] = []
        for key in prior_period_keys:
            if len(baseline_representatives) >= self._max_baseline_periods:
                break
            group = periods[key]
            if _values_conflict(group):
                excluded_prior_periods.append(
                    ExcludedPriorPeriod(
                        effective_at=key, observation_ids=_observation_ids(group), reason="CONFLICTING_EVIDENCE"
                    )
                )
                break
            # Annual-period RFC stage 1 (D4/D5): the prior period's own identity,
            # then the comparison with the current period's identity.
            candidate_identity, candidate_identity_block = self._period_identity_block(group, as_of)
            identity_reason = candidate_identity_block[0] if candidate_identity_block is not None else None
            if identity_reason is None and candidate_identity.status is not current_identity.status:
                identity_reason = "PERIOD_IDENTITY_MISSING"  # one side governed and verified, the other not
            elif identity_reason is None and candidate_identity.status is GroupPeriodIdentityStatus.CONSISTENT:
                comparability, comparison_reason = compare_reported_periods(
                    current_identity.identity, candidate_identity.identity,
                )
                if comparability is not PeriodComparability.COMPARABLE:
                    identity_reason = comparison_reason
            if identity_reason is not None:
                excluded_prior_periods.append(
                    ExcludedPriorPeriod(effective_at=key, observation_ids=_observation_ids(group), reason=identity_reason)
                )
                break
            candidate_definition, candidate_consistent = _group_definition(self._definitions, metric_id, group)
            if not candidate_consistent:
                excluded_prior_periods.append(
                    ExcludedPriorPeriod(
                        effective_at=key,
                        observation_ids=_observation_ids(group),
                        reason="INCONSISTENT_DEFINITION_WITHIN_PERIOD",
                    )
                )
                break
            compatibility = _definition_compatibility(current_definition, candidate_definition)
            if compatibility != "MATCH":
                reason = "DEFINITION_MISMATCH" if compatibility == "MISMATCH" else "DEFINITION_UNKNOWN"
                excluded_prior_periods.append(
                    ExcludedPriorPeriod(effective_at=key, observation_ids=_observation_ids(group), reason=reason)
                )
                break
            # Audit M3: matching MetricDefinitions are not enough when either
            # period's observations carry their own typed unit/comparison basis
            # (a document-derived fact) -- compatibility must be established on
            # those too, or no comparison is made (§19 "No fake comparison").
            candidate_semantics, candidate_semantics_consistent = _group_comparison_semantics(
                self._lookup_semantics, group
            )
            if not candidate_semantics_consistent:
                excluded_prior_periods.append(
                    ExcludedPriorPeriod(
                        effective_at=key,
                        observation_ids=_observation_ids(group),
                        reason="INCONSISTENT_COMPARISON_SEMANTICS_WITHIN_PERIOD",
                    )
                )
                break
            semantics_compatibility = comparison_semantics_compatibility(current_semantics, candidate_semantics)
            if semantics_compatibility != "MATCH":
                reason = (
                    "COMPARISON_SEMANTICS_MISMATCH" if semantics_compatibility == "MISMATCH"
                    else "COMPARISON_SEMANTICS_UNKNOWN"
                )
                excluded_prior_periods.append(
                    ExcludedPriorPeriod(effective_at=key, observation_ids=_observation_ids(group), reason=reason)
                )
                break
            baseline_representatives.append(_sorted_by_observation_id(group)[0])
            included_baseline_keys.append(key)

        # All corroborating observations for every INCLUDED baseline
        # period, flattened in a deterministic order (most-recent period
        # first, per included_baseline_keys' descending order; within a
        # period, by observation_id) — no supporting observation or source
        # is dropped merely because a period-representative had to be
        # chosen for magnitude/persistence arithmetic.
        historical_baseline_observations = tuple(
            observation
            for key in included_baseline_keys
            for observation in _sorted_by_observation_id(periods[key])
        )
        excluded_prior_periods_tuple = tuple(excluded_prior_periods)

        if not baseline_representatives:
            if excluded_prior_periods:
                blocking = excluded_prior_periods[-1]
                comparability_status = {
                    "CONFLICTING_EVIDENCE": ComparabilityStatus.CONFLICTING_EVIDENCE,
                    "INCONSISTENT_DEFINITION_WITHIN_PERIOD": ComparabilityStatus.UNKNOWN,
                    "DEFINITION_UNKNOWN": ComparabilityStatus.UNKNOWN,
                    "DEFINITION_MISMATCH": ComparabilityStatus.NOT_COMPARABLE,
                    "INCONSISTENT_COMPARISON_SEMANTICS_WITHIN_PERIOD": ComparabilityStatus.UNKNOWN,
                    "COMPARISON_SEMANTICS_UNKNOWN": ComparabilityStatus.UNKNOWN,
                    "COMPARISON_SEMANTICS_MISMATCH": ComparabilityStatus.NOT_COMPARABLE,
                    **_PERIOD_IDENTITY_BLOCK_STATUS,
                }[blocking.reason]
                reason = (
                    f"the nearest prior period ({blocking.effective_at.isoformat()}) could not be used "
                    f"as a baseline ({blocking.reason}); proceeding to an older period instead would be "
                    "an undefined methodology substitution, so no comparison is made"
                )
            elif current_definition is None:
                comparability_status = ComparabilityStatus.UNKNOWN
                reason = "no metric definition is registered for this metric_id; comparability cannot be determined"
            else:
                comparability_status = ComparabilityStatus.INSUFFICIENT_EVIDENCE
                reason = "no prior-period observation exists to compare against"
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=current_representative,
                prior_state=None,
                historical_baselines=(),
                excluded_prior_periods=excluded_prior_periods_tuple,
                comparability_status=comparability_status,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=_source_ids(current_group),
                secondary_source_ids=(),
                evidence_quality=weakest_evidence_quality(
                    [self._evidence_quality_for(o) for o in current_group]
                ),
                materiality_status=MaterialityStatus(comparability_status.value),
                data_health_status=data_health_status,
                change_summary=f"blocked: {reason}",
            )

        prior_representative = baseline_representatives[0]
        current_value = current_representative.reported_value
        prior_value = prior_representative.reported_value
        secondary_source_ids = _source_ids(list(historical_baseline_observations))

        if not (_is_numeric(current_value) and _is_numeric(prior_value)):
            return self._build_and_store(
                company_id=company_id,
                security_id=security_id,
                metric_id=metric_id,
                change_family=change_family,
                as_of=as_of,
                detected_at=detected_at,
                current_state=current_representative,
                prior_state=prior_representative,
                historical_baselines=historical_baseline_observations,
                excluded_prior_periods=excluded_prior_periods_tuple,
                comparability_status=ComparabilityStatus.NOT_COMPARABLE,
                magnitude=None,
                direction=None,
                persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
                novelty=novelty,
                primary_source_ids=_source_ids(current_group),
                secondary_source_ids=secondary_source_ids,
                evidence_quality=weakest_evidence_quality(
                    [self._evidence_quality_for(o) for o in current_group]
                    + [self._evidence_quality_for(o) for o in historical_baseline_observations]
                ),
                materiality_status=MaterialityStatus.NOT_COMPARABLE,
                data_health_status=data_health_status,
                change_summary=(
                    "blocked: reported values are not numeric; Phase 2 magnitude/direction "
                    "computation is defined only for numeric metric signals"
                ),
            )

        direction = _direction(current_value, prior_value)
        magnitude = None
        if prior_value != 0:
            magnitude = (current_value - prior_value) / abs(prior_value) * 100.0

        persistence_hypothesis = self._persistence_hypothesis(current_value, baseline_representatives)

        evidence_quality = weakest_evidence_quality(
            [self._evidence_quality_for(o) for o in current_group]
            + [self._evidence_quality_for(o) for o in historical_baseline_observations]
        )

        if self._materiality_rule is not None:
            materiality_status = self._materiality_rule(
                MaterialityInputs(
                    magnitude=magnitude,
                    direction=direction,
                    persistence_hypothesis=persistence_hypothesis,
                    novelty=novelty,
                    evidence_quality=evidence_quality,
                )
            )
            if not isinstance(materiality_status, MaterialityStatus):
                raise MaterialityRuleContractError(
                    "materiality_rule must return a MaterialityStatus member; got "
                    f"{materiality_status!r} ({type(materiality_status).__name__}). Refusing to "
                    "store any candidate or rejection record for this evaluation."
                )
        else:
            materiality_status = MaterialityStatus.NEEDS_RESEARCH

        change_summary = (
            f"{metric_id} {direction.value} for {company_id}: {current_value!r} "
            f"(vs. prior {prior_value!r} at {prior_representative.effective_at.isoformat()})"
        )

        return self._build_and_store(
            company_id=company_id,
            security_id=security_id,
            metric_id=metric_id,
            change_family=change_family,
            as_of=as_of,
            detected_at=detected_at,
            current_state=current_representative,
            prior_state=prior_representative,
            historical_baselines=historical_baseline_observations,
            excluded_prior_periods=excluded_prior_periods_tuple,
            comparability_status=ComparabilityStatus.COMPARABLE,
            magnitude=magnitude,
            direction=direction,
            persistence_hypothesis=persistence_hypothesis,
            novelty=novelty,
            primary_source_ids=_source_ids(current_group),
            secondary_source_ids=secondary_source_ids,
            evidence_quality=evidence_quality,
            materiality_status=materiality_status,
            data_health_status=data_health_status,
            change_summary=change_summary,
        )

    def _insufficient_evidence(
        self, company_id, security_id, metric_id, change_family, as_of, detected_at,
        novelty, data_health_status, *, reason: str,
    ) -> ChangeCandidate:
        return self._build_and_store(
            company_id=company_id,
            security_id=security_id,
            metric_id=metric_id,
            change_family=change_family,
            as_of=as_of,
            detected_at=detected_at,
            current_state=None,
            prior_state=None,
            historical_baselines=(),
            excluded_prior_periods=(),
            comparability_status=ComparabilityStatus.INSUFFICIENT_EVIDENCE,
            magnitude=None,
            direction=None,
            persistence_hypothesis=PersistenceHypothesis.UNKNOWN,
            novelty=novelty,
            primary_source_ids=(),
            secondary_source_ids=(),
            evidence_quality=EvidenceQuality.UNKNOWN,
            materiality_status=MaterialityStatus.INSUFFICIENT_EVIDENCE,
            data_health_status=data_health_status,
            change_summary=f"blocked: {reason}",
        )

    def _compute_novelty(
        self, company_id: str, metric_id: str, change_family: ChangeFamily, as_of: dt.datetime
    ) -> NoveltyStatus:
        # Point-in-time-aware (independent review, round 3): only
        # evaluations/rejections whose OWN evaluation_as_of is strictly
        # earlier than this evaluation's `as_of` count as "prior". A
        # candidate produced from a LATER research perspective — even if it
        # happens to be computed first, e.g. a January 2026 run executed
        # before a July 2025 run — must never make the July 2025 evaluation
        # look RECURRING.
        #
        # Settled outcomes only (independent review, round 4): a PENDING
        # candidate means assessment was blocked or inconclusive — nothing
        # was actually determined about this company/metric/family, so it
        # must not count as "we've already looked at this" for a later
        # evaluation. Only PROMOTED and REJECTED (materiality was actually
        # assessed, one way or the other) make a later evaluation
        # RECURRING. This lets an inconclusive result be revisited freely,
        # without accumulating a false history of "prior looks" purely from
        # runs that never reached a conclusion.
        prior_candidates = self._candidates.for_company_as_of(company_id, as_of)
        if any(
            c.metric_id == metric_id
            and c.change_family is change_family
            and c.status is not CandidateStatus.PENDING
            for c in prior_candidates
        ):
            return NoveltyStatus.RECURRING
        if self._rejections.has_prior_rejection(company_id, metric_id, as_of, change_family):
            return NoveltyStatus.RECURRING
        return NoveltyStatus.NOVEL

    def _period_identity_block(
        self, group: list[MetricObservation], as_of: dt.datetime,
    ) -> tuple[GroupPeriodIdentity, Optional[tuple[str, tuple[str, ...]]]]:
        """The group's engine-resolved period identity (RESEARCH_AS_OF at
        `as_of`), and `(reason, affected observation ids)` when the group
        cannot be used: missing, mixed or inconsistent identity, or a governed
        TTM. The caller's lookup is not consulted here."""
        assessment = assess_group_period_identity(
            group, documents=self._documents, period_identities=self._period_identities, as_of=as_of,
            mode=AsOfMode.RESEARCH,
        )
        if assessment.status not in (GroupPeriodIdentityStatus.NOT_GOVERNED, GroupPeriodIdentityStatus.CONSISTENT):
            return assessment, (assessment.status.value, assessment.affected_observation_ids)
        return assessment, None

    def _lookup_semantics(self, observation: MetricObservation) -> Optional[ObservationComparisonSemantics]:
        """The caller's comparison-semantics lookup, for NON-governed observations only. A governed observation is
        definition-governed and compared through its engine-resolved period identity alone; the lookup is never
        invoked for it (owner clarification of D4, 2026-10-11)."""
        if requires_period_identity(observation, self._documents):
            return None
        return self._comparison_semantics(observation)

    def _evidence_quality_for(self, observation: MetricObservation) -> EvidenceQuality:
        if observation.source_id is None:
            return EvidenceQuality.UNKNOWN
        document = self._documents.get_version(observation.source_id)
        if document is None:
            return EvidenceQuality.UNKNOWN
        return evidence_quality_for_source_type(document.source_type)

    def _persistence_hypothesis(
        self, current_value: float, baseline_representatives: list[MetricObservation]
    ) -> PersistenceHypothesis:
        if len(baseline_representatives) < 2:
            return PersistenceHypothesis.UNKNOWN
        older_value = baseline_representatives[1].reported_value
        if not (_is_numeric(older_value)):
            return PersistenceHypothesis.UNKNOWN
        recent_transition = _direction(current_value, baseline_representatives[0].reported_value)
        prior_transition = _direction(baseline_representatives[0].reported_value, older_value)
        if recent_transition is Direction.UNCHANGED or prior_transition is Direction.UNCHANGED:
            return PersistenceHypothesis.UNKNOWN
        if recent_transition is prior_transition:
            return PersistenceHypothesis.CONTINUING_TREND
        return PersistenceHypothesis.REVERSAL

    def _build_and_store(
        self,
        *,
        company_id: str,
        security_id: str,
        metric_id: str,
        change_family: ChangeFamily,
        as_of: dt.datetime,
        detected_at: dt.datetime,
        current_state: Optional[MetricObservation],
        prior_state: Optional[MetricObservation],
        historical_baselines: tuple[MetricObservation, ...],
        excluded_prior_periods: tuple[ExcludedPriorPeriod, ...],
        comparability_status: ComparabilityStatus,
        magnitude: Optional[float],
        direction: Optional[Direction],
        persistence_hypothesis: PersistenceHypothesis,
        novelty: NoveltyStatus,
        primary_source_ids: tuple[str, ...],
        secondary_source_ids: tuple[str, ...],
        evidence_quality: EvidenceQuality,
        materiality_status: MaterialityStatus,
        data_health_status: Optional[DataHealthStatus],
        change_summary: str,
    ) -> ChangeCandidate:
        # Only MATERIAL (promoted) and NOT_MATERIAL (a genuine negative
        # determination — materiality was actually assessed) are
        # definitive. Every other materiality_status means assessment was
        # blocked or inconclusive, and must land as PENDING, never
        # REJECTED (see the module docstring and CandidateStatus).
        if materiality_status is MaterialityStatus.MATERIAL:
            status = CandidateStatus.PROMOTED
        elif materiality_status is MaterialityStatus.NOT_MATERIAL:
            status = CandidateStatus.REJECTED
        else:
            status = CandidateStatus.PENDING

        rejection_reason = None
        if status is CandidateStatus.REJECTED:
            rejection_reason = f"materiality_status={materiality_status.value}"

        self._candidate_seq += 1
        candidate_id = f"{self._run_id}-{self._candidate_seq}"
        event_time = current_state.effective_at if current_state is not None else as_of
        publicly_available_at = (
            current_state.publicly_available_at if current_state is not None else as_of
        )

        candidate = ChangeCandidate(
            candidate_id=candidate_id,
            run_id=self._run_id,
            methodology_version=self._methodology_version,
            company_id=company_id,
            security_id=security_id,
            metric_id=metric_id,
            change_family=change_family,
            change_summary=change_summary,
            detected_at=detected_at,
            event_time=event_time,
            publicly_available_at=publicly_available_at,
            evaluation_as_of=as_of,
            current_state=current_state,
            prior_state=prior_state,
            historical_baselines=historical_baselines,
            comparability_status=comparability_status,
            magnitude=magnitude,
            direction=direction,
            persistence_hypothesis=persistence_hypothesis,
            novelty=novelty,
            primary_source_ids=primary_source_ids,
            secondary_source_ids=secondary_source_ids,
            evidence_quality=evidence_quality,
            materiality_status=materiality_status,
            data_health_status=data_health_status,
            status=status,
            rejection_reason=rejection_reason,
            excluded_prior_periods=excluded_prior_periods,
        )
        self._candidates.add(candidate)
        if status is CandidateStatus.PROMOTED and self._thesis_watch is not None:
            # Narrowest correct boundary: this engine's own materiality
            # determination (status is PROMOTED) is already final -- Thesis
            # Watch's own evaluator never repeats or second-guesses it
            # (docs/THESIS_VERSION_SELECTION_DESIGN.md). `as_of`/`detected_at`
            # are this evaluation's own deterministic, caller-supplied
            # inputs -- no `datetime.now()` is read here or anywhere this
            # call leads.
            self._thesis_watch.evaluate_promoted_candidate(
                candidate, change_candidates=self._candidates, as_of=as_of,
                mode=AsOfMode.OPERATIONAL_REPLAY, recorded_at=detected_at,
            )
        if status is CandidateStatus.REJECTED:
            self._rejections.add(
                RejectionRecord(
                    rejection_id=f"{candidate_id}-rejection",
                    company_id=company_id,
                    candidate_id=candidate_id,
                    metric_id=metric_id,
                    change_family=change_family,
                    reason=rejection_reason,
                    evidence_summary=change_summary,
                    recorded_at=detected_at,
                    evaluation_as_of=as_of,
                    what_would_reopen_it=(
                        "new evidence resolving the blocking condition named in reason/"
                        "comparability_status/materiality_status becomes available"
                    ),
                )
            )
        return candidate
