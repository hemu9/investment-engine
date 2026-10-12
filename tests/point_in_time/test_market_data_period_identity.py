"""Annual-period RFC stage 1 at the REAL producer (`metric_observations_from_xbrl_facts`) with real, bound
repositories: rejected spans, variant-distinct identity, the write boundary and verified attach, the TTM
length guard, three-group agreement, input-derived TTM ids and fail-closed candidate discovery
(docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md §6.2, §6.6, §6.7; §12 cases 4, 14-22, 35-38,
49-64). All XBRL facts are SYNTHETIC fixtures for invented filers; none is market evidence."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory
from investment_engine.point_in_time.period_identity import (
    AnnualLengthClass,
    PeriodIdentityValidationError,
    PeriodIdentityVariant,
    ReportedPeriodIdentity,
    ReportedPeriodKind,
    assess_group_period_identity,
    GroupPeriodIdentityStatus,
    annual_length_class,
    classify_elapsed_days,
    discover_ttm_input_group,
    parse_canonical_fact,
    ttm_input_digest,
    ttm_observation_id,
    validate_derived_ttm_record,
)
from investment_engine.point_in_time.temporal import AsOfMode
from tests.point_in_time.period_identity_fixtures import (
    ACCEPTED_AT,
    CIK,
    COMPANY,
    CONTRACT,
    K24,
    K24B,
    Q25,
    Q25X,
    Q25Y,
    SHARES,
    TOTAL,
    fact,
    ingest,
    interrupted_ingest,
    new_bundle,
    record_of,
    utc,
    visible,
)
from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument

T1, T2, T3 = utc(2026, 3, 1), utc(2026, 6, 1), utc(2026, 9, 1)
Q25A = "0007070-25-000020"  # a later amendment of the Q1 2025 10-Q
ACCEPTED = {**ACCEPTED_AT, Q25A: utc(2025, 5, 15, 21)}
B = ACCEPTED_AT[Q25]  # the Q1 2025 filing's availability: the TTM construction bound


def fy(val=1000, accn=K24, start="2024-01-01", end="2024-12-31"):
    return (TOTAL, "USD", fact(start, end, val, accn))


def q(start, end, val, accn=Q25, unit="USD", concept=TOTAL):
    return (concept, unit, fact(start, end, val, accn))


PRIOR = q("2024-01-01", "2024-03-31", 250)
CURRENT_260 = q("2025-01-01", "2025-03-31", 260)


def _value(bundle, metric_id, value, *, company_id=COMPANY):
    return next(o for o in visible(bundle, metric_id, company_id=company_id) if o.reported_value == float(value))


def _ttms(bundle):
    return visible(bundle, "REVENUE_TTM")


def _ttm_skips(result):
    return [s for s in result.skipped if s.startswith("REVENUE_TTM:")]


def _manual_ttm(bundle, fy_obs, prior_obs, current_obs, *, observation_id=None, value=None, inputs=None, **record_changes):
    """A hand-built TTM observation and record, for showing the validator reject what the producer never builds."""
    rec = bundle["period_identities"].get_exact
    prior_r, current_r = rec(prior_obs.observation_id), rec(current_obs.observation_id)
    derived_start = prior_r.period_end + dt.timedelta(days=1)
    elapsed = (current_r.period_end - derived_start).days
    oid = observation_id or ttm_observation_id(CIK, ttm_input_digest(
        fiscal_year=fy_obs.observation_id, prior_comparable=prior_obs.observation_id,
        current=current_obs.observation_id, rule_version="2"))
    observation = MetricObservation(
        observation_id=oid, metric_id="REVENUE_TTM", company_id=current_obs.company_id, category=MetricValueCategory.DERIVED,
        reported_value=fy_obs.reported_value - prior_obs.reported_value + current_obs.reported_value if value is None else value,
        effective_at=current_obs.effective_at,
        publicly_available_at=max(o.publicly_available_at for o in (fy_obs, prior_obs, current_obs)),
        ingested_at=T3, recorded_at=T3,
        derivation=DerivationInfo(inputs or (fy_obs.observation_id, prior_obs.observation_id, current_obs.observation_id),
                                  "methodology_v2.4", "free text the validator never reads"),
    )
    record = ReportedPeriodIdentity(
        period_identity_id="PERIOD-" + oid, observation_id=oid, variant=PeriodIdentityVariant.DERIVED_TTM,
        period_kind=ReportedPeriodKind.TTM, period_start=derived_start, period_end=current_r.period_end,
        elapsed_days=elapsed, annual_length_class=annual_length_class(elapsed) or AnnualLengthClass.ELAPSED_363,
        classification_rule_id="S0B_TTM_CONSTRUCTION", classification_rule_version="2",
        publicly_available_at=observation.publicly_available_at, ingested_at=T3, recorded_at=T3,
        ttm_fiscal_year_observation_id=fy_obs.observation_id, ttm_prior_comparable_observation_id=prior_obs.observation_id,
        ttm_current_observation_id=current_obs.observation_id,
    )
    return observation, dataclasses.replace(record, **record_changes)


def _t_failures(bundle, observation, record):
    return validate_derived_ttm_record(
        record, observation=observation, metric_observations=bundle["observations"],
        period_identities=bundle["period_identities"], documents=bundle["documents"], chunks=bundle["chunks"],
    )


def _ingest_legacy_fiscal_year(bundle, value=1000):
    """An observation exactly as the pre-stage-1 producer wrote it: old id format, the placeholder XBRL filing
    document, no chunk. It is governed but can never be verified."""
    return _ingest_legacy(bundle, "REVENUE", end="2024-12-31", value=value, id_start="2024-01-01")


def _ingest_legacy(bundle, metric_id, *, end, value, id_start):
    """A legacy-format observation for `metric_id` ending `end`. `id_start` only shapes the old-format id text;
    nothing may read it back (ids are never parsed for meaning)."""
    doc_id = f"SEC-XBRL-FILING-{K24B}"
    if bundle["documents"].get_version(doc_id) is None:
        raw = RawDocumentContent(f"SEC XBRL-tagged filing, accession {K24B}, CIK {CIK}")
        bundle["documents"].add(SourceDocument(
            document_version_id=doc_id, source_id=doc_id, source_type="SEC_XBRL_FILING", document_location="legacy",
            raw_content=raw, content_hash=raw.content_hash(), publicly_available_at=ACCEPTED_AT[K24B],
            ingested_at=T1, recorded_at=T1,
        ))
    legacy = MetricObservation(
        observation_id=f"XBRL-{CIK}-{metric_id}-Revenues-{K24B}-{id_start}-{end}", metric_id=metric_id,
        company_id=COMPANY, category=MetricValueCategory.FACT, reported_value=float(value),
        effective_at=utc(*(int(p) for p in end.split("-"))), publicly_available_at=ACCEPTED_AT[K24B], ingested_at=T1,
        recorded_at=T1, source_id=doc_id,
    )
    bundle["observations"].add(legacy)
    return legacy


class RejectedSpanTests(unittest.TestCase):
    def test_case_4_spans_outside_the_windows_write_no_observation_chunk_or_record(self) -> None:
        # Stage 2 (rule version 2): 363 and 370 are now annual (see test_annual_period_stage2.py); their
        # neighbours stay rejected.
        for days in (362, 367, 368, 369, 371, 340):
            bundle = new_bundle()
            start = (dt.date(2024, 12, 31) - dt.timedelta(days=days)).isoformat()
            result = ingest(bundle, [(TOTAL, "USD", fact(start, "2024-12-31", 1000, K24))], recorded_at=T1)
            self.assertEqual(result.observations, (), days)
            self.assertTrue(any("classified as OTHER" in s for s in result.skipped), days)
            self.assertEqual(bundle["chunks"].for_document_version(f"SEC-XBRL-FILING-{K24}"), (), days)


class VariantTests(unittest.TestCase):
    def _usd_eur(self, eur_value, *, eur_first):
        rows = [(TOTAL, "USD", fact("2025-01-01", "2025-12-31", 1_000_000_000, K24)),
                (TOTAL, "EUR", fact("2025-01-01", "2025-12-31", eur_value, K24))]
        bundle = new_bundle()
        ingest(bundle, list(reversed(rows)) if eur_first else rows, recorded_at=T1)
        return bundle

    def test_case_14_differing_numbers_in_both_unit_orders_give_the_same_two_observations(self) -> None:
        usd_first, eur_first = self._usd_eur(900_000_000, eur_first=False), self._usd_eur(900_000_000, eur_first=True)
        ids = lambda b: sorted(o.observation_id for o in visible(b, "REVENUE"))
        self.assertEqual(len(ids(usd_first)), 2)
        self.assertEqual(ids(usd_first), ids(eur_first))
        units = sorted((record_of(usd_first, o).source_unit, o.reported_value) for o in visible(usd_first, "REVENUE"))
        self.assertEqual(units, [("EUR", 900_000_000.0), ("USD", 1_000_000_000.0)])

    def test_case_15_equal_numbers_in_different_units_stay_two_claims(self) -> None:
        for eur_first in (False, True):
            bundle = self._usd_eur(1_000_000_000, eur_first=eur_first)
            self.assertEqual(sorted(record_of(bundle, o).source_unit for o in visible(bundle, "REVENUE")), ["EUR", "USD"])

    def test_case_16_same_unit_differing_values_in_one_accession_are_two_observations(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(1000), fy(1010)], recorded_at=T1)
        self.assertEqual(sorted(o.reported_value for o in visible(bundle, "REVENUE")), [1000.0, 1010.0])

    def test_case_17_a_later_run_variant_is_appended_and_the_first_is_untouched(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(1000)], recorded_at=T1)
        (first,) = visible(bundle, "REVENUE")
        first_record, first_chunk = record_of(bundle, first), bundle["chunks"].get(first.source_chunk_id)
        ingest(bundle, [fy(1050)], recorded_at=T2)
        self.assertEqual(len(visible(bundle, "REVENUE")), 2)
        self.assertIs(bundle["observations"].get(first.observation_id), first)
        self.assertIs(record_of(bundle, first), first_record)
        self.assertIs(bundle["chunks"].get(first.source_chunk_id), first_chunk)
        second = _value(bundle, "REVENUE", 1050)
        self.assertEqual(second.publicly_available_at, first.publicly_available_at)  # public from its filing
        between = bundle["observations"].operational_replay_as_of("REVENUE", COMPANY, utc(2026, 4, 1))
        self.assertEqual(between, (first,))
        self.assertIsNone(record_of(bundle, second, as_of=utc(2026, 4, 1), mode=AsOfMode.OPERATIONAL_REPLAY))

    def test_case_18_the_same_variant_with_different_metadata_keeps_the_existing_binding(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, form="10-K"))], recorded_at=T1)
        (observation,) = visible(bundle, "REVENUE")
        chunks_before = bundle["chunks"].for_document_version(observation.source_id)
        result = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, form="10-K/A"))], recorded_at=T2)
        self.assertEqual(visible(bundle, "REVENUE"), (observation,))
        self.assertEqual(bundle["chunks"].for_document_version(observation.source_id), chunks_before)
        self.assertTrue(any("same variant was retrieved with different metadata" in s for s in result.skipped))

    def test_case_19_variants_are_never_linked_or_converted(self) -> None:
        bundle = self._usd_eur(900_000_000, eur_first=False)
        for observation in visible(bundle, "REVENUE"):
            self.assertEqual(observation.claim_id, observation.observation_id)  # independent claims, no continuity
        self.assertEqual(sorted(o.reported_value for o in visible(bundle, "REVENUE")), [900_000_000.0, 1_000_000_000.0])


class WriteBoundaryTests(unittest.TestCase):
    def test_case_20_a_pre_write_failure_writes_nothing(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(1000)], recorded_at=T2)  # the filing document is recorded at T2
        late = ingest(bundle, [(SHARES, "shares", fact("2024-01-01", "2024-12-31", 50, K24))], recorded_at=T1)
        self.assertEqual(late.observations, ())
        self.assertTrue(any("not written" in s and "evidence chain" in s for s in late.skipped), late.skipped)
        self.assertEqual(visible(bundle, "DILUTED_SHARES_OUTSTANDING"), ())
        self.assertEqual(len(bundle["chunks"].for_document_version(f"SEC-XBRL-FILING-{K24}")), 1)  # only the revenue chunk
        unencodable = ingest(new_bundle(), [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, fy={"x": 1}))],
                             recorded_at=T1)
        self.assertEqual(unencodable.observations, ())
        self.assertTrue(any("cannot be canonically encoded" in s for s in unencodable.skipped))

    def test_case_21_an_interrupted_write_leaves_an_observation_without_its_record(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [fy(1000)], recorded_at=T1, predicate=lambda o: True)
        self.assertIsNotNone(bundle["chunks"].get(orphan.source_chunk_id))
        self.assertIsNone(bundle["period_identities"].get_exact(orphan.observation_id))
        assessment = assess_group_period_identity([orphan], documents=bundle["documents"],
                                                  period_identities=bundle["period_identities"], as_of=T3, mode=AsOfMode.RESEARCH)
        self.assertIs(assessment.status, GroupPeriodIdentityStatus.PERIOD_IDENTITY_MISSING)

    def test_case_22_legacy_observations_are_never_attached_and_attach_needs_an_identical_retrieval(self) -> None:
        bundle = new_bundle()
        legacy = _ingest_legacy_fiscal_year(bundle)
        result = ingest(bundle, [fy(1000, accn=K24B)], recorded_at=T2)
        self.assertEqual(len(result.observations), 1)  # a new, verified variant claim beside the legacy one
        self.assertIsNone(bundle["period_identities"].get_exact(legacy.observation_id))
        group = [o for o in visible(bundle, "REVENUE")]
        self.assertIs(assess_group_period_identity(group, documents=bundle["documents"],
                                                   period_identities=bundle["period_identities"], as_of=T3,
                                                   mode=AsOfMode.RESEARCH).status,
                      GroupPeriodIdentityStatus.PERIOD_IDENTITY_MISSING)
        # A bound variant left without its record: a differing retrieval is refused, an identical one attaches.
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, form="10-K"))],
                                    recorded_at=T1, predicate=lambda o: True)
        differing = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, form="10-K/A"))], recorded_at=T2)
        self.assertTrue(any("same variant was retrieved with different metadata" in s for s in differing.skipped))
        self.assertIsNone(bundle["period_identities"].get_exact(orphan.observation_id))
        identical = ingest(bundle, [(TOTAL, "USD", fact("2024-01-01", "2024-12-31", 1000, K24, form="10-K"))], recorded_at=T2)
        self.assertEqual(identical.attached_observation_ids, (orphan.observation_id,))
        self.assertEqual(identical.observations, ())
        self.assertEqual(bundle["period_identities"].get_exact(orphan.observation_id).recorded_at, T2)


class TtmGuardTests(unittest.TestCase):
    def _build(self, rows):
        bundle = new_bundle()
        result = ingest(bundle, rows, recorded_at=T1)
        return bundle, result

    def test_case_35_a_valid_ttm_record(self) -> None:
        bundle, _ = self._build([fy(), PRIOR, CURRENT_260])
        (ttm,) = _ttms(bundle)
        record = record_of(bundle, ttm)
        self.assertEqual(ttm.reported_value, 1010.0)
        self.assertEqual((record.variant, record.period_kind), (PeriodIdentityVariant.DERIVED_TTM, ReportedPeriodKind.TTM))
        self.assertEqual((record.period_start, record.period_end, record.elapsed_days),
                         (dt.date(2024, 4, 1), dt.date(2025, 3, 31), 364))
        self.assertIs(record.annual_length_class, AnnualLengthClass.ELAPSED_364_365)
        self.assertIsNone(record.source_unit)  # the verified unit is reached only through the typed inputs
        inputs = [record.ttm_fiscal_year_observation_id, record.ttm_prior_comparable_observation_id,
                  record.ttm_current_observation_id]
        self.assertEqual(list(ttm.derivation.input_observation_ids), inputs)
        self.assertEqual({bundle["period_identities"].get_exact(i).source_unit for i in inputs}, {"USD"})
        self.assertEqual(ttm.publicly_available_at, B)

    def test_case_37_the_362_day_ttm_built_today_is_not_built(self) -> None:
        bundle, result = self._build([fy(), q("2024-01-01", "2024-04-02", 250), CURRENT_260])
        self.assertEqual(_ttms(bundle), ())
        self.assertTrue(any("spans 362 elapsed days (363 inclusive), outside 363-366" in s for s in _ttm_skips(result)),
                        _ttm_skips(result))

    def test_case_38_guard_boundaries(self) -> None:
        scenarios = {
            363: [fy(), q("2024-01-01", "2024-04-01", 250), CURRENT_260],
            364: [fy(), PRIOR, CURRENT_260],
            365: [fy(), q("2024-01-01", "2024-03-30", 250), CURRENT_260],
            366: [fy(), q("2024-01-01", "2024-03-30", 250), q("2025-01-01", "2025-04-01", 260)],
            362: [fy(), q("2024-01-01", "2024-04-02", 250), CURRENT_260],
            367: [fy(), q("2024-01-01", "2024-03-30", 250), q("2025-01-01", "2025-04-02", 260)],
            368: [fy(), q("2024-01-01", "2024-03-30", 250), q("2025-01-01", "2025-04-03", 260)],
            369: [fy(), q("2024-01-01", "2024-09-28", 740), q("2025-01-01", "2025-10-03", 800)],
            370: [fy(start="2023-12-31"), q("2023-12-31", "2024-09-27", 740), q("2025-01-01", "2025-10-03", 800)],
        }
        for elapsed, rows in scenarios.items():
            bundle, result = self._build(rows)
            if elapsed in (363, 364, 365, 366):
                (ttm,) = _ttms(bundle)
                self.assertEqual(record_of(bundle, ttm).elapsed_days, elapsed)
            else:
                self.assertEqual(_ttms(bundle), (), elapsed)
                self.assertTrue(any(f"spans {elapsed} elapsed days" in s for s in _ttm_skips(result)), (elapsed, _ttm_skips(result)))

    def test_case_36_invalid_ttm_records_are_rejected(self) -> None:
        bundle, _ = self._build([fy(), PRIOR, CURRENT_260, q("2024-01-01", "2024-03-31", 250, unit="EUR", accn=Q25Y)])
        fy_obs, current = _value(bundle, "REVENUE", 1000), _value(bundle, "REVENUE_QUARTERLY", 260)
        prior_obs = next(o for o in visible(bundle, "REVENUE_QUARTERLY")
                         if o.reported_value == 250.0 and record_of(bundle, o).source_unit == "USD")
        eur_prior = next(o for o in visible(bundle, "REVENUE_QUARTERLY")
                         if o.reported_value == 250.0 and record_of(bundle, o).source_unit == "EUR")
        ingest(bundle, [fy(1000)], recorded_at=T1, company_id="OTHERCO", cik=8080)
        other_fy = _value(bundle, "REVENUE", 1000, company_id="OTHERCO")
        cases = {
            "T3": _manual_ttm(bundle, other_fy, prior_obs, current),
            "T4": _manual_ttm(bundle, prior_obs, prior_obs, current),
            "T2": _manual_ttm(bundle, fy_obs, prior_obs, current, inputs=(fy_obs.observation_id, prior_obs.observation_id,
                                                                          other_fy.observation_id)),
            "T7": _manual_ttm(bundle, fy_obs, prior_obs, current, period_start=dt.date(2024, 4, 2), elapsed_days=363),
            "T8": _manual_ttm(bundle, fy_obs, prior_obs, current, value=1011.0),
            "T9": _manual_ttm(bundle, fy_obs, prior_obs, current, publicly_available_at=utc(2025, 6, 1)),
            "T10": _manual_ttm(bundle, fy_obs, eur_prior, current),
            "T12": _manual_ttm(bundle, fy_obs, prior_obs, current, observation_id=f"XBRL-{CIK}-REVENUE_TTM-V-{'0' * 64}"),
        }
        for check, (observation, record) in cases.items():
            if check == "T12":
                record = dataclasses.replace(record, period_identity_id="PERIOD-" + observation.observation_id)
            failures = _t_failures(bundle, observation, record)
            self.assertTrue(any(f.startswith(check + ":") for f in failures), (check, failures))
        # Duplicate roles, a broken chain and a derived length outside the guard.
        observation, record = _manual_ttm(bundle, fy_obs, current, current)
        self.assertTrue(any(f.startswith("T2:") for f in _t_failures(bundle, observation, record)))
        self.assertTrue(any(f.startswith("T6:") for f in _t_failures(bundle, *_manual_ttm(bundle, fy_obs, current, current))))
        j_bundle, _ = self._build([fy(), q("2024-01-01", "2024-04-02", 250), CURRENT_260])
        observation, record = _manual_ttm(j_bundle, _value(j_bundle, "REVENUE", 1000), _value(j_bundle, "REVENUE_QUARTERLY", 250),
                                          _value(j_bundle, "REVENUE_QUARTERLY", 260))
        self.assertTrue(any("outside 363-366" in f for f in _t_failures(j_bundle, observation, record)))

    def test_case_36_an_input_without_a_verified_record_is_rejected(self) -> None:
        bundle = new_bundle()
        interrupted_ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T1,
                           predicate=lambda o: o is not None and o.reported_value == 260.0)
        fy_obs, prior_obs = _value(bundle, "REVENUE", 1000), _value(bundle, "REVENUE_QUARTERLY", 250)
        current = _value(bundle, "REVENUE_QUARTERLY", 260)
        oid = ttm_observation_id(CIK, ttm_input_digest(fiscal_year=fy_obs.observation_id, prior_comparable=prior_obs.observation_id,
                                                       current=current.observation_id, rule_version="2"))
        observation = MetricObservation(
            observation_id=oid, metric_id="REVENUE_TTM", company_id=COMPANY, category=MetricValueCategory.DERIVED,
            reported_value=1010.0, effective_at=current.effective_at, publicly_available_at=B, ingested_at=T3, recorded_at=T3,
            derivation=DerivationInfo((fy_obs.observation_id, prior_obs.observation_id, current.observation_id), "v", "f"),
        )
        record = ReportedPeriodIdentity(
            period_identity_id="PERIOD-" + oid, observation_id=oid, variant=PeriodIdentityVariant.DERIVED_TTM,
            period_kind=ReportedPeriodKind.TTM, period_start=dt.date(2024, 4, 1), period_end=dt.date(2025, 3, 31),
            elapsed_days=364, annual_length_class=AnnualLengthClass.ELAPSED_364_365,
            classification_rule_id="S0B_TTM_CONSTRUCTION", classification_rule_version="2", publicly_available_at=B,
            ingested_at=T3, recorded_at=T3, ttm_fiscal_year_observation_id=fy_obs.observation_id,
            ttm_prior_comparable_observation_id=prior_obs.observation_id, ttm_current_observation_id=current.observation_id,
        )
        self.assertTrue(any(f.startswith("T5:") for f in _t_failures(bundle, observation, record)))


class TtmInputGroupTests(unittest.TestCase):
    def test_cases_49_and_50_current_group_disagreement_in_both_orders(self) -> None:
        outcomes = []
        for rows in ([fy(), PRIOR, CURRENT_260, q("2025-01-01", "2025-03-31", 270)],
                     [fy(), PRIOR, q("2025-01-01", "2025-03-31", 270), CURRENT_260]):
            bundle = new_bundle()
            result = ingest(bundle, rows, recorded_at=T1)
            self.assertEqual(_ttms(bundle), ())
            skips = _ttm_skips(result)
            self.assertEqual(len(skips), 2, skips)
            ids = sorted(o.observation_id for o in visible(bundle, "REVENUE_QUARTERLY") if o.reported_value in (260.0, 270.0))
            for skip in skips:
                self.assertIn("visible figures disagree [('current period', [260.0, 270.0])]", skip)
                self.assertIn(str(ids), skip)
            outcomes.append(sorted(skips))
        self.assertEqual(outcomes[0], outcomes[1])  # no order produces 1010 or 1020

    def test_case_51_equal_valued_variants(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(), PRIOR, CURRENT_260, q("2024-01-01", "2024-03-31", 250, accn=Q25A),
                        q("2025-01-01", "2025-03-31", 260, accn=Q25A)], recorded_at=T1, accepted_at=ACCEPTED)
        ttms = _ttms(bundle)
        self.assertEqual(sorted(t.reported_value for t in ttms), [1010.0, 1010.0])
        currents = {bundle["period_identities"].get_exact(record_of(bundle, t).ttm_current_observation_id).source_accession
                    for t in ttms}
        self.assertEqual(currents, {Q25, Q25A})
        bundle = new_bundle()
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260, q("2025-01-01", "2025-03-31", 260, unit="EUR")], recorded_at=T1)
        self.assertEqual(_ttms(bundle), ())
        self.assertTrue(any("visible figures disagree on unit [('current period', ['EUR', 'USD'])]" in s for s in _ttm_skips(result)))

    def test_case_52_a_conflicting_variant_after_a_stored_ttm(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T1)
        (stored,) = _ttms(bundle)
        stored_record = record_of(bundle, stored)
        later = ingest(bundle, [fy(), PRIOR, q("2025-01-01", "2025-03-31", 270)], recorded_at=T2)
        self.assertTrue(any("visible figures disagree [('current period', [260.0, 270.0])]" in s for s in _ttm_skips(later)))
        self.assertEqual(_ttms(bundle), (stored,))
        self.assertIs(record_of(bundle, stored), stored_record)
        replay = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T3)
        self.assertEqual(replay.observations, ())
        self.assertEqual(_ttms(bundle), (stored,))  # never 1020, never rebuilt
        current = _value(bundle, "REVENUE_QUARTERLY", 260)
        before = discover_ttm_input_group(
            role="current", metric_id="REVENUE_QUARTERLY", company_id=COMPANY, period_end=dt.date(2025, 3, 31),
            concept=TOTAL, as_of=utc(2026, 4, 1), mode=AsOfMode.OPERATIONAL_REPLAY, metric_observations=bundle["observations"],
            period_identities=bundle["period_identities"], documents=bundle["documents"], chunks=bundle["chunks"],
        )
        self.assertEqual([m[0].observation_id for m in before.members], [current.observation_id])
        self.assertEqual(before.unresolved_observation_ids, ())

    def test_case_53_a_stored_variant_absent_from_the_response_still_blocks(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [q("2025-01-01", "2025-03-31", 270, accn=Q25X)], recorded_at=T1)
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(_ttms(bundle), ())
        self.assertTrue(any(s.startswith("REVENUE_TTM: no TTM for current period 2025-01-01..2025-03-31 (accn "
                                          f"'{Q25}'") and "[260.0, 270.0]" in s for s in _ttm_skips(result)))

    def test_case_54_different_selected_inputs_give_a_new_ttm_and_never_alter_the_old(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(accn=K24B), PRIOR, CURRENT_260], recorded_at=T1)
        (first,) = _ttms(bundle)
        first_record = record_of(bundle, first)
        ingest(bundle, [fy(accn=K24), PRIOR, CURRENT_260], recorded_at=T2)
        ttms = _ttms(bundle)
        self.assertEqual(len(ttms), 2)
        self.assertIs(record_of(bundle, first), first_record)
        (second,) = [t for t in ttms if t.observation_id != first.observation_id]
        fy_accession = bundle["period_identities"].get_exact(record_of(bundle, second).ttm_fiscal_year_observation_id).source_accession
        self.assertEqual(fy_accession, K24)  # the earliest-public agreeing fiscal-year figure
        self.assertEqual(second.reported_value, first.reported_value)

    def test_case_55_an_identical_replay_is_a_no_op(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T1)
        (ttm,) = _ttms(bundle)
        record = record_of(bundle, ttm)
        replay = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual((replay.observations, _ttm_skips(replay)), ((), []))
        self.assertEqual(_ttms(bundle), (ttm,))
        self.assertIs(record_of(bundle, ttm), record)

    def test_case_56_t11_and_t12_rejections_at_the_repository(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(), PRIOR, CURRENT_260, q("2025-01-01", "2025-03-31", 270, accn=Q25X)], recorded_at=T1)
        self.assertEqual(_ttms(bundle), ())
        observation, record = _manual_ttm(bundle, _value(bundle, "REVENUE", 1000), _value(bundle, "REVENUE_QUARTERLY", 250),
                                          _value(bundle, "REVENUE_QUARTERLY", 260))
        bundle["observations"].add(observation)
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(record)
        self.assertTrue(any(f.startswith("T11:") for f in raised.exception.failures), raised.exception.failures)
        self.assertIsNone(bundle["period_identities"].get_exact(observation.observation_id))
        clean = new_bundle()
        ingest(clean, [fy(), PRIOR, CURRENT_260], recorded_at=T1)
        wrong_id = f"XBRL-{CIK}-REVENUE_TTM-V-{'0' * 64}"
        observation, record = _manual_ttm(clean, _value(clean, "REVENUE", 1000), _value(clean, "REVENUE_QUARTERLY", 250),
                                          _value(clean, "REVENUE_QUARTERLY", 260), observation_id=wrong_id)
        clean["observations"].add(observation)
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            clean["period_identities"].add(record)
        self.assertEqual([f[:4] for f in raised.exception.failures], ["T12:"])


class FailClosedDiscoveryTests(unittest.TestCase):
    """RFC §6.6 steps 1-4: every scoped, visible, governed observation is a member, ruled out, or unresolved;
    any unresolved observation refuses construction."""

    def _refusal(self, result, role):
        refusals = [s for s in _ttm_skips(result) if "TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY" in s and f"role {role}," in s]
        self.assertTrue(refusals, _ttm_skips(result))
        return refusals[0]

    def test_case_57_an_interrupted_current_variant_write_refuses_and_t11_rejects_1010(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [fy(), PRIOR, q("2025-01-01", "2025-03-31", 270, accn=Q25X)], recorded_at=T1,
                                    predicate=lambda o: o is not None and o.reported_value == 270.0)
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(_ttms(bundle), ())
        self.assertIn(orphan.observation_id, self._refusal(result, "current"))
        observation, record = _manual_ttm(bundle, _value(bundle, "REVENUE", 1000), _value(bundle, "REVENUE_QUARTERLY", 250),
                                          _value(bundle, "REVENUE_QUARTERLY", 260))
        bundle["observations"].add(observation)
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(record)
        self.assertTrue(any(f.startswith("T11:") and orphan.observation_id in f for f in raised.exception.failures))

    def test_cases_58_to_60_a_member_without_identity_refuses_in_every_group_even_with_an_equal_value(self) -> None:
        for role, extra in (
            ("fiscal_year", fy(1000, accn=K24B)),
            ("prior_comparable", q("2024-01-01", "2024-03-31", 250, accn=Q25Y)),
            ("current", q("2025-01-01", "2025-03-31", 260, accn=Q25X)),
        ):
            bundle = new_bundle()
            orphan = interrupted_ingest(bundle, [extra], recorded_at=T1, predicate=lambda o: True)
            result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
            self.assertEqual(_ttms(bundle), (), role)
            self.assertIn(orphan.observation_id, self._refusal(result, role))

    def test_case_61_an_identity_not_visible_in_the_mode_or_a_legacy_observation_is_unresolved(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [CURRENT_260], recorded_at=T1, predicate=lambda o: True)
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)  # identical retrieval: verified attach at T2
        self.assertEqual(bundle["period_identities"].get_exact(orphan.observation_id).recorded_at, T2)
        arguments = dict(role="current", metric_id="REVENUE_QUARTERLY", company_id=COMPANY, period_end=dt.date(2025, 3, 31),
                         concept=TOTAL, metric_observations=bundle["observations"],
                         period_identities=bundle["period_identities"], documents=bundle["documents"], chunks=bundle["chunks"])
        replay = discover_ttm_input_group(as_of=utc(2026, 4, 1), mode=AsOfMode.OPERATIONAL_REPLAY, **arguments)
        self.assertEqual(replay.unresolved_observation_ids, (orphan.observation_id,))
        research = discover_ttm_input_group(as_of=B, mode=AsOfMode.RESEARCH, **arguments)
        self.assertEqual(([m[0].observation_id for m in research.members], research.unresolved_observation_ids),
                         ([orphan.observation_id], ()))
        legacy_bundle = new_bundle()
        legacy = _ingest_legacy_fiscal_year(legacy_bundle)
        result = ingest(legacy_bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(_ttms(legacy_bundle), ())
        self.assertIn(legacy.observation_id, self._refusal(result, "fiscal_year"))

    def test_case_62_a_verified_repair_then_refuses_on_value(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [fy(), PRIOR, q("2025-01-01", "2025-03-31", 270, accn=Q25X)], recorded_at=T1,
                                    predicate=lambda o: o is not None and o.reported_value == 270.0)
        repaired = ingest(bundle, [q("2025-01-01", "2025-03-31", 270, accn=Q25X)], recorded_at=T2)
        self.assertEqual(repaired.attached_observation_ids, (orphan.observation_id,))
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(_ttms(bundle), ())
        refusal = [s for s in _ttm_skips(result) if f"accn '{Q25}'" in s]
        self.assertTrue(refusal and "visible figures disagree [('current period', [260.0, 270.0])]" in refusal[0], _ttm_skips(result))
        self.assertIn(orphan.observation_id, refusal[0])

    def test_case_63_observations_outside_the_scope_or_ruled_out_by_their_chunk_never_block(self) -> None:
        bundle = new_bundle()
        for rows, kwargs in (
            ([q("2025-01-01", "2025-03-31", 270, accn=Q25X)], {"company_id": "OTHERCO", "cik": 8080}),
            ([q("2024-07-01", "2024-12-31", 500, accn=Q25X)], {}),  # another metric (REVENUE_YTD_HALF)
            ([q("2025-04-01", "2025-06-30", 999, accn=Q25X)], {}),  # another period end
            ([q("2025-01-01", "2025-03-31", 270, accn=Q25X, concept=CONTRACT)], {}),  # another concept, chunk-verified
        ):
            orphan = interrupted_ingest(bundle, rows, recorded_at=T1, predicate=lambda o: True, **kwargs)
            self.assertIsNone(bundle["period_identities"].get_exact(orphan.observation_id))  # none has a record
        self.assertEqual(len(visible(bundle, "REVENUE_YTD_HALF")), 1)
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        (ttm,) = _ttms(bundle)
        self.assertEqual(ttm.reported_value, 1010.0)
        self.assertFalse(any("TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY" in s for s in _ttm_skips(result)))
        contract_orphan = next(o for o in visible(bundle, "REVENUE_QUARTERLY") if o.reported_value == 270.0)
        group = discover_ttm_input_group(
            role="current", metric_id="REVENUE_QUARTERLY", company_id=COMPANY, period_end=dt.date(2025, 3, 31), concept=TOTAL,
            as_of=B, mode=AsOfMode.RESEARCH, metric_observations=bundle["observations"],
            period_identities=bundle["period_identities"], documents=bundle["documents"], chunks=bundle["chunks"],
        )
        self.assertEqual(group.ruled_out_observation_ids, (contract_orphan.observation_id,))

    def test_case_64_replay_applies_the_same_rule_and_history_is_unchanged(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T1)
        (stored,) = _ttms(bundle)
        stored_record = record_of(bundle, stored)
        orphan = interrupted_ingest(bundle, [q("2025-01-01", "2025-03-31", 270, accn=Q25X)], recorded_at=T2,
                                    predicate=lambda o: True)
        replay = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T3)
        self.assertEqual(replay.observations, ())
        self.assertIn(orphan.observation_id, self._refusal(replay, "current"))
        self.assertEqual(_ttms(bundle), (stored,))
        self.assertIs(record_of(bundle, stored), stored_record)


INCOMPLETE_PRIOR = q("2024-01-01", "2024-03-30", 250, accn=Q25Y)  # 89 days: an eligible-shaped prior quarter


class PriorPeriodSelectionTests(unittest.TestCase):
    """Owner clarification of D6 (2026-10-11): fail-closed discovery also governs the choice of the prior
    comparable period's end. A potentially eligible candidate without usable identity cannot disappear before
    that end is chosen; eligibility is established or ruled out from validated source information and the
    approved duration windows, never from identifiers."""

    def test_an_incomplete_prior_candidate_refuses_before_the_end_is_chosen(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T1, predicate=lambda o: True)
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(_ttms(bundle), ())  # before the repair, the producer built 1010 here
        refusals = [s for s in _ttm_skips(result)
                    if "TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY" in s and "role prior_comparable," in s]
        self.assertTrue(refusals and orphan.observation_id in refusals[0], _ttm_skips(result))

    def test_after_a_verified_repair_the_two_prior_periods_still_refuse(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T1, predicate=lambda o: True)
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T3).attached_observation_ids, (orphan.observation_id,))
        replay = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T3)
        self.assertEqual(_ttms(bundle), ())
        self.assertTrue(any("more than one prior comparable period [('2024-01-01', '2024-03-30'), ('2024-01-01', "
                            "'2024-03-31')]" in s for s in _ttm_skips(replay)), _ttm_skips(replay))

    def test_a_stored_ttm_is_unchanged_when_an_incomplete_prior_candidate_appears_later(self) -> None:
        bundle = new_bundle()
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T1)
        (stored,) = _ttms(bundle)
        stored_record = record_of(bundle, stored)
        orphan = interrupted_ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T2, predicate=lambda o: True)
        replay = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T3)
        self.assertEqual(replay.observations, ())
        self.assertTrue(any(orphan.observation_id in s and "role prior_comparable," in s for s in _ttm_skips(replay)))
        self.assertEqual(_ttms(bundle), (stored,))
        self.assertIs(record_of(bundle, stored), stored_record)

    def test_t11_rejects_a_record_whose_prior_end_skipped_an_incomplete_candidate(self) -> None:
        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T1, predicate=lambda o: True)
        ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        prior = next(o for o in visible(bundle, "REVENUE_QUARTERLY") if o.effective_at == utc(2024, 3, 31))
        observation, record = _manual_ttm(bundle, _value(bundle, "REVENUE", 1000), prior, _value(bundle, "REVENUE_QUARTERLY", 260))
        bundle["observations"].add(observation)
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(record)
        self.assertTrue(any(f.startswith("T11:") and orphan.observation_id in f for f in raised.exception.failures),
                        raised.exception.failures)
        self.assertIsNone(bundle["period_identities"].get_exact(observation.observation_id))

    def test_unrelated_periods_companies_metrics_and_concepts_stay_outside_the_check(self) -> None:
        bundle = new_bundle()
        for rows, kwargs in (
            ([q("2024-04-01", "2024-06-30", 240, accn=Q25X)], {}),  # another period: its chunk shows another start
            ([q("2024-01-01", "2024-03-30", 250, accn=Q25X, concept=CONTRACT)], {}),  # another concept, by its chunk
            ([q("2024-01-01", "2024-03-30", 250, accn=Q25X)], {"company_id": "OTHERCO", "cik": 8080}),
            ([q("2024-01-01", "2024-06-29", 480, accn=Q25X)], {}),  # another metric (REVENUE_YTD_HALF)
        ):
            interrupted_ingest(bundle, rows, recorded_at=T1, predicate=lambda o: True, **kwargs)
        _ingest_legacy(bundle, "REVENUE_QUARTERLY", end="2024-06-30", value=240, id_start="2024-01-01")
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        (ttm,) = _ttms(bundle)
        self.assertEqual(ttm.reported_value, 1010.0)
        self.assertFalse(any("TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY" in s for s in _ttm_skips(result)), _ttm_skips(result))

    def test_a_legacy_candidate_is_ruled_in_only_by_the_approved_duration_window_never_by_its_id(self) -> None:
        # The old-format id text claims a start of 2023-12-31; it is never read. The end, 2024-04-01, lies in
        # the approved quarter window for a period starting 2024-01-01 (89-92 elapsed days), so the legacy
        # observation could be the prior comparable period, and construction is refused.
        bundle = new_bundle()
        legacy = _ingest_legacy(bundle, "REVENUE_QUARTERLY", end="2024-04-01", value=250, id_start="2023-12-31")
        result = ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T2)
        self.assertEqual(_ttms(bundle), ())
        self.assertTrue(any(legacy.observation_id in s and "role prior_comparable," in s for s in _ttm_skips(result)))

    def test_prior_period_discovery_in_both_point_in_time_modes(self) -> None:
        from investment_engine.point_in_time.period_identity import discover_prior_comparable_periods

        bundle = new_bundle()
        orphan = interrupted_ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T1, predicate=lambda o: True)
        arguments = dict(metric_id="REVENUE_QUARTERLY", company_id=COMPANY, fiscal_year_start=dt.date(2024, 1, 1),
                         concept=TOTAL, metric_observations=bundle["observations"],
                         period_identities=bundle["period_identities"], documents=bundle["documents"], chunks=bundle["chunks"])
        before = discover_prior_comparable_periods(as_of=B, mode=AsOfMode.RESEARCH, **arguments)
        self.assertEqual((before.period_ends, before.incomplete_observation_ids), ((), (orphan.observation_id,)))
        ingest(bundle, [INCOMPLETE_PRIOR], recorded_at=T2)  # verified repair, recorded at T2
        research = discover_prior_comparable_periods(as_of=B, mode=AsOfMode.RESEARCH, **arguments)
        self.assertEqual((research.period_ends, research.incomplete_observation_ids), ((dt.date(2024, 3, 30),), ()))
        replay_before = discover_prior_comparable_periods(as_of=utc(2026, 4, 1), mode=AsOfMode.OPERATIONAL_REPLAY, **arguments)
        self.assertEqual(replay_before.incomplete_observation_ids, (orphan.observation_id,))
        replay_after = discover_prior_comparable_periods(as_of=T2, mode=AsOfMode.OPERATIONAL_REPLAY, **arguments)
        self.assertEqual((replay_after.period_ends, replay_after.incomplete_observation_ids), ((dt.date(2024, 3, 30),), ()))


T0 = utc(2026, 1, 1)


def _attach_identity(bundle, observation, *, recorded_at):
    """A verified attach through the repository itself: the record is built from the observation's STORED chunk
    and the repository runs the full S1-S7 / V1-V6 validation before writing it."""
    chunk = bundle["chunks"].get(observation.source_chunk_id)
    fact = parse_canonical_fact(chunk.raw_text.text)
    start, end = dt.date.fromisoformat(fact["start"]), dt.date.fromisoformat(fact["end"])
    elapsed = (end - start).days
    kind = classify_elapsed_days(elapsed)
    record = ReportedPeriodIdentity(
        period_identity_id="PERIOD-" + observation.observation_id, observation_id=observation.observation_id,
        variant=PeriodIdentityVariant.FACT_DURATION, period_kind=ReportedPeriodKind(kind), period_start=start,
        period_end=end, elapsed_days=elapsed, annual_length_class=annual_length_class(elapsed) if kind == "ANNUAL" else None,
        classification_rule_id="XBRL_ELAPSED_DAYS_PERIOD_KIND", classification_rule_version="1",
        publicly_available_at=observation.publicly_available_at, ingested_at=recorded_at, recorded_at=recorded_at,
        source_chunk_id=chunk.chunk_id, source_content_hash=chunk.content_hash, source_taxonomy=fact["taxonomy"],
        source_concept=fact["concept"], source_unit=fact["unit"], source_accession=fact["accn"],
    )
    bundle["period_identities"].add(record)
    return record


def _standard_ttm_parts(bundle, *, observation_recorded_at, record_recorded_at):
    """The standard FY 1000, prior 250, current 260 TTM, built by hand with explicit recording times (derived
    2024-04-01 .. 2025-03-31, 364 elapsed days), without reading any input's record."""
    fy_obs, prior_obs, current = (_value(bundle, "REVENUE", 1000), _value(bundle, "REVENUE_QUARTERLY", 250),
                                  _value(bundle, "REVENUE_QUARTERLY", 260))
    oid = ttm_observation_id(CIK, ttm_input_digest(fiscal_year=fy_obs.observation_id, prior_comparable=prior_obs.observation_id,
                                                   current=current.observation_id, rule_version="2"))
    observation = MetricObservation(
        observation_id=oid, metric_id="REVENUE_TTM", company_id=COMPANY, category=MetricValueCategory.DERIVED,
        reported_value=1010.0, effective_at=utc(2025, 3, 31), publicly_available_at=B,
        ingested_at=observation_recorded_at, recorded_at=observation_recorded_at,
        derivation=DerivationInfo((fy_obs.observation_id, prior_obs.observation_id, current.observation_id), "v", "f"),
    )
    record = ReportedPeriodIdentity(
        period_identity_id="PERIOD-" + oid, observation_id=oid, variant=PeriodIdentityVariant.DERIVED_TTM,
        period_kind=ReportedPeriodKind.TTM, period_start=dt.date(2024, 4, 1), period_end=dt.date(2025, 3, 31),
        elapsed_days=364, annual_length_class=AnnualLengthClass.ELAPSED_364_365,
        classification_rule_id="S0B_TTM_CONSTRUCTION", classification_rule_version="2", publicly_available_at=B,
        ingested_at=record_recorded_at, recorded_at=record_recorded_at,
        ttm_fiscal_year_observation_id=fy_obs.observation_id, ttm_prior_comparable_observation_id=prior_obs.observation_id,
        ttm_current_observation_id=current.observation_id,
    )
    return observation, record


