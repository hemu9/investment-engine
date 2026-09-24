"""Tests for `extract_state_inception_leads` (the one narrow V1
producer), per docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §12/§16 Slice A.
Uses deterministic stub semantic_fn responses -- no real LLM call --
matching this codebase's existing analyst-role testing pattern (e.g.
`tests/underwriting/fixtures.py`'s own no-op comparator stub).
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.open_world_discovery import extract_state_inception_leads
from investment_engine.open_world_discovery.state_inception import StateInceptionExtractionInputs
from tests.open_world_discovery.fixtures import make_chunk, make_document, new_open_world_bundle, utc

_RUN_KWARGS = dict(
    run_id="fixture-run", methodology_version="methodology_v2.4",
    model_name="test-llm", model_version="v1", prompt_version="p1",
)


def _add_document(bundle, document_version_id="DOC-1", *, as_of=None, source_type="EARNINGS_RELEASE"):
    as_of = as_of or utc(2026, 1, 1)
    document = make_document(
        document_version_id, "Some source text.", publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of,
        source_type=source_type,
    )
    bundle["documents"].add(document)
    return document


class OneObservationSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {"leads": [{"claimed_state": "A new, persistent usage pattern was observed."}]}


class TwoDistinctObservationsSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {
            "leads": [
                {"claimed_state": "A new usage pattern was observed."},
                {"claimed_state": "A separate new supplier relationship was described."},
            ]
        }


class NoObservationsSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {"leads": []}


class SpeculationWithoutClaimedStateSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        # Malformed item (missing claimed_state) alongside a bare string --
        # neither is a well-formed candidate and neither should be persisted.
        return {"leads": [{"note": "just some speculation, no real claim"}, "free text, not even a dict"]}


class KnownCompanySecuritySemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {"leads": [{"claimed_state": "A new workload was observed.", "company_id": "COMPANY-9", "security_id": "SEC-9"}]}


class BlankCompanySecuritySemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {"leads": [{"claimed_state": "A new workload was observed.", "company_id": "   ", "security_id": None}]}


class PropagationSpeculatingSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {
            "leads": [
                {
                    "claimed_state": "A new workload was observed.",
                    "expected_return": 0.5,
                    "portfolio_action": "BUY",
                    "confidence": 0.9,
                    "who_benefits": "COMPANY-CHIPMAKER-1",
                }
            ]
        }


class MalformedTopLevelSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return "not a dict at all"


class ChunkNamingSemanticFn:
    def __init__(self, chunk_id: str) -> None:
        self._chunk_id = chunk_id

    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {"leads": [{"claimed_state": "A chunk-grounded observation.", "chunk_id": self._chunk_id}]}


class InventedChunkIdSemanticFn:
    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {"leads": [{"claimed_state": "An observation citing a made-up chunk id.", "chunk_id": "INVENTED-NOT-REAL"}]}


class ProducerHappyPathTests(unittest.TestCase):
    def test_one_clear_observation_produces_one_lead(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(len(leads), 1)
        self.assertEqual(leads[0].claimed_state, "A new, persistent usage pattern was observed.")

    def test_multiple_distinct_observations_produce_multiple_leads(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=TwoDistinctObservationsSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(len(leads), 2)
        self.assertEqual({lead.claimed_state for lead in leads}, {
            "A new usage pattern was observed.", "A separate new supplier relationship was described.",
        })

    def test_ordinary_known_metric_movement_only_produces_zero_leads(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=NoObservationsSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(leads, ())

    def test_speculation_without_a_well_formed_claim_produces_no_persisted_lead(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=SpeculationWithoutClaimedStateSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(leads, ())

    def test_every_produced_lead_has_a_real_evidence_reference(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(len(leads[0].supporting_evidence), 1)
        self.assertEqual(leads[0].primary_evidence.source_id, document.document_version_id)

    def test_known_company_and_security_are_captured(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=KnownCompanySecuritySemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(leads[0].company_id, "COMPANY-9")
        self.assertEqual(leads[0].security_id, "SEC-9")

    def test_absent_company_and_security_default_to_none(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertIsNone(leads[0].company_id)
        self.assertIsNone(leads[0].security_id)

    def test_blank_company_and_security_strings_are_normalized_to_none(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=BlankCompanySecuritySemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertIsNone(leads[0].company_id)
        self.assertIsNone(leads[0].security_id)

    def test_named_real_chunk_is_used_as_the_evidence_anchor(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        chunk = make_chunk(bundle, "CHUNK-1", document_version_id=document.document_version_id, publicly_available_at=utc(2026, 1, 1))
        leads = extract_state_inception_leads(
            document, chunks=(chunk,), semantic_fn=ChunkNamingSemanticFn(chunk.chunk_id),
            recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(leads[0].primary_evidence.source_chunk_id, chunk.chunk_id)

    def test_invented_chunk_id_is_never_trusted_falls_back_to_whole_document(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, chunks=(), semantic_fn=InventedChunkIdSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertIsNone(leads[0].primary_evidence.source_chunk_id)
        self.assertEqual(leads[0].primary_evidence.source_id, document.document_version_id)

    def test_malformed_top_level_response_raises(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        with self.assertRaises(ValueError):
            extract_state_inception_leads(
                document, semantic_fn=MalformedTopLevelSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
            )

    def test_no_propagation_or_portfolio_conclusion_is_persisted_even_if_the_model_proposes_one(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, semantic_fn=PropagationSpeculatingSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(len(leads), 1)
        lead = leads[0]
        for forbidden in (
            "expected_return", "portfolio_action", "confidence", "who_benefits",
            "hypothesized_propagation", "candidate_exposed_entities", "validation_status",
        ):
            self.assertFalse(hasattr(lead, forbidden))


class ProducerPITTests(unittest.TestCase):
    def test_lead_publicly_available_at_matches_document(self) -> None:
        bundle = new_open_world_bundle()
        as_of = utc(2026, 3, 1)
        document = _add_document(bundle, as_of=as_of)
        leads = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=as_of + dt.timedelta(days=1), **_RUN_KWARGS,
        )
        self.assertEqual(leads[0].publicly_available_at, as_of)

    def test_no_hidden_current_time_recorded_at_is_exactly_the_caller_supplied_value(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        supplied = utc(2026, 5, 5)
        leads = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=supplied, **_RUN_KWARGS,
        )
        self.assertEqual(leads[0].recorded_at, supplied)
        self.assertEqual(leads[0].ingested_at, supplied)


class ProducerReplayTests(unittest.TestCase):
    def test_replaying_the_same_source_produces_the_same_deterministic_lead_ids(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        first = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        second = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(first[0].open_world_discovery_lead_id, second[0].open_world_discovery_lead_id)

    def test_replaying_the_same_source_and_persisting_both_batches_is_rejected_on_the_second(self) -> None:
        # The producer itself is a pure function and may always be re-called
        # safely; idempotency is enforced at the repository boundary
        # (design doc §8/§E), exercised here end to end.
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        first_batch = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        for lead in first_batch:
            bundle["leads"].add(lead)

        second_batch = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        with self.assertRaises(ValueError):
            for lead in second_batch:
                bundle["leads"].add(lead)


class ProducerBoundaryTests(unittest.TestCase):
    """Confirms no forbidden object is actually IMPORTED/bound anywhere in
    this package's production modules -- checks real module attributes
    (what is actually usable/callable), not raw source text, since a
    docstring may legitimately NAME a component as design precedent
    (e.g. "mirrors how HumanDecision reviews a ThesisVersion") without
    that being a dependency at all."""

    def test_no_forbidden_component_is_importable_from_the_package_modules(self) -> None:
        import investment_engine.open_world_discovery.lead as lead_module
        import investment_engine.open_world_discovery.state_inception as state_inception_module

        forbidden = (
            "ChangeDiscoveryEngine", "ThesisWatchPromotionIntegration", "CausalAnalyst",
            "AnalysisTask", "CognitionAssignment", "AttentionQueue", "PortfolioSnapshot", "HumanDecision",
        )
        for module in (lead_module, state_inception_module):
            for name in forbidden:
                self.assertFalse(hasattr(module, name), f"{name!r} unexpectedly importable from {module.__name__!r}")


if __name__ == "__main__":
    unittest.main()
