"""The repricing classification gate, per docs/ENGINE_SPEC.md §22.

Per §22: "Large market response increases the burden of proof. It does not
automatically reject an opportunity." This module never decides
UNPRICED/PARTIAL/HEAVY/EXTREME itself — that judgment is supplied by the
caller as a RepricingClassificationFn, the same "framework measures,
caller supplies the threshold" pattern used throughout Phase 2 (the
MaterialityRuleFn). With no rule supplied, the engine reports UNKNOWN —
never a fabricated verdict (round-5 decision 1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from investment_engine.repricing.enums import RepricingClassification


@dataclass(frozen=True)
class RepricingClassificationInputs:
    """The separately-visible return/excess-return dimensions a
    classification rule may use — never collapsed into one opaque number
    before being handed to a RepricingClassificationFn. Any field may be
    None (data was unavailable for that specific dimension); the rule
    decides what to do with a partial picture."""

    event_day_return: Optional[float]
    one_day_return: Optional[float]
    five_day_return: Optional[float]
    market_excess_return: Optional[float]
    sector_excess_return: Optional[float]


RepricingClassificationFn = Callable[[RepricingClassificationInputs], RepricingClassification]
