"""Read-only scoped queries for the net-debt contract (owner review of #32, 2026-10-12).

- `SourceDocumentRepository.research_as_of_lineage` and `operational_replay_as_of_lineage`;
- `MetricObservationRepository.research_as_of_at_period` and `operational_replay_as_of_at_period`.

Each restricts its read to whole lineages BEFORE the shared temporal resolver runs. With no tie anywhere, it returns
exactly what the broad query returns for that scope. A tie outside the scope cannot block it, and a tie inside the
scope still raises AmbiguousRevisionError. Both point-in-time modes keep their own timestamps. The document queries
are exercised on both backends (in-memory and JSONL).

All records are SYNTHETIC fixtures.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from investment_engine.point_in_time.documents import InMemorySourceDocumentRepository
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.storage_jsonl import JsonlSourceDocumentRepository
from tests.point_in_time.fixtures import make_document, make_fact_observation, new_repo_bundle, utc

MODES = ("RESEARCH", "OPERATIONAL_REPLAY")


def _document_backends():
    with tempfile.TemporaryDirectory() as tmp:
        yield "in-memory", InMemorySourceDocumentRepository()
        yield "jsonl", JsonlSourceDocumentRepository(Path(tmp) / "documents.jsonl")


def _broad(repo, mode: str, as_of):
    return repo.research_as_of(as_of) if mode == "RESEARCH" else repo.operational_replay_as_of(as_of)


def _lineage(repo, mode: str, source_id: str, as_of):
    if mode == "RESEARCH":
        return repo.research_as_of_lineage(source_id, as_of)
    return repo.operational_replay_as_of_lineage(source_id, as_of)


def _add_series(repo) -> None:
    # SERIES: v1 public 03-01, recorded 03-02; v2 public 05-01 but recorded only 07-01. OTHER: a second lineage.
    repo.add(make_document("SERIES-v1", "v1", source_id="SERIES", publicly_available_at=utc(2026, 3, 1),
                           ingested_at=utc(2026, 3, 2), recorded_at=utc(2026, 3, 2)))
    repo.add(make_document("SERIES-v2", "v2", source_id="SERIES", publicly_available_at=utc(2026, 5, 1),
                           ingested_at=utc(2026, 7, 1), recorded_at=utc(2026, 7, 1)))
    repo.add(make_document("OTHER", "other", publicly_available_at=utc(2026, 4, 1), ingested_at=utc(2026, 4, 1),
                           recorded_at=utc(2026, 4, 1)))


def _add_tie(repo, source_id: str) -> None:
    for version_id in (f"{source_id}-A", f"{source_id}-B"):
        repo.add(make_document(version_id, version_id, source_id=source_id, publicly_available_at=utc(2026, 4, 1),
                               ingested_at=utc(2026, 4, 1), recorded_at=utc(2026, 4, 1)))


class DocumentLineageQueryTests(unittest.TestCase):
    def test_the_lineage_query_equals_the_broad_query_restricted_to_the_lineage(self) -> None:
        for backend, repo in _document_backends():
            _add_series(repo)
            for mode in MODES:
                for as_of in (utc(2026, 2, 1), utc(2026, 3, 1), utc(2026, 3, 2), utc(2026, 4, 15), utc(2026, 6, 1),
                              utc(2026, 7, 1), utc(2027, 1, 1)):
                    for source_id in ("SERIES", "OTHER", "ABSENT"):
                        with self.subTest(backend=backend, mode=mode, as_of=as_of, source_id=source_id):
                            expected = next((d for d in _broad(repo, mode, as_of) if d.source_id == source_id), None)
                            self.assertEqual(_lineage(repo, mode, source_id, as_of), expected)

    def test_each_mode_keeps_its_own_timestamp(self) -> None:
        for backend, repo in _document_backends():
            _add_series(repo)
            with self.subTest(backend=backend):
                # On 2026-06-01 v2 is public, but this system recorded it only on 2026-07-01.
                self.assertEqual(repo.research_as_of_lineage("SERIES", utc(2026, 6, 1)).document_version_id, "SERIES-v2")
                self.assertEqual(repo.operational_replay_as_of_lineage("SERIES", utc(2026, 6, 1)).document_version_id,
                                 "SERIES-v1")
                self.assertIsNone(repo.research_as_of_lineage("SERIES", utc(2026, 2, 28)))
                self.assertIsNone(repo.operational_replay_as_of_lineage("SERIES", utc(2026, 3, 1)))

    def test_a_tie_in_another_lineage_does_not_block_the_query(self) -> None:
        for backend, repo in _document_backends():
            _add_series(repo)
            _add_tie(repo, "UNRELATED")
            for mode in MODES:
                with self.subTest(backend=backend, mode=mode):
                    with self.assertRaises(AmbiguousRevisionError):
                        _broad(repo, mode, utc(2026, 8, 1))
                    self.assertEqual(_lineage(repo, mode, "SERIES", utc(2026, 8, 1)).document_version_id, "SERIES-v2")

    def test_a_tie_inside_the_lineage_still_raises(self) -> None:
        for backend, repo in _document_backends():
            _add_tie(repo, "TIED")
            for mode in MODES:
                with self.subTest(backend=backend, mode=mode):
                    with self.assertRaisesRegex(AmbiguousRevisionError, f"key 'TIED' are tied for the latest {mode}_AS_OF"):
                        _lineage(repo, mode, "TIED", utc(2026, 8, 1))


class MetricPeriodQueryTests(unittest.TestCase):
    E1, E2 = utc(2025, 12, 31), utc(2024, 12, 31)

    def _repo(self):
        documents, _chunks, observations = new_repo_bundle()
        documents.add(make_document("DOC", "synthetic", publicly_available_at=utc(2026, 1, 1),
                                    ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1)))
        return observations

    def _add(self, repo, observation_id: str, *, metric_id="DEBT_CURRENT", company_id="CO", effective_at=None,
             public=utc(2026, 2, 1), recorded=utc(2026, 2, 1), claim_id=None, value=100.0) -> None:
        repo.add(make_fact_observation(
            observation_id, metric_id, company_id, value, effective_at=effective_at or self.E1, publicly_available_at=public,
            ingested_at=recorded, recorded_at=recorded, source_id="DOC", claim_id=claim_id))

    def _broad(self, repo, mode: str, as_of, metric_id="DEBT_CURRENT"):
        query = repo.research_as_of if mode == "RESEARCH" else repo.operational_replay_as_of
        return query(metric_id, "CO", as_of)

    def _scoped(self, repo, mode: str, as_of, effective_at, metric_id="DEBT_CURRENT"):
        query = repo.research_as_of_at_period if mode == "RESEARCH" else repo.operational_replay_as_of_at_period
        return query(metric_id, "CO", as_of, effective_at=effective_at)

    def _populated(self):
        repo = self._repo()
        self._add(repo, "A1")                                                          # independent claim at E1
        self._add(repo, "B1", claim_id="B", public=utc(2026, 2, 1), recorded=utc(2026, 2, 1))
        self._add(repo, "B2", claim_id="B", public=utc(2026, 3, 1), recorded=utc(2026, 6, 1), value=110.0)  # revision
        self._add(repo, "C1", effective_at=self.E2)                                    # another period
        self._add(repo, "D1", company_id="OTHERCO")                                    # another company
        self._add(repo, "E1", metric_id="LONG_TERM_DEBT_NONCURRENT")                   # another metric
        return repo

    def test_the_period_query_equals_the_broad_query_filtered_to_the_period(self) -> None:
        repo = self._populated()
        for mode in MODES:
            for as_of in (utc(2026, 1, 15), utc(2026, 2, 1), utc(2026, 4, 1), utc(2026, 7, 1)):
                for effective_at in (self.E1, self.E2, utc(2023, 12, 31)):
                    with self.subTest(mode=mode, as_of=as_of, effective_at=effective_at):
                        expected = tuple(o for o in self._broad(repo, mode, as_of) if o.effective_at == effective_at)
                        self.assertEqual(self._scoped(repo, mode, as_of, effective_at), expected)

    def test_each_mode_keeps_its_own_timestamp(self) -> None:
        repo = self._populated()
        research = {o.observation_id for o in self._scoped(repo, "RESEARCH", utc(2026, 4, 1), self.E1)}
        operational = {o.observation_id for o in self._scoped(repo, "OPERATIONAL_REPLAY", utc(2026, 4, 1), self.E1)}
        self.assertEqual(research, {"A1", "B2"})      # B2 is public on 2026-03-01
        self.assertEqual(operational, {"A1", "B1"})   # but recorded only on 2026-06-01

    def test_a_tie_at_another_period_does_not_block_the_query(self) -> None:
        repo = self._populated()
        self._add(repo, "T1", effective_at=self.E2, claim_id="T")
        self._add(repo, "T2", effective_at=self.E2, claim_id="T")
        for mode in MODES:
            with self.subTest(mode=mode):
                with self.assertRaises(AmbiguousRevisionError):
                    self._broad(repo, mode, utc(2026, 7, 1))
                self.assertEqual({o.observation_id for o in self._scoped(repo, mode, utc(2026, 7, 1), self.E1)}, {"A1", "B2"})

    def test_a_tie_at_the_period_still_raises(self) -> None:
        repo = self._populated()
        self._add(repo, "T1", claim_id="T")
        self._add(repo, "T2", claim_id="T")
        for mode in MODES:
            with self.subTest(mode=mode):
                with self.assertRaisesRegex(AmbiguousRevisionError, f"'T'\\) are tied for the latest {mode}_AS_OF"):
                    self._scoped(repo, mode, utc(2026, 7, 1), self.E1)

    def test_a_naive_period_matches_nothing_rather_than_raising(self) -> None:
        # The same equality the callers applied after resolution before this repair.
        repo = self._populated()
        for mode in MODES:
            with self.subTest(mode=mode):
                self.assertEqual(self._scoped(repo, mode, utc(2026, 7, 1), self.E1.replace(tzinfo=None)), ())


if __name__ == "__main__":
    unittest.main()
