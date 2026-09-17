"""Test H — provider replaceability: swapping a synthetic storage
implementation behind the same interface must not require modifying
investment-methodology (here: temporal query) code.

The same test body runs, unmodified, against two structurally different
SourceDocumentRepository implementations: an in-memory dict-backed one and
a local-JSONL-file-backed one. Also regression-covers Phase 1 review point
6: both backends must resolve "current version" identically, including
under out-of-order insertion, since they now share one algorithm
(resolve_current_per_key) rather than each hand-rolling supersession logic.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from investment_engine.point_in_time.documents import (
    InMemorySourceDocumentRepository,
    SourceDocumentRepository,
)
from investment_engine.point_in_time.storage_jsonl import JsonlSourceDocumentRepository
from tests.point_in_time.fixtures import make_document, utc


def _exercise_repository(repo: SourceDocumentRepository, case: unittest.TestCase) -> None:
    """Storage-agnostic behavior any SourceDocumentRepository must satisfy —
    written once against the interface, reused against every implementation."""
    original = make_document(
        "DOC-1",
        "Original filing text: revenue: $100 million.",
        publicly_available_at=utc(2026, 8, 1),
        ingested_at=utc(2026, 8, 1),
        recorded_at=utc(2026, 8, 1),
    )
    repo.add(original)

    other_document = make_document(
        "DOC-2",
        "Restated filing text: revenue: $95 million.",
        publicly_available_at=utc(2027, 2, 1),
        ingested_at=utc(2027, 2, 1),
        recorded_at=utc(2027, 2, 1),
    )
    # a genuinely distinct logical document, not a version of DOC-1:
    repo.add(other_document)

    case.assertEqual(repo.get_version("DOC-1").document_version_id, "DOC-1")  # type: ignore[union-attr]
    case.assertEqual(len(repo.research_as_of(utc(2026, 9, 1))), 1)
    case.assertEqual(len(repo.research_as_of(utc(2027, 3, 1))), 2)
    case.assertEqual(len(repo.research_as_of(utc(2026, 1, 1))), 0)

    # a genuine same-series restatement:
    corrected = make_document(
        "DOC-1-v2",
        "Corrected filing text: revenue: $99 million.",
        source_id="DOC-1",  # same logical series as the original
        publicly_available_at=utc(2027, 5, 1),
        ingested_at=utc(2027, 5, 1),
        recorded_at=utc(2027, 5, 1),
    )
    repo.add(corrected)

    current_for_series = [d for d in repo.research_as_of(utc(2027, 6, 1)) if d.source_id == "DOC-1"]
    case.assertEqual(current_for_series[0].raw_content.text, "Corrected filing text: revenue: $99 million.")

    old_view = [d for d in repo.research_as_of(utc(2026, 9, 1)) if d.source_id == "DOC-1"]
    case.assertEqual(old_view[0].raw_content.text, "Original filing text: revenue: $100 million.")

    # the OLD version's exact identity is still resolvable, unaffected by
    # the correction (Phase 1 review point 4):
    case.assertEqual(repo.get_version("DOC-1").document_version_id, "DOC-1")  # type: ignore[union-attr]
    case.assertEqual(
        repo.get_version("DOC-1").raw_content.text, "Original filing text: revenue: $100 million."  # type: ignore[union-attr]
    )


def _exercise_out_of_order_insertion(repo: SourceDocumentRepository, case: unittest.TestCase) -> None:
    """Phase 1 review point 1, run against both backends: inserting the
    restatement before backfilling the original must not corrupt either
    as-of view."""
    restated = make_document(
        "DOC-RESTATED",
        "revenue: $95 million",
        source_id="SERIES-X",
        publicly_available_at=utc(2025, 2, 1),
        ingested_at=utc(2026, 1, 1),
        recorded_at=utc(2026, 1, 1),
    )
    repo.add(restated)  # inserted FIRST

    original = make_document(
        "DOC-ORIGINAL",
        "revenue: $100 million",
        source_id="SERIES-X",
        publicly_available_at=utc(2024, 8, 1),
        ingested_at=utc(2026, 6, 1),
        recorded_at=utc(2026, 6, 1),
    )
    repo.add(original)  # backfilled AFTERWARD, even though it is historically older

    during_2024 = [d for d in repo.research_as_of(utc(2024, 10, 1)) if d.source_id == "SERIES-X"]
    after_2025 = [d for d in repo.research_as_of(utc(2025, 3, 1)) if d.source_id == "SERIES-X"]

    case.assertEqual(len(during_2024), 1)
    case.assertEqual(during_2024[0].document_version_id, "DOC-ORIGINAL")
    case.assertEqual(len(after_2025), 1)
    case.assertEqual(after_2025[0].document_version_id, "DOC-RESTATED")


class RepositoryReplaceabilityTests(unittest.TestCase):
    def test_in_memory_implementation_satisfies_the_shared_behavior(self) -> None:
        _exercise_repository(InMemorySourceDocumentRepository(), self)

    def test_jsonl_file_backed_implementation_satisfies_the_same_shared_behavior(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "documents.jsonl"
            _exercise_repository(JsonlSourceDocumentRepository(path), self)

    def test_both_implementations_are_interchangeable_through_the_interface_type(self) -> None:
        def build_and_check(repo: SourceDocumentRepository) -> int:
            repo.add(
                make_document(
                    "DOC-X",
                    "text",
                    publicly_available_at=utc(2026, 1, 1),
                    ingested_at=utc(2026, 1, 1),
                    recorded_at=utc(2026, 1, 1),
                )
            )
            return len(repo.research_as_of(utc(2026, 2, 1)))

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "documents2.jsonl"
            count_in_memory = build_and_check(InMemorySourceDocumentRepository())
            count_jsonl = build_and_check(JsonlSourceDocumentRepository(path))

        self.assertEqual(count_in_memory, count_jsonl)

    def test_out_of_order_insertion_behaves_identically_on_both_backends(self) -> None:
        _exercise_out_of_order_insertion(InMemorySourceDocumentRepository(), self)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "documents3.jsonl"
            _exercise_out_of_order_insertion(JsonlSourceDocumentRepository(path), self)


if __name__ == "__main__":
    unittest.main()
