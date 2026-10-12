"""Net-debt contract, consumer side: C1 consumer validation, comparison-only claims (decision 6) and the
unreconciled-total guard (N1b) in the reverse DCF. Owner authorization 2026-10-12;
docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §3.0-§3.5 and §11; acceptance tests E1-E15 in
docs/S0_NET_DEBT_R1_IMPLEMENTATION.md §5.

The reverse DCF reads under RESEARCH_AS_OF, for observations and documents alike.
- A DERIVED net debt built from S0b-5 components is consumable only if it passes C1.
- A finite candidate that fails C1 becomes a comparison-only claim. It takes part in disagreement detection,
  but never supplies the value, establishes agreement or becomes the representative.
- An invalid-valued candidate is never removed; the engine's existing checks decide.
- FACT net debt, other producers' derivations and explicit overrides keep their existing behaviour.
- Nothing stored is ever modified.

All observations are SYNTHETIC fixtures. They are not market evidence.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from investment_engine.expectations.errors import ReverseDCFConfigurationError
from investment_engine.expectations.reverse_dcf import _ResolutionReason, _resolve_net_debt
from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.market_data import metric_observations_from_xbrl_facts
from tests.expectations.fixtures import add_metric, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_derived_observation, make_document, make_fact_observation

COMPANY = "CO"
E = utc(2025, 12, 31)
PUB = {"K": utc(2026, 2, 20, 21), "Q": utc(2026, 5, 1, 21), "Q2": utc(2026, 8, 1, 21)}
REC = utc(2026, 9, 1)
AS_OF = utc(2026, 10, 1)
BLOCKED = (GapStatus.INSUFFICIENT_EVIDENCE, GapStatus.CONFLICTING_EVIDENCE)


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    fields = dict(target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
                  forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
                  market_price_override=100.0)
    fields.update(overrides)
    return ReverseDCFAssumptions(**fields)


class Store:
    """A synthetic engine store: revenue and diluted shares at E (manual facts), plus net-debt evidence bound to
    synthetic filing documents. Every add passes the repository's own provenance checks."""

    def __init__(self) -> None:
        self.bundle = new_engine_bundle()
        self.n = 0
        add_metric(self.bundle, "REV", "REVENUE", COMPANY, 1000.0, effective_at=E, publicly_available_at=utc(2026, 2, 21))
        add_metric(self.bundle, "SHARES", "DILUTED_SHARES_OUTSTANDING", COMPANY, 100.0, effective_at=E,
                   publicly_available_at=utc(2026, 2, 21))

    def document(self, key: str, source_type: str = "SEC_XBRL_FILING") -> str:
        doc_id = f"{source_type}-{key}"
        if self.bundle["documents"].get_version(doc_id) is None:
            self.bundle["documents"].add(make_document(doc_id, f"synthetic {source_type} {key}", source_type=source_type,
                                                       publicly_available_at=PUB[key], ingested_at=REC, recorded_at=REC))
        return doc_id

    def fact(self, metric_id: str, value, key: str = "K", *, company: str = COMPANY, date: dt.datetime = E,
             source_type: str = "SEC_XBRL_FILING", source_id: str | None = None):
        self.n += 1
        observation = make_fact_observation(
            f"F{self.n:03d}-{metric_id}", metric_id, company, value, effective_at=date, publicly_available_at=PUB[key],
            ingested_at=REC, recorded_at=REC, source_id=source_id or self.document(key, source_type))
        self.bundle["metric_observations"].add(observation)
        return observation

    def derived(self, metric_id: str, value, inputs, *, company: str = COMPANY, date: dt.datetime = E):
        self.n += 1
        observation = make_derived_observation(
            f"D{self.n:03d}-{metric_id}", metric_id, company, value, effective_at=date,
            publicly_available_at=max(i.publicly_available_at for i in inputs), ingested_at=REC, recorded_at=REC,
            input_observation_ids=tuple(i.observation_id for i in inputs))
        self.bundle["metric_observations"].add(observation)
        return observation

    def r2(self, key: str = "K", ltdn: float = 700.0, dc: float = 100.0, cash: float = 200.0, value: float | None = None):
        inputs = [self.fact("LONG_TERM_DEBT_NONCURRENT", ltdn, key), self.fact("DEBT_CURRENT", dc, key),
                  self.fact("CASH_AND_EQUIVALENTS", cash, key)]
        return self.derived("NET_DEBT", ltdn + dc - cash if value is None else value, inputs)

    def excluded(self, value: float, key: str = "K"):
        """A finite in-scope NET_DEBT that C1 refuses: its components are DERIVED (INPUT_NOT_FACT)."""
        base = self.fact("SYNTH_BASE_INPUT", 1.0, key)
        parts = [self.derived(m, v, [base]) for m, v in
                 (("LONG_TERM_DEBT_NONCURRENT", 700.0), ("DEBT_CURRENT", 100.0), ("CASH_AND_EQUIVALENTS", 200.0))]
        return self.derived("NET_DEBT", value, parts)

    def evaluate(self, as_of: dt.datetime = AS_OF, **assumption_overrides):
        return self.bundle["engine"].evaluate(company_id=COMPANY, security_id="SEC-CO", as_of=as_of,
                                              assumptions=_assumptions(**assumption_overrides))


