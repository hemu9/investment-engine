"""S0b-7: freshness disclosure on ExpectationsGap (D13 item 3; the owner's
explicit authorization of 2026-10-09 for exactly one optional field,
`latest_unused_interim_period_end`).

Two disclosures, both metadata only:
- `latest_unused_interim_period_end`: the newest reported quarter-only
  interim period-end, public under RESEARCH_AS_OF(as_of), later than the
  snapshot the valuation uses;
- `market_price_age_days`: the price's age at as_of, derived on demand
  (never persisted) in UTC calendar days.

Neither may change a valuation input, the solve, sensitivities, conflict
handling or gap_status. The numbered classes map to the owner's acceptance
tests 1-9.

All observations are SYNTHETIC fixtures for one invented company. They are
not market evidence.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from investment_engine.expectations import reverse_dcf
from investment_engine.expectations.expectations_gap import (
    ExpectationsGap,
    InterimFreshnessOutcome,
    InterimFreshnessProvenance,
)
from investment_engine.point_in_time import market_data
from investment_engine.point_in_time.data_health import (
    DataHealthCondition,
    DataHealthFinding,
    DataHealthRun,
    DataHealthStatus,
)
from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation

CO = "FRESHCO"
FY_END = utc(2025, 12, 31)
TEN_K_PUBLIC = utc(2026, 2, 20, 21)
CUTOFF = utc(2026, 9, 2)
PRICE_DATE = dt.date(2026, 9, 1)


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    base = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
    )
    base.update(overrides)
    return ReverseDCFAssumptions(**base)


def _bundle(*, revenue=(1_000_000_000.0,), net_debt=True, price_date=PRICE_DATE, price_public=utc(2026, 9, 1, 21)):
    """A coherent FY2025 annual snapshot plus one price. `revenue` may hold
    two values to create independent, conflicting claims."""
    bundle = new_engine_bundle()
    for i, value in enumerate(revenue):
        add_metric(bundle, f"REV-{i}", "REVENUE", CO, value, effective_at=FY_END, publicly_available_at=TEN_K_PUBLIC)
    add_metric(bundle, "SH", "DILUTED_SHARES_OUTSTANDING", CO, 100_000_000.0, effective_at=FY_END,
               publicly_available_at=TEN_K_PUBLIC)
    if net_debt:
        add_metric(bundle, "ND", "NET_DEBT", CO, 50.0, effective_at=FY_END, publicly_available_at=TEN_K_PUBLIC)
    add_price(bundle, "PX", CO, price_date, 30.0, publicly_available_at=price_public)
    return bundle


def _add_interim(bundle, *, q1=True, q2_shares=True):
    if q1:
        add_metric(bundle, "RQ-2026Q1", "REVENUE_QUARTERLY", CO, 260_000_000.0, effective_at=utc(2026, 3, 31),
                   publicly_available_at=utc(2026, 5, 5, 21))
    if q2_shares:
        add_metric(bundle, "SQ-2026Q2", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", CO, 99_000_000.0,
                   effective_at=utc(2026, 6, 30), publicly_available_at=utc(2026, 8, 5, 21))


def _valuation_view(gap: ExpectationsGap) -> ExpectationsGap:
    """The gap with only the S0b-7 freshness disclosure blanked: everything the
    valuation produced."""
    return dataclasses.replace(gap, latest_unused_interim_period_end=None, interim_freshness_provenance=None)


def _evaluate(bundle, *, as_of=CUTOFF, **assumption_overrides) -> ExpectationsGap:
    return bundle["engine"].evaluate(company_id=CO, security_id=CO, as_of=as_of,
                                     assumptions=_assumptions(**assumption_overrides))


class T1NewerUnusedInterimPeriodTests(unittest.TestCase):
    def test_a_newer_public_interim_period_is_disclosed(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.fundamentals_effective_at, FY_END)
        # The latest across both approved quarter-only metrics.
        self.assertEqual(gap.latest_unused_interim_period_end, utc(2026, 6, 30))

    def test_unused_interim_evidence_is_never_presented_as_a_valuation_input(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        gap = _evaluate(bundle)
        self.assertEqual(sorted(gap.evidence), ["ND", "PX", "REV-0", "SH"])
        self.assertNotIn("REVENUE_QUARTERLY", str(dict(gap.assumptions)))

    def test_only_fact_quarter_only_metrics_demonstrate_an_interim_period(self) -> None:
        bundle = _bundle()
        # A later balance-sheet instant never demonstrates an interim reporting period ...
        add_metric(bundle, "ND-2026Q2", "NET_DEBT", CO, 40.0, effective_at=utc(2026, 6, 30),
                   publicly_available_at=utc(2026, 8, 5, 21))
        # ... and neither does a DERIVED observation under an interim metric id.
        bundle["metric_observations"].add(MetricObservation(
            observation_id="RQ-DERIVED", metric_id="REVENUE_QUARTERLY", company_id=CO,
            category=MetricValueCategory.DERIVED, reported_value=1.0, effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 5, 21), ingested_at=utc(2026, 8, 5, 21),
            recorded_at=utc(2026, 8, 5, 21),
            derivation=DerivationInfo(input_observation_ids=("ND-2026Q2",), methodology_version="m", formula="f"),
        ))
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.SOLVED)
        self.assertIsNone(gap.latest_unused_interim_period_end)

    def test_the_interim_metric_ids_are_the_ones_market_data_produces(self) -> None:
        self.assertEqual(
            reverse_dcf._INTERIM_PERIOD_METRIC_IDS,
            (market_data.REVENUE_QUARTERLY_METRIC_ID, market_data.DILUTED_SHARES_QUARTERLY_METRIC_ID),
        )


class T2PublishedAfterTheCutoffTests(unittest.TestCase):
    def test_an_interim_filing_published_after_the_cutoff_is_excluded(self) -> None:
        bundle = _bundle()
        _add_interim(bundle, q2_shares=False)
        add_metric(bundle, "RQ-2026Q2-LATE", "REVENUE_QUARTERLY", CO, 270_000_000.0, effective_at=utc(2026, 6, 30),
                   publicly_available_at=CUTOFF + dt.timedelta(seconds=1))
        self.assertEqual(_evaluate(bundle).latest_unused_interim_period_end, utc(2026, 3, 31))

    def test_only_post_cutoff_interim_evidence_leaves_the_date_unknown(self) -> None:
        bundle = _bundle()
        add_metric(bundle, "RQ-2026Q2-LATE", "REVENUE_QUARTERLY", CO, 270_000_000.0, effective_at=utc(2026, 6, 30),
                   publicly_available_at=utc(2026, 9, 3, 21))
        self.assertIsNone(_evaluate(bundle).latest_unused_interim_period_end)


class T3BackfilledEvidenceTests(unittest.TestCase):
    def test_evidence_backfilled_after_the_cutoff_but_public_before_it_remains_eligible(self) -> None:
        bundle = _bundle()
        add_metric(bundle, "RQ-BACKFILL", "REVENUE_QUARTERLY", CO, 260_000_000.0, effective_at=utc(2026, 3, 31),
                   publicly_available_at=utc(2026, 5, 5, 21), ingested_at=utc(2026, 12, 1), recorded_at=utc(2026, 12, 1))
        self.assertEqual(_evaluate(bundle).latest_unused_interim_period_end, utc(2026, 3, 31))


class T4UncertainAvailabilityTests(unittest.TestCase):
    def test_a_date_only_filing_recorded_at_its_latest_bound_is_excluded_until_that_bound(self) -> None:
        # Availability known only to the date 2026-08-31, recorded conservatively at
        # the latest plausible instant of that date.
        latest_bound = utc(2026, 8, 31, 23, 59, 59)
        bundle = _bundle(price_date=dt.date(2026, 8, 28), price_public=utc(2026, 8, 28, 21))
        add_metric(bundle, "RQ-DATE-ONLY", "REVENUE_QUARTERLY", CO, 260_000_000.0, effective_at=utc(2026, 6, 30),
                   publicly_available_at=latest_bound)
        self.assertIsNone(_evaluate(bundle, as_of=utc(2026, 8, 31, 12)).latest_unused_interim_period_end)
        self.assertEqual(_evaluate(bundle, as_of=utc(2026, 9, 1)).latest_unused_interim_period_end, utc(2026, 6, 30))

    def test_source_publication_time_never_substitutes_for_public_availability(self) -> None:
        bundle = _bundle()
        doc = make_document("DOC-RQ-PUB", "interim filing", publicly_available_at=utc(2026, 9, 5),
                            ingested_at=utc(2026, 9, 5), recorded_at=utc(2026, 9, 5),
                            source_published_at=utc(2026, 7, 1))
        bundle["documents"].add(doc)
        bundle["metric_observations"].add(make_fact_observation(
            "RQ-PUB", "REVENUE_QUARTERLY", CO, 260_000_000.0, effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 9, 5), ingested_at=utc(2026, 9, 5), recorded_at=utc(2026, 9, 5),
            source_id="DOC-RQ-PUB", source_published_at=utc(2026, 7, 1),
        ))
        self.assertIsNone(_evaluate(bundle).latest_unused_interim_period_end)

    def test_recorded_time_never_substitutes_for_public_availability(self) -> None:
        # Recorded by this engine before the cutoff, but not public until after it.
        bundle = _bundle()
        add_metric(bundle, "RQ-EARLY-RECORD", "REVENUE_QUARTERLY", CO, 260_000_000.0, effective_at=utc(2026, 6, 30),
                   publicly_available_at=utc(2026, 9, 5), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1))
        self.assertIsNone(_evaluate(bundle).latest_unused_interim_period_end)


class T5SamePeriodAndOlderTests(unittest.TestCase):
    def test_same_period_and_older_interim_periods_are_never_newer_unused_periods(self) -> None:
        bundle = _bundle()
        add_metric(bundle, "RQ-2025Q4", "REVENUE_QUARTERLY", CO, 255_000_000.0, effective_at=FY_END,
                   publicly_available_at=TEN_K_PUBLIC)
        add_metric(bundle, "SQ-2025Q3", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", CO, 100_500_000.0,
                   effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 11, 5, 21))
        self.assertIsNone(_evaluate(bundle).latest_unused_interim_period_end)

    def test_a_period_end_after_the_cutoff_is_never_disclosed(self) -> None:
        # Inconsistent data (a period ending after the cutoff, yet "public" before it)
        # is excluded rather than disclosed or allowed to raise.
        bundle = _bundle()
        add_metric(bundle, "RQ-FUTURE", "REVENUE_QUARTERLY", CO, 1.0, effective_at=utc(2026, 9, 30),
                   publicly_available_at=utc(2026, 8, 5, 21))
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.SOLVED)
        self.assertIsNone(gap.latest_unused_interim_period_end)


class T6UnknownTests(unittest.TestCase):
    def test_no_interim_evidence_is_unknown_not_proof_of_no_newer_filing(self) -> None:
        self.assertIsNone(_evaluate(_bundle()).latest_unused_interim_period_end)

    def test_unsupported_overrides_leave_the_interim_date_unknown(self) -> None:
        for overrides in ({"revenue_override": 1_000_000_000.0}, {"diluted_shares_override": 100_000_000.0},
                          {"revenue_override": 1_000_000_000.0, "diluted_shares_override": 100_000_000.0}):
            with self.subTest(overrides=sorted(overrides)):
                bundle = _bundle()
                _add_interim(bundle)
                self.assertIsNone(_evaluate(bundle, **overrides).latest_unused_interim_period_end)

    def test_a_net_debt_override_does_not_change_the_reported_snapshot_period(self) -> None:
        bundle = _bundle(net_debt=False)
        _add_interim(bundle)
        gap = _evaluate(bundle, net_debt_override=50.0)
        self.assertEqual(gap.latest_unused_interim_period_end, utc(2026, 6, 30))

    def test_blocked_evaluations_disclose_unknown(self) -> None:
        cases = {
            "missing net debt": (_bundle(net_debt=False), GapStatus.INSUFFICIENT_EVIDENCE),
            "conflicting revenue": (_bundle(revenue=(1_000_000_000.0, 900_000_000.0)), GapStatus.CONFLICTING_EVIDENCE),
        }
        for name, (bundle, expected) in cases.items():
            with self.subTest(name):
                _add_interim(bundle)
                gap = _evaluate(bundle)
                self.assertIs(gap.gap_status, expected)
                self.assertIsNone(gap.latest_unused_interim_period_end)
                self.assertIsNone(gap.market_price_age_days)

    def test_invalid_data_health_discloses_unknown(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        _invalidate_data_health(bundle)
        gap = _evaluate(bundle)
        self.assertIs(gap.gap_status, GapStatus.DATA_UNHEALTHY)
        self.assertIsNone(gap.latest_unused_interim_period_end)
        self.assertIsNone(gap.market_price_age_days)

    def test_a_price_override_has_no_price_age(self) -> None:
        gap = _evaluate(_bundle(), market_price_override=30.0)
        self.assertIsNone(gap.market_price_effective_at)
        self.assertIsNone(gap.market_price_age_days)
        # valuation_date_gap_days keeps its existing as_of reference in this case.
        self.assertEqual(gap.valuation_date_gap_days, (CUTOFF - FY_END).days)


class T7PriceAgeTests(unittest.TestCase):
    def test_price_age_is_distinct_from_the_price_fundamentals_gap_across_date_boundaries(self) -> None:
        expected_gap_days = (dt.date(2026, 9, 1) - dt.date(2025, 12, 31)).days
        cases = [
            (utc(2026, 9, 1, 21, 30), 0),                      # after the price was public, same UTC date
            (utc(2026, 9, 1, 23, 59, 59), 0),                  # last second of the trading date (UTC)
            (utc(2026, 9, 2), 1),                              # first second of the next UTC date
            (dt.datetime(2026, 9, 1, 20, 30, tzinfo=dt.timezone(dt.timedelta(hours=-4))), 1),  # 00:30 UTC on 09-02
            (utc(2026, 9, 15), 14),
        ]
        for as_of, expected_age in cases:
            with self.subTest(as_of=as_of.isoformat()):
                gap = _evaluate(_bundle(), as_of=as_of)
                self.assertEqual(gap.market_price_age_days, expected_age)
                self.assertEqual(gap.valuation_date_gap_days, expected_gap_days)

    def test_price_age_is_derived_and_never_persisted(self) -> None:
        names = {f.name for f in dataclasses.fields(ExpectationsGap)}
        self.assertNotIn("market_price_age_days", names)
        self.assertIn("latest_unused_interim_period_end", names)

    def test_a_price_date_later_than_the_evaluation_time_has_no_age(self) -> None:
        gap = _evaluate(_bundle())
        inconsistent = dataclasses.replace(gap, market_price_effective_at=utc(2026, 9, 3))
        self.assertIsNone(inconsistent.market_price_age_days)


class T8CompatibilityAndAppendOnlyTests(unittest.TestCase):
    def test_a_construction_without_the_new_field_remains_valid(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        gap = _evaluate(bundle)
        legacy_kwargs = {
            f.name: getattr(gap, f.name) for f in dataclasses.fields(ExpectationsGap)
            if f.name not in ("latest_unused_interim_period_end", "interim_freshness_provenance")
        }
        legacy = ExpectationsGap(**legacy_kwargs)
        self.assertIsNone(legacy.latest_unused_interim_period_end)
        self.assertEqual(legacy.market_price_age_days, gap.market_price_age_days)

    def test_the_field_is_validated_when_present(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        gap = _evaluate(bundle)
        gap = dataclasses.replace(gap, interim_freshness_provenance=None)  # pre-repair shape: date only
        invalid = {
            "naive datetime": {"latest_unused_interim_period_end": dt.datetime(2026, 6, 30)},
            "no snapshot period-end": {"fundamentals_effective_at": None, "valuation_date_gap_days": None},
            "same period-end": {"latest_unused_interim_period_end": FY_END},
            "older period-end": {"latest_unused_interim_period_end": utc(2025, 9, 30)},
            "after the evaluation time": {"latest_unused_interim_period_end": utc(2026, 9, 30)},
        }
        for name, changes in invalid.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    dataclasses.replace(gap, **changes)

    def test_storage_stays_append_only_and_earlier_records_are_untouched(self) -> None:
        bundle = _bundle()
        before = _evaluate(bundle)
        _add_interim(bundle)
        after = _evaluate(bundle)
        repo = bundle["expectations_gaps"]
        self.assertIs(repo.get(before.expectations_gap_id), before)
        self.assertIsNone(repo.get(before.expectations_gap_id).latest_unused_interim_period_end)
        self.assertEqual(repo.get(after.expectations_gap_id).latest_unused_interim_period_end, utc(2026, 6, 30))
        with self.assertRaises(ValueError):
            repo.add(after)


class T9IdenticalValuationTests(unittest.TestCase):
    """The same evaluation with interim evidence absent and present must
    produce identical gaps apart from the disclosure itself."""

    SCENARIOS = {
        "solved": (dict(), dict(), GapStatus.SOLVED),
        "no solution in bounds": (dict(), dict(lower_bound=0.5, upper_bound=0.9), GapStatus.NO_SOLUTION_BELOW_LOWER_BOUND),
        "insufficient evidence": (dict(net_debt=False), dict(), GapStatus.INSUFFICIENT_EVIDENCE),
        "conflicting evidence": (dict(revenue=(1_000_000_000.0, 900_000_000.0)), dict(), GapStatus.CONFLICTING_EVIDENCE),
        "fcf-margin target": (dict(), dict(target_variable=TargetVariable.FCF_MARGIN, lower_bound=0.0, upper_bound=1.0), GapStatus.SOLVED),
    }

    def test_valuation_is_identical_with_and_without_interim_evidence(self) -> None:
        for name, (bundle_kwargs, assumption_kwargs, expected_status) in self.SCENARIOS.items():
            with self.subTest(name):
                without = _evaluate(_bundle(**bundle_kwargs), **assumption_kwargs)
                with_bundle = _bundle(**bundle_kwargs)
                _add_interim(with_bundle)
                with_interim = _evaluate(with_bundle, **assumption_kwargs)
                self.assertIs(without.gap_status, expected_status)
                self.assertEqual(_valuation_view(with_interim), _valuation_view(without))
                if expected_status is GapStatus.SOLVED or expected_status is GapStatus.NO_SOLUTION_BELOW_LOWER_BOUND:
                    self.assertEqual(with_interim.latest_unused_interim_period_end, utc(2026, 6, 30))

    def test_data_unhealthy_is_identical_with_and_without_interim_evidence(self) -> None:
        without_bundle = _bundle()
        _invalidate_data_health(without_bundle)
        with_bundle = _bundle()
        _add_interim(with_bundle)
        _invalidate_data_health(with_bundle)
        self.assertEqual(_evaluate(with_bundle), _evaluate(without_bundle))  # both NOT_EVALUATED, identical

    def test_an_ambiguous_interim_lineage_discloses_unknown_and_changes_nothing_else(self) -> None:
        without = _evaluate(_bundle())
        bundle = _bundle()
        for i, value in enumerate((260_000_000.0, 261_000_000.0)):
            add_metric(bundle, f"RQ-TIE-{i}", "REVENUE_QUARTERLY", CO, value, effective_at=utc(2026, 3, 31),
                       publicly_available_at=utc(2026, 5, 5, 21), claim_id="RQ-LINEAGE")
        with_tie = _evaluate(bundle)
        self.assertIsNone(with_tie.latest_unused_interim_period_end)
        self.assertIs(with_tie.interim_freshness_provenance.outcome, InterimFreshnessOutcome.REVISION_AMBIGUITY)
        self.assertEqual(_valuation_view(with_tie), _valuation_view(without))



def _outcome(gap: ExpectationsGap) -> InterimFreshnessOutcome:
    return gap.interim_freshness_provenance.outcome


def _tie(bundle, prefix: str, metric_id: str, effective_at, publicly_available_at, values=(1.0, 2.0)) -> None:
    """Two versions of ONE claim lineage with identical public times: a genuine revision tie."""
    for i, value in enumerate(values):
        add_metric(bundle, f"{prefix}-{i}", metric_id, CO, value, effective_at=effective_at,
                   publicly_available_at=publicly_available_at, claim_id=f"{prefix}-LINEAGE")


class R1UnusablePeriodDateTests(unittest.TestCase):
    def test_a_naive_interim_date_records_a_reason_and_leaves_the_valuation_unchanged(self) -> None:
        without = _evaluate(_bundle())
        bundle = _bundle()
        _add_interim(bundle, q1=False)
        add_metric(bundle, "RQ-NAIVE", "REVENUE_QUARTERLY", CO, 260_000_000.0, effective_at=dt.datetime(2026, 3, 31),
                   publicly_available_at=utc(2026, 5, 5, 21))
        gap = _evaluate(bundle)  # previously: TypeError from comparing a naive and an aware datetime
        self.assertEqual(_valuation_view(gap), _valuation_view(without))
        self.assertIsNone(gap.latest_unused_interim_period_end)
        self.assertIs(_outcome(gap), InterimFreshnessOutcome.UNUSABLE_PERIOD_DATE)
        self.assertEqual(gap.interim_freshness_provenance.affected_metric_ids, ("REVENUE_QUARTERLY",))


class R2ScopedCandidateTests(unittest.TestCase):
    def test_tied_excluded_lineages_do_not_erase_a_valid_newer_interim_period(self) -> None:
        bundle = _bundle()
        _add_interim(bundle, q2_shares=False)                                                    # valid: 2026-03-31
        _tie(bundle, "RQ-OLD", "REVENUE_QUARTERLY", utc(2025, 9, 30), utc(2025, 11, 5, 21))      # older than the snapshot
        _tie(bundle, "RQ-SAME", "REVENUE_QUARTERLY", FY_END, TEN_K_PUBLIC)                       # same period as the snapshot
        _tie(bundle, "RQ-FUT", "REVENUE_QUARTERLY", utc(2026, 9, 30), utc(2026, 8, 5, 21))       # period after the cutoff
        for i in range(2):                                                                       # tied DERIVED lineage
            bundle["metric_observations"].add(MetricObservation(
                observation_id=f"RQ-DER-{i}", metric_id="REVENUE_QUARTERLY", company_id=CO,
                category=MetricValueCategory.DERIVED, reported_value=float(i), effective_at=utc(2026, 3, 31),
                publicly_available_at=utc(2026, 5, 5, 21), ingested_at=utc(2026, 5, 5, 21),
                recorded_at=utc(2026, 5, 5, 21), claim_id="RQ-DER-LINEAGE",
                derivation=DerivationInfo(input_observation_ids=("RQ-2026Q1",), methodology_version="m", formula="f"),
            ))
        gap = _evaluate(bundle)
        self.assertIs(_outcome(gap), InterimFreshnessOutcome.ESTABLISHED)
        self.assertEqual(gap.latest_unused_interim_period_end, utc(2026, 3, 31))
        self.assertEqual(gap.interim_freshness_provenance.supporting_observation_ids, ("RQ-2026Q1",))


class R3EligibleTieTests(unittest.TestCase):
    def test_a_genuine_eligible_tie_is_distinguishable_from_missing_evidence(self) -> None:
        missing = _evaluate(_bundle())
        bundle = _bundle()
        _tie(bundle, "RQ-T", "REVENUE_QUARTERLY", utc(2026, 3, 31), utc(2026, 5, 5, 21))
        tied = _evaluate(bundle)
        self.assertIs(_outcome(missing), InterimFreshnessOutcome.NO_QUALIFYING_EVIDENCE)
        self.assertIs(_outcome(tied), InterimFreshnessOutcome.REVISION_AMBIGUITY)
        self.assertIsNone(tied.latest_unused_interim_period_end)
        self.assertEqual(tied.interim_freshness_provenance.affected_metric_ids, ("REVENUE_QUARTERLY",))
        self.assertIn("REVENUE_QUARTERLY", tied.interim_freshness_provenance.error_context)
        self.assertEqual(_valuation_view(tied), _valuation_view(missing))


class R4SupportingIdTests(unittest.TestCase):
    def test_supporting_ids_resolve_to_every_observation_used_at_the_selected_period(self) -> None:
        bundle = _bundle()
        # Two independent, DISAGREEING revenue claims and one share figure at one period:
        # all are retained, and their agreement is never treated as established.
        for oid, metric, value in (("RQ-A", "REVENUE_QUARTERLY", 270e6), ("RQ-B", "REVENUE_QUARTERLY", 280e6),
                                   ("SQ-A", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", 99e6)):
            add_metric(bundle, oid, metric, CO, value, effective_at=utc(2026, 6, 30), publicly_available_at=utc(2026, 8, 5, 21))
        _add_interim(bundle, q2_shares=False)  # an older 2026-03-31 figure, not supporting the selected date
        gap = _evaluate(bundle)
        provenance = gap.interim_freshness_provenance
        self.assertEqual(provenance.supporting_observation_ids, ("RQ-A", "RQ-B", "SQ-A"))
        self.assertEqual(provenance.derivation_rule, "S0B7_LATEST_UNUSED_INTERIM_PERIOD_END")
        self.assertEqual(provenance.derivation_rule_version, "2")
        repo = bundle["metric_observations"]
        for oid in provenance.supporting_observation_ids:
            self.assertEqual(repo.get(oid).effective_at, gap.latest_unused_interim_period_end)
        reverse_dcf.validate_interim_freshness_provenance(gap, repo)
        self.assertNotIn("RQ-A", gap.evidence)
        self.assertNotIn("RQ-A", str(dict(gap.assumptions)))
        self.assertNotIn("RQ-A", gap.uncertainty.notes)

    def test_references_are_validated_against_the_real_observations(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        gap = _evaluate(bundle)
        repo = bundle["metric_observations"]
        add_metric(bundle, "OTHER-CO", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", "OTHERCO", 1.0,
                   effective_at=utc(2026, 6, 30), publicly_available_at=utc(2026, 8, 5, 21))
        add_metric(bundle, "LATE", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", CO, 1.0,
                   effective_at=utc(2026, 6, 30), publicly_available_at=utc(2026, 9, 3))
        repo.add(MetricObservation(
            observation_id="SQ-DERIVED", metric_id="DILUTED_SHARES_OUTSTANDING_QUARTERLY", company_id=CO,
            category=MetricValueCategory.DERIVED, reported_value=1.0, effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 5, 21), ingested_at=utc(2026, 8, 5, 21), recorded_at=utc(2026, 8, 5, 21),
            derivation=DerivationInfo(input_observation_ids=("SQ-2026Q2",), methodology_version="m", formula="f"),
        ))
        bad_refs = {"missing": "NOPE", "other company": "OTHER-CO", "not an interim metric": "SH", "DERIVED": "SQ-DERIVED",
                    "other period": "RQ-2026Q1", "public after as_of": "LATE", "balance-sheet instant": "ND"}
        for name, oid in bad_refs.items():
            with self.subTest(name):
                tampered = dataclasses.replace(gap, interim_freshness_provenance=dataclasses.replace(
                    gap.interim_freshness_provenance, supporting_observation_ids=(oid,)))
                with self.assertRaises(ValueError):
                    reverse_dcf.validate_interim_freshness_provenance(tampered, repo)


class R5ImmutableRecordTests(unittest.TestCase):
    def test_a_later_backfill_changes_a_new_evaluation_but_never_the_recorded_one(self) -> None:
        bundle = _bundle()
        _add_interim(bundle, q2_shares=False)
        first = _evaluate(bundle)
        self.assertEqual(first.latest_unused_interim_period_end, utc(2026, 3, 31))
        # Public before the cutoff, backfilled into the repository afterwards.
        add_metric(bundle, "SQ-BACKFILL", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", CO, 99e6, effective_at=utc(2026, 6, 30),
                   publicly_available_at=utc(2026, 8, 5, 21), ingested_at=utc(2026, 12, 1), recorded_at=utc(2026, 12, 1))
        second = _evaluate(bundle)
        self.assertEqual(second.latest_unused_interim_period_end, utc(2026, 6, 30))
        self.assertEqual(second.interim_freshness_provenance.supporting_observation_ids, ("SQ-BACKFILL",))
        stored = bundle["expectations_gaps"].get(first.expectations_gap_id)
        self.assertIs(stored, first)
        self.assertEqual(stored.latest_unused_interim_period_end, utc(2026, 3, 31))
        self.assertEqual(stored.interim_freshness_provenance.supporting_observation_ids, ("RQ-2026Q1",))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            stored.interim_freshness_provenance.supporting_observation_ids = ()  # type: ignore[misc]


class R6FutureEvidenceTests(unittest.TestCase):
    def test_future_evidence_affects_neither_the_date_nor_the_diagnostic(self) -> None:
        baseline_bundle = _bundle()
        _add_interim(baseline_bundle, q2_shares=False)
        baseline = _evaluate(baseline_bundle)
        bundle = _bundle()
        _add_interim(bundle, q2_shares=False)
        after_cutoff = utc(2026, 9, 3, 21)
        _tie(bundle, "RQ-FUTURE-TIE", "REVENUE_QUARTERLY", utc(2026, 6, 30), after_cutoff)                    # future tie
        add_metric(bundle, "RQ-FUTURE-NAIVE", "REVENUE_QUARTERLY", CO, 1.0, effective_at=dt.datetime(2026, 6, 30),
                   publicly_available_at=after_cutoff)                                                        # future unusable date
        add_metric(bundle, "SQ-FUTURE", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", CO, 1.0, effective_at=utc(2026, 6, 30),
                   publicly_available_at=after_cutoff)                                                        # future newer period
        # A later version of an eligible lineage, published after the cutoff, creating a tie only after it.
        _tie(bundle, "RQ-LATER-REV", "REVENUE_QUARTERLY", utc(2026, 3, 31), after_cutoff)
        gap = _evaluate(bundle)
        self.assertEqual(gap.interim_freshness_provenance, baseline.interim_freshness_provenance)
        self.assertEqual(gap.latest_unused_interim_period_end, utc(2026, 3, 31))


class R7LegacyRecordTests(unittest.TestCase):
    def test_legacy_records_stay_readable_without_invented_provenance(self) -> None:
        bundle = _bundle()
        _add_interim(bundle)
        gap = _evaluate(bundle)
        pre_s0b7 = ExpectationsGap(**{f.name: getattr(gap, f.name) for f in dataclasses.fields(ExpectationsGap)
                                      if f.name not in ("latest_unused_interim_period_end", "interim_freshness_provenance")})
        pre_repair = dataclasses.replace(gap, interim_freshness_provenance=None)  # date recorded, provenance not captured
        for legacy in (pre_s0b7, pre_repair):
            self.assertIsNone(legacy.interim_freshness_provenance)
            reverse_dcf.validate_interim_freshness_provenance(legacy, bundle["metric_observations"])  # nothing to check
        self.assertEqual(pre_repair.latest_unused_interim_period_end, utc(2026, 6, 30))


class R8ValuationUnchangedTests(unittest.TestCase):
    def test_existing_valuation_input_ambiguity_still_raises(self) -> None:
        from investment_engine.point_in_time.errors import AmbiguousRevisionError
        bundle = _bundle(revenue=())
        _tie(bundle, "REV-T", "REVENUE", FY_END, TEN_K_PUBLIC, values=(1e9, 1.1e9))
        with self.assertRaises(AmbiguousRevisionError):
            _evaluate(bundle)

    def test_every_gap_records_why_no_lookup_ran(self) -> None:
        cases = {
            "override": (_bundle(), dict(revenue_override=1e9)),
            "blocked": (_bundle(net_debt=False), dict()),
        }
        for name, (bundle, overrides) in cases.items():
            with self.subTest(name):
                _add_interim(bundle)
                gap = _evaluate(bundle, **overrides)
                self.assertIs(_outcome(gap), InterimFreshnessOutcome.NOT_EVALUATED)
                self.assertIsNone(gap.latest_unused_interim_period_end)

    def test_provenance_invariants(self) -> None:
        rule = dict(derivation_rule="R", derivation_rule_version="2")
        invalid = [
            dict(outcome=InterimFreshnessOutcome.ESTABLISHED, reason="r", **rule),
            dict(outcome=InterimFreshnessOutcome.NO_QUALIFYING_EVIDENCE, reason="r", supporting_observation_ids=("X",), **rule),
            dict(outcome=InterimFreshnessOutcome.REVISION_AMBIGUITY, reason="r", **rule),
            dict(outcome=InterimFreshnessOutcome.UNUSABLE_PERIOD_DATE, reason="r", affected_metric_ids=("M",),
                 error_context="x", **rule),
            dict(outcome=InterimFreshnessOutcome.ESTABLISHED, reason="r", supporting_observation_ids=("X", "X"), **rule),
            dict(outcome=InterimFreshnessOutcome.NOT_EVALUATED, reason=" ", **rule),
        ]
        for kwargs in invalid:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    InterimFreshnessProvenance(**kwargs)
        gap = _evaluate(_bundle())
        with self.assertRaises(ValueError):  # a date with a non-ESTABLISHED provenance
            dataclasses.replace(gap, latest_unused_interim_period_end=utc(2026, 6, 30))

def _invalidate_data_health(bundle) -> None:
    bundle["data_health"].add(DataHealthRun(
        run_id="HEALTH-1",
        findings=(DataHealthFinding(condition=DataHealthCondition.MISSING_EXPECTED_DATA, detail="feed outage",
                                    severity=DataHealthStatus.INVALID),),
        recorded_at=utc(2026, 8, 1),
    ))


if __name__ == "__main__":
    unittest.main()
