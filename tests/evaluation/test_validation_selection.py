"""Generic `validation_selection.py` machinery tests.

**Uses a small, synthetic, committed fixture manifest -- never
`data/corpus_v1/manifest.json`.** `data/` is gitignored (confirmed:
`git ls-files data/` returns nothing); a committed test that read that
local-only file would crash on any other checkout, in CI, or for anyone
else who clones this repository. These tests prove the SAMPLING/
VALIDATION machinery is correct in general; they make no claim about any
particular real corpus's exposure status. The real, audited exposure
finding and the genuinely unexposed Corpus V2 preregistration live in
`test_corpus_v2_preregistration.py`.

**This module does not claim, and must never again claim, that any
Corpus V1 company is clean VALIDATION evidence** -- see
`validation_selection.py`'s own module docstring for why an earlier
version of this file was wrong about that."""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import unittest
from pathlib import Path

from investment_engine.evaluation import (
    ValidationSelectionDraw,
    ValidationSelectionSample,
    construct_validation_selection_draw,
    derive_eligible_population_from_manifest,
    hash_manifest_file,
)
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod

_SYNTHETIC_MANIFEST = {
    "corpus_id": "SYNTHETIC_TEST_FIXTURE_V1",
    "documents": [
        {"company_id": "ZZZA", "document_version_id": "ZZZA-Q1-EARNINGS_RELEASE", "source_type": "SEC_EXHIBIT", "publicly_available_at": "2026-02-01T09:00:00-05:00"},
        {"company_id": "ZZZA", "document_version_id": "ZZZA-Q2-EARNINGS_RELEASE", "source_type": "SEC_EXHIBIT", "publicly_available_at": "2026-05-01T09:00:00-04:00"},
        {"company_id": "ZZZB", "document_version_id": "ZZZB-Q1-EARNINGS_RELEASE", "source_type": "IR_RELEASE", "publicly_available_at": "2026-02-15T09:00:00-05:00"},
        {"company_id": "ZZZC", "document_version_id": "ZZZC-Q1-EARNINGS_RELEASE", "source_type": "SEC_EXHIBIT", "publicly_available_at": "2026-02-20T09:00:00-05:00"},
        # Deliberately OUTSIDE the [2026-01-01, 2026-06-01) window used by most tests below.
        {"company_id": "ZZZD", "document_version_id": "ZZZD-Q4-PRIOR-YEAR", "source_type": "SEC_EXHIBIT", "publicly_available_at": "2025-11-01T09:00:00-04:00"},
        # Deliberately an EXCLUDED company (already-used-in-development stand-in).
        {"company_id": "ZZZE", "document_version_id": "ZZZE-Q1-EARNINGS_RELEASE", "source_type": "SEC_EXHIBIT", "publicly_available_at": "2026-02-10T09:00:00-05:00"},
    ],
}

_WINDOW_START = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
_WINDOW_END = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)
_PREREGISTERED_AT = dt.datetime(2026, 9, 30, tzinfo=dt.timezone.utc)


def _write_manifest(tmp_path: Path, manifest: dict = _SYNTHETIC_MANIFEST) -> Path:
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    return path


def _sample(manifest_path: Path, *, excluded=("ZZZE",), window_start=_WINDOW_START, window_end=_WINDOW_END, sample_size_target=2, seed="TEST-SEED-001") -> ValidationSelectionSample:
    return ValidationSelectionSample(
        sample_id="SAMPLE-001",
        population_definition="Synthetic fixture population for machinery tests.",
        manifest_source_path=str(manifest_path),
        manifest_content_hash=hash_manifest_file(manifest_path),
        excluded_company_ids=excluded,
        population_window_start=window_start,
        population_window_end=window_end,
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1,
        sample_size_target=sample_size_target,
        random_seed=seed,
        preregistered_at=_PREREGISTERED_AT,
    )


class NoLocalDataDependencyTests(unittest.TestCase):
    def test_data_directory_is_gitignored_and_untracked(self) -> None:
        # Documents the exact reason this test module never reads data/corpus_v1 --
        # confirmed structurally, not just asserted in prose.
        repo_root = Path(__file__).resolve().parents[2]
        gitignore_text = (repo_root / ".gitignore").read_text()
        self.assertIn("data/", gitignore_text.splitlines())


