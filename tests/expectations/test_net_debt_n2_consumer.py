"""Net-debt N2, consumer side: the reverse DCF under RESEARCH_AS_OF. Owner approval 2026-10-13 of
docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md Revision 5 (§11); acceptance tests in
docs/S0_NET_DEBT_N2_IMPLEMENTATION.md §5.

- V-N2 through read-only chunk access; without a chunk store, chunk-bound evidence fails closed.
- C1 with exact comparisons and its new findings; the guard under the unit matrix with cash policy A; candidate
  resolution with the N2 precedence; valuation fidelity as N2-ALT-8, every performed check read back from the
  stored evaluation, including evaluations another input blocks.
- Availability boundaries, backfill, and immutable earlier observations and stored evaluations.
- Legacy evidence, out-of-scope producers and explicit overrides keep their behaviour; A2b stays a limitation.

All facts are SYNTHETIC, SEC-response-shaped fixtures for one invented filer. They are not market evidence.
"""

from __future__ import annotations

import datetime as dt
import unittest
from typing import Any

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable
from investment_engine.expectations.reverse_dcf import _ResolutionReason, _resolve_net_debt
from investment_engine.point_in_time.market_data import metric_observations_from_xbrl_facts
from investment_engine.point_in_time.net_debt_variants import instant_variant_key
from investment_engine.point_in_time.period_identity import JsonNumberToken, fact_observation_id
from tests.expectations.fixtures import add_metric, new_engine_bundle
from tests.point_in_time.fixtures import make_derived_observation, make_document, make_fact_observation, utc

COMPANY, CIK, SECURITY = "N2CO", 7777, "SEC-N2CO"
K, Q, Q2 = "0007777-26-000001", "0007777-26-000002", "0007777-26-000003"
ACCEPTED = {K: utc(2026, 2, 20, 21), Q: utc(2026, 5, 1, 21), Q2: utc(2026, 6, 1, 21)}
FILED = {K: "2026-02-20", Q: "2026-05-01", Q2: "2026-06-01"}
END = "2025-12-31"
E = utc(2025, 12, 31)
R1, R2, R3 = utc(2026, 9, 1), utc(2026, 10, 1), utc(2026, 10, 20)
APRIL, SEPT, OCT = utc(2026, 4, 15), utc(2026, 9, 15), utc(2026, 10, 15)
INSUFFICIENT, CONFLICTING = GapStatus.INSUFFICIENT_EVIDENCE, GapStatus.CONFLICTING_EVIDENCE
CHECK = "valuation fidelity [rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8]: "
BIG = "9007199254740992"


def nd_id(accn: str = K) -> str:
    return f"XBRL-{CIK}-NET_DEBT-{accn}-{END}"


def r2(noncurrent: str, current: str, cash: str, unit: str = "USD", *, combined: str | None = None,
       cash_unit: str | None = None) -> dict:
    spec = {"LongTermDebtNoncurrent": [(unit, noncurrent)], "DebtCurrent": [(unit, current)],
            "CashAndCashEquivalentsAtCarryingValue": [(cash_unit or unit, cash)]}
    if combined is not None:
        spec["DebtLongtermAndShorttermCombinedAmount"] = [(unit, combined)]
    return spec


def combined_only(total: str, cash: str | None = None, unit: str = "USD", cash_unit: str | None = None) -> dict:
    spec = {"DebtLongtermAndShorttermCombinedAmount": [(unit, total)]}
    if cash is not None:
        spec["CashAndCashEquivalentsAtCarryingValue"] = [(cash_unit or unit, cash)]
    return spec


USD600 = r2("700", "100", "200")
CANCEL = r2("1e30", "1", "1e30")  # exact net 1; the float arithmetic stores 0.0
ONE = r2("1", "0", "0")


def check_line(accn: str, exact: str, stored: str, rounded: str, result: str) -> str:
    return f"{CHECK}{nd_id(accn)}: exact {exact}, stored {stored}, correctly rounded {rounded}, {result}"


