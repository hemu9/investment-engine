"""`compute_evaluation_metrics()`: pure, deterministic aggregation over a
corpus's own `CapabilityJudgment`/`CaseFailureRecord`/run results.

Named counts with explicit denominators -- mirrors
`open_world_discovery.evaluation.FunnelMetrics`'s own "never a single
score" discipline exactly. `NOT_EVALUABLE` judgments are counted
separately, never silently folded into TRUE or FALSE (module docstring
of `historical_case.py`: "do not force a failure category when evidence
is ambiguous" applies equally to capability judgments)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from investment_engine.evaluation.historical_case import (
    CapabilityJudgment,
    CaseEvidenceProvenance,
    CaseFailureRecord,
    EvaluationCapability,
    EvaluationFailureCategory,
    EvaluationPartition,
    HistoricalCaseRunResult,
    JudgmentValue,
)

__all__ = ["EvaluationMetrics", "compute_evaluation_metrics"]


@dataclass(frozen=True)
class EvaluationMetrics:
    """`partition` is the single `EvaluationPartition` every supplied
    `run_results` entry shares -- `compute_evaluation_metrics()` now
    enforces this as a hard invariant (mixing partitions in one call is
    rejected), so the result reports the fact it already validated
    rather than discarding it. `None` only when `run_results` is empty
    (no cases means no partition to report -- honest, not fabricated;
    never a default value invented to fill the field)."""

    partition: Optional[EvaluationPartition]
    evidence_provenance: Optional[CaseEvidenceProvenance]
    """The single `CaseEvidenceProvenance` every supplied case shares --
    enforced exactly like `partition` (independent audit H3: counts from
    cases built on synthetic/fixture-authored inputs were previously summed
    together with any genuine-evidence cases into one undifferentiated
    figure). `None` only when `run_results` is empty."""
    total_cases: int

    detection_true: int
    detection_false: int
    detection_not_evaluable: int

    interpretation_true: int
    interpretation_false: int
    interpretation_not_evaluable: int

    attention_true: int
    attention_false: int
    attention_not_evaluable: int

    false_positive_count: int
    human_judgment_required_count: int
    failure_category_counts: dict

    baseline_items_total: int
    engine_items_total: int

    materiality_rule_by_case: tuple
    """`((case_id, Optional[MaterialityRuleDescriptor]), ...)`, sorted by
    case_id: the caller-supplied materiality rule each counted case's run
    executed (audit M3) -- `None` = no rule (Change Discovery's own
    default, nothing MATERIAL). Reported per case, never collapsed: a
    corpus whose cases ran under a test convention never reads as if it
    ran under the production default."""

    superseded_judgment_ids: tuple = ()
    """Judgments a later `LABEL_REVISED` judgment superseded (§49, audit M4)
    -- never counted above, never deleted, and listed here so a revision
    is visible on the aggregate itself rather than silently absorbed."""
    superseded_failure_record_ids: tuple = ()
    """Failure records a later revision superseded -- same discipline."""

    @property
    def detection_coverage(self) -> str:
        """A fraction expressed as `"n/d"`, never a bare float -- the
        denominator is load-bearing information (how many cases even had
        a labelable detection judgment), never hidden behind a ratio."""
        denominator = self.detection_true + self.detection_false
        return f"{self.detection_true}/{denominator}" if denominator else "0/0"

    @property
    def interpretation_accuracy(self) -> str:
        denominator = self.interpretation_true + self.interpretation_false
        return f"{self.interpretation_true}/{denominator}" if denominator else "0/0"


def compute_evaluation_metrics(
    run_results: Sequence[HistoricalCaseRunResult],
    *,
    judgments: Sequence[CapabilityJudgment],
    failures: Sequence[CaseFailureRecord],
) -> EvaluationMetrics:
    """Correctness fix (independent review, found real): this function
    previously never cross-checked `judgments`/`failures` against
    `run_results` at all -- `_count()`/`failure_category_counts` counted
    whatever was in `judgments`/`failures` independent of whether those
    records were about a case that was actually run, and `run_results`
    was used only for `total_cases`/`baseline_items_total`/
    `engine_items_total`. Now:

    1. Every case_id in `run_results` is collected (via
       `HistoricalCaseRunResult.case.case_id`) -- `run_results` itself
       must contain no duplicate `case_id` (below): a duplicate would
       silently double-count that case in `total_cases`/
       `baseline_items_total`/`engine_items_total` (all computed by
       iterating the raw list) while collapsing to one entry for
       judgment/failure validation -- exactly the "ambiguous counting"
       a duplicate case_id would cause, caught before any counting
       happens, not after.
    2. Every `run_results` entry's `case.partition` must be identical --
       computing metrics across a mix of partitions would silently
       conflate methodologically distinct evaluation sets (e.g.
       `DEVELOPMENT` and a future `HIDDEN_TEST` run). Likewise every
       entry's `case.evidence_provenance` (audit H3): genuine-historical
       and synthetic/fixture-derived cases are never summed together.
    3. Every judgment/failure's own `case_id` must be a member of that
       set -- a judgment or failure record about a case that was not
       actually run in this call is rejected, not silently counted.
    4. (audit M4) Revisions are append-only (§49 `LABEL_REVISED`): only the
       effective, unsuperseded judgment/failure record is counted; each
       superseded one is listed in `superseded_*_ids`, and at most one
       effective judgment may exist per (case, capability) -- a correction
       must supersede, never be counted next to, the label it corrects.
    5. (audit M3) Each case's materiality rule is reported in
       `materiality_rule_by_case`; one `rule_id` stated with two different
       semantics across `run_results` is rejected (an id names one rule)."""
    case_ids = {r.case.case_id for r in run_results}
    if len(case_ids) != len(run_results):
        seen: set = set()
        duplicates = sorted({r.case.case_id for r in run_results if r.case.case_id in seen or seen.add(r.case.case_id)})
        raise ValueError(
            f"compute_evaluation_metrics() received run_results with duplicate case_id(s) {duplicates} -- "
            "each case must appear at most once, or total_cases/baseline_items_total/engine_items_total "
            "would silently double-count it while case_id-based judgment/failure validation collapses it "
            "to one entry."
        )

    partitions = {r.case.partition for r in run_results}
    if len(partitions) > 1:
        raise ValueError(
            "compute_evaluation_metrics() received run_results spanning more than one partition "
            f"({sorted(p.value for p in partitions)}) -- metrics must be computed within a single "
            "partition at a time; mixing partitions would silently conflate methodologically distinct "
            "evaluation sets."
        )
    partition = next(iter(partitions)) if partitions else None

    provenances = {r.case.evidence_provenance for r in run_results}
    if len(provenances) > 1:
        raise ValueError(
            "compute_evaluation_metrics() received run_results spanning more than one evidence_provenance "
            f"({sorted(p.value for p in provenances)}) -- metrics must be computed within a single provenance at a "
            "time; summing cases built on synthetic/fixture-authored inputs together with genuine-historical "
            "cases would present scaffolding-driven results as if they were equivalent real-world evidence."
        )
    evidence_provenance = next(iter(provenances)) if provenances else None

    descriptors_by_rule_id: dict = {}
    for r in run_results:
        descriptor = r.materiality_rule
        if descriptor is not None and descriptors_by_rule_id.setdefault(descriptor.rule_id, descriptor) != descriptor:
            raise ValueError(
                f"materiality rule_id {descriptor.rule_id!r} is stated with different semantics across run_results -- "
                "a rule_id names exactly one rule (the success_rule_id discipline of docs/ENGINE_SPEC.md §81.8)"
            )
    materiality_rule_by_case = tuple(sorted(((r.case.case_id, r.materiality_rule) for r in run_results), key=lambda pair: pair[0]))

    for j in judgments:
        if j.case_id not in case_ids:
            raise ValueError(
                f"CapabilityJudgment {j.judgment_id!r} references case_id {j.case_id!r}, which is not "
                "present in the supplied run_results -- a judgment must be for a case that was actually run."
            )
    for record in failures:
        if record.case_id not in case_ids:
            raise ValueError(
                f"CaseFailureRecord {record.record_id!r} references case_id {record.case_id!r}, which is not "
                "present in the supplied run_results -- a failure record must be for a case that was actually run."
            )

    effective_judgments, superseded_judgment_ids = _effective_records(
        judgments, id_of=lambda j: j.judgment_id, supersedes_of=lambda j: j.supersedes_judgment_id,
        revision_key=lambda j: (j.case_id, j.capability), kind="CapabilityJudgment",
    )
    effective_failures, superseded_failure_record_ids = _effective_records(
        failures, id_of=lambda r: r.record_id, supersedes_of=lambda r: r.supersedes_record_id,
        revision_key=lambda r: r.case_id, kind="CaseFailureRecord",
    )
    seen_case_capabilities: set = set()
    for j in effective_judgments:
        key = (j.case_id, j.capability)
        if key in seen_case_capabilities:
            raise ValueError(
                f"more than one effective CapabilityJudgment for case {j.case_id!r} / {j.capability.value} -- a "
                "correction must SUPERSEDE the earlier judgment (supersedes_judgment_id), never be counted alongside it"
            )
        seen_case_capabilities.add(key)

    def _count(capability: EvaluationCapability, value: JudgmentValue) -> int:
        return sum(1 for j in effective_judgments if j.capability is capability and j.value is value)

    failure_category_counts = {category: 0 for category in EvaluationFailureCategory}
    for record in effective_failures:
        failure_category_counts[record.category] += 1

    return EvaluationMetrics(
        partition=partition,
        evidence_provenance=evidence_provenance,
        total_cases=len(run_results),
        detection_true=_count(EvaluationCapability.DETECTION, JudgmentValue.TRUE),
        detection_false=_count(EvaluationCapability.DETECTION, JudgmentValue.FALSE),
        detection_not_evaluable=_count(EvaluationCapability.DETECTION, JudgmentValue.NOT_EVALUABLE),
        interpretation_true=_count(EvaluationCapability.INTERPRETATION, JudgmentValue.TRUE),
        interpretation_false=_count(EvaluationCapability.INTERPRETATION, JudgmentValue.FALSE),
        interpretation_not_evaluable=_count(EvaluationCapability.INTERPRETATION, JudgmentValue.NOT_EVALUABLE),
        attention_true=_count(EvaluationCapability.ATTENTION, JudgmentValue.TRUE),
        attention_false=_count(EvaluationCapability.ATTENTION, JudgmentValue.FALSE),
        attention_not_evaluable=_count(EvaluationCapability.ATTENTION, JudgmentValue.NOT_EVALUABLE),
        false_positive_count=failure_category_counts[EvaluationFailureCategory.FALSE_POSITIVE],
        human_judgment_required_count=failure_category_counts[EvaluationFailureCategory.HUMAN_JUDGMENT_REQUIRED],
        failure_category_counts=failure_category_counts,
        baseline_items_total=sum(r.baseline_item_count for r in run_results),
        engine_items_total=sum(r.engine_item_count for r in run_results),
        materiality_rule_by_case=materiality_rule_by_case,
        superseded_judgment_ids=superseded_judgment_ids,
        superseded_failure_record_ids=superseded_failure_record_ids,
    )


def _effective_records(records, *, id_of, supersedes_of, revision_key, kind):
    """`(effective, superseded_ids)` for an append-only, §49 `LABEL_REVISED`
    record set (audit M4): a record is effective unless a later record in
    the SAME supplied set names it in `supersedes_*`. Fails closed on every
    ambiguous revision history -- a duplicate id, a revision of a record
    that was not supplied, a revision for a different case (or
    capability), a revision recorded before the record it revises, two
    revisions of one record (a fork), or a revision cycle -- rather than
    guessing which label is in force."""
    by_id: dict = {}
    for record in records:
        record_id = id_of(record)
        if record_id in by_id:
            raise ValueError(f"duplicate {kind} id {record_id!r}")
        by_id[record_id] = record
    superseded_by: dict = {}
    for record in records:
        target_id = supersedes_of(record)
        if target_id is None:
            continue
        target = by_id.get(target_id)
        if target is None:
            raise ValueError(f"{kind} {id_of(record)!r} supersedes {target_id!r}, which is not in the supplied set")
        if revision_key(target) != revision_key(record):
            raise ValueError(f"{kind} {id_of(record)!r} cannot supersede {target_id!r}: a revision must be for the same case")
        if record.recorded_at < target.recorded_at:
            raise ValueError(f"{kind} {id_of(record)!r} is recorded before the {target_id!r} it claims to revise")
        if target_id in superseded_by:
            raise ValueError(f"{kind} {target_id!r} is superseded by both {superseded_by[target_id]!r} and {id_of(record)!r}")
        superseded_by[target_id] = id_of(record)
    for start_id in superseded_by:
        seen = {start_id}
        current_id = superseded_by[start_id]
        while current_id in superseded_by:
            if current_id in seen:
                raise ValueError(f"{kind} revision cycle through {current_id!r}")
            seen.add(current_id)
            current_id = superseded_by[current_id]
    effective = tuple(r for r in records if id_of(r) not in superseded_by)
    return effective, tuple(sorted(superseded_by))