def _resolved(test: unittest.TestCase, gap, value: float) -> None:
    test.assertNotIn(gap.gap_status, BLOCKED, gap.uncertainty.notes)
    test.assertEqual(gap.assumptions["net_debt"], value)


def _blocked(test: unittest.TestCase, gap, status: GapStatus, *tokens: str) -> None:
    test.assertEqual(gap.gap_status, status, gap.uncertainty.notes)
    for token in tokens:
        test.assertIn(token, gap.uncertainty.notes)


class LegacyAndFreshStoreTests(unittest.TestCase):
    def test_e1_a_valid_component_derivation_resolves(self) -> None:
        store = Store()
        net_debt = store.r2()
        gap = store.evaluate()
        _resolved(self, gap, 600.0)
        self.assertIn(net_debt.observation_id, gap.evidence)

    def test_e2_a_legacy_combined_total_only_derivation_is_a_comparison_only_claim(self) -> None:
        # Shape of today's producer output for a standalone combined total (HON/UNH-like).
        store = Store()
        legacy = store.derived("NET_DEBT", 700.0, [store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 900.0),
                                                   store.fact("CASH_AND_EQUIVALENTS", 200.0)])
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]",
                 "R1_WITHOUT_A_CONSISTENT_COMPONENT_REPRESENTATION_IN_THE_SAME_FILING")
        self.assertIn(legacy.observation_id, gap.evidence)

    def test_e3_a_legacy_combined_total_basis_with_a_consistent_component_representation_is_consumable(self) -> None:
        store = Store()
        store.fact("LONG_TERM_DEBT_NONCURRENT", 700.0)
        store.fact("DEBT_CURRENT", 100.0)
        legacy = store.derived("NET_DEBT", 600.0, [store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 800.0),
                                                   store.fact("CASH_AND_EQUIVALENTS", 200.0)])
        gap = store.evaluate()
        _resolved(self, gap, 600.0)
        self.assertIn(legacy.observation_id, gap.evidence)

    def test_e4_a_stale_component_derivation_beside_a_disagreeing_combined_total_is_comparison_only(self) -> None:
        # A components-first store: R2 was derived before the filing's combined total (900) was recorded.
        store = Store()
        stale = store.r2()
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 900.0)
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]", "REPRESENTATIONS_DISAGREE")
        self.assertIn(stale.observation_id, gap.evidence)

    def test_end_to_end_both_partial_ingestion_orders_of_the_repaired_producer(self) -> None:
        responses = {
            "combined": {("us-gaap", "DebtLongtermAndShorttermCombinedAmount"): 900.0, ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): 200.0},
            "components": {("us-gaap", "LongTermDebtNoncurrent"): 700.0, ("us-gaap", "DebtCurrent"): 100.0,
                           ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): 200.0},
        }
        accession = "0007777-26-000001"
        for order in (("combined", "components"), ("components", "combined")):
            with self.subTest(order=order):
                store = Store()
                for n, part in enumerate(order):
                    metric_observations_from_xbrl_facts(
                        company_id=COMPANY, cik=7777,
                        concept_responses={pair: {"units": {"USD": [{"end": "2025-12-31", "val": v, "accn": accession}]}}
                                           for pair, v in responses[part].items()},
                        filing_accepted_at={accession: PUB["K"]}, documents=store.bundle["documents"],
                        metric_observations=store.bundle["metric_observations"], chunks=store.bundle["chunks"],
                        period_identities=store.bundle["period_identities"], run_id=f"run-{n}",
                        methodology_version="synthetic", ingested_at=utc(2026, 9, 1 + n), recorded_at=utc(2026, 9, 1 + n))
                gap = store.evaluate()
                # Either way the filing's combined total (900) and components (800) disagree, so no net debt is
                # usable: no derivation exists (combined first), or the stale R2 derivation is comparison-only.
                self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE, gap.uncertainty.notes)


