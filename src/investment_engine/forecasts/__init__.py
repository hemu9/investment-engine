"""Phase 8 (Underwriting/Forecasts), forecasts half, per
docs/ENGINE_SPEC.md §37-38, §78 item 16, §81.13, and the approved
Phase 8 design note.

This slice implements:

    Forecast              (ledger.py)   -- the Forecast Ledger, §37

Deliberately does not implement forecast RESOLUTION mechanics
(populating `actual_outcome`/`brier_score`, or interpreting `status`)
-- see `ledger.py`'s docstring for why. `Forecast.status` is free text,
not a closed enum, since ENGINE_SPEC.md does not define an exhaustive
vocabulary for it.
"""

from investment_engine.forecasts.ledger import Forecast, ForecastRepository, InMemoryForecastRepository

__all__ = [
    "Forecast",
    "ForecastRepository",
    "InMemoryForecastRepository",
]
