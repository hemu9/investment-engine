"""Phase 7, first slice: research timing, value-of-delay interpretation,
and frozen rejected-idea audit sampling, per docs/ENGINE_SPEC.md §30,
§33.6, §81.4, §81.12, §81.16.

Critical distinctions under test throughout: correctness vs. timeliness
(four independent research-timing timestamps, never collapsed into one);
an availability envelope (§81.4) rather than a guessed exact instant;
`delay_status` as an exact, deterministic three-state derivation with no
hidden "closing soon" state; and `REJECTED_IDEA_AUDIT_DRAW` freezing the
exact eligible population (not only its size) with a fully reproducible,
outcome-blind `SIMPLE_RANDOM_HASH_V1` sampling primitive.
"""

from __future__ import annotations

import hashlib
import unittest

from investment_engine.research_timing import (
    DelayStatus,
    EvidenceAvailabilityPrecision,
    RejectedIdeaAuditDraw,
    RejectedIdeaAuditSample,
    ResearchTimingRecord,
    SamplingMethod,
    ValueOfDelayAssessment,
    canonical_population_hash,
    exact_evidence_availability_envelope,
    simple_random_hash_v1,
)
from tests.research_timing.fixtures import (
    make_audit_draw, make_audit_sample, make_delay_assessment, make_timing_record, new_research_timing_bundle, utc,
)


class ResearchTimingRecordTests(unittest.TestCase):
    def test_exact_envelope_is_valid(self) -> None:
        bundle = new_research_timing_bundle()
        record = make_timing_record(bundle, "TIMING-1")
        self.assertEqual(record.evidence_availability_precision, EvidenceAvailabilityPrecision.EXACT)
        self.assertEqual(record.evidence_availability_earliest, record.evidence_availability_latest)
        self.assertEqual(record.evidence_availability_earliest, record.evidence_available_at)

    def test_exact_helper_builds_an_honest_envelope(self) -> None:
        ts = utc(2025, 1, 2)
        earliest, latest, precision, available_at = exact_evidence_availability_envelope(ts)
        self.assertEqual((earliest, latest, precision, available_at), (ts, ts, EvidenceAvailabilityPrecision.EXACT, ts))

    def test_exact_with_mismatched_earliest_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_timing_record(
                bundle, "TIMING-BAD", evidence_availability_earliest=utc(2025, 1, 1),
                evidence_availability_latest=utc(2025, 1, 2), evidence_available_at=utc(2025, 1, 2),
            )

    def test_non_exact_with_fabricated_exact_timestamp_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_timing_record(
                bundle, "TIMING-BAD", evidence_availability_precision=EvidenceAvailabilityPrecision.BOUNDED,
                evidence_availability_earliest=utc(2025, 1, 1), evidence_availability_latest=utc(2025, 1, 3),
                evidence_available_at=utc(2025, 1, 2),
            )

    def test_bounded_envelope_without_exact_value_is_valid(self) -> None:
        bundle = new_research_timing_bundle()
        record = make_timing_record(
            bundle, "TIMING-BOUNDED", evidence_availability_precision=EvidenceAvailabilityPrecision.BOUNDED,
            evidence_availability_earliest=utc(2025, 1, 1), evidence_availability_latest=utc(2025, 1, 3),
            evidence_available_at=None,
        )
        self.assertIsNone(record.evidence_available_at)

    def test_earliest_after_latest_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_timing_record(
                bundle, "TIMING-BAD", evidence_availability_precision=EvidenceAvailabilityPrecision.BOUNDED,
                evidence_availability_earliest=utc(2025, 1, 5), evidence_availability_latest=utc(2025, 1, 1),
                evidence_available_at=None,
            )

    def test_unknown_with_absent_latest_is_accepted_without_inventing_one(self) -> None:
        bundle = new_research_timing_bundle()
        record = make_timing_record(
            bundle, "TIMING-UNKNOWN", evidence_availability_precision=EvidenceAvailabilityPrecision.UNKNOWN,
            evidence_availability_earliest=None, evidence_availability_latest=None, evidence_available_at=None,
        )
        self.assertIsNone(record.evidence_availability_latest)
        self.assertIsNone(record.evidence_available_at)

    def test_analysis_before_research_opened_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_timing_record(bundle, "TIMING-BAD", research_opened_at=utc(2025, 1, 5), analysis_completed_at=utc(2025, 1, 1))

    def test_analysis_before_known_latest_evidence_availability_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_timing_record(
                bundle, "TIMING-BAD", research_opened_at=utc(2025, 1, 1),
                evidence_availability_precision=EvidenceAvailabilityPrecision.BOUNDED,
                evidence_availability_earliest=utc(2025, 1, 5), evidence_availability_latest=utc(2025, 1, 10),
                evidence_available_at=None, analysis_completed_at=utc(2025, 1, 6),
            )

    def test_evidence_may_predate_research_opened(self) -> None:
        bundle = new_research_timing_bundle()
        record = make_timing_record(
            bundle, "TIMING-1", research_opened_at=utc(2025, 1, 10),
            evidence_availability_earliest=utc(2025, 1, 1), evidence_availability_latest=utc(2025, 1, 1),
            evidence_available_at=utc(2025, 1, 1), analysis_completed_at=utc(2025, 1, 11), usable_at=utc(2025, 1, 12),
        )
        self.assertEqual(record.evidence_availability_earliest, utc(2025, 1, 1))

    def test_usable_before_analysis_complete_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_timing_record(bundle, "TIMING-BAD", analysis_completed_at=utc(2025, 1, 3), usable_at=utc(2025, 1, 1))

    def test_duplicate_record_id_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        with self.assertRaises(ValueError):
            make_timing_record(bundle, "TIMING-1")

    def test_naive_datetime_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        import datetime as dt_naive

        with self.assertRaises(ValueError):
            make_timing_record(bundle, "TIMING-BAD", research_opened_at=dt_naive.datetime(2025, 1, 1))