class ComparisonOnlyTests(unittest.TestCase):
    def test_e5_a_usable_600_and_an_excluded_finite_650_conflict(self) -> None:
        store = Store()
        usable = store.r2()
        excluded = store.excluded(650.0, "Q")
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.CONFLICTING_EVIDENCE, "[VALUE_CONFLICT]", "INPUT_NOT_FACT", excluded.observation_id)
        self.assertTrue({usable.observation_id, excluded.observation_id} <= set(gap.evidence))

    def test_e6_a_usable_600_and_an_excluded_finite_600_resolve_from_the_usable_one_only(self) -> None:
        store = Store()
        usable = store.r2()
        excluded = store.excluded(600.0, "Q")
        gap = store.evaluate()
        _resolved(self, gap, 600.0)
        self.assertTrue({usable.observation_id, excluded.observation_id} <= set(gap.evidence))
        self.assertIn("comparison-only claim(s)", gap.uncertainty.notes)
        self.assertIn(f"{excluded.observation_id} (600.0): INPUT_NOT_FACT", gap.uncertainty.notes)
        resolution = _resolve_net_debt(store.bundle["metric_observations"], store.bundle["documents"], "NET_DEBT", COMPANY, AS_OF, E)
        self.assertEqual(resolution.observation.observation_id, usable.observation_id)

    def test_e7_one_excluded_finite_candidate_is_never_used(self) -> None:
        store = Store()
        excluded = store.excluded(600.0)
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]")
        self.assertIn(excluded.observation_id, gap.evidence)
        self.assertIsNone(gap.assumptions["net_debt"])

    def test_e8_two_excluded_finite_candidates_that_differ_conflict(self) -> None:
        store = Store()
        store.excluded(600.0)
        store.excluded(650.0, "Q")
        _blocked(self, store.evaluate(), GapStatus.CONFLICTING_EVIDENCE, "[VALUE_CONFLICT]")

    def test_two_excluded_finite_candidates_that_agree_are_still_insufficient(self) -> None:
        store = Store()
        store.excluded(600.0)
        store.excluded(600.0, "Q")
        _blocked(self, store.evaluate(), GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]")


class InvalidValueTests(unittest.TestCase):
    def test_e9_a_non_finite_fact_net_debt_keeps_the_engines_numeric_refusal(self) -> None:
        for value in (float("nan"), float("inf"), "600", None, True):
            with self.subTest(value=value):
                store = Store()
                store.fact("NET_DEBT", value)
                _blocked(self, store.evaluate(), GapStatus.INSUFFICIENT_EVIDENCE, "is not a finite number")

    def test_e9_an_in_scope_candidate_with_an_invalid_value_is_retained_for_the_numeric_check(self) -> None:
        store = Store()
        store.r2(value=float("nan"))
        _blocked(self, store.evaluate(), GapStatus.INSUFFICIENT_EVIDENCE, "[NON_NUMERIC]",
                 "retained for the engine's numeric check despite a C1 finding", "VALUE_NOT_REPRODUCED")

    def test_e9_an_excluded_finite_claim_beside_an_invalid_value_conflicts_by_the_engines_comparison(self) -> None:
        store = Store()
        store.fact("NET_DEBT", "x")
        store.excluded(600.0, "Q")
        _blocked(self, store.evaluate(), GapStatus.CONFLICTING_EVIDENCE, "[VALUE_CONFLICT]")

    def test_e9_two_nan_claims_conflict_as_the_engine_already_decides(self) -> None:
        store = Store()
        store.fact("NET_DEBT", float("nan"))
        store.fact("NET_DEBT", float("nan"), "Q")
        _blocked(self, store.evaluate(), GapStatus.CONFLICTING_EVIDENCE, "disagree")


