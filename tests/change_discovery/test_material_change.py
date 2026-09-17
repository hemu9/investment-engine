"""Core Change Discovery outcomes: a true material change, no change at
all, and insertion-order independence of the result."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    MaterialityInputs,
    MaterialityStatus,
)
from tests.change_discovery.fixtures import (
    add_definition,
    new_engine_bundle,
    utc,
)
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _ten_percent_rule(inputs: MaterialityInputs) -> MaterialityStatus:
    if inputs.magnitude is None:
        return MaterialityStatus.NOT_MATERIAL
    if abs(inputs.magnitude) >= 10.0:
        return MaterialityStatus.MATERIAL
    return MaterialityStatus.NOT_MATERIAL


def _seed_two_quarters(bundle, *, q1_value, q2_value, source_type="EARNINGS_RELEASE"):
    documents = bundle["documents"]
    observations = bundle["observations"]
    definitions = bundle["definitions"]

    add_definition(definitions, "REVENUE", publicly_available_at=utc(2025, 1, 1))

    documents.add(
        make_document(
            "DOC-Q1",
            "Q1 filing",
            publicly_available_at=utc(2025, 4, 1),
            ingested_at=utc(2025, 4, 1),
            recorded_at=utc(2025, 4, 1),
            source_type=source_type,
        )
    )
    documents.add(
        make_document(
            "DOC-Q2",
            "Q2 filing",
            publicly_available_at=utc(2025, 7, 1),
            ingested_at=utc(2025, 7, 1),
            recorded_at=utc(2025, 7, 1),
            source_type=source_type,
        )
    )

    observations.add(
        make_fact_observation(
            "OBS-Q1", "REVENUE", "COMPANY-1", q1_value,
            effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
            ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1), source_id="DOC-Q1",
        )
    )
    observations.add(
        make_fact_observation(
            "OBS-Q2", "REVENUE", "COMPANY-1", q2_value,
            effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
        )
    )


class TrueMaterialChangeTests(unittest.TestCase):
    def test_a_large_increase_with_a_supplied_materiality_rule_is_promoted(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_ten_percent_rule)
        _seed_two_quarters(bundle, q1_value=100.0, q2_value=130.0)

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1",
            security_id="SEC-1",
            metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertAlmostEqual(candidate.magnitude, 30.0)
        self.assertEqual(candidate.direction, Direction.INCREASE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.MATERIAL)
        self.assertEqual(candidate.status, CandidateStatus.PROMOTED)
        self.assertIsNone(candidate.rejection_reason)
        self.assertEqual(candidate.current_state.reported_value, 130.0)
        self.assertEqual(candidate.prior_state.reported_value, 100.0)
        self.assertIn(candidate, bundle["candidates"].for_company("COMPANY-1"))


class NoChangeTests(unittest.TestCase):
    def test_an_unchanged_value_is_not_material_and_is_rejected_but_preserved(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_ten_percent_rule)
        _seed_two_quarters(bundle, q1_value=100.0, q2_value=100.0)

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1",
            security_id="SEC-1",
            metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertEqual(candidate.magnitude, 0.0)
        self.assertEqual(candidate.direction, Direction.UNCHANGED)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.NOT_MATERIAL)
        self.assertEqual(candidate.status, CandidateStatus.REJECTED)
        self.assertIsNotNone(candidate.rejection_reason)
        # Negative evidence is preserved, not discarded (CLAUDE.md).
        self.assertIn(candidate, bundle["candidates"].for_company("COMPANY-1"))


class InsertionOrderIndependenceTests(unittest.TestCase):
    def test_result_does_not_depend_on_observation_insertion_order(self) -> None:
        forward_bundle = new_engine_bundle(materiality_rule=_ten_percent_rule, run_id="run-forward")
        _seed_two_quarters(forward_bundle, q1_value=100.0, q2_value=130.0)

        # Reversed insertion: build a second, independent bundle and add the
        # same two observations in the opposite order to prove the result
        # does not depend on insertion order (Phase 1's own invariant,
        # exercised here through Phase 2).
        reversed_bundle = new_engine_bundle(materiality_rule=_ten_percent_rule, run_id="run-reversed")
        documents = reversed_bundle["documents"]
        definitions = reversed_bundle["definitions"]
        observations = reversed_bundle["observations"]
        add_definition(definitions, "REVENUE", publicly_available_at=utc(2025, 1, 1))

        documents.add(
            make_document(
                "DOC-Q2", "Q2 filing", publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
                source_type="EARNINGS_RELEASE",
            )
        )
        documents.add(
            make_document(
                "DOC-Q1", "Q1 filing", publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
                source_type="EARNINGS_RELEASE",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q2", "REVENUE", "COMPANY-1", 130.0,
                effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q1", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1), source_id="DOC-Q1",
            )
        )

        forward_candidate = forward_bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )
        reversed_candidate = reversed_bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(forward_candidate.comparability_status, reversed_candidate.comparability_status)
        self.assertEqual(forward_candidate.magnitude, reversed_candidate.magnitude)
        self.assertEqual(forward_candidate.direction, reversed_candidate.direction)
        self.assertEqual(forward_candidate.materiality_status, reversed_candidate.materiality_status)
        self.assertEqual(forward_candidate.status, reversed_candidate.status)
        self.assertEqual(
            forward_candidate.current_state.reported_value, reversed_candidate.current_state.reported_value
        )
        self.assertEqual(
            forward_candidate.prior_state.reported_value, reversed_candidate.prior_state.reported_value
        )


if __name__ == "__main__":
    unittest.main()
