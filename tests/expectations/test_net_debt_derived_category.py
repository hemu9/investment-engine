"""Round-4 review (live-data implementation, see
docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md and its follow-up correction):
net_debt is typically a deterministic "Calculation" over separately
reported Fact inputs (docs/ENGINE_SPEC.md §3.2), not itself one reported
line item -- so a real net_debt producer must be free to store it as
`MetricValueCategory.DERIVED` rather than being forced to mislabel it
FACT merely so this engine would resolve it. `ReverseDCFEngine` is
therefore minimally widened to resolve DERIVED (in addition to FACT)
specifically for net_debt -- revenue and diluted_shares, which are
always directly reported line items, remain FACT-only, unchanged."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_derived_observation, make_fact_observation


def _assumptions() -> ReverseDCFAssumptions:
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )


class DerivedNetDebtIsResolvedTests(unittest.TestCase):
    def test_a_derived_net_debt_over_real_fact_inputs_reaches_a_solved_gap(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        # Real, independently stored FACT components net_debt is derived
        # from, exactly mirroring what point_in_time.market_data's real
        # XBRL producer stores. Net-debt contract (owner authorization
        # 2026-10-12, C1): a DERIVED net debt over S0b-5 components must be a
        # complete component representation bound to one visible SEC filing
        # document, so the fixture uses R2 (noncurrent + DebtCurrent) and one
        # SEC_XBRL_FILING document. Its former shape (one debt component and
        # cash on two non-SEC documents) is pinned as refused below.
        from tests.point_in_time.fixtures import make_document
        bundle["documents"].add(make_document(
            "DOC-10K", "SEC XBRL-tagged filing", source_type="SEC_XBRL_FILING",
            publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1)))
        for observation_id, metric_id, value in (("OBS-LTD", "LONG_TERM_DEBT_NONCURRENT", 400.0),
                                                 ("OBS-DC", "DEBT_CURRENT", 300.0), ("OBS-CASH", "CASH_AND_EQUIVALENTS", 200.0)):
            bundle["metric_observations"].add(make_fact_observation(
                observation_id, metric_id, "COMPANY-1", value,
                effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1), source_id="DOC-10K",
            ))

        net_debt = make_derived_observation(
            "OBS-NET-DEBT-DERIVED", "NET_DEBT", "COMPANY-1", 500.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            input_observation_ids=("OBS-LTD", "OBS-DC", "OBS-CASH"),
            methodology_version="methodology_v2.4", formula="net_debt = long_term_debt_noncurrent + debt_current - cash",
        )
        bundle["metric_observations"].add(net_debt)

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertIn("OBS-NET-DEBT-DERIVED", gap.evidence)

    def test_its_former_shape_is_now_a_comparison_only_claim(self) -> None:
        # The fixture this test module used before the net-debt contract: one
        # debt component and cash, on two non-SEC documents. C1 refuses it (no
        # visible SEC filing binding; not a complete representation), and its
        # finite value never supplies the input. It stays in the evidence with
        # its exclusion reason.
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))
        from tests.point_in_time.fixtures import make_document
        for doc_id, metric_id, value, observation_id in (("DOC-LTD", "LONG_TERM_DEBT_NONCURRENT", 700.0, "OBS-LTD"),
                                                         ("DOC-CASH", "CASH_AND_EQUIVALENTS", 200.0, "OBS-CASH")):
            bundle["documents"].add(make_document(doc_id, "filing excerpt", publicly_available_at=utc(2025, 2, 1),
                                                  ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1)))
            bundle["metric_observations"].add(make_fact_observation(
                observation_id, metric_id, "COMPANY-1", value, effective_at=utc(2024, 12, 31),
                publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
                source_id=doc_id))
        bundle["metric_observations"].add(make_derived_observation(
            "OBS-NET-DEBT-DERIVED", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31),
            publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            input_observation_ids=("OBS-LTD", "OBS-CASH"),
        ))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("OBS-NET-DEBT-DERIVED", gap.evidence)
        self.assertIn("INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING", gap.uncertainty.notes)
        self.assertIn("NET_DEBT_NOT_REVALIDATED", gap.uncertainty.notes)

    def test_revenue_remains_fact_only_a_derived_revenue_is_not_resolved(self) -> None:
        # Confirms the widening is scoped to net_debt alone -- revenue is
        # always a directly reported line item, so a DERIVED revenue
        # observation must NOT be silently accepted as a substitute.
        bundle = new_engine_bundle()
        revenue_derived = make_derived_observation(
            "OBS-REVENUE-DERIVED", "REVENUE", "COMPANY-1", 1000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            input_observation_ids=(),
        )
        bundle["metric_observations"].add(revenue_derived)
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.0, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertNotIn("OBS-REVENUE-DERIVED", gap.evidence)

    def test_a_fact_net_debt_still_resolves_unchanged(self) -> None:
        # Regression: widening net_debt's accepted categories to include
        # DERIVED must not break the pre-existing FACT-only path (e.g. a
        # filer that discloses net_debt as one reported line item).
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertIn("OBS-NET-DEBT", gap.evidence)


if __name__ == "__main__":
    unittest.main()
