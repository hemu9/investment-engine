"""Phase 2 contract errors."""

from __future__ import annotations


class MaterialityRuleContractError(ValueError):
    """Raised when a caller-supplied MaterialityRuleFn returns something
    other than a MaterialityStatus member. Raised before any candidate or
    rejection record is stored — an invalid rule return value must never
    silently become "NOT_MATERIAL", "NEEDS_RESEARCH", or any other status
    by coincidence of duck-typing (e.g. a string that happens to compare
    truthy)."""
