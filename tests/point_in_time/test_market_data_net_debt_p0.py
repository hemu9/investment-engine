"""Net-debt contract, producer side: N1′ and P0 (owner authorization 2026-10-12;
docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §11; acceptance tests P1-P12 in
docs/S0_NET_DEBT_R1_IMPLEMENTATION.md §5).

- N1′: a combined total is never the sole basis for net debt. The basis is a complete component representation,
  and a combined total that is also complete must agree with it (a same-filing consistency check).
- P0: each (filing, date) a run touches is derived from the current evidence plus the eligible components
  already stored for the same company, filing document and date, read under OPERATIONAL_REPLAY_AS_OF at the
  run's own `recorded_at`. An existing derived id is a replay only if it is the same derivation.
- C09 was a known limitation while N2 was deferred. N2 (owner approval 2026-10-13) closes it for values some run
  received: a later differing value is stored as its own variant (P11, revised). Tests whose premise was the
  pre-N2 instant id (one shared id per concept, filing and date, its replay path and its same-id "inconsistent
  duplicate" refusal) are revised to N2's variant identity; their eligibility checks are unchanged.

All facts are SYNTHETIC, SEC-response-shaped fixtures for one invented filer. They are not market evidence.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.point_in_time.net_debt_variants import instant_variant_key
from investment_engine.point_in_time.period_identity import fact_observation_id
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
        # binds its own facts to it as today, yet P0 takes no evidence from a non-SEC document: neither the stored
        # component nor the current responses (owner review of #32: eligibility applies to the whole evidence set).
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
        self.assertTrue(any("not a visible SEC filing document" in s and "FILING_DOCUMENT_NOT_SEC" in s
                            for s in result.skipped), result.skipped)

    def test_p11_c09_a_later_differing_value_is_stored_and_refuses_the_date(self) -> None:
        # Revised for N2 (owner approval 2026-10-13). Before N2 this pinned C09: the run that saw 750 refused the
        # period but never stored 750, so no consumer rule could see the disagreement. N2 stores 750 as its own
        # variant, so C09 is closed for values some run received. The earlier NET_DEBT is left unchanged, and its use
        # is governed by consumer validation (C1), which now sees both claims.
        _, (stored,), bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200))
        second, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=750, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("inconsistent component values ['LONG_TERM_DEBT_NONCURRENT']" in s for s in second.skipped),
                        second.skipped)
        self.assertTrue(any(f"stored {NET_DEBT_ID!r} is not reproduced" in s for s in second.skipped), second.skipped)
        self.assertEqual(sorted(o.reported_value for o in _visible(bundle, "LONG_TERM_DEBT_NONCURRENT")), [700.0, 750.0])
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


# ---------------------------------------------------------------------------------------------------------------
# Owner review of #32 (2026-10-12): regressions reproducing each reported gap. Added before the repair as
# expected failures (271b067); they pass with it.
# ---------------------------------------------------------------------------------------------------------------

# The pre-N2 instant id of DebtCurrent at this filing and date: one id per concept, filing and date, whatever the
# value. N2 never writes it; a store may still hold it (a legacy record).
DEBT_CURRENT_FACT_ID = f"XBRL-8888-DEBT_CURRENT-{ACCN}-INSTANT-{END}"
# N2's variant id of DebtCurrent 100 USD at this filing and date.
DEBT_CURRENT_100_VARIANT_ID = fact_observation_id(8888, "DEBT_CURRENT", instant_variant_key(
    taxonomy="us-gaap", concept="DebtCurrent", unit="USD", end=END, accn=ACCN, val_token="100"))
OTHER_FILING_DOCUMENT_ID = "SEC-XBRL-FILING-0008888-26-000099"


def _sec_document(bundle, document_version_id: str = FILING_DOCUMENT_ID, *, recorded_at=utc(2026, 9, 1),
                  source_id=None) -> None:
    bundle["documents"].add(make_document(
        document_version_id, f"SEC filing {document_version_id}", source_id=source_id, source_type="SEC_XBRL_FILING",
        publicly_available_at=utc(2026, 2, 20, 21), ingested_at=recorded_at, recorded_at=recorded_at))


def _tie(bundle, claim_id: str, metric_id: str, *, end, source_id: str, recorded_at, value: float = 100.0) -> None:
    """Two versions of one observation lineage (same metric, company, period, category and claim id) with identical
    timestamps: a genuine revision tie under the shared resolver, in both point-in-time modes."""
    for suffix in ("A", "B"):
        bundle["metric_observations"].add(make_fact_observation(
            f"{claim_id}-{suffix}", metric_id, COMPANY, value, effective_at=end,
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=recorded_at, recorded_at=recorded_at,
            source_id=source_id, claim_id=claim_id))


def _tied_documents(bundle, source_id: str, *, recorded_at, source_type: str = "PRESS_RELEASE",
                    first_version_id=None) -> None:
    """Two versions of one document lineage with identical timestamps: a genuine revision tie in both modes."""
    for version_id in (first_version_id or f"{source_id}-v1", f"{source_id}-v2"):
        bundle["documents"].add(make_document(
            version_id, f"tied version {version_id}", source_id=source_id, source_type=source_type,
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=recorded_at, recorded_at=recorded_at))


class ReviewGap1EligibilityTests(unittest.TestCase):
    """Gap 1: P0 eligibility applies to the ENTIRE evidence set. Current-response observations, new or reused through
    the replay path, pass the same company, filing-binding, source-type, period, finite-value and
    operational-visibility checks as stored components. Instant FACT ingestion and stored records are unchanged."""

    def test_g1_a_a_future_record_repeated_in_the_current_response_is_excluded(self) -> None:
        # Cash recorded 2026-09-01; DebtCurrent recorded 2026-09-03; a 2026-09-02 run REPEATS DebtCurrent alongside
        # new noncurrent debt. The repeated fact reuses the 09-03 record, which a 09-02 run cannot yet see.
        _, _, bundle = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200), recorded_at=utc(2026, 9, 1))
        _run(_concepts(DebtCurrent=100), bundle=bundle, recorded_at=utc(2026, 9, 3))
        late, net_debt, bundle = _run(_concepts(DebtCurrent=100, LongTermDebtNoncurrent=700), bundle=bundle,
                                      recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertEqual(_visible(bundle, "NET_DEBT"), ())
        self.assertTrue(any(DEBT_CURRENT_100_VARIANT_ID in s and "NOT_VISIBLE_AT_THIS_RUN" in s for s in late.skipped),
                        late.skipped)
        self.assertTrue(any("no complete debt representation" in s for s in late.skipped), late.skipped)

    def test_g1_a_boundary_a_record_at_exactly_the_runs_recorded_at_is_visible(self) -> None:
        # The shared resolver is inclusive: a reused record from the same system time is evidence.
        _, _, bundle = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200, DebtCurrent=100), recorded_at=utc(2026, 9, 2))
        _, (net_debt,), bundle = _run(_concepts(DebtCurrent=100, LongTermDebtNoncurrent=700), bundle=bundle,
                                      recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt.reported_value, 600.0)

    def test_g1_a_control_an_earlier_record_repeated_in_the_current_response_is_used(self) -> None:
        _, _, bundle = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200, DebtCurrent=100), recorded_at=utc(2026, 9, 1))
        _, (net_debt,), bundle = _run(_concepts(DebtCurrent=100, LongTermDebtNoncurrent=700), bundle=bundle,
                                      recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt.reported_value, 600.0)
        self.assertIn(DEBT_CURRENT_100_VARIANT_ID, net_debt.derivation.input_observation_ids)

    def test_g1_b_current_components_on_a_non_sec_filing_document_derive_nothing(self) -> None:
        # A pre-existing PRESS_RELEASE document under the expected filing-document id; every R2 component is
        # supplied in the current response.
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        bundle["documents"].add(make_document(
            FILING_DOCUMENT_ID, "not an SEC filing", source_type="PRESS_RELEASE",
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1)))
        result, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertEqual(_visible(bundle, "NET_DEBT"), ())
        self.assertTrue(any("not a visible SEC filing document" in s and "FILING_DOCUMENT_NOT_SEC" in s
                            for s in result.skipped), result.skipped)
        # Instant FACT ingestion itself is unchanged: the components are stored as before.
        self.assertEqual([o.reported_value for o in _visible(bundle, "LONG_TERM_DEBT_NONCURRENT")], [700.0])

    def test_g1_b_current_components_on_a_superseded_filing_document_version_derive_nothing(self) -> None:
        # The filing-document version the producer binds to is no longer its lineage's current version at this run.
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _sec_document(bundle)
        _sec_document(bundle, f"{FILING_DOCUMENT_ID}-v2", source_id=FILING_DOCUMENT_ID, recorded_at=utc(2026, 9, 1, 12))
        result, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                        bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("FILING_DOCUMENT_NOT_VISIBLE_AT_THIS_RUN" in s for s in result.skipped), result.skipped)

    def test_g1_c_non_finite_current_components_are_excluded(self) -> None:
        # Revised for N2-B (owner approval 2026-10-13): stage 1's value rule now covers these instants, so a
        # non-finite value is refused with a typed skip and never written. Before N2 it was stored and excluded here.
        for value in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=value):
                result, net_debt, bundle = _run(_concepts(LongTermDebtNoncurrent=value, DebtCurrent=100,
                                                          CashAndCashEquivalentsAtCarryingValue=200))
                self.assertEqual(net_debt, [])
                self.assertEqual(_visible(bundle, "NET_DEBT"), ())
                self.assertTrue(any("refused (NON_FINITE_VALUE)" in s for s in result.skipped), result.skipped)
                self.assertTrue(any("no complete debt representation" in s for s in result.skipped), result.skipped)
                self.assertEqual(_visible(bundle, "LONG_TERM_DEBT_NONCURRENT"), ())  # never written

    def test_g1_c_a_non_finite_stored_component_of_the_filing_is_named_with_its_reason(self) -> None:
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _sec_document(bundle)
        bundle["metric_observations"].add(make_fact_observation(
            "DC-NAN", "DEBT_CURRENT", COMPANY, float("nan"), effective_at=utc(2025, 12, 31),
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            source_id=FILING_DOCUMENT_ID))
        result, net_debt, _ = _run(_concepts(LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200),
                                   bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("DC-NAN (DEBT_CURRENT: NON_FINITE_VALUE)" in s for s in result.skipped), result.skipped)

    def test_g1_control_an_inconsistent_duplicate_still_blocks_when_the_stored_fact_is_not_eligible(self) -> None:
        # Revised for N2 (owner approval 2026-10-13). Before N2 the 09-02 response's DebtCurrent (150) and the fact
        # recorded on 09-03 (100) shared one id, a same-id "inconsistent duplicate" that blocked the date. Under N2
        # they are two variants. The 09-02 run stores 150 as its own claim; the 100 recorded later is not visible to
        # it and is never its evidence. The date is still refused: with 150, R2 (850) and R3 (800) disagree. A run
        # after both were recorded sees both claims and refuses them as inconsistent component values.
        _, _, bundle = _run(_concepts(CashAndCashEquivalentsAtCarryingValue=200), recorded_at=utc(2026, 9, 1))
        _run(_concepts(DebtCurrent=100), bundle=bundle, recorded_at=utc(2026, 9, 3))
        late, net_debt, bundle = _run(_concepts(DebtCurrent=150, LongTermDebtNoncurrent=700, LongTermDebtCurrent=60,
                                                ShortTermBorrowings=40), bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("conflicting debt representations" in s for s in late.skipped), late.skipped)
        self.assertEqual(sorted(o.reported_value for o in _visible(bundle, "DEBT_CURRENT")), [100.0, 150.0])
        after, net_debt, _ = _run(_concepts(DebtCurrent=150), bundle=bundle, recorded_at=utc(2026, 9, 4))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("inconsistent component values ['DEBT_CURRENT']" in s for s in after.skipped), after.skipped)

    def test_g1_d_each_check_applies_to_an_observation_reused_through_the_replay_path(self) -> None:
        # Revised for N2 (owner approval 2026-10-13). Before N2 an observation stored under the producer's own
        # (pre-N2) fact id was reused through a replay path whenever the current response repeated the fact. N2
        # writes the current fact as its own variant and has no such path, so a record under the old id is evidence
        # only through the stored-components read (this company, filing document and date) and only if eligible.
        # None of these defective records is evidence, and the current variants derive the date.
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle

        def stored_under_the_producer_id(*, company=COMPANY, source_id=FILING_DOCUMENT_ID, end=utc(2025, 12, 31)):
            def add(bundle) -> None:
                bundle["metric_observations"].add(make_fact_observation(
                    DEBT_CURRENT_FACT_ID, "DEBT_CURRENT", company, 100.0, effective_at=end,
                    publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
                    source_id=source_id))
            return add

        def derived_under_the_producer_id(bundle) -> None:
            bundle["documents"].add(make_document("MANUAL-DOC", "manual record", publicly_available_at=utc(2026, 2, 20, 21),
                                                  ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1)))
            bundle["metric_observations"].add(make_fact_observation(
                "BASE", "SYNTH_BASE_INPUT", COMPANY, 1.0, effective_at=utc(2025, 12, 31),
                publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
                source_id="MANUAL-DOC"))
            bundle["metric_observations"].add(make_derived_observation(
                DEBT_CURRENT_FACT_ID, "DEBT_CURRENT", COMPANY, 100.0, effective_at=utc(2025, 12, 31),
                publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
                input_observation_ids=("BASE",)))

        cases = {
            "NOT_A_FACT": derived_under_the_producer_id,
            "OTHER_COMPANY": stored_under_the_producer_id(company="OTHERCO"),
            "NOT_BOUND_TO_THIS_FILING_DOCUMENT": stored_under_the_producer_id(source_id=OTHER_FILING_DOCUMENT_ID),
            "OTHER_BALANCE_SHEET_DATE": stored_under_the_producer_id(end=utc(2024, 12, 31)),
        }
        for reason, add in cases.items():
            with self.subTest(reason):
                bundle = new_engine_bundle()
                _sec_document(bundle)
                _sec_document(bundle, OTHER_FILING_DOCUMENT_ID)
                add(bundle)
                result, (net_debt,), bundle = _run(_concepts(DebtCurrent=100, LongTermDebtNoncurrent=700,
                                                             CashAndCashEquivalentsAtCarryingValue=200),
                                                   bundle=bundle, recorded_at=utc(2026, 9, 2))
                self.assertEqual(net_debt.reported_value, 600.0)
                self.assertIn(DEBT_CURRENT_100_VARIANT_ID, net_debt.derivation.input_observation_ids)
                self.assertNotIn(DEBT_CURRENT_FACT_ID, net_debt.derivation.input_observation_ids)

    def test_g1_d_a_pre_n2_record_of_the_filing_that_differs_refuses_the_date(self) -> None:
        # N2: an eligible record under the pre-N2 id (unit unrecorded, float only) is still evidence, compared with
        # the current variant under today's float comparison.
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _sec_document(bundle)
        bundle["metric_observations"].add(make_fact_observation(
            DEBT_CURRENT_FACT_ID, "DEBT_CURRENT", COMPANY, 150.0, effective_at=utc(2025, 12, 31),
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            source_id=FILING_DOCUMENT_ID))
        result, net_debt, _ = _run(_concepts(DebtCurrent=100, LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200),
                                   bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt, [])
        self.assertTrue(any("inconsistent component values ['DEBT_CURRENT']" in s for s in result.skipped), result.skipped)

    def test_g1_d_control_a_reused_observation_that_passes_every_check_is_evidence(self) -> None:
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _sec_document(bundle)
        bundle["metric_observations"].add(make_fact_observation(
            DEBT_CURRENT_FACT_ID, "DEBT_CURRENT", COMPANY, 100.0, effective_at=utc(2025, 12, 31),
            publicly_available_at=utc(2026, 2, 20, 21), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            source_id=FILING_DOCUMENT_ID))
        result, (net_debt,), _ = _run(_concepts(DebtCurrent=100, LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200),
                                      bundle=bundle, recorded_at=utc(2026, 9, 2))
        self.assertEqual(net_debt.reported_value, 600.0)
        self.assertFalse(any("excluded" in s for s in result.skipped), result.skipped)


class ReviewGap3ScopedReadProducerTests(unittest.TestCase):
    """Gap 3 (producer, OPERATIONAL_REPLAY_AS_OF): reads are scoped to the relevant whole lineages before the shared
    resolver runs. An unrelated tie cannot abort ingestion; a tie inside the relevant scope still raises."""

    def test_g3_an_unrelated_document_revision_tie_does_not_abort_ingestion(self) -> None:
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _tied_documents(bundle, "UNRELATED-PRESS-RELEASE", recorded_at=utc(2026, 8, 1))
        _, (net_debt,), _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                 bundle=bundle, recorded_at=utc(2026, 9, 1))
        self.assertEqual(net_debt.reported_value, 600.0)

    def test_g3_an_irrelevant_period_component_tie_does_not_abort_ingestion(self) -> None:
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        bundle["documents"].add(make_document("MANUAL-DOC", "manual record", publicly_available_at=utc(2026, 2, 20, 21),
                                              ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1)))
        _tie(bundle, "DC-2024", "DEBT_CURRENT", end=utc(2024, 12, 31), source_id="MANUAL-DOC", recorded_at=utc(2026, 8, 1))
        _, (net_debt,), _ = _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                                 bundle=bundle, recorded_at=utc(2026, 9, 1))
        self.assertEqual(net_debt.reported_value, 600.0)

    def test_g3_control_a_tie_inside_the_relevant_component_scope_still_raises(self) -> None:
        from investment_engine.point_in_time.errors import AmbiguousRevisionError
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _sec_document(bundle, recorded_at=utc(2026, 8, 1))
        _tie(bundle, "DC-END", "DEBT_CURRENT", end=utc(2025, 12, 31), source_id=FILING_DOCUMENT_ID, recorded_at=utc(2026, 8, 1))
        with self.assertRaisesRegex(AmbiguousRevisionError, r"'DC-END'\) are tied for the latest OPERATIONAL_REPLAY_AS_OF"):
            _run(_concepts(LongTermDebtNoncurrent=700, CashAndCashEquivalentsAtCarryingValue=200), bundle=bundle,
                 recorded_at=utc(2026, 9, 1))

    def test_g3_control_a_tie_inside_the_filing_documents_own_lineage_still_raises(self) -> None:
        from investment_engine.point_in_time.errors import AmbiguousRevisionError
        from tests.point_in_time.test_market_data_net_debt import new_engine_bundle
        bundle = new_engine_bundle()
        _tied_documents(bundle, FILING_DOCUMENT_ID, recorded_at=utc(2026, 8, 1), source_type="SEC_XBRL_FILING",
                        first_version_id=FILING_DOCUMENT_ID)
        with self.assertRaisesRegex(AmbiguousRevisionError,
                                    rf"key '{FILING_DOCUMENT_ID}' are tied for the latest OPERATIONAL_REPLAY_AS_OF"):
            _run(_concepts(LongTermDebtNoncurrent=700, DebtCurrent=100, CashAndCashEquivalentsAtCarryingValue=200),
                 bundle=bundle, recorded_at=utc(2026, 9, 1))


if __name__ == "__main__":
    unittest.main()
