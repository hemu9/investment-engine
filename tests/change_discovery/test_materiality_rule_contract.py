"""Fix 3 (independent review round 2): a materiality_rule's return value
must be validated. A string, None, or any non-MaterialityStatus value is a
contract violation, and must be rejected before anything is stored."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import ChangeFamily, MaterialityRuleContractError
from tests.change_discovery.fixtures import add_definition, new_engine_bundle, utc
from tests.point_in_time.fixtures import make_document, make_fact_observation


def _seed_two_comparable_quarters(bundle) -> None:
    documents = bundle["documents"]
    observations = bundle["observations"]
    add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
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


class MaterialityRuleReturnValueValidationTests(unittest.TestCase):
    def test_a_string_return_value_is_rejected_and_nothing_is_stored(self) -> None:
        bundle = new_engine_bundle(materiality_rule=lambda inputs: "MATERIAL")
        _seed_two_comparable_quarters(bundle)

        with self.assertRaises(MaterialityRuleContractError):
            bundle["engine"].evaluate(
                company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
                change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            )

        self.assertEqual(bundle["candidates"].for_company("COMPANY-1"), ())
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())

    def test_a_none_return_value_is_rejected_and_nothing_is_stored(self) -> None:
        bundle = new_engine_bundle(materiality_rule=lambda inputs: None)
        _seed_two_comparable_quarters(bundle)

        with self.assertRaises(MaterialityRuleContractError):
            bundle["engine"].evaluate(
                company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
                change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            )

        self.assertEqual(bundle["candidates"].for_company("COMPANY-1"), ())
        self.assertEqual(bundle["rejections"].for_company("COMPANY-1"), ())

    def test_an_arbitrary_object_return_value_is_rejected(self) -> None:
        bundle = new_engine_bundle(materiality_rule=lambda inputs: 1)
        _seed_two_comparable_quarters(bundle)

        with self.assertRaises(MaterialityRuleContractError):
            bundle["engine"].evaluate(
                company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE",
                change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 2),
            )


if __name__ == "__main__":
    unittest.main()
