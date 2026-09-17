"""Phase 1 review round 2, point 1: temporal consistency across the
evidence chain (document -> chunk -> factual observation -> derived
observation).

Reproduces the exact reported bug — a January-dated fact citing a document
first public in March must not be constructible at all, and therefore can
never appear in a February research query — plus the corresponding checks
at each link in the chain, and confirms legitimate historical backfills
(the whole chain shifted together) remain valid.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.documents import (
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    RawDocumentContent,
    SourceChunk,
)
from investment_engine.point_in_time.errors import TemporalIntegrityError
from tests.point_in_time.fixtures import make_document, make_derived_observation, make_fact_observation, new_repo_bundle, utc


class ReportedBugReproductionTests(unittest.TestCase):
    def test_january_fact_citing_a_march_document_is_rejected_not_silently_stored(self) -> None:
        """Regression: facts and derived results cannot become historically
        visible before their supporting evidence."""
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-MARCH",
                "revenue: $100 million",
                publicly_available_at=utc(2026, 3, 1),
                ingested_at=utc(2026, 3, 1),
                recorded_at=utc(2026, 3, 1),
            )
        )

        with self.assertRaises(TemporalIntegrityError):
            observations.add(
                make_fact_observation(
                    "OBS-JANUARY",
                    "REVENUE",
                    "CO-1",
                    100.0,
                    effective_at=utc(2025, 12, 31),
                    publicly_available_at=utc(2026, 1, 1),  # BEFORE its own document's March availability
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    source_id="DOC-MARCH",
                )
            )

        # It was never stored, so it categorically cannot appear in a
        # February (or any) research query.
        self.assertEqual(observations.research_as_of("REVENUE", "CO-1", utc(2026, 2, 15)), ())
        self.assertEqual(observations.research_as_of("REVENUE", "CO-1", utc(2026, 4, 1)), ())

    def test_a_correctly_dated_fact_for_the_same_document_is_accepted(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-MARCH",
                "revenue: $100 million",
                publicly_available_at=utc(2026, 3, 1),
                ingested_at=utc(2026, 3, 1),
                recorded_at=utc(2026, 3, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-MARCH",
                "REVENUE",
                "CO-1",
                100.0,
                effective_at=utc(2025, 12, 31),
                publicly_available_at=utc(2026, 3, 1),  # same day as the document, not before it
                ingested_at=utc(2026, 3, 1),
                recorded_at=utc(2026, 3, 1),
                source_id="DOC-MARCH",
            )
        )
        self.assertEqual(len(observations.research_as_of("REVENUE", "CO-1", utc(2026, 4, 1))), 1)
        self.assertEqual(observations.research_as_of("REVENUE", "CO-1", utc(2026, 2, 15)), ())


class ChunkTemporalConsistencyTests(unittest.TestCase):
    def test_chunk_predating_its_document_is_rejected(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        documents.add(
            make_document(
                "DOC-1", "revenue: $1 million",
                publicly_available_at=utc(2026, 3, 1), ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1),
            )
        )
        with self.assertRaises(TemporalIntegrityError):
            chunks.add(
                SourceChunk(
                    chunk_id="CHUNK-EARLY",
                    document_version_id="DOC-1",
                    locator="p1",
                    raw_text=RawDocumentContent("revenue: $1 million"),
                    content_hash=RawDocumentContent("revenue: $1 million").content_hash(),
                    publicly_available_at=utc(2026, 1, 1),  # before the document it's anchored to
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                )
            )

    def test_chunk_recorded_before_its_document_was_recorded_is_rejected(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        documents.add(
            make_document(
                "DOC-1", "revenue: $1 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1),
            )
        )
        with self.assertRaises(TemporalIntegrityError):
            chunks.add(
                SourceChunk(
                    chunk_id="CHUNK-EARLY-RECORDED",
                    document_version_id="DOC-1",
                    locator="p1",
                    raw_text=RawDocumentContent("revenue: $1 million"),
                    content_hash=RawDocumentContent("revenue: $1 million").content_hash(),
                    publicly_available_at=utc(2026, 1, 1),  # OK: same as document
                    ingested_at=utc(2026, 2, 1),
                    recorded_at=utc(2026, 2, 1),  # but BEFORE the document's own recorded_at (March)
                )
            )


class DerivedObservationTemporalConsistencyTests(unittest.TestCase):
    def test_derived_result_cannot_predate_its_input(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $100 million",
                publicly_available_at=utc(2026, 3, 1), ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-FACT",
                "REVENUE",
                "CO-1",
                100.0,
                effective_at=utc(2025, 12, 31),
                publicly_available_at=utc(2026, 3, 1),
                ingested_at=utc(2026, 3, 1),
                recorded_at=utc(2026, 3, 1),
                source_id="DOC-1",
            )
        )
        with self.assertRaises(TemporalIntegrityError):
            observations.add(
                make_derived_observation(
                    "OBS-DERIVED-EARLY",
                    "REVENUE_GROWTH",
                    "CO-1",
                    0.1,
                    effective_at=utc(2025, 12, 31),
                    publicly_available_at=utc(2026, 1, 1),  # before its OWN input's availability
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    input_observation_ids=("OBS-FACT",),
                )
            )


class LegitimateBackfillChainTests(unittest.TestCase):
    def test_a_full_chain_backfilled_consistently_together_remains_valid(self) -> None:
        """Regression: valid backfills remain available to historical
        research without appearing prematurely in operational replay."""
        documents, chunks, observations = new_repo_bundle()
        true_date = utc(2022, 8, 1)
        backfill_date = utc(2026, 6, 1)

        documents.add(
            make_document(
                "DOC-BACKFILLED", "revenue: $50 million",
                publicly_available_at=true_date, ingested_at=backfill_date, recorded_at=backfill_date,
            )
        )
        chunk_text = "revenue: $50 million"
        chunks.add(
            SourceChunk(
                chunk_id="CHUNK-BACKFILLED",
                document_version_id="DOC-BACKFILLED",
                locator="p1",
                raw_text=RawDocumentContent(chunk_text),
                content_hash=RawDocumentContent(chunk_text).content_hash(),
                publicly_available_at=true_date,
                ingested_at=backfill_date,
                recorded_at=backfill_date,
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-BACKFILLED",
                "REVENUE",
                "CO-1",
                50.0,
                effective_at=utc(2022, 6, 30),
                publicly_available_at=true_date,
                ingested_at=backfill_date,
                recorded_at=backfill_date,
                source_id="DOC-BACKFILLED",
                source_chunk_id="CHUNK-BACKFILLED",
                source_content_hash=chunks.get("CHUNK-BACKFILLED").content_hash,
            )
        )

        # Available to historical research shortly after the TRUE date:
        self.assertEqual(len(observations.research_as_of("REVENUE", "CO-1", utc(2022, 9, 1))), 1)
        # But NOT prematurely visible to operational replay before the
        # actual backfill happened:
        self.assertEqual(len(observations.operational_replay_as_of("REVENUE", "CO-1", utc(2022, 9, 1))), 0)
        self.assertEqual(len(observations.operational_replay_as_of("REVENUE", "CO-1", utc(2026, 7, 1))), 1)


if __name__ == "__main__":
    unittest.main()
