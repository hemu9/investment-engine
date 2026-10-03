"""The source-type -> evidence-tier map (docs/ENGINE_SPEC.md §9; Corpus V2
-003 RFC §3). `source_type` stays the precise provenance label; evidence
quality is derived from it through this explicit table, never assumed."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery.enums import EvidenceQuality
from investment_engine.change_discovery.materiality import evidence_quality_for_source_type


class SourceTypeEvidenceTierTests(unittest.TestCase):
    def test_the_precise_results_release_and_xbrl_labels_are_high(self) -> None:
        for source_type in ("SEC_8K_ITEM_2_02_EXHIBIT", "IR_EARNINGS_RELEASE", "SEC_XBRL_FILING"):
            with self.subTest(source_type=source_type):
                self.assertIs(evidence_quality_for_source_type(source_type), EvidenceQuality.HIGH)

    def test_role_less_legacy_labels_are_not_upgraded(self) -> None:
        # A generic EDGAR exhibit or press release can be a contract, a consent or a
        # third-party opinion: its §9 category cannot be determined from the label.
        for source_type in ("SEC_EXHIBIT", "IR_RELEASE", "SOMETHING_UNLISTED"):
            with self.subTest(source_type=source_type):
                self.assertIs(evidence_quality_for_source_type(source_type), EvidenceQuality.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
