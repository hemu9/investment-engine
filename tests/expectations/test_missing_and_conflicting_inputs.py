"""Missing or genuinely conflicting inputs must block the whole evaluation
before any numeric solve is attempted — never a fabricated substitute."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.data_health import (
    DataHealthCondition,
    DataHealthFinding,
    DataHealthRun,
    DataHealthStatus,
)
from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _assumptions() -> ReverseDCFAssumptions:
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )


class MissingInputTests(unittest.TestCase):
    def test_no_inputs_at_all_is_insufficient_evidence(self) -> None:
        bundle = new_engine_bundle()
        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.solved_variable)
        self.assertEqual(gap.evidence, ())

    def test_missing_only_net_debt_is_insufficient_evidence(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.0, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        # Partial evidence (what WAS resolved) is still preserved.
        self.assertEqual(set(gap.evidence), {"OBS-REVENUE", "OBS-SHARES", "OBS-PRICE"})

    def test_a_numeric_override_bypasses_the_missing_metric(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
            discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
            fixed_terminal_growth=0.03, net_debt_override=500.0,
        )
        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertAlmostEqual(gap.implied_revenue_growth, 0.10, places=5)
        # The overridden input carries no evidence observation_id.
        self.assertNotIn("net_debt", [e for e in gap.evidence if "NET" in e])


class ConflictingInputTests(unittest.TestCase):
    def test_two_disagreeing_independent_revenue_claims_are_conflicting_evidence(self) -> None:
        bundle = new_engine_bundle()
        add_metric(
            bundle, "OBS-REVENUE-A", "REVENUE", "COMPANY-1", 1000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_metric(
            bundle, "OBS-REVENUE-B", "REVENUE", "COMPANY-1", 1200.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 2),
        )
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.0, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)

    def test_two_agreeing_independent_revenue_claims_are_corroboration_not_conflict(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE-A", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-REVENUE-B", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 2))
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)


class DataHealthGateTests(unittest.TestCase):
    def test_invalid_data_health_blocks_before_any_lookup(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        bundle["data_health"].add(
            DataHealthRun(
                run_id="HEALTH-1",
                findings=(
                    DataHealthFinding(
                        condition=DataHealthCondition.MISSING_EXPECTED_DATA, detail="feed outage",
                        severity=DataHealthStatus.INVALID,
                    ),
                ),
                recorded_at=utc(2025, 2, 15),
            )
        )

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.DATA_UNHEALTHY)
        self.assertEqual(gap.data_health_status, DataHealthStatus.INVALID)
        self.assertEqual(gap.evidence, ())


if __name__ == "__main__":
    unittest.main()
