"""A claim's `source_content_hash` must be the real hash of what it cites (public-maturity plan D3; audit finding E2).

docs/security.md §1: the content-hash anchor, not schema validation, is what defends against a document injecting a
plausible lie. MetricObservation and PriceObservation already refuse a hash that does not match the cited chunk.
ResearchClaim did not, so a model-supplied hash was stored unverified and looked like a verified anchor. A model
cannot compute sha256, so a hash it supplies is never trusted: the system computes the anchor from what is cited.

The convention for a reference with no chunk follows open_world_discovery: the hash is that of the cited document
version as a whole.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.point_in_time.documents import RawDocumentContent, SourceChunk
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.research import ExtractionRejectionReason
from tests.research.fixtures import make_document, new_extractor_bundle, utc

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")
_WRONG_HASH = "0" * 64


def _bundle(facts):
    bundle = new_extractor_bundle(lambda raw: {
        "facts": facts, "inferences": [], "unknowns": [], "contradicting_evidence": [], "source_ids": ["DOC-1"],
        "confidence": None,
    })
    document = make_document("DOC-1", "Paragraph one. Paragraph two: revenue grew.", publicly_available_at=utc(2025, 1, 1),
                             ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1))
    bundle["documents"].add(document)
    chunk_text = RawDocumentContent("Paragraph two: revenue grew.")
    chunk = SourceChunk(
        chunk_id="CHUNK-1", document_version_id="DOC-1", locator="paragraph two", raw_text=chunk_text,
        content_hash=chunk_text.content_hash(), publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1),
        recorded_at=utc(2025, 1, 1),
    )
    bundle["chunks"].add(chunk)
    return bundle, document, chunk


def _extract(bundle, document):
    return bundle["extractor"].extract(
        document=document, as_of=utc(2025, 1, 2), extracted_at=utc(2025, 1, 2), company_id="COMPANY-1",
        security_id="SEC-1", change_candidate_id=None, run_id="run-1", methodology_version="methodology_v2.2",
        **_MODEL_KWARGS,
    )


def _fact(**evidence):
    return {"claim_text": "Revenue grew.", "claim_type": "REVENUE", "supporting_evidence": [{"source_id": "DOC-1", **evidence}]}


class ClaimRepositoryContentHashTests(unittest.TestCase):
    """Any producer, not only the extractor: the repository verifies every stored hash against its source."""

    def setUp(self) -> None:
        self.bundle, self.document, self.chunk = _bundle([_fact(source_chunk_id="CHUNK-1")])
        (self.claim,) = _extract(self.bundle, self.document).claims

    def _copy_citing(self, claim_id, **reference):
        ref = dataclasses.replace(self.claim.supporting_evidence[0], **reference)
        return dataclasses.replace(self.claim, claim_id=claim_id, supporting_evidence=(ref,))

    def test_a_hash_matching_the_cited_chunk_is_accepted(self) -> None:
        self.bundle["claims"].add(self._copy_citing("COPY-1", source_content_hash=self.chunk.content_hash))
        self.assertIsNotNone(self.bundle["claims"].get("COPY-1"))

    @unittest.expectedFailure
    def test_a_hash_not_matching_the_cited_chunk_is_refused(self) -> None:
        with self.assertRaisesRegex(ProvenanceError, "source_content_hash"):
            self.bundle["claims"].add(self._copy_citing("COPY-1", source_content_hash=_WRONG_HASH))
        self.assertIsNone(self.bundle["claims"].get("COPY-1"))

    def test_a_hash_matching_the_cited_document_is_accepted_when_no_chunk_is_cited(self) -> None:
        self.bundle["claims"].add(self._copy_citing("COPY-1", source_chunk_id=None,
                                                    source_content_hash=self.document.content_hash))
        self.assertIsNotNone(self.bundle["claims"].get("COPY-1"))

    @unittest.expectedFailure
    def test_a_hash_not_matching_the_cited_document_is_refused_when_no_chunk_is_cited(self) -> None:
        with self.assertRaisesRegex(ProvenanceError, "source_content_hash"):
            self.bundle["claims"].add(self._copy_citing("COPY-1", source_chunk_id=None, source_content_hash=_WRONG_HASH))
        self.assertIsNone(self.bundle["claims"].get("COPY-1"))


class ExtractorContentHashTests(unittest.TestCase):
    @unittest.expectedFailure
    def test_a_fabricated_model_supplied_hash_rejects_the_item(self) -> None:
        bundle, document, _chunk = _bundle([_fact(source_chunk_id="CHUNK-1", source_content_hash="deadbeef")])
        result = _extract(bundle, document)
        self.assertEqual(result.claims, ())
        self.assertEqual([r.reason for r in result.rejected_items], [ExtractionRejectionReason.PROVENANCE_VIOLATION])

    @unittest.expectedFailure
    def test_the_stored_anchor_is_computed_from_the_cited_chunk(self) -> None:
        bundle, document, chunk = _bundle([_fact(source_chunk_id="CHUNK-1")])
        (claim,) = _extract(bundle, document).claims
        self.assertEqual(claim.supporting_evidence[0].source_content_hash, chunk.content_hash)

    @unittest.expectedFailure
    def test_a_fact_with_no_cited_evidence_is_anchored_to_the_whole_document(self) -> None:
        bundle, document, _chunk = _bundle([{"claim_text": "Revenue grew.", "claim_type": "REVENUE"}])
        (claim,) = _extract(bundle, document).claims
        (ref,) = claim.supporting_evidence
        self.assertEqual((ref.source_id, ref.source_chunk_id, ref.source_content_hash),
                         ("DOC-1", None, document.content_hash))

    def test_a_model_supplied_hash_that_is_correct_is_kept(self) -> None:
        correct = RawDocumentContent("Paragraph two: revenue grew.").content_hash()
        bundle, document, chunk = _bundle([_fact(source_chunk_id="CHUNK-1", source_content_hash=correct)])
        (claim,) = _extract(bundle, document).claims
        self.assertEqual(claim.supporting_evidence[0].source_content_hash, chunk.content_hash)


if __name__ == "__main__":
    unittest.main()
