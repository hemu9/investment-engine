"""Fix 2 (independent review, round 3): equal-valued corroborating claims
spanning a metric-definition/unit change must not have the comparability
outcome depend on which observation_id happens to sort first. Every
contributing claim's own definition must be checked, not just one
"representative" claim's."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import ChangeFamily, ComparabilityStatus, MaterialityStatus
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _build(bundle, *, current_obs_ids, current_publicly_available_ats, document_order, observation_order):
    """Builds: REVENUE redefined between 2025-04-15 and 2025-07-01. A clean
    baseline period Q1 (single OLD-definition claim, value 100). A current
    period Q2 whose TWO corroborating claims (same reported value, 100000)
    straddle the redefinition — one dated before it (still OLD), one dated
    after (NEW)."""
    documents = bundle["documents"]
    observations = bundle["observations"]
    add_definition(bundle["definitions"], "REVENUE", unit="USD_MILLIONS", publicly_available_at=utc(2025, 1, 1))
    add_definition(bundle["definitions"], "REVENUE", unit="USD_THOUSANDS", publicly_available_at=utc(2025, 5, 1))

    doc_specs = {
        "Q1": (utc(2025, 4, 1), "DOC-Q1"),
        current_obs_ids[0]: (current_publicly_available_ats[0], f"DOC-{current_obs_ids[0]}"),
        current_obs_ids[1]: (current_publicly_available_ats[1], f"DOC-{current_obs_ids[1]}"),
    }
    for key in document_order:
        available_at, doc_id = doc_specs[key]
        documents.add(
            make_document(
                doc_id, f"filing {doc_id}", publicly_available_at=available_at,
                ingested_at=available_at, recorded_at=available_at,
            )
        )

    obs_specs = {
        "Q1": ("Q1", utc(2025, 3, 31), 100.0, utc(2025, 4, 1)),
        current_obs_ids[0]: (
            current_obs_ids[0], utc(2025, 6, 30), 100000.0, current_publicly_available_ats[0]
        ),
        current_obs_ids[1]: (
            current_obs_ids[1], utc(2025, 6, 30), 100000.0, current_publicly_available_ats[1]
        ),
    }
    for key in observation_order:
        obs_id, effective_at, value, available_at = obs_specs[key]
        doc_id = doc_specs[key][1]
        observations.add(
            make_fact_observation(
                obs_id, "REVENUE", "COMPANY-1", value,
                effective_at=effective_at, publicly_available_at=available_at,
                ingested_at=available_at, recorded_at=available_at, source_id=doc_id,
            )
        )


class CurrentPeriodStraddlingADefinitionChangeTests(unittest.TestCase):
    def test_current_period_spanning_a_definition_change_is_not_comparable_regardless_of_id_order(self) -> None:
        # observation_id "OBS-Q2-A" sorts BEFORE "OBS-Q2-B": under the old,
        # buggy "pick group[0] by observation_id" logic, whichever of these
        # two claims happens to sort first determines which definition
        # "wins". Here "A" is the OLD-definition claim.
        bundle = new_engine_bundle()
        _build(
            bundle,
            current_obs_ids=("OBS-Q2-A", "OBS-Q2-B"),
            current_publicly_available_ats=(utc(2025, 4, 15), utc(2025, 7, 1)),
            document_order=["Q1", "OBS-Q2-A", "OBS-Q2-B"],
            observation_order=["Q1", "OBS-Q2-A", "OBS-Q2-B"],
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertEqual(candidate.materiality_status, MaterialityStatus.NOT_COMPARABLE)
        self.assertIsNone(candidate.current_state)
        self.assertIsNone(candidate.magnitude)
        self.assertEqual(candidate.primary_source_ids, ("DOC-OBS-Q2-A", "DOC-OBS-Q2-B"))

    def test_renaming_ids_so_the_new_definition_claim_sorts_first_does_not_change_the_outcome(self) -> None:
        # Same substance, but the NEW-definition claim now has the
        # alphabetically-first observation_id ("OBS-Q2-A" is now the
        # post-change claim, reversed from the test above).
        bundle = new_engine_bundle()
        _build(
            bundle,
            current_obs_ids=("OBS-Q2-A", "OBS-Q2-B"),
            # Swap which publicly_available_at each id gets: "A" is now
            # the POST-change (NEW definition) claim, "B" is PRE-change.
            current_publicly_available_ats=(utc(2025, 7, 1), utc(2025, 4, 15)),
            document_order=["Q1", "OBS-Q2-A", "OBS-Q2-B"],
            observation_order=["Q1", "OBS-Q2-A", "OBS-Q2-B"],
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertIsNone(candidate.current_state)
        self.assertIsNone(candidate.magnitude)

    def test_reversed_insertion_order_does_not_change_the_outcome(self) -> None:
        bundle = new_engine_bundle()
        _build(
            bundle,
            current_obs_ids=("OBS-Q2-A", "OBS-Q2-B"),
            current_publicly_available_ats=(utc(2025, 4, 15), utc(2025, 7, 1)),
            document_order=["OBS-Q2-B", "OBS-Q2-A", "Q1"],
            observation_order=["OBS-Q2-B", "OBS-Q2-A", "Q1"],
        )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.NOT_COMPARABLE)
        self.assertIsNone(candidate.current_state)


class BaselinePeriodStraddlingADefinitionChangeTests(unittest.TestCase):
    def test_a_baseline_periods_own_internal_definition_split_excludes_it_regardless_of_id_order(self) -> None:
        bundle = new_engine_bundle()
        documents = bundle["documents"]
        observations = bundle["observations"]
        add_definition(bundle["definitions"], "REVENUE", unit="USD_MILLIONS", publicly_available_at=utc(2025, 1, 1))
        add_definition(bundle["definitions"], "REVENUE", unit="USD_THOUSANDS", publicly_available_at=utc(2025, 5, 1))

        # Current period: single clean claim under the NEW definition.
        documents.add(
            make_document(
                "DOC-CURR", "curr filing", publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1),
            )
        )
        observations.add(
            make_fact_observation(
                "OBS-CURR", "REVENUE", "COMPANY-1", 200000.0,
                effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 7, 1),
                ingested_at=utc(2025, 7, 1), recorded_at=utc(2025, 7, 1), source_id="DOC-CURR",
            )
        )
        # Baseline (prior) period: two corroborating claims (agreeing
        # value) that straddle the SAME redefinition internally.
        for obs_id, available_at in (("OBS-PREV-Z", utc(2025, 4, 15)), ("OBS-PREV-A", utc(2025, 7, 1))):
            doc_id = f"DOC-{obs_id}"
            documents.add(
                make_document(
                    doc_id, f"filing {doc_id}", publicly_available_at=available_at,
                    ingested_at=available_at, recorded_at=available_at,
                )
            )
            observations.add(
                make_fact_observation(
                    obs_id, "REVENUE", "COMPANY-1", 100000.0,
                    effective_at=utc(2025, 3, 31), publicly_available_at=available_at,
                    ingested_at=available_at, recorded_at=available_at, source_id=doc_id,
                )
            )

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertIsNone(candidate.prior_state)
        self.assertIsNotNone(candidate.current_state)
        self.assertEqual(len(candidate.excluded_prior_periods), 1)
        excluded = candidate.excluded_prior_periods[0]
        self.assertEqual(excluded.reason, "INCONSISTENT_DEFINITION_WITHIN_PERIOD")
        self.assertEqual(excluded.observation_ids, ("OBS-PREV-A", "OBS-PREV-Z"))


if __name__ == "__main__":
    unittest.main()