class Store:
    """Revenue and diluted shares at E (manual facts, public 2026-02-21); debt and cash through the production
    producer, as SEC-shaped responses; optional manual facts. Every add passes the repositories' own checks."""

    def __init__(self) -> None:
        self.bundle = new_engine_bundle()
        add_metric(self.bundle, "REV", "REVENUE", COMPANY, 1000.0, effective_at=E, publicly_available_at=utc(2026, 2, 21))
        add_metric(self.bundle, "SHARES", "DILUTED_SHARES_OUTSTANDING", COMPANY, 100.0, effective_at=E,
                   publicly_available_at=utc(2026, 2, 21))

    def ingest(self, spec: dict, accn: str = K, recorded_at: dt.datetime = R1) -> None:
        responses: dict = {}
        for concept, facts in spec.items():
            units: dict = {}
            for item in facts:
                unit, value = item[0], item[1]
                filed = item[2] if len(item) > 2 else FILED[accn]
                units.setdefault(unit, []).append({"end": END, "val": JsonNumberToken(value), "accn": accn,
                                                   "form": "10-K", "filed": filed, "fy": 2025, "fp": "FY"})
            responses[("us-gaap", concept)] = {"units": units}
        metric_observations_from_xbrl_facts(
            company_id=COMPANY, cik=CIK, concept_responses=responses, filing_accepted_at=ACCEPTED,
            documents=self.bundle["documents"], metric_observations=self.bundle["metric_observations"],
            chunks=self.bundle["chunks"], period_identities=self.bundle["period_identities"],
            run_id=f"n2-{recorded_at:%m%d}", methodology_version="n2-test", ingested_at=recorded_at,
            recorded_at=recorded_at)

    def manual_fact(self, observation_id: str, metric_id: str, value: Any, *, public_at: dt.datetime = utc(2026, 2, 21),
                    source_id: str | None = None) -> None:
        if source_id is None:
            source_id = "MANUAL"
            if self.bundle["documents"].get_version(source_id) is None:
                self.bundle["documents"].add(make_document(source_id, "manual record", publicly_available_at=utc(2026, 2, 21),
                                                           ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1)))
        self.bundle["metric_observations"].add(make_fact_observation(
            observation_id, metric_id, COMPANY, value, effective_at=E, publicly_available_at=public_at,
            ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1), source_id=source_id))

    def sec_document(self, accn: str) -> str:
        document_id = f"SEC-XBRL-FILING-{accn}"
        if self.bundle["documents"].get_version(document_id) is None:
            self.bundle["documents"].add(make_document(
                document_id, f"SEC XBRL-tagged filing, accession {accn}, CIK {CIK}", source_type="SEC_XBRL_FILING",
                publicly_available_at=ACCEPTED[accn], ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1)))
        return document_id

    def legacy_r2(self, values=(700.0, 100.0, 200.0), net_debt: float = 600.0, accn: str = K) -> None:
        """What the pre-N2 producer stored: legacy-id component FACTs with no chunk, and a NET_DEBT derivation."""
        document_id = self.sec_document(accn)
        ids = []
        for metric_id, value in zip(("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT", "CASH_AND_EQUIVALENTS"), values):
            ids.append(f"XBRL-{CIK}-{metric_id}-{accn}-INSTANT-{END}")
            self.manual_fact(ids[-1], metric_id, value, public_at=ACCEPTED[accn], source_id=document_id)
        self.bundle["metric_observations"].add(make_derived_observation(
            nd_id(accn), "NET_DEBT", COMPANY, net_debt, effective_at=E, publicly_available_at=ACCEPTED[accn],
            ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1), input_observation_ids=tuple(ids),
            formula="net_debt = long_term_debt_noncurrent + debt_current - cash_and_equivalents [R2_NONCURRENT_PLUS_DEBT_CURRENT]"))

    def evaluate(self, as_of: dt.datetime = OCT, *, engine: ReverseDCFEngine | None = None, **overrides):
        fields = dict(target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
                      forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
                      market_price_override=100.0)
        fields.update(overrides)
        gap = (engine or self.bundle["engine"]).evaluate(company_id=COMPANY, security_id=SECURITY, as_of=as_of,
                                                         assumptions=ReverseDCFAssumptions(**fields))
        stored = self.bundle["expectations_gaps"].get(gap.expectations_gap_id)  # the persisted evaluation, read back
        assert stored is not None
        return stored

    def resolution(self, as_of: dt.datetime = OCT, *, with_chunks: bool = True):
        return _resolve_net_debt(self.bundle["metric_observations"], self.bundle["documents"], "NET_DEBT", COMPANY, as_of,
                                 E, chunks=self.bundle["chunks"] if with_chunks else None)

    def snapshot(self) -> tuple[dict, dict]:
        observations = {o.observation_id: o for o in self.bundle["metric_observations"]._by_id.values()}
        gaps = {g.expectations_gap_id: g for g in self.bundle["expectations_gaps"].for_security(SECURITY)}
        return observations, gaps

    def assert_unchanged(self, test: unittest.TestCase, snapshot: tuple[dict, dict]) -> None:
        observations, gaps = snapshot
        for observation_id, observation in observations.items():
            test.assertEqual(self.bundle["metric_observations"].get(observation_id), observation, observation_id)
        for gap_id, gap in gaps.items():
            test.assertEqual(self.bundle["expectations_gaps"].get(gap_id), gap, gap_id)


def solved(test: unittest.TestCase, gap, value: float, *checks: str) -> None:
    test.assertNotIn(gap.gap_status, (INSUFFICIENT, CONFLICTING), gap.uncertainty.notes)
    test.assertEqual(gap.assumptions["net_debt"], value)
    notes = gap.uncertainty.notes or ""
    for line in checks:
        test.assertIn(line, notes)
    test.assertEqual(notes.count(CHECK), len(checks), notes)


def blocked(test: unittest.TestCase, gap, status: GapStatus, *tokens: str, checks: tuple[str, ...] = ()) -> None:
    test.assertEqual(gap.gap_status, status, gap.uncertainty.notes)
    notes = gap.uncertainty.notes or ""
    for token in (*tokens, *checks):
        test.assertIn(token, notes)
    test.assertEqual(notes.count(CHECK), len(checks), notes)


