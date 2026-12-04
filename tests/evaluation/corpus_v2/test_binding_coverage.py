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
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

PRIMARY_ARTIFACTS = {
    "SlotRecord", "SlotUnavailability", "RawChangeScreening", "CorpusV2BenchmarkA", "CorpusV2CaseRun",
    "ReferenceDevelopmentLabel", "ReferenceStepCompleted", "CandidateLabel", "LabelLock", "PriceAcquisitionRecord",
    "CorpusV2OutcomeMeasurement", "CorpusV2PrimaryResults",
}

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
}


def _package_dataclasses():
    found = {}
    for info in pkgutil.iter_modules(package.__path__):
        module = importlib.import_module(f"{package.__name__}.{info.name}")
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
        # Construct each with binding=None and placeholder values: the binding check runs first.
        classes = _package_dataclasses()
        for name in sorted(PRIMARY_ARTIFACTS):
            with self.subTest(artifact=name):
                cls = classes[name]
                kwargs = {f.name: None for f in dataclasses.fields(cls) if f.default is dataclasses.MISSING
                          and f.default_factory is dataclasses.MISSING}
                with self.assertRaisesRegex(ValueError, "PreregistrationBinding"):
                    cls(**kwargs)

    def test_a_binding_names_id_full_sha_and_content_hash(self) -> None:
        PreregistrationBinding("CORPUS-V2-PREREGISTRATION-003", "a" * 40, "b" * 64)
        for bad in (("", "a" * 40, "b" * 64), ("X", "abc1234", "b" * 64), ("X", "a" * 40, "b" * 63), ("X", "A" * 40, "b" * 64)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                PreregistrationBinding(*bad)

    def test_the_label_ledger_requires_a_binding(self) -> None:
        from investment_engine.evaluation.corpus_v2.labels import LabelLedger
        with self.assertRaises(ValueError):
            LabelLedger(None, primary_labeller_id="x")


if __name__ == "__main__":
    unittest.main()
