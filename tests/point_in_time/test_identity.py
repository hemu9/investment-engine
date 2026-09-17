"""Stable identity tests: ticker changes, symbol reuse, multiple share
classes, delistings, mergers/acquisitions, spin-offs. Ticker is never
assumed to equal company identity — see docs/target_architecture.md and
docs/ENGINE_SPEC.md §8.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.identity import (
    Company,
    CorporateAction,
    CorporateActionType,
    InMemoryCompanyRepository,
    InMemoryCorporateActionRepository,
    InMemorySecurityRepository,
    Security,
)
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from tests.point_in_time.fixtures import utc


def _snapshot(security_id, company_id, ticker, *, snapshot_date, is_active=True, company_name="Fixture Co"):
    t = utc(snapshot_date.year, snapshot_date.month, snapshot_date.day)
    return UniverseSnapshot(
        security_id=security_id,
        company_id=company_id,
        ticker=ticker,
        company_name=company_name,
        cik="0000000000",
        exchange="NASDAQ",
        security_type="COMMON_STOCK",
        market_cap=1_000_000_000.0,
        liquidity=None,
        country="US",
        sector="Technology",
        industry="Software",
        is_active=is_active,
        snapshot_date=snapshot_date,
        source_published_at=None,
        publicly_available_at=t,
        ingested_at=t,
        recorded_at=t,
    )


class TickerIsNotIdentityTests(unittest.TestCase):
    def test_ticker_change_preserves_security_identity(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        repo.add(_snapshot("SEC-1", "CO-1", "OLDTICK", snapshot_date=utc(2020, 1, 1).date()))
        repo.add(_snapshot("SEC-1", "CO-1", "NEWTICK", snapshot_date=utc(2021, 1, 1).date()))

        before = repo.find_by_ticker_as_of("OLDTICK", utc(2020, 6, 1))
        after = repo.find_by_ticker_as_of("NEWTICK", utc(2021, 6, 1))

        self.assertIsNotNone(before)
        self.assertIsNotNone(after)
        self.assertEqual(before.security_id, "SEC-1")  # type: ignore[union-attr]
        self.assertEqual(after.security_id, "SEC-1")  # type: ignore[union-attr]
        # the OLD ticker no longer resolves once it's been superseded:
        self.assertIsNone(repo.find_by_ticker_as_of("OLDTICK", utc(2021, 6, 1)))

    def test_symbol_reuse_resolves_to_different_securities_at_different_times(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        # OLDCO held ticker "XYZ", then was delisted.
        repo.add(_snapshot("OLDCO-SEC", "OLDCO", "XYZ", snapshot_date=utc(2010, 1, 1).date()))
        repo.add(_snapshot("OLDCO-SEC", "OLDCO", "XYZ", snapshot_date=utc(2015, 1, 1).date(), is_active=False))
        # NEWCO later reused ticker "XYZ" — an unrelated company.
        repo.add(_snapshot("NEWCO-SEC", "NEWCO", "XYZ", snapshot_date=utc(2018, 1, 1).date()))

        resolved_2012 = repo.find_by_ticker_as_of("XYZ", utc(2012, 1, 1))
        resolved_2020 = repo.find_by_ticker_as_of("XYZ", utc(2020, 1, 1))

        self.assertEqual(resolved_2012.security_id, "OLDCO-SEC")  # type: ignore[union-attr]
        self.assertEqual(resolved_2020.security_id, "NEWCO-SEC")  # type: ignore[union-attr]
        self.assertNotEqual(resolved_2012.company_id, resolved_2020.company_id)  # type: ignore[union-attr]

    def test_multiple_share_classes_share_one_company_id(self) -> None:
        securities = InMemorySecurityRepository()
        securities.add(Security("SEC-A", "CO-1", cik="123", publicly_available_at=utc(2020, 1, 1), ingested_at=utc(2020, 1, 1), recorded_at=utc(2020, 1, 1)))
        securities.add(Security("SEC-B", "CO-1", cik="123", publicly_available_at=utc(2020, 1, 1), ingested_at=utc(2020, 1, 1), recorded_at=utc(2020, 1, 1)))

        for_company = securities.for_company("CO-1")
        self.assertEqual({s.security_id for s in for_company}, {"SEC-A", "SEC-B"})


class CorporateActionTests(unittest.TestCase):
    def test_delisting_is_visible_only_after_it_happened(self) -> None:
        repo = InMemoryUniverseSnapshotRepository()
        repo.add(_snapshot("SEC-1", "CO-1", "TICK", snapshot_date=utc(2020, 1, 1).date(), is_active=True))
        repo.add(_snapshot("SEC-1", "CO-1", "TICK", snapshot_date=utc(2022, 1, 1).date(), is_active=False))

        before = [s for s in repo.research_as_of(utc(2021, 1, 1)) if s.security_id == "SEC-1"][0]
        after = [s for s in repo.research_as_of(utc(2023, 1, 1)) if s.security_id == "SEC-1"][0]
        self.assertTrue(before.is_active)
        self.assertFalse(after.is_active)

    def test_merger_recorded_as_corporate_action_linking_both_securities(self) -> None:
        actions = InMemoryCorporateActionRepository()
        actions.add(
            CorporateAction(
                action_id="ACT-1",
                action_type=CorporateActionType.MERGER,
                primary_security_id="TARGET-SEC",
                related_security_id="ACQUIRER-SEC",
                description="Acquirer absorbs Target",
                effective_at=utc(2021, 6, 1),
                publicly_available_at=utc(2021, 6, 1),
                ingested_at=utc(2021, 6, 1),
                recorded_at=utc(2021, 6, 1),
            )
        )
        target_actions = actions.research_as_of("TARGET-SEC", utc(2021, 12, 1))
        acquirer_actions = actions.research_as_of("ACQUIRER-SEC", utc(2021, 12, 1))
        self.assertEqual(len(target_actions), 1)
        self.assertEqual(len(acquirer_actions), 1)
        self.assertIs(target_actions[0], acquirer_actions[0])
        # not visible before it happened:
        self.assertEqual(actions.research_as_of("TARGET-SEC", utc(2021, 1, 1)), ())

    def test_spin_off_creates_a_new_independent_company_and_security(self) -> None:
        companies = InMemoryCompanyRepository()
        securities = InMemorySecurityRepository()
        actions = InMemoryCorporateActionRepository()

        companies.add(Company("PARENT-CO", "Parent Inc", utc(2015, 1, 1), utc(2015, 1, 1), utc(2015, 1, 1)))
        companies.add(Company("SPINCO", "SpinCo Inc", utc(2022, 3, 1), utc(2022, 3, 1), utc(2022, 3, 1)))
        securities.add(Security("PARENT-SEC", "PARENT-CO", cik="1", publicly_available_at=utc(2015, 1, 1), ingested_at=utc(2015, 1, 1), recorded_at=utc(2015, 1, 1)))
        securities.add(Security("SPINCO-SEC", "SPINCO", cik="2", publicly_available_at=utc(2022, 3, 1), ingested_at=utc(2022, 3, 1), recorded_at=utc(2022, 3, 1)))
        actions.add(
            CorporateAction(
                action_id="ACT-SPIN",
                action_type=CorporateActionType.SPIN_OFF,
                primary_security_id="PARENT-SEC",
                related_security_id="SPINCO-SEC",
                description="Parent spins off SpinCo",
                effective_at=utc(2022, 3, 1),
                publicly_available_at=utc(2022, 3, 1),
                ingested_at=utc(2022, 3, 1),
                recorded_at=utc(2022, 3, 1),
            )
        )

        self.assertNotEqual(securities.get("PARENT-SEC").company_id, securities.get("SPINCO-SEC").company_id)  # type: ignore[union-attr]
        self.assertEqual(len(actions.research_as_of("SPINCO-SEC", utc(2022, 6, 1))), 1)
        # the spin-off is not knowable before its effective/availability date:
        self.assertEqual(actions.research_as_of("SPINCO-SEC", utc(2021, 1, 1)), ())


if __name__ == "__main__":
    unittest.main()
