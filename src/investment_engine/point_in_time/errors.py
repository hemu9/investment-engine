"""Exceptions for the Phase 1 point-in-time foundation."""

from __future__ import annotations


class PointInTimeError(Exception):
    """Base class for all errors raised by the point_in_time package."""


class TemporalIntegrityError(PointInTimeError, ValueError):
    """Raised when a record's own temporal fields are internally
    inconsistent (naive timestamps, ingested_at after recorded_at, a
    supersession timestamp preceding the thing it supersedes, ...).

    Subclasses ValueError so existing `assertRaises(ValueError)` callers
    keep working; new code can catch this more specific type.
    """


class ProvenanceError(PointInTimeError, ValueError):
    """Raised when a record's evidence-chain references are broken: a
    chunk pointing at a document version that doesn't exist, an
    observation's source_chunk_id/content_hash disagreeing with the
    referenced chunk, or a derived observation citing input observation
    IDs that don't exist. Provenance violations must be explicit and
    rejected at storage time, never silently stored.
    """


class EvidenceLineageCycleError(PointInTimeError, ValueError):
    """Raised when resolving an evidence-lineage independence group would
    loop forever (document A's origin_source_id chain eventually points
    back to A). A caller-data integrity problem, never silently broken by
    picking an arbitrary point in the cycle to stop at.
    """


class AmbiguousRevisionError(TemporalIntegrityError):
    """Raised when two or more versions of the same logical key are tied
    for "current" under a given as-of mode — identical publicly_available_at
    for RESEARCH_AS_OF, or identical recorded_at for OPERATIONAL_REPLAY_AS_OF.

    This system does not silently resolve such a tie by insertion order,
    by sorting on an arbitrary identifier, or by any implicit source-
    ranking rule — all of those would be an uncontrolled methodology
    decision disguised as plumbing. A genuine tie must be resolved by the
    caller, either by supplying a timestamp that actually distinguishes
    the two versions, or by introducing an explicit, documented
    revision-order mechanism (not yet implemented in Phase 1 — see
    docs/data_model.md).
    """
