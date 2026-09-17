"""Phase 1 review round 2, point 4: ambiguous observation identity.

Regression:
  - duplicate observation IDs are rejected
  - derivations resolve to exact original input versions after later
    revisions
"""

from __future__ import annotations

import unittest

from investment_engine.point_in_time.errors import ProvenanceError
from tests.point_in_time.fixtures import make_derived_observation, make_document, make_fact_observation, new_repo_bundle, utc


class DuplicateObservationIdTests(unittest.TestCase):
    def test_duplicate_observation_id_is_rejected(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-DUP", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                source_id="DOC-1",
            )
        )
        with self.assertRaises(ProvenanceError):
            observations.add(
                make_fact_observation(
                    "OBS-DUP",  # same observation_id
                    "REVENUE", "CO-1", 999.0,
                    effective_at=utc(2026, 6, 30),
                    publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                    source_id="DOC-1",
                )
            )
        # the original is untouched:
        self.assertEqual(observations.get("OBS-DUP").reported_value, 100.0)

    def test_exact_get_lookup_is_atemporal_and_immutable(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-1", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-1", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                source_id="DOC-1",
            )
        )
        self.assertIsNone(observations.get("OBS-DOES-NOT-EXIST"))
        self.assertEqual(observations.get("OBS-1").reported_value, 100.0)


class DerivationResolvesExactInputAfterRevisionTests(unittest.TestCase):
    def test_a_derived_observation_keeps_resolving_to_the_exact_input_it_was_built_from(self) -> None:
        documents, chunks, observations = new_repo_bundle()
        documents.add(
            make_document(
                "DOC-V1", "revenue: $100 million",
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-V2", "revenue: $95 million (restated)",
                publicly_available_at=utc(2026, 9, 1), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
            )
        )

        # The original fact — this is what the derived observation below
        # will reference by exact ID.
        observations.add(
            make_fact_observation(
                "OBS-FACT-V1", "REVENUE", "CO-1", 100.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                source_id="DOC-V1", claim_id="CLAIM-REVENUE",
            )
        )

        # A derived observation computed FROM that exact original fact.
        observations.add(
            make_derived_observation(
                "OBS-DERIVED", "REVENUE_X2", "CO-1", 200.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1),
                input_observation_ids=("OBS-FACT-V1",),
            )
        )

        # Now the fact is revised — a NEW observation_id, same claim_id
        # lineage, superseding OBS-FACT-V1 for research purposes.
        observations.add(
            make_fact_observation(
                "OBS-FACT-V2", "REVENUE", "CO-1", 95.0,
                effective_at=utc(2026, 6, 30),
                publicly_available_at=utc(2026, 9, 1), ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
                source_id="DOC-V2", claim_id="CLAIM-REVENUE",
            )
        )

        # The lineage's CURRENT value, queried the normal way, is now the revision:
        current_fact = observations.research_as_of("REVENUE", "CO-1", utc(2026, 10, 1))
        current_fact = [o for o in current_fact if o.category.value == "FACT"][0]
        self.assertEqual(current_fact.reported_value, 95.0)
        self.assertEqual(current_fact.observation_id, "OBS-FACT-V2")

        # But the EXISTING derived observation's input reference must still
        # resolve to the EXACT original it was built from — not silently
        # follow the revision.
        derived = observations.get("OBS-DERIVED")
        input_id = derived.derivation.input_observation_ids[0]
        self.assertEqual(input_id, "OBS-FACT-V1")
        resolved_input = observations.get(input_id)
        self.assertEqual(resolved_input.reported_value, 100.0, "must still be the ORIGINAL value")
        self.assertEqual(resolved_input.observation_id, "OBS-FACT-V1")

    def test_derivation_referencing_a_nonexistent_observation_is_still_rejected(self) -> None:
        # Regression guard: exact-ID resolution must not accidentally
        # weaken the existing referential-integrity check.
        _, _, observations = new_repo_bundle()
        with self.assertRaises(ProvenanceError):
            observations.add(
                make_derived_observation(
                    "OBS-ORPHAN-DERIVED", "REVENUE_X2", "CO-1", 1.0,
                    effective_at=utc(2026, 1, 1),
                    publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
                    input_observation_ids=("NEVER-ADDED",),
                )
            )


if __name__ == "__main__":
    unittest.main()
