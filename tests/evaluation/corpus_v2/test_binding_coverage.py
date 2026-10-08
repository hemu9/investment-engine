"""Every primary Corpus V2 evaluation artifact records its governing
preregistration id, freeze commit SHA and content hash, and cannot be built
without them. Every dataclass in the package must be classified, so a new
artifact type cannot be added unbound by accident."""

from __future__ import annotations

import dataclasses
import importlib
import inspect
import pkgutil
import unittest

import investment_engine.evaluation.corpus_v2 as package
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding

PRIMARY_ARTIFACTS = {
    "SlotRecord", "SlotUnavailability", "RawChangeScreening", "CorpusV2BenchmarkA", "CorpusV2CaseRun",
    "CorpusV2CaseEngineRun", "ReferenceDevelopmentLabel", "ReferenceStepCompleted", "CandidateLabel", "LabelLock",
    "PriceAcquisitionRecord", "PriceAcquisitionBundle", "CorpusV2OutcomeMeasurement", "CorpusV2PrimaryResults",
    "AcquiredCase", "CanonicalStudy", "PrimaryCaseRun", "CanonicalLabels", "PrimaryOutcome", "PrimaryResults",
}
ISSUED_ONLY = {"CorpusV2CaseEngineRun", "PriceAcquisitionBundle", "AcquiredCase", "CanonicalStudy", "PrimaryCaseRun",
               "CanonicalLabels", "PrimaryOutcome", "PrimaryResults"}
"""Issued only by their constructing function; a direct construction is refused before the binding is checked."""
RUN_LEVEL_ARTIFACTS = {"CorpusV2CaseRun", "CorpusV2OutcomeMeasurement", "CorpusV2PrimaryResults"}
"""Also record the runtime that produced them (-004 F7)."""

NOT_ARTIFACTS = {
    # Metadata inputs and pure computations, recorded only inside a bound SlotRecord.
    "AvailabilityEvidence": "input metadata", "AvailabilityEnvelope": "computed value",
    "AnnouncementRepresentation": "input metadata", "Announcement": "input metadata",
    "BodySelection": "computed value", "AnnouncementAssessment": "computed value",
    # Engine inputs and the unbound engine result, recorded only inside a bound CorpusV2CaseRun.
    "CaseDocument": "engine input", "CorpusV2CaseEngineRun": "intermediate engine result",
    # The extraction layer is content-addressed by design (the no-duplicate-call invariant): its identity
    # is content hash + prompt + schema + model + parameters, all of which H covers. It is bound to -003
    # by CorpusV2CaseRun.extraction_identity_by_document and by the case runner's frozen-identity check.
    "FrozenPrompt": "frozen constant covered by H", "ExtractorConfig": "frozen constant covered by H",
    "ProviderRequest": "transport", "ProviderResult": "transport", "ExtractionAttempt": "content-addressed record",
    "ExtractionOutcome": "content-addressed result", "ValidatedItem": "content-addressed result",
    "ValidatedExtraction": "content-addressed result",
    # Parts of a bound CorpusV2PrimaryResults.
    "Ratio": "value", "HeadlineMetrics": "value",
    "PreregistrationBinding": "the binding itself",
    # -004 provenance and infrastructure: each is either content-addressed and hash-chained in the record store,
    # or a pure value recorded inside a bound artifact.
    "ExtractionProvenance": "recorded inside a bound CorpusV2CaseRun", "DerivedExtraction": "derived value",
    "TerminalExtraction": "read from the hash-chained store", "_StreamState": "private computation",
    "StoredRecord": "hash-chained store record", "ComponentManifest": "runtime identity value",
    "GitState": "runtime identity value", "RuntimeAttestation": "recorded inside bound run-level artifacts",
    "RawCapture": "hash-chained acquisition record", "AcquisitionPlan": "frozen plan value",
    "FilingRow": "parsed value", "SubmissionsPage": "parsed value", "IndexDocument": "parsed value",
    "FilingIndex": "parsed value", "ItemTwoZeroTwoStatement": "parsed value",
    "TransportResponse": "transport value", "PriceObservationRef": "recorded inside a bound PriceAcquisitionBundle",
    "DurableRecordDestination": "frozen owner choice covered by H", "OwnerChoices": "frozen owner choice covered by H",
    "AcquiredDocument": "recorded inside a bound, issued AcquiredCase",
    "PrimaryPricePlan": "frozen plan value covered by H", "PriceWindow": "frozen plan value covered by H",
    "PriceSecurityStatus": "recorded inside a bound PriceAcquisitionBundle",
    "RecordDestination": "store destination value",
    "StudyFrame": "frozen study value covered by H",
}