class UnsupportedShapeTests(unittest.TestCase):
    def _assert_excluded(self, build, finding: str) -> None:
        store = Store()
        build(store)
        _blocked(self, store.evaluate(), GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]", finding)

    def test_e10_each_unsupported_shape_is_excluded_with_its_reason(self) -> None:
        cases = {
            "INPUT_NOT_FACT": lambda s: s.excluded(600.0),
            "INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING": lambda s: s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0, source_type="PRESS_RELEASE"),
                s.fact("DEBT_CURRENT", 100.0, source_type="PRESS_RELEASE"),
                s.fact("CASH_AND_EQUIVALENTS", 200.0, source_type="PRESS_RELEASE")]),
            "INPUTS_FROM_MORE_THAN_ONE_FILING": lambda s: s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0), s.fact("DEBT_CURRENT", 100.0),
                s.fact("CASH_AND_EQUIVALENTS", 200.0, "Q")]),
            "INPUT_COMPANY_MISMATCH": lambda s: s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0, company="OTHERCO"), s.fact("DEBT_CURRENT", 100.0),
                s.fact("CASH_AND_EQUIVALENTS", 200.0)]),
            "INPUT_DATE_MISMATCH": lambda s: s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0, date=utc(2025, 9, 30)), s.fact("DEBT_CURRENT", 100.0),
                s.fact("CASH_AND_EQUIVALENTS", 200.0)]),
            "INPUT_NOT_FINITE": lambda s: s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", float("nan")), s.fact("DEBT_CURRENT", 100.0),
                s.fact("CASH_AND_EQUIVALENTS", 200.0)]),
            "NOT_EXACTLY_ONE_REPRESENTATION_AND_ONE_CASH_INPUT (two cash inputs)": lambda s: s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0), s.fact("DEBT_CURRENT", 100.0), s.fact("CASH_AND_EQUIVALENTS", 200.0),
                s.fact("CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS", 0.0)]),
            "NOT_EXACTLY_ONE_REPRESENTATION_AND_ONE_CASH_INPUT (an extra debt input)": lambda s: s.derived("NET_DEBT", 640.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0), s.fact("DEBT_CURRENT", 100.0), s.fact("SHORT_TERM_BORROWINGS", 40.0),
                s.fact("CASH_AND_EQUIVALENTS", 200.0)]),
            "VALUE_NOT_REPRODUCED": lambda s: s.r2(value=650.0),
            "CASH_NOT_PRIORITY": lambda s: (s.fact("CASH_AND_EQUIVALENTS", 210.0), s.derived("NET_DEBT", 600.0, [
                s.fact("LONG_TERM_DEBT_NONCURRENT", 700.0), s.fact("DEBT_CURRENT", 100.0),
                s.fact("CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS", 200.0)])),
            "LONG_TERM_DEBT_CROSS_CHECK_FAILED": lambda s: (s.fact("LONG_TERM_DEBT", 999.0), s.fact("LONG_TERM_DEBT_CURRENT", 60.0), s.r2()),
            "INCONSISTENT_COMPONENT_VISIBLE": lambda s: (s.fact("DEBT_CURRENT", 150.0), s.r2()),
        }
        for label, build in cases.items():
            with self.subTest(label):
                self._assert_excluded(build, label.split(" (")[0])

    def test_e10_without_a_documents_repository_in_scope_candidates_fail_closed(self) -> None:
        store = Store()
        store.r2()
        resolution = _resolve_net_debt(store.bundle["metric_observations"], None, "NET_DEBT", COMPANY, AS_OF, E)
        self.assertIs(resolution.reason, _ResolutionReason.NET_DEBT_NOT_REVALIDATED)
        self.assertIn("INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING", resolution.note)


