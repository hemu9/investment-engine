"""Fix 2 (independent review round 2): equal-valued independent claims
must not have their evidence identity or source list depend on insertion
order, and no corroborating observation or source may be silently dropped
by picking "the first" one encountered."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    ChangeFamily,
    ComparabilityStatus,
    MaterialityInputs,
    MaterialityStatus,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _ten_percent_rule(inputs: MaterialityInputs) -> MaterialityStatus:
    if inputs.magnitude is None:
        return MaterialityStatus.NOT_MATERIAL
    return MaterialityStatus.MATERIAL if abs(inputs.magnitude) >= 10.0 else MaterialityStatus.NOT_MATERIAL


def _build(bundle, *, document_order, observation_order) -> None:
    documents = bundle["documents"]
    observations = bundle["observations"]
    add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

    doc_specs = {
        "DOC-Q1-A": (utc(2025, 4, 1), "SECONDARY_REPORTING"),
        "DOC-Q1-B": (utc(2025, 4, 2), "EARNINGS_RELEASE"),
        "DOC-Q2-A": (utc(2025, 7, 1), "SECONDARY_REPORTING"),
        "DOC-Q2-B": (utc(2025, 7, 2), "EARNINGS_RELEASE"),
        "DOC-Q2-C": (utc(2025, 7, 3), "TRANSCRIPT"),
    }
    for doc_id in document_order:
        available_at, source_type = doc_specs[doc_id]
        documents.add(
            make_document(
                doc_id, f"filing {doc_id}", publicly_available_at=available_at,
                ingested_at=available_at, recorded_at=available_at, source_type=source_type,
            )
        )

    obs_specs = {
        # (metric period, value, publicly_available_at, source document)
        "OBS-Q1-A": (utc(2025, 3, 31), 100.0, utc(2025, 4, 1), "DOC-Q1-A"),
        "OBS-Q1-B": (utc(2025, 3, 31), 100.0, utc(2025, 4, 2), "DOC-Q1-B"),
        "OBS-Q2-A": (utc(2025, 6, 30), 130.0, utc(2025, 7, 1), "DOC-Q2-A"),
        "OBS-Q2-B": (utc(2025, 6, 30), 130.0, utc(2025, 7, 2), "DOC-Q2-B"),
        "OBS-Q2-C": (utc(2025, 6, 30), 130.0, utc(2025, 7, 3), "DOC-Q2-C"),
    }
    for obs_id in observation_order:
        effective_at, value, available_at, source_id = obs_specs[obs_id]
        observations.add(
            make_fact_observation(
                obs_id, "REVENUE", "COMPANY-1", value,
                effective_at=effective_at, publicly_available_at=available_at,
                ingested_at=available_at, recorded_at=available_at, source_id=source_id,
            )
        )


class CorroboratingEvidencePreservationTests(unittest.TestCase):
    def test_every_corroborating_source_is_preserved_not_just_the_first(self) -> None:
        bundle = new_engine_bundle(materiality_rule=_ten_percent_rule)
        _build(
            bundle,
            document_order=["DOC-Q1-A", "DOC-Q1-B", "DOC-Q2-A", "DOC-Q2-B", "DOC-Q2-C"],
            observation_order=["OBS-Q1-A", "OBS-Q1-B", "OBS-Q2-A", "OBS-Q2-B", "OBS-Q2-C"],
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 4),
        )

        self.assertEqual(candidate.primary_source_ids, ("DOC-Q2-A", "DOC-Q2-B", "DOC-Q2-C"))
        self.assertEqual(candidate.secondary_source_ids, ("DOC-Q1-A", "DOC-Q1-B"))
        self.assertEqual(
            tuple(o.observation_id for o in candidate.historical_baselines),
            ("OBS-Q1-A", "OBS-Q1-B"),
        )


class InsertionOrderIndependenceOfEvidenceIdentityTests(unittest.TestCase):
    def test_reversed_insertion_order_yields_identical_evidence_and_verdict(self) -> None:
        forward = new_engine_bundle(materiality_rule=_ten_percent_rule, run_id="run-forward")
        _build(
            forward,
            document_order=["DOC-Q1-A", "DOC-Q1-B", "DOC-Q2-A", "DOC-Q2-B", "DOC-Q2-C"],
            observation_order=["OBS-Q1-A", "OBS-Q1-B", "OBS-Q2-A", "OBS-Q2-B", "OBS-Q2-C"],
        )

        reversed_bundle = new_engine_bundle(materiality_rule=_ten_percent_rule, run_id="run-reversed")
        _build(
            reversed_bundle,
            document_order=["DOC-Q2-C", "DOC-Q2-B", "DOC-Q2-A", "DOC-Q1-B", "DOC-Q1-A"],
            observation_order=["OBS-Q2-C", "OBS-Q2-B", "OBS-Q2-A", "OBS-Q1-B", "OBS-Q1-A"],
        )

        forward_candidate = forward["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 4),
        )
        reversed_candidate = reversed_bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 4),
        )

        # Evidence identity — not just the numeric outcome — must match.
        self.assertEqual(
            forward_candidate.current_state.observation_id, reversed_candidate.current_state.observation_id
        )
        self.assertEqual(forward_candidate.prior_state.observation_id, reversed_candidate.prior_state.observation_id)
        self.assertEqual(forward_candidate.primary_source_ids, reversed_candidate.primary_source_ids)
        self.assertEqual(forward_candidate.secondary_source_ids, reversed_candidate.secondary_source_ids)
        self.assertEqual(
            tuple(o.observation_id for o in forward_candidate.historical_baselines),
            tuple(o.observation_id for o in reversed_candidate.historical_baselines),
        )
        self.assertEqual(forward_candidate.comparability_status, reversed_candidate.comparability_status)
        self.assertEqual(forward_candidate.materiality_status, reversed_candidate.materiality_status)
        self.assertEqual(forward_candidate.status, reversed_candidate.status)
        self.assertEqual(forward_candidate.magnitude, reversed_candidate.magnitude)
        self.assertEqual(forward_candidate.comparability_status, ComparabilityStatus.COMPARABLE)


if __name__ == "__main__":
    unittest.main()