class ValueOfDelayAssessmentTests(unittest.TestCase):
    def test_no_deadline_or_window_end_is_no_hard_deadline(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1")
        self.assertEqual(assessment.delay_status, DelayStatus.NO_HARD_DEADLINE)

    def test_deadline_only_open(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", deadline_at=utc(2025, 2, 1), as_of_time=utc(2025, 1, 5))
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_OPEN)

    def test_deadline_only_closed(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", deadline_at=utc(2025, 1, 1), as_of_time=utc(2025, 1, 5))
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_CLOSED)

    def test_catalyst_end_only_open(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", catalyst_window_end=utc(2025, 2, 1), as_of_time=utc(2025, 1, 5))
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_OPEN)

    def test_catalyst_end_only_closed(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", catalyst_window_end=utc(2025, 1, 1), as_of_time=utc(2025, 1, 5))
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_CLOSED)

    def test_earlier_of_deadline_and_catalyst_end_controls(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        # deadline is later than catalyst_window_end -- catalyst_window_end
        # (the earlier one) must control the derivation.
        assessment = make_delay_assessment(
            bundle, "DELAY-1", research_timing_id="TIMING-1",
            deadline_at=utc(2025, 3, 1), catalyst_window_end=utc(2025, 1, 10), as_of_time=utc(2025, 1, 20),
        )
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_CLOSED)

    def test_equality_at_closing_time_is_window_closed(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", deadline_at=utc(2025, 1, 5), as_of_time=utc(2025, 1, 5))
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_CLOSED)

    def test_invalid_catalyst_start_after_end_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        with self.assertRaises(ValueError):
            make_delay_assessment(
                bundle, "DELAY-1", research_timing_id="TIMING-1",
                catalyst_window_start=utc(2025, 2, 1), catalyst_window_end=utc(2025, 1, 1),
            )

    def test_catalyst_window_start_never_affects_delay_status(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = make_delay_assessment(
            bundle, "DELAY-1", research_timing_id="TIMING-1",
            catalyst_window_start=utc(2025, 1, 1), catalyst_window_end=utc(2025, 2, 1), as_of_time=utc(2025, 1, 15),
        )
        self.assertEqual(assessment.delay_status, DelayStatus.WINDOW_OPEN)

    def test_stored_delay_status_inconsistent_with_derivation_is_rejected_at_construction(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        with self.assertRaises(ValueError):
            make_delay_assessment(
                bundle, "DELAY-1", research_timing_id="TIMING-1",
                deadline_at=utc(2025, 1, 1), as_of_time=utc(2025, 1, 5), delay_status=DelayStatus.WINDOW_OPEN,
            )

    def test_tampered_stored_delay_status_is_rejected_at_repository_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        # Bypass __post_init__'s own check by mutating a validly-constructed
        # object's __dict__ directly (frozen dataclasses still allow this
        # via object.__setattr__), simulating a tampered/hand-built record
        # reaching the repository without having gone through construction.
        assessment = make_delay_assessment(bundle, "DELAY-2", research_timing_id="TIMING-1", deadline_at=utc(2025, 1, 1), as_of_time=utc(2025, 1, 5))
        tampered = ValueOfDelayAssessment(
            value_of_delay_id="DELAY-TAMPERED", run_id="run-1", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", research_timing_id="TIMING-1",
            deadline_at=utc(2025, 1, 1), catalyst_window_start=None, catalyst_window_end=None,
            delay_status=DelayStatus.WINDOW_CLOSED, rationale="x",
            as_of_time=utc(2025, 1, 5), detected_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        )
        object.__setattr__(tampered, "delay_status", DelayStatus.WINDOW_OPEN)
        with self.assertRaises(ValueError):
            bundle["delay_assessments"].add(tampered)

    def test_missing_referenced_timing_record_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-DOES-NOT-EXIST")

    def test_mismatched_company_id_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1", company_id="COMPANY-1")
        with self.assertRaises(ValueError):
            make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", company_id="COMPANY-2")

    def test_pit_violation_before_timing_record_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1", as_of_time=utc(2025, 1, 10), detected_at=utc(2025, 1, 10), ingested_at=utc(2025, 1, 10), recorded_at=utc(2025, 1, 10))
        with self.assertRaises(ValueError):
            make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", as_of_time=utc(2025, 1, 1))

    def test_duplicate_assessment_id_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1")
        with self.assertRaises(ValueError):
            make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1")

    def test_mismatched_security_id_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1", company_id="COMPANY-1", security_id="SEC-1")
        with self.assertRaises(ValueError):
            make_delay_assessment(bundle, "DELAY-1", research_timing_id="TIMING-1", company_id="COMPANY-1", security_id="SEC-2")

    def test_catalyst_window_tampered_after_construction_is_rejected_at_storage(self) -> None:
        # Valid at construction (catalyst_window_start <= catalyst_window_end,
        # which never enters delay_status derivation, so delay_status
        # remains consistent even after this tampering) -- tamper the
        # frozen catalyst_window_start AFTER construction so it now
        # follows catalyst_window_end, and prove repository storage,
        # not __post_init__, is what catches it.
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = ValueOfDelayAssessment(
            value_of_delay_id="DELAY-1", run_id="run-1", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", research_timing_id="TIMING-1",
            deadline_at=None, catalyst_window_start=utc(2025, 1, 1), catalyst_window_end=utc(2025, 1, 10),
            delay_status=DelayStatus.WINDOW_OPEN, rationale="Catalyst window is preserved as a fact only.",
            as_of_time=utc(2025, 1, 5), detected_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        )
        object.__setattr__(assessment, "catalyst_window_start", utc(2025, 2, 1))
        with self.assertRaises(ValueError):
            bundle["delay_assessments"].add(assessment)

    def test_rationale_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_timing_record(bundle, "TIMING-1")
        assessment = ValueOfDelayAssessment(
            value_of_delay_id="DELAY-1", run_id="run-1", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", research_timing_id="TIMING-1",
            deadline_at=None, catalyst_window_start=None, catalyst_window_end=None,
            delay_status=DelayStatus.NO_HARD_DEADLINE, rationale="No hard deadline exists for this idea.",
            as_of_time=utc(2025, 1, 5), detected_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        )
        object.__setattr__(assessment, "rationale", "   ")
        with self.assertRaises(ValueError):
            bundle["delay_assessments"].add(assessment)


class SimpleRandomHashV1Tests(unittest.TestCase):
    def test_known_vector_matches_independent_manual_computation(self) -> None:
        ids = ["ALPHA", "BETA", "GAMMA", "DELTA", "EPSILON"]
        seed = "seed-42"

        def digest_key(candidate_id: str) -> tuple[int, str]:
            digest = hashlib.sha256(seed.encode("utf-8") + b"|" + candidate_id.encode("utf-8")).digest()
            return (int.from_bytes(digest, "big"), candidate_id)

        expected_full_order = tuple(sorted(sorted(ids), key=digest_key))

        self.assertEqual(simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed=seed, sample_size_target=5), expected_full_order)
        self.assertEqual(simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed=seed, sample_size_target=3), expected_full_order[:3])

    def test_input_order_does_not_change_output(self) -> None:
        result_a = simple_random_hash_v1(eligible_population_candidate_ids=["C", "A", "B"], random_seed="seed", sample_size_target=3)
        result_b = simple_random_hash_v1(eligible_population_candidate_ids=["A", "B", "C"], random_seed="seed", sample_size_target=3)
        self.assertEqual(result_a, result_b)

    def test_same_seed_and_population_repeats_exactly(self) -> None:
        ids = ["X1", "X2", "X3", "X4"]
        first = simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed="seed-A", sample_size_target=2)
        second = simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed="seed-A", sample_size_target=2)
        self.assertEqual(first, second)

    def test_different_seeds_can_change_ordering(self) -> None:
        ids = ["X1", "X2", "X3", "X4", "X5"]
        result_a = simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed="seed-A", sample_size_target=5)
        result_b = simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed="seed-B", sample_size_target=5)
        self.assertNotEqual(result_a, result_b)

    def test_no_replacement(self) -> None:
        result = simple_random_hash_v1(eligible_population_candidate_ids=["A", "B", "C"], random_seed="seed", sample_size_target=3)
        self.assertEqual(len(set(result)), len(result))

    def test_target_larger_than_population_returns_full_population(self) -> None:
        ids = ["A", "B", "C"]
        result = simple_random_hash_v1(eligible_population_candidate_ids=ids, random_seed="seed", sample_size_target=100)
        self.assertEqual(set(result), set(ids))
        self.assertEqual(len(result), 3)

    def test_duplicate_ids_in_population_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            simple_random_hash_v1(eligible_population_candidate_ids=["A", "A", "B"], random_seed="seed", sample_size_target=2)