class ConflictAndGuardTests(unittest.TestCase):
    """RFC §3.4 precedence: a conflict is never erased by the guard; the guard alone is an insufficiency."""

    def test_e11_conflict_and_guard_combinations(self) -> None:
        def two_candidates_and(builder):
            def build(s):
                s.r2()
                s.excluded(650.0, "Q")
                builder(s)
            return build

        cases = {
            "value conflict + guard": (two_candidates_and(lambda s: s.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2")),
                                       GapStatus.CONFLICTING_EVIDENCE, ["[VALUE_CONFLICT]", "unreconciled combined debt total"]),
            "value + cash conflict + guard": (two_candidates_and(lambda s: (s.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2"),
                                                                            s.fact("CASH_AND_EQUIVALENTS", 250.0, "Q2"))),
                                              GapStatus.CONFLICTING_EVIDENCE,
                                              ["[VALUE_CONFLICT]", "same-concept cash conflict", "unreconciled combined debt total"]),
            "cash conflict + guard": (lambda s: (s.r2(), s.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2"),
                                                 s.fact("CASH_AND_EQUIVALENTS", 250.0, "Q2")),
                                      GapStatus.CONFLICTING_EVIDENCE, ["[CASH_VALUE_CONFLICT]", "unreconciled combined debt total"]),
            "value conflict, combined total reconciles one candidate only": (
                lambda s: (s.r2(), s.r2("Q", ltdn=800.0), s.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 800.0, "Q2")),
                GapStatus.CONFLICTING_EVIDENCE, ["[VALUE_CONFLICT]", "unreconciled combined debt total"]),
            "guard only": (lambda s: (s.r2(), s.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2")),
                           GapStatus.INSUFFICIENT_EVIDENCE, ["[UNRECONCILED_COMBINED_DEBT_TOTAL]"]),
            "value conflict only": (lambda s: (s.r2(), s.r2("Q", ltdn=800.0)), GapStatus.CONFLICTING_EVIDENCE, ["disagree"]),
            "cash conflict only": (lambda s: (s.r2(), s.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 800.0, "Q2"),
                                              s.fact("CASH_AND_EQUIVALENTS", 250.0, "Q2")),
                                   GapStatus.CONFLICTING_EVIDENCE, ["[CASH_VALUE_CONFLICT]"]),
        }
        for label, (build, status, tokens) in cases.items():
            with self.subTest(label):
                store = Store()
                build(store)
                _blocked(self, store.evaluate(), status, *tokens)

    def test_an_equal_combined_total_is_noted_as_numerical_equality_only(self) -> None:
        store = Store()
        store.r2()
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 800.0, "Q2")
        gap = store.evaluate()
        _resolved(self, gap, 600.0)
        self.assertIn("numerical equality only", gap.uncertainty.notes)

    def test_a_combined_total_with_cash_under_another_cash_concept_is_not_compared(self) -> None:
        store = Store()
        store.r2()
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2")
        store.fact("CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS", 210.0, "Q2")
        _blocked(self, store.evaluate(), GapStatus.INSUFFICIENT_EVIDENCE, "[UNRECONCILED_COMBINED_DEBT_TOTAL]",
                 "different cash concept, which is not compared")


