"""Round-5 decision 2: §22 valuation/consensus fields are present,
explicitly None, and paired with an explicit NOT_YET_ASSESSED status — never
silently omitted."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import ValuationConsensusStatus
from tests.repricing.fixtures import add_price, new_engine_bundle, utc


class ValuationConsensusFieldsArePresentTests(unittest.TestCase):
    def test_valuation_and_consensus_fields_are_none_with_explicit_status(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        # Fields exist on the schema (not silently omitted) ...
        self.assertTrue(hasattr(result, "pre_event_valuation"))
        self.assertTrue(hasattr(result, "post_event_valuation"))
        self.assertTrue(hasattr(result, "pre_event_consensus"))
        self.assertTrue(hasattr(result, "post_event_consensus"))
        # ... and are explicitly unavailable, never fabricated.
        self.assertIsNone(result.pre_event_valuation)
        self.assertIsNone(result.post_event_valuation)
        self.assertIsNone(result.pre_event_consensus)
        self.assertIsNone(result.post_event_consensus)
        self.assertEqual(result.valuation_consensus_status, ValuationConsensusStatus.NOT_YET_ASSESSED)

    def test_a_value_cannot_be_set_while_status_is_not_yet_assessed(self) -> None:
        from investment_engine.repricing import EventRepricing, RepricingClassification

        with self.assertRaises(ValueError):
            EventRepricing(
                event_repricing_id="X", run_id="run", methodology_version="v0",
                company_id="COMPANY-1", security_id="SEC-1", event_reference_id=None,
                event_time=utc(2025, 6, 2, 10, 0), detected_at=utc(2025, 6, 2, 10, 0),
                evaluation_as_of=utc(2025, 6, 10),
                event_session_date=None, prior_session_date=None,
                prior_close=None, event_close=None, event_day_return=None,
                one_day_session_date=None, one_day_return=None, one_day_blocking_reason=None,
                five_day_session_date=None, five_day_return=None, five_day_blocking_reason=None,
                market_benchmark_security_id=None, market_excess_return=None, market_excess_blocking_reason=None,
                sector=None, sector_benchmark_security_id=None, sector_excess_return=None,
                sector_excess_blocking_reason=None,
                pre_event_valuation=42.0,  # <-- inconsistent with NOT_YET_ASSESSED below
                post_event_valuation=None, pre_event_consensus=None, post_event_consensus=None,
                valuation_consensus_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
                classification=RepricingClassification.UNKNOWN,
                blocking_reason=None, data_health_status=None,
                primary_source_ids=(), secondary_source_ids=(),
            )


if __name__ == "__main__":
    unittest.main()
