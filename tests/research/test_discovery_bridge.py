"""Tests for `research.discovery_bridge`, per
docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md.
"""

from __future__ import annotations

import unittest

from investment_engine.change_discovery.enums import CandidateStatus
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.research.claims import EvidenceReference
from investment_engine.research.discovery_bridge import (
    bridge_change_candidate_to_evidence,
    bridge_open_world_lead_to_evidence,
)
from investment_engine.research.errors import DiscoveryBridgeValidationError
from tests.research.fixtures_discovery_bridge import make_change_candidate, make_document, make_lead, new_bridge_bundle, utc

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _simple_extraction_fn(raw):
    return {
        "facts": [
            {"claim_text": "Backlog grew materially in the quarter.", "claim_type": "BACKLOG_GROWTH"},
        ],
        "inferences": [],
        "unknowns": [],
        "contradicting_evidence": [],
        "source_ids": [],
        "confidence": 0.8,
    }


class ChangeCandidatePathTests(unittest.TestCase):
    def test_promoted_candidate_produces_real_claims_via_extraction(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "Backlog grew 20% QoQ.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        candidate = make_change_candidate(bundle, "CAND-1", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 2))

        results = bridge_change_candidate_to_evidence(
            candidate, documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(len(results[0].claims), 1)
        claim = results[0].claims[0]
        self.assertEqual(claim.company_id, "COMPANY-1")
        self.assertEqual(claim.security_id, "SEC-1")
        self.assertIs(bundle["claims"].get(claim.claim_id), claim)

    def test_trigger_source_documents_are_resolved_correctly(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        doc_a = make_document("DOC-A", "Primary evidence A.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        doc_b = make_document("DOC-B", "Primary evidence B.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        doc_secondary = make_document("DOC-SEC", "Secondary evidence.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        for d in (doc_a, doc_b, doc_secondary):
            bundle["documents"].add(d)
        candidate = make_change_candidate(
            bundle, "CAND-1", primary_source_ids=("DOC-A", "DOC-B"), secondary_source_ids=("DOC-SEC",),
            evaluation_as_of=utc(2025, 1, 2),
        )

        primary_only = bridge_change_candidate_to_evidence(
            candidate, documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )
        self.assertEqual(len(primary_only), 2)

        bundle2 = new_bridge_bundle(_simple_extraction_fn)
        for d in (doc_a, doc_b, doc_secondary):
            bundle2["documents"].add(d)
        candidate2 = make_change_candidate(
            bundle2, "CAND-2", primary_source_ids=("DOC-A", "DOC-B"), secondary_source_ids=("DOC-SEC",),
            evaluation_as_of=utc(2025, 1, 2),
        )
        with_secondary = bridge_change_candidate_to_evidence(
            candidate2, documents=bundle2["documents"], extractor=bundle2["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R2", methodology_version="methodology_v2.4",
            include_secondary_sources=True, **_MODEL_KWARGS,
        )
        self.assertEqual(len(with_secondary), 3)

    def test_change_candidate_provenance_is_preserved_on_resulting_claims(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "Backlog grew 20% QoQ.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        candidate = make_change_candidate(bundle, "CAND-1", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 2))

        results = bridge_change_candidate_to_evidence(
            candidate, documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )

        claim = results[0].claims[0]
        self.assertEqual(claim.change_candidate_id, "CAND-1")
        self.assertIsNone(claim.open_world_discovery_lead_id)

    def test_non_promoted_candidate_is_rejected(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "Backlog grew 20% QoQ.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        pending = make_change_candidate(
            bundle, "CAND-PENDING", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 2),
            status=CandidateStatus.PENDING,
        )
        rejected = make_change_candidate(
            bundle, "CAND-REJECTED", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 2),
            status=CandidateStatus.REJECTED, rejection_reason="No corroborating source.",
        )

        for candidate in (pending, rejected):
            with self.assertRaises(DiscoveryBridgeValidationError):
                bridge_change_candidate_to_evidence(
                    candidate, documents=bundle["documents"], extractor=bundle["extractor"],
                    as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
                    **_MODEL_KWARGS,
                )

    def test_missing_named_source_document_is_rejected(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        candidate = make_change_candidate(bundle, "CAND-1", primary_source_ids=("DOES-NOT-EXIST",), evaluation_as_of=utc(2025, 1, 2))
        with self.assertRaises(ProvenanceError):
            bridge_change_candidate_to_evidence(
                candidate, documents=bundle["documents"], extractor=bundle["extractor"],
                as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
                **_MODEL_KWARGS,
            )

    def test_as_of_before_evaluation_as_of_is_rejected(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "Backlog grew 20% QoQ.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        candidate = make_change_candidate(bundle, "CAND-1", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 5))
        with self.assertRaises(DiscoveryBridgeValidationError):
            bridge_change_candidate_to_evidence(
                candidate, documents=bundle["documents"], extractor=bundle["extractor"],
                as_of=utc(2025, 1, 1), extracted_at=utc(2025, 1, 1), run_id="R1", methodology_version="methodology_v2.4",
                **_MODEL_KWARGS,
            )

    def test_pit_invalid_document_not_yet_public_is_excluded_by_the_existing_extractor_check(self) -> None:
        # The bridge itself only checks as_of against the CANDIDATE's own
        # evaluation_as_of; a per-document publicly_available_at check
        # remains EvidenceExtractor.extract()'s own, unmodified job.
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "Backlog grew 20% QoQ.", publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1))
        bundle["documents"].add(document)
        candidate = make_change_candidate(bundle, "CAND-1", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 2))
        from investment_engine.research.errors import ResearchExtractionValidationError

        with self.assertRaises(ResearchExtractionValidationError):
            bridge_change_candidate_to_evidence(
                candidate, documents=bundle["documents"], extractor=bundle["extractor"],
                as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
                **_MODEL_KWARGS,
            )


class OpenWorldLeadPathTests(unittest.TestCase):
    def test_lead_with_explicit_human_identity_produces_real_claims_via_extraction(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "A new workload was deployed.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        lead = make_lead(bundle, "LEAD-1", supporting_evidence=(EvidenceReference(source_id="DOC-1"),), publicly_available_at=utc(2025, 1, 1))

        results = bridge_open_world_lead_to_evidence(
            lead, company_id="ACME", security_id="ACME", documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R2", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )

        self.assertEqual(len(results), 1)
        claim = results[0].claims[0]
        self.assertEqual(claim.company_id, "ACME")
        self.assertEqual(claim.security_id, "ACME")

    def test_open_world_provenance_is_preserved_through_the_new_field(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "A new workload was deployed.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        lead = make_lead(bundle, "LEAD-1", supporting_evidence=(EvidenceReference(source_id="DOC-1"),), publicly_available_at=utc(2025, 1, 1))

        results = bridge_open_world_lead_to_evidence(
            lead, company_id="ACME", security_id=None, documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R2", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )

        claim = results[0].claims[0]
        self.assertEqual(claim.open_world_discovery_lead_id, "LEAD-1")
        self.assertIsNone(claim.change_candidate_id)

    def test_missing_required_human_company_id_is_rejected(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "A new workload was deployed.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        lead = make_lead(bundle, "LEAD-1", supporting_evidence=(EvidenceReference(source_id="DOC-1"),), publicly_available_at=utc(2025, 1, 1))

        for blank in (None, "", "   "):
            with self.assertRaises(DiscoveryBridgeValidationError):
                bridge_open_world_lead_to_evidence(
                    lead, company_id=blank, security_id=None, documents=bundle["documents"], extractor=bundle["extractor"],
                    as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R2", methodology_version="methodology_v2.4",
                    **_MODEL_KWARGS,
                )

    def test_no_automatic_entity_inference_from_the_leads_own_fields(self) -> None:
        # The lead ALREADY carries a company_id/security_id of its own --
        # the bridge must use ONLY the explicit call-site arguments, never
        # silently prefer or fall back to the lead's own stored values.
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "A new workload was deployed.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        lead = make_lead(
            bundle, "LEAD-1", company_id="LEAD-OWN-COMPANY", security_id="LEAD-OWN-SEC",
            supporting_evidence=(EvidenceReference(source_id="DOC-1"),), publicly_available_at=utc(2025, 1, 1),
        )

        results = bridge_open_world_lead_to_evidence(
            lead, company_id="EXPLICIT-COMPANY", security_id="EXPLICIT-SEC",
            documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R2", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )

        claim = results[0].claims[0]
        self.assertEqual(claim.company_id, "EXPLICIT-COMPANY")
        self.assertEqual(claim.security_id, "EXPLICIT-SEC")
        self.assertNotEqual(claim.company_id, lead.company_id)
        self.assertNotEqual(claim.security_id, lead.security_id)

    def test_missing_named_source_document_is_rejected(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-REAL", "Real evidence.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        # A lead may cite real evidence at construction time; simulate a
        # dangling reference the bridge must still catch by resolving a
        # lead whose own repository validation already guarantees
        # existence -- so this test instead exercises a document that
        # existed at lead-construction time but drop it from a FRESH
        # documents repository handed to the bridge call, proving the
        # bridge resolves against whatever repository the caller passes,
        # not an implicit one.
        lead = make_lead(bundle, "LEAD-1", supporting_evidence=(EvidenceReference(source_id="DOC-REAL"),), publicly_available_at=utc(2025, 1, 1))
        from investment_engine.point_in_time.documents import InMemorySourceDocumentRepository

        empty_documents = InMemorySourceDocumentRepository()
        with self.assertRaises(ProvenanceError):
            bridge_open_world_lead_to_evidence(
                lead, company_id="ACME", security_id=None, documents=empty_documents, extractor=bundle["extractor"],
                as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R2", methodology_version="methodology_v2.4",
                **_MODEL_KWARGS,
            )

    def test_as_of_before_lead_publicly_available_at_is_rejected(self) -> None:
        bundle = new_bridge_bundle(_simple_extraction_fn)
        document = make_document("DOC-1", "A new workload was deployed.", publicly_available_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1))
        bundle["documents"].add(document)
        lead = make_lead(bundle, "LEAD-1", supporting_evidence=(EvidenceReference(source_id="DOC-1"),), publicly_available_at=utc(2025, 6, 1))
        with self.assertRaises(DiscoveryBridgeValidationError):
            bridge_open_world_lead_to_evidence(
                lead, company_id="ACME", security_id=None, documents=bundle["documents"], extractor=bundle["extractor"],
                as_of=utc(2025, 1, 1), extracted_at=utc(2025, 1, 1), run_id="R2", methodology_version="methodology_v2.4",
                **_MODEL_KWARGS,
            )


class UnknownAndRejectionPreservationTests(unittest.TestCase):
    def test_unknowns_and_rejected_items_are_preserved_not_filtered(self) -> None:
        def extraction_fn_with_unknowns_and_rejections(raw):
            return {
                "facts": [
                    {"claim_text": "Valid fact.", "claim_type": "REVENUE"},
                    {"claim_type": "MISSING_TEXT_FIELD"},  # malformed -> rejected item, not silently dropped
                ],
                "inferences": [],
                "unknowns": ["Unclear whether this is a one-time event."],
                "contradicting_evidence": [],
                "source_ids": [],
                "confidence": 0.5,
            }

        bundle = new_bridge_bundle(extraction_fn_with_unknowns_and_rejections)
        document = make_document("DOC-1", "Some evidence.", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
        bundle["documents"].add(document)
        candidate = make_change_candidate(bundle, "CAND-1", primary_source_ids=("DOC-1",), evaluation_as_of=utc(2025, 1, 2))

        results = bridge_change_candidate_to_evidence(
            candidate, documents=bundle["documents"], extractor=bundle["extractor"],
            as_of=utc(2025, 1, 3), extracted_at=utc(2025, 1, 3), run_id="R1", methodology_version="methodology_v2.4",
            **_MODEL_KWARGS,
        )

        result = results[0]
        self.assertEqual(len(result.claims), 1)
        self.assertEqual(len(result.rejected_items), 1)
        self.assertEqual(result.unknowns, ("Unclear whether this is a one-time event.",))


class BoundaryTests(unittest.TestCase):
    def test_discovery_bridge_module_introduces_no_forbidden_dependency(self) -> None:
        # Inspects actual import statements (via ast), not raw text -- the
        # module's own docstring legitimately NAMES AnalysisTask/
        # CognitionAssignment/etc. to explain what was deliberately left
        # out, which a substring-on-the-whole-file check would wrongly
        # flag. What actually matters is that none of these is ever
        # imported or used as a real dependency.
        import ast

        import investment_engine.research.discovery_bridge as module

        with open(module.__file__, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=module.__file__)

        imported_modules = set()
        imported_names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module)
                imported_names.update(alias.name for alias in node.names)

        forbidden_names = {"AnalysisTask", "CognitionAssignment", "AttentionQueue"}
        self.assertFalse(forbidden_names & imported_names, f"forbidden names imported: {forbidden_names & imported_names}")

        forbidden_module_fragments = ("portfolio", "trading", "scheduler", "sched", "threading", "asyncio", "cron")
        for imported_module in imported_modules:
            for fragment in forbidden_module_fragments:
                self.assertNotIn(
                    fragment, imported_module.lower(),
                    msg=f"discovery_bridge.py imports {imported_module!r}, which looks like a forbidden dependency",
                )

        # Also confirm no top-level module attribute (a real, usable
        # symbol) accidentally exposes any of the forbidden names.
        self.assertFalse(forbidden_names & set(dir(module)))

    def test_discovery_bridge_is_not_exported_from_research_top_level(self) -> None:
        import investment_engine.research as research_pkg

        self.assertNotIn("bridge_change_candidate_to_evidence", dir(research_pkg))
        self.assertNotIn("bridge_open_world_lead_to_evidence", dir(research_pkg))


if __name__ == "__main__":
    unittest.main()