class C1Tests(unittest.TestCase):
    def test_n1_a_fresh_derivation_validates_and_resolves_with_its_check_recorded(self) -> None:
        store = Store()
        store.ingest(USD600)
        gap = store.evaluate()
        solved(self, gap, 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        self.assertIn(nd_id(), gap.evidence)

    def test_without_a_chunk_store_chunk_bound_evidence_fails_closed(self) -> None:
        store = Store()
        store.ingest(USD600)
        bundle = store.bundle
        engine = ReverseDCFEngine(metric_observations=bundle["metric_observations"], prices=bundle["prices"],
                                  data_health=bundle["data_health"], expectations_gaps=bundle["expectations_gaps"],
                                  methodology_version="n2-test", run_id="no-chunks", documents=bundle["documents"],
                                  period_identities=bundle["period_identities"])
        blocked(self, store.evaluate(engine=engine), INSUFFICIENT, "[NET_DEBT_NOT_REVALIDATED]",
                f"{nd_id()} (600.0): UNVERIFIED_VARIANT_PROVENANCE")
        self.assertIs(store.resolution(with_chunks=False).reason, _ResolutionReason.NET_DEBT_NOT_REVALIDATED)
        self.assertIsNone(store.resolution().reason)

    def test_c09_closed_a_later_differing_value_is_visible_to_c1_and_backfills_research_reevaluation(self) -> None:
        # Part J's J1 / RFC A4: the 150 claim is attributed to the filing, so research re-evaluation of September
        # legitimately changes after it is retrieved. The stored September evaluation does not.
        store = Store()
        store.ingest(USD600)
        first = store.evaluate(SEPT)
        solved(self, first, 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        snapshot = store.snapshot()
        store.ingest({"DebtCurrent": [("USD", "150")]}, recorded_at=R2)
        store.assert_unchanged(self, snapshot)
        for as_of in (OCT, SEPT):
            with self.subTest(as_of=as_of):
                blocked(self, store.evaluate(as_of), INSUFFICIENT, "[NET_DEBT_NOT_REVALIDATED]",
                        f"{nd_id()} (600.0): INCONSISTENT_COMPONENT_VISIBLE")
        store.assert_unchanged(self, snapshot)
        operational = store.bundle["metric_observations"].operational_replay_as_of_at_period(
            "DEBT_CURRENT", COMPANY, SEPT, effective_at=E)
        self.assertEqual([o.reported_value for o in operational], [100.0])

    def test_c1_findings_under_exact_comparison_and_units(self) -> None:
        def store_with(*steps) -> Store:
            store = Store()
            for step in steps:
                step(store)
            return store

        cases = {
            "COMPONENT_UNITS_DIFFER": store_with(lambda s: s.ingest(USD600),
                                                 lambda s: s.ingest({"DebtCurrent": [("EUR", "100")]}, recorded_at=R2)),
            "REPRESENTATIONS_DISAGREE": store_with(
                lambda s: s.ingest(r2(BIG, "0", "0")),
                lambda s: s.ingest(combined_only("9007199254740993"), recorded_at=R2)),
            "LONG_TERM_DEBT_CROSS_CHECK_FAILED": store_with(
                lambda s: s.ingest({"LongTermDebtNoncurrent": [("USD", BIG)], "LongTermDebtCurrent": [("USD", "0")],
                                    "ShortTermBorrowings": [("USD", "0")],
                                    "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]}),
                lambda s: s.ingest({"LongTermDebt": [("USD", "9007199254740993")]}, recorded_at=R2)),
            "EXACT_COMPARISON_UNESTABLISHED": store_with(  # X5: a legacy float against a recorded decimal
                lambda s: s.legacy_r2((0.0, 9007199254740992.0, 0.0), 9007199254740992.0),
                lambda s: s.ingest({"DebtCurrent": [("USD", "9007199254740993")]}, recorded_at=R2)),
            "MIXED_UNITS": store_with(  # A2: legacy R2, then a retrieval with DebtCurrent in EUR
                lambda s: s.legacy_r2(), lambda s: s.ingest(r2("700", "100", "200", cash_unit="USD") | {
                    "DebtCurrent": [("EUR", "100")]}, recorded_at=R2)),
        }
        for finding, store in cases.items():
            with self.subTest(finding):
                blocked(self, store.evaluate(), INSUFFICIENT, "[NET_DEBT_NOT_REVALIDATED]", f"): {finding}")

    def test_a2_the_stored_evaluation_before_the_retrieval_is_unchanged(self) -> None:
        store = Store()
        store.legacy_r2()
        first = store.evaluate(SEPT)
        solved(self, first, 600.0)  # legacy inputs: never checked, no fidelity text
        snapshot = store.snapshot()
        store.ingest(USD600 | {"DebtCurrent": [("EUR", "100")]}, recorded_at=R2)
        blocked(self, store.evaluate(SEPT), INSUFFICIENT, "MIXED_UNITS")
        store.assert_unchanged(self, snapshot)

    def test_a2b_a_lone_variant_in_another_unit_cannot_be_checked_against_legacy_evidence(self) -> None:
        # A2b is an accepted limitation (owner approval 2026-10-13): legacy floats carry no unit, so the EUR claim
        # equals the legacy 100.0 at float precision and only one recorded unit exists. N2-ALT-6 is not authorized.
        store = Store()
        store.legacy_r2()
        store.ingest({"DebtCurrent": [("EUR", "100")]}, recorded_at=R2)
        solved(self, store.evaluate(), 600.0)

    def test_x3_exact_agreement_validates_but_its_unfaithful_float_is_never_supplied(self) -> None:
        store = Store()
        store.ingest(r2("0.1", "0.2", "0", combined="0.3"))
        blocked(self, store.evaluate(), INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]",
                "numerical equality only in one recorded unit (scope and independence unknown); not corroboration",
                checks=(check_line(K, "0.3", "0.30000000000000004", "0.3", "UNFAITHFUL"),))


class GuardTests(unittest.TestCase):
    def _store(self, other: dict | None = None, *, accn: str = Q) -> Store:
        store = Store()
        store.ingest(USD600)
        if other is not None:
            store.ingest(other, accn=accn, recorded_at=R2)
        return store

    def test_the_guard_matrix(self) -> None:
        faithful = check_line(K, "600", "600.0", "600.0", "FAITHFUL")
        cases = {
            "U1 EUR total 800 and EUR cash 250": (combined_only("800", "250", "EUR"), INSUFFICIENT,
                                                 ["[COMBINED_TOTAL_NOT_COMPARABLE]", "COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE"]),
            "U2 EUR total 800 only": (combined_only("800", unit="EUR"), INSUFFICIENT, ["[COMBINED_TOTAL_NOT_COMPARABLE]"]),
            "U3 EUR total 850, EUR cash 200": (combined_only("850", "200", "EUR"), INSUFFICIENT,
                                               ["[COMBINED_TOTAL_NOT_COMPARABLE]"]),
            "U4 USD total 850": (combined_only("850"), INSUFFICIENT, ["[UNRECONCILED_COMBINED_DEBT_TOTAL]"]),
            "U5 USD total 800, USD cash 250": (combined_only("800", "250"), CONFLICTING, ["[CASH_VALUE_CONFLICT]"]),
            "L4 USD total reconciles, EUR cash 250 (policy A)": (combined_only("800", "250", cash_unit="EUR"), INSUFFICIENT,
                                                               ["[COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE]",
                                                                "never a value conflict"]),
            "L4b equal-number cash in EUR": (combined_only("800", "200", cash_unit="EUR"), INSUFFICIENT,
                                             ["[COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE]"]),
            "L4c unreconciled precedes": (combined_only("850", "250", cash_unit="EUR"), INSUFFICIENT,
                                          ["[UNRECONCILED_COMBINED_DEBT_TOTAL]", "COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE"]),
        }
        for label, (other, status, tokens) in cases.items():
            with self.subTest(label):
                gap = self._store(other).evaluate()
                blocked(self, gap, status, *tokens)
                self.assertNotIn(CHECK, gap.uncertainty.notes)  # no check runs after a guard refusal
        equal = self._store(combined_only("800")).evaluate()
        solved(self, equal, 600.0, faithful)
        self.assertIn("numerical equality only in one recorded unit (scope and independence unknown); not corroboration",
                      equal.uncertainty.notes)

    def test_x7_a_combined_total_is_compared_exactly(self) -> None:
        store = Store()
        store.ingest(r2(BIG, "0", "0"))
        store.ingest(combined_only("9007199254740993"), accn=Q, recorded_at=R2)
        blocked(self, store.evaluate(), INSUFFICIENT, "[UNRECONCILED_COMBINED_DEBT_TOTAL]")

    def test_unit_unrecorded_legacy_totals_keep_todays_rows(self) -> None:
        # U6 and F11: a combined total and cash stored by the pre-N2 producer (no chunk, unit unrecorded).
        store = Store()
        store.ingest(USD600)
        document = store.sec_document(Q)
        store.manual_fact(f"XBRL-{CIK}-DEBT_TOTAL_LONGTERM_AND_SHORTTERM-{Q}-INSTANT-{END}",
                          "DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 800.0, public_at=ACCEPTED[Q], source_id=document)
        equal = store.evaluate()
        solved(self, equal, 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        self.assertIn("numerical equality only (scope, unit and independence unknown); not corroboration",
                      equal.uncertainty.notes)
        store.manual_fact(f"XBRL-{CIK}-CASH_AND_EQUIVALENTS-{Q}-INSTANT-{END}", "CASH_AND_EQUIVALENTS", 250.0,
                          public_at=ACCEPTED[Q], source_id=document)
        blocked(self, store.evaluate(), CONFLICTING, "[CASH_VALUE_CONFLICT]")
        f11 = Store()
        f11.ingest(r2("0.1", "0.2", "0"))
        f11.manual_fact(f"XBRL-{CIK}-DEBT_TOTAL_LONGTERM_AND_SHORTTERM-{Q}-INSTANT-{END}",
                        "DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 0.3, public_at=ACCEPTED[Q], source_id=f11.sec_document(Q))
        blocked(self, f11.evaluate(), INSUFFICIENT, "[EXACT_COMPARISON_UNESTABLISHED]",
                "coincide with the validated figure only as floats")

    def test_l4d_the_other_filing_matters_only_once_public(self) -> None:
        store = self._store(combined_only("800", "250", cash_unit="EUR"))
        solved(self, store.evaluate(APRIL), 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        blocked(self, store.evaluate(OCT), INSUFFICIENT, "[COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE]")

    def test_l5b_a_same_unit_cash_conflict_beside_incomparable_cash_stays_a_conflict(self) -> None:
        store = self._store(combined_only("800", "250"))
        store.ingest(combined_only("800", "250", cash_unit="EUR"), accn=Q2, recorded_at=R3)
        blocked(self, store.evaluate(), CONFLICTING, "[CASH_VALUE_CONFLICT]")


class CandidateResolutionTests(unittest.TestCase):
    def test_candidates_under_the_matrix(self) -> None:
        def two(other: dict, accn: str = Q) -> Store:
            store = Store()
            store.ingest(USD600)
            store.ingest(other, accn=accn, recorded_at=R2)
            return store

        cases = {
            "U7 USD 600 and EUR 600": (two(r2("700", "100", "200", "EUR")), INSUFFICIENT,
                                       "[NET_DEBT_CANDIDATES_NOT_COMPARABLE]"),
            "U8 USD 600 and EUR 650: not a conflict": (two(r2("700", "150", "200", "EUR")), INSUFFICIENT,
                                                       "[NET_DEBT_CANDIDATES_NOT_COMPARABLE]"),
            "U9 USD 600 and USD 650": (two(r2("700", "150", "200")), CONFLICTING, "disagree"),
        }
        for label, (store, status, token) in cases.items():
            with self.subTest(label):
                blocked(self, store.evaluate(), status, token)

    def test_x8_an_exact_difference_is_a_conflict_although_the_floats_coincide(self) -> None:
        store = Store()
        store.ingest(r2(BIG, "0", "0"))
        store.ingest(r2("9007199254740993", "0", "0"), accn=Q, recorded_at=R2)
        blocked(self, store.evaluate(), CONFLICTING, "disagree")

    def test_l2_an_established_exact_equality_is_not_a_conflict(self) -> None:
        # The two candidates are exactly 0.3; their floats differ only through float arithmetic. N2-ALT-8 then
        # refuses, because the 0.1 + 0.2 candidate's float is not 0.3's correctly rounded value; both checks recorded.
        for first, second in ((r2("0.1", "0.2", "0"), r2("0.3", "0", "0")), (r2("0.3", "0", "0"), r2("0.1", "0.2", "0"))):
            with self.subTest(first=first):
                store = Store()
                store.ingest(first)
                store.ingest(second, accn=Q, recorded_at=R2)
                stored = {K: "0.30000000000000004" if first["DebtCurrent"][0][1] == "0.2" else "0.3",
                          Q: "0.30000000000000004" if second["DebtCurrent"][0][1] == "0.2" else "0.3"}
                lines = tuple(check_line(a, "0.3", stored[a], "0.3", "FAITHFUL" if stored[a] == "0.3" else "UNFAITHFUL")
                              for a in (K, Q))
                gap = store.evaluate()
                blocked(self, gap, INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]", checks=lines)
                notes = gap.uncertainty.notes
                self.assertLess(notes.index(lines[0]), notes.index(lines[1]))  # in observation-id order

    def test_l3_a_float_only_fact_equal_only_to_the_rounded_exact_amount_is_unestablished(self) -> None:
        store = Store()
        store.manual_fact("LEGACY-ND-FACT", "NET_DEBT", 9007199254740992.0)
        store.ingest(r2("9007199254740993", "0", "0"))
        blocked(self, store.evaluate(), INSUFFICIENT, "[NET_DEBT_EXACT_COMPARISON_UNESTABLISHED]")
        store.ingest(r2("9007199254741000", "0", "0"), accn=Q, recorded_at=R2)  # L3c: a genuine conflict precedes
        blocked(self, store.evaluate(), CONFLICTING, "[VALUE_CONFLICT]")

    def test_l3o_and_out_of_scope_producers_resolve_and_the_derivation_is_still_checked(self) -> None:
        store = Store()
        store.manual_fact("LEGACY-ND-FACT", "NET_DEBT", 600.0)  # the lower id: the representative
        store.ingest(USD600)
        gap = store.evaluate()
        solved(self, gap, 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        self.assertIn("LEGACY-ND-FACT", gap.evidence)
        other = Store()
        other.manual_fact("OTHER-DEBT", "OTHER_PRODUCER_DEBT", 700.0)
        other.manual_fact("OTHER-CASH", "OTHER_PRODUCER_CASH", 100.0)
        other.bundle["metric_observations"].add(make_derived_observation(
            "OTHER-ND", "NET_DEBT", COMPANY, 600.0, effective_at=E, publicly_available_at=utc(2026, 2, 21),
            ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1), input_observation_ids=("OTHER-DEBT", "OTHER-CASH")))
        other.ingest(USD600)
        solved(self, other.evaluate(), 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))

    def test_l5_a_comparable_conflict_prevails_beside_an_incompatible_candidate(self) -> None:
        store = Store()
        store.ingest(USD600)
        store.ingest(r2("700", "150", "200"), accn=Q, recorded_at=R2)
        store.ingest(r2("700", "100", "200", "EUR"), accn=Q2, recorded_at=R3)
        blocked(self, store.evaluate(), CONFLICTING, "[VALUE_CONFLICT]")


class InvalidValueTests(unittest.TestCase):
    def test_a_non_numeric_claim_never_establishes_agreement_with_an_exact_amount(self) -> None:
        # Implementation note R7: today's comparison treats these as different values; so does N2's.
        for value in ("600", True, float("nan"), float("inf")):
            with self.subTest(value=value):
                store = Store()
                store.manual_fact("A-FACT", "NET_DEBT", value)
                store.ingest(USD600 if value is not True else ONE)
                blocked(self, store.evaluate(), CONFLICTING, "disagree")

    def test_a_comparison_only_exact_derivation_is_never_checked(self) -> None:
        store = Store()
        store.ingest(CANCEL)
        store.ingest({"DebtCurrent": [("USD", "2")]}, recorded_at=R2)  # C1 now excludes the derivation
        store.manual_fact("A-FACT", "NET_DEBT", 0.0)
        gap = store.evaluate()
        solved(self, gap, 0.0)
        self.assertIn(f"{nd_id()} (0.0): INCONSISTENT_COMPONENT_VISIBLE", gap.uncertainty.notes)


class FidelityTests(unittest.TestCase):
    def _two(self, first: dict, second: dict, *, reverse: bool = False) -> Store:
        store = Store()
        steps = [(first, K), (second, Q)]
        for n, (spec, accn) in enumerate(reversed(steps) if reverse else steps):
            store.ingest(spec, accn=accn, recorded_at=R1 + dt.timedelta(days=n))
        return store

    def test_n2_alt_8_is_independent_of_ingestion_and_representative_id_order(self) -> None:
        unfaithful = lambda accn: check_line(accn, "1", "0.0", "1.0", "UNFAITHFUL")  # noqa: E731
        faithful = lambda accn: check_line(accn, "1", "1.0", "1.0", "FAITHFUL")  # noqa: E731
        cases = {
            "F2a unfaithful lower id": (CANCEL, ONE, (unfaithful(K), faithful(Q))),
            "F2b faithful lower id": (ONE, CANCEL, (faithful(K), unfaithful(Q))),
        }
        for label, (first, second, lines) in cases.items():
            for reverse in (False, True):
                with self.subTest(label, ingestion_reversed=reverse):
                    gap = self._two(first, second, reverse=reverse).evaluate()
                    blocked(self, gap, INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]", checks=lines)

    def test_single_candidates(self) -> None:
        cases = {
            "F1 cancellation": (CANCEL, None, ("1", "0.0", "1.0", "UNFAITHFUL")),
            "F3_single 0.1 + 0.2": (r2("0.1", "0.2", "0"), None, ("0.3", "0.30000000000000004", "0.3", "UNFAITHFUL")),
            "F5 negative": (r2("100", "0", "300"), -200.0, ("-200", "-200.0", "-200.0", "FAITHFUL")),
            "F5b absorbed intermediate error": (r2("0.1", "0.2", "1"), 0.1 + 0.2 - 1.0, ("-0.7", "-0.7", "-0.7", "FAITHFUL")),
            "F5c negative cancellation": (r2("1e30", "1", "1000000000000000000000000000002"), None,
                                          ("-1", "0.0", "-1.0", "UNFAITHFUL")),
            "F6 signed zero": (r2("-0", "-0", "0"), 0.0, ("0", "0.0", "0.0", "FAITHFUL")),
            "F7 underflow": (r2("1e-400", "0", "0"), 0.0,
                             ("1E-400", "0.0", "0.0", "FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO (the nonzero exact amount "
                              "correctly rounds to zero; information below binary64 precision is not kept)")),
            "F7b least subnormal": (r2("5e-324", "0", "0"), 5e-324, ("5E-324", "5e-324", "5e-324", "FAITHFUL")),
            "F7c small-amount cancellation": (r2("1e-300", "1e30", "1e30"), None, ("1E-300", "0.0", "1e-300", "UNFAITHFUL")),
        }
        for label, (spec, value, check) in cases.items():
            with self.subTest(label):
                store = Store()
                store.ingest(spec)
                gap = store.evaluate()
                line = check_line(K, *check)
                if value is None:
                    blocked(self, gap, INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]", checks=(line,))
                else:
                    solved(self, gap, value, line)

    def test_f8_an_infinite_stored_value_is_refused_before_any_check(self) -> None:
        for spec in (r2("1.7e308", "1.7e308", "0"), r2("1.7e308", "1.7e308", "1.7e308")):
            with self.subTest(spec=spec):
                store = Store()
                store.ingest(spec)
                blocked(self, store.evaluate(), INSUFFICIENT, "is not a finite number")

    def test_f4_and_n8_a_genuine_conflict_runs_no_check(self) -> None:
        store = self._two(CANCEL, r2("2", "0", "0"))
        blocked(self, store.evaluate(), CONFLICTING, "disagree")

    def test_f9_and_n6_backfill_changes_research_reevaluation_never_a_stored_evaluation(self) -> None:
        store = Store()
        store.ingest(ONE)
        first = store.evaluate(OCT)
        solved(self, first, 1.0, check_line(K, "1", "1.0", "1.0", "FAITHFUL"))
        snapshot = store.snapshot()
        store.ingest(CANCEL, accn=Q, recorded_at=R3)  # public 2026-05-01, recorded later: a backfill
        solved(self, store.evaluate(APRIL), 1.0, check_line(K, "1", "1.0", "1.0", "FAITHFUL"))
        blocked(self, store.evaluate(OCT), INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]",
                checks=(check_line(K, "1", "1.0", "1.0", "FAITHFUL"), check_line(Q, "1", "0.0", "1.0", "UNFAITHFUL")))
        store.assert_unchanged(self, snapshot)
        operational = store.bundle["metric_observations"].operational_replay_as_of_at_period("NET_DEBT", COMPANY, OCT,
                                                                                            effective_at=E)
        self.assertEqual([o.reported_value for o in operational], [1.0])

    def test_f10_an_out_of_scope_representative_does_not_hide_an_unfaithful_derivation(self) -> None:
        store = Store()
        store.manual_fact("LEGACY-ND-FACT", "NET_DEBT", 1.0)
        store.ingest(CANCEL)
        blocked(self, store.evaluate(), INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]",
                checks=(check_line(K, "1", "0.0", "1.0", "UNFAITHFUL"),))
        store = Store()
        store.manual_fact("LEGACY-ND-FACT", "NET_DEBT", 0.0)  # F10b: its amount genuinely differs from the exact 1
        store.ingest(CANCEL)
        blocked(self, store.evaluate(), CONFLICTING, "disagree")

    def test_n7_a_check_is_kept_in_an_evaluation_another_input_blocks(self) -> None:
        store = Store()
        add_metric(store.bundle, "REV-2", "REVENUE", COMPANY, 1100.0, effective_at=E, publicly_available_at=utc(2026, 2, 21))
        store.ingest(USD600)
        gap = store.evaluate()
        blocked(self, gap, CONFLICTING, "blocked: independent FACT observations for metric_id='REVENUE' disagree",
                "net debt evidence: ", checks=(check_line(K, "600", "600.0", "600.0", "FAITHFUL"),))

    def test_a_refusal_lists_every_candidate_as_evidence(self) -> None:
        store = self._two(CANCEL, ONE)
        gap = store.evaluate()
        self.assertTrue({nd_id(K), nd_id(Q)} <= set(gap.evidence))


class AvailabilityTests(unittest.TestCase):
    def test_a3_uncertain_availability_takes_the_latest_plausible_bound(self) -> None:
        store = Store()
        store.ingest(USD600)
        store.ingest({"DebtCurrent": [("USD", "100"), ("USD", "150", "2026-06-01")]}, recorded_at=R2)
        solved(self, store.evaluate(SEPT), 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        blocked(self, store.evaluate(OCT), INSUFFICIENT, "INCONSISTENT_COMPONENT_VISIBLE")

    def test_l2b_a_later_public_filing_is_invisible_before_its_acceptance(self) -> None:
        store = Store()
        store.ingest(USD600)
        store.ingest(r2("700", "150", "200"), accn=Q, recorded_at=R2)
        solved(self, store.evaluate(APRIL), 600.0, check_line(K, "600", "600.0", "600.0", "FAITHFUL"))
        blocked(self, store.evaluate(OCT), CONFLICTING, "disagree")


class OverrideAndLegacyTests(unittest.TestCase):
    def test_an_explicit_override_bypasses_resolution_and_runs_no_check(self) -> None:
        store = Store()
        store.ingest(CANCEL)
        gap = store.evaluate(net_debt_override=123.0)
        self.assertEqual(gap.assumptions["net_debt"], 123.0)
        self.assertNotIn(CHECK, gap.uncertainty.notes or "")
        self.assertNotIn("net debt evidence", gap.uncertainty.notes or "")

    def test_a_legacy_only_store_resolves_as_before_with_no_check(self) -> None:
        store = Store()
        store.legacy_r2()
        resolution = store.resolution()
        self.assertIsNone(resolution.reason)
        self.assertEqual((resolution.observation.observation_id, resolution.evidence_note), (nd_id(), ""))
        solved(self, store.evaluate(), 600.0)

    def test_variant_ids_are_recomputed_never_parsed(self) -> None:
        store = Store()
        store.ingest(USD600)
        expected = fact_observation_id(CIK, "DEBT_CURRENT", instant_variant_key(
            taxonomy="us-gaap", concept="DebtCurrent", unit="USD", end=END, accn=K, val_token="100"))
        (net_debt,) = store.bundle["metric_observations"].research_as_of("NET_DEBT", COMPANY, OCT)
        self.assertIn(expected, net_debt.derivation.input_observation_ids)


# ---------------------------------------------------------------------------------------------------------------
# Owner review of #35 (2026-10-14): accepted values whose exact digits exceed CPython's integer-string conversion
# limit. Added before the repair as expected failures at 64095e0; the repair removes the markers. Checks are read
# back from the stored evaluation; the expected exact decimals are written out by hand.
# ---------------------------------------------------------------------------------------------------------------

ZERO_DISCLOSURE = ("FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO (the nonzero exact amount correctly rounds to zero; "
                   "information below binary64 precision is not kept)")
LONG_SUM_TEXT = "1" + "0" * 200 + "." + "0" * 4199 + "1"  # 1E200 + 1E-4200


class LongExactAmountConsumerTests(unittest.TestCase):
    def setUp(self) -> None:
        from tests.point_in_time.test_net_debt_variants import numeric_settings
        self._settings = numeric_settings
        self._before = numeric_settings()

    def tearDown(self) -> None:
        self.assertEqual(self._settings(), self._before)  # no process-wide numeric setting is changed

    @unittest.expectedFailure  # at 64095e0: ingestion raised the integer-string error
    def test_owner_case_1_resolves_and_discloses_faithful_rounding_to_zero(self) -> None:
        store = Store()
        store.ingest(r2("1e-5000", "0", "0"))
        resolution = store.resolution()
        self.assertEqual((resolution.reason, resolution.observation.reported_value), (None, 0.0))
        solved(self, store.evaluate(), 0.0, check_line(K, "1E-5000", "0.0", "0.0", ZERO_DISCLOSURE))

    @unittest.expectedFailure  # at 64095e0: ingestion raised the integer-string error
    def test_faithful_rounding_to_zero_is_distinguished_from_erroneous_cancellation(self) -> None:
        cases = {
            # The supplied 0.0 is the correctly rounded value of the exact amount: faithful, and the loss is disclosed.
            "1E-5000 alone": (r2("1e-5000", "0", "0"), 0.0, ("1E-5000", "0.0", "0.0", ZERO_DISCLOSURE)),
            "1E-5000 beside a cancelled 1E30": (r2("1e-5000", "1e30", "1e30"), 0.0, ("1E-5000", "0.0", "0.0", ZERO_DISCLOSURE)),
            "1E-5000 beside a cancelled 1": (r2("1e-5000", "1", "1"), 0.0, ("1E-5000", "0.0", "0.0", ZERO_DISCLOSURE)),
            # Float arithmetic lost an amount whose correctly rounded value is not zero: erroneous cancellation.
            "1E-300 beside a cancelled 1E30": (r2("1e-300", "1e30", "1e30"), None, ("1E-300", "0.0", "1e-300", "UNFAITHFUL")),
        }
        for label, (spec, value, check) in cases.items():
            with self.subTest(label):
                store = Store()
                store.ingest(spec)
                gap = store.evaluate()
                if value is None:
                    blocked(self, gap, INSUFFICIENT, "[NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL]", checks=(check_line(K, *check),))
                else:
                    solved(self, gap, value, check_line(K, *check))

    @unittest.expectedFailure  # at 64095e0: ingestion and the recorded check raised the integer-string error
    def test_owner_case_2_resolves_and_its_check_is_read_back_from_the_stored_evaluation(self) -> None:
        store = Store()
        store.ingest(r2("1e200", "1e-4200", "0"))
        resolution = store.resolution()
        self.assertEqual((resolution.reason, resolution.observation.reported_value), (None, 1e200))
        line = check_line(K, LONG_SUM_TEXT, "1e+200", "1e+200", "FAITHFUL")
        self.assertIn(line, resolution.evidence_note)
        solved(self, store.evaluate(), 1e200, line)

    @unittest.expectedFailure  # at 64095e0: recording the check (FidelityCheck.text) raised the integer-string error
    def test_the_consumer_records_the_check_of_a_valid_derivation_without_the_producer_rendering_it(self) -> None:
        # Isolates the consumer path. The filing document is recorded first; the second run is recorded at an earlier
        # system time than the first, so neither run's P0 sees a complete representation and none renders the long
        # total. The valid derivation is then added directly.
        store = Store()
        store.sec_document(K)
        store.ingest({"LongTermDebtNoncurrent": [("USD", "1e200")], "CashAndCashEquivalentsAtCarryingValue": [("USD", "0")]},
                     recorded_at=R2)
        store.ingest({"DebtCurrent": [("USD", "1e-4200")]}, recorded_at=R1)
        metrics = store.bundle["metric_observations"]
        self.assertEqual(metrics.research_as_of("NET_DEBT", COMPANY, OCT), ())
        self.assertEqual(len(metrics.research_as_of("DEBT_CURRENT", COMPANY, OCT)), 1)
        inputs = tuple(o.observation_id for m in ("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT", "CASH_AND_EQUIVALENTS")
                       for o in metrics.research_as_of(m, COMPANY, OCT))
        metrics.add(make_derived_observation(
            nd_id(), "NET_DEBT", COMPANY, 1e200, effective_at=E, publicly_available_at=ACCEPTED[K], ingested_at=R3,
            recorded_at=R3, input_observation_ids=inputs,
            formula="net_debt = long_term_debt_noncurrent + debt_current - cash_and_equivalents [R2_NONCURRENT_PLUS_DEBT_CURRENT]"))
        solved(self, store.evaluate(), 1e200, check_line(K, LONG_SUM_TEXT, "1e+200", "1e+200", "FAITHFUL"))

    @unittest.expectedFailure  # at 64095e0: ingestion raised the integer-string error
    def test_negative_exact_amounts(self) -> None:
        cases = {
            "a negative tiny amount: correct rounding gives -0.0": (r2("0", "0", "1e-5000"), 0.0,
                                                                   ("-1E-5000", "0.0", "-0.0", ZERO_DISCLOSURE)),
            "a negative amount with a 4,401-digit coefficient": (r2("1e-4200", "0", "1e200"), -1e200,
                                                                 ("-" + "9" * 200 + "." + "9" * 4200, "-1e+200", "-1e+200",
                                                                  "FAITHFUL")),
        }
        for label, (spec, value, check) in cases.items():
            with self.subTest(label):
                store = Store()
                store.ingest(spec)
                solved(self, store.evaluate(), value, check_line(K, *check))

    @unittest.expectedFailure  # at 64095e0: coefficients above 4,300 digits raised
    def test_checks_around_the_integer_string_boundary(self) -> None:
        for places in (4098, 4099, 4100, 4101):  # exact net amounts with coefficients of 4,299 to 4,302 digits
            with self.subTest(places=places):
                store = Store()
                store.ingest(r2("1e200", f"1e-{places}", "0"))
                exact = "1" + "0" * 200 + "." + "0" * (places - 1) + "1"
                solved(self, store.evaluate(), 1e200, check_line(K, exact, "1e+200", "1e+200", "FAITHFUL"))


if __name__ == "__main__":
    unittest.main()
