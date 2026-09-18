"""Phase 3: deterministic Repricing, per docs/ENGINE_SPEC.md §§22-23.

Built entirely on top of the frozen Phase 1 point-in-time foundation
(`investment_engine.point_in_time`) — no new temporal resolution mechanism
of its own; reuses `research_as_of` / `AmbiguousRevisionError` as-is.
Entirely decoupled from `investment_engine.change_discovery` (Phase 2):
neither module imports the other.
"""

from investment_engine.repricing.classification import (
    RepricingClassificationFn,
    RepricingClassificationInputs,
)
from investment_engine.repricing.enums import (
    EconomicInterpretabilityStatus,
    PriceAdjustmentBasis,
    RepricingBlockingReason,
    RepricingClassification,
    RerateHorizon,
    ValuationConsensusStatus,
)
from investment_engine.repricing.errors import RepricingClassificationContractError
from investment_engine.repricing.event_repricing import (
    EventRepricing,
    EventRepricingRepository,
    InMemoryEventRepricingRepository,
)
from investment_engine.repricing.long_term_rerating import (
    HorizonReturn,
    InMemoryLongTermReratingRepository,
    LongTermRerating,
    LongTermReratingRepository,
)
from investment_engine.repricing.prices import (
    InMemoryPriceObservationRepository,
    PriceObservation,
    PriceObservationRepository,
)
from investment_engine.repricing.repricing_engine import RepricingEngine
from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar, TradingCalendar

__all__ = [
    "RepricingClassificationFn",
    "RepricingClassificationInputs",
    "PriceAdjustmentBasis",
    "RepricingBlockingReason",
    "RepricingClassification",
    "RerateHorizon",
    "ValuationConsensusStatus",
    "EconomicInterpretabilityStatus",
    "RepricingClassificationContractError",
    "EventRepricing",
    "EventRepricingRepository",
    "InMemoryEventRepricingRepository",
    "HorizonReturn",
    "LongTermRerating",
    "LongTermReratingRepository",
    "InMemoryLongTermReratingRepository",
    "PriceObservation",
    "PriceObservationRepository",
    "InMemoryPriceObservationRepository",
    "RepricingEngine",
    "TradingCalendar",
    "ExplicitTradingCalendar",
]
