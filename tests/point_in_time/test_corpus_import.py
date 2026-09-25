"""Tests for the manifest-driven real-document corpus importer, per
docs/OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md. Uses real temporary
files on disk (matching test_repository_replaceability.py's own
tempfile convention) -- no network access anywhere in these tests or
in the module under test.
"""

from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from investment_engine.point_in_time.corpus_import import chunk_text, import_corpus, load_manifest
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.storage_jsonl import JsonlSourceChunkRepository, JsonlSourceDocumentRepository


def _utc(year, month, day, hour=0, minute=0, second=0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def _write_corpus(tmp_dir: Path, *, document_entries: list[dict], document_texts: dict[str, str]) -> Path:
    documents_dir = tmp_dir / "documents"
    documents_dir.mkdir(exist_ok=True)
    for path_name, text in document_texts.items():
        (documents_dir / path_name).write_text(text)
    manifest = {"corpus_id": "test-corpus-1", "documents": document_entries}
    manifest_path = tmp_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    return manifest_path


def _minimal_entry(document_version_id="DOC-1", document_path="doc1.txt", **overrides) -> dict:
    defaults = dict(
        document_version_id=document_version_id,
        source_type="EARNINGS_RELEASE",
        source_locator="https://example.com/filing-1",
        publicly_available_at="2026-01-01T00:00:00+00:00",
        retrieved_at="2026-01-05T00:00:00+00:00",
        document_path=document_path,
    )
    defaults.update(overrides)
    return defaults


class LoadManifestTests(unittest.TestCase):
    def test_valid_real_shaped_manifest_entry_is_parsed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest_path = _write_corpus(
                tmp_path, document_entries=[_minimal_entry()], document_texts={"doc1.txt": "Some earnings text."},
            )
            manifest = load_manifest(manifest_path)
            self.assertEqual(manifest.corpus_id, "test-corpus-1")
            self.assertEqual(len(manifest.documents), 1)
            self.assertEqual(manifest.documents[0].document_version_id, "DOC-1")
            self.assertEqual(manifest.documents[0].publicly_available_at, _utc(2026, 1, 1))

    def test_missing_publicly_available_at_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            entry = _minimal_entry()
            del entry["publicly_available_at"]
            manifest_path = _write_corpus(tmp_path, document_entries=[entry], document_texts={"doc1.txt": "text"})
            with self.assertRaises(ValueError):
                load_manifest(manifest_path)

    def test_missing_retrieved_at_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            entry = _minimal_entry()
            del entry["retrieved_at"]
            manifest_path = _write_corpus(tmp_path, document_entries=[entry], document_texts={"doc1.txt": "text"})
            with self.assertRaises(ValueError):
                load_manifest(manifest_path)

    def test_naive_timestamp_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            entry = _minimal_entry(publicly_available_at="2026-01-01T00:00:00")  # no tz offset
            manifest_path = _write_corpus(tmp_path, document_entries=[entry], document_texts={"doc1.txt": "text"})
            with self.assertRaises(ValueError):
                load_manifest(manifest_path)


class ChunkTextTests(unittest.TestCase):
    def test_deterministic_chunking_is_stable_across_calls(self) -> None:
        text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
        first = chunk_text(text, chunk_size_chars=20)
        second = chunk_text(text, chunk_size_chars=20)
        self.assertEqual(first, second)

    def test_chunking_respects_the_character_budget(self) -> None:
        text = "A" * 50 + "\n\n" + "B" * 50 + "\n\n" + "C" * 50
        chunks = chunk_text(text, chunk_size_chars=60)
        self.assertEqual(len(chunks), 3)  # each paragraph alone already near the budget

    def test_empty_text_produces_no_chunks(self) -> None:
        self.assertEqual(chunk_text("   \n\n   "), ())


def _for_backends(test_fn):
    """Runs `test_fn(documents_repo, chunks_repo, tmp_path)` against both
    the in-memory and the Jsonl backend, matching
    test_repository_replaceability.py's own "one test body, two backends"
    convention."""

    def in_memory() -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        with tempfile.TemporaryDirectory() as tmp:
            test_fn(documents, chunks, Path(tmp))

    def jsonl() -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            documents = JsonlSourceDocumentRepository(tmp_path / "documents.jsonl")
            chunks = JsonlSourceChunkRepository(tmp_path / "chunks.jsonl", documents=documents)
            test_fn(documents, chunks, tmp_path)

    return in_memory, jsonl


class ImportCorpusTests(unittest.TestCase):
    def test_valid_import_persists_document_and_chunks(self) -> None:
        for backend in _for_backends(self._valid_import_persists):
            with self.subTest(backend=backend.__name__):
                backend()

    def _valid_import_persists(self, documents, chunks, tmp_path) -> None:
        manifest_path = _write_corpus(
            tmp_path, document_entries=[_minimal_entry()],
            document_texts={"doc1.txt": "First paragraph.\n\nSecond paragraph."},
        )
        result = import_corpus(
            manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks,
            recorded_at=_utc(2026, 1, 6), chunk_size_chars=10,  # small budget -- forces two chunks
        )
        self.assertEqual(result.imported_document_version_ids, ("DOC-1",))
        self.assertIsNotNone(documents.get_version("DOC-1"))
        self.assertEqual(len(chunks.for_document_version("DOC-1")), 2)

    def test_replaying_the_identical_manifest_is_a_no_op(self) -> None:
        for backend in _for_backends(self._replay_is_no_op):
            with self.subTest(backend=backend.__name__):
                backend()

    def _replay_is_no_op(self, documents, chunks, tmp_path) -> None:
        manifest_path = _write_corpus(
            tmp_path, document_entries=[_minimal_entry()], document_texts={"doc1.txt": "Some text."},
        )
        import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
        second = import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 7))
        self.assertEqual(second.imported_document_version_ids, ())
        self.assertEqual(second.already_present_document_version_ids, ("DOC-1",))
        self.assertEqual(len(chunks.for_document_version("DOC-1")), 1)  # not duplicated

    def test_same_document_version_id_with_different_content_is_rejected(self) -> None:
        for backend in _for_backends(self._content_drift_rejected):
            with self.subTest(backend=backend.__name__):
                backend()

    def _content_drift_rejected(self, documents, chunks, tmp_path) -> None:
        manifest_path = _write_corpus(
            tmp_path, document_entries=[_minimal_entry()], document_texts={"doc1.txt": "Original text."},
        )
        import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
        (tmp_path / "documents" / "doc1.txt").write_text("Different text now.")
        with self.assertRaises(ValueError):
            import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 7))

    def test_different_document_version_is_preserved_distinctly(self) -> None:
        for backend in _for_backends(self._distinct_versions_preserved):
            with self.subTest(backend=backend.__name__):
                backend()

    def _distinct_versions_preserved(self, documents, chunks, tmp_path) -> None:
        entries = [
            _minimal_entry("DOC-1", "doc1.txt"),
            _minimal_entry("DOC-1-CORRECTED", "doc1-corrected.txt", source_id="DOC-1"),
        ]
        manifest_path = _write_corpus(
            tmp_path, document_entries=entries,
            document_texts={"doc1.txt": "Original filing.", "doc1-corrected.txt": "Corrected filing."},
        )
        result = import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
        self.assertEqual(set(result.imported_document_version_ids), {"DOC-1", "DOC-1-CORRECTED"})
        self.assertEqual(documents.get_version("DOC-1").raw_content.text, "Original filing.")
        self.assertEqual(documents.get_version("DOC-1-CORRECTED").raw_content.text, "Corrected filing.")

    def test_deterministic_chunking_produces_matching_chunk_ids_on_replay(self) -> None:
        for backend in _for_backends(self._deterministic_chunk_ids):
            with self.subTest(backend=backend.__name__):
                backend()

    def _deterministic_chunk_ids(self, documents, chunks, tmp_path) -> None:
        manifest_path = _write_corpus(
            tmp_path, document_entries=[_minimal_entry()],
            document_texts={"doc1.txt": "Paragraph one.\n\nParagraph two."},
        )
        result = import_corpus(
            manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks,
            recorded_at=_utc(2026, 1, 6), chunk_size_chars=10,
        )
        self.assertEqual(result.chunk_ids_by_document["DOC-1"], ("DOC-1-chunk-0", "DOC-1-chunk-1"))

    def test_source_document_to_chunk_relationship_is_correct(self) -> None:
        for backend in _for_backends(self._document_chunk_relationship):
            with self.subTest(backend=backend.__name__):
                backend()

    def _document_chunk_relationship(self, documents, chunks, tmp_path) -> None:
        manifest_path = _write_corpus(
            tmp_path, document_entries=[_minimal_entry()],
            document_texts={"doc1.txt": "Paragraph one.\n\nParagraph two."},
        )
        import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
        for chunk in chunks.for_document_version("DOC-1"):
            self.assertEqual(chunk.document_version_id, "DOC-1")
            self.assertEqual(chunk.content_hash, chunk.raw_text.content_hash())

    def test_corpus_membership_is_frozen_and_reproducible_via_manifest_hash(self) -> None:
        for backend in _for_backends(self._manifest_hash_reproducible):
            with self.subTest(backend=backend.__name__):
                backend()

    def _manifest_hash_reproducible(self, documents, chunks, tmp_path) -> None:
        manifest_path = _write_corpus(
            tmp_path, document_entries=[_minimal_entry()], document_texts={"doc1.txt": "Some text."},
        )
        first = import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
        second = import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 7))
        self.assertEqual(first.manifest_hash, second.manifest_hash)

    def test_manifest_hash_changes_when_membership_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest_a = _write_corpus(tmp_path, document_entries=[_minimal_entry()], document_texts={"doc1.txt": "Text."})
            documents = InMemorySourceDocumentRepository()
            chunks = InMemorySourceChunkRepository(documents)
            result_a = import_corpus(manifest_a, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))

            tmp_path_b = tmp_path / "b"
            tmp_path_b.mkdir()
            manifest_b = _write_corpus(
                tmp_path_b, document_entries=[_minimal_entry(), _minimal_entry("DOC-2", "doc2.txt")],
                document_texts={"doc1.txt": "Text.", "doc2.txt": "More text."},
            )
            documents_b = InMemorySourceDocumentRepository()
            chunks_b = InMemorySourceChunkRepository(documents_b)
            result_b = import_corpus(manifest_b, documents_root=tmp_path_b / "documents", documents=documents_b, chunks=chunks_b, recorded_at=_utc(2026, 1, 6))
            self.assertNotEqual(result_a.manifest_hash, result_b.manifest_hash)

    def test_optional_company_and_security_are_captured_when_known(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest_path = _write_corpus(
                tmp_path, document_entries=[_minimal_entry(company_id="COMPANY-1", security_id="SEC-1")],
                document_texts={"doc1.txt": "Text."},
            )
            import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
            document = documents.get_version("DOC-1")
            self.assertEqual(document.metadata.get("company_id"), "COMPANY-1")
            self.assertEqual(document.metadata.get("security_id"), "SEC-1")

    def test_absent_company_and_security_remain_valid(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest_path = _write_corpus(tmp_path, document_entries=[_minimal_entry()], document_texts={"doc1.txt": "Text."})
            import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))
            document = documents.get_version("DOC-1")
            self.assertNotIn("company_id", document.metadata)
            self.assertNotIn("security_id", document.metadata)

    def test_no_future_information_publicly_available_at_is_exactly_the_manifest_value(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest_path = _write_corpus(
                tmp_path, document_entries=[_minimal_entry(publicly_available_at="2026-03-15T12:00:00+00:00")],
                document_texts={"doc1.txt": "Text."},
            )
            import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 3, 20))
            document = documents.get_version("DOC-1")
            self.assertEqual(document.publicly_available_at, _utc(2026, 3, 15, 12))
            # recorded_at (system time) is independent of, and later than, publicly_available_at --
            # never used as a substitute for it.
            self.assertEqual(document.recorded_at, _utc(2026, 3, 20))

    def test_missing_document_file_is_rejected(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest_path = _write_corpus(tmp_path, document_entries=[_minimal_entry()], document_texts={})
            with self.assertRaises(ValueError):
                import_corpus(manifest_path, documents_root=tmp_path / "documents", documents=documents, chunks=chunks, recorded_at=_utc(2026, 1, 6))


if __name__ == "__main__":
    unittest.main()
