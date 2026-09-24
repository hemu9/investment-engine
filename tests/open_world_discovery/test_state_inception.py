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


class TwoLeadsSameChunkSemanticFn:
    def __init__(self, chunk_id: str) -> None:
        self._chunk_id = chunk_id

    def __call__(self, inputs: StateInceptionExtractionInputs):
        return {
            "leads": [
                {"claimed_state": "Persistent autonomous-agent usage is now commercially deployed.", "chunk_id": self._chunk_id},
                {"claimed_state": "Dedicated inference capacity is now being provisioned for that workload.", "chunk_id": self._chunk_id},
            ]
        }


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
        self.assertEqual(leads[0].supporting_evidence[0].source_id, document.document_version_id)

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

    def test_one_response_with_two_distinct_leads_for_the_same_chunk_produces_both(self) -> None:
        # The exact worked example from the audit: one chunk legitimately
        # grounding two genuinely distinct state-inception observations.
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        chunk = make_chunk(bundle, "CHUNK-1", document_version_id=document.document_version_id, publicly_available_at=utc(2026, 1, 1))
        leads = extract_state_inception_leads(
            document, chunks=(chunk,), semantic_fn=TwoLeadsSameChunkSemanticFn(chunk.chunk_id),
            recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(len(leads), 2)
        self.assertEqual({lead.claimed_state for lead in leads}, {
            "Persistent autonomous-agent usage is now commercially deployed.",
            "Dedicated inference capacity is now being provisioned for that workload.",
        })
        self.assertTrue(all(lead.supporting_evidence[0].source_chunk_id == chunk.chunk_id for lead in leads))
        # Both leads persist without collision -- distinct lead ids despite
        # sharing the exact same evidence anchor.
        for lead in leads:
            bundle["leads"].add(lead)
        self.assertEqual(len({lead.open_world_discovery_lead_id for lead in leads}), 2)

    def test_named_real_chunk_is_used_as_the_evidence_anchor(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        chunk = make_chunk(bundle, "CHUNK-1", document_version_id=document.document_version_id, publicly_available_at=utc(2026, 1, 1))
        leads = extract_state_inception_leads(
            document, chunks=(chunk,), semantic_fn=ChunkNamingSemanticFn(chunk.chunk_id),
            recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertEqual(leads[0].supporting_evidence[0].source_chunk_id, chunk.chunk_id)

    def test_invented_chunk_id_is_never_trusted_falls_back_to_whole_document(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        leads = extract_state_inception_leads(
            document, chunks=(), semantic_fn=InventedChunkIdSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertIsNone(leads[0].supporting_evidence[0].source_chunk_id)
        self.assertEqual(leads[0].supporting_evidence[0].source_id, document.document_version_id)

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

    def test_replaying_under_a_different_run_id_or_recorded_at_still_collides(self) -> None:
        # run_id/recorded_at are explicitly excluded from extraction-replay
        # identity -- re-invoking under a different run_id or wall-clock
        # time is still "the same extraction."
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        first = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="run-A", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        second = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 3),
            run_id="run-B", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        self.assertEqual(first[0].open_world_discovery_lead_id, second[0].open_world_discovery_lead_id)

    def test_changing_prompt_version_produces_a_different_extraction_identity(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        original = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="fixture-run", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        reconfigured = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="fixture-run", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v1", prompt_version="p2",
        )
        self.assertNotEqual(original[0].open_world_discovery_lead_id, reconfigured[0].open_world_discovery_lead_id)
        self.assertNotEqual(original[0].input_hash, reconfigured[0].input_hash)
        # Both coexist -- neither is silently replaced.
        bundle["leads"].add(original[0])
        bundle["leads"].add(reconfigured[0])
        self.assertIsNotNone(bundle["leads"].get(original[0].open_world_discovery_lead_id))
        self.assertIsNotNone(bundle["leads"].get(reconfigured[0].open_world_discovery_lead_id))

    def test_changing_model_version_produces_a_different_extraction_identity(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        original = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="fixture-run", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        reconfigured = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="fixture-run", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v2", prompt_version="p1",
        )
        self.assertNotEqual(original[0].open_world_discovery_lead_id, reconfigured[0].open_world_discovery_lead_id)

    def test_changing_methodology_version_produces_a_different_extraction_identity(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        original = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="fixture-run", methodology_version="methodology_v2.4",
            model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        reconfigured = extract_state_inception_leads(
            document, semantic_fn=OneObservationSemanticFn(), recorded_at=utc(2026, 1, 2),
            run_id="fixture-run", methodology_version="methodology_v2.5",
            model_name="test-llm", model_version="v1", prompt_version="p1",
        )
        self.assertNotEqual(original[0].open_world_discovery_lead_id, reconfigured[0].open_world_discovery_lead_id)

    def test_cross_source_leads_describing_the_same_state_remain_separate(self) -> None:
        # No semantic/fuzzy deduplication exists -- two different documents
        # both independently surfacing an observation with IDENTICAL
        # claimed_state text remain two separate, uncollided leads.
        bundle = new_open_world_bundle()
        document_a = _add_document(bundle, "DOC-A")
        document_b = _add_document(bundle, "DOC-B")

        class _SameWordingSemanticFn:
            def __call__(self, inputs: StateInceptionExtractionInputs):
                return {"leads": [{"claimed_state": "A persistent new usage pattern was observed."}]}

        leads_a = extract_state_inception_leads(
            document_a, semantic_fn=_SameWordingSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        leads_b = extract_state_inception_leads(
            document_b, semantic_fn=_SameWordingSemanticFn(), recorded_at=utc(2026, 1, 2), **_RUN_KWARGS,
        )
        self.assertNotEqual(leads_a[0].open_world_discovery_lead_id, leads_b[0].open_world_discovery_lead_id)
        bundle["leads"].add(leads_a[0])
        bundle["leads"].add(leads_b[0])
        self.assertIsNotNone(bundle["leads"].get(leads_a[0].open_world_discovery_lead_id))
        self.assertIsNotNone(bundle["leads"].get(leads_b[0].open_world_discovery_lead_id))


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
