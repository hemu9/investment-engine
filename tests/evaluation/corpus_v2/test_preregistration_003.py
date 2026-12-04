"""CORPUS-V2-PREREGISTRATION-003: the record, the unchanged draw, the content
hash `H`, the append-only freeze ledger and `binding_for`."""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from investment_engine.evaluation import CORPUS_V1_EXPOSED_COMPANY_IDS
from investment_engine.evaluation.corpus_v2 import preregistration_003 as module
from investment_engine.evaluation.corpus_v2 import nyse_calendar
from investment_engine.evaluation.corpus_v2.extraction import EXTRACTION_PROMPT_003, EXTRACTOR_CONFIG_003
from investment_engine.evaluation.corpus_v2_preregistration import construct_corpus_v2_selection_draw

from tests.evaluation.test_corpus_v2_preregistration import _full_excluded_company_ids, _real_preregistration
from tests.categories import requires_corpus_v1
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

_FIELDS_CHANGED_FROM_002 = {
    "preregistration_id", "document_type", "missing_document_replacement_rule", "reporting_window_start",
    "reporting_window_end", "preregistered_at",
}


def _hash_with_labeller(labeller="test-labeller"):
    with mock.patch.object(module, "PRIMARY_LABELLER_ID", labeller):
        return module.content_hash_003()


