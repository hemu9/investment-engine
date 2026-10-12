"""Annual-period RFC stage 2 (D1/D9; owner implementation authorization 2026-10-12): classification rule version 2
recognizes ANNUAL iff end - start is in {363, 364, 365, 366, 370} elapsed days, for revenue and diluted shares
alike. Everything stage 1 built is unchanged: source binding, variants, validation, consumer guards, fail-closed
discovery, the TTM rule, the comparison matrix and the reverse-DCF base policy. Tests use the REAL producer and
both real engines on fresh, bound stores. All facts are SYNTHETIC fixtures for an invented filer, not market
evidence."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.change_discovery import ChangeFamily, ComparabilityStatus
from investment_engine.expectations import GapStatus
from investment_engine.point_in_time.period_identity import (
    AnnualLengthClass,
    PeriodIdentityValidationError,
    PeriodIdentityVariant,
    ReportedPeriodIdentity,
    ReportedPeriodKind,
    annual_length_class,
    classify_elapsed_days,
    parse_canonical_fact,
    validate_fact_duration_record,
)
from investment_engine.point_in_time.temporal import AsOfMode
from tests.point_in_time.period_identity_fixtures import (
    COMPANY,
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

RECORDED = utc(2026, 9, 1)
A22, A23, A24, A25, A25B, Q26 = (
    "0008080-23-000001", "0008080-24-000001", "0008080-25-000001", "0008080-26-000001", "0008080-26-000002",
    "0008080-26-000010",
)
ACCEPTED = {A22: utc(2023, 2, 20, 21), A23: utc(2024, 2, 20, 21), A24: utc(2025, 2, 20, 21),
            A25: utc(2026, 2, 20, 21), A25B: utc(2026, 3, 2, 21), Q26: utc(2026, 5, 1, 21)}


def span(end: str, days: int) -> tuple[str, str]:
    """(start, end) with `days` elapsed days (end - start)."""
    return (dt.date.fromisoformat(end) - dt.timedelta(days=days)).isoformat(), end


def revenue(end, days, value, accn, unit="USD"):
    return (TOTAL, unit, fact(*span(end, days), value, accn))


def shares(end, days, value, accn):
    return (SHARES, "shares", fact(*span(end, days), value, accn))


def _ingest(bundle, rows, recorded_at=RECORDED):
    return ingest(bundle, rows, recorded_at=recorded_at, accepted_at=ACCEPTED)


def _attach(bundle, observation, *, rule_version, recorded_at, kind=None):
    """A record for an observation left without one, built from its STORED chunk and added through the repository
    (full S1-S7 / V1-V6 validation), classified under `rule_version` -- how a stage-1 (version 1) record looks."""
    chunk = bundle["chunks"].get(observation.source_chunk_id)
    fact_ = parse_canonical_fact(chunk.raw_text.text)
    start, end = dt.date.fromisoformat(fact_["start"]), dt.date.fromisoformat(fact_["end"])
    elapsed = (end - start).days
    kind = kind or classify_elapsed_days(elapsed, rule_version=rule_version)
    record = ReportedPeriodIdentity(
        period_identity_id="PERIOD-" + observation.observation_id, observation_id=observation.observation_id,
        variant=PeriodIdentityVariant.FACT_DURATION, period_kind=ReportedPeriodKind(kind), period_start=start,
        period_end=end, elapsed_days=elapsed, annual_length_class=annual_length_class(elapsed) if kind == "ANNUAL" else None,
        classification_rule_id="XBRL_ELAPSED_DAYS_PERIOD_KIND", classification_rule_version=rule_version,
        publicly_available_at=observation.publicly_available_at, ingested_at=recorded_at, recorded_at=recorded_at,
        source_chunk_id=chunk.chunk_id, source_content_hash=chunk.content_hash, source_taxonomy=fact_["taxonomy"],
        source_concept=fact_["concept"], source_unit=fact_["unit"], source_accession=fact_["accn"],
    )
    bundle["period_identities"].add(record)
    return record


def _cde(bundle, as_of, metric_id="REVENUE"):
    return bundle["change_discovery"].evaluate(company_id=COMPANY, security_id=COMPANY, metric_id=metric_id,
                                               change_family=ChangeFamily.DEMAND, as_of=as_of)


def _rdcf(bundle, as_of, **overrides):
    return bundle["reverse_dcf"].evaluate(company_id=COMPANY, security_id=COMPANY, as_of=as_of,
                                          assumptions=assumptions(**overrides))


class RecognitionTests(unittest.TestCase):
    def test_363_and_370_day_years_are_annual_for_revenue_and_diluted_shares(self) -> None:
        for days, length_class in ((363, AnnualLengthClass.ELAPSED_363), (370, AnnualLengthClass.ELAPSED_370)):
            bundle = new_bundle()
            result = _ingest(bundle, [revenue("2024-12-29", days, 1000, A24), shares("2024-12-29", days, 100, A24)])
            self.assertEqual(sorted(o.metric_id for o in result.observations), ["DILUTED_SHARES_OUTSTANDING", "REVENUE"])
            for observation in result.observations:
                record = record_of(bundle, observation)
                self.assertEqual((record.period_kind, record.annual_length_class, record.elapsed_days,
                                  record.classification_rule_version), (ReportedPeriodKind.ANNUAL, length_class, days, "2"))
            # The reported values, never annualized or rescaled.
            self.assertEqual(sorted(o.reported_value for o in result.observations), [100.0, 1000.0])

    def test_neighbouring_spans_stay_rejected_for_both_metrics(self) -> None:
        for days in (362, 367, 368, 369, 371):
            bundle = new_bundle()
            result = _ingest(bundle, [revenue("2024-12-29", days, 1000, A24), shares("2024-12-29", days, 100, A24)])
            self.assertEqual(result.observations, (), days)
            self.assertEqual(sum("classified as OTHER" in s for s in result.skipped), 2, days)

    def test_quarter_and_year_to_date_routing_is_unchanged(self) -> None:
        bundle = new_bundle()
        result = _ingest(bundle, [revenue("2025-03-31", 89, 250, Q26), revenue("2025-06-30", 181, 520, Q26),
                                  revenue("2025-09-30", 272, 800, Q26), revenue("2025-12-31", 97, 1, Q26),
                                  revenue("2025-12-30", 188, 2, Q26), revenue("2025-12-29", 279, 3, Q26)])
        self.assertEqual(sorted(o.metric_id for o in result.observations if o.category.value == "FACT"),
                         ["REVENUE_QUARTERLY", "REVENUE_YTD_HALF", "REVENUE_YTD_THREE_QUARTER"])
        self.assertEqual(sum("classified as OTHER" in s for s in result.skipped), 3)


class VersionOneRecordTests(unittest.TestCase):
    """Stage-1 records name classification rule version 1 and keep its 364-366-day meaning."""

    def _stage1_store(self):
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [revenue("2024-12-31", 365, 1000, A24)], recorded_at=RECORDED,
                                    predicate=lambda o: True, accepted_at=ACCEPTED)
        record = _attach(bundle, orphan, rule_version="1", recorded_at=RECORDED)
        return bundle, orphan, record

    def test_version_1_records_remain_valid_and_identical_reingestion_never_rewrites_them(self) -> None:
        bundle, observation, record = self._stage1_store()
        chunk = bundle["chunks"].get(observation.source_chunk_id)
        self.assertEqual(validate_fact_duration_record(
            record, observation=observation, chunk=chunk, document=bundle["documents"].get_version(observation.source_id),
        ), ())
        replay = _ingest(bundle, [revenue("2024-12-31", 365, 1000, A24)], recorded_at=utc(2026, 10, 1))
        self.assertEqual((replay.observations, replay.attached_observation_ids), ((), ()))
        self.assertEqual([s for s in replay.skipped if s.startswith("REVENUE:")], [])
        self.assertIs(bundle["period_identities"].get_exact(observation.observation_id), record)
        self.assertEqual(record.classification_rule_version, "1")

    def test_version_1_still_refuses_a_363_day_annual_claim_that_version_2_accepts(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [revenue("2024-12-29", 363, 1000, A24)], recorded_at=RECORDED,
                                    predicate=lambda o: True, accepted_at=ACCEPTED)
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            _attach(bundle, orphan, rule_version="1", recorded_at=RECORDED, kind="ANNUAL")
        self.assertTrue(any(f.startswith("S4:") for f in raised.exception.failures), raised.exception.failures)
        self.assertIsNone(bundle["period_identities"].get_exact(orphan.observation_id))
        self.assertEqual(_attach(bundle, orphan, rule_version="2", recorded_at=RECORDED).annual_length_class,
                         AnnualLengthClass.ELAPSED_363)

    def test_version_1_and_version_2_identities_compare_as_before(self) -> None:
        bundle, _, _ = self._stage1_store()  # FY2024 (365 days), version 1
        _ingest(bundle, [revenue("2025-12-31", 364, 1100, A25)])  # FY2025 (364 days), version 2
        candidate = _cde(bundle, utc(2026, 3, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertAlmostEqual(candidate.magnitude, 10.0)


class PointInTimeTests(unittest.TestCase):
    def test_a_53_week_year_follows_source_availability_and_both_modes(self) -> None:
        bundle = new_bundle()
        _ingest(bundle, [revenue("2024-12-29", 370, 1000, A24)], recorded_at=RECORDED)
        self.assertEqual(visible(bundle, "REVENUE", as_of=utc(2025, 2, 20)), ())  # before the filing's acceptance
        (observation,) = visible(bundle, "REVENUE", as_of=utc(2025, 2, 21))
        identities = bundle["period_identities"]
        self.assertIsNotNone(identities.get(observation.observation_id, utc(2025, 2, 21), AsOfMode.RESEARCH))
        self.assertIsNone(identities.get(observation.observation_id, utc(2026, 8, 31), AsOfMode.OPERATIONAL_REPLAY))
        self.assertIsNotNone(identities.get(observation.observation_id, RECORDED, AsOfMode.OPERATIONAL_REPLAY))
        self.assertEqual(bundle["observations"].operational_replay_as_of("REVENUE", COMPANY, utc(2026, 8, 31)), ())


class ComparisonTests(unittest.TestCase):
    def test_a_53_week_year_is_not_compared_with_a_52_week_year(self) -> None:
        bundle = new_bundle()
        _ingest(bundle, [revenue("2023-12-31", 370, 530, A23), revenue("2024-12-29", 363, 520, A24)])
        candidate = _cde(bundle, utc(2025, 3, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertIsNone(candidate.magnitude)
        self.assertEqual([p.reason for p in candidate.excluded_prior_periods], ["ANNUAL_LENGTH_CLASS_NOT_COMPARABLE"])

    def test_equal_length_classes_compare(self) -> None:
        for days in (363, 370):
            bundle = new_bundle()
            _ingest(bundle, [revenue("2023-12-31", days, 500, A23), revenue("2024-12-29", days, 550, A24)])
            candidate = _cde(bundle, utc(2025, 3, 1))
            self.assertIs(candidate.comparability_status, ComparabilityStatus.COMPARABLE, days)
            self.assertAlmostEqual(candidate.magnitude, 10.0)

    def test_a_52_week_year_is_not_compared_with_a_calendar_length_year(self) -> None:
        bundle = new_bundle()
        _ingest(bundle, [revenue("2023-12-31", 364, 500, A23), revenue("2024-12-29", 363, 520, A24)])
        self.assertIs(_cde(bundle, utc(2025, 3, 1)).comparability_status, ComparabilityStatus.NOT_COMPARABLE)

    def test_no_year_is_skipped_to_reach_a_comparable_one(self) -> None:
        bundle = new_bundle()
        _ingest(bundle, [revenue("2022-12-31", 363, 480, A22), revenue("2023-12-31", 370, 530, A23),
                         revenue("2024-12-29", 363, 520, A24)])
        candidate = _cde(bundle, utc(2025, 3, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertIsNone(candidate.prior_state)
        self.assertEqual([(p.effective_at, p.reason) for p in candidate.excluded_prior_periods],
                         [(utc(2023, 12, 31), "ANNUAL_LENGTH_CLASS_NOT_COMPARABLE")])  # 2022 is never reached


class ValuationTests(unittest.TestCase):
    def _with_net_debt(self, bundle, end):
        add_manual_fact(bundle, f"ND-{end.date()}", "NET_DEBT", 0.0, effective_at=end, publicly_available_at=utc(2025, 2, 21))
        return bundle

    def test_a_53_week_base_is_refused_and_no_older_anchor_is_substituted(self) -> None:
        bundle = self._with_net_debt(new_bundle(), utc(2024, 12, 29))
        self._with_net_debt(bundle, utc(2023, 12, 31))
        _ingest(bundle, [revenue("2023-12-31", 364, 900, A23), shares("2023-12-31", 364, 100, A23),
                         revenue("2024-12-29", 370, 1000, A24), shares("2024-12-29", 370, 100, A24)])
        gap = _rdcf(bundle, utc(2025, 3, 1))
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("ELAPSED_370", gap.uncertainty.notes)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.fundamentals_effective_at)  # the 2023 year is never used instead

    def test_a_52_week_base_is_consumable(self) -> None:
        bundle = self._with_net_debt(new_bundle(), utc(2024, 12, 29))
        _ingest(bundle, [revenue("2024-12-29", 363, 1000, A24), shares("2024-12-29", 363, 100, A24)])
        gap = _rdcf(bundle, utc(2025, 3, 1))
        self.assertNotIn(gap.gap_status, (GapStatus.INSUFFICIENT_EVIDENCE, GapStatus.CONFLICTING_EVIDENCE))
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)

    def test_a_52_week_revenue_and_calendar_length_shares_with_the_same_end_are_incoherent(self) -> None:
        bundle = self._with_net_debt(new_bundle(), utc(2024, 12, 29))
        _ingest(bundle, [revenue("2024-12-29", 363, 1000, A24), shares("2024-12-29", 364, 100, A24)])
        gap = _rdcf(bundle, utc(2025, 3, 1))
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("differ in period start", gap.uncertainty.notes)


class SameEndVariantTests(unittest.TestCase):
    def test_a_52_week_and_a_calendar_length_variant_with_one_end_stay_conflicting(self) -> None:
        # The SMG shape: FY reported as 364 days in one filing and 363 in a later one, with equal values.
        bundle = new_bundle()
        add_manual_fact(bundle, "ND", "NET_DEBT", 0.0, effective_at=utc(2025, 12, 31), publicly_available_at=utc(2026, 2, 21))
        _ingest(bundle, [revenue("2024-12-31", 365, 900, A24), revenue("2025-12-31", 364, 1000, A25),
                         revenue("2025-12-31", 363, 1000, A25B), shares("2025-12-31", 364, 100, A25)])
        gap = _rdcf(bundle, utc(2026, 4, 1))
        self.assertIs(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertIn("period_start", gap.uncertainty.notes)
        candidate = _cde(bundle, utc(2026, 4, 1))
        self.assertIs(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertIn("INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD", candidate.change_summary)


class TtmTests(unittest.TestCase):
    def test_a_ttm_is_built_from_a_newly_recognized_52_week_year(self) -> None:
        bundle = new_bundle()
        result = _ingest(bundle, [
            (TOTAL, "USD", fact("2024-09-29", "2025-09-27", 520, A25)),  # FY, 363 days
            (TOTAL, "USD", fact("2024-09-29", "2024-12-28", 150, Q26)),  # prior Q1, 90 days
            (TOTAL, "USD", fact("2025-09-28", "2025-12-27", 160, Q26)),  # current Q1, 90 days
        ])
        (ttm,) = [o for o in result.observations if o.metric_id == "REVENUE_TTM"]
        record = record_of(bundle, ttm)
        self.assertEqual(ttm.reported_value, 520 - 150 + 160)
        self.assertEqual((record.period_start, record.period_end, record.elapsed_days),
                         (dt.date(2024, 12, 29), dt.date(2025, 12, 27), 363))
        fy_record = bundle["period_identities"].get_exact(record.ttm_fiscal_year_observation_id)
        self.assertEqual((fy_record.annual_length_class, fy_record.classification_rule_version),
                         (AnnualLengthClass.ELAPSED_363, "2"))

    def test_a_53_week_year_does_not_relax_the_derived_length_guard(self) -> None:
        bundle = new_bundle()
        result = _ingest(bundle, [
            (TOTAL, "USD", fact("2024-01-01", "2025-01-05", 1300, A25)),  # FY, 370 days: now recognized
            (TOTAL, "USD", fact("2024-01-01", "2024-03-31", 300, Q26)),  # prior Q1, 90 days
            (TOTAL, "USD", fact("2025-01-06", "2025-04-06", 320, Q26)),  # current Q1, 90 days -> derived 370
        ])
        (fiscal_year,) = visible(bundle, "REVENUE")
        self.assertIs(record_of(bundle, fiscal_year).annual_length_class, AnnualLengthClass.ELAPSED_370)
        self.assertEqual(visible(bundle, "REVENUE_TTM"), ())
        self.assertTrue(any("spans 370 elapsed days" in s for s in result.skipped), result.skipped)

    def test_newly_recognized_years_still_need_agreement(self) -> None:
        bundle = new_bundle()
        result = _ingest(bundle, [
            (TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, A24)),  # 365 days
            (TOTAL, "USD", fact("2024-01-03", "2024-12-31", 1000, A25B)),  # 363 days, same end
            (TOTAL, "USD", fact("2024-01-01", "2024-03-31", 250, Q26)),
            (TOTAL, "USD", fact("2025-01-01", "2025-03-31", 260, Q26)),
        ])
        self.assertEqual(visible(bundle, "REVENUE_TTM"), ())
        self.assertTrue(any("more than one annual period" in s for s in result.skipped), result.skipped)


if __name__ == "__main__":
    unittest.main()
