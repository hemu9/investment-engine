"""S0b-4: REVENUE is ingested from every concept in `REVENUE_CONCEPTS`
(quality-first allocation RFC, owner decisions D13 item 4 and U9).

The removed first-match pick committed to the first revenue concept with
ANY historical data. For Scotts Miracle-Gro (real data below), the legacy
`Revenues` tag stopped in FY2015, so its current
`RevenueFromContractWithCustomerExcludingAssessedTax` figures never reached
the repository at all.

Now every concept in the family is ingested, each fact under a
concept-named observation id. Agreement between concepts for one period
corroborates. Disagreement becomes a visible CONFLICTING_EVIDENCE
downstream, never resolved by list order, name or recency.

SMG values are real, trimmed SEC XBRL responses (see
tests/point_in_time/test_market_data.py). The "AGREECO" and "SPLITCO"
filers are SYNTHETIC; SPLITCO's shape follows the disagreement the
excluded commit f1fd472 recorded for a real filer (a total `Revenues`
figure and a much smaller contract-revenue figure for the same period).
Nothing here is market evidence.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus
from investment_engine.expectations.enums import TargetVariable
from investment_engine.expectations.reverse_dcf import ReverseDCFAssumptions
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.point_in_time.market_data import REVENUE_CONCEPTS, metric_observations_from_xbrl_facts
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle
from tests.point_in_time.test_market_data import (
    REAL_ACCEPTED_AT,
    REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
    REAL_SMG_REVENUES_STALE_RESPONSE,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


TOTAL = ("us-gaap", "Revenues")
CONTRACT = ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax")
ACCN = "0007777-26-000001"
SYNTHETIC_ACCEPTED_AT = {ACCN: utc(2026, 2, 20, 21)}


def _ingest(bundle, company_id, cik, concept_responses, accepted_at):
    return metric_observations_from_xbrl_facts(
        company_id=company_id, cik=cik, concept_responses=concept_responses, filing_accepted_at=accepted_at,
        documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id="run-s0b4",
        methodology_version="phase4-methodology-v0", ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
    )


def _smg(order):
    responses = {TOTAL: REAL_SMG_REVENUES_STALE_RESPONSE, CONTRACT: REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE}
    return {pair: responses[pair] for pair in order}


def _both_concepts_same_period(total_value, contract_value):
    return {
        TOTAL: {"units": {"USD": [{"start": "2025-01-01", "end": "2025-12-31", "val": total_value, "accn": ACCN}]}},
        CONTRACT: {"units": {"USD": [{"start": "2025-01-01", "end": "2025-12-31", "val": contract_value, "accn": ACCN}]}},
    }


def _evaluate_with_coherent_shares_and_net_debt(bundle, company_id):
    add_metric(bundle, f"SH-{company_id}", "DILUTED_SHARES_OUTSTANDING", company_id, 100_000_000.0,
               effective_at=utc(2025, 12, 31), publicly_available_at=utc(2026, 2, 20, 21))
    add_metric(bundle, f"ND-{company_id}", "NET_DEBT", company_id, 50.0,
               effective_at=utc(2025, 12, 31), publicly_available_at=utc(2026, 2, 20, 21))
    add_price(bundle, f"P-{company_id}", company_id, dt.date(2026, 9, 1), 30.0, publicly_available_at=utc(2026, 9, 1, 21))
    return bundle["engine"].evaluate(
        company_id=company_id, security_id=company_id, as_of=utc(2026, 9, 2),
        assumptions=ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
            forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        ),
    )


class RealConceptTransitionTests(unittest.TestCase):
    def test_a_legacy_tag_no_longer_hides_its_successors_current_data(self) -> None:
        bundle = new_engine_bundle()
        result = _ingest(bundle, "SMG", 825542, _smg((TOTAL, CONTRACT)), REAL_ACCEPTED_AT)
        revenue = bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2030, 1, 1))
        self.assertEqual(sorted(o.reported_value for o in revenue), [3016500000.0, 3413100000.0])
        by_value = {o.reported_value: o for o in revenue}
        self.assertEqual(by_value[3016500000.0].publicly_available_at, utc(2015, 11, 24, 21, 15, 21))
        self.assertEqual(by_value[3413100000.0].publicly_available_at, utc(2025, 11, 25, 21, 57, 4))
        # Annual-period RFC stage 1: the concept is read from the verified period identity's typed
        # source fields, never from the observation id (variant ids name no concept).
        record = bundle["period_identities"].get(by_value[3413100000.0].observation_id, utc(2030, 1, 1), AsOfMode.RESEARCH)
        self.assertEqual((record.source_taxonomy, record.source_concept), CONTRACT)
        self.assertEqual(set(result.concepts_used["REVENUE"].split(" + ")),
                         {"us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"})

    def test_the_successor_is_invisible_before_its_own_filing_was_public(self) -> None:
        bundle = new_engine_bundle()
        _ingest(bundle, "SMG", 825542, _smg((TOTAL, CONTRACT)), REAL_ACCEPTED_AT)
        before = bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2025, 11, 25, 21, 57, 3))
        self.assertEqual([o.reported_value for o in before], [3016500000.0])

    def test_ingestion_does_not_depend_on_concept_or_mapping_order(self) -> None:
        results = []
        for order in ((TOTAL, CONTRACT), (CONTRACT, TOTAL)):
            bundle = new_engine_bundle()
            _ingest(bundle, "SMG", 825542, _smg(order), REAL_ACCEPTED_AT)
            results.append(sorted((o.observation_id, o.reported_value)
                                  for o in bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2030, 1, 1))))
        self.assertEqual(results[0], results[1])
        self.assertEqual(REVENUE_CONCEPTS, (TOTAL, CONTRACT))


class SamePeriodTwoConceptTests(unittest.TestCase):
    def test_two_concepts_in_one_filing_and_period_never_collide_into_one_observation(self) -> None:
        bundle = new_engine_bundle()
        _ingest(bundle, "SPLITCO", 7777, _both_concepts_same_period(3_737_000, 700_000), SYNTHETIC_ACCEPTED_AT)
        revenue = bundle["metric_observations"].research_as_of("REVENUE", "SPLITCO", utc(2030, 1, 1))
        self.assertEqual(len({o.observation_id for o in revenue}), 2)
        self.assertEqual(sorted(o.reported_value for o in revenue), [700_000.0, 3_737_000.0])

    def test_agreeing_concepts_corroborate_and_do_not_create_a_conflict(self) -> None:
        bundle = new_engine_bundle()
        _ingest(bundle, "AGREECO", 7777, _both_concepts_same_period(1_000_000_000, 1_000_000_000), SYNTHETIC_ACCEPTED_AT)
        gap = _evaluate_with_coherent_shares_and_net_debt(bundle, "AGREECO")
        self.assertIs(gap.gap_status, GapStatus.SOLVED)

    def test_disagreeing_concepts_surface_as_conflicting_evidence_never_a_guessed_choice(self) -> None:
        bundle = new_engine_bundle()
        _ingest(bundle, "SPLITCO", 7777, _both_concepts_same_period(3_737_000, 700_000), SYNTHETIC_ACCEPTED_AT)
        gap = _evaluate_with_coherent_shares_and_net_debt(bundle, "SPLITCO")
        self.assertIs(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertEqual(sum("REVENUE" in e for e in gap.evidence), 2)

    def test_quarterly_and_annual_routing_applies_to_every_concept(self) -> None:
        bundle = new_engine_bundle()
        _ingest(bundle, "SPLITCO", 7777, {
            CONTRACT: {"units": {"USD": [
                {"start": "2025-01-01", "end": "2025-12-31", "val": 4_000, "accn": ACCN},
                {"start": "2025-10-01", "end": "2025-12-31", "val": 1_100, "accn": ACCN},
                {"start": "2025-07-01", "end": "2025-12-31", "val": 2_100, "accn": ACCN},
            ]}},
        }, SYNTHETIC_ACCEPTED_AT)
        annual = bundle["metric_observations"].research_as_of("REVENUE", "SPLITCO", utc(2030, 1, 1))
        quarterly = bundle["metric_observations"].research_as_of("REVENUE_QUARTERLY", "SPLITCO", utc(2030, 1, 1))
        self.assertEqual([o.reported_value for o in annual], [4_000.0])
        self.assertEqual([o.reported_value for o in quarterly], [1_100.0])


if __name__ == "__main__":
    unittest.main()
