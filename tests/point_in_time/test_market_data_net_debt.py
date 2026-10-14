"""S0b-5: NET_DEBT is derived only from a COMPLETE, cross-checked
representation of total debt (quality-first allocation RFC, owner
decisions D13 item 5 and U9).

Defects in the first-match triad on `master`, each reproduced below:
- `LongTermDebtNoncurrent + ShortTermBorrowings - cash` was accepted.
  Current maturities of long-term debt were silently omitted, so debt was
  understated.
- `LongTermDebt + DebtCurrent - cash` was accepted. Whenever
  `LongTermDebt` includes current maturities (the usual us-gaap
  calculation), they were counted twice.
- `LongTermDebt` facts were stored under LONG_TERM_DEBT_NONCURRENT, and
  `ShortTermBorrowings` under DEBT_CURRENT: different quantities under one
  name.
- A combined debt total was never used.

The excluded `f944a77`/`50a071c` lineage was re-reviewed and NOT re-landed
as written. Its additive union of overlapping concepts carried a
double-count risk that the companyconcept API (no calculation
relationships) cannot rule out.

N2 (owner approval 2026-10-13): each fixture fact carries its SEC `filed`
date, so a variant's availability is its accession's acceptance (N2-D).
Without one, availability takes the latest plausible bound
(`test_net_debt_n2_producer.py`). Two values reported for one concept,
filing and date are two stored variants that P0 refuses to derive from.

All facts are SYNTHETIC, SEC-response-shaped fixtures for one invented
filer. They are not market evidence.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.orchestration import daily_input_acquisition
from investment_engine.point_in_time.market_data import (
    CASH_CONCEPTS,
    CURRENT_DEBT_CONCEPTS,
    DEBT_COMPONENT_METRIC_IDS,
    LONG_TERM_DEBT_CONCEPTS,
    TOTAL_DEBT_CONCEPTS,
    metric_observations_from_xbrl_facts,
)
from tests.expectations.fixtures import new_engine_bundle


def utc(year: int, month: int, day: int, hour: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, tzinfo=dt.timezone.utc)


ACCN = "0008888-26-000003"
ACCEPTED_AT = {ACCN: utc(2026, 2, 20, 21)}
END = "2025-12-31"
FILED = "2026-02-20"  # the filing date SEC reports with each fact; not after any acceptance used here


def _instant(value: float, accn: str = ACCN, end: str = END) -> dict:
    return {"units": {"USD": [{"end": end, "val": value, "accn": accn, "filed": FILED}]}}


def _concepts(**values) -> dict:
    return {("us-gaap", name): _instant(v) for name, v in values.items()}


def _run(concept_responses, bundle=None, recorded_at=utc(2026, 9, 1), accepted_at=ACCEPTED_AT):
    bundle = bundle or new_engine_bundle()
    result = metric_observations_from_xbrl_facts(
        company_id="DEBTCO", cik=8888, concept_responses=concept_responses, filing_accepted_at=accepted_at,
        documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id="run-s0b5",
        methodology_version="phase4-methodology-v0", ingested_at=recorded_at, recorded_at=recorded_at,
    )
    net_debt = [o for o in result.observations if o.metric_id == "NET_DEBT"]
    return result, net_debt, bundle


class CompleteRepresentationTests(unittest.TestCase):
    def test_r2_noncurrent_plus_debt_current(self) -> None:
        _, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual([o.reported_value for o in net_debt], [600.0])
        self.assertIn("R2_NONCURRENT_PLUS_DEBT_CURRENT", net_debt[0].derivation.formula)

    def test_r1_a_combined_total_alone_is_never_the_sole_basis(self) -> None:
        # N1′ (owner authorization 2026-10-12): this test previously pinned a
        # standalone combined total as a complete representation (net debt 750).
        # A combined total is now never the sole basis for net debt; the
        # components stay stored as their own FACTs.
        result, net_debt, bundle = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=900, CashAndCashEquivalentsAtCarryingValue=150))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("combined total uncorroborated" in s for s in result.skipped), result.skipped)
        repo, as_of = bundle["metric_observations"], utc(2030, 1, 1)
        self.assertEqual([o.reported_value for o in repo.research_as_of("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", "DEBTCO", as_of)], [900.0])
        self.assertEqual([o.reported_value for o in repo.research_as_of("CASH_AND_EQUIVALENTS", "DEBTCO", as_of)], [150.0])

    def test_r3_includes_current_maturities_alongside_short_term_borrowings(self) -> None:
        _, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, LongTermDebtCurrent=60, ShortTermBorrowings=40,
                                        CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual([o.reported_value for o in net_debt], [600.0])
        self.assertEqual(len(net_debt[0].derivation.input_observation_ids), 4)

    def test_agreeing_representations_cross_validate(self) -> None:
        _, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, LongTermDebtCurrent=60,
                                        ShortTermBorrowings=40, LongTermDebt=760,
                                        CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual([o.reported_value for o in net_debt], [600.0])
        self.assertIn("agrees with R3", net_debt[0].derivation.formula)
        self.assertIn("cross-check passed", net_debt[0].derivation.formula)


class MasterDefectTests(unittest.TestCase):
    def test_noncurrent_plus_short_term_borrowings_alone_is_incomplete_never_understated(self) -> None:
        result, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, ShortTermBorrowings=40,
                                             CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("no complete debt representation" in s for s in result.skipped), result.skipped)

    def test_long_term_debt_plus_debt_current_is_never_double_counted(self) -> None:
        result, net_debt, _ = _run(_concepts(LongTermDebt=760, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("no complete debt representation" in s for s in result.skipped), result.skipped)

    def test_each_concept_is_stored_under_its_own_metric_id(self) -> None:
        _, _, bundle = _run(_concepts(LongTermDebt=760, ShortTermBorrowings=40,
                                      CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations=210))
        repo, as_of = bundle["metric_observations"], utc(2030, 1, 1)
        self.assertEqual([o.reported_value for o in repo.research_as_of("LONG_TERM_DEBT", "DEBTCO", as_of)], [760.0])
        self.assertEqual([o.reported_value for o in repo.research_as_of("SHORT_TERM_BORROWINGS", "DEBTCO", as_of)], [40.0])
        self.assertEqual(repo.research_as_of("LONG_TERM_DEBT_NONCURRENT", "DEBTCO", as_of), ())
        self.assertEqual(repo.research_as_of("DEBT_CURRENT", "DEBTCO", as_of), ())
        self.assertEqual(repo.research_as_of("CASH_AND_EQUIVALENTS", "DEBTCO", as_of), ())


class ConflictTests(unittest.TestCase):
    def test_disagreeing_complete_representations_produce_no_net_debt(self) -> None:
        result, net_debt, _ = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=950, LongTermDebtNoncurrent=700,
                                             DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("conflicting debt representations" in s for s in result.skipped), result.skipped)

    def test_a_long_term_debt_total_that_fails_its_cross_check_blocks_the_period(self) -> None:
        result, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, LongTermDebtCurrent=60, ShortTermBorrowings=40,
                                             LongTermDebt=900, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("conflicting debt representations" in s for s in result.skipped), result.skipped)

    def test_an_inconsistent_duplicate_within_one_filing_is_recorded_and_unusable(self) -> None:
        # N2: the two values are two variants, each stored as its own claim; P0 refuses to choose between them.
        responses = _concepts(LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200)
        responses[("us-gaap", "DebtCurrent")] = {"units": {"USD": [
            {"end": END, "val": 100, "accn": ACCN, "filed": FILED}, {"end": END, "val": 999, "accn": ACCN, "filed": FILED},
        ]}}
        result, net_debt, bundle = _run(responses)
        self.assertEqual(net_debt, [])
        self.assertTrue(any("inconsistent component values ['DEBT_CURRENT']" in s for s in result.skipped), result.skipped)
        stored = bundle["metric_observations"].research_as_of("DEBT_CURRENT", "DEBTCO", utc(2030, 1, 1))
        self.assertEqual(sorted(o.reported_value for o in stored), [100.0, 999.0])

    def test_an_inconsistent_component_blocks_the_period_even_when_another_representation_is_complete(self) -> None:
        responses = _concepts(LongTermDebtNoncurrent=700, LongTermDebtCurrent=60, ShortTermBorrowings=40,
                              CashAndCashEquivalentsAtCarryingValue=200)
        responses[("us-gaap", "DebtCurrent")] = {"units": {"USD": [
            {"end": END, "val": 100, "accn": ACCN, "filed": FILED}, {"end": END, "val": 999, "accn": ACCN, "filed": FILED},
        ]}}
        result, net_debt, _ = _run(responses)
        self.assertEqual(net_debt, [])
        self.assertTrue(any(s.startswith("NET_DEBT:") and "inconsistent component values ['DEBT_CURRENT']" in s
                            for s in result.skipped), result.skipped)


class CashAndMissingDataTests(unittest.TestCase):
    def test_unrestricted_cash_takes_priority_and_is_never_summed(self) -> None:
        _, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100,
                                        CashAndCashEquivalentsAtCarryingValue=200,
                                        CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations=260))
        self.assertEqual([o.reported_value for o in net_debt], [600.0])
        self.assertIn("cash_and_equivalents [", net_debt[0].derivation.formula)

    def test_restricted_cash_inclusive_figures_are_never_used(self) -> None:
        result, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100,
                                             CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents=260))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("no unrestricted cash concept" in s for s in result.skipped), result.skipped)

    def test_missing_debt_is_never_zero_and_the_reason_is_recorded(self) -> None:
        result, net_debt, _ = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("reported cash but no debt concept" in s and "never assumed to be zero" in s
                            for s in result.skipped), result.skipped)

    def test_components_from_different_filings_never_combine(self) -> None:
        responses = {
            ("us-gaap", "LongTermDebtNoncurrent"): _instant(700),
            ("us-gaap", "DebtCurrent"): _instant(100, accn="0008888-26-000099"),
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): _instant(200),
        }
        result, net_debt, _ = _run(responses, accepted_at={**ACCEPTED_AT, "0008888-26-000099": utc(2026, 3, 1, 21)})
        self.assertEqual(net_debt, [])
        self.assertTrue(any("no complete debt representation" in s for s in result.skipped), result.skipped)


class RecordedStateTests(unittest.TestCase):
    def test_a_component_recorded_by_an_earlier_run_completes_a_later_derivation(self) -> None:
        first, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100), recorded_at=utc(2026, 9, 1))
        self.assertEqual(net_debt, [])
        _, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                              bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual([o.reported_value for o in net_debt], [600.0])
        repo = bundle["metric_observations"]
        self.assertEqual(repo.operational_replay_as_of("NET_DEBT", "DEBTCO", utc(2026, 9, 1, 12)), ())
        self.assertEqual(len(repo.operational_replay_as_of("NET_DEBT", "DEBTCO", utc(2026, 9, 2, 12))), 1)

    def test_a_replay_writes_nothing_new(self) -> None:
        responses = _concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200)
        _, _, bundle = _run(responses)
        second, net_debt, _ = _run(responses, bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(second.observations, ())
        self.assertEqual(len(bundle["metric_observations"].research_as_of("NET_DEBT", "DEBTCO", utc(2030, 1, 1))), 1)

    def test_concepts_used_names_every_representation_actually_derived(self) -> None:
        # N1′: this test previously derived the 2024-12-31 figure from a
        # standalone combined total. That period now carries a complete R3
        # representation; the combined total agrees with it as a same-filing
        # consistency check and is never named as a basis.
        def two_dates(at_2024: float, at_end: float) -> dict:
            return {"units": {"USD": [{"end": "2024-12-31", "val": at_2024, "accn": ACCN, "filed": FILED},
                                      {"end": END, "val": at_end, "accn": ACCN, "filed": FILED}]}}

        responses = {
            ("us-gaap", "DebtLongtermAndShorttermCombinedAmount"): _instant(900, end="2024-12-31"),
            ("us-gaap", "LongTermDebtNoncurrent"): two_dates(760, 700),
            ("us-gaap", "LongTermDebtCurrent"): _instant(60, end="2024-12-31"),
            ("us-gaap", "ShortTermBorrowings"): _instant(80, end="2024-12-31"),
            ("us-gaap", "DebtCurrent"): _instant(100),
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): two_dates(150, 200),
        }
        result, net_debt, _ = _run(responses)
        self.assertEqual(sorted(o.reported_value for o in net_debt), [600.0, 750.0])
        used = result.concepts_used["NET_DEBT"].split(" | ")
        self.assertEqual(len(used), 2)
        self.assertTrue(any("R2_NONCURRENT_PLUS_DEBT_CURRENT" in u for u in used)
                        and any("R3_NONCURRENT_PLUS_CURRENT_MATURITIES_PLUS_SHORT_TERM" in u for u in used))
        self.assertFalse(any("[R1_COMBINED_TOTAL]" in u for u in used))
        (r3,) = [o for o in net_debt if o.reported_value == 750.0]
        self.assertIn("same-filing consistency check passed: R1_COMBINED_TOTAL", r3.derivation.formula)


class ConceptFetchCoverageTests(unittest.TestCase):
    def test_every_concept_the_derivation_reads_is_in_a_family_and_fetched_by_live_acquisition(self) -> None:
        families = (*LONG_TERM_DEBT_CONCEPTS, *CURRENT_DEBT_CONCEPTS, *TOTAL_DEBT_CONCEPTS, *CASH_CONCEPTS)
        self.assertEqual(set(DEBT_COMPONENT_METRIC_IDS), set(families))
        self.assertLessEqual(set(DEBT_COMPONENT_METRIC_IDS), set(daily_input_acquisition._ALL_XBRL_CONCEPTS))
        self.assertEqual(len(set(DEBT_COMPONENT_METRIC_IDS.values())), len(DEBT_COMPONENT_METRIC_IDS))


if __name__ == "__main__":
    unittest.main()
