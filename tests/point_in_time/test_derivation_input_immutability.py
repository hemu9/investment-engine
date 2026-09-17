"""Phase 1 review round 3, point 1: DerivationInfo must not be affected by
post-storage mutation of a caller-owned mutable input list.

Regression: mutating the list after storage must not change an existing
derivation's evidence chain, and must not introduce a future observation_id
into a historical derived result.
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.metrics import DerivationInfo
from tests.point_in_time.fixtures import new_repo_bundle, make_document, make_fact_observation, utc
from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory


class DerivationInfoMutationDefenseTests(unittest.TestCase):
    def test_mutating_the_caller_owned_list_after_construction_does_not_affect_the_stored_tuple(
        self,
    ) -> None:
        caller_owned_list = ["OBS-INPUT-1", "OBS-INPUT-2"]
        derivation = DerivationInfo(
            input_observation_ids=caller_owned_list,  # type: ignore[arg-type]
            methodology_version="v1",
            formula="sum",
        )
        self.assertEqual(derivation.input_observation_ids, ("OBS-INPUT-1", "OBS-INPUT-2"))

        # Mutate the ORIGINAL list after construction — this must not
        # reach into the already-built DerivationInfo.
        caller_owned_list.append("OBS-INPUT-FUTURE")
        caller_owned_list[0] = "OBS-INPUT-TAMPERED"

        self.assertEqual(
            derivation.input_observation_ids,
            ("OBS-INPUT-1", "OBS-INPUT-2"),
            "the stored derivation must be unaffected by later mutation of the caller's list",
        )

    def test_stored_tuple_is_a_genuinely_independent_object_not_a_view(self) -> None:
        caller_owned_list = ["OBS-1"]
        derivation = DerivationInfo(
            input_observation_ids=caller_owned_list,  # type: ignore[arg-type]
            methodology_version="v1",
            formula="identity",
        )
        self.assertIsNot(derivation.input_observation_ids, caller_owned_list)
        self.assertIsInstance(derivation.input_observation_ids, tuple)

    def test_end_to_end_mutation_after_storing_a_derived_observation_does_not_change_its_evidence_chain(
        self,
    ) -> None:
        """A full end-to-end version of the defense: build a DERIVED
        MetricObservation with a mutable input list, store it via the
        repository, mutate the original list, and confirm the persisted
        observation's derivation is untouched."""
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-FACT", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                source_id="DOC-1",
            )
        )

        mutable_inputs = ["OBS-FACT"]
        derived = MetricObservation(
            observation_id="OBS-DERIVED",
            metric_id="REVENUE_X2",
            company_id="CO-1",
            category=MetricValueCategory.DERIVED,
            reported_value=200.0,
            effective_at=utc(2026, 6, 30),
            publicly_available_at=utc(2026, 8, 1),
            ingested_at=utc(2026, 8, 1),
            recorded_at=utc(2026, 8, 1),
            derivation=DerivationInfo(
                input_observation_ids=mutable_inputs,  # type: ignore[arg-type]
                methodology_version="v1",
                formula="x2",
            ),
        )
        observations.add(derived)

        # Mutate the original list AFTER storage.
        mutable_inputs.append("OBS-NOT-YET-EXISTENT-FUTURE-FACT")

        stored = observations.get("OBS-DERIVED")
        self.assertEqual(
            stored.derivation.input_observation_ids,
            ("OBS-FACT",),
            "the stored derivation must still reference only its original input",
        )


if __name__ == "__main__":
    unittest.main()
