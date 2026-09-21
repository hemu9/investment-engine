"""Tests for `MispricingState`/`resolve_mispricing_state`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §10.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.forecasts.mispricing import MispricingState, resolve_mispricing_state
from investment_engine.repricing.enums import ValuationConsensusStatus
from investment_engine.research.expectations import ExpectationsInterpretation


def _utc(*args) -> dt.datetime:
    return dt.datetime(*args, tzinfo=dt.timezone.utc)


def _interpretation(**overrides) -> ExpectationsInterpretation:
    defaults = dict(
        interpretation_id="EI-1", run_id="r", methodology_version="methodology_v2.2",
        expectations_gap_id="GAP-1", company_id="COMPANY-1", security_id="SEC-1",
        interpretation_text="Interpretation.",
        identifiability_status=IdentifiabilityStatus.PARTIALLY_IDENTIFIED,
        model_applicability=ModelApplicabilityStatus.APPLICABLE,
        consensus_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
        business_evidence_claim_ids=(), evidence_against_interpretation=(), supporting_causal_edge_ids=(),
        causal_analysis_id=None, unknowns=(), falsifier=None, confidence=None, potential_mismatch_note=None,
        as_of_time=_utc(2025, 1, 1), detected_at=_utc(2025, 1, 1), ingested_at=_utc(2025, 1, 1), recorded_at=_utc(2025, 1, 1),
    )
    defaults.update(overrides)
    return ExpectationsInterpretation(**defaults)


class NotAssessedTests(unittest.TestCase):
    def test_no_interpretation_at_all_is_not_assessed(self) -> None:
        self.assertEqual(resolve_mispricing_state(None), MispricingState.NOT_ASSESSED)

    def test_model_inapplicable_is_not_assessed(self) -> None:
        interpretation = _interpretation(
            identifiability_status=None, model_applicability=ModelApplicabilityStatus.INAPPLICABLE,
        )
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.NOT_ASSESSED)

    def test_applicability_not_assessed_is_not_assessed(self) -> None:
        interpretation = _interpretation(
            identifiability_status=None, model_applicability=ModelApplicabilityStatus.NOT_ASSESSED,
        )
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.NOT_ASSESSED)

    def test_identifiability_none_is_not_assessed(self) -> None:
        interpretation = _interpretation(identifiability_status=None, model_applicability=None)
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.NOT_ASSESSED)


class UnderidentifiedTests(unittest.TestCase):
    def test_underidentified_status_is_underidentified_regardless_of_applicability(self) -> None:
        interpretation = _interpretation(
            identifiability_status=IdentifiabilityStatus.UNDERIDENTIFIED,
            model_applicability=ModelApplicabilityStatus.APPLICABLE,
        )
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.UNDERIDENTIFIED)

    def test_underidentified_status_with_inapplicable_model_is_still_underidentified(self) -> None:
        # identifiability_status is the more specific, dedicated fact --
        # it must not be shadowed by a coincidentally-inapplicable model
        # flag collapsing this into the generic NOT_ASSESSED bucket.
        interpretation = _interpretation(
            identifiability_status=IdentifiabilityStatus.UNDERIDENTIFIED,
            model_applicability=ModelApplicabilityStatus.INAPPLICABLE,
        )
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.UNDERIDENTIFIED)


class AppearsPricedInTests(unittest.TestCase):
    def test_meaningful_expectation_with_no_mismatch_note_is_priced_in(self) -> None:
        interpretation = _interpretation(
            identifiability_status=IdentifiabilityStatus.PARTIALLY_IDENTIFIED,
            model_applicability=ModelApplicabilityStatus.APPLICABLE,
            potential_mismatch_note=None,
        )
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.APPEARS_PRICED_IN)


class AppearsMispricedTests(unittest.TestCase):
    def test_meaningful_expectation_with_mismatch_note_is_mispriced(self) -> None:
        interpretation = _interpretation(
            identifiability_status=IdentifiabilityStatus.PARTIALLY_IDENTIFIED,
            model_applicability=ModelApplicabilityStatus.APPLICABLE,
            business_evidence_claim_ids=("CLAIM-1",),
            potential_mismatch_note="Implied growth far exceeds any validated business-side evidence.",
        )
        self.assertEqual(resolve_mispricing_state(interpretation), MispricingState.APPEARS_MISPRICED)


if __name__ == "__main__":
    unittest.main()
