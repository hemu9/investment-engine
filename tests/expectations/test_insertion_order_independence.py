"""Reversed insertion order of the underlying facts must yield an
identical ExpectationsGap."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _assumptions() -> ReverseDCFAssumptions:
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )


class InsertionOrderIndependenceTests(unittest.TestCase):
    def test_reversed_insertion_order_yields_an_identical_result(self) -> None:
        forward = new_engine_bundle(run_id="run-forward")
        reversed_bundle = new_engine_bundle(run_id="run-reversed")

        specs = [
            ("metric", "OBS-REVENUE", "REVENUE", 1000.0),
            ("metric", "OBS-NET-DEBT", "NET_DEBT", 500.0),
            ("metric", "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", 100.0),
        ]
        for kind, obs_id, metric_id, value in specs:
            add_metric(
                forward, obs_id, metric_id, "COMPANY-1", value,
                effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
            )
        add_price(forward, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        add_price(reversed_bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))
        for kind, obs_id, metric_id, value in reversed(specs):
            add_metric(
                reversed_bundle, obs_id, metric_id, "COMPANY-1", value,
                effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
            )

        assumptions = _assumptions()
        forward_gap = forward["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions,
        )
        reversed_gap = reversed_bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions,
        )

        self.assertEqual(forward_gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(forward_gap.gap_status, reversed_gap.gap_status)
        self.assertEqual(forward_gap.implied_revenue_growth, reversed_gap.implied_revenue_growth)
        self.assertEqual(forward_gap.evidence, reversed_gap.evidence)
        self.assertEqual(forward_gap.assumptions, reversed_gap.assumptions)
        self.assertEqual(forward_gap.uncertainty, reversed_gap.uncertainty)

    def test_reversed_insertion_of_corroborating_independent_claims_is_still_identical(self) -> None:
        # Two independent (different claim_id), AGREEING revenue claims —
        # corroboration, not conflict — inserted in opposite orders.
        forward = new_engine_bundle(run_id="run-forward")
        reversed_bundle = new_engine_bundle(run_id="run-reversed")

        common = [
            ("OBS-NET-DEBT", "NET_DEBT", 500.0), ("OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", 100.0),
        ]
        for obs_id, metric_id, value in common:
            add_metric(forward, obs_id, metric_id, "COMPANY-1", value, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
            add_metric(reversed_bundle, obs_id, metric_id, "COMPANY-1", value, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))

        add_metric(forward, "OBS-REVENUE-A", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(forward, "OBS-REVENUE-B", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 2))
        add_price(forward, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        add_metric(reversed_bundle, "OBS-REVENUE-B", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 2))
        add_metric(reversed_bundle, "OBS-REVENUE-A", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(reversed_bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        assumptions = _assumptions()
        forward_gap = forward["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)
        reversed_gap = reversed_bundle["engine"].evaluate(company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions)

        self.assertEqual(forward_gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(forward_gap.implied_revenue_growth, reversed_gap.implied_revenue_growth)
        self.assertEqual(forward_gap.evidence, reversed_gap.evidence)


if __name__ == "__main__":
    unittest.main()
