"""Phase 3 contract errors."""

from __future__ import annotations


class RepricingClassificationContractError(ValueError):
    """Raised when a caller-supplied RepricingClassificationFn returns
    something other than a RepricingClassification member. Raised before
    any EventRepricing is stored — an invalid return value must never
    silently become a classification by coincidence of duck-typing."""
