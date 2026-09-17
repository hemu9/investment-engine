"""Tests A-D from the Phase 1 spec — the central leakage guarantees — plus
the Phase 1 review's point 1: correctness under arbitrary insertion order.

A: future information cannot leak backward into RESEARCH_AS_OF(T)
B: a later restatement does not replace what an investor would have seen
   before the correction
C: public availability vs. system ingestion diverge correctly under lag
D: a historical backfill preserves the true historical public-availability
   date rather than treating the backfill date as first-knowability
"""

from __future__ import annotations

import unittest

from tests.point_in_time.fixtures import make_document, make_fact_observation, new_repo_bundle, utc


def _add_document_and_fact(
    documents,
    observations,
    *,
    doc_version_id: str,
    text: str,
    observation_id: str,
    metric_id: str,
    company_id: str,
    value,
    effective_at,
    publicly_available_at,
    ingested_at,
    recorded_at,
    source_id_logical: str | None = None,
    claim_id: str | None = None,
) -> None:
    documents.add(
        make_document(
            doc_version_id,
            text,
            source_id=source_id_logical,
            publicly_available_at=publicly_available_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
        )
    )
    observations.add(
        make_fact_observation(
            observation_id,
            metric_id,
            company_id,
            value,
            effective_at=effective_at,
            publicly_available_at=publicly_available_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
            source_id=doc_version_id,
            claim_id=claim_id,
        )
    )


class TestA_FutureInformationCannotLeakBackward(unittest.TestCase):
    def test_information_published_after_t_is_invisible_to_research_as_of_t(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-1",
            text="revenue: $100 million",
            observation_id="OBS-1",
            metric_id="REVENUE",
            company_id="CO-1",
            value=100.0,
            effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
        )

        self.assertEqual(observations.research_as_of("REVENUE", "CO-1", utc(2026, 7, 31)), ())
        self.assertEqual(len(observations.research_as_of("REVENUE", "CO-1", utc(2026, 8, 1))), 1)


class TestB_RestatementPreservation(unittest.TestCase):
    def test_a_later_correction_does_not_replace_what_was_seen_before_it(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        # A shared claim_id is what asserts "this is a correction of that
        # same claim" (Phase 1 review round 2, point 3) — without it, two
        # observations about the same period are independent claims, not a
        # restatement lineage.
        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-ORIG",
            text="revenue: $100 million",
            observation_id="OBS-ORIG",
            metric_id="REVENUE",
            company_id="CO-1",
            value=100.0,
            effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
            claim_id="CLAIM-REVENUE-Q2-2026",
        )
        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-RESTATED",
            text="revenue: $95 million",
            observation_id="OBS-RESTATED",
            metric_id="REVENUE",
            company_id="CO-1",
            value=95.0,
            effective_at=utc(2026, 6, 30),  # same period — this IS a restatement
            publicly_available_at=utc(2027, 2, 1),
            ingested_at=utc(2027, 2, 1),
            recorded_at=utc(2027, 2, 1),
            claim_id="CLAIM-REVENUE-Q2-2026",
        )

        before_restatement = observations.research_as_of("REVENUE", "CO-1", utc(2026, 12, 1))
        after_restatement = observations.research_as_of("REVENUE", "CO-1", utc(2027, 3, 1))

        self.assertEqual(len(before_restatement), 1)
        self.assertEqual(before_restatement[0].reported_value, 100.0)
        self.assertEqual(len(after_restatement), 1)
        self.assertEqual(after_restatement[0].reported_value, 95.0)


class TestC_PublicAvailabilityVsSystemIngestion(unittest.TestCase):
    def test_research_sees_it_on_day_2_operational_replay_does_not(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        day1, day2, day3 = utc(2026, 1, 1), utc(2026, 1, 2), utc(2026, 1, 3)
        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-1",
            text="revenue: $100 million",
            observation_id="OBS-1",
            metric_id="REVENUE",
            company_id="CO-1",
            value=100.0,
            effective_at=day1,
            publicly_available_at=day1,  # public Day 1
            ingested_at=day3,  # engine only ingests on Day 3
            recorded_at=day3,
        )

        research_day2 = observations.research_as_of("REVENUE", "CO-1", day2)
        operational_day2 = observations.operational_replay_as_of("REVENUE", "CO-1", day2)

        self.assertEqual(len(research_day2), 1, "an investor could have known this by Day 2")
        self.assertEqual(len(operational_day2), 0, "the engine had not ingested this by Day 2")

        operational_day3 = observations.operational_replay_as_of("REVENUE", "CO-1", day3)
        self.assertEqual(len(operational_day3), 1)


class TestD_HistoricalBackfill(unittest.TestCase):
    def test_backfilling_in_2026_preserves_true_2022_public_availability(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        true_public_date = utc(2022, 8, 1)
        backfill_date = utc(2026, 6, 1)

        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-BACKFILLED",
            text="revenue: $50 million",
            observation_id="OBS-BACKFILL",
            metric_id="REVENUE",
            company_id="CO-1",
            value=50.0,
            effective_at=utc(2022, 6, 30),
            publicly_available_at=true_public_date,  # the TRUE historical date
            ingested_at=backfill_date,  # backfilled much later
            recorded_at=backfill_date,
        )

        research_2022_09 = observations.research_as_of("REVENUE", "CO-1", utc(2022, 9, 1))
        self.assertEqual(len(research_2022_09), 1)
        self.assertEqual(research_2022_09[0].reported_value, 50.0)

        operational_2022_09 = observations.operational_replay_as_of("REVENUE", "CO-1", utc(2022, 9, 1))
        self.assertEqual(len(operational_2022_09), 0)

        operational_2026_07 = observations.operational_replay_as_of("REVENUE", "CO-1", utc(2026, 7, 1))
        self.assertEqual(len(operational_2026_07), 1)