class ScopeTests(unittest.TestCase):
    def test_e12_out_of_scope_producers_are_unchanged_and_not_guarded(self) -> None:
        store = Store()
        store.fact("NET_DEBT", 650.0)
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 900.0)
        _resolved(self, store.evaluate(), 650.0)
        store = Store()
        store.derived("NET_DEBT", 500.0, [store.fact("OTHER_PRODUCER_DEBT", 700.0), store.fact("OTHER_PRODUCER_CASH", 200.0)])
        _resolved(self, store.evaluate(), 500.0)

    def test_e12_an_out_of_scope_candidate_disagreeing_with_an_in_scope_one_conflicts(self) -> None:
        store = Store()
        store.r2()
        store.fact("NET_DEBT", 650.0, "Q")
        _blocked(self, store.evaluate(), GapStatus.CONFLICTING_EVIDENCE, "disagree")

    def test_e12_explicit_overrides_keep_their_validation_and_bypass_resolution(self) -> None:
        for value in (float("nan"), float("inf")):
            with self.assertRaises(ReverseDCFConfigurationError):
                _assumptions(net_debt_override=value)
        store = Store()
        store.excluded(600.0)
        _resolved(self, store.evaluate(net_debt_override=123.0), 123.0)


class TemporalBoundaryTests(unittest.TestCase):
    def test_e13_an_excluded_claim_from_a_later_filing_matters_only_once_public(self) -> None:
        store = Store()
        store.r2()
        store.excluded(650.0, "Q")  # Q public 2026-05-01
        _resolved(self, store.evaluate(as_of=utc(2026, 4, 1)), 600.0)
        _blocked(self, store.evaluate(as_of=utc(2026, 6, 1)), GapStatus.CONFLICTING_EVIDENCE, "[VALUE_CONFLICT]")

    def test_e13_a_combined_total_from_a_later_filing_matters_only_once_public(self) -> None:
        store = Store()
        store.r2()
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2")  # Q2 public 2026-08-01
        _resolved(self, store.evaluate(as_of=utc(2026, 7, 1)), 600.0)
        _blocked(self, store.evaluate(as_of=utc(2026, 9, 1)), GapStatus.INSUFFICIENT_EVIDENCE, "[UNRECONCILED_COMBINED_DEBT_TOTAL]")

    def test_e13_documents_are_read_under_the_same_point_in_time_semantics(self) -> None:
        # The filing document's version is superseded (a later public version of the same logical document).
        # Under RESEARCH_AS_OF the superseded version is no longer the visible one, so components bound to it no
        # longer establish a filing binding.
        store = Store()
        net_debt = store.r2()
        raw = RawDocumentContent("synthetic SEC_XBRL_FILING K, version 2")
        store.bundle["documents"].add(SourceDocument(
            document_version_id="SEC_XBRL_FILING-K-v2", source_id="SEC_XBRL_FILING-K", source_type="SEC_XBRL_FILING",
            document_location="synthetic:K-v2", raw_content=raw, content_hash=raw.content_hash(),
            publicly_available_at=utc(2026, 6, 1), ingested_at=REC, recorded_at=REC))
        _resolved(self, store.evaluate(as_of=utc(2026, 5, 1)), 600.0)
        _blocked(self, store.evaluate(as_of=utc(2026, 7, 1)), GapStatus.INSUFFICIENT_EVIDENCE,
                 "INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING")
        self.assertIsNotNone(store.bundle["metric_observations"].get(net_debt.observation_id))

    def test_e14_the_latest_period_path_applies_the_same_contract_without_fallback(self) -> None:
        store = Store()
        store.r2()  # 2025-12-31, valid
        store.derived("NET_DEBT", 700.0, [store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 900.0, date=utc(2026, 3, 31)),
                                          store.fact("CASH_AND_EQUIVALENTS", 200.0, date=utc(2026, 3, 31))],
                      date=utc(2026, 3, 31))
        gap = store.evaluate(revenue_override=1000.0, diluted_shares_override=100.0)
        # No snapshot (both duration inputs overridden): the latest period (2026-03-31) holds only a combined-total
        # derivation, which C1 refuses, and the valid 2025-12-31 figure is never substituted.
        _blocked(self, gap, GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]", "the latest period")


