"""V2.2 §81.5 evidence lineage / dependence — the smallest coherent
foundation letting downstream research distinguish primary/originating
evidence, derivative reporting, independent evidence families, and
genuinely unknown dependence. See
src/investment_engine/point_in_time/evidence_lineage.py for the contract.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.documents import InMemorySourceDocumentRepository
from investment_engine.point_in_time.errors import EvidenceLineageCycleError, ProvenanceError
from investment_engine.point_in_time.evidence_lineage import (
    ClaimDirectness,
    EvidenceLineageRecord,
    InMemoryEvidenceLineageRepository,
    assess_independence,
    resolve_independence_group,
)
from tests.point_in_time.fixtures import make_document, utc


def _record(
    document_version_id: str,
    *,
    is_primary_observation=None,
    is_derivative_reporting=None,
    claim_directness: ClaimDirectness = ClaimDirectness.UNKNOWN,
    origin_source_id=None,
    derived_from_source_ids: tuple[str, ...] = (),
    evidence_independence_group=None,
    publicly_available_at: dt.datetime,
) -> EvidenceLineageRecord:
    return EvidenceLineageRecord(
        document_version_id=document_version_id,
        is_primary_observation=is_primary_observation,
        is_derivative_reporting=is_derivative_reporting,
        claim_directness=claim_directness,
        publicly_available_at=publicly_available_at,
        ingested_at=publicly_available_at,
        recorded_at=publicly_available_at,
        origin_source_id=origin_source_id,
        derived_from_source_ids=derived_from_source_ids,
        evidence_independence_group=evidence_independence_group,
    )


class DerivativeFamilyTests(unittest.TestCase):
    def test_ten_derivative_reports_of_one_press_release_are_one_family(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)

        documents.add(make_document("PR-1", "original press release", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("PR-1", is_primary_observation=True, claim_directness=ClaimDirectness.DIRECT, publicly_available_at=utc(2025, 1, 1)))

        report_ids = [f"WIRE-{i}" for i in range(10)]
        for report_id in report_ids:
            documents.add(make_document(report_id, f"wire copy of PR-1 ({report_id})", publicly_available_at=utc(2025, 1, 1, 1), ingested_at=utc(2025, 1, 1, 1), recorded_at=utc(2025, 1, 1, 1)))
            lineage.add(
                _record(
                    report_id, is_derivative_reporting=True, claim_directness=ClaimDirectness.RELAYED,
                    origin_source_id="PR-1", publicly_available_at=utc(2025, 1, 1, 1),
                )
            )

        assessment = assess_independence(lineage, ["PR-1", *report_ids], utc(2025, 1, 2))

        # The 10 wires are a confirmed single family (they all explicitly
        # cite PR-1 as their origin). PR-1 ITSELF carries no independence
        # assertion of its own — round-2 correction: being primary does
        # not, by itself, confirm anything about PR-1's relationship to
        # other evidence — so it is correctly reported as unknown, never
        # silently folded into the family or given its own separate one.
        self.assertEqual(assessment.known_family_count, 1)
        self.assertEqual(set(assessment.known_family_groups["PR-1"]), set(report_ids))
        self.assertEqual(assessment.unknown_document_ids, ("PR-1",))

    def test_transitive_origin_chain_resolves_to_the_ultimate_root(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("ROOT", "MID", "LEAF"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))

        lineage.add(_record("ROOT", is_primary_observation=True, publicly_available_at=utc(2025, 1, 1)))
        lineage.add(_record("MID", origin_source_id="ROOT", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1)))
        lineage.add(_record("LEAF", origin_source_id="MID", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1)))

        self.assertEqual(resolve_independence_group(lineage, "MID", utc(2025, 1, 2)), "ROOT")
        self.assertEqual(resolve_independence_group(lineage, "LEAF", utc(2025, 1, 2)), "ROOT")

    def test_unannotated_origin_still_anchors_the_family(self) -> None:
        """The origin document need not carry its own lineage record —
        it still serves as the implicit family root."""
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        documents.add(make_document("PR-1", "press release", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        documents.add(make_document("WIRE-1", "wire copy", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("WIRE-1", origin_source_id="PR-1", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1)))

        self.assertEqual(resolve_independence_group(lineage, "WIRE-1", utc(2025, 1, 2)), "PR-1")

    def test_explicit_independence_group_overrides_origin_chain(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("ROOT", "LEAF"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("ROOT", is_primary_observation=True, publicly_available_at=utc(2025, 1, 1)))
        lineage.add(
            _record(
                "LEAF", origin_source_id="ROOT", evidence_independence_group="ANALYST-OVERRIDE-GROUP",
                publicly_available_at=utc(2025, 1, 1),
            )
        )
        self.assertEqual(resolve_independence_group(lineage, "LEAF", utc(2025, 1, 2)), "ANALYST-OVERRIDE-GROUP")


class GenuineIndependenceTests(unittest.TestCase):
    def test_being_primary_alone_never_establishes_independence_from_another_primary_document(self) -> None:
        """Round-2 correction, the core regression: three primary
        documents with NO other assertion must all be UNKNOWN relative to
        each other — never silently counted as three independent
        families merely because none derives from another. This is
        exactly the bug: 'primary' means 'not a known derivative,' not
        'confirmed independent of every other primary document' (they
        could share an undisclosed counterparty, relationship, or
        dataset)."""
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        ids = ["OBS-A", "OBS-B", "OBS-C"]
        for doc_id in ids:
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
            lineage.add(_record(doc_id, is_primary_observation=True, claim_directness=ClaimDirectness.DIRECT, publicly_available_at=utc(2025, 1, 1)))

        assessment = assess_independence(lineage, ids, utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 0)
        self.assertEqual(set(assessment.unknown_document_ids), set(ids))
        for doc_id in ids:
            self.assertIsNone(resolve_independence_group(lineage, doc_id, utc(2025, 1, 2)))

    def test_explicitly_established_independence_remains_representable(self) -> None:
        """Genuine independence between primary documents is still
        expressible — it just now requires a positive, explicit
        assertion (e.g. an analyst who has actually confirmed the two
        documents trace to unrelated counterparties/relationships), never
        an automatic inference from both merely being primary."""
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        ids = ["OBS-A", "OBS-B", "OBS-C"]
        for doc_id in ids:
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
            lineage.add(
                _record(
                    doc_id, is_primary_observation=True, claim_directness=ClaimDirectness.DIRECT,
                    evidence_independence_group=doc_id,  # explicit: each established as its own family
                    publicly_available_at=utc(2025, 1, 1),
                )
            )

        assessment = assess_independence(lineage, ids, utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 3)
        self.assertEqual(assessment.unknown_document_ids, ())


class UnknownDependenceTests(unittest.TestCase):
    def test_no_lineage_record_at_all_is_unknown(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        documents.add(make_document("DOC-1", "text", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))

        self.assertIsNone(resolve_independence_group(lineage, "DOC-1", utc(2025, 1, 2)))

    def test_a_record_with_neither_primary_nor_origin_is_unknown(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        documents.add(make_document("DOC-1", "text", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("DOC-1", publicly_available_at=utc(2025, 1, 1)))

        self.assertIsNone(resolve_independence_group(lineage, "DOC-1", utc(2025, 1, 2)))

    def test_unknown_dependence_is_not_silently_promoted_to_independence(self) -> None:
        """A known-dependent pair (WIRE-1 explicitly derives from PR-1),
        PR-1 itself (primary, but with no independence assertion of its
        own — round-2 correction), and two totally unassessed documents
        must report exactly ONE known family (WIRE-1 alone, keyed by
        PR-1's id) and THREE unknowns — never four independent items, and
        never PR-1 silently folded into the family or given its own
        separate one merely for being primary."""
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("PR-1", "WIRE-1", "MYSTERY-1", "MYSTERY-2"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("PR-1", is_primary_observation=True, publicly_available_at=utc(2025, 1, 1)))
        lineage.add(_record("WIRE-1", origin_source_id="PR-1", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1)))
        # MYSTERY-1/2 have no lineage record at all.

        assessment = assess_independence(lineage, ["PR-1", "WIRE-1", "MYSTERY-1", "MYSTERY-2"], utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 1)
        self.assertEqual(assessment.known_family_groups["PR-1"], ("WIRE-1",))
        self.assertEqual(set(assessment.unknown_document_ids), {"PR-1", "MYSTERY-1", "MYSTERY-2"})

    def test_cycle_is_rejected_not_silently_broken(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("A", "B"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("A", origin_source_id="B", publicly_available_at=utc(2025, 1, 1)))
        lineage.add(_record("B", origin_source_id="A", publicly_available_at=utc(2025, 1, 1)))

        with self.assertRaises(EvidenceLineageCycleError):
            resolve_independence_group(lineage, "A", utc(2025, 1, 2))


class PointInTimeAndAuditabilityTests(unittest.TestCase):
    def test_lineage_established_later_does_not_leak_into_an_earlier_as_of(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        documents.add(make_document("PR-1", "press release", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        documents.add(make_document("WIRE-1", "wire copy", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        # The dependence on PR-1 is only established (publicly/knowably) later.
        lineage.add(
            _record(
                "WIRE-1", origin_source_id="PR-1", is_derivative_reporting=True,
                publicly_available_at=utc(2025, 6, 1),
            )
        )

        self.assertIsNone(resolve_independence_group(lineage, "WIRE-1", utc(2025, 2, 1)))
        self.assertEqual(resolve_independence_group(lineage, "WIRE-1", utc(2025, 7, 1)), "PR-1")

    def test_insertion_order_does_not_change_the_result(self) -> None:
        as_of = utc(2025, 1, 2)

        def build(insert_origin_first: bool):
            documents = InMemorySourceDocumentRepository()
            lineage = InMemoryEvidenceLineageRepository(documents)
            for doc_id in ("PR-1", "WIRE-1"):
                documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
            origin_record = _record("PR-1", is_primary_observation=True, publicly_available_at=utc(2025, 1, 1))
            derivative_record = _record("WIRE-1", origin_source_id="PR-1", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1))
            if insert_origin_first:
                lineage.add(origin_record)
                lineage.add(derivative_record)
            else:
                lineage.add(derivative_record)
                lineage.add(origin_record)
            return lineage

        forward = build(insert_origin_first=True)
        reversed_ = build(insert_origin_first=False)

        self.assertEqual(resolve_independence_group(forward, "WIRE-1", as_of), resolve_independence_group(reversed_, "WIRE-1", as_of))
        self.assertEqual(
            assess_independence(forward, ["PR-1", "WIRE-1"], as_of).known_family_groups,
            assess_independence(reversed_, ["PR-1", "WIRE-1"], as_of).known_family_groups,
        )


class ProvenanceAndValidationTests(unittest.TestCase):
    def test_lineage_cannot_reference_a_document_that_does_not_exist(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        documents.add(make_document("DOC-1", "text", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))

        with self.assertRaises(ProvenanceError):
            lineage.add(_record("DOC-1", origin_source_id="NO-SUCH-DOC", publicly_available_at=utc(2025, 1, 1)))

    def test_document_cannot_be_its_own_origin(self) -> None:
        with self.assertRaises(ValueError):
            _record("DOC-1", origin_source_id="DOC-1", publicly_available_at=utc(2025, 1, 1))

    def test_cannot_be_both_established_primary_and_established_derivative(self) -> None:
        with self.assertRaises(ValueError):
            _record("DOC-1", is_primary_observation=True, is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1))

    def test_no_investment_score_field_exists_on_the_record(self) -> None:
        """Structural guard against scope creep: this is a lineage
        contract, not a scoring model."""
        record = _record("DOC-1", is_primary_observation=True, publicly_available_at=utc(2025, 1, 1))
        forbidden = {"score", "validation_score", "confidence_score", "rank", "classification"}
        self.assertFalse(forbidden & set(record.__dataclass_fields__))


class Round2CorrectionRegressionTests(unittest.TestCase):
    """The four scenarios the round-2 correction (before Phase 5
    consumption) was explicitly required to prove, stated directly and
    minimally rather than via the broader tests above."""

    def test_two_documents_explicitly_tied_to_one_origin_are_one_evidence_family(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("ORIGIN", "COPY-A", "COPY-B"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        lineage.add(_record("COPY-A", origin_source_id="ORIGIN", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1)))
        lineage.add(_record("COPY-B", origin_source_id="ORIGIN", is_derivative_reporting=True, publicly_available_at=utc(2025, 1, 1)))

        assessment = assess_independence(lineage, ["COPY-A", "COPY-B"], utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 1)
        self.assertEqual(set(assessment.known_family_groups["ORIGIN"]), {"COPY-A", "COPY-B"})

    def test_two_unassessed_documents_remain_unknown(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("DOC-A", "DOC-B"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
        # No lineage record at all for either.

        assessment = assess_independence(lineage, ["DOC-A", "DOC-B"], utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 0)
        self.assertEqual(set(assessment.unknown_document_ids), {"DOC-A", "DOC-B"})

    def test_two_primary_observations_are_not_automatically_economically_independent(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("DOC-A", "DOC-B"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
            lineage.add(_record(doc_id, is_primary_observation=True, publicly_available_at=utc(2025, 1, 1)))

        assessment = assess_independence(lineage, ["DOC-A", "DOC-B"], utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 0)
        self.assertEqual(set(assessment.unknown_document_ids), {"DOC-A", "DOC-B"})

    def test_explicit_established_independence_remains_representable(self) -> None:
        documents = InMemorySourceDocumentRepository()
        lineage = InMemoryEvidenceLineageRepository(documents)
        for doc_id in ("DOC-A", "DOC-B"):
            documents.add(make_document(doc_id, doc_id, publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1)))
            lineage.add(
                _record(
                    doc_id, is_primary_observation=True, evidence_independence_group=doc_id,
                    publicly_available_at=utc(2025, 1, 1),
                )
            )

        assessment = assess_independence(lineage, ["DOC-A", "DOC-B"], utc(2025, 1, 2))

        self.assertEqual(assessment.known_family_count, 2)
        self.assertEqual(assessment.unknown_document_ids, ())


if __name__ == "__main__":
    unittest.main()
