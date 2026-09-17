"""A genuine simultaneous-revision tie must propagate as
AmbiguousRevisionError, never be silently resolved by Phase 2 (the same
invariant Phase 1's temporal.py enforces — this test proves Phase 2 does
not catch-and-paper-over it)."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import ChangeFamily
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


class AmbiguousRevisionPropagationTests(unittest.TestCase):
    def test_two_tied_revisions_of_the_same_claim_raise_instead_of_evaluating(self) -> None:
        bundle = new_engine_bundle()
        documents = bundle["documents"]
        observations = bundle["observations"]
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))

        documents.add(
            make_document(
                "DOC-Q1-REV-A", "Q1 filing, revision A", publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )
        )
        documents.add(
            make_document(
                "DOC-Q1-REV-B", "Q1 filing, revision B", publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )
        )
        # Same claim_id (explicit revision lineage) and the SAME
        # publicly_available_at: a genuine tie for "current" under
        # RESEARCH_AS_OF, which Phase 1 refuses to break arbitrarily.
        observations.add(
            make_fact_observation(
                "OBS-Q1-REV-A", "REVENUE", "COMPANY-1", 100.0,
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
                source_id="DOC-Q1-REV-A", claim_id="CLAIM-Q1-REVENUE",
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-Q1-REV-B", "REVENUE", "COMPANY-1", 105.0,
                effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
                ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
                source_id="DOC-Q1-REV-B", claim_id="CLAIM-Q1-REVENUE",
            )
        )

        with self.assertRaises(AmbiguousRevisionError):
            bundle["engine"].evaluate(
                company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
                change_family=ChangeFamily.DEMAND, as_of=utc(2025, 4, 2),
            )


if __name__ == "__main__":
    unittest.main()
