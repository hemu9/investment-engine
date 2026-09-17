"""Missing price data, conflicting independent price claims, and genuine
equal-timestamp revision ties (round-5 decision 9: ties must raise
explicitly, never be silently resolved)."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.repricing import RepricingBlockingReason, RepricingClassification
from tests.repricing.fixtures import add_price, new_engine_bundle, utc


class MissingDataTests(unittest.TestCase):
    def test_no_data_at_all_is_unknown_with_no_event_session_price(self) -> None:
        bundle = new_engine_bundle()
        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )
        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)
        self.assertIsNone(result.prior_close)
        self.assertIsNone(result.event_close)


class ConflictingPriceObservationsTests(unittest.TestCase):
    def test_two_independent_disagreeing_prices_for_the_event_day_block_with_conflict(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        # Two independent (distinct claim_id, defaulted) claims for the
        # SAME trading date that disagree.
        add_price(
            bundle, "OBS-EVENT-A", "SEC-1", dt.date(2025, 6, 2), 110.0,
            publicly_available_at=utc(2025, 6, 2, 21), source_type="PROVIDER_FEED",
        )
        add_price(
            bundle, "OBS-EVENT-B", "SEC-1", dt.date(2025, 6, 2), 115.0,
            publicly_available_at=utc(2025, 6, 2, 22), source_type="PROVIDER_FEED",
        )

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.blocking_reason, RepricingBlockingReason.CONFLICTING_PRICE_OBSERVATIONS)
        self.assertIsNone(result.event_close)
        self.assertEqual(set(result.primary_source_ids), {"DOC-OBS-EVENT-A", "DOC-OBS-EVENT-B"})

    def test_two_independent_agreeing_prices_for_the_prior_day_are_corroboration_not_conflict(self) -> None:
        bundle = new_engine_bundle()
        add_price(bundle, "OBS-PRIOR-A", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
        add_price(bundle, "OBS-PRIOR-B", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 22))
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertIsNone(result.blocking_reason)
        self.assertEqual(result.prior_close, 100.0)


class AmbiguousRevisionPropagationTests(unittest.TestCase):
    def test_two_tied_revisions_of_the_same_claim_raise_instead_of_evaluating(self) -> None:
        bundle = new_engine_bundle()
        add_price(
            bundle, "OBS-PRIOR-REV-A", "SEC-1", dt.date(2025, 5, 30), 100.0,
            publicly_available_at=utc(2025, 5, 30, 21), claim_id="CLAIM-PRIOR",
        )
        # Same claim_id (explicit revision lineage) and the SAME
        # publicly_available_at: a genuine tie for "current" under
        # RESEARCH_AS_OF.
        add_price(
            bundle, "OBS-PRIOR-REV-B", "SEC-1", dt.date(2025, 5, 30), 105.0,
            publicly_available_at=utc(2025, 5, 30, 21), claim_id="CLAIM-PRIOR",
        )
        add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), 110.0, publicly_available_at=utc(2025, 6, 2, 21))

        with self.assertRaises(AmbiguousRevisionError):
            bundle["engine"].evaluate_event_repricing(
                company_id="COMPANY-1", security_id="SEC-1",
                event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            )


if __name__ == "__main__":
    unittest.main()
