"""Evidence-anchor traceability: derived result -> observations -> exact
source evidence -> original source document (docs/data_model.md §1.2).

Plus Phase 1 review point 3 (evidence-chain referential integrity — a
broken chain must be rejected, not silently storable) and point 4 (stable
document-version identity — a chunk must keep resolving to the exact
version it was extracted from, even after later corrections).
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.documents import (
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    RawDocumentContent,
    SourceChunk,
    SourceDocument,
)
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory
from tests.point_in_time.fixtures import make_derived_observation, make_document, make_fact_observation, new_repo_bundle, utc


class EvidenceAnchorTraceabilityTests(unittest.TestCase):
    def test_derived_result_traces_back_to_exact_source_evidence(self) -> None:
        documents, chunks, observations = new_repo_bundle()

        doc = make_document(
            "DOC-1",
            "Item 1. Financial Statements.\n...\nRevenue: $100 million for the quarter.\n...",
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
        )
        documents.add(doc)

        chunk_text = "Revenue: $100 million for the quarter."
        chunk = SourceChunk(
            chunk_id="CHUNK-1",
            document_version_id="DOC-1",
            locator="page 4, paragraph 2",
            raw_text=RawDocumentContent(chunk_text),
            content_hash=RawDocumentContent(chunk_text).content_hash(),
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
        )
        chunks.add(chunk)

        fact = make_fact_observation(
            "OBS-FACT",
            "REVENUE",
            "CO-1",
            100.0,
            effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
            source_id="DOC-1",
            source_chunk_id="CHUNK-1",
            source_content_hash=chunk.content_hash,
        )
        observations.add(fact)

        derived = make_derived_observation(
            "OBS-DERIVED",
            "REVENUE_YOY_GROWTH",
            "CO-1",
            0.15,
            effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
            input_observation_ids=("OBS-FACT",),
        )
        observations.add(derived)

        # Walk the chain: derived -> input observation -> chunk -> document.
        derived_result = observations.research_as_of("REVENUE_YOY_GROWTH", "CO-1", utc(2026, 9, 1))[0]
        self.assertEqual(derived_result.category, MetricValueCategory.DERIVED)
        input_id = derived_result.derivation.input_observation_ids[0]

        input_observation = observations.research_as_of("REVENUE", "CO-1", utc(2026, 9, 1))[0]
        self.assertEqual(input_observation.observation_id, input_id)

        anchored_chunk = chunks.get(input_observation.source_chunk_id)
        self.assertIsNotNone(anchored_chunk)
        self.assertEqual(anchored_chunk.content_hash, input_observation.source_content_hash)

        source_document = documents.get_version(anchored_chunk.document_version_id)
        self.assertIsNotNone(source_document)
        self.assertEqual(source_document.document_version_id, "DOC-1")
        self.assertIn(anchored_chunk.raw_text.text, source_document.raw_content.text)

    def test_document_content_hash_must_match_actual_content(self) -> None:
        with self.assertRaises(ValueError):
            SourceDocument(
                document_version_id="DOC-BAD",
                source_id="DOC-BAD",
                source_type="PRESS_RELEASE",
                document_location="synthetic://x",
                raw_content=RawDocumentContent("some text"),
                content_hash="not-the-real-hash",
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )

    def test_fact_observation_requires_source_id(self) -> None:
        with self.assertRaises(ValueError):
            make_fact_observation(
                "OBS-NOSRC",
                "REVENUE",
                "CO-1",
                1.0,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
                source_id=None,  # type: ignore[arg-type]
            )

    def test_derived_observation_requires_derivation_info_not_a_source(self) -> None:
        with self.assertRaises(ValueError):
            MetricObservation(
                observation_id="OBS-BAD-DERIVED",
                metric_id="REVENUE_YOY_GROWTH",
                company_id="CO-1",
                category=MetricValueCategory.DERIVED,
                reported_value=0.1,
                effective_at=utc(2026, 1, 1),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
                derivation=None,  # missing — must fail
            )


class ReferentialIntegrityTests(unittest.TestCase):
    """Phase 1 review point 3: broken evidence chains must be rejected at
    storage time, not silently stored."""

    def test_chunk_referencing_nonexistent_document_version_is_rejected(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        with self.assertRaises(ProvenanceError):
            chunks.add(
                SourceChunk(
                    chunk_id="CHUNK-ORPHAN",
                    document_version_id="DOC-DOES-NOT-EXIST",
                    locator="p1",
                    raw_text=RawDocumentContent("text"),
                    content_hash=RawDocumentContent("text").content_hash(),
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                )
            )

    def test_observation_referencing_nonexistent_document_version_is_rejected(self) -> None:
        _, _, observations = new_repo_bundle()
        with self.assertRaises(ProvenanceError):
            observations.add(
                make_fact_observation(
                    "OBS-ORPHAN",
                    "REVENUE",
                    "CO-1",
                    1.0,
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    source_id="DOC-DOES-NOT-EXIST",
                )
            )

    def test_observation_referencing_nonexistent_chunk_is_rejected(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $1 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        with self.assertRaises(ProvenanceError):
            observations.add(
                make_fact_observation(
                    "OBS-1",
                    "REVENUE",
                    "CO-1",
                    1.0,
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    source_id="DOC-1",
                    source_chunk_id="CHUNK-DOES-NOT-EXIST",
                )
            )

    def test_observation_content_hash_disagreeing_with_chunk_is_rejected(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $1 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        chunks.add(
            SourceChunk(
                chunk_id="CHUNK-1",
                document_version_id="DOC-1",
                locator="p1",
                raw_text=RawDocumentContent("revenue: $1 million"),
                content_hash=RawDocumentContent("revenue: $1 million").content_hash(),
                publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1),
                recorded_at=utc(2026, 1, 1),
            )
        )
        with self.assertRaises(ProvenanceError):
            observations.add(
                make_fact_observation(
                    "OBS-1",
                    "REVENUE",
                    "CO-1",
                    1.0,
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    source_id="DOC-1",
                    source_chunk_id="CHUNK-1",
                    source_content_hash="deliberately-wrong-hash",
                )
            )

    def test_chunk_belonging_to_a_different_document_version_is_rejected(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-A", "revenue: $1 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-B", "revenue: $2 million", source_id="DOC-B-SERIES",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        chunk_on_b = SourceChunk(
            chunk_id="CHUNK-ON-B",
            document_version_id="DOC-B",
            locator="p1",
            raw_text=RawDocumentContent("revenue: $2 million"),
            content_hash=RawDocumentContent("revenue: $2 million").content_hash(),
            publicly_available_at=utc(2026, 1, 1),
            ingested_at=utc(2026, 1, 1),
            recorded_at=utc(2026, 1, 1),
        )
        chunks.add(chunk_on_b)

        with self.assertRaises(ProvenanceError):
            observations.add(
                make_fact_observation(
                    "OBS-MISMATCHED",
                    "REVENUE",
                    "CO-1",
                    1.0,
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    source_id="DOC-A",  # observation claims DOC-A ...
                    source_chunk_id="CHUNK-ON-B",  # ... but the chunk actually belongs to DOC-B
                    source_content_hash=chunk_on_b.content_hash,
                )
            )

    def test_derived_observation_referencing_nonexistent_input_is_rejected(self) -> None:
        _, _, observations = new_repo_bundle()
        with self.assertRaises(ProvenanceError):
            observations.add(
                make_derived_observation(
                    "OBS-DERIVED-ORPHAN",
                    "REVENUE_YOY_GROWTH",
                    "CO-1",
                    0.1,
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                    input_observation_ids=("OBS-DOES-NOT-EXIST",),
                )
            )


class DocumentVersionLineageTests(unittest.TestCase):
    """Phase 1 review point 4: a later correction must not change which
    document an old evidence anchor resolves to."""

    def test_old_chunk_still_resolves_unambiguously_to_its_original_version(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)

        # 1. Store document version 1.
        documents.add(
            make_document(
                "DOC-V1",
                "Original text: revenue: $100 million.",
                source_id="10-Q-ACME-Q2-2026",
                publicly_available_at=utc(2026, 8, 1),
                ingested_at=utc(2026, 8, 1),
                recorded_at=utc(2026, 8, 1),
            )
        )

        # 2. Store a chunk anchored to version 1.
        chunk_text = "revenue: $100 million"
        chunks.add(
            SourceChunk(
                chunk_id="CHUNK-V1",
                document_version_id="DOC-V1",
                locator="page 1",
                raw_text=RawDocumentContent(chunk_text),
                content_hash=RawDocumentContent(chunk_text).content_hash(),
                publicly_available_at=utc(2026, 8, 1),
                ingested_at=utc(2026, 8, 1),
                recorded_at=utc(2026, 8, 1),
            )
        )

        # 3. Store corrected document version 2 under the SAME logical source.
        documents.add(
            make_document(
                "DOC-V2",
                "Corrected text: revenue: $95 million.",
                source_id="10-Q-ACME-Q2-2026",  # same logical series as DOC-V1
                publicly_available_at=utc(2027, 2, 1),
                ingested_at=utc(2027, 2, 1),
                recorded_at=utc(2027, 2, 1),
            )
        )

        # 4. Resolve the old chunk.
        resolved_chunk = chunks.get("CHUNK-V1")
        resolved_document = documents.get_version(resolved_chunk.document_version_id)

        # 5. It must still point unambiguously to version 1 — not to
        # whatever is now "current" for the logical source.
        self.assertEqual(resolved_document.document_version_id, "DOC-V1")
        self.assertEqual(resolved_document.raw_content.text, "Original text: revenue: $100 million.")

        # The logical source's CURRENT version, resolved separately via an
        # explicit as-of query, is indeed the correction — the two
        # resolution paths (exact version vs. logical-current-as-of) are
        # deliberately different operations that must not be conflated.
        current = documents.research_as_of(utc(2027, 6, 1))
        current_for_series = [d for d in current if d.source_id == "10-Q-ACME-Q2-2026"]
        self.assertEqual(len(current_for_series), 1)
        self.assertEqual(current_for_series[0].document_version_id, "DOC-V2")


if __name__ == "__main__":
    unittest.main()
