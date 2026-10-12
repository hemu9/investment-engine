"""Annual-period RFC stage 1, reverse-DCF side (D4/D5): governed revenue and diluted-share inputs need a
verified period identity that the engine resolves itself; variant, unit and identity conflicts stay visible;
revenue and shares must cohere; the approved base policy; overrides; the unchanged TTM guard
(docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md §6.4-§6.5; §12 cases 14-17, 21, 24-26,
30-32, 34, 40). Inputs come from the REAL producer into real, bound stores. All XBRL facts are SYNTHETIC
fixtures, not market evidence."""

from __future__ import annotations

import unittest

from investment_engine.expectations import GapStatus
from investment_engine.point_in_time.period_identity import ReportedPeriodKind
from tests.point_in_time.period_identity_fixtures import (
    COMPANY,
    K24,
    K24B,
    Q25,
    SHARES,
    TOTAL,
    add_manual_fact,
    assumptions,
    fact,
    ingest,
    interrupted_ingest,
    new_bundle,
    record_of,
    utc,
    visible,
)

T1, T2 = utc(2026, 3, 1), utc(2026, 6, 1)
AS_OF = utc(2025, 3, 1)
BLOCKED = (GapStatus.INSUFFICIENT_EVIDENCE, GapStatus.CONFLICTING_EVIDENCE)


def revenue(value=1000, accn=K24, start="2024-01-01", end="2024-12-31", unit="USD"):
    return (TOTAL, unit, fact(start, end, value, accn))


def shares(value=100, accn=K24, start="2024-01-01", end="2024-12-31"):
    return (SHARES, "shares", fact(start, end, value, accn))


def _with_net_debt(bundle, end=utc(2024, 12, 31), available=utc(2025, 2, 20, 21)):
    add_manual_fact(bundle, f"ND-{end.date()}", "NET_DEBT", 0.0, effective_at=end, publicly_available_at=available)
    return bundle


def _evaluate(bundle, as_of=AS_OF, **overrides):
    return bundle["reverse_dcf"].evaluate(company_id=COMPANY, security_id=COMPANY, as_of=as_of, assumptions=assumptions(**overrides))


class CalendarBaseTests(unittest.TestCase):
    def test_calendar_inputs_with_verified_identity_are_consumed(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(), shares()], recorded_at=T1)
        gap = _evaluate(bundle)
        self.assertNotIn(gap.gap_status, BLOCKED)
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)

    def test_366_day_bases_stay_consumable(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(start="2023-12-31"), shares(start="2023-12-31")], recorded_at=T1)
        (revenue_obs,) = visible(bundle, "REVENUE")
        self.assertEqual(record_of(bundle, revenue_obs).elapsed_days, 366)
        self.assertNotIn(_evaluate(bundle).gap_status, BLOCKED)