class TtmRecordTimingTests(unittest.TestCase):
    """Owner clarification of T5 (2026-10-11): every input identity must have been recorded no later than the TTM
    OBSERVATION's own `recorded_at`. The companion record keeps its own timing checks, and may be written later."""

    def test_an_input_identity_recorded_after_the_ttm_observation_is_rejected(self) -> None:
        bundle = new_bundle()
        interrupted_ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T0,
                           predicate=lambda o: o is not None and o.reported_value == 260.0)
        observation, record = _standard_ttm_parts(bundle, observation_recorded_at=T1, record_recorded_at=T3)
        bundle["observations"].add(observation)  # the TTM observation at T1, while the current input had no identity
        repaired = ingest(bundle, [CURRENT_260], recorded_at=T2)  # verified repair of the current input at T2
        current = _value(bundle, "REVENUE_QUARTERLY", 260)
        self.assertEqual(repaired.attached_observation_ids, (current.observation_id,))
        with self.assertRaises(PeriodIdentityValidationError) as raised:
            bundle["period_identities"].add(record)  # companion record at T3
        self.assertTrue(any(f.startswith("T5:") for f in raised.exception.failures), raised.exception.failures)
        self.assertIsNone(bundle["period_identities"].get_exact(observation.observation_id))
        # Both modes agree: at the TTM observation's own recording time the current input had no usable identity
        # under OPERATIONAL_REPLAY_AS_OF; under RESEARCH_AS_OF at the TTM's availability it is now a member.
        arguments = dict(role="current", metric_id="REVENUE_QUARTERLY", company_id=COMPANY, period_end=dt.date(2025, 3, 31),
                         concept=TOTAL, metric_observations=bundle["observations"],
                         period_identities=bundle["period_identities"], documents=bundle["documents"], chunks=bundle["chunks"])
        self.assertEqual(discover_ttm_input_group(as_of=T1, mode=AsOfMode.OPERATIONAL_REPLAY, **arguments).unresolved_observation_ids,
                         (current.observation_id,))
        self.assertEqual([m[0].observation_id for m in discover_ttm_input_group(as_of=B, mode=AsOfMode.RESEARCH, **arguments).members],
                         [current.observation_id])

    def test_boundaries_and_legitimate_later_companion_records(self) -> None:
        for repaired_at, accepted in (
            (utc(2026, 2, 1), True),  # the input identity recorded before the TTM observation (T1)
            (T1, True),  # recorded at exactly the TTM observation's recording time
            (T1 + dt.timedelta(microseconds=1), False),  # recorded just after it
        ):
            bundle = new_bundle()
            interrupted_ingest(bundle, [fy(), PRIOR, CURRENT_260], recorded_at=T0,
                               predicate=lambda o: o is not None and o.reported_value == 260.0)
            _attach_identity(bundle, _value(bundle, "REVENUE_QUARTERLY", 260), recorded_at=repaired_at)
            observation, record = _standard_ttm_parts(bundle, observation_recorded_at=T1, record_recorded_at=T3)
            bundle["observations"].add(observation)
            if accepted:
                bundle["period_identities"].add(record)  # the companion record, written later (T3), is accepted
                self.assertEqual(bundle["period_identities"].get_exact(observation.observation_id).recorded_at, T3)
            else:
                with self.assertRaises(PeriodIdentityValidationError) as raised:
                    bundle["period_identities"].add(record)
                self.assertTrue(any(f.startswith("T5:") for f in raised.exception.failures), raised.exception.failures)

if __name__ == "__main__":
    unittest.main()