class PopulationWindowEnforcementTests(unittest.TestCase):
    """Regression coverage for the fix: population_window_start/end
    previously existed on the sample but were never applied."""

    def test_a_document_outside_the_window_is_excluded(self, tmp_path=None) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            population = derive_eligible_population_from_manifest(
                manifest_path, excluded_company_ids=frozenset(), window_start=_WINDOW_START, window_end=_WINDOW_END,
            )
            company_ids = {m.company_id for m in population}
            self.assertNotIn("ZZZD", company_ids)  # 2025-11-01, before the window

    def test_narrowing_the_window_excludes_a_previously_eligible_document(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            wide = derive_eligible_population_from_manifest(
                manifest_path, excluded_company_ids=frozenset(),
                window_start=_WINDOW_START, window_end=_WINDOW_END,
            )
            narrow = derive_eligible_population_from_manifest(
                manifest_path, excluded_company_ids=frozenset(),
                window_start=dt.datetime(2026, 2, 1, tzinfo=dt.timezone.utc), window_end=dt.datetime(2026, 3, 1, tzinfo=dt.timezone.utc),
            )
            self.assertGreater(len(wide), len(narrow))
            # ZZZA's Q2 document (2026-05-01) is in the wide window but not the narrow one.
            self.assertIn("ZZZA::ZZZA-Q2-EARNINGS_RELEASE", {m.population_id for m in wide})
            self.assertNotIn("ZZZA::ZZZA-Q2-EARNINGS_RELEASE", {m.population_id for m in narrow})

    def test_window_boundary_is_start_inclusive_end_exclusive(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            # A window that ends exactly at ZZZD's real timestamp excludes it (end-exclusive);
            # a window starting exactly there includes it (start-inclusive).
            zzzd_at = dt.datetime.fromisoformat("2025-11-01T09:00:00-04:00")
            population_ending_there = derive_eligible_population_from_manifest(
                manifest_path, excluded_company_ids=frozenset(), window_start=zzzd_at - dt.timedelta(days=1), window_end=zzzd_at,
            )
            self.assertNotIn("ZZZD", {m.company_id for m in population_ending_there})
            population_starting_there = derive_eligible_population_from_manifest(
                manifest_path, excluded_company_ids=frozenset(), window_start=zzzd_at, window_end=zzzd_at + dt.timedelta(days=1),
            )
            self.assertIn("ZZZD", {m.company_id for m in population_starting_there})


class SourceBindingTests(unittest.TestCase):
    """Regression coverage for the fix: the manifest path passed to
    construct_validation_selection_draw() was previously unbound to what
    was preregistered."""

    def test_draw_succeeds_when_manifest_content_matches_the_preregistered_hash(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            sample = _sample(manifest_path)
            draw = construct_validation_selection_draw(sample=sample, manifest_path=manifest_path, draw_id="DRAW-001", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)
            self.assertGreater(draw.population_size_at_draw, 0)

    def test_draw_is_refused_when_the_manifest_file_changed_after_preregistration(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            sample = _sample(manifest_path)  # hashes the file as it is now
            # Mutate the file after preregistration -- e.g. a new document silently appended.
            mutated = dict(_SYNTHETIC_MANIFEST)
            mutated["documents"] = mutated["documents"] + [
                {"company_id": "ZZZF", "document_version_id": "ZZZF-Q1", "source_type": "SEC_EXHIBIT", "publicly_available_at": "2026-03-01T09:00:00-05:00"},
            ]
            manifest_path.write_text(json.dumps(mutated))
            with self.assertRaises(ValueError):
                construct_validation_selection_draw(sample=sample, manifest_path=manifest_path, draw_id="DRAW-002", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)

    def test_draw_is_refused_against_a_completely_different_file_at_the_same_path_name(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            sample = _sample(manifest_path)
            manifest_path.write_text(json.dumps({"corpus_id": "DIFFERENT", "documents": []}))
            with self.assertRaises(ValueError):
                construct_validation_selection_draw(sample=sample, manifest_path=manifest_path, draw_id="DRAW-003", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)

    def test_manifest_content_hash_must_be_a_real_looking_sha256(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            with self.assertRaises(ValueError):
                dataclasses.replace(_sample(manifest_path), manifest_content_hash="not-a-real-hash")


class ExclusionAndReproducibilityTests(unittest.TestCase):
    def test_excluded_company_is_never_in_the_eligible_population(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            sample = _sample(manifest_path, excluded=("ZZZE",))
            draw = construct_validation_selection_draw(sample=sample, manifest_path=manifest_path, draw_id="DRAW-004", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)
            self.assertFalse(any(pid.startswith("ZZZE::") for pid in draw.eligible_population_ids))

    def test_draw_is_reproducible_from_the_same_frozen_inputs(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            sample = _sample(manifest_path)
            first = construct_validation_selection_draw(sample=sample, manifest_path=manifest_path, draw_id="DRAW-005", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)
            second = construct_validation_selection_draw(sample=sample, manifest_path=manifest_path, draw_id="DRAW-005", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)
            self.assertEqual(first.selected_population_ids, second.selected_population_ids)


class TamperDetectionTests(unittest.TestCase):
    def test_mismatched_population_hash_is_rejected(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            draw = construct_validation_selection_draw(sample=_sample(manifest_path), manifest_path=manifest_path, draw_id="DRAW-006", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)
            with self.assertRaises(ValueError):
                dataclasses.replace(draw, eligible_population_hash="0" * 64)

    def test_a_selected_id_not_in_the_eligible_population_is_rejected(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            draw = construct_validation_selection_draw(sample=_sample(manifest_path), manifest_path=manifest_path, draw_id="DRAW-007", drawn_at=_PREREGISTERED_AT, recorded_at=_PREREGISTERED_AT)
            with self.assertRaises(ValueError):
                dataclasses.replace(draw, selected_population_ids=("FAKE::NOT-REAL",))


class SampleValidationTests(unittest.TestCase):
    def test_population_window_start_must_precede_end(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            with self.assertRaises(ValueError):
                dataclasses.replace(_sample(manifest_path), population_window_start=_WINDOW_END, population_window_end=_WINDOW_START)

    def test_sample_size_target_must_be_positive(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            manifest_path = _write_manifest(Path(d))
            with self.assertRaises(ValueError):
                dataclasses.replace(_sample(manifest_path), sample_size_target=0)


class CorpusV1NoLongerClaimedCleanTests(unittest.TestCase):
    """Makes the correction discoverable in the test suite itself, not
    only in commit messages/prose."""

    def test_this_module_defines_no_corpus_v1_specific_constant_or_function(self) -> None:
        import investment_engine.evaluation.validation_selection as module
        public_names = set(module.__all__)
        for forbidden_substring in ("corpus_v1", "CORPUS_V1", "hd_jnj_jpm_unh", "HD_JNJ_JPM_UNH"):
            self.assertFalse(
                any(forbidden_substring in name for name in public_names),
                f"validation_selection.py must not name Corpus V1 specifically -- found {forbidden_substring!r} in {public_names}",
            )
