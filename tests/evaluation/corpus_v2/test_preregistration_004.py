"""CORPUS-V2-PREREGISTRATION-004: the record, the unchanged draw, the content
hash `H`, the owner choices, -003's preservation, and `binding_for` with
runtime verification (F7)."""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from investment_engine.evaluation.corpus_v2 import preregistration_003 as p3
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, verified_runtime
from investment_engine.evaluation.corpus_v2.extraction import EXTRACTOR_CONFIG_004
from investment_engine.evaluation.corpus_v2.runtime import RuntimeVerificationError, processing_manifest, transport_manifest
from investment_engine.evaluation.corpus_v2.screening import RawChangeScreening, ScreenDisposition, ScreenReason
from investment_engine.change_discovery import ComparabilityStatus
from investment_engine.evaluation.corpus_v2_preregistration import construct_corpus_v2_selection_draw

from tests.evaluation.corpus_v2.git_fixtures import IsolatedGit
from tests.evaluation.corpus_v2.test_runtime import make_checkout
from tests.evaluation.test_corpus_v2_preregistration import _real_preregistration

T4 = dt.datetime(2026, 10, 10, 12, tzinfo=dt.timezone.utc)
_CHANGED_FROM_003 = {
    "preregistration_id", "document_type", "missing_document_replacement_rule", "reporting_window_start",
    "reporting_window_end", "preregistered_at",
}


def declared(t4=T4):
    return mock.patch.object(p4, "PREREGISTERED_AT", t4)


class RecordTests(unittest.TestCase):
    def test_nothing_can_be_hashed_or_drawn_before_t4_is_declared(self):
        self.assertIsNone(p4.PREREGISTERED_AT)
        for function in (p4.preregistration_004, p4.selection_draw_004, p4.content_hash_004):
            with self.subTest(function=function.__name__), self.assertRaises(p4.NotYetDeclaredError):
                function()

    def test_identity_supersession_and_a_window_starting_at_t4(self):
        with declared():
            record = p4.preregistration_004()
        self.assertEqual(record.preregistration_id, "CORPUS-V2-PREREGISTRATION-004")
        self.assertEqual(p4.SUPERSEDES_PREREGISTRATION_ID, "CORPUS-V2-PREREGISTRATION-003")
        self.assertEqual((record.preregistered_at, record.reporting_window_start), (T4, T4))
        self.assertEqual(record.reporting_window_end - record.reporting_window_start, dt.timedelta(days=270))

    def test_only_identity_window_and_the_two_rule_texts_differ_from_003(self):
        with declared():
            current = p4.preregistration_004()
        previous = p3.preregistration_003()
        differing = {f.name for f in dataclasses.fields(current) if getattr(current, f.name) != getattr(previous, f.name)}
        self.assertEqual(differing, _CHANGED_FROM_003)

    def test_the_company_draw_is_byte_for_byte_unchanged(self):
        with declared():
            draw = p4.selection_draw_004()
        previous = p3.selection_draw_003()
        original = construct_corpus_v2_selection_draw(preregistration=_real_preregistration(), draw_id="CORPUS-V2-DRAW-002",
                                                      drawn_at=T4, recorded_at=T4)
        for other in (previous, original):
            self.assertEqual(draw.eligible_company_ids, other.eligible_company_ids)
            self.assertEqual(draw.eligible_company_ids_hash, other.eligible_company_ids_hash)
            self.assertEqual(draw.validation_selected_company_ids, other.validation_selected_company_ids)
            self.assertEqual(draw.unallocated_reserve_company_ids, other.unallocated_reserve_company_ids)
        self.assertEqual(draw.validation_selected_company_ids, ("IBM", "BA", "MSFT", "CSCO", "MMM", "GS", "DIS", "PG", "AXP", "V"))
        self.assertEqual(json.dumps(draw.unallocated_reserve_company_ids), json.dumps(previous.unallocated_reserve_company_ids))

    def test_acquisition_plans_cover_exactly_the_validation_issuers(self):
        with declared():
            plans = p4.acquisition_plans()
        self.assertEqual(set(plans), set(p4.VALIDATION_ISSUERS))
        self.assertEqual({t: p.issuer_cik for t, p in plans.items()}, {t: cik for t, (cik, _) in p4.VALIDATION_ISSUERS.items()})
        self.assertTrue(all(p.window_start == T4 and p.baseline_count == 4 for p in plans.values()))