def _package_dataclasses():
    found = {}
    for info in pkgutil.walk_packages(package.__path__, prefix=f"{package.__name__}."):
        module = importlib.import_module(info.name)
        for name, obj in vars(module).items():
            if inspect.isclass(obj) and dataclasses.is_dataclass(obj) and obj.__module__ == module.__name__:
                found[name] = obj
    return found


class BindingCoverageTests(unittest.TestCase):
    def test_every_dataclass_in_the_package_is_classified(self) -> None:
        classes = set(_package_dataclasses())
        self.assertEqual(classes - PRIMARY_ARTIFACTS - set(NOT_ARTIFACTS), set(), "an unclassified dataclass")
        self.assertEqual(PRIMARY_ARTIFACTS - classes, set())

    def test_every_primary_artifact_has_a_required_binding_field(self) -> None:
        classes = _package_dataclasses()
        for name in sorted(PRIMARY_ARTIFACTS):
            with self.subTest(artifact=name):
                fields = {f.name: f for f in dataclasses.fields(classes[name])}
                self.assertIn("binding", fields)
                self.assertIs(fields["binding"].default, dataclasses.MISSING)
                self.assertIn(fields["binding"].type, (PreregistrationBinding, "PreregistrationBinding"))

    def test_every_primary_artifact_refuses_construction_without_a_binding(self) -> None:
        # Construct each with binding=None and placeholder values: the binding (or issuance) check runs first.
        classes = _package_dataclasses()
        for name in sorted(PRIMARY_ARTIFACTS):
            with self.subTest(artifact=name):
                cls = classes[name]
                kwargs = {f.name: None for f in dataclasses.fields(cls) if f.default is dataclasses.MISSING
                          and f.default_factory is dataclasses.MISSING}
                pattern = "issued only by" if name in ISSUED_ONLY else "PreregistrationBinding"
                with self.assertRaisesRegex(ValueError, pattern):
                    cls(**kwargs)

    def test_run_level_artifacts_record_their_runtime(self) -> None:
        classes = _package_dataclasses()
        for name in sorted(RUN_LEVEL_ARTIFACTS):
            with self.subTest(artifact=name):
                fields = {f.name: f for f in dataclasses.fields(classes[name])}
                self.assertIn("runtime", fields)
                self.assertIs(fields["runtime"].default, dataclasses.MISSING)

    def test_a_binding_names_id_sha_content_hash_and_both_frozen_identities(self) -> None:
        PreregistrationBinding("CORPUS-V2-PREREGISTRATION-TEST", "a" * 40, "b" * 64, "c" * 64, "d" * 64)
        for bad in (("", "a" * 40, "b" * 64, "c" * 64, "d" * 64), ("X", "abc1234", "b" * 64, "c" * 64, "d" * 64),
                    ("X", "a" * 40, "b" * 63, "c" * 64, "d" * 64), ("X", "A" * 40, "b" * 64, "c" * 64, "d" * 64),
                    ("X", "a" * 40, "b" * 64, "c" * 63, "d" * 64), ("X", "a" * 40, "b" * 64, "c" * 64, "d" * 63)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                PreregistrationBinding(*bad)
        with self.assertRaises(TypeError):
            PreregistrationBinding("X", "a" * 40, "b" * 64, "c" * 64)  # the transport identity is required

    def test_the_label_ledger_requires_a_binding(self) -> None:
        from investment_engine.evaluation.corpus_v2.labels import LabelLedger
        with self.assertRaises(ValueError):
            LabelLedger(None, primary_labeller_id="x")


if __name__ == "__main__":
    unittest.main()
