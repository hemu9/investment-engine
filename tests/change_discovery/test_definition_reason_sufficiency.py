"""Round 4 (independent review): does the existing ComparabilityStatus
plus ExcludedPriorPeriod.reason vocabulary already distinguish
DEFINITION_UNKNOWN (neither period has a registered metric definition, so
compatibility cannot be determined either way) from DEFINITION_MISMATCH
(both periods have a registered definition, and they provably differ)?

Decision: yes. `_definition_compatibility()` in discovery_engine.py
already resolves to one of three outcomes, and the baseline-scan's
blocking-reason mapping already sends them to two DIFFERENT top-level
ComparabilityStatus values:

    DEFINITION_UNKNOWN  -> ComparabilityStatus.UNKNOWN          ("we don't
                            know whether this changed")
    DEFINITION_MISMATCH -> ComparabilityStatus.NOT_COMPARABLE   ("we know
                            it changed methodology")

This mirrors docs/ENGINE_SPEC.md §3.3's own distinction between UNKNOWN
(a legitimate "we don't know") and NOT_COMPARABLE (a legitimate "we know,
and it's not comparable") — the two canonical states are not synonyms, and
Phase 2 does not collapse them. `ExcludedPriorPeriod.reason` additionally
preserves the exact, finer-grained cause as an auditable string alongside
the observation IDs involved, which is more detail than the top-level
enum needs to carry — the same "coarse status field + fine-grained finding
list" pattern Phase 1 already used for DataHealthRun.status (GOOD /
DEGRADED / INVALID) vs. DataHealthFinding.condition (7 specific
conditions). No new field is introduced; this test exists to pin the
decision down as a verified regression rather than an assumption.
"""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import (
    ChangeFamily,
    ComparabilityStatus,
    MaterialityStatus,
)
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _seed_two_quarters(bundle) -> None:
    documents = bundle["documents"]
    observations = bundle["observations"]
    documents.add(
        make_document(
            "DOC-Q1", "Q1 filing", publicly_available_at=utc(2025, 4, 1),
            ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
        )
    )
    documents.add(
        make_document(
            "DOC-Q2", "Q2 filing", publicly_available_at=utc(2025, 7, 1),
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
        )
    )
    observations.add(
        make_fact_observation(
            "OBS-Q1", "REVENUE", "COMPANY-1", 100.0,
            effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 4, 1),
            ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1), source_id="DOC-Q1",
        )
    )
    observations.add(
        make_fact_observation(
            "OBS-Q2", "REVENUE", "COMPANY-1", 130.0,
            effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
            ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-Q2",
        )
    )


class DefinitionUnknownVsMismatchAreDistinguishableTests(unittest.TestCase):
    def test_definition_unknown_and_definition_mismatch_produce_different_comparability_statuses(self) -> None:
        # Scenario A: no metric definition ever registered on EITHER side
        # -> DEFINITION_UNKNOWN.
        unknown_bundle = new_engine_bundle()
        _seed_two_quarters(unknown_bundle)
        unknown_candidate = unknown_bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        # Scenario B: both sides have a REGISTERED definition, and they
        # provably differ -> DEFINITION_MISMATCH.
        mismatch_bundle = new_engine_bundle()
        add_definition(
            mismatch_bundle["definitions"], "REVENUE", unit="USD_MILLIONS",
            publicly_available_at=utc(2025, 1, 1),
        )
        add_definition(
            mismatch_bundle["definitions"], "REVENUE", unit="USD_THOUSANDS",
            publicly_available_at=utc(2025, 5, 1),
        )
        _seed_two_quarters(mismatch_bundle)
        mismatch_candidate = mismatch_bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        # Both are correctly identified at the finest grain...
        self.assertEqual(len(unknown_candidate.excluded_prior_periods), 1)
        self.assertEqual(unknown_candidate.excluded_prior_periods[0].reason, "DEFINITION_UNKNOWN")
        self.assertEqual(len(mismatch_candidate.excluded_prior_periods), 1)
        self.assertEqual(mismatch_candidate.excluded_prior_periods[0].reason, "DEFINITION_MISMATCH")

        # ...AND the top-level ComparabilityStatus/MaterialityStatus alone
        # (without reading excluded_prior_periods at all) already tells the
        # two apart: "don't know" is not conflated with "know it changed".
        self.assertEqual(unknown_candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual(unknown_candidate.materiality_status, MaterialityStatus.UNKNOWN)
        self.assertEqual(mismatch_candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertEqual(mismatch_candidate.materiality_status, MaterialityStatus.NOT_COMPARABLE)
        self.assertNotEqual(unknown_candidate.comparability_status, mismatch_candidate.comparability_status)


if __name__ == "__main__":
    unittest.main()