class OwnerChoiceTests(unittest.TestCase):
    def test_the_owner_choices_are_frozen_and_agree_with_the_extractor(self):
        choices = p4.OWNER_CHOICES
        self.assertEqual((choices.primary_labeller_id, choices.extraction_model_id, choices.extraction_effort),
                         ("hemu9", "claude-opus-5-5", "high"))
        self.assertEqual((EXTRACTOR_CONFIG_004.model_id, EXTRACTOR_CONFIG_004.effort, EXTRACTOR_CONFIG_004.max_tokens),
                         ("claude-opus-5-5", "high", 16000))
        self.assertTrue(choices.durable_record_destination.remote_url.startswith("https://github.com/hemu9/"))
        self.assertEqual(len(choices.approved_rule_corrections), 4)

    def test_a_mismatched_extractor_cannot_be_hashed(self):
        with declared(), mock.patch.object(p4, "EXTRACTOR_CONFIG_004", dataclasses.replace(EXTRACTOR_CONFIG_004, effort="max")):
            with self.assertRaises(ValueError):
                p4.content_hash_004()


class ContentHashTests(unittest.TestCase):
    def test_the_hash_is_deterministic_and_covers_the_new_frozen_elements(self):
        with declared():
            base = p4.content_hash_004()
            self.assertEqual(base, p4.content_hash_004())
            protocol = p4.frozen_protocol_004()
        self.assertRegex(base, r"^[0-9a-f]{64}$")
        self.assertIn("acquisition", protocol)
        self.assertIn("runtime", protocol)
        self.assertEqual(protocol["extraction"]["max_attempts_total_per_identity"], 3)
        self.assertEqual(protocol["labels"]["primary_labeller_id"], "hemu9")
        changes = {
            "t4": lambda: mock.patch.object(p4, "PREREGISTERED_AT", T4 + dt.timedelta(hours=1)),
            "labeller": lambda: mock.patch.object(p4, "OWNER_CHOICES", dataclasses.replace(p4.OWNER_CHOICES, primary_labeller_id="x")),
            "destination": lambda: mock.patch.object(p4, "OWNER_CHOICES", dataclasses.replace(
                p4.OWNER_CHOICES, durable_record_destination=dataclasses.replace(p4.OWNER_CHOICES.durable_record_destination, branch="b"))),
            "item 2.02 rule": lambda: mock.patch.object(p4.edgar, "_STATEMENT_DATE", __import__("re").compile("x")),
            "official formats": lambda: mock.patch.object(p4.edgar, "_OFFICIAL_FORMATS", (".htm",)),
            "window": lambda: mock.patch.object(p4, "REPORTING_WINDOW_DAYS", 271),
        }
        for name, patch in changes.items():
            with self.subTest(changed=name), declared(), patch():
                self.assertNotEqual(p4.content_hash_004(), base)

    def test_the_protocol_binds_the_recorded_development_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "summary.json"
            other.write_text("{}\n")
            with declared():
                base = p4.content_hash_004()
                with mock.patch.object(p4, "DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH", other):
                    self.assertNotEqual(p4.content_hash_004(), base)


class PreservationTests(unittest.TestCase):
    def test_003_is_preserved_and_issues_no_primary_binding(self):
        freeze_003 = next(e for e in p3.load_freeze_ledger() if e["preregistration_id"] == p3.PREREGISTRATION_ID and e["entry_type"] == "FREEZE")
        self.assertEqual(p3.content_hash_003(), freeze_003["content_hash"])
        with self.assertRaisesRegex(p3.FreezeLedgerError, "issues no primary binding"):
            p3.binding_for()


def _ledger(directory: Path, *extra) -> Path:
    entries = json.loads(p3.FREEZE_LEDGER_PATH.read_text())["entries"]
    path = directory / "ledger.json"
    path.write_text(json.dumps({"entries": entries + [dict(e, entry_sequence=len(entries) + i + 1) for i, e in enumerate(extra)]}))
    return path


