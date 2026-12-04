"""Acceptance tests for `evaluation.bridge_security_mapping` -- the
evidence-grounded mapping from a synthetic DEVELOPMENT bridge candidate's
own evaluation-namespace security identity to the real issuer/security
whose real, independently-verifiable public disclosure generated its
current-period evidence.

Real evidence: `tests.evaluation.fixtures_corpus.real_evidence_source_for_corpus_v1`,
backed by the real `data/corpus_v1/manifest.json` (real SEC EDGAR/IR
URLs, real CIKs independently cross-checked against
`data/corpus_v1/company_tickers.json` -- SEC's own real CIK/ticker/title
dataset -- in this task's own deliverable report: CIK 773840 = HONEYWELL
INTERNATIONAL INC/HON, CIK 1751788 = DOW INC./DOW, CIK 63908 = MCDONALDS
CORP/MCD) via the real `tests.evaluation.corpus_cases_bridge.build_bridge_variant_cases_with_bundle()`.

Corpus V2 is never imported, referenced, or touched anywhere in this
file."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.evaluation.bridge_security_mapping import (
    BridgeCandidateSecurityMapping,
    DisclosureRole,
    EvidenceRealismStatus,
    RealEvidenceSource,
    construct_bridge_candidate_security_mapping,
)

from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases_with_bundle
from tests.evaluation.fixtures_corpus import real_evidence_source_for_corpus_v1
from tests.categories import requires_corpus_v1


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


@requires_corpus_v1
class RealBridgeCandidateMappingTests(unittest.TestCase):
    """Runs the real mapping construction against the real, unmodified 3
    bridge candidates -- of which only MCD-T2 is still a comparison after
    audit M3 (see `test_hon_and_dow_pricing_are_no_longer_comparisons_so_no_mapping_is_built`)."""

    @classmethod
    def setUpClass(cls) -> None:
        results, bundle = build_bridge_variant_cases_with_bundle()
        cls.change_candidates = bundle["change_candidates"]
        promoted_ids = {
            outcome.candidate_id
            for _case, run_result in results
            for outcome in run_result.run_result.change_discovery_outcomes
            if outcome.candidate_status is not None and outcome.candidate_status.value == "PROMOTED"
        }
        cls.candidates = {cid: cls.change_candidates.get(cid) for cid in promoted_ids}

    def test_hon_and_dow_pricing_are_no_longer_comparisons_so_no_mapping_is_built(self) -> None:
        # Audit M3: both compared a typed document-derived figure against a seeded
        # synthetic baseline that never stated a unit/comparison basis; Change
        # Discovery now refuses that comparison (PENDING, no prior_state), so there
        # is no comparison for a mapping to characterize -- refused, never guessed.
        for candidate_id in ("CASE-HON-BACKLOG-GAP-BRIDGE-1", "CASE-DOW-PRICING-BRIDGE-1"):
            with self.subTest(candidate_id):
                self.assertNotIn(candidate_id, self.candidates)  # not promoted
                candidate = self.change_candidates.get(candidate_id)
                self.assertEqual(candidate.status.value, "PENDING")
                self.assertIsNone(candidate.prior_state)
                with self.assertRaisesRegex(ValueError, "has no prior_state"):
                    construct_bridge_candidate_security_mapping(candidate, real_evidence_lookup=real_evidence_source_for_corpus_v1)

    def test_a_synthetic_prior_baseline_is_still_characterized_as_such(self) -> None:
        # The REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE status, exercised on MCD-T2 with
        # a lookup that cannot resolve its prior-period source (as for a seeded baseline).
        candidate = self.candidates["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1"]

        def current_only(source_id):
            return real_evidence_source_for_corpus_v1(source_id) if source_id == candidate.current_state.source_id else None

        mapping = construct_bridge_candidate_security_mapping(candidate, real_evidence_lookup=current_only)
        self.assertFalse(mapping.prior_period_evidence_is_real)
        self.assertEqual(mapping.realism_status, EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE)
        self.assertFalse(mapping.is_fully_real)

    def test_mcd_bridge_t2_is_fully_real(self) -> None:
        candidate = self.candidates["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1"]
        mapping = construct_bridge_candidate_security_mapping(candidate, real_evidence_lookup=real_evidence_source_for_corpus_v1)

        self.assertEqual(mapping.evaluation_security_id, "MCD-BRIDGE")
        self.assertEqual(mapping.real_issuer_security_id, "MCD")
        self.assertEqual(mapping.real_world_repricing_security_id, "MCD")
        self.assertEqual(mapping.current_period_source.source_document_version_id, "MCD-Q1FY2026-EARNINGS_RELEASE")
        self.assertIn("63908", mapping.current_period_source.source_locator)  # McDonald's real SEC CIK

        # BOTH current period AND prior comparison baseline are real --
        # the task's own "particularly preserve" requirement for MCD-T2.
        self.assertTrue(mapping.prior_period_evidence_is_real)
        self.assertEqual(mapping.realism_status, EvidenceRealismStatus.FULLY_REAL)
        self.assertTrue(mapping.is_fully_real)
        # The real prior-period source really is MCD-Q4FY2025-EARNINGS_RELEASE
        # (via BRIDGE-T1), not a synthetic in-fixture document.
        self.assertEqual(candidate.prior_state.source_id, "MCD-Q4FY2025-EARNINGS_RELEASE-EARLY")

    def test_repricing_anchor_timestamp_matches_the_real_evidence_source_exactly(self) -> None:
        # The constructor's own consistency check: candidate.publicly_available_at
        # must exactly match the real evidence source's own disclosure
        # instant, for all three bridge candidates.
        for candidate_id, expected_anchor in (
            ("CASE-HON-BACKLOG-GAP-BRIDGE-1", utc(2026, 1, 29, 11, 4, 46)),  # 06:04:46-05:00
            ("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1", utc(2026, 5, 7, 11, 1, 19)),  # 07:01:19-04:00
            ("CASE-DOW-PRICING-BRIDGE-1", utc(2026, 1, 29, 11, 9, 25)),  # 06:09:25-05:00
        ):
            candidate = self.change_candidates.get(candidate_id)
            self.assertEqual(candidate.publicly_available_at, expected_anchor)
            evidence = real_evidence_source_for_corpus_v1(candidate.current_state.source_id)
            self.assertEqual(evidence.source_publicly_available_at, expected_anchor)
        # Only the still-promoted MCD-T2 is a comparison a mapping can characterize (audit M3).
        mcd = self.candidates["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1"]
        mapping = construct_bridge_candidate_security_mapping(mcd, real_evidence_lookup=real_evidence_source_for_corpus_v1)
        self.assertEqual(mapping.current_period_source.source_publicly_available_at, utc(2026, 5, 7, 11, 1, 19))

    def test_no_corpus_v2_or_sector_references(self) -> None:
        import investment_engine.evaluation.bridge_security_mapping as module

        source = open(module.__file__).read()
        self.assertNotIn("corpus_v2", source.lower())
        self.assertNotIn("CorpusV2", source)
        self.assertNotIn("sector", source.lower())


@requires_corpus_v1
class MappingConstructionFailsClosedTests(unittest.TestCase):
    """Direct, synthetic unit tests of the refusal paths -- never a silent,
    partially-built mapping. Vehicle: MCD-T2, the bridge candidate that is
    still a real comparison (both a current and a prior state) after audit
    M3 -- on a candidate WITHOUT a prior state every refusal below would
    fire on the missing prior first and pass for the wrong reason, which is
    why each test also pins the refusal message."""

    def setUp(self) -> None:
        results, bundle = build_bridge_variant_cases_with_bundle()
        self.candidate = bundle["change_candidates"].get("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1")
        self.assertIsNotNone(self.candidate.prior_state)

    def test_unresolvable_current_period_source_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "does not resolve to any real"):
            construct_bridge_candidate_security_mapping(self.candidate, real_evidence_lookup=lambda source_id: None)

    def test_mismatched_disclosure_timestamp_is_refused(self) -> None:
        wrong_evidence = RealEvidenceSource(
            requested_source_id=self.candidate.current_state.source_id,  # correct alias, wrong timestamp
            source_document_version_id="MCD-Q1FY2026-EARNINGS_RELEASE",
            real_issuer_company_id="MCD", real_security_id="MCD",
            source_publicly_available_at=utc(2020, 1, 1),  # deliberately wrong
            source_locator="https://www.sec.gov/example",
            disclosure_role=DisclosureRole.ISSUER_PRIMARY_DISCLOSURE,
        )
        with self.assertRaisesRegex(ValueError, "disclosure timestamp"):
            construct_bridge_candidate_security_mapping(self.candidate, real_evidence_lookup=lambda source_id: wrong_evidence)

    def test_buggy_lookup_returning_a_mismatched_requested_alias_is_refused(self) -> None:
        # Correction (independent review, found real): a lookup that
        # returns evidence for a DIFFERENT real document than the one it
        # was actually asked to resolve (e.g. a lookup-table indexing bug)
        # -- even with a timestamp that happens to match -- must fail
        # closed rather than silently substitute the wrong evidence.
        real_evidence = real_evidence_source_for_corpus_v1(self.candidate.current_state.source_id)
        mismatched_evidence = dataclasses.replace(real_evidence, requested_source_id="SOME-OTHER-DOCUMENT-ID")
        with self.assertRaisesRegex(ValueError, "exact alias"):
            construct_bridge_candidate_security_mapping(
                self.candidate, real_evidence_lookup=lambda source_id: mismatched_evidence
            )

    def test_cross_issuer_prior_evidence_is_refused_not_promoted_to_fully_real(self) -> None:
        # Correction (independent review, found real): resolving to SOME
        # real document for the prior period is not sufficient -- it must
        # be the SAME real issuer/security as the current period's. A
        # candidate whose current evidence is real MCD and whose prior
        # evidence resolves to real HON must never become FULLY_REAL.
        real_current = real_evidence_source_for_corpus_v1(self.candidate.current_state.source_id)
        real_hon_evidence = real_evidence_source_for_corpus_v1("HON-Q4FY2025-EARNINGS_RELEASE-EARLY")
        self.assertIsNotNone(real_hon_evidence)
        self.assertNotEqual(real_hon_evidence.real_security_id, real_current.real_security_id)

        def cross_issuer_lookup(source_id: str):
            if source_id == self.candidate.current_state.source_id:
                return real_current
            # Deliberately returns a DIFFERENT real issuer's evidence for
            # whatever the prior period's own source_id is -- simulating
            # a lookup bug that resolves the right alias to the wrong
            # company's real document.
            return dataclasses.replace(real_hon_evidence, requested_source_id=self.candidate.prior_state.source_id)

        with self.assertRaisesRegex(ValueError, "cross-issuer"):
            construct_bridge_candidate_security_mapping(self.candidate, real_evidence_lookup=cross_issuer_lookup)

    def test_candidate_without_current_state_is_refused(self) -> None:
        no_current = dataclasses.replace(self.candidate, current_state=None)
        with self.assertRaisesRegex(ValueError, "has no current_state"):
            construct_bridge_candidate_security_mapping(no_current, real_evidence_lookup=real_evidence_source_for_corpus_v1)

    def test_candidate_without_prior_state_is_refused(self) -> None:
        no_prior = dataclasses.replace(self.candidate, prior_state=None)
        with self.assertRaisesRegex(ValueError, "has no prior_state"):
            construct_bridge_candidate_security_mapping(no_prior, real_evidence_lookup=real_evidence_source_for_corpus_v1)


class BridgeCandidateSecurityMappingInvariantTests(unittest.TestCase):
    def _real_evidence(self) -> RealEvidenceSource:
        return RealEvidenceSource(
            requested_source_id="DOC-1-ALIAS",
            source_document_version_id="DOC-1", real_issuer_company_id="CO", real_security_id="SEC",
            source_publicly_available_at=utc(2026, 1, 1), source_locator="https://example.com/doc-1",
            disclosure_role=DisclosureRole.ISSUER_PRIMARY_DISCLOSURE,
        )

    def test_realism_status_must_agree_with_prior_period_evidence_is_real(self) -> None:
        with self.assertRaises(ValueError):
            BridgeCandidateSecurityMapping(
                candidate_id="C-1", evaluation_security_id="SEC-EVAL", real_issuer_security_id="SEC",
                real_world_repricing_security_id="SEC", current_period_source=self._real_evidence(),
                prior_period_source_id="SOME-DOC", prior_period_evidence_is_real=True,
                realism_status=EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE,
            )

    def test_real_evidence_source_rejects_naive_timestamp(self) -> None:
        with self.assertRaises(ValueError):
            RealEvidenceSource(
                requested_source_id="DOC-1-ALIAS",
                source_document_version_id="DOC-1", real_issuer_company_id="CO", real_security_id="SEC",
                source_publicly_available_at=dt.datetime(2026, 1, 1),  # naive -- no tzinfo
                source_locator="https://example.com/doc-1",
                disclosure_role=DisclosureRole.ISSUER_PRIMARY_DISCLOSURE,
            )

    def test_real_evidence_source_requires_a_typed_disclosure_role(self) -> None:
        # Audit H1: whether a document is the issuer's first public disclosure
        # is stated explicitly by the lookup -- never defaulted, never a string.
        kwargs = dict(
            requested_source_id="DOC-1-ALIAS", source_document_version_id="DOC-1", real_issuer_company_id="CO",
            real_security_id="SEC", source_publicly_available_at=utc(2026, 1, 1), source_locator="https://example.com/doc-1",
        )
        with self.assertRaises(TypeError):
            RealEvidenceSource(**kwargs)
        with self.assertRaises(ValueError):
            RealEvidenceSource(**kwargs, disclosure_role="ISSUER_PRIMARY_DISCLOSURE")

    @requires_corpus_v1
    def test_corpus_v1_sources_are_declared_issuer_primary_disclosures(self) -> None:
        # Grounded in the corpus's own documented construction (fixtures_corpus.py
        # docstring): every corpus_v1 document is a primary-source earnings release.
        evidence = real_evidence_source_for_corpus_v1("DOW-Q4FY2025-EARNINGS_RELEASE")
        self.assertIs(evidence.disclosure_role, DisclosureRole.ISSUER_PRIMARY_DISCLOSURE)
        # A document outside corpus_v1 (e.g. an XBRL filing document) is never resolved at all.
        self.assertIsNone(real_evidence_source_for_corpus_v1("SEC-XBRL-FILING-0000310158-26-000063"))


if __name__ == "__main__":
    unittest.main()
