"""Corpus V2 -003 availability rules: envelopes, window eligibility,
representation knowability, body selection, first-two slots, baselines and
completeness. Synthetic metadata only."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.evaluation.corpus_v2.availability import (
    AvailabilityEvidence,
    CompanyCompleteness,
    EligibilityStatus,
    SlotDisposition,
    SlotRecord,
    SlotStatus,
    SlotUnavailability,
    UnavailabilityReason,
    assess_company_announcements,
    build_slot_records,
    combine_availability,
    company_completeness,
    permitted_representations,
    representation_latest,
    select_baselines,
    select_body_at,
    select_target_body,
    window_eligibility,
)
from investment_engine.research_timing.timing import EvidenceAvailabilityPrecision

from tests.evaluation.corpus_v2.fixtures import (
    BINDING,
    CHANNEL,
    EDGAR,
    ISSUER_CIK,
    ITEM_2_02,
    announcement,
    evidence,
    exhibit,
    ir_release,
    utc,
)

WINDOW_START = utc(2026, 10, 3, 12)
WINDOW_END = WINDOW_START + dt.timedelta(days=270)


class ItemTwoZeroTwoIsNeverRepresentationEvidenceTests(unittest.TestCase):
    """REQUIRED regression (RFC §1): an Item 2.02 announcement timestamp
    cannot by itself make the SEC exhibit representation available before
    EDGAR acceptance."""

    def setUp(self) -> None:
        # The 8-K says the release went out at 16:05 ET (20:05Z); EDGAR accepted
        # the 8-K carrying EX-99.1 at 21:30Z. There is no other copy.
        self.statement_at = utc(2026, 10, 20, 20, 5)
        self.accepted_at = utc(2026, 10, 20, 21, 30)
        self.a = announcement("Q3", statement=self.statement_at, acceptance=self.accepted_at)

    def test_the_exhibit_copy_is_available_only_at_its_own_edgar_acceptance(self) -> None:
        (sec_copy,) = permitted_representations(self.a)
        self.assertEqual(representation_latest(self.a, sec_copy), self.accepted_at)

    def test_the_engine_cutoff_and_body_never_precede_edgar_acceptance(self) -> None:
        selection = select_target_body(self.a)
        self.assertEqual(selection.t_eval, self.accepted_at)
        self.assertEqual(selection.body.representation_id, "EX")
        self.assertIsNone(select_body_at(self.a, self.statement_at))
        self.assertIsNone(select_body_at(self.a, self.accepted_at - dt.timedelta(microseconds=1)))
        self.assertEqual(select_body_at(self.a, self.accepted_at).representation_id, "EX")

    def test_without_edgar_acceptance_the_statement_makes_no_copy_knowable(self) -> None:
        only_statement = announcement("Q3", statement=self.statement_at)
        selection = select_target_body(only_statement)
        self.assertIsNone(selection.t_eval)
        self.assertIsNone(selection.body)
        slots = build_slot_records(BINDING, [only_statement], issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END,
                                   recorded_at=utc(2026, 10, 21))
        self.assertEqual(slots, ())  # no upper bound at all: availability UNKNOWN, never a slot

    def test_an_item_2_02_statement_cannot_be_attached_to_a_copy(self) -> None:
        with self.assertRaises(ValueError):
            evidence("S", ITEM_2_02, instant=self.statement_at, rep="EX")

    def test_the_statement_still_bounds_the_announcement_from_below(self) -> None:
        envelope = self.a.envelope()
        self.assertEqual((envelope.earliest, envelope.latest), (self.statement_at, self.accepted_at))
        self.assertIs(envelope.precision, EvidenceAvailabilityPrecision.BOUNDED)

    def test_an_earlier_ir_copy_is_read_until_the_exhibit_is_accepted(self) -> None:
        both = announcement("Q3", statement=self.statement_at, acceptance=self.accepted_at, ir_at=utc(2026, 10, 20, 20, 6))
        selection = select_target_body(both)
        self.assertEqual(selection.t_eval, utc(2026, 10, 20, 20, 6))
        self.assertEqual(selection.body.representation_id, "IR")  # the preferred exhibit was not yet public
        self.assertEqual(select_body_at(both, self.accepted_at).representation_id, "EX")


class EnvelopeTests(unittest.TestCase):
    def test_earliest_is_the_max_of_lower_bounds_and_latest_the_min_of_upper_bounds(self) -> None:
        a = announcement("Q", statement=utc(2026, 10, 20, 20, 5), acceptance=utc(2026, 10, 20, 21, 30),
                         ir_at=utc(2026, 10, 20, 20, 10))
        envelope = a.envelope()
        self.assertEqual(envelope.earliest, utc(2026, 10, 20, 20, 5))
        self.assertEqual(envelope.latest, utc(2026, 10, 20, 20, 10))
        self.assertEqual(envelope.upper_evidence_ids, ("P",))

    def test_equal_bounds_are_exact(self) -> None:
        t = utc(2026, 10, 20, 20, 5)
        envelope = announcement("Q", statement=t, acceptance=t).envelope()
        self.assertIs(envelope.precision, EvidenceAvailabilityPrecision.EXACT)

    def test_date_only_bounds_use_the_widest_valid_interval_unless_a_zone_is_stated(self) -> None:
        envelope = announcement("Q", statement_date=dt.date(2026, 10, 20), ir_date=dt.date(2026, 10, 20),
                                representations=[exhibit(), ir_release()]).envelope()
        self.assertIs(envelope.precision, EvidenceAvailabilityPrecision.DATE_ONLY)
        self.assertEqual(envelope.earliest, utc(2026, 10, 19, 10))  # 00:00 at UTC+14
        self.assertEqual(envelope.latest, utc(2026, 10, 21, 12))  # 24:00 at UTC-12
        stated = evidence("S", ITEM_2_02, date=dt.date(2026, 10, 20), zone="America/New_York")
        self.assertEqual(stated.lower_bound(), utc(2026, 10, 20, 4))

    def test_an_eastern_midnight_lower_bound_applies_only_to_date_only_evidence(self) -> None:
        bound = evidence("S", ITEM_2_02, date=dt.date(2026, 10, 20), zone=None)
        eastern = AvailabilityEvidence("S", ITEM_2_02, "loc", date=dt.date(2026, 10, 20), lower_bound_zone="America/New_York")
        self.assertEqual(bound.lower_bound(), utc(2026, 10, 19, 10))  # UTC+14
        self.assertEqual(eastern.lower_bound(), utc(2026, 10, 20, 4))  # 00:00 EDT
        self.assertEqual(eastern.upper_bound(), bound.upper_bound())  # the upper bound is never tightened
        with self.assertRaises(ValueError):
            AvailabilityEvidence("S", ITEM_2_02, "loc", instant=utc(2026, 10, 20), lower_bound_zone="America/New_York")

    def test_mixed_timestamp_and_date_evidence_is_bounded(self) -> None:
        envelope = announcement("Q", statement_date=dt.date(2026, 10, 20), acceptance=utc(2026, 10, 20, 21, 30)).envelope()
        self.assertIs(envelope.precision, EvidenceAvailabilityPrecision.BOUNDED)

    def test_no_lower_or_no_upper_bound_is_unknown(self) -> None:
        self.assertIs(announcement("Q", acceptance=utc(2026, 10, 20, 21)).envelope().precision, EvidenceAvailabilityPrecision.UNKNOWN)
        self.assertIs(announcement("Q", statement=utc(2026, 10, 20, 21)).envelope().precision, EvidenceAvailabilityPrecision.UNKNOWN)

    def test_a_lower_bound_after_an_upper_bound_is_a_recorded_conflict(self) -> None:
        envelope = announcement("Q", statement=utc(2026, 10, 21), acceptance=utc(2026, 10, 20, 21)).envelope()
        self.assertTrue(envelope.conflicting)

    def test_evidence_shape_is_enforced(self) -> None:
        with self.assertRaises(ValueError):
            AvailabilityEvidence("E", EDGAR, "loc", date=dt.date(2026, 10, 20))  # acceptance must be exact
        with self.assertRaises(ValueError):
            AvailabilityEvidence("E", CHANNEL, "loc", instant=utc(2026, 10, 20))  # must name its copy
        with self.assertRaises(ValueError):
            AvailabilityEvidence("E", ITEM_2_02, "loc", instant=utc(2026, 10, 20), date=dt.date(2026, 10, 20))
        with self.assertRaises(ValueError):
            AvailabilityEvidence("E", ITEM_2_02, "loc", instant=dt.datetime(2026, 10, 20))
        with self.assertRaises(ValueError):
            AvailabilityEvidence("E", ITEM_2_02, "loc", instant=utc(2026, 10, 20), stated_zone="America/New_York")


class EligibilityTests(unittest.TestCase):
    def _status(self, earliest, latest):
        return window_eligibility(
            combine_availability([evidence("L", ITEM_2_02, instant=earliest)], [evidence("U", EDGAR, instant=latest, rep="EX")]),
            window_start=WINDOW_START, window_end=WINDOW_END,
        )

    def test_the_frozen_eligibility_table(self) -> None:
        start, end, hour = WINDOW_START, WINDOW_END, dt.timedelta(hours=1)
        cases = (
            (start, start, EligibilityStatus.ELIGIBLE),  # exact at the start is in
            (end - hour, end - hour, EligibilityStatus.ELIGIBLE),
            (end, end, EligibilityStatus.OUTSIDE_WINDOW),  # exact at the end is out
            (start - hour, start - hour, EligibilityStatus.OUTSIDE_WINDOW),
            (start - hour, start + hour, EligibilityStatus.STRADDLES_WINDOW_START),  # never guessed in
            (end - hour, end + hour, EligibilityStatus.STRADDLES_WINDOW_END),
            (start + hour, end - hour, EligibilityStatus.ELIGIBLE),
            (start + 2 * hour, start + hour, EligibilityStatus.AVAILABILITY_CONFLICT),
        )
        for earliest, latest, expected in cases:
            with self.subTest(earliest=earliest, latest=latest):
                self.assertIs(self._status(earliest, latest), expected)

    def test_unknown_availability_is_never_eligible(self) -> None:
        envelope = announcement("Q", acceptance=WINDOW_START + dt.timedelta(days=10)).envelope()
        self.assertIs(window_eligibility(envelope, window_start=WINDOW_START, window_end=WINDOW_END),
                      EligibilityStatus.AVAILABILITY_UNKNOWN)

    def test_a_date_only_envelope_on_the_window_start_date_straddles_it(self) -> None:
        envelope = announcement("Q", statement_date=WINDOW_START.date(), acceptance=WINDOW_START + dt.timedelta(hours=8)).envelope()
        self.assertIs(window_eligibility(envelope, window_start=WINDOW_START, window_end=WINDOW_END),
                      EligibilityStatus.STRADDLES_WINDOW_START)


class PermittedRepresentationTests(unittest.TestCase):
    def test_ex_99_1_else_the_lowest_ex_99_x_then_the_ir_release_and_never_an_amendment(self) -> None:
        a = announcement("Q", acceptance=utc(2026, 10, 20, 21), representations=[
            exhibit("EX", "EX-99.2"), exhibit("EX3", "EX-99.3"), exhibit("EXA", "EX-99.1", amendment=True), ir_release(),
            ir_release("IRA", amendment=True),
        ])
        self.assertEqual([r.representation_id for r in permitted_representations(a)], ["EX", "IR"])

    def test_source_types_are_the_precise_labels(self) -> None:
        self.assertEqual(exhibit().source_type, "SEC_8K_ITEM_2_02_EXHIBIT")
        self.assertEqual(ir_release().source_type, "IR_EARNINGS_RELEASE")

    def test_an_exhibit_needs_an_exhibit_99_type(self) -> None:
        with self.assertRaises(ValueError):
            exhibit(number="EX-10.1")
        with self.assertRaises(ValueError):
            exhibit(number="EX-99A")

    def test_ex_99_1_wins_otherwise_a_bare_ex_99_counts_as_the_lowest(self) -> None:
        def chosen(*numbers):
            reps = [exhibit(f"E{i}", n) for i, n in enumerate(numbers)]
            a = announcement("Q", representations=reps)
            return [r.exhibit_number for r in permitted_representations(a)]

        self.assertEqual(chosen("EX-99", "EX-99.1"), ["EX-99.1"])
        self.assertEqual(chosen("EX-99.2", "EX-99"), ["EX-99"])
        self.assertEqual(chosen("EX-99.3", "EX-99.2"), ["EX-99.2"])
        self.assertEqual(chosen("EX-99"), ["EX-99"])


class SlotSelectionTests(unittest.TestCase):
    def _q(self, name, day, accession=None):
        t = WINDOW_START + dt.timedelta(days=day)
        return announcement(name, statement=t, acceptance=t + dt.timedelta(minutes=30), accession=accession)

    def test_the_first_two_eligible_by_latest_then_earliest_then_accession_are_the_slots(self) -> None:
        early = announcement("PRE", statement=WINDOW_START - dt.timedelta(days=60), acceptance=WINDOW_START - dt.timedelta(days=60))
        straddle = announcement("STR", statement=WINDOW_START - dt.timedelta(hours=1), acceptance=WINDOW_START + dt.timedelta(hours=1))
        q1, q2, q3 = self._q("Q1", 20), self._q("Q2", 110), self._q("Q3", 200)
        assessed = {r.announcement_id: r for r in assess_company_announcements(
            [q3, early, q2, straddle, q1], issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END,
        )}
        self.assertEqual((assessed["Q1"].slot_number, assessed["Q2"].slot_number), (1, 2))
        self.assertIs(assessed["Q3"].disposition, SlotDisposition.QUALIFYING_NOT_SELECTED)
        self.assertIs(assessed["STR"].eligibility, EligibilityStatus.STRADDLES_WINDOW_START)
        self.assertIs(assessed["PRE"].disposition, SlotDisposition.NOT_ELIGIBLE)

    def test_ties_on_availability_are_broken_by_accession(self) -> None:
        a, b = self._q("A", 20, accession="0000000000-26-000002"), self._q("B", 20, accession="0000000000-26-000001")
        assessed = {r.announcement_id: r.slot_number for r in assess_company_announcements([a, b], issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END)}
        self.assertEqual(assessed, {"B": 1, "A": 2})

    def test_only_announcements_filed_by_the_issuers_frozen_cik_qualify(self) -> None:
        foreign = announcement("F", statement=WINDOW_START + dt.timedelta(days=5), acceptance=WINDOW_START + dt.timedelta(days=5),
                               filer_cik=ISSUER_CIK + 1)
        with self.assertRaises(ValueError):
            assess_company_announcements([self._q("Q1", 20), foreign], issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END)
        target = self._q("T", 120)
        with self.assertRaises(ValueError):
            select_baselines(target, [foreign], t_eval=target.envelope().latest)
        with self.assertRaises(ValueError):
            announcement("Z", acceptance=WINDOW_START, filer_cik=0)

    def test_one_company_at_a_time(self) -> None:
        with self.assertRaises(ValueError):
            assess_company_announcements([self._q("A", 20), announcement("B", statement=WINDOW_START, acceptance=WINDOW_START, company="OTHER")],
                                         issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END)

    def test_slot_records_carry_the_envelope_cutoff_body_and_binding(self) -> None:
        q1 = self._q("Q1", 20)
        (slot,) = build_slot_records(BINDING, [q1], issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END, recorded_at=utc(2026, 11, 1))
        self.assertEqual(slot.binding, BINDING)
        self.assertEqual(slot.t_eval, q1.envelope().latest)
        self.assertEqual((slot.body_representation_id, slot.body_source_type), ("EX", "SEC_8K_ITEM_2_02_EXHIBIT"))
        self.assertEqual(slot.representation_latest, (("EX", q1.envelope().latest),))

    def test_a_selected_announcement_with_no_knowable_copy_is_recorded_unavailable(self) -> None:
        # Eligible by its envelope, but its only exhibit is an amendment: no permitted copy.
        a = announcement("Q1", statement=WINDOW_START + dt.timedelta(days=20), acceptance=WINDOW_START + dt.timedelta(days=20, hours=1),
                         representations=[exhibit(amendment=True)])
        (slot,) = build_slot_records(BINDING, [a], issuer_cik=ISSUER_CIK, window_start=WINDOW_START, window_end=WINDOW_END, recorded_at=utc(2026, 11, 1))
        self.assertIs(slot.status, SlotStatus.NO_KNOWABLE_PERMITTED_REPRESENTATION)
        self.assertIsNone(slot.t_eval)


class CompletenessTests(unittest.TestCase):
    def _slot(self, number, status=SlotStatus.BODY_SELECTED):
        selected = status is SlotStatus.BODY_SELECTED
        t = WINDOW_START + dt.timedelta(days=20 * number)
        return SlotRecord(
            binding=BINDING, company_id="ACME", slot_number=number, announcement_id=f"Q{number}", edgar_accession=f"acc{number}",
            announcement_earliest=t, announcement_latest=t, announcement_precision=EvidenceAvailabilityPrecision.EXACT,
            status=status, t_eval=t if selected else None, body_representation_id="EX" if selected else None,
            body_source_type="SEC_8K_ITEM_2_02_EXHIBIT" if selected else None, representation_latest=(), recorded_at=t,
        )

    def test_k_available_slots_decide_completeness_and_the_company_never_leaves_the_denominator(self) -> None:
        unavailable = SlotUnavailability(BINDING, "ACME", 2, UnavailabilityReason.TEXT_CORRUPT, "checksum mismatch", utc(2027, 1, 1))
        self.assertIs(company_completeness("ACME", [self._slot(1), self._slot(2)], []), CompanyCompleteness.COMPLETE)
        self.assertIs(company_completeness("ACME", [self._slot(1), self._slot(2)], [unavailable]), CompanyCompleteness.PARTIAL)
        self.assertIs(company_completeness("ACME", [self._slot(1)], []), CompanyCompleteness.PARTIAL)
        self.assertIs(company_completeness("ACME", [self._slot(1, SlotStatus.NO_KNOWABLE_PERMITTED_REPRESENTATION)], []),
                      CompanyCompleteness.NO_EVALUABLE_DOCUMENT)
        self.assertIs(company_completeness("ACME", [], []), CompanyCompleteness.NO_EVALUABLE_DOCUMENT)

    def test_an_unavailability_must_carry_its_evidence(self) -> None:
        with self.assertRaises(ValueError):
            SlotUnavailability(BINDING, "ACME", 1, UnavailabilityReason.TEXT_UNOBTAINABLE, " ", utc(2027, 1, 1))

    def test_a_slot_is_one_or_two(self) -> None:
        with self.assertRaises(ValueError):
            self._slot(3)


class BaselineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.target_earliest = WINDOW_START + dt.timedelta(days=30)
        self.target = announcement("T", statement=self.target_earliest, acceptance=self.target_earliest + dt.timedelta(hours=1))
        self.t_eval = self.target_earliest + dt.timedelta(hours=1)

    def _prior(self, name, days_before, **kwargs):
        t = self.target_earliest - dt.timedelta(days=days_before)
        return announcement(name, statement=t - dt.timedelta(minutes=5), acceptance=t, **kwargs)

    def test_the_four_most_recent_strictly_earlier_announcements(self) -> None:
        priors = [self._prior(f"B{i}", 91 * i) for i in range(1, 7)]
        chosen = select_baselines(self.target, priors, t_eval=self.t_eval)
        self.assertEqual([a.announcement_id for a, _ in chosen], ["B1", "B2", "B3", "B4"])

    def test_latest_must_be_strictly_before_the_targets_earliest(self) -> None:
        at_boundary = announcement("EDGE", statement=self.target_earliest - dt.timedelta(hours=1), acceptance=self.target_earliest)
        self.assertEqual(select_baselines(self.target, [at_boundary], t_eval=self.t_eval), ())

    def test_unknown_or_conflicting_availability_never_qualifies(self) -> None:
        unknown = announcement("U", acceptance=self.target_earliest - dt.timedelta(days=90))
        conflict = announcement("C", statement=self.target_earliest - dt.timedelta(days=80),
                                acceptance=self.target_earliest - dt.timedelta(days=90))
        self.assertEqual(select_baselines(self.target, [unknown, conflict], t_eval=self.t_eval), ())

    def test_other_companies_and_the_target_itself_are_never_baselines(self) -> None:
        other = self._prior("X", 90, company="OTHER")
        self.assertEqual(select_baselines(self.target, [other, self.target], t_eval=self.t_eval), ())

    def test_a_baseline_is_read_through_a_copy_knowable_by_the_targets_cutoff(self) -> None:
        prior = self._prior("B1", 90, ir_at=self.target_earliest - dt.timedelta(days=90, minutes=1))
        ((_, body),) = select_baselines(self.target, [prior], t_eval=self.t_eval)
        self.assertEqual(body.representation_id, "EX")  # highest precedence among the knowable copies

    def test_fewer_than_four_loads_what_exists(self) -> None:
        self.assertEqual(len(select_baselines(self.target, [self._prior("B1", 90)], t_eval=self.t_eval)), 1)
        self.assertEqual(select_baselines(self.target, [], t_eval=self.t_eval), ())


if __name__ == "__main__":
    unittest.main()
