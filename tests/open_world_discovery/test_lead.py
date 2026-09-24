"""Tests for `OpenWorldDiscoveryLead`/`InMemoryOpenWorldDiscoveryLeadRepository`
(V1 capture slice only), per docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md. No
validation/promotion lifecycle exists on this object -- see the design
doc §7 for why.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.open_world_discovery import OpenWorldDiscoveryLead
from investment_engine.research.claims import EvidenceReference
from tests.open_world_discovery.fixtures import make_chunk, make_document, new_open_world_bundle, utc


def _add_document(bundle, document_version_id="DOC-1", *, as_of=None):
    as_of = as_of or utc(2026, 1, 1)
    document = make_document(
        document_version_id, "Some source text.", publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of,
        source_type="EARNINGS_RELEASE",
    )
    bundle["documents"].add(document)
    return document


def _lead(**overrides) -> OpenWorldDiscoveryLead:
    defaults = dict(
        open_world_discovery_lead_id="LEAD-1",
        run_id="fixture-run",
        methodology_version="methodology_v2.4",
        company_id="COMPANY-1",
        security_id="SEC-1",
        claimed_state="A persistent new usage pattern was observed.",
        supporting_evidence=(EvidenceReference(source_id="DOC-1"),),
        publicly_available_at=utc(2026, 1, 1),
        ingested_at=utc(2026, 1, 2),
        recorded_at=utc(2026, 1, 2),
        model_name="test-llm",
        model_version="v1",
        prompt_version="p1",
        input_hash="hash-1",
    )
    defaults.update(overrides)
    return OpenWorldDiscoveryLead(**defaults)


def _new_repo(bundle):
    return bundle["leads"]


class OpenWorldDiscoveryLeadConstructionTests(unittest.TestCase):
    def test_valid_evidence_grounded_lead_is_accepted(self) -> None:
        lead = _lead()
        self.assertEqual(lead.claimed_state, "A persistent new usage pattern was observed.")

    def test_no_evidence_references_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _lead(supporting_evidence=())

    def test_frozen_dataclass_rejects_attribute_assignment(self) -> None:
        lead = _lead()
        with self.assertRaises(Exception):
            lead.claimed_state = "different"  # type: ignore[misc]

    def test_no_update_or_mutation_method_exists(self) -> None:
        lead = _lead()
        for forbidden in ("update", "set_claimed_state", "mutate", "validate", "promote", "reject"):
            self.assertFalse(hasattr(lead, forbidden))

    def test_optional_company_and_security_accepted_when_absent(self) -> None:
        lead = _lead(company_id=None, security_id=None)
        self.assertIsNone(lead.company_id)
        self.assertIsNone(lead.security_id)

    def test_known_company_and_security_preserved_when_supplied(self) -> None:
        lead = _lead(company_id="COMPANY-9", security_id="SEC-9")
        self.assertEqual(lead.company_id, "COMPANY-9")
        self.assertEqual(lead.security_id, "SEC-9")

    def test_blank_claimed_state_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _lead(claimed_state="   ")

    def test_blank_open_world_discovery_lead_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _lead(open_world_discovery_lead_id="")

    def test_blank_model_provenance_fields_are_rejected(self) -> None:
        for field_name in ("model_name", "model_version", "prompt_version", "input_hash"):
            with self.assertRaises(ValueError):
                _lead(**{field_name: "  "})

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _lead(recorded_at=dt.datetime(2026, 1, 2))

    def test_primary_evidence_is_the_first_supporting_evidence_entry(self) -> None:
        first = EvidenceReference(source_id="DOC-1")
        second = EvidenceReference(source_id="DOC-2")
        lead = _lead(supporting_evidence=(first, second))
        self.assertIs(lead.primary_evidence, first)

    def test_no_discovery_type_field_exists(self) -> None:
        # V1 supports exactly one discovery concept (STATE_INCEPTION); every
        # lead IS one, so no discriminator field is stored (design doc §6).
        lead = _lead()
        self.assertFalse(hasattr(lead, "discovery_type"))

    def test_no_validation_lifecycle_field_exists(self) -> None:
        # Design doc §7: OpenWorldDiscoveryLead owns no validation/promotion
        # lifecycle at all -- that is a future, separate assessment record.
        lead = _lead()
        for forbidden in ("validation_status", "validation_rationale"):
            self.assertFalse(hasattr(lead, forbidden))

    def test_no_hypothesis_fields_exist(self) -> None:
        lead = _lead()
        for forbidden in ("hypothesized_propagation", "candidate_exposed_entities", "previous_lead_id"):
            self.assertFalse(hasattr(lead, forbidden))


class OpenWorldDiscoveryLeadRepositoryHappyPathTests(unittest.TestCase):
    def test_valid_lead_persists_and_is_retrievable(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle)
        repo = _new_repo(bundle)
        lead = _lead()
        repo.add(lead)
        self.assertIs(repo.get("LEAD-1"), lead)

    def test_get_returns_none_for_unknown_id(self) -> None:
        bundle = new_open_world_bundle()
        repo = _new_repo(bundle)
        self.assertIsNone(repo.get("DOES-NOT-EXIST"))

    def test_lead_grounded_in_a_specific_chunk_is_accepted(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        chunk = make_chunk(bundle, "CHUNK-1", document_version_id=document.document_version_id, publicly_available_at=utc(2026, 1, 1))
        repo = _new_repo(bundle)
        lead = _lead(
            supporting_evidence=(EvidenceReference(source_id=document.document_version_id, source_chunk_id=chunk.chunk_id),),
        )
        repo.add(lead)
        self.assertIs(repo.get("LEAD-1"), lead)


class OpenWorldDiscoveryLeadRepositoryReferentialIntegrityTests(unittest.TestCase):
    def test_missing_source_document_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_lead(supporting_evidence=(EvidenceReference(source_id="DOES-NOT-EXIST"),)))

    def test_missing_source_chunk_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_lead(
                supporting_evidence=(EvidenceReference(source_id=document.document_version_id, source_chunk_id="NOPE"),),
            ))

    def test_chunk_belonging_to_a_different_document_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle, "DOC-1")
        other_document = _add_document(bundle, "DOC-2")
        chunk = make_chunk(bundle, "CHUNK-1", document_version_id=other_document.document_version_id, publicly_available_at=utc(2026, 1, 1))
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_lead(
                supporting_evidence=(EvidenceReference(source_id=document.document_version_id, source_chunk_id=chunk.chunk_id),),
            ))


class OpenWorldDiscoveryLeadRepositoryTimingTests(unittest.TestCase):
    def test_recorded_at_equal_to_document_publicly_available_at_is_accepted(self) -> None:
        bundle = new_open_world_bundle()
        as_of = utc(2026, 1, 1)
        _add_document(bundle, as_of=as_of)
        repo = _new_repo(bundle)
        lead = _lead(publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of)
        repo.add(lead)
        self.assertIsNotNone(repo.get("LEAD-1"))

    def test_lead_publicly_available_before_document_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        as_of = utc(2026, 1, 1)
        _add_document(bundle, as_of=as_of)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_lead(
                publicly_available_at=as_of - dt.timedelta(days=1),
                ingested_at=as_of, recorded_at=as_of,
            ))

    def test_lead_recorded_before_document_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        as_of = utc(2026, 1, 1)
        _add_document(bundle, as_of=as_of)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_lead(
                publicly_available_at=as_of, ingested_at=as_of - dt.timedelta(days=1),
                recorded_at=as_of - dt.timedelta(days=1),
            ))


class OpenWorldDiscoveryLeadRepositoryIdentityTests(unittest.TestCase):
    def test_duplicate_lead_id_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle)
        repo = _new_repo(bundle)
        repo.add(_lead(open_world_discovery_lead_id="LEAD-1"))
        with self.assertRaises(ValueError):
            repo.add(_lead(open_world_discovery_lead_id="LEAD-1"))

    def test_exact_source_replay_of_the_same_whole_document_anchor_is_rejected(self) -> None:
        # Exact-source replay idempotency: the SAME (source_id, source_chunk_id)
        # primary evidence anchor cannot be cited by two different leads, even
        # with a different lead_id and different claimed_state text (design
        # doc §8 -- this is NOT semantic dedup, it's identical-anchor rejection).
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        repo = _new_repo(bundle)
        repo.add(_lead(
            open_world_discovery_lead_id="LEAD-1",
            supporting_evidence=(EvidenceReference(source_id=document.document_version_id),),
        ))
        with self.assertRaises(ValueError):
            repo.add(_lead(
                open_world_discovery_lead_id="LEAD-2",
                claimed_state="A different-sounding observation.",
                supporting_evidence=(EvidenceReference(source_id=document.document_version_id),),
            ))

    def test_two_leads_grounded_in_different_chunks_of_the_same_document_are_both_accepted(self) -> None:
        # The documented resolution to the whole-document limitation:
        # distinct chunk_ids give a genuine, non-colliding identity.
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        chunk_a = make_chunk(bundle, "CHUNK-A", document_version_id=document.document_version_id, text="Chunk A.", publicly_available_at=utc(2026, 1, 1))
        chunk_b = make_chunk(bundle, "CHUNK-B", document_version_id=document.document_version_id, text="Chunk B.", publicly_available_at=utc(2026, 1, 1))
        repo = _new_repo(bundle)
        repo.add(_lead(
            open_world_discovery_lead_id="LEAD-A",
            supporting_evidence=(EvidenceReference(source_id=document.document_version_id, source_chunk_id=chunk_a.chunk_id),),
        ))
        repo.add(_lead(
            open_world_discovery_lead_id="LEAD-B",
            supporting_evidence=(EvidenceReference(source_id=document.document_version_id, source_chunk_id=chunk_b.chunk_id),),
        ))
        self.assertIsNotNone(repo.get("LEAD-A"))
        self.assertIsNotNone(repo.get("LEAD-B"))

    def test_different_source_document_is_accepted(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle, "DOC-1")
        _add_document(bundle, "DOC-2")
        repo = _new_repo(bundle)
        repo.add(_lead(open_world_discovery_lead_id="LEAD-1", supporting_evidence=(EvidenceReference(source_id="DOC-1"),)))
        repo.add(_lead(open_world_discovery_lead_id="LEAD-2", supporting_evidence=(EvidenceReference(source_id="DOC-2"),)))
        self.assertIsNotNone(repo.get("LEAD-1"))
        self.assertIsNotNone(repo.get("LEAD-2"))

    def test_rejected_duplicate_anchor_does_not_mutate_repository_state(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle)
        repo = _new_repo(bundle)
        repo.add(_lead(open_world_discovery_lead_id="LEAD-1", supporting_evidence=(EvidenceReference(source_id=document.document_version_id),)))
        with self.assertRaises(ValueError):
            repo.add(_lead(open_world_discovery_lead_id="LEAD-2", supporting_evidence=(EvidenceReference(source_id=document.document_version_id),)))
        self.assertIsNone(repo.get("LEAD-2"))


if __name__ == "__main__":
    unittest.main()
