"""Phase 1 review round 3, point 3: revisions tied on the relevant
timestamp must be rejected explicitly, not resolved by insertion order.

Regression: equal-timestamp revisions raise AmbiguousRevisionError,
order-independently, in both query modes, on BOTH SourceDocumentRepository
backends (in-memory and JSONL-file-backed) — reproducing the exact
reported scenario (a batch-ingested recorded_at tie with differing
publication dates) plus its mirror case and the fully-tied case.

Also confirms the fix does not disturb the ordinary, unambiguous case.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from investment_engine.point_in_time.documents import InMemorySourceDocumentRepository
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.storage_jsonl import JsonlSourceDocumentRepository
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import make_document, make_fact_observation, new_repo_bundle, utc


class ReportedScenarioTests(unittest.TestCase):
    """The exact reported case: two document versions batch-recorded at
    the identical recorded_at, with differing publicly_available_at."""

    def _build(self, repo, forward: bool):
        version_a = make_document(
            "DOC-A", "revenue: $100 million", source_id="SERIES-X",
            publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1),
        )
        version_b = make_document(
            "DOC-B", "revenue: $101 million (corrected)", source_id="SERIES-X",
            publicly_available_at=utc(2026, 2, 1),  # publication dates DIFFER
            ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1),  # SAME batch recorded_at
        )
        if forward:
            repo.add(version_a)
            repo.add(version_b)
        else:
            repo.add(version_b)
            repo.add(version_a)
        return repo

    def test_research_mode_is_unaffected_since_publication_dates_differ(self) -> None:
        # RESEARCH_AS_OF compares publicly_available_at, which genuinely
        # differs here — no ambiguity in this dimension, in either
        # insertion order, on either backend.
        for backend_name in ("in-memory", "jsonl"):
            for forward in (True, False):
                with self.subTest(backend=backend_name, forward=forward):
                    with tempfile.TemporaryDirectory() as tmp:
                        fresh_repo = (
                            InMemorySourceDocumentRepository()
                            if backend_name == "in-memory"
                            else JsonlSourceDocumentRepository(Path(tmp) / "docs.jsonl")
                        )
                        built = self._build(fresh_repo, forward)
                        result = [d for d in built.research_as_of(utc(2026, 6, 1)) if d.source_id == "SERIES-X"]
                        self.assertEqual(len(result), 1)
                        self.assertEqual(result[0].document_version_id, "DOC-B")

    def test_operational_replay_raises_ambiguous_revision_in_memory_both_orders(self) -> None:
        for forward in (True, False):
            with self.subTest(forward=forward):
                repo = self._build(InMemorySourceDocumentRepository(), forward=forward)
                with self.assertRaises(AmbiguousRevisionError):
                    repo.operational_replay_as_of(utc(2026, 6, 1))

    def test_operational_replay_raises_ambiguous_revision_jsonl_both_orders(self) -> None:
        for forward in (True, False):
            with self.subTest(forward=forward):
                with tempfile.TemporaryDirectory() as tmp:
                    repo = self._build(JsonlSourceDocumentRepository(Path(tmp) / "docs.jsonl"), forward=forward)
                    with self.assertRaises(AmbiguousRevisionError):
                        repo.operational_replay_as_of(utc(2026, 6, 1))


class MirrorAndFullTieTests(unittest.TestCase):
    def test_tied_publicly_available_at_with_differing_recorded_at_ambiguous_only_for_research(
        self,
    ) -> None:
        repo = InMemorySourceDocumentRepository()
        version_a = make_document(
            "DOC-A", "revenue: $100 million", source_id="SERIES-Y",
            publicly_available_at=utc(2026, 1, 1),  # SAME
            ingested_at=utc(2026, 1, 5), recorded_at=utc(2026, 1, 5),
        )
        version_b = make_document(
            "DOC-B", "revenue: $100 million, re-filed", source_id="SERIES-Y",
            publicly_available_at=utc(2026, 1, 1),  # SAME as version_a
            ingested_at=utc(2026, 2, 1), recorded_at=utc(2026, 2, 1),  # recorded_at DIFFERS
        )
        repo.add(version_a)
        repo.add(version_b)

        with self.assertRaises(AmbiguousRevisionError):
            repo.research_as_of(utc(2026, 6, 1))

        # operational replay is fine — recorded_at genuinely differs:
        result = [d for d in repo.operational_replay_as_of(utc(2026, 6, 1)) if d.source_id == "SERIES-Y"]
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].document_version_id, "DOC-B")

    def test_fully_tied_timestamps_are_ambiguous_in_both_modes(self) -> None:
        repo = InMemorySourceDocumentRepository()
        same_time = utc(2026, 3, 1)
        version_a = make_document(
            "DOC-A", "revenue: $100 million", source_id="SERIES-Z",
            publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
        )
        version_b = make_document(
            "DOC-B", "revenue: $105 million", source_id="SERIES-Z",
            publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
        )
        repo.add(version_a)
        repo.add(version_b)

        with self.assertRaises(AmbiguousRevisionError):
            repo.research_as_of(utc(2026, 6, 1))
        with self.assertRaises(AmbiguousRevisionError):
            repo.operational_replay_as_of(utc(2026, 6, 1))


class UnambiguousCaseStillWorksTests(unittest.TestCase):
    """Regression guard: the fix must not affect the ordinary case where
    timestamps genuinely differ."""

    def test_distinct_timestamps_resolve_normally_without_raising(self) -> None:
        repo = InMemorySourceDocumentRepository()
        repo.add(
            make_document(
                "DOC-A", "revenue: $100 million", source_id="SERIES-NORMAL",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        repo.add(
            make_document(
                "DOC-B", "revenue: $95 million (restated)", source_id="SERIES-NORMAL",
                publicly_available_at=utc(2026, 2, 1), ingested_at=utc(2026, 2, 1), recorded_at=utc(2026, 2, 1),
            )
        )
        result = [d for d in repo.research_as_of(utc(2026, 6, 1)) if d.source_id == "SERIES-NORMAL"]
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].document_version_id, "DOC-B")


class OtherEntityTypesShareTheSameFixTests(unittest.TestCase):
    """The ambiguity check lives in the shared temporal engine, not in
    document-specific code — confirm it also protects MetricObservation
    and UniverseSnapshot resolution."""

    def test_tied_metric_observation_recorded_at_is_ambiguous(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $100 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-2", "revenue: $102 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        same_time = utc(2026, 3, 1)
        observations.add(
            make_fact_observation(
                "OBS-A", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2025, 12, 31),
                publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                source_id="DOC-1", claim_id="CLAIM-X",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-B", "REVENUE", "CO-1", 102.0,
                effective_at=utc(2025, 12, 31),
                publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                source_id="DOC-2", claim_id="CLAIM-X",  # same lineage as OBS-A -> genuine tie
            )
        )
        with self.assertRaises(AmbiguousRevisionError):
            observations.research_as_of("REVENUE", "CO-1", utc(2026, 6, 1))

    def test_tied_universe_snapshot_same_date_correction_is_ambiguous(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        same_time = utc(2026, 1, 10)
        common_kwargs = dict(
            company_id="CO-1", company_name="Fixture Co", cik=None, exchange="NASDAQ",
            security_type="COMMON_STOCK", market_cap=None, liquidity=None, country="US",
            sector=None, industry=None, is_active=True, snapshot_date=utc(2026, 1, 1).date(),
            source_published_at=None,
        )
        repo.add(
            UniverseSnapshot(
                security_id="SEC-1", ticker="A",
                publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                **common_kwargs,
            )
        )
        repo.add(
            UniverseSnapshot(
                security_id="SEC-1", ticker="B",
                publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                **common_kwargs,
            )
        )
        with self.assertRaises(AmbiguousRevisionError):
            repo.research_as_of(utc(2026, 6, 1))


if __name__ == "__main__":
    unittest.main()