class TestOutOfOrderInsertion(unittest.TestCase):
    """Phase 1 review point 1: a real ingestion process may encounter a
    later restatement before backfilling the original historical version.
    Adding the older version afterward must not make it become current."""

    def test_required_case_restated_ingested_first_original_backfilled_after(self) -> None:
        documents, chunks, observations = new_repo_bundle()

        # The restated value is ingested FIRST, in 2026 — even though it
        # describes a correction whose own public-availability date
        # (2025-02-01) is later than the original's.
        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-RESTATED",
            text="revenue: $95 million",
            observation_id="OBS-RESTATED",
            metric_id="REVENUE",
            company_id="CO-1",
            value=95.0,
            effective_at=utc(2024, 6, 30),
            publicly_available_at=utc(2025, 2, 1),
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
            claim_id="CLAIM-REVENUE-Q2-2024",
        )

        # The ORIGINAL value — publicly available 2024-08-01 — is
        # backfilled AFTERWARD, still in 2026, but slightly later than the
        # restated value's own ingestion.
        _add_document_and_fact(
            documents,
            observations,
            doc_version_id="DOC-ORIGINAL",
            text="revenue: $100 million",
            observation_id="OBS-ORIGINAL",
            metric_id="REVENUE",
            company_id="CO-1",
            value=100.0,
            effective_at=utc(2024, 6, 30),  # same period as the restatement
            publicly_available_at=utc(2024, 8, 1),
            ingested_at=utc(2026, 6, 1),
            recorded_at=utc(2026, 6, 1),
            claim_id="CLAIM-REVENUE-Q2-2024",
        )

        # Required research behavior, regardless of insertion order:
        during_late_2024 = observations.research_as_of("REVENUE", "CO-1", utc(2024, 10, 1))
        after_restatement_date = observations.research_as_of("REVENUE", "CO-1", utc(2025, 3, 1))

        self.assertEqual(len(during_late_2024), 1)
        self.assertEqual(during_late_2024[0].reported_value, 100.0, "must be the ORIGINAL value")

        self.assertEqual(len(after_restatement_date), 1)
        self.assertEqual(after_restatement_date[0].reported_value, 95.0, "must be the RESTATED value")

        # Operational replay reflects what the engine actually possessed at
        # each moment, independent of which fact describes the "older"
        # history: the restated fact was recorded 2026-01-01, so it is
        # visible from then on; the original fact was only recorded
        # 2026-06-01. Neither insertion order nor historical age should
        # cause the later-arriving-but-historically-older fact to
        # incorrectly replace the already-known restated fact.
        operational_mid_2026 = observations.operational_replay_as_of("REVENUE", "CO-1", utc(2026, 3, 1))
        operational_late_2026 = observations.operational_replay_as_of("REVENUE", "CO-1", utc(2026, 12, 1))

        self.assertEqual(len(operational_mid_2026), 1)
        self.assertEqual(
            operational_mid_2026[0].reported_value,
            95.0,
            "as of 2026-03-01 the engine had only recorded the restated fact (2026-01-01); the "
            "original (recorded 2026-06-01) must not yet be visible, and must not have replaced it",
        )
        self.assertEqual(len(operational_late_2026), 1)
        self.assertEqual(
            operational_late_2026[0].reported_value,
            100.0,
            "once both are recorded, the operationally-current version is whichever has the latest "
            "recorded_at — the original's later recording correctly becomes current operationally, "
            "even though it is the historically OLDER fact",
        )

    def test_reversed_insertion_order_produces_identical_results_to_forward_order(self) -> None:
        """The mechanism must be provably insertion-order-independent, not
        merely correct for one specific ordering."""

        def build(insert_restated_first: bool):
            documents, chunks, observations = new_repo_bundle()
            add_original = lambda: _add_document_and_fact(
                documents,
                observations,
                doc_version_id="DOC-ORIGINAL",
                text="revenue: $100 million",
                observation_id="OBS-ORIGINAL",
                metric_id="REVENUE",
                company_id="CO-1",
                value=100.0,
                effective_at=utc(2024, 6, 30),
                publicly_available_at=utc(2024, 8, 1),
                ingested_at=utc(2024, 8, 1),
                recorded_at=utc(2024, 8, 1),
                claim_id="CLAIM-REVENUE-Q2-2024",
            )
            add_restated = lambda: _add_document_and_fact(
                documents,
                observations,
                doc_version_id="DOC-RESTATED",
                text="revenue: $95 million",
                observation_id="OBS-RESTATED",
                metric_id="REVENUE",
                company_id="CO-1",
                value=95.0,
                effective_at=utc(2024, 6, 30),
                publicly_available_at=utc(2025, 2, 1),
                ingested_at=utc(2025, 2, 1),
                recorded_at=utc(2025, 2, 1),
                claim_id="CLAIM-REVENUE-Q2-2024",
            )
            if insert_restated_first:
                add_restated()
                add_original()
            else:
                add_original()
                add_restated()
            return observations

        forward = build(insert_restated_first=False)
        reversed_order = build(insert_restated_first=True)

        for as_of in (utc(2024, 10, 1), utc(2025, 3, 1), utc(2026, 1, 1)):
            forward_result = [o.reported_value for o in forward.research_as_of("REVENUE", "CO-1", as_of)]
            reversed_result = [
                o.reported_value for o in reversed_order.research_as_of("REVENUE", "CO-1", as_of)
            ]
            self.assertEqual(forward_result, reversed_result, f"diverged at as_of={as_of}")


if __name__ == "__main__":
    unittest.main()
