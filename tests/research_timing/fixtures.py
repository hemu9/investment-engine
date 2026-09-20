"""Synthetic fixtures for Phase 7 (research timing, value-of-delay,
rejected-idea audit sampling) tests.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional, Sequence

from investment_engine.research_timing import (
    DelayStatus,
    EvidenceAvailabilityPrecision,
    InMemoryRejectedIdeaAuditDrawRepository,
    InMemoryRejectedIdeaAuditSampleRepository,
    InMemoryResearchTimingRecordRepository,
    InMemoryValueOfDelayAssessmentRepository,
    RejectedIdeaAuditDraw,
    RejectedIdeaAuditSample,
    ResearchTimingRecord,
    SamplingMethod,
    ValueOfDelayAssessment,
    canonical_population_hash,
    derive_delay_status,
    simple_random_hash_v1,
)

__all__ = [
    "utc", "new_research_timing_bundle", "make_timing_record", "make_delay_assessment",
    "make_audit_sample", "make_audit_draw",
]


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def new_research_timing_bundle():
    timing_records = InMemoryResearchTimingRecordRepository()
    delay_assessments = InMemoryValueOfDelayAssessmentRepository(research_timing_records=timing_records)
    audit_samples = InMemoryRejectedIdeaAuditSampleRepository()
    audit_draws = InMemoryRejectedIdeaAuditDrawRepository(audit_samples=audit_samples)
    return {
        "timing_records": timing_records, "delay_assessments": delay_assessments,
        "audit_samples": audit_samples, "audit_draws": audit_draws,
    }


def make_timing_record(bundle, research_timing_id: str, **overrides) -> ResearchTimingRecord:
    defaults = dict(
        research_timing_id=research_timing_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1",
        subject_kind="ResearchSynthesis", subject_id=f"{research_timing_id}-SUBJECT",
        research_opened_at=utc(2025, 1, 1),
        controlling_evidence_ids=(f"{research_timing_id}-EVIDENCE-1",),
        evidence_availability_earliest=utc(2025, 1, 2), evidence_availability_latest=utc(2025, 1, 2),
        evidence_availability_precision=EvidenceAvailabilityPrecision.EXACT, evidence_available_at=utc(2025, 1, 2),
        analysis_completed_at=utc(2025, 1, 3), usable_at=utc(2025, 1, 4),
        as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
    )
    defaults.update(overrides)
    record = ResearchTimingRecord(**defaults)
    bundle["timing_records"].add(record)
    return record


def make_delay_assessment(
    bundle, value_of_delay_id: str, *, research_timing_id: str,
    deadline_at: Optional[dt.datetime] = None, catalyst_window_start: Optional[dt.datetime] = None,
    catalyst_window_end: Optional[dt.datetime] = None, as_of_time: Optional[dt.datetime] = None,
    delay_status: Optional[DelayStatus] = None, **overrides,
) -> ValueOfDelayAssessment:
    as_of_time = as_of_time or utc(2025, 1, 5)
    if delay_status is None:
        delay_status = derive_delay_status(deadline_at=deadline_at, catalyst_window_end=catalyst_window_end, as_of_time=as_of_time)
    defaults = dict(
        value_of_delay_id=value_of_delay_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1", research_timing_id=research_timing_id,
        deadline_at=deadline_at, catalyst_window_start=catalyst_window_start, catalyst_window_end=catalyst_window_end,
        delay_status=delay_status, rationale="Preserved timing facts for the delay question.",
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    defaults.update(overrides)
    assessment = ValueOfDelayAssessment(**defaults)
    bundle["delay_assessments"].add(assessment)
    return assessment


def make_audit_sample(bundle, audit_sample_id: str, **overrides) -> RejectedIdeaAuditSample:
    defaults = dict(
        audit_sample_id=audit_sample_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        population_definition="Every candidate with human_decision in {AVOID, NO_ACTION}.",
        population_window_start=utc(2024, 1, 1), population_window_end=utc(2024, 12, 31),
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1, sample_size_target=3, random_seed="fixture-seed-1",
        preregistered_at=utc(2025, 1, 1),
    )
    defaults.update(overrides)
    sample = RejectedIdeaAuditSample(**defaults)
    bundle["audit_samples"].add(sample)
    return sample


def make_audit_draw(
    bundle, audit_draw_id: str, *, audit_sample_id: str, eligible_population_candidate_ids: Sequence[str], **overrides,
) -> RejectedIdeaAuditDraw:
    sample = bundle["audit_samples"].get(audit_sample_id)
    canonical_ids = tuple(sorted(eligible_population_candidate_ids))
    sampled = simple_random_hash_v1(
        eligible_population_candidate_ids=canonical_ids, random_seed=sample.random_seed,
        sample_size_target=sample.sample_size_target,
    )
    defaults = dict(
        audit_draw_id=audit_draw_id, audit_sample_id=audit_sample_id,
        eligible_population_candidate_ids=canonical_ids, eligible_population_hash=canonical_population_hash(canonical_ids),
        population_size_at_draw=len(canonical_ids), sampled_rejected_candidate_ids=sampled,
        drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
        ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
    )
    defaults.update(overrides)
    draw = RejectedIdeaAuditDraw(**defaults)
    bundle["audit_draws"].add(draw)
    return draw
