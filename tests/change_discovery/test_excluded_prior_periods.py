"""Fix 3 (independent review, round 3): a conflicting (or otherwise
unusable) prior period must be surfaced explicitly on the candidate — with
its observation IDs and the reason it was excluded — and the engine must
never silently fall back to an older baseline and present the result as an
ordinary, unqualified comparison. If the nearest prior period cannot be
used, the evaluation is PENDING, not a comparison against a substitute."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    MaterialityStatus,
    PersistenceHypothesis,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _add_document(bundle, doc_id, available_at, source_type="EARNINGS_RELEASE"):
    bundle["documents"].add(
        make_document(
            doc_id, f"filing {doc_id}", publicly_available_at=available_at,
            ingested_at=available_at, recorded_at=available_at, source_type=source_type,
        )
    )


def _add_observation(bundle, obs_id, value, *, effective_at, available_at, source_id):
    bundle["observations"].add(
        make_fact_observation(
            obs_id, "REVENUE", "COMPANY-1", value,
            effective_at=effective_at, publicly_available_at=available_at,
            ingested_at=available_at, recorded_at=available_at, source_id=source_id,
        )
    )


class NearestPeriodConflictBlocksTheWholeComparisonTests(unittest.TestCase):
    def test_a_conflicting_nearest_period_is_not_skipped_in_favor_of_an_older_one(self) -> None:
        bundle = new_engine_bundle()
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        # Q1 (oldest, clean, would previously have been silently used).
        _add_document(bundle, "DOC-Q1", utc(2025, 1, 15))
        _add_observation(bundle, "OBS-Q1", 90.0, effective_at=utc(2024, 12, 31), available_at=utc(2025, 1, 15), source_id="DOC-Q1")

        # Q2 (nearest prior period): two disagreeing independent claims.
        _add_document(bundle, "DOC-Q2-A", utc(2025, 4, 1), source_type="SECONDARY_REPORTING")
        _add_document(bundle, "DOC-Q2-B", utc(2025, 4, 2), source_type="EARNINGS_RELEASE")
        _add_observation(bundle, "OBS-Q2-A", 100.0, effective_at=utc(2025, 3, 31), available_at=utc(2025, 4, 1), source_id="DOC-Q2-A")
        _add_observation(bundle, "OBS-Q2-B", 115.0, effective_at=utc(2025, 3, 31), available_at=utc(2025, 4, 2), source_id="DOC-Q2-B")

        # Q3 (current): clean.
        _add_document(bundle, "DOC-Q3", utc(2025, 7, 1))
        _add_observation(bundle, "OBS-Q3", 130.0, effective_at=utc(2025, 6, 30), available_at=utc(2025, 7, 1), source_id="DOC-Q3")

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        # Must NOT silently compare Q3 against Q1 (90.0) as if Q2 never
        # existed — the whole comparison is blocked.
        self.assertEqual(candidate.comparability_status, ComparabilityStatus.CONFLICTING_EVIDENCE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.CONFLICTING_EVIDENCE)
        self.assertEqual(candidate.status, CandidateStatus.PENDING)
        self.assertIsNone(candidate.prior_state)
        self.assertIsNone(candidate.magnitude)
        self.assertEqual(candidate.historical_baselines, ())

        # The skipped period is named explicitly, with its observation IDs
        # and the reason.
        self.assertEqual(len(candidate.excluded_prior_periods), 1)
        excluded = candidate.excluded_prior_periods[0]
        self.assertEqual(excluded.effective_at, utc(2025, 3, 31))
        self.assertEqual(excluded.observation_ids, ("OBS-Q2-A", "OBS-Q2-B"))
        self.assertEqual(excluded.reason, "CONFLICTING_EVIDENCE")


class ADeeperConflictDoesNotBlockAValidNearComparisonTests(unittest.TestCase):
    def test_a_conflict_two_periods_back_is_surfaced_but_does_not_block_the_nearest_valid_comparison(self) -> None:
        bundle = new_engine_bundle()
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        # Q1 (2 periods back): disagreeing independent claims.
        _add_document(bundle, "DOC-Q1-A", utc(2025, 1, 1), source_type="SECONDARY_REPORTING")
        _add_document(bundle, "DOC-Q1-B", utc(2025, 1, 2), source_type="EARNINGS_RELEASE")
        _add_observation(bundle, "OBS-Q1-A", 80.0, effective_at=utc(2024, 12, 31), available_at=utc(2025, 1, 1), source_id="DOC-Q1-A")
        _add_observation(bundle, "OBS-Q1-B", 85.0, effective_at=utc(2024, 12, 31), available_at=utc(2025, 1, 2), source_id="DOC-Q1-B")

        # Q2 (nearest prior period): clean, usable.
        _add_document(bundle, "DOC-Q2", utc(2025, 4, 1))
        _add_observation(bundle, "OBS-Q2", 100.0, effective_at=utc(2025, 3, 31), available_at=utc(2025, 4, 1), source_id="DOC-Q2")

        # Q3 (current): clean.
        _add_document(bundle, "DOC-Q3", utc(2025, 7, 1))
        _add_observation(bundle, "OBS-Q3", 130.0, effective_at=utc(2025, 6, 30), available_at=utc(2025, 7, 1), source_id="DOC-Q3")

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        # The nearest (Q2) comparison IS made normally.
        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual(candidate.prior_state.reported_value, 100.0)
        self.assertAlmostEqual(candidate.magnitude, 30.0)
        # Persistence cannot reach a second baseline point past the break,
        # so it stays UNKNOWN rather than silently comparing Q2 to Q1.
        self.assertEqual(candidate.persistence_hypothesis, PersistenceHypothesis.UNKNOWN)
        # But the Q1 conflict is still surfaced for transparency.
        self.assertEqual(len(candidate.excluded_prior_periods), 1)
        excluded = candidate.excluded_prior_periods[0]
        self.assertEqual(excluded.effective_at, utc(2024, 12, 31))
        self.assertEqual(excluded.observation_ids, ("OBS-Q1-A", "OBS-Q1-B"))
        self.assertEqual(excluded.reason, "CONFLICTING_EVIDENCE")


if __name__ == "__main__":
    unittest.main()
