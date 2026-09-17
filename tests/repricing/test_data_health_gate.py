"""An INVALID DataHealthRun blocks both §22 and §23 evaluations, mirroring
Phase 2's gate."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.data_health import (
    DataHealthCondition,
    DataHealthFinding,
    DataHealthRun,
    DataHealthStatus,
)
from investment_engine.repricing import RepricingBlockingReason, RepricingClassification
from tests.repricing.fixtures import add_price, new_engine_bundle, utc


class DataHealthGateTests(unittest.TestCase):
    def test_event_repricing_is_blocked_by_invalid_data_health(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))
        bundle["data_health"].add(
            DataHealthRun(
                run_id="HEALTH-1",
                findings=(
                    DataHealthFinding(
                        condition=DataHealthCondition.INCOMPLETE_PRICE_DATA,
                        detail="feed outage", severity=DataHealthStatus.INVALID,
                    ),
                ),
                recorded_at=utc(2025, 6, 1),
            )
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.DATA_UNHEALTHY)
        self.assertEqual(result.data_health_status, DataHealthStatus.INVALID)
        self.assertIsNone(result.event_day_return)

    def test_long_term_rerating_is_blocked_by_invalid_data_health(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-CURRENT", "SEC-1", dt.date(2025, 12, 1), 200.0, publicly_available_at=utc(2025, 12, 1, 21))
        bundle["data_health"].add(
            DataHealthRun(
                run_id="HEALTH-1",
                findings=(
                    DataHealthFinding(
                        condition=DataHealthCondition.INCOMPLETE_PRICE_DATA,
                        detail="feed outage", severity=DataHealthStatus.INVALID,
                    ),
                ),
                recorded_at=utc(2025, 11, 1),
            )
        )

        result = bundle["engine"].evaluate_long_term_rerating(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 12, 1, 23, 0),
        )

        self.assertEqual(result.data_health_status, DataHealthStatus.INVALID)
        self.assertIsNone(result.current_close)
        for horizon_return in result.horizons:
            self.assertEqual(horizon_return.blocking_reason, RepricingBlockingReason.DATA_UNHEALTHY)


if __name__ == "__main__":
    unittest.main()