class RejectedIdeaAuditSampleTests(unittest.TestCase):
    def test_unsupported_sampling_method_name_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            SamplingMethod("STRATIFIED_RANDOM")
        with self.assertRaises(ValueError):
            SamplingMethod("SYSTEMATIC")

    def test_sample_construction_rejects_a_non_enum_sampling_method(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_audit_sample(bundle, "SAMPLE-1", sampling_method="SIMPLE_RANDOM_HASH_V1")

    def test_sample_is_constructed_with_the_only_supported_method(self) -> None:
        bundle = new_research_timing_bundle()
        sample = make_audit_sample(bundle, "SAMPLE-1")
        self.assertEqual(sample.sampling_method, SamplingMethod.SIMPLE_RANDOM_HASH_V1)

    def test_duplicate_sample_id_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1")
        with self.assertRaises(ValueError):
            make_audit_sample(bundle, "SAMPLE-1")

    def test_invalid_population_window_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        with self.assertRaises(ValueError):
            make_audit_sample(bundle, "SAMPLE-1", population_window_start=utc(2025, 1, 1), population_window_end=utc(2024, 1, 1))

    def test_no_stratification_rules_field_exists(self) -> None:
        import dataclasses

        field_names = {f.name for f in dataclasses.fields(RejectedIdeaAuditSample)}
        self.assertNotIn("stratification_rules", field_names)


class RejectedIdeaAuditDrawTests(unittest.TestCase):
    def test_valid_draw_is_accepted(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2)
        draw = make_audit_draw(bundle, "DRAW-1", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=["C-1", "C-2", "C-3", "C-4", "C-5"])
        self.assertEqual(draw.population_size_at_draw, 5)
        self.assertEqual(len(draw.sampled_rejected_candidate_ids), 2)
        for candidate_id in draw.sampled_rejected_candidate_ids:
            self.assertIn(candidate_id, draw.eligible_population_candidate_ids)

    def test_noncanonical_population_order_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        sample = make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-2", "C-1"),
                eligible_population_hash=canonical_population_hash(("C-2", "C-1")),
                population_size_at_draw=2, sampled_rejected_candidate_ids=("C-1",),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_duplicate_population_ids_are_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-1", "C-1", "C-2"),
                eligible_population_hash=canonical_population_hash(("C-1", "C-1", "C-2")),
                population_size_at_draw=3, sampled_rejected_candidate_ids=("C-1",),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_sampled_id_outside_population_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-1", "C-2"),
                eligible_population_hash=canonical_population_hash(("C-1", "C-2")),
                population_size_at_draw=2, sampled_rejected_candidate_ids=("C-OUTSIDE",),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_wrong_population_size_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-1", "C-2"),
                eligible_population_hash=canonical_population_hash(("C-1", "C-2")),
                population_size_at_draw=99, sampled_rejected_candidate_ids=("C-1",),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_tampered_population_hash_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-1", "C-2"),
                eligible_population_hash="not-the-real-hash",
                population_size_at_draw=2, sampled_rejected_candidate_ids=("C-1",),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_duplicate_sampled_ids_are_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-1", "C-2"),
                eligible_population_hash=canonical_population_hash(("C-1", "C-2")),
                population_size_at_draw=2, sampled_rejected_candidate_ids=("C-1", "C-1"),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_missing_referenced_sample_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        draw = RejectedIdeaAuditDraw(
            audit_draw_id="DRAW-1", audit_sample_id="SAMPLE-DOES-NOT-EXIST",
            eligible_population_candidate_ids=("C-1",), eligible_population_hash=canonical_population_hash(("C-1",)),
            population_size_at_draw=1, sampled_rejected_candidate_ids=("C-1",),
            drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        )
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_draw_before_sample_preregistration_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1, preregistered_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_audit_draw(bundle, "DRAW-1", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=["C-1", "C-2"], drawn_at=utc(2025, 1, 1))

    def test_wrong_sampled_count_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2)
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        draw = RejectedIdeaAuditDraw(
            audit_draw_id="DRAW-1", audit_sample_id="SAMPLE-1",
            eligible_population_candidate_ids=eligible, eligible_population_hash=canonical_population_hash(eligible),
            population_size_at_draw=5, sampled_rejected_candidate_ids=("C-1", "C-2", "C-3"),
            drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        )
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_tampered_sampled_set_is_rejected_by_repository_recomputation(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2, random_seed="seed-fixed")
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        real_sample = simple_random_hash_v1(eligible_population_candidate_ids=eligible, random_seed="seed-fixed", sample_size_target=2)
        # Hand-pick a DIFFERENT, but still individually valid (real
        # members, correct count, no duplicates) sampled set -- passes
        # every dataclass-level check but must still be rejected once the
        # repository independently re-derives the real deterministic
        # result and finds a mismatch.
        fake_sample = tuple(c for c in eligible if c not in real_sample)[:2]
        self.assertNotEqual(set(fake_sample), set(real_sample))
        draw = RejectedIdeaAuditDraw(
            audit_draw_id="DRAW-1", audit_sample_id="SAMPLE-1",
            eligible_population_candidate_ids=eligible, eligible_population_hash=canonical_population_hash(eligible),
            population_size_at_draw=5, sampled_rejected_candidate_ids=fake_sample,
            drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        )
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_tampered_sampled_order_is_rejected_by_repository_recomputation(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=3, random_seed="seed-fixed")
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        real_sample = simple_random_hash_v1(eligible_population_candidate_ids=eligible, random_seed="seed-fixed", sample_size_target=3)
        reordered = tuple(reversed(real_sample))
        self.assertNotEqual(reordered, real_sample)
        draw = RejectedIdeaAuditDraw(
            audit_draw_id="DRAW-1", audit_sample_id="SAMPLE-1",
            eligible_population_candidate_ids=eligible, eligible_population_hash=canonical_population_hash(eligible),
            population_size_at_draw=5, sampled_rejected_candidate_ids=reordered,
            drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        )
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_duplicate_draw_id_is_rejected(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        make_audit_draw(bundle, "DRAW-1", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=["C-1", "C-2"])
        with self.assertRaises(ValueError):
            make_audit_draw(bundle, "DRAW-1", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=["C-1", "C-2"])

    def test_reproducibility_same_inputs_produce_the_same_valid_draw(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2, random_seed="seed-fixed")
        eligible = ["C-1", "C-2", "C-3", "C-4", "C-5"]
        draw_a = make_audit_draw(bundle, "DRAW-A", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=eligible)
        draw_b = make_audit_draw(bundle, "DRAW-B", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=eligible)
        self.assertEqual(draw_a.sampled_rejected_candidate_ids, draw_b.sampled_rejected_candidate_ids)

    def test_zero_size_eligible_population_persists_and_is_reproducible(self) -> None:
        # A frozen rejected-idea population may legitimately be empty --
        # min(sample_size_target, 0) == 0, with no placeholder or fake
        # candidate ever substituted.
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=5, random_seed="seed-zero")

        draw_a = make_audit_draw(bundle, "DRAW-A", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=[])
        self.assertEqual(draw_a.eligible_population_candidate_ids, ())
        self.assertEqual(draw_a.population_size_at_draw, 0)
        self.assertEqual(draw_a.sampled_rejected_candidate_ids, ())
        self.assertEqual(draw_a.eligible_population_hash, canonical_population_hash(()))

        # Storage accepted it (make_audit_draw already calls add()); a
        # second, independent zero-population draw against the same
        # sample reproduces the exact same (empty) result.
        draw_b = make_audit_draw(bundle, "DRAW-B", audit_sample_id="SAMPLE-1", eligible_population_candidate_ids=[])
        self.assertEqual(draw_a.sampled_rejected_candidate_ids, draw_b.sampled_rejected_candidate_ids)

    def test_nonempty_malformed_populations_are_still_rejected_alongside_zero_size_support(self) -> None:
        # Allowing a legitimate empty population must not loosen rejection
        # of a genuinely malformed nonempty one.
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=1)
        with self.assertRaises(ValueError):
            RejectedIdeaAuditDraw(
                audit_draw_id="DRAW-BAD", audit_sample_id="SAMPLE-1",
                eligible_population_candidate_ids=("C-1", "C-1"),
                eligible_population_hash=canonical_population_hash(("C-1", "C-1")),
                population_size_at_draw=2, sampled_rejected_candidate_ids=("C-1",),
                drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )


class RepositoryDefenseInDepthTests(unittest.TestCase):
    """Proves each repository independently re-validates its record's
    invariants at storage time, rather than trusting that
    `__post_init__` already ran successfully at construction. Each test
    constructs a fully VALID object first (so `__post_init__` passes
    cleanly), then tampers a frozen field via `object.__setattr__`
    (bypassing `__post_init__` entirely, since it never runs again), and
    proves storage — not construction — is what catches it."""

    def test_timing_record_ordering_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        record = ResearchTimingRecord(
            research_timing_id="TIMING-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", subject_kind="ResearchSynthesis", subject_id="SUBJECT-1",
            research_opened_at=utc(2025, 1, 1), controlling_evidence_ids=("EVID-1",),
            evidence_availability_earliest=utc(2025, 1, 2), evidence_availability_latest=utc(2025, 1, 2),
            evidence_availability_precision=EvidenceAvailabilityPrecision.EXACT, evidence_available_at=utc(2025, 1, 2),
            analysis_completed_at=utc(2025, 1, 3), usable_at=utc(2025, 1, 4),
            as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
        )
        # Valid at construction; tamper AFTER, so only the repository's
        # own independent re-validation can catch usable_at now
        # preceding analysis_completed_at.
        object.__setattr__(record, "usable_at", utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            bundle["timing_records"].add(record)

    def test_timing_record_envelope_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        record = ResearchTimingRecord(
            research_timing_id="TIMING-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", subject_kind="ResearchSynthesis", subject_id="SUBJECT-1",
            research_opened_at=utc(2025, 1, 1), controlling_evidence_ids=("EVID-1",),
            evidence_availability_earliest=utc(2025, 1, 2), evidence_availability_latest=utc(2025, 1, 2),
            evidence_availability_precision=EvidenceAvailabilityPrecision.EXACT, evidence_available_at=utc(2025, 1, 2),
            analysis_completed_at=utc(2025, 1, 3), usable_at=utc(2025, 1, 4),
            as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
        )
        # Breaks EXACT's own earliest == latest == evidence_available_at
        # requirement, after construction already passed cleanly.
        object.__setattr__(record, "evidence_available_at", utc(2025, 5, 5))
        with self.assertRaises(ValueError):
            bundle["timing_records"].add(record)

    def test_sample_rule_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        sample = RejectedIdeaAuditSample(
            audit_sample_id="SAMPLE-1", run_id="r", methodology_version="methodology_v2.2",
            population_definition="Every candidate with human_decision in {AVOID, NO_ACTION}.",
            population_window_start=utc(2024, 1, 1), population_window_end=utc(2024, 12, 31),
            sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1, sample_size_target=3, random_seed="seed-1",
            preregistered_at=utc(2025, 1, 1),
        )
        # Valid at construction; tamper the frozen sample_size_target to
        # a nonsensical value after the fact.
        object.__setattr__(sample, "sample_size_target", -1)
        with self.assertRaises(ValueError):
            bundle["audit_samples"].add(sample)

    def _valid_draw(self, eligible: tuple[str, ...], sampled: tuple[str, ...]) -> RejectedIdeaAuditDraw:
        return RejectedIdeaAuditDraw(
            audit_draw_id="DRAW-1", audit_sample_id="SAMPLE-1",
            eligible_population_candidate_ids=eligible, eligible_population_hash=canonical_population_hash(eligible),
            population_size_at_draw=len(eligible), sampled_rejected_candidate_ids=sampled,
            drawn_at=utc(2025, 2, 1), as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        )

    def test_draw_population_size_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2, random_seed="seed-fixed")
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        sampled = simple_random_hash_v1(eligible_population_candidate_ids=eligible, random_seed="seed-fixed", sample_size_target=2)
        draw = self._valid_draw(eligible, sampled)
        object.__setattr__(draw, "population_size_at_draw", 999)
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_draw_population_hash_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2, random_seed="seed-fixed")
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        sampled = simple_random_hash_v1(eligible_population_candidate_ids=eligible, random_seed="seed-fixed", sample_size_target=2)
        draw = self._valid_draw(eligible, sampled)
        object.__setattr__(draw, "eligible_population_hash", "not-the-real-hash")
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_draw_population_order_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2, random_seed="seed-fixed")
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        sampled = simple_random_hash_v1(eligible_population_candidate_ids=eligible, random_seed="seed-fixed", sample_size_target=2)
        draw = self._valid_draw(eligible, sampled)
        # Reorders the frozen population out of canonical ascending order
        # after construction already validated it.
        object.__setattr__(draw, "eligible_population_candidate_ids", tuple(reversed(eligible)))
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)

    def test_draw_sampled_result_tampered_after_construction_is_rejected_at_storage(self) -> None:
        bundle = new_research_timing_bundle()
        make_audit_sample(bundle, "SAMPLE-1", sample_size_target=2, random_seed="seed-fixed")
        eligible = ("C-1", "C-2", "C-3", "C-4", "C-5")
        real_sample = simple_random_hash_v1(eligible_population_candidate_ids=eligible, random_seed="seed-fixed", sample_size_target=2)
        draw = self._valid_draw(eligible, real_sample)
        # A hand-picked, still individually-valid (real members, correct
        # count, no duplicates) but WRONG sampled set -- passes every
        # internal (dataclass-level) check, so only repository
        # recomputation against the sample's own random_seed can catch it.
        fake_sample = tuple(c for c in eligible if c not in real_sample)[:2]
        self.assertNotEqual(set(fake_sample), set(real_sample))
        object.__setattr__(draw, "sampled_rejected_candidate_ids", fake_sample)
        with self.assertRaises(ValueError):
            bundle["audit_draws"].add(draw)