class VariantConflictTests(unittest.TestCase):
    def _usd_eur(self, eur_value, eur_first):
        bundle = _with_net_debt(new_bundle())
        rows = [revenue(1_000_000_000), revenue(eur_value, unit="EUR")]
        ingest(bundle, (list(reversed(rows)) if eur_first else rows) + [shares()], recorded_at=T1)
        return bundle, _evaluate(bundle)

    def test_case_14_differing_numbers_are_a_value_conflict_in_both_orders(self) -> None:
        for eur_first in (False, True):
            bundle, gap = self._usd_eur(900_000_000, eur_first)
            self.assertIs(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
            self.assertTrue({o.observation_id for o in visible(bundle, "REVENUE")} <= set(gap.evidence))
            self.assertIn("disagree", gap.uncertainty.notes)

    def test_case_15_equal_numbers_in_different_units_are_a_reported_identity_conflict(self) -> None:
        for eur_first in (False, True):
            bundle, gap = self._usd_eur(1_000_000_000, eur_first)
            self.assertIs(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
            self.assertIn("source_unit", gap.uncertainty.notes)
            self.assertTrue({o.observation_id for o in visible(bundle, "REVENUE")} <= set(gap.evidence))

    def test_case_16_same_unit_differing_values_in_one_accession(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(1000), revenue(1010), shares()], recorded_at=T1)
        self.assertIs(_evaluate(bundle).gap_status, GapStatus.CONFLICTING_EVIDENCE)

    def test_case_17_a_later_run_variant_conflicts_and_the_stored_gap_is_unchanged(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(1000), shares()], recorded_at=T1)
        before = _evaluate(bundle)
        ingest(bundle, [revenue(1050)], recorded_at=T2)
        after = _evaluate(bundle)
        self.assertIs(after.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertNotIn(before.gap_status, BLOCKED)
        self.assertIs(bundle["expectations_gaps"].get(before.expectations_gap_id), before)

    def test_case_30_the_smg_shape_with_equal_values_is_a_reported_identity_conflict(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(), revenue(accn=K24B, start="2024-01-02"), shares()], recorded_at=T1)
        gap = _evaluate(bundle, as_of=utc(2025, 4, 1))
        self.assertIs(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertIn("period_start", gap.uncertainty.notes)


class MissingIdentityTests(unittest.TestCase):
    def test_case_21_an_interrupted_write_is_refused(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [shares()], recorded_at=T1)
        orphan = interrupted_ingest(bundle, [revenue()], recorded_at=T1, predicate=lambda o: True)
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn(orphan.observation_id, gap.evidence)
        self.assertIn("no verified period identity", gap.uncertainty.notes)

    def test_case_24_both_inputs_missing_identity(self) -> None:
        bundle = _with_net_debt(new_bundle(engine_period_identities=False))
        ingest(bundle, [revenue(), shares()], recorded_at=T1)
        self.assertIs(_evaluate(bundle).gap_status, GapStatus.INSUFFICIENT_EVIDENCE)

    def test_case_25_without_documents_every_covered_fact_is_treated_as_governed(self) -> None:
        for engine_documents, expected_blocked in ((True, False), (False, True)):
            bundle = _with_net_debt(new_bundle(engine_documents=engine_documents))
            add_manual_fact(bundle, "PR-REV", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
            add_manual_fact(bundle, "PR-SH", "DILUTED_SHARES_OUTSTANDING", 100.0, effective_at=utc(2024, 12, 31),
                            publicly_available_at=utc(2025, 2, 1))
            self.assertEqual(_evaluate(bundle).gap_status in BLOCKED, expected_blocked)

    def test_case_26_non_governed_inputs_behave_exactly_as_before(self) -> None:
        gaps = []
        for engine_period_identities in (True, False):
            bundle = _with_net_debt(new_bundle(engine_period_identities=engine_period_identities))
            add_manual_fact(bundle, "PR-REV", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
            add_manual_fact(bundle, "PR-SH", "DILUTED_SHARES_OUTSTANDING", 100.0, effective_at=utc(2024, 12, 31),
                            publicly_available_at=utc(2025, 2, 1))
            gap = _evaluate(bundle)
            gaps.append((gap.gap_status, gap.implied_revenue_growth, gap.evidence))
        self.assertEqual(gaps[0], gaps[1])
        self.assertNotIn(gaps[0][0], BLOCKED)

    def test_a_group_mixing_governed_and_non_governed_members_is_refused(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(), shares()], recorded_at=T1)
        add_manual_fact(bundle, "PR-REV", "REVENUE", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 25))
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("mixes governed SEC XBRL observations", gap.uncertainty.notes)


class CoherenceAndOverrideTests(unittest.TestCase):
    def test_case_31_revenue_and_shares_with_different_starts_are_incoherent(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(start="2024-01-02"), shares()], recorded_at=T1)
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("differ in period start", gap.uncertainty.notes)
        ids = {o.observation_id for o in visible(bundle, "REVENUE")} | {o.observation_id for o in visible(bundle, "DILUTED_SHARES_OUTSTANDING")}
        self.assertTrue(ids <= set(gap.evidence))
        self.assertIsNone(gap.implied_revenue_growth)

    def test_case_32_an_override_carries_no_identity_and_waives_nothing_else(self) -> None:
        bundle = _with_net_debt(new_bundle())
        interrupted_ingest(bundle, [revenue()], recorded_at=T1, predicate=lambda o: True)
        self.assertIs(_evaluate(bundle, diluted_shares_override=100.0).gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(1000), revenue(1010)], recorded_at=T1)
        self.assertIs(_evaluate(bundle, diluted_shares_override=100.0).gap_status, GapStatus.CONFLICTING_EVIDENCE)
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(start="2024-01-02")], recorded_at=T1)  # no shares identity to cohere with
        self.assertNotIn(_evaluate(bundle, diluted_shares_override=100.0).gap_status, BLOCKED)

    def test_case_34_missing_net_debt_still_blocks(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [revenue(), shares()], recorded_at=T1)
        self.assertIs(_evaluate(bundle).gap_status, GapStatus.INSUFFICIENT_EVIDENCE)

    def test_case_40_ttm_valuation_stays_refused(self) -> None:
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(), (TOTAL, "USD", fact("2024-01-01", "2024-03-31", 250, Q25)),
                        (TOTAL, "USD", fact("2025-01-01", "2025-03-31", 260, Q25))], recorded_at=T1)
        (ttm,) = visible(bundle, "REVENUE_TTM")
        self.assertIs(record_of(bundle, ttm).period_kind, ReportedPeriodKind.TTM)
        gap = _evaluate(bundle, as_of=utc(2025, 6, 1), revenue_metric_id="REVENUE_TTM",
                        diluted_shares_metric_id="DILUTED_SHARES_OUTSTANDING_QUARTERLY")
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("K12", gap.uncertainty.notes)


class FreshnessDisclosureUnchangedTests(unittest.TestCase):
    def test_s0b7_interim_freshness_still_reads_interim_period_ends_without_identity_enforcement(self) -> None:
        """Flagged, not changed: S0b-7's approved metadata rule (version 2) reads quarter-only FACT period
        ends. Stage 1 does not alter it; an interim observation without a period identity still dates the
        disclosure. The valuation never reads it."""
        bundle = _with_net_debt(new_bundle())
        ingest(bundle, [revenue(), shares()], recorded_at=T1)
        interrupted_ingest(bundle, [(TOTAL, "USD", fact("2025-01-01", "2025-03-31", 260, Q25))], recorded_at=T1,
                           predicate=lambda o: True)
        gap = _evaluate(bundle, as_of=utc(2025, 6, 1))
        self.assertNotIn(gap.gap_status, BLOCKED)
        self.assertEqual(gap.latest_unused_interim_period_end, utc(2025, 3, 31))


if __name__ == "__main__":
    unittest.main()
