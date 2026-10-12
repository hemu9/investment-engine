"""S0b-6: optional TTM revenue construction (quality-first allocation RFC,
owner resolution U6).

U6 conditions, each pinned below:
- TTM = FY - prior comparable YTD + current YTD, "only with validated
  period compatibility, source availability and correct supersession";
- only for compatible flow metrics, never weighted-average share counts;
- a TTM snapshot's quarterly weighted-average diluted-share denominator is
  a labelled proxy that must yield insufficient evidence where materially
  unsuitable. No suitability rule is approved yet (RFC K12), so the reverse
  DCF refuses every TTM snapshot for now.

All facts are SYNTHETIC, SEC-response-shaped fixtures for one invented
filer. They are not market evidence. Fiscal years are calendar years.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus
from investment_engine.expectations import reverse_dcf
from investment_engine.expectations.enums import TargetVariable
from investment_engine.expectations.reverse_dcf import ReverseDCFAssumptions
from investment_engine.point_in_time import market_data
from investment_engine.point_in_time.market_data import REVENUE_TTM_METRIC_ID, metric_observations_from_xbrl_facts
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.point_in_time.temporal import AsOfMode
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle


def utc(year: int, month: int, day: int, hour: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, tzinfo=dt.timezone.utc)


TOTAL = ("us-gaap", "Revenues")
CONTRACT = ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax")
K24, K24A, K25 = "0006666-25-000001", "0006666-25-000090", "0006666-26-000001"
Q224, Q125, Q225, Q325 = "0006666-24-000020", "0006666-25-000010", "0006666-25-000020", "0006666-25-000030"
ACCEPTED_AT = {
    Q224: utc(2024, 8, 5, 21), K24: utc(2025, 2, 20, 21), Q125: utc(2025, 5, 5, 21),
    Q225: utc(2025, 8, 5, 21), Q325: utc(2025, 11, 5, 21), K25: utc(2026, 2, 20, 21),
}


def _f(start: str, end: str, val: float, accn: str) -> dict:
    return {"start": start, "end": end, "val": val, "accn": accn}


def _history(*extra: dict) -> list[dict]:
    """FY2024 = 1000; Q1/H1/9M 2024 = 230/480/740; Q1/H1/9M 2025 = 250/520/800."""
    return [
        _f("2024-01-01", "2024-06-30", 480, Q224), _f("2024-04-01", "2024-06-30", 250, Q224),
        _f("2024-01-01", "2024-12-31", 1000, K24),
        _f("2025-01-01", "2025-03-31", 250, Q125), _f("2024-01-01", "2024-03-31", 230, Q125),
        _f("2025-01-01", "2025-06-30", 520, Q225), _f("2024-01-01", "2024-06-30", 480, Q225),
        _f("2025-04-01", "2025-06-30", 270, Q225), _f("2024-04-01", "2024-06-30", 250, Q225),
        _f("2025-01-01", "2025-09-30", 800, Q325), _f("2024-01-01", "2024-09-30", 740, Q325),
        _f("2025-07-01", "2025-09-30", 280, Q325),
        _f("2025-01-01", "2025-12-31", 1100, K25), _f("2024-01-01", "2024-12-31", 1000, K25),
        *extra,
    ]


def _run(facts_by_concept, *, bundle=None, accepted_at=ACCEPTED_AT, recorded_at=utc(2026, 9, 1)):
    bundle = bundle or new_engine_bundle()
    result = metric_observations_from_xbrl_facts(
        company_id="TTMCO", cik=6666,
        concept_responses={pair: {"units": {"USD": facts}} for pair, facts in facts_by_concept.items()},
        filing_accepted_at=accepted_at, documents=bundle["documents"],
        metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id="run-s0b6",
        methodology_version="phase4-methodology-v0", ingested_at=recorded_at, recorded_at=recorded_at,
    )
    ttm = {o.effective_at: o for o in result.observations if o.metric_id == REVENUE_TTM_METRIC_ID}
    return result, ttm, bundle


def _ttm_skips(result) -> list[str]:
    return [s for s in result.skipped if s.startswith("REVENUE_TTM:")]


def _record(bundle, observation):
    return bundle["period_identities"].get(observation.observation_id, utc(2030, 1, 1), AsOfMode.RESEARCH)


class ConstructionTests(unittest.TestCase):
    def test_half_year_ttm_is_fy_minus_prior_comparable_plus_current(self) -> None:
        _, ttm, bundle = _run({TOTAL: _history()})
        obs = ttm[utc(2025, 6, 30)]
        self.assertEqual(obs.reported_value, 1000 - 480 + 520)
        self.assertIs(obs.category, MetricValueCategory.DERIVED)
        self.assertEqual(obs.publicly_available_at, ACCEPTED_AT[Q225])
        inputs = [bundle["metric_observations"].get(i) for i in obs.derivation.input_observation_ids]
        self.assertEqual([i.metric_id for i in inputs], ["REVENUE", "REVENUE_YTD_HALF", "REVENUE_YTD_HALF"])
        # The filing's own comparative column, read from the input's verified record (annual-period RFC
        # stage 1: variant ids name no accession).
        self.assertEqual(_record(bundle, inputs[1]).source_accession, Q225)

    def test_first_quarter_and_three_quarter_ttms(self) -> None:
        _, ttm, _ = _run({TOTAL: _history()})
        self.assertEqual(ttm[utc(2025, 3, 31)].reported_value, 1000 - 230 + 250)
        self.assertEqual(ttm[utc(2025, 9, 30)].reported_value, 1000 - 740 + 800)

    def test_exactly_the_filings_current_periods_get_a_ttm(self) -> None:
        _, ttm, _ = _run({TOTAL: _history()})
        # Not Q2/Q3 quarter-only figures, not comparative columns, not annual periods.
        self.assertEqual(sorted(ttm), [utc(2025, 3, 31), utc(2025, 6, 30), utc(2025, 9, 30)])

    def test_a_comparative_column_never_gets_its_own_ttm(self) -> None:
        # With FY2023 and H1 2023 present, Q2 2025's comparative H1 2024 column could
        # complete a TTM. It must not: only Q2 2024's own current H1 2024 does.
        k23, q223 = "0006666-24-000001", "0006666-23-000020"
        facts = _history(_f("2023-01-01", "2023-12-31", 900, k23), _f("2023-01-01", "2023-06-30", 430, q223))
        result, _, bundle = _run({TOTAL: facts}, accepted_at={**ACCEPTED_AT, k23: utc(2024, 2, 20, 21), q223: utc(2023, 8, 7, 21)})
        # Annual-period RFC stage 1: TTM ids derive from their inputs, so each TTM's current filing is read
        # from its current input's verified record, never parsed from an id.
        ttms = [o for o in result.observations if o.metric_id == REVENUE_TTM_METRIC_ID]
        current_periods = sorted(
            (_record(bundle, bundle["metric_observations"].get(_record(bundle, o).ttm_current_observation_id)).source_accession,
             o.effective_at.date().isoformat())
            for o in ttms
        )
        self.assertEqual(current_periods, sorted(
            ((Q224, "2024-06-30"), (Q125, "2025-03-31"), (Q225, "2025-06-30"), (Q325, "2025-09-30"))))

    def test_year_to_date_figures_are_stored_under_their_own_ids_never_as_revenue(self) -> None:
        _, _, bundle = _run({TOTAL: _history()})
        repo, as_of = bundle["metric_observations"], utc(2030, 1, 1)
        self.assertEqual(sorted(o.reported_value for o in repo.research_as_of("REVENUE", "TTMCO", as_of)), [1000.0, 1000.0, 1100.0])
        self.assertEqual(len(repo.research_as_of("REVENUE_YTD_HALF", "TTMCO", as_of)), 3)
        self.assertEqual(len(repo.research_as_of("REVENUE_YTD_THREE_QUARTER", "TTMCO", as_of)), 2)

    def test_a_replay_writes_nothing_new(self) -> None:
        _, _, bundle = _run({TOTAL: _history()})
        second, ttm, _ = _run({TOTAL: _history()}, bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(second.observations, ())
        self.assertEqual(len(bundle["metric_observations"].research_as_of(REVENUE_TTM_METRIC_ID, "TTMCO", utc(2030, 1, 1))), 3)


class SourceAvailabilityTests(unittest.TestCase):
    def test_a_later_disagreement_never_rewrites_an_earlier_ttm(self) -> None:
        restated = _f("2024-01-01", "2024-12-31", 990, K24A)
        _, ttm, _ = _run({TOTAL: _history(restated)}, accepted_at={**ACCEPTED_AT, K24A: utc(2025, 12, 1, 21)})
        self.assertEqual(ttm[utc(2025, 6, 30)].reported_value, 1040.0)
        self.assertEqual(ttm[utc(2025, 9, 30)].reported_value, 1060.0)

    def test_a_late_annual_report_is_never_used_before_it_was_public(self) -> None:
        result, ttm, _ = _run({TOTAL: _history()}, accepted_at={**ACCEPTED_AT, K24: utc(2025, 9, 1, 21)})
        self.assertNotIn(utc(2025, 6, 30), ttm)
        self.assertTrue(any("2025-01-01..2025-06-30" in s and "no annual figure ending '2024-12-31'" in s
                            for s in _ttm_skips(result)), _ttm_skips(result))
        self.assertIn(utc(2025, 9, 30), ttm)  # accepted after the late 10-K: constructible


class SupersessionTests(unittest.TestCase):
    def test_a_disagreeing_annual_figure_visible_at_the_filing_blocks_the_ttm(self) -> None:
        restated = _f("2024-01-01", "2024-12-31", 990, K24A)
        result, ttm, _ = _run({TOTAL: _history(restated)}, accepted_at={**ACCEPTED_AT, K24A: utc(2025, 3, 1, 21)})
        self.assertEqual(ttm, {})
        current_2025 = [s for s in _ttm_skips(result) if "current period 2025-" in s]
        self.assertEqual(len(current_2025), 3)
        self.assertTrue(all("visible figures disagree [('fiscal year', [990.0, 1000.0])]" in s for s in current_2025), current_2025)

    def test_a_recast_prior_comparable_period_blocks_the_ttm(self) -> None:
        facts = [f for f in _history() if not (f["accn"] == Q225 and f["end"] == "2024-06-30" and f["start"] == "2024-01-01")]
        facts.append(_f("2024-01-01", "2024-06-30", 470, Q225))  # comparative column differs from the 480 originally filed
        result, ttm, _ = _run({TOTAL: facts})
        self.assertNotIn(utc(2025, 6, 30), ttm)
        self.assertTrue(any("prior comparable period" in s and "disagree" in s for s in _ttm_skips(result)), _ttm_skips(result))

    def test_an_inconsistent_current_figure_blocks_the_ttm(self) -> None:
        # Annual-period RFC stage 1 (D2c, D6): the second value is no longer an "inconsistent duplicate" of
        # one id but its own claim, so the current group disagrees and no TTM is built from either figure.
        result, ttm, _ = _run({TOTAL: _history(_f("2025-01-01", "2025-06-30", 999, Q225))})
        self.assertNotIn(utc(2025, 6, 30), ttm)
        refusals = [s for s in _ttm_skips(result) if "current period 2025-01-01..2025-06-30" in s]
        self.assertEqual(len(refusals), 2, _ttm_skips(result))  # one attempt per current figure, both refused
        self.assertTrue(all("visible figures disagree [('current period', [520.0, 999.0])]" in s for s in refusals), refusals)


class PeriodCompatibilityTests(unittest.TestCase):
    def test_a_missing_prior_comparable_period_is_recorded(self) -> None:
        facts = [f for f in _history() if not (f["start"] == "2024-01-01" and f["end"] == "2024-06-30")]
        result, ttm, _ = _run({TOTAL: facts})
        self.assertNotIn(utc(2025, 6, 30), ttm)
        self.assertTrue(any("no prior comparable period starting '2024-01-01'" in s for s in _ttm_skips(result)))

    def test_two_annual_periods_ending_the_same_day_are_incoherent(self) -> None:
        result, ttm, _ = _run({TOTAL: _history(_f("2024-01-02", "2024-12-31", 1000, K24))})
        self.assertEqual(ttm, {})
        self.assertTrue(any("more than one annual period" in s for s in _ttm_skips(result)), _ttm_skips(result))

    def test_inputs_never_mix_concepts(self) -> None:
        split = {
            TOTAL: [_f("2024-01-01", "2024-12-31", 1000, K24)],
            CONTRACT: [_f("2024-01-01", "2024-06-30", 480, Q225), _f("2025-01-01", "2025-06-30", 520, Q225)],
        }
        result, ttm, _ = _run(split)
        self.assertEqual(ttm, {})
        self.assertTrue(any("RevenueFromContract" in s and "no annual figure" in s for s in _ttm_skips(result)))

    def test_share_counts_are_never_ttmd(self) -> None:
        shares = ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding")
        result, _, _ = _run({shares: [
            _f("2024-01-01", "2024-12-31", 40, K24), _f("2025-01-01", "2025-06-30", 41, Q225),
            _f("2024-01-01", "2024-06-30", 39, Q225), _f("2025-04-01", "2025-06-30", 42, Q225),
        ]})
        self.assertFalse(any("TTM" in o.metric_id for o in result.observations))
        self.assertEqual(_ttm_skips(result), [])


class SnapshotGuardTests(unittest.TestCase):
    def test_the_reverse_dcf_refuses_a_ttm_snapshot_until_a_proxy_rule_is_approved(self) -> None:
        _, _, bundle = _run({TOTAL: _history()})
        add_metric(bundle, "SH-Q", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", "TTMCO", 100_000_000.0,
                   effective_at=utc(2025, 9, 30), publicly_available_at=ACCEPTED_AT[Q325])
        add_metric(bundle, "ND-Q", "NET_DEBT", "TTMCO", 0.0, effective_at=utc(2025, 9, 30),
                   publicly_available_at=ACCEPTED_AT[Q325])
        add_price(bundle, "P-TTMCO", "TTMCO", dt.date(2025, 12, 1), 20.0, publicly_available_at=utc(2025, 12, 1, 21))
        gap = bundle["engine"].evaluate(
            company_id="TTMCO", security_id="TTMCO", as_of=utc(2025, 12, 2),
            assumptions=ReverseDCFAssumptions(
                target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
                forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
                revenue_metric_id=REVENUE_TTM_METRIC_ID, diluted_shares_metric_id="DILUTED_SHARES_OUTSTANDING_QUARTERLY",
            ),
        )
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIn("K12", gap.uncertainty.notes)

    def test_the_guard_names_the_metric_market_data_derives(self) -> None:
        self.assertEqual(reverse_dcf._TTM_REVENUE_METRIC_ID, market_data.REVENUE_TTM_METRIC_ID)


if __name__ == "__main__":
    unittest.main()