class RecordTests(unittest.TestCase):
    def test_identity_supersession_and_prospective_window(self) -> None:
        record = module.preregistration_003()
        self.assertEqual(record.preregistration_id, "CORPUS-V2-PREREGISTRATION-003")
        self.assertEqual(module.SUPERSEDES_PREREGISTRATION_ID, "CORPUS-V2-PREREGISTRATION-002")
        self.assertEqual(record.reporting_window_start, record.preregistered_at)
        self.assertEqual(record.preregistered_at, module.PREREGISTERED_AT)
        self.assertEqual(record.reporting_window_end - record.reporting_window_start, dt.timedelta(days=270))
        self.assertGreater(record.preregistered_at, dt.datetime(2026, 10, 2, 12, tzinfo=dt.timezone.utc))  # after -002's freeze

    @requires_corpus_v1
    def test_only_identity_window_and_the_two_rule_texts_differ_from_002(self) -> None:
        current, previous = module.preregistration_003(), _real_preregistration()
        differing = {f.name for f in dataclasses.fields(current) if getattr(current, f.name) != getattr(previous, f.name)}
        self.assertEqual(differing, _FIELDS_CHANGED_FROM_002)

    @requires_corpus_v1
    def test_the_exclusion_literal_equals_the_derivation_002_used(self) -> None:
        self.assertEqual(module.EXCLUDED_COMPANY_IDS, _full_excluded_company_ids())

    @requires_corpus_v1
    def test_the_frozen_draw_is_unchanged_companies_and_order(self) -> None:
        draw = module.selection_draw_003()
        previous = construct_corpus_v2_selection_draw(
            preregistration=_real_preregistration(), draw_id="CORPUS-V2-DRAW-002",
            drawn_at=dt.datetime(2026, 10, 2, 12, tzinfo=dt.timezone.utc), recorded_at=dt.datetime(2026, 10, 2, 12, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(draw.draw_id, "CORPUS-V2-DRAW-003")
        self.assertEqual(draw.eligible_company_ids, previous.eligible_company_ids)
        self.assertEqual(draw.validation_selected_company_ids, previous.validation_selected_company_ids)
        self.assertEqual(draw.unallocated_reserve_company_ids, previous.unallocated_reserve_company_ids)
        self.assertEqual(draw.validation_selected_company_ids, ("IBM", "BA", "MSFT", "CSCO", "MMM", "GS", "DIS", "PG", "AXP", "V"))
        self.assertEqual(set(draw.unallocated_reserve_company_ids), {"CVX", "CRM", "CAT", "NKE", "INTC", "KO", "WBA", "VZ"})

    def test_issuer_ciks_are_frozen_for_exactly_the_validation_companies(self) -> None:
        self.assertEqual(set(module.VALIDATION_ISSUERS), set(module.selection_draw_003().validation_selected_company_ids))

    def test_the_calendar_covers_the_window_and_the_outcome_horizon(self) -> None:
        calendar = nyse_calendar.nyse_trading_calendar()
        end = module.preregistration_003().reporting_window_end
        session = calendar.first_session_at_or_after(end)
        self.assertIsNotNone(session)
        self.assertIsNotNone(calendar.session_offset(session, 10))


class ContentHashTests(unittest.TestCase):
    def test_the_hash_refuses_an_undesignated_primary_labeller(self) -> None:
        for missing in (None, ""):
            with self.subTest(labeller=missing), self.assertRaises(ValueError):
                _hash_with_labeller(missing)

    def test_the_hash_is_deterministic_and_covers_every_frozen_element(self) -> None:
        base = _hash_with_labeller()
        self.assertEqual(base, _hash_with_labeller())
        self.assertRegex(base, r"^[0-9a-f]{64}$")
        changes = {
            "labeller": lambda: mock.patch.object(module, "PRIMARY_LABELLER_ID", "someone-else"),
            "prompt": lambda: mock.patch.object(module, "EXTRACTION_PROMPT_003",
                                                dataclasses.replace(EXTRACTION_PROMPT_003, system=EXTRACTION_PROMPT_003.system + " ")),
            "model": lambda: mock.patch.object(module, "EXTRACTOR_CONFIG_003", dataclasses.replace(EXTRACTOR_CONFIG_003, model_id="other")),
            "window": lambda: mock.patch.object(module, "REPORTING_WINDOW_DAYS", 271),
            "t3": lambda: mock.patch.object(module, "PREREGISTERED_AT", module.PREREGISTERED_AT + dt.timedelta(hours=1)),
            "canonical forms": lambda: mock.patch.object(module, "CANONICAL_FORMS", {}),
            "screen": lambda: mock.patch.object(module, "SCREEN_ID", "OTHER"),
            "horizon": lambda: mock.patch.object(module, "OUTCOME_HORIZON_SESSIONS", 10),
            "issuers": lambda: mock.patch.object(module, "VALIDATION_ISSUERS", {}),
        }
        for name, patch in changes.items():
            with self.subTest(changed=name), mock.patch.object(module, "PRIMARY_LABELLER_ID", "test-labeller"), patch():
                self.assertNotEqual(module.content_hash_003(), base)

    def test_the_protocol_binds_the_recorded_development_acceptance(self) -> None:
        protocol = module.frozen_protocol_003()
        expected = hashlib.sha256(module.DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH.read_bytes()).hexdigest()
        self.assertEqual(protocol["development_acceptance"]["summary_sha256"], expected)
        self.assertEqual(protocol["extraction"]["prompt_sha256"], EXTRACTION_PROMPT_003.prompt_sha256)
        self.assertEqual(protocol["extraction"]["model_id"], "claude-opus-5-5")
        self.assertIsNone(protocol["engine"]["materiality_rule"])
        self.assertEqual(protocol["baselines"]["count"], 4)


class DevelopmentAcceptanceSummaryTests(unittest.TestCase):
    """The RFC-required live DEVELOPMENT acceptance, as recorded."""

    def setUp(self) -> None:
        self.summary = json.loads(module.DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH.read_text())

    def test_every_frozen_criterion_passed(self) -> None:
        self.assertEqual(self.summary["criteria"], {
            "A1_all_extractions_succeeded": True, "A2_known_answers": True, "A3_mcd_replay": True,
            "A4_rerun_made_zero_provider_calls": True,
        })
        self.assertEqual(self.summary["rerun_provider_calls"], 0)

    def test_it_ran_the_frozen_extractor_on_development_documents_only(self) -> None:
        self.assertEqual((self.summary["prompt_id"], self.summary["prompt_sha256"], self.summary["model_id"]),
                         (EXTRACTION_PROMPT_003.prompt_id, EXTRACTION_PROMPT_003.prompt_sha256, EXTRACTOR_CONFIG_003.model_id))
        companies = {d["document_version_id"].split("-")[0] for d in self.summary["documents"]}
        self.assertTrue(companies <= CORPUS_V1_EXPOSED_COMPANY_IDS)
        self.assertFalse(companies & set(module.selection_draw_003().validation_selected_company_ids))
        self.assertFalse(companies & set(module.selection_draw_003().unallocated_reserve_company_ids))


def _freeze_entry(**overrides):
    entry = {
        "entry_sequence": 3, "preregistration_id": module.PREREGISTRATION_ID, "entry_type": "FREEZE", "validity": "VALID",
        "commit_sha": "1" * 40, "content_hash": None, "declared_preregistered_at": module.PREREGISTERED_AT.isoformat(),
        "reporting_window_start": module.PREREGISTERED_AT.isoformat(),
        "earliest_server_side_record_at": (module.PREREGISTERED_AT - dt.timedelta(minutes=30)).isoformat(),
        "evidence": [], "superseded_by": None, "notes": "",
    }
    entry.update(overrides)
    return entry


class FreezeLedgerTests(unittest.TestCase):
    def _ledger(self, *extra):
        entries = json.loads(module.FREEZE_LEDGER_PATH.read_text())["entries"]
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "ledger.json"
        path.write_text(json.dumps({"entries": entries[:2] + list(extra)}))
        return path

    def test_the_historical_entries_are_preserved_verbatim(self) -> None:
        first, second = module.load_freeze_ledger()[:2]
        self.assertEqual((first["preregistration_id"], first["validity"], first["commit_sha"], first["earliest_server_side_record_at"],
                          first["declared_preregistered_at"]),
                         ("CORPUS-V2-PREREGISTRATION-001", "INVALID", "a04897e9f25b329b5b7c747d7a945bcd7c367c29",
                          "2026-09-30T23:32:20+00:00", "2026-09-30T00:00:00+00:00"))
        self.assertEqual((second["preregistration_id"], second["validity"], second["commit_sha"], second["earliest_server_side_record_at"],
                          second["declared_preregistered_at"]),
                         ("CORPUS-V2-PREREGISTRATION-002", "VALID", "0e537b1b2d76652baad9180923ec82d081a116b7",
                          "2026-10-01T23:45:48+00:00", "2026-10-02T12:00:00+00:00"))

    def test_a_valid_governing_freeze_issues_the_binding(self) -> None:
        with mock.patch.object(module, "PRIMARY_LABELLER_ID", "test-labeller"):
            h = module.content_hash_003()
            path = self._ledger(_freeze_entry(content_hash=h),
                                {"entry_sequence": 4, "preregistration_id": module.PREREGISTRATION_ID, "entry_type": "GOVERNANCE",
                                 "content_hash": h})
            binding = module.binding_for(path=path)
        self.assertEqual((binding.preregistration_id, binding.commit_sha, binding.content_hash), (module.PREREGISTRATION_ID, "1" * 40, h))

    def test_no_binding_without_a_valid_timely_matching_governing_freeze(self) -> None:
        with mock.patch.object(module, "PRIMARY_LABELLER_ID", "test-labeller"):
            h = module.content_hash_003()
            governance = {"entry_sequence": 4, "preregistration_id": module.PREREGISTRATION_ID, "entry_type": "GOVERNANCE", "content_hash": h}
            refused = {
                "not frozen": self._ledger(),
                "late server record": self._ledger(_freeze_entry(
                    content_hash=h, earliest_server_side_record_at=(module.PREREGISTERED_AT + dt.timedelta(seconds=1)).isoformat()), governance),
                "invalid": self._ledger(_freeze_entry(content_hash=h, validity="INVALID"), governance),
                "hash drift": self._ledger(_freeze_entry(content_hash="0" * 64), governance),
                "declared instant differs": self._ledger(_freeze_entry(
                    content_hash=h, declared_preregistered_at=(module.PREREGISTERED_AT + dt.timedelta(hours=1)).isoformat()), governance),
                "not merged": self._ledger(_freeze_entry(content_hash=h)),
                "merged with another hash": self._ledger(_freeze_entry(content_hash=h), dict(governance, content_hash="0" * 64)),
            }
            for name, path in refused.items():
                with self.subTest(case=name), self.assertRaises(module.FreezeLedgerError):
                    module.binding_for(path=path)
            # Pre-merge checks may skip governance, never validity or the hash.
            binding = module.binding_for(path=self._ledger(_freeze_entry(content_hash=h)), require_governing=False)
            self.assertEqual(binding.content_hash, h)
            with self.assertRaises(module.FreezeLedgerError):
                module.binding_for("CORPUS-V2-PREREGISTRATION-002", path=self._ledger(_freeze_entry(content_hash=h), governance))

    def test_ledger_entries_are_consecutive_and_unique(self) -> None:
        with self.assertRaises(module.FreezeLedgerError):
            module.load_freeze_ledger(self._ledger(_freeze_entry(entry_sequence=5)))
        with self.assertRaises(module.FreezeLedgerError):
            module.load_freeze_ledger(self._ledger(_freeze_entry(), _freeze_entry(entry_sequence=4)))


if __name__ == "__main__":
    unittest.main()
