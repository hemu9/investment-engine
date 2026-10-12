"""Annual-period RFC stage 1, Change Discovery side (D4/D5): engine-enforced period identity for governed
(SEC XBRL duration) observations, at RESEARCH_AS_OF, with no lookup or constructor bypass
(docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md §6.4-§6.5; §12 cases 14, 15, 17, 21, 23,
25, 26, 28 (stage-1 part), 30, 39). Observations come from the REAL producer into real, bound stores. All
XBRL facts are SYNTHETIC fixtures, not market evidence."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import ChangeFamily, ComparabilityStatus, ObservationComparisonSemantics
from investment_engine.point_in_time.period_identity import GroupPeriodIdentityStatus, assess_group_period_identity
from investment_engine.point_in_time.temporal import AsOfMode
from tests.point_in_time.period_identity_fixtures import (
    K23,
    K24,
    K24B,
    Q25,
    TOTAL,
    COMPANY,
    add_manual_fact,
    fact,
    ingest,
    interrupted_ingest,
    new_bundle,
    utc,
    visible,
)

T1, T2 = utc(2026, 3, 1), utc(2026, 6, 1)
AS_OF = utc(2025, 3, 1)
FY23 = (TOTAL, "USD", fact("2023-01-01", "2023-12-31", 900, K23))  # 364 elapsed days
FY24 = (TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24))  # 365 elapsed days (a leap year)


def _evaluate(bundle, *, metric_id="REVENUE", as_of=AS_OF):
    return bundle["change_discovery"].evaluate(
        company_id=COMPANY, security_id=COMPANY, metric_id=metric_id, change_family=ChangeFamily.DEMAND, as_of=as_of,
    )


def _annual(start, end, value, accn, unit="USD"):
    return (TOTAL, unit, fact(start, end, value, accn))


class CalendarComparisonTests(unittest.TestCase):
    def test_case_28_364_vs_365_days_stay_comparable(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [FY23, FY24], recorded_at=T1)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertAlmostEqual(candidate.magnitude, (1000 - 900) / 900 * 100)

    def test_case_28_every_comparison_involving_366_days_is_not_comparable(self) -> None:
        accepted = {"0007070-26-000001": utc(2026, 2, 20, 21), "0007070-25-000001": utc(2025, 2, 20, 21)}
        for prior_start, prior_class in (("2023-12-31", 365), ("2023-12-30", 366)):
            bundle = new_bundle()
            ingest(bundle, [_annual(prior_start, "2024-12-30", 1000, "0007070-25-000001"),
                            _annual("2024-12-31", "2026-01-01", 1100, "0007070-26-000001")],
                   recorded_at=T1, accepted_at=accepted)
            candidate = _evaluate(bundle, as_of=utc(2026, 3, 1))
            self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE, prior_class)
            self.assertIsNone(candidate.magnitude)
            self.assertEqual([p.reason for p in candidate.excluded_prior_periods], ["ANNUAL_LENGTH_CLASS_NOT_COMPARABLE"])

    def test_quarter_over_quarter_comparisons_need_equal_kind_and_unit_only(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [(TOTAL, "USD", fact("2024-10-01", "2024-12-31", 240, K24)),
                        (TOTAL, "USD", fact("2025-01-01", "2025-03-31", 260, Q25))], recorded_at=T1)
        candidate = _evaluate(bundle, metric_id="REVENUE_QUARTERLY", as_of=utc(2025, 6, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)


class VariantConflictTests(unittest.TestCase):
    def _usd_eur(self, eur_value, eur_first):
        rows = [_annual("2024-01-01", "2024-12-31", 1_000_000_000, K24), _annual("2024-01-01", "2024-12-31", eur_value, K24, "EUR")]
        bundle = new_bundle()
        ingest(bundle, [FY23] + (list(reversed(rows)) if eur_first else rows), recorded_at=T1)
        return _evaluate(bundle)

    def test_case_14_differing_numbers_give_conflicting_evidence_in_both_orders(self) -> None:
        outcomes = [self._usd_eur(900_000_000, eur_first) for eur_first in (False, True)]
        for candidate in outcomes:
            self.assertIs(candidate.comparability_status, ComparabilityStatus.CONFLICTING_EVIDENCE)
        self.assertEqual(outcomes[0].change_summary, outcomes[1].change_summary)

    def test_case_15_equal_numbers_in_different_units_are_not_comparable_in_both_orders(self) -> None:
        for eur_first in (False, True):
            candidate = self._usd_eur(1_000_000_000, eur_first)
            self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
            self.assertIn("INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD", candidate.change_summary)

    def test_case_17_a_later_run_variant_conflicts_in_new_evaluations_only(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [FY23, FY24], recorded_at=T1)
        before = _evaluate(bundle)
        self.assertIs(before.comparability_status, ComparabilityStatus.COMPARABLE)
        ingest(bundle, [_annual("2024-01-01", "2024-12-31", 1050, K24)], recorded_at=T2)
        after = _evaluate(bundle)
        self.assertIs(after.comparability_status, ComparabilityStatus.CONFLICTING_EVIDENCE)
        self.assertIs(bundle["candidates"].get(before.candidate_id), before)  # the stored evaluation is unchanged

    def test_case_30_the_smg_shape_with_equal_values_is_not_comparable(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [FY23, FY24, _annual("2024-01-02", "2024-12-31", 1000, K24B)], recorded_at=T1)
        candidate = _evaluate(bundle, as_of=utc(2025, 4, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertIn("INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD", candidate.change_summary)


class MissingIdentityAndBypassTests(unittest.TestCase):
    def test_case_21_an_interrupted_write_is_refused(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [FY23], recorded_at=T1)
        interrupted_ingest(bundle, [FY24], recorded_at=T1, predicate=lambda o: True)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertIn("PERIOD_IDENTITY_MISSING", candidate.change_summary)

    def test_case_23_both_sides_missing_is_unknown_never_a_match(self) -> None:
        bundle = new_bundle(engine_period_identities=False)
        ingest(bundle, [FY23, FY24], recorded_at=T1)
        self.assertIs(_evaluate(bundle).comparability_status, ComparabilityStatus.UNKNOWN)
        bundle = new_bundle()
        interrupted_ingest(bundle, [FY23], recorded_at=T1, predicate=lambda o: True)
        interrupted_ingest(bundle, [FY24], recorded_at=T1, predicate=lambda o: True)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertIsNone(candidate.magnitude)

    def test_case_25_no_lookup_or_constructor_choice_bypasses_enforcement(self) -> None:
        for lookup in (None, lambda observation: None):
            kwargs = {} if lookup is None else {"lookup": lookup}
            bundle = new_bundle(engine_period_identities=False, **kwargs)
            ingest(bundle, [FY23, FY24], recorded_at=T1)
            self.assertIs(_evaluate(bundle).comparability_status, ComparabilityStatus.UNKNOWN)
        # A lookup claiming semantics cannot produce a comparison without verified records either (the lookup is
        # never consulted for governed observations: owner clarification of D4, 2026-10-11).
        claiming = new_bundle(engine_period_identities=False,
                              lookup=lambda observation: ObservationComparisonSemantics(unit="USD", comparison_basis="YOY"))
        ingest(claiming, [FY23, FY24], recorded_at=T1)
        self.assertIs(_evaluate(claiming).comparability_status, ComparabilityStatus.UNKNOWN)

    def test_case_26_non_governed_observations_behave_exactly_as_before(self) -> None:
        results = []
        for engine_period_identities in (True, False):
            bundle = new_bundle(engine_period_identities=engine_period_identities)
            add_manual_fact(bundle, "PR-FY23", "REVENUE", 900.0, effective_at=utc(2023, 12, 31), publicly_available_at=utc(2024, 2, 1))
            add_manual_fact(bundle, "PR-FY24", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
            candidate = _evaluate(bundle)
            results.append((candidate.comparability_status, candidate.magnitude, candidate.change_summary))
        self.assertEqual(results[0], results[1])
        self.assertIs(results[0][0], ComparabilityStatus.COMPARABLE)

    def test_a_governed_period_is_never_compared_with_a_non_governed_one(self) -> None:
        bundle = new_bundle()
        add_manual_fact(bundle, "PR-FY23", "REVENUE", 900.0, effective_at=utc(2023, 12, 31), publicly_available_at=utc(2024, 2, 1))
        ingest(bundle, [FY24], recorded_at=T1)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual([p.reason for p in candidate.excluded_prior_periods], ["PERIOD_IDENTITY_MISSING"])

    def test_a_mixed_governed_and_non_governed_period_is_unknown(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [FY23, FY24], recorded_at=T1)
        add_manual_fact(bundle, "PR-FY24", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 25))
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertIn("MIXED_PERIOD_IDENTITY_GOVERNANCE", candidate.change_summary)

    def test_units_must_match_across_periods(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [_annual("2023-01-01", "2023-12-31", 900, K23, "EUR"), FY24], recorded_at=T1)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertEqual([p.reason for p in candidate.excluded_prior_periods], ["UNIT_MISMATCH"])

    def test_the_scan_stops_at_the_first_unusable_prior_period(self) -> None:
        bundle = new_bundle()
        accepted = {"0007070-23-000001": utc(2023, 2, 20, 21), K23: utc(2024, 2, 20, 21), K24: utc(2025, 2, 20, 21)}
        ingest(bundle, [_annual("2022-01-01", "2022-12-31", 800, "0007070-23-000001"), FY24], recorded_at=T1, accepted_at=accepted)
        interrupted_ingest(bundle, [FY23], recorded_at=T1, predicate=lambda o: True, accepted_at=accepted)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual([(p.effective_at, p.reason) for p in candidate.excluded_prior_periods],
                         [(utc(2023, 12, 31), "PERIOD_IDENTITY_MISSING")])  # never a silent comparison with 2022


class LookupIsolationTests(unittest.TestCase):
    """Owner clarification of D4 (2026-10-11): governed observations use the engine-resolved period identity
    exclusively, and the caller's lookup is never invoked for them. Non-governed observations keep the lookup."""

    def test_a_raising_lookup_is_never_invoked_for_governed_observations(self) -> None:
        calls = []

        def raising(observation):
            calls.append(observation.observation_id)
            raise RuntimeError("the caller lookup must not be consulted for a governed observation")

        bundle = new_bundle(lookup=raising)
        ingest(bundle, [FY23, FY24], recorded_at=T1)
        candidate = _evaluate(bundle)  # before the repair this raised from _period_identity_block
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual(calls, [])

    def test_semantics_a_lookup_claims_for_governed_observations_are_never_read(self) -> None:
        calls = []

        def claiming(observation):
            calls.append(observation.observation_id)
            return ObservationComparisonSemantics(unit="EUR", comparison_basis="YOY")

        bundle = new_bundle(lookup=claiming)
        ingest(bundle, [FY23, FY24], recorded_at=T1)
        candidate = _evaluate(bundle)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)  # engine identity alone decides
        self.assertEqual(calls, [])
        without_records = new_bundle(lookup=claiming, engine_period_identities=False)
        ingest(without_records, [FY23, FY24], recorded_at=T1)
        self.assertIs(_evaluate(without_records).comparability_status, ComparabilityStatus.UNKNOWN)  # still no bypass
        self.assertEqual(calls, [])

    def test_non_governed_observations_keep_the_lookup(self) -> None:
        for semantics, expected in (
            (lambda o: None, ComparabilityStatus.COMPARABLE),
            (lambda o: ObservationComparisonSemantics(unit="USD" if o.observation_id == "PR-FY24" else "EUR",
                                                      comparison_basis="LEVEL"), ComparabilityStatus.NOT_COMPARABLE),
        ):
            calls = []

            def lookup(observation, semantics=semantics):
                calls.append(observation.observation_id)
                return semantics(observation)

            bundle = new_bundle(lookup=lookup)
            add_manual_fact(bundle, "PR-FY23", "REVENUE", 900.0, effective_at=utc(2023, 12, 31), publicly_available_at=utc(2024, 2, 1))
            add_manual_fact(bundle, "PR-FY24", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
            self.assertIs(_evaluate(bundle).comparability_status, expected)
            self.assertEqual(set(calls), {"PR-FY23", "PR-FY24"})


class TtmComparisonTests(unittest.TestCase):
    def test_case_39_governed_ttms_are_never_compared(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [FY24, (TOTAL, "USD", fact("2024-01-01", "2024-03-31", 250, Q25)),
                        (TOTAL, "USD", fact("2025-01-01", "2025-03-31", 260, Q25))], recorded_at=T1)
        (ttm,) = visible(bundle, "REVENUE_TTM")
        candidate = _evaluate(bundle, metric_id="REVENUE_TTM", as_of=utc(2025, 6, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.INSUFFICIENT_EVIDENCE)  # FACT-only, unchanged
        self.assertIsNone(candidate.current_state)
        assessment = assess_group_period_identity(
            [ttm], documents=bundle["documents"], period_identities=bundle["period_identities"], as_of=utc(2025, 6, 1),
            mode=AsOfMode.RESEARCH,
        )
        self.assertIs(assessment.status, GroupPeriodIdentityStatus.TTM_COMPARISON_NOT_APPROVED)


if __name__ == "__main__":
    unittest.main()
