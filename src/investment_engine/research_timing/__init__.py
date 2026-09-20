"""Phase 7, first slice: research timing, value-of-delay interpretation,
and frozen rejected-idea audit sampling, per docs/ENGINE_SPEC.md §30,
§33.6, §81.4, §81.12, §81.16.

Implements only the pieces §81.12's "Implementation staging" note marks
safe to build now:

    RESEARCH_TIMING_RECORD           (timing.py)
    VALUE_OF_DELAY_ASSESSMENT        (value_of_delay.py)
    REJECTED_IDEA_AUDIT_SAMPLE       (rejected_idea_audit.py)
    REJECTED_IDEA_AUDIT_DRAW         (rejected_idea_audit.py)
    SIMPLE_RANDOM_HASH_V1 primitive  (rejected_idea_audit.py)

Deliberately self-contained: this package imports nothing from
`investment_engine.reference_class`, `investment_engine.research`, or
`investment_engine.inside_outside_view`, and none of those import it.
Every field that would otherwise require a cross-phase dependency
(`subject_kind`/`subject_id`, `controlling_evidence_ids`,
`eligible_population_candidate_ids`) is an opaque string reference, never
a live lookup.

Explicitly NOT built here, per §81.12's dependency boundary and this
slice's own kickoff:

- A production rejected-population builder/drawer that derives
  `eligible_population_candidate_ids` from a real, persisted
  candidate/decision repository — that repository does not exist yet
  (§39/§81.14). `RejectedIdeaAuditDraw` accepts an already-derived
  population; nothing here claims that population was honestly derived
  from a real source rather than hand-constructed.
- General, automatic evidence-availability-envelope resolution across
  arbitrary evidence types — only the one honest `EXACT`-from-a-known-
  timestamp case is provided (`exact_evidence_availability_envelope`).
- The semantic `REJECTED_IDEA_AUDIT_RECORD` producer (the extended §33.6
  Postmortem Analyst call) — its typed contract remains documentation-only
  in `docs/ENGINE_SPEC.md` §81.12; it is not implemented in this package.
- `STRATIFIED_RANDOM`/`SYSTEMATIC` sampling, Phase 8 scenarios, §35.3
  Validated-Asymmetry classification, Phase 9 opportunity-set snapshots,
  expected value, sizing, portfolio optimization, or trading.
"""

from investment_engine.research_timing.rejected_idea_audit import (
    InMemoryRejectedIdeaAuditDrawRepository,
    InMemoryRejectedIdeaAuditSampleRepository,
    RejectedIdeaAuditDraw,
    RejectedIdeaAuditDrawRepository,
    RejectedIdeaAuditSample,
    RejectedIdeaAuditSampleRepository,
    SamplingMethod,
    canonical_population_hash,
    simple_random_hash_v1,
)
from investment_engine.research_timing.timing import (
    EvidenceAvailabilityPrecision,
    InMemoryResearchTimingRecordRepository,
    ResearchTimingRecord,
    ResearchTimingRecordRepository,
    exact_evidence_availability_envelope,
)
from investment_engine.research_timing.value_of_delay import (
    DelayStatus,
    InMemoryValueOfDelayAssessmentRepository,
    ValueOfDelayAssessment,
    ValueOfDelayAssessmentRepository,
    derive_delay_status,
)

__all__ = [
    "EvidenceAvailabilityPrecision",
    "ResearchTimingRecord",
    "ResearchTimingRecordRepository",
    "InMemoryResearchTimingRecordRepository",
    "exact_evidence_availability_envelope",
    "DelayStatus",
    "derive_delay_status",
    "ValueOfDelayAssessment",
    "ValueOfDelayAssessmentRepository",
    "InMemoryValueOfDelayAssessmentRepository",
    "SamplingMethod",
    "simple_random_hash_v1",
    "canonical_population_hash",
    "RejectedIdeaAuditSample",
    "RejectedIdeaAuditSampleRepository",
    "InMemoryRejectedIdeaAuditSampleRepository",
    "RejectedIdeaAuditDraw",
    "RejectedIdeaAuditDrawRepository",
    "InMemoryRejectedIdeaAuditDrawRepository",
]