class NoMutationTests(unittest.TestCase):
    def test_e15_evaluation_never_modifies_the_store(self) -> None:
        store = Store()
        store.r2()
        store.excluded(650.0, "Q")
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 850.0, "Q2")
        repository = store.bundle["metric_observations"]
        metrics = ("NET_DEBT", "DEBT_TOTAL_LONGTERM_AND_SHORTTERM", "LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT",
                   "CASH_AND_EQUIVALENTS", "REVENUE", "DILUTED_SHARES_OUTSTANDING")
        before = {m: repository.research_as_of(m, COMPANY, utc(2030, 1, 1)) for m in metrics}
        documents_before = store.bundle["documents"].research_as_of(utc(2030, 1, 1))
        for as_of in (utc(2026, 4, 1), utc(2026, 6, 1), AS_OF):
            store.evaluate(as_of=as_of)
        self.assertEqual({m: repository.research_as_of(m, COMPANY, utc(2030, 1, 1)) for m in metrics}, before)
        self.assertEqual(store.bundle["documents"].research_as_of(utc(2030, 1, 1)), documents_before)



# ---------------------------------------------------------------------------------------------------------------
# Owner review of #32 (2026-10-12): regressions reproducing each reported gap, added before the repair.
# ---------------------------------------------------------------------------------------------------------------

NET_DEBT_EVIDENCE = "net debt evidence: "


def _conflicting_revenue(store: Store) -> None:
    """A second, independent REVENUE claim at E that disagrees: revenue is then a VALUE_CONFLICT."""
    add_metric(store.bundle, "REV-2", "REVENUE", COMPANY, 1100.0, effective_at=E, publicly_available_at=utc(2026, 2, 21))


def _exclusion(observation, value: float, finding: str) -> str:
    return f"{observation.observation_id} ({value!r}): {finding}"


def _tied_versions(store: Store, metric_id: str, value: float, *, date: dt.datetime = E, claim_id: str = "TIED") -> None:
    """Two versions of one observation lineage with identical timestamps: a revision tie in both modes."""
    for suffix in ("A", "B"):
        store.bundle["metric_observations"].add(make_fact_observation(
            f"{claim_id}-{suffix}", metric_id, COMPANY, value, effective_at=date, publicly_available_at=PUB["K"],
            ingested_at=REC, recorded_at=REC, source_id=store.document("K"), claim_id=claim_id))


class ReviewGap2OtherInputRefusalTests(unittest.TestCase):
    """Gap 2: the net-debt evidence explanation is kept in every stored outcome, including a refusal another input
    causes. The primary blocker and the gap status are unchanged."""

    @unittest.expectedFailure
    def test_g2_a_revenue_conflict_keeps_the_comparison_only_exclusion_reason(self) -> None:
        # Valid net debt 600 plus a comparison-only 600 (INPUT_NOT_FACT); a revenue conflict blocks the evaluation.
        store = Store()
        store.r2()
        excluded = store.excluded(600.0, "Q")
        _conflicting_revenue(store)
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.CONFLICTING_EVIDENCE,
                 "blocked: independent FACT observations for metric_id='REVENUE' disagree",
                 NET_DEBT_EVIDENCE, _exclusion(excluded, 600.0, "INPUT_NOT_FACT"))
        self.assertTrue(gap.uncertainty.notes.startswith("blocked: independent FACT observations for metric_id='REVENUE'"))
        self.assertIn(excluded.observation_id, gap.evidence)

    @unittest.expectedFailure
    def test_g2_b_a_missing_price_keeps_the_comparison_only_exclusion_reason(self) -> None:
        store = Store()
        store.r2()
        excluded = store.excluded(600.0, "Q")
        gap = store.evaluate(market_price_override=None)
        _blocked(self, gap, GapStatus.INSUFFICIENT_EVIDENCE, "blocked: no price observation is visible",
                 NET_DEBT_EVIDENCE, _exclusion(excluded, 600.0, "INPUT_NOT_FACT"))
        self.assertIn(excluded.observation_id, gap.evidence)

    @unittest.expectedFailure
    def test_g2_c_a_blocked_net_debt_input_that_is_not_the_primary_blocker_keeps_its_exclusion_reason(self) -> None:
        # Net debt is itself refused (NET_DEBT_NOT_REVALIDATED), but the revenue conflict takes precedence.
        store = Store()
        excluded = store.excluded(600.0)
        _conflicting_revenue(store)
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.CONFLICTING_EVIDENCE,
                 "blocked: independent FACT observations for metric_id='REVENUE' disagree",
                 NET_DEBT_EVIDENCE, _exclusion(excluded, 600.0, "INPUT_NOT_FACT"))

    @unittest.expectedFailure
    def test_g2_d_a_net_debt_conflict_outside_the_contracts_refusals_keeps_the_guard_note(self) -> None:
        # Net debt is the primary blocker through the engine's own comparison (a validated 600 and an out-of-scope
        # FACT 650 disagree); the guard's numerical-equality note was lost.
        store = Store()
        store.r2()
        store.fact("NET_DEBT", 650.0, "Q")
        store.fact("DEBT_TOTAL_LONGTERM_AND_SHORTTERM", 800.0, "Q2")
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.CONFLICTING_EVIDENCE, "disagree", NET_DEBT_EVIDENCE, "numerical equality only")

    def test_g2_control_a_net_debt_refusal_that_is_the_primary_blocker_names_its_evidence_once(self) -> None:
        store = Store()
        excluded = store.excluded(600.0)
        gap = store.evaluate()
        _blocked(self, gap, GapStatus.INSUFFICIENT_EVIDENCE, "[NET_DEBT_NOT_REVALIDATED]")
        self.assertEqual(gap.uncertainty.notes.count(_exclusion(excluded, 600.0, "INPUT_NOT_FACT")), 1, gap.uncertainty.notes)

    def test_g2_control_an_other_input_refusal_with_no_net_debt_evidence_is_unchanged(self) -> None:
        store = Store()
        store.r2()
        _conflicting_revenue(store)
        gap = store.evaluate()
        self.assertEqual(gap.uncertainty.notes, "blocked: independent FACT observations for metric_id='REVENUE' disagree "
                                                "for the latest period")


