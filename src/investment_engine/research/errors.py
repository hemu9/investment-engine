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
