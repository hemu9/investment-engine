"""Exceptions for Phase 5 (structured research)."""

from __future__ import annotations


class ResearchError(Exception):
    """Base class for all errors raised by the research package."""


class ResearchExtractionValidationError(ResearchError, ValueError):
    """Raised when raw LLM extraction output does not even have the
    minimum required shape to be validated item-by-item (e.g. it is not a
    mapping at all, a required list field is the wrong type, or an
    unrecognized top-level field is present). A per-item defect within an
    otherwise well-shaped batch is NOT raised as this exception — it is
    reported as a `RejectedExtractionItem` instead, so one malformed
    claim never discards an otherwise-valid batch. This exception is only
    for a structural failure severe enough that there is nothing safe to
    iterate over.
    """


class ExpectationsInterpretationValidationError(ResearchError, ValueError):
    """Raised when either (a) a caller-supplied input to the Expectations
    Analyst violates a hard contract before any semantic call is made — an
    `ExpectationsGap`/`CausalAnalysis`/`ResearchClaim` not yet knowable as
    of the interpretation's own `as_of` cutoff — or (b) raw semantic-
    interpretation output does not have the minimum required shape (not a
    mapping, a required field missing/wrong-typed, or an unrecognized
    top-level field — including any field shaped like a recommendation or
    a restated Phase 4 number, since no such field is ever allowlisted).
    An individual invented claim/edge reference or an out-of-range
    confidence value is NOT raised as this exception — see
    `RejectedReference` for that itemized, non-fatal path.
    """


class ValidationAssessmentValidationError(ResearchError, ValueError):
    """Raised when either (a) a caller-supplied input to the External
    Validation Analyst violates a hard contract before any semantic call
    is made — a `ResearchClaim` not yet knowable as of the assessment's
    own `as_of` cutoff — or (b) raw semantic-interpretation output does
    not have the minimum required top-level shape to validate individual
    relationship entries against (not a mapping, a non-list
    `relationships`/`unknowns` field, or an unrecognized top-level field —
    including any field shaped like an investment-attractiveness
    conclusion, since no such field is ever allowlisted). An individual
    invented source_id, an inferred (non-pre-vetted) validator identity, a
    HIGH exposure rating without supporting evidence, or an out-of-range
    confidence value is NOT raised as this exception — see
    `RejectedRelationship` for that itemized, non-fatal path.
    """


class SurvivalAssessmentValidationError(ResearchError, ValueError):
    """Raised when either (a) a caller-supplied input to the Survival /
    Reality Assessor violates a hard contract before any semantic call is
    made — a `ResearchClaim`/`ValidatorRelationship`/`SurvivalFinancialFacts`
    not yet knowable as of the assessment's own `as_of` cutoff, or one
    belonging to an unrelated company — or (b) raw semantic-interpretation
    output does not have the minimum required shape: not a mapping, an
    unrecognized top-level field (including any deterministic-only field
    such as a numeric runway, or any recommendation/trade-shaped field,
    since neither is ever allowlisted), a missing/invalid `survival_status`,
    a `dimensions` list that does not cover every `SurvivalDimension`
    exactly once, or free text anywhere containing a disallowed
    investment-conclusion-shaped term. An individual invented claim
    reference within one dimension, or an out-of-range confidence value,
    is NOT raised as this exception — see `SurvivalRejectionReason` for
    that itemized, non-fatal path.
    """


class AdversarialAnalysisValidationError(ResearchError, ValueError):
    """Raised when either (a) a caller-supplied input to the Adversarial
    Analyst violates a hard contract before any semantic call is made — a
    `ResearchClaim`/`ExpectationsInterpretation`/`ValidatorRelationship`/
    `SurvivalAssessment` not yet knowable as of the analysis's own `as_of`
    cutoff, or belonging to an unrelated company/security than the
    targeted `CausalAnalysis` — or (b) raw semantic-interpretation output
    does not have the minimum required top-level shape (not a mapping, a
    non-list `challenges`/`unknowns` field, or an unrecognized top-level
    field — including any field shaped like a recommendation, since none
    is ever allowlisted). An individual invented target edge, invented
    claim/context reference, invalid challenge type/evidence status, or
    out-of-range confidence value is NOT raised as this exception — see
    `RejectedItem` for that itemized, non-fatal path.
    """


class ResearchSynthesisValidationError(ResearchError, ValueError):
    """Raised when either (a) a caller-supplied component to the Research
    Synthesizer violates a hard contract before any semantic call is made
    — a `CausalAnalysis`/`ResearchClaim`/`ExpectationsInterpretation`/
    `ExternalValidationAssessment`/`ValidatorRelationship`/
    `SurvivalAssessment`/`AdversarialAssessment`/`AdversarialChallenge`
    not yet knowable as of the synthesis's own `as_of` cutoff, belonging
    to an unrelated company/security, a `ValidatorRelationship`/
    `AdversarialChallenge` not actually part of the supplied assessment
    envelope that anchors it, or an `AdversarialAssessment` targeting a
    different `CausalAnalysis` than the one supplied — or (b) raw
    semantic-interpretation output does not have the minimum required
    top-level shape (not a mapping, a non-list `findings`/`disagreements`
    field, an unrecognized top-level field — including any field shaped
    like a component reference, recommendation, score, or sizing decision,
    since none is ever allowlisted — or disallowed investment-conclusion/
    hidden-decision-shaped text anywhere in the narrative-level fields).
    An individual ungrounded finding, invented claim/edge/relationship/
    challenge reference, or invalid per-item shape is NOT raised as this
    exception — see `RejectedItem` for that itemized, non-fatal path.
    """


class CausalAnalysisValidationError(ResearchError, ValueError):
    """Raised when either (a) a caller-supplied input to the Causal
    Analyst violates a hard contract before any semantic call is even
    made — a `ResearchClaim`/`ChangeCandidate`/`EventRepricing` not yet
    knowable as of the analysis's own `as_of` cutoff — or (b) raw
    semantic-interpretation output does not have the minimum required
    top-level shape to validate possible-cause entries against. Case (a)
    is a caller contract violation (the caller explicitly chose these
    inputs), not a per-item defect, so it is always raised rather than
    downgraded to an itemized rejection. Case (b) mirrors
    `ResearchExtractionValidationError`'s "structural failure, nothing
    safe to iterate over" scope — a per-cause or per-edge defect within an
    otherwise well-shaped batch is reported as a `RejectedItem` instead.
    """


class DiscoveryBridgeValidationError(ResearchError, ValueError):
    """Raised by `research.discovery_bridge` when a caller-supplied input
    violates a hard contract before any evidence resolution or extraction
    is attempted — a `ChangeCandidate` that is not `PROMOTED` (an
    unpromoted candidate is not a V1 discovery signal at all, mirroring
    `thesis_watch.evaluation.evaluate_change_candidate`'s identical,
    already-established precedent for the same object), an `as_of` cutoff
    earlier than the discovery object's own `evaluation_as_of`/
    `publicly_available_at`, a named `source_id` that does not resolve to
    a real `SourceDocument` version, or a blank/missing human-supplied
    `company_id` on the open-world path. This is always a caller-contract
    violation (the caller explicitly chose these inputs), never a
    per-item defect within otherwise-valid extraction output — that
    remains `RejectedExtractionItem`'s job, untouched by this module.
    """