class ReviewGap3ScopedReadConsumerTests(unittest.TestCase):
    """Gap 3 (consumer, RESEARCH_AS_OF): document and component reads are scoped to the relevant whole lineages
    before the shared resolver runs. An unrelated tie cannot abort valuation; a tie inside the scope still raises."""

    @unittest.expectedFailure
    def test_g3_an_unrelated_document_revision_tie_does_not_abort_valuation(self) -> None:
        store = Store()
        store.r2()
        for version_id in ("UNRELATED-v1", "UNRELATED-v2"):
            store.bundle["documents"].add(make_document(
                version_id, f"unrelated {version_id}", source_id="UNRELATED", publicly_available_at=utc(2026, 3, 1),
                ingested_at=REC, recorded_at=REC))
        _resolved(self, store.evaluate(), 600.0)

    @unittest.expectedFailure
    def test_g3_a_component_tie_at_another_period_does_not_abort_valuation(self) -> None:
        store = Store()
        store.r2()
        _tied_versions(store, "DEBT_CURRENT", 90.0, date=utc(2024, 12, 31))
        _resolved(self, store.evaluate(), 600.0)

    def test_g3_control_a_component_tie_at_the_evaluation_period_still_raises(self) -> None:
        store = Store()
        store.r2()
        _tied_versions(store, "DEBT_CURRENT", 100.0)
        with self.assertRaisesRegex(AmbiguousRevisionError, r"'TIED'\) are tied for the latest RESEARCH_AS_OF"):
            store.evaluate()

    def test_g3_control_a_tie_in_the_bound_filing_documents_lineage_still_raises(self) -> None:
        store = Store()
        store.r2()
        document_id = store.document("K")
        store.bundle["documents"].add(make_document(
            f"{document_id}-v2", "tied version", source_id=document_id, source_type="SEC_XBRL_FILING",
            publicly_available_at=PUB["K"], ingested_at=REC, recorded_at=REC))
        with self.assertRaisesRegex(AmbiguousRevisionError, rf"key '{document_id}' are tied for the latest RESEARCH_AS_OF"):
            store.evaluate()


if __name__ == "__main__":
    unittest.main()
