"""Phase 1 review round 4: scoped queries must not be blocked by an
ambiguous tie outside their own scope, and universe state resolution must
select the applicable effective state BEFORE resolving any tie within it —
never the other way around.

Regression coverage required:
  - an unrelated company/metric tie does not block a valid scoped query
  - future-effective tied snapshots do not block the current universe
  - obsolete tied snapshots do not block a newer unambiguous state
  - a tie in the requested lineage / selected current state still raises

Exercised across both query modes and both insertion orders throughout.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.identity import (
    CorporateAction,
    CorporateActionType,
    InMemoryCorporateActionRepository,
)
from investment_engine.point_in_time.metrics import (
    InMemoryMetricDefinitionRepository,
    MetricDefinition,
)
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import make_document, make_fact_observation, new_repo_bundle, utc


def _universe_snapshot(security_id, ticker, *, snapshot_date, publicly_available_at, recorded_at=None):
    recorded_at = recorded_at or publicly_available_at
    return UniverseSnapshot(
        security_id=security_id,
        company_id=f"CO-{security_id}",
        ticker=ticker,
        company_name=f"{ticker} Inc",
        cik=None,
        exchange="NASDAQ",
        security_type="COMMON_STOCK",
        market_cap=None,
        liquidity=None,
        country="US",
        sector=None,
        industry=None,
        is_active=True,
        snapshot_date=snapshot_date,
        source_published_at=None,
        publicly_available_at=publicly_available_at,
        ingested_at=recorded_at,
        recorded_at=recorded_at,
    )


class UnrelatedCompanyOrMetricTieDoesNotBlockScopedQueryTests(unittest.TestCase):
    def _build_observations(self, tie_first: bool):
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-A", "revenue: $100 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-B1", "revenue: $50 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-B2", "revenue: $52 million",
                publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
            )
        )

        def add_unambiguous_company_a():
            observations.add(
                make_fact_observation(
                    "OBS-A", "REVENUE", "CO-A", 100.0,
                    effective_at=utc(2025, 12, 31),
                    publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
                    source_id="DOC-A",
                )
            )

        def add_tied_company_b():
            same_time = utc(2026, 3, 1)
            observations.add(
                make_fact_observation(
                    "OBS-B1", "REVENUE", "CO-B", 50.0,
                    effective_at=utc(2025, 12, 31),
                    publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                    source_id="DOC-B1", claim_id="CLAIM-B",
                )
            )
            observations.add(
                make_fact_observation(
                    "OBS-B2", "REVENUE", "CO-B", 52.0,
                    effective_at=utc(2025, 12, 31),
                    publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                    source_id="DOC-B2", claim_id="CLAIM-B",  # same lineage as OBS-B1 -> genuine tie
                )
            )

        if tie_first:
            add_tied_company_b()
            add_unambiguous_company_a()
        else:
            add_unambiguous_company_a()
            add_tied_company_b()
        return observations

    def test_company_a_query_succeeds_despite_company_bs_tie(self) -> None:
        for tie_first in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(tie_first=tie_first, mode=mode):
                    observations = self._build_observations(tie_first)
                    as_of = utc(2026, 6, 1)
                    if mode is AsOfMode.RESEARCH:
                        result = observations.research_as_of("REVENUE", "CO-A", as_of)
                    else:
                        result = observations.operational_replay_as_of("REVENUE", "CO-A", as_of)
                    self.assertEqual(len(result), 1)
                    self.assertEqual(result[0].reported_value, 100.0)

    def test_company_b_query_itself_still_raises(self) -> None:
        for tie_first in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(tie_first=tie_first, mode=mode):
                    observations = self._build_observations(tie_first)
                    as_of = utc(2026, 6, 1)
                    with self.assertRaises(AmbiguousRevisionError):
                        if mode is AsOfMode.RESEARCH:
                            observations.research_as_of("REVENUE", "CO-B", as_of)
                        else:
                            observations.operational_replay_as_of("REVENUE", "CO-B", as_of)


class UnrelatedMetricDefinitionTieDoesNotBlockScopedQueryTests(unittest.TestCase):
    def _build(self, tie_first: bool) -> InMemoryMetricDefinitionRepository:
        repo = InMemoryMetricDefinitionRepository()
        same_time = utc(2026, 1, 1)

        def add_tied_revenue():
            repo.add(
                MetricDefinition(
                    metric_id="REVENUE", name="Revenue", unit="USD", description="v1",
                    publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                )
            )
            repo.add(
                MetricDefinition(
                    metric_id="REVENUE", name="Revenue", unit="USD", description="v2 (conflicting)",
                    publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                )
            )

        def add_unambiguous_ebitda():
            repo.add(
                MetricDefinition(
                    metric_id="EBITDA", name="EBITDA", unit="USD", description="stable definition",
                    publicly_available_at=utc(2020, 1, 1), ingested_at=utc(2020, 1, 1), recorded_at=utc(2020, 1, 1),
                )
            )

        if tie_first:
            add_tied_revenue()
            add_unambiguous_ebitda()
        else:
            add_unambiguous_ebitda()
            add_tied_revenue()
        return repo

    def test_ebitda_lookup_succeeds_despite_revenues_tie(self) -> None:
        for tie_first in (True, False):
            with self.subTest(tie_first=tie_first):
                repo = self._build(tie_first)
                result = repo.research_as_of("EBITDA", utc(2026, 6, 1))
                self.assertIsNotNone(result)
                self.assertEqual(result.description, "stable definition")

    def test_revenue_lookup_itself_still_raises(self) -> None:
        for tie_first in (True, False):
            with self.subTest(tie_first=tie_first):
                repo = self._build(tie_first)
                with self.assertRaises(AmbiguousRevisionError):
                    repo.research_as_of("REVENUE", utc(2026, 6, 1))


class UnrelatedCorporateActionTieDoesNotBlockScopedQueryTests(unittest.TestCase):
    def _build(self, tie_first: bool) -> InMemoryCorporateActionRepository:
        repo = InMemoryCorporateActionRepository()
        same_time = utc(2026, 3, 1)

        def add_tied_for_sec_b():
            repo.add(
                CorporateAction(
                    action_id="ACT-B", action_type=CorporateActionType.TICKER_CHANGE,
                    primary_security_id="SEC-B", related_security_id=None, description="v1",
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                )
            )
            repo.add(
                CorporateAction(
                    action_id="ACT-B", action_type=CorporateActionType.TICKER_CHANGE,
                    primary_security_id="SEC-B", related_security_id=None, description="v2 (conflicting)",
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=same_time, ingested_at=same_time, recorded_at=same_time,
                )
            )

        def add_unambiguous_for_sec_a():
            repo.add(
                CorporateAction(
                    action_id="ACT-A", action_type=CorporateActionType.DELISTING,
                    primary_security_id="SEC-A", related_security_id=None, description="delisted",
                    effective_at=utc(2020, 1, 1),
                    publicly_available_at=utc(2020, 1, 1), ingested_at=utc(2020, 1, 1), recorded_at=utc(2020, 1, 1),
                )
            )

        if tie_first:
            add_tied_for_sec_b()
            add_unambiguous_for_sec_a()
        else:
            add_unambiguous_for_sec_a()
            add_tied_for_sec_b()
        return repo

    def test_security_a_query_succeeds_despite_security_bs_tie(self) -> None:
        for tie_first in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(tie_first=tie_first, mode=mode):
                    repo = self._build(tie_first)
                    as_of = utc(2026, 6, 1)
                    result = (
                        repo.research_as_of("SEC-A", as_of)
                        if mode is AsOfMode.RESEARCH
                        else repo.operational_replay_as_of("SEC-A", as_of)
                    )
                    self.assertEqual(len(result), 1)
                    self.assertEqual(result[0].description, "delisted")

    def test_security_b_query_itself_still_raises(self) -> None:
        for tie_first in (True, False):
            with self.subTest(tie_first=tie_first):
                repo = self._build(tie_first)
                with self.assertRaises(AmbiguousRevisionError):
                    repo.research_as_of("SEC-B", utc(2026, 6, 1))


class FutureEffectiveTiedSnapshotsDoNotBlockCurrentUniverseTests(unittest.TestCase):
    def _build(self, forward: bool) -> InMemoryUniverseSnapshotRepository:
        repo = InMemoryUniverseSnapshotRepository()
        current = _universe_snapshot(
            "SEC-1", "CURRENT", snapshot_date=utc(2020, 1, 1).date(), publicly_available_at=utc(2020, 1, 1)
        )
        # Two CONFLICTING future-effective announcements, tied on the same
        # publicly_available_at/recorded_at.
        same_time = utc(2026, 6, 1)
        future_a = _universe_snapshot(
            "SEC-1", "FUTURE-A", snapshot_date=utc(2027, 1, 1).date(), publicly_available_at=same_time
        )
        future_b = _universe_snapshot(
            "SEC-1", "FUTURE-B", snapshot_date=utc(2027, 1, 1).date(), publicly_available_at=same_time
        )
        if forward:
            repo.add(current)
            repo.add(future_a)
            repo.add(future_b)
        else:
            repo.add(future_b)
            repo.add(future_a)
            repo.add(current)
        return repo

    def test_current_universe_is_unaffected_by_the_unresolved_future_tie(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward)
                    as_of = utc(2026, 10, 1)  # after the announcement, BEFORE the future effective date
                    result = (
                        repo.research_as_of(as_of) if mode is AsOfMode.RESEARCH else repo.operational_replay_as_of(as_of)
                    )
                    row = [s for s in result if s.security_id == "SEC-1"][0]
                    self.assertEqual(row.ticker, "CURRENT")

    def test_once_the_future_date_arrives_the_now_selected_tie_does_raise(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward)
                    as_of = utc(2027, 2, 1)  # after the future effective date has arrived
                    with self.assertRaises(AmbiguousRevisionError):
                        if mode is AsOfMode.RESEARCH:
                            repo.research_as_of(as_of)
                        else:
                            repo.operational_replay_as_of(as_of)


class ObsoleteTiedSnapshotsDoNotBlockNewerUnambiguousStateTests(unittest.TestCase):
    def _build(self, forward: bool) -> InMemoryUniverseSnapshotRepository:
        repo = InMemoryUniverseSnapshotRepository()
        # An OLD effective date with an unresolved (never-cleaned-up) tie.
        old_time = utc(2020, 6, 1)
        old_a = _universe_snapshot(
            "SEC-1", "OLD-A", snapshot_date=utc(2020, 1, 1).date(), publicly_available_at=old_time
        )
        old_b = _universe_snapshot(
            "SEC-1", "OLD-B", snapshot_date=utc(2020, 1, 1).date(), publicly_available_at=old_time
        )
        # A NEWER, unambiguous effective-dated state that has since superseded it.
        newer = _universe_snapshot(
            "SEC-1", "NEWER", snapshot_date=utc(2024, 1, 1).date(), publicly_available_at=utc(2024, 1, 1)
        )
        if forward:
            repo.add(old_a)
            repo.add(old_b)
            repo.add(newer)
        else:
            repo.add(newer)
            repo.add(old_b)
            repo.add(old_a)
        return repo

    def test_newer_unambiguous_state_is_unaffected_by_the_old_obsolete_tie(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward)
                    as_of = utc(2026, 1, 1)  # well after the newer state took effect
                    result = (
                        repo.research_as_of(as_of) if mode is AsOfMode.RESEARCH else repo.operational_replay_as_of(as_of)
                    )
                    row = [s for s in result if s.security_id == "SEC-1"][0]
                    self.assertEqual(row.ticker, "NEWER")

    def test_querying_while_the_old_tied_state_is_still_the_applicable_one_does_raise(self) -> None:
        for forward in (True, False):
            for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
                with self.subTest(forward=forward, mode=mode):
                    repo = self._build(forward)
                    as_of = utc(2022, 1, 1)  # after the old tie, before the newer state's effective date
                    with self.assertRaises(AmbiguousRevisionError):
                        if mode is AsOfMode.RESEARCH:
                            repo.research_as_of(as_of)
                        else:
                            repo.operational_replay_as_of(as_of)


if __name__ == "__main__":
    unittest.main()
