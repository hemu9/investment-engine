"""Net-debt contract, producer side: N1′ and P0 (owner authorization 2026-10-12;
docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §11; acceptance tests P1-P12 in
docs/S0_NET_DEBT_R1_IMPLEMENTATION.md §5).

- N1′: a combined total is never the sole basis for net debt. The basis is a complete component representation,
  and a combined total that is also complete must agree with it (a same-filing consistency check).
- P0: each (filing, date) a run touches is derived from the current evidence plus the eligible components
  already stored for the same company, filing document and date, read under OPERATIONAL_REPLAY_AS_OF at the
  run's own `recorded_at`. An existing derived id is a replay only if it is the same derivation.
- C09 is a known limitation (N2 deferred): a later differing component value that the producer never stores
  cannot be recovered.

All facts are SYNTHETIC, SEC-response-shaped fixtures for one invented filer. They are not market evidence.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.metrics import MetricValueCategory
from tests.point_in_time.fixtures import make_derived_observation, make_document, make_fact_observation
from tests.point_in_time.test_market_data_net_debt import ACCN, END, _concepts, _instant, _run, utc

COMPANY = "DEBTCO"
NET_DEBT_ID = f"XBRL-8888-NET_DEBT-{ACCN}-{END}"
FILING_DOCUMENT_ID = f"SEC-XBRL-FILING-{ACCN}"
LATER = utc(2030, 1, 1)


def _visible(bundle, metric_id: str):
    return bundle["metric_observations"].research_as_of(metric_id, COMPANY, LATER)


def _stored_id(bundle, metric_id: str) -> str:
    (observation,) = _visible(bundle, metric_id)
    return observation.observation_id


class N1PrimeTests(unittest.TestCase):
    def test_p1_a_combined_total_alone_derives_nothing_and_its_components_stay_stored(self) -> None:
        result, net_debt, bundle = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=900, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertEqual(_visible(bundle, "NET_DEBT"), ())
        self.assertTrue(any("combined total uncorroborated" in s and "N1′" in s for s in result.skipped), result.skipped)
        self.assertEqual([o.reported_value for o in _visible(bundle, "DEBT_TOTAL_LONGTERM_AND_SHORTTERM")], [900.0])

    def test_p2_an_agreeing_combined_total_is_a_consistency_check_and_r2_is_the_basis(self) -> None:
        _, (net_debt,), bundle = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=800, LongTermDebtNoncurrent=700,
                                                DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt.reported_value, 600.0)
        self.assertIn("[R2_NONCURRENT_PLUS_DEBT_CURRENT]", net_debt.derivation.formula)
        self.assertIn("same-filing consistency check passed: R1_COMBINED_TOTAL agrees (not corroboration)",
                      net_debt.derivation.formula)
        self.assertEqual(
            set(net_debt.derivation.input_observation_ids),
            {_stored_id(bundle, m) for m in ("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT", "CASH_AND_EQUIVALENTS")},
        )

    def test_p3_a_disagreeing_combined_total_still_refuses(self) -> None:
        result, net_debt, _ = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=900, LongTermDebtNoncurrent=700,
                                             DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("conflicting debt representations" in s for s in result.skipped), result.skipped)

    def test_p4_component_representations_without_a_combined_total_are_unchanged(self) -> None:
        _, (net_debt,), _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, LongTermDebtCurrent=60,
                                           ShortTermBorrowings=40, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt.reported_value, 600.0)
        self.assertIn("[R2_NONCURRENT_PLUS_DEBT_CURRENT]; agrees with R3", net_debt.derivation.formula)
        self.assertNotIn("R1_COMBINED_TOTAL", net_debt.derivation.formula)


class P0EvidenceSetTests(unittest.TestCase):
    def test_p5_partial_ingestion_combined_total_first(self) -> None:
        first, net_debt, bundle = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=900, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])  # N1′: the combined total alone is never a basis
        second, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        # P0: the stored combined total (900) is part of the evidence set and disagrees with R2 (800).
        self.assertTrue(any("conflicting debt representations" in s and "R1_COMBINED_TOTAL" in s for s in second.skipped), second.skipped)
        self.assertEqual(_visible(bundle, "NET_DEBT"), ())

    def test_p6_partial_ingestion_components_first(self) -> None:
        _, (stored,), bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        second, net_debt, bundle = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=900, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("conflicting debt representations" in s for s in second.skipped), second.skipped)
        self.assertTrue(any(f"stored {NET_DEBT_ID!r} is not reproduced" in s for s in second.skipped), second.skipped)
        # The stored observation is never modified; consumer validation governs its use.
        (still,) = _visible(bundle, "NET_DEBT")
        self.assertIs(still, stored)
        self.assertEqual(still.reported_value, 600.0)

    def test_p7_identical_replay_writes_nothing_and_reports_nothing(self) -> None:
        responses = _concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200)
        _, _, bundle = _run(responses)
        second, net_debt, bundle = _run(responses, bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(second.observations, ())
        self.assertEqual(net_debt, [])
        self.assertFalse(any("not reproduced" in s for s in second.skipped), second.skipped)

    def test_p8_an_existing_same_id_derivation_with_other_inputs_is_not_a_replay(self) -> None:
        # A store populated by today's producer can hold a combined-total-basis NET_DEBT under the same id.
        _, _, bundle = _run(_concepts(DebtLongtermAndShorttermCombinedAmount=800, CashAndCashEquivalentsAtCarryingValue=200))
        legacy = make_derived_observation(
            NET_DEBT_ID, "NET_DEBT", COMPANY, 600.0, effective_at=utc(2025, 12, 31),
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            input_observation_ids=(_stored_id(bundle, "DEBT_TOTAL_LONGTERM_AND_SHORTTERM"), _stored_id(bundle, "CASH_AND_EQUIVALENTS")),
            formula="net_debt = debt_total_longterm_and_shortterm - cash_and_equivalents [R1_COMBINED_TOTAL]",
        )
        bundle["metric_observations"].add(legacy)
        second, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any(f"stored {NET_DEBT_ID!r} is not reproduced" in s and "R2_NONCURRENT_PLUS_DEBT_CURRENT" in s
                            for s in second.skipped), second.skipped)
        (still,) = _visible(bundle, "NET_DEBT")
        self.assertIs(still, legacy)

    def test_p9_a_component_recorded_after_the_run_is_not_evidence(self) -> None:
        # Run 0 records the filing document and cash; run A (recorded 2026-09-03) stores DebtCurrent; run B is a
        # replay performed at an EARLIER system time (2026-09-02). Under OPERATIONAL_REPLAY_AS_OF(2026-09-02) the
        # DebtCurrent recorded on 2026-09-03 is not yet recorded, so it cannot complete run B's representation.
        _, _, bundle = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200), recorded_at=utc(2026, 9, 1))
        _run(_concepts(DebtCurrent=100), bundle=bundle, recorded_at=utc(2026, 9, 3))
        late_run, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700), bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("no complete debt representation" in s for s in late_run.skipped), late_run.skipped)

    def test_p10_ineligible_stored_components_are_never_evidence(self) -> None:
        def run_with(stored_debt_current) -> list:
            _, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200))
            self.assertEqual(net_debt, [])  # incomplete on its own
            stored_debt_current(bundle)
            _, net_debt, bundle = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200), bundle=bundle, recorded_at=utc(2026, 9, 2))
            return net_debt

        def manual_fact(bundle, observation_id, *, company=COMPANY, source_id=FILING_DOCUMENT_ID, end=utc(2025, 12, 31), value=100.0):
            bundle["metric_observations"].add(make_fact_observation(
                observation_id, "DEBT_CURRENT", company, value, effective_at=end, publicly_available_at=utc(2026, 2, 20, 21),
                ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1), source_id=source_id))

        def other_document(bundle):
            bundle["documents"].add(make_document(
                "SEC-XBRL-FILING-0008888-26-000099", "another filing", source_type="SEC_XBRL_FILING",
                publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1)))
            manual_fact(bundle, "DC-OTHER-FILING", source_id="SEC-XBRL-FILING-0008888-26-000099")

        cases = {
            "another company": lambda b: manual_fact(b, "DC-OTHER-CO", company="OTHERCO"),
            "another filing document": other_document,
            "another date": lambda b: manual_fact(b, "DC-OTHER-DATE", end=utc(2024, 12, 31)),
            "a non-finite value": lambda b: manual_fact(b, "DC-NAN", value=float("nan")),
        }
        for label, add in cases.items():
            with self.subTest(label):
                self.assertEqual(run_with(add), [])
        # Control: an eligible stored DebtCurrent of the same company, filing and date does complete R2 (P12).
        self.assertEqual([o.reported_value for o in run_with(lambda b: manual_fact(b, "DC-ELIGIBLE"))], [600.0])

    def test_p10_a_stored_component_on_a_document_that_is_not_an_sec_filing_is_never_evidence(self) -> None:
        # The filing document id this producer uses already exists, but as another source type. The producer
        # binds its own facts to it as today, yet P0 never takes stored components from a non-SEC document.
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        bundle["documents"].add(make_document(
            FILING_DOCUMENT_ID, "not an SEC filing", source_type="PRESS_RELEASE",
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1)))
        bundle["metric_observations"].add(make_fact_observation(
            "DC-PRESS", "DEBT_CURRENT", COMPANY, 100.0, effective_at=utc(2025, 12, 31),
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            source_id=FILING_DOCUMENT_ID))
        result, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200),
                                   bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("no complete debt representation" in s for s in result.skipped), result.skipped)

    def test_p11_c09_a_later_inconsistent_value_is_never_stored_and_remains_a_known_limitation(self) -> None:
        # C09 (N2 deferred and unapproved): the producer refuses the period in the run that sees 750, but never
        # stores 750. The earlier NET_DEBT therefore stays, and no consumer rule can see the disagreement.
        _, (stored,), bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        second, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=750, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("inconsistent duplicate component(s)" in s for s in second.skipped), second.skipped)
        self.assertEqual([o.reported_value for o in _visible(bundle, "LONG_TERM_DEBT_NONCURRENT")], [700.0])
        (still,) = _visible(bundle, "NET_DEBT")
        self.assertIs(still, stored)

    def test_p12_later_components_complete_a_representation_across_runs(self) -> None:
        _, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200))
        self.assertEqual(net_debt, [])
        _, (net_debt,), bundle = _run(_concepts(DebtCurrent=100), bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt.reported_value, 600.0)
        self.assertEqual(net_debt.category, MetricValueCategory.DERIVED)
        self.assertEqual(net_debt.recorded_at, utc(2026, 9, 2))
        self.assertEqual(
            set(net_debt.derivation.input_observation_ids),
            {_stored_id(bundle, m) for m in ("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT", "CASH_AND_EQUIVALENTS")},
        )


if __name__ == "__main__":
    unittest.main()