class BindingTests(unittest.TestCase):
    """`binding_for` issues a primary binding only for a valid, governing
    freeze run from the exact frozen, clean implementation."""

    def _entries(self, h, identity, transport, **freeze_overrides):
        freeze = {"preregistration_id": p4.PREREGISTRATION_ID, "entry_type": "FREEZE", "validity": "VALID", "commit_sha": "4" * 40,
                  "content_hash": h, "processing_identity": identity, "transport_identity": transport,
                  "declared_preregistered_at": T4.isoformat(),
                  "earliest_server_side_record_at": (T4 - dt.timedelta(hours=1)).isoformat()}
        freeze.update(freeze_overrides)
        governance = {"preregistration_id": p4.PREREGISTRATION_ID, "entry_type": "GOVERNANCE", "content_hash": h,
                      "processing_identity": identity, "transport_identity": transport}
        return freeze, governance

    def test_a_valid_governing_freeze_from_the_frozen_clean_checkout_issues_a_verified_binding(self):
        with IsolatedGit() as git, declared():
            repository, package = make_checkout(git.root / "checkout")
            identity, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            h = p4.content_hash_004()
            path = _ledger(git.root, *self._entries(h, identity, transport))
            binding = p4.binding_for(path=path, package_root=package, repository_root=repository)
            self.assertEqual((binding.preregistration_id, binding.content_hash, binding.processing_identity, binding.transport_identity),
                             (p4.PREREGISTRATION_ID, h, identity, transport))
            self.assertTrue(verified_runtime(binding).is_verified)
            RawChangeScreening(binding, "C", "X", "M", ScreenDisposition.SCREENED_IN, ScreenReason.CHANGED_COMPARABLE_HIGH_EVIDENCE,
                               ComparabilityStatus.COMPARABLE)  # a primary artifact can now be built

    def test_no_primary_binding_without_a_valid_timely_matching_governing_freeze(self):
        with IsolatedGit() as git, declared():
            repository, package = make_checkout(git.root / "checkout")
            identity, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            h = p4.content_hash_004()
            freeze, governance = self._entries(h, identity, transport)
            late = dict(freeze, earliest_server_side_record_at=(T4 + dt.timedelta(seconds=1)).isoformat())
            refused = {
                "not frozen": (),
                "late server record": (late, governance),
                "invalid": (dict(freeze, validity="INVALID"), governance),
                "hash drift": (dict(freeze, content_hash="0" * 64), governance),
                "no processing identity": (dict(freeze, processing_identity=None), governance),
                "no transport identity (F11)": (dict(freeze, transport_identity=None), governance),
                "not merged": (freeze,),
                "merged with another processing identity": (freeze, dict(governance, processing_identity="9" * 64)),
                "merged with another transport identity (F11)": (freeze, dict(governance, transport_identity="9" * 64)),
            }
            for name, entries in refused.items():
                with self.subTest(case=name), self.assertRaises(p3.FreezeLedgerError):
                    p4.binding_for(path=_ledger(git.root, *entries), package_root=package, repository_root=repository)

    def test_a_changed_or_dirty_implementation_never_receives_a_primary_binding(self):
        with IsolatedGit() as git, declared():
            repository, package = make_checkout(git.root / "checkout")
            identity, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            path = _ledger(git.root, *self._entries(p4.content_hash_004(), identity, transport))
            (package / "engine.py").write_text("RULE = 2\n")
            with self.assertRaises(RuntimeVerificationError):
                p4.binding_for(path=path, package_root=package, repository_root=repository)
            subprocess.run(["git", "-C", str(repository), "commit", "-qam", "changed after the freeze"], check=True)
            with self.assertRaises(RuntimeVerificationError):
                p4.binding_for(path=path, package_root=package, repository_root=repository)

    def test_changed_transport_code_never_receives_a_primary_binding(self):
        # F11: the transport is outside the processing manifest, but frozen as its own identity.
        with IsolatedGit() as git, declared():
            repository, package = make_checkout(git.root / "checkout")
            identity, transport = processing_manifest(package).sha256, transport_manifest(package).sha256
            path = _ledger(git.root, *self._entries(p4.content_hash_004(), identity, transport))
            (package / "evaluation" / "corpus_v2" / "acquisition" / "transport.py").write_text("UA = 'changed'\n")
            subprocess.run(["git", "-C", str(repository), "commit", "-qam", "transport changed after the freeze"], check=True)
            self.assertEqual(processing_manifest(package).sha256, identity)
            with self.assertRaisesRegex(RuntimeVerificationError, "acquisition transport"):
                p4.binding_for(path=path, package_root=package, repository_root=repository)

    def test_a_hand_built_004_binding_cannot_produce_primary_artifacts(self):
        forged = PreregistrationBinding(p4.PREREGISTRATION_ID, "5" * 40, "6" * 64, "7" * 64, "8" * 64)
        with self.assertRaisesRegex(ValueError, "not issued and verified"):
            RawChangeScreening(forged, "C", "X", "M", ScreenDisposition.SCREENED_IN, ScreenReason.CHANGED_COMPARABLE_HIGH_EVIDENCE,
                               ComparabilityStatus.COMPARABLE)


if __name__ == "__main__":
    unittest.main()
