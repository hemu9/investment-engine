"""Round-5 decision 1: keep the caller-supplied classification rule; if
absent, return UNKNOWN; validate every rule result."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import (
    RepricingClassification,
    RepricingClassificationContractError,
    RepricingClassificationInputs,
)
from tests.repricing.fixtures import add_price, new_engine_bundle, utc


def _seed_simple_event(bundle, event_close: float = 130.0) -> None:
    add_price(bundle, "OBS-PRIOR", "SEC-1", dt.date(2025, 5, 30), 100.0, publicly_available_at=utc(2025, 5, 30, 21))
    add_price(bundle, "OBS-EVENT", "SEC-1", dt.date(2025, 6, 2), event_close, publicly_available_at=utc(2025, 6, 2, 21))


class NoRuleSuppliedTests(unittest.TestCase):
    def test_no_classification_rule_defaults_to_unknown_with_no_blocking_reason(self) -> None:
        bundle = new_engine_bundle(classification_rule=None)
        _seed_simple_event(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertIsNone(result.blocking_reason)  # data was fine; no rule was supplied
        self.assertIsNotNone(result.event_day_return)


class ValidRuleTests(unittest.TestCase):
    def test_a_valid_rule_is_used_to_classify(self) -> None:
        def big_move_rule(inputs: RepricingClassificationInputs) -> RepricingClassification:
            if inputs.event_day_return is None:
                return RepricingClassification.UNKNOWN
            magnitude = abs(inputs.event_day_return)
            if magnitude >= 0.20:
                return RepricingClassification.EXTREME
            if magnitude >= 0.10:
                return RepricingClassification.HEAVY
            if magnitude >= 0.02:
                return RepricingClassification.PARTIAL
            return RepricingClassification.UNPRICED

        bundle = new_engine_bundle(classification_rule=big_move_rule)
        _seed_simple_event(bundle, event_close=112.0)  # 12% move -> HEAVY bucket

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.classification, RepricingClassification.HEAVY)


class InvalidRuleReturnValueTests(unittest.TestCase):
    def test_a_string_return_value_is_rejected_and_nothing_is_stored(self) -> None:
        bundle = new_engine_bundle(classification_rule=lambda inputs: "HEAVY")
        _seed_simple_event(bundle)

        with self.assertRaises(RepricingClassificationContractError):
            bundle["engine"].evaluate_event_repricing(
                company_id="COMPANY-1", security_id="SEC-1",
                event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            )

        self.assertEqual(bundle["event_repricings"].for_security("SEC-1"), ())

    def test_a_none_return_value_is_rejected(self) -> None:
        bundle = new_engine_bundle(classification_rule=lambda inputs: None)
        _seed_simple_event(bundle)

        with self.assertRaises(RepricingClassificationContractError):
            bundle["engine"].evaluate_event_repricing(
                company_id="COMPANY-1", security_id="SEC-1",
                event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            )


if __name__ == "__main__":
    unittest.main()