class ScopeTests(unittest.TestCase):
    def test_no_scenario_probability_or_validated_asymmetry_or_trade_or_ev_fields_exist(self) -> None:
        import dataclasses

        for cls in (ResearchTimingRecord, ValueOfDelayAssessment, RejectedIdeaAuditSample, RejectedIdeaAuditDraw):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in (
                "scenario_probability", "validated_asymmetry", "buy", "sell", "hold",
                "position_size", "portfolio_weight", "expected_value", "conviction", "value_of_waiting",
            ):
                self.assertNotIn(forbidden, field_names, f"{cls.__name__} must not have a {forbidden!r} field")

    def test_package_does_not_import_other_phase_packages(self) -> None:
        import ast
        import inspect

        import investment_engine.research_timing.rejected_idea_audit as rejected_idea_audit_module
        import investment_engine.research_timing.timing as timing_module
        import investment_engine.research_timing.value_of_delay as value_of_delay_module

        forbidden_prefixes = ("investment_engine.reference_class", "investment_engine.research", "investment_engine.inside_outside_view")
        for module in (timing_module, value_of_delay_module, rejected_idea_audit_module):
            tree = ast.parse(inspect.getsource(module))
            imported_modules = [
                alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
            ] + [
                node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
            ]
            for name in imported_modules:
                self.assertFalse(
                    any(name == prefix or name.startswith(prefix + ".") for prefix in forbidden_prefixes),
                    f"{module.__name__} must not import {name!r}",
                )


if __name__ == "__main__":
    unittest.main()
