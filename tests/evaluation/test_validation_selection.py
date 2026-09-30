"""The frozen `EvaluationPartition.VALIDATION` selection draw.

**Selection only -- no case is evaluated here.** This module constructs
and locks in the real, reproducible draw over the real
`data/corpus_v1/manifest.json` corpus, excluding every company_id
already used while building any of the 13 DEVELOPMENT cases. It does
not run Benchmark A or the full engine against any selected identifier,
does not inspect any selected company's subsequent evidence beyond what
is needed to name it, and does not read any outcome of any kind.

`_already_used_in_development_company_ids()` derives the exclusion set
from the REAL `build_corpus()`/`build_bridge_variant_cases()` calls --
never a hand-typed, driftable literal list, so it can never silently go
stale as the DEVELOPMENT corpus grows."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest
from pathlib import Path

from investment_engine.evaluation import (
    ValidationSelectionDraw,
    ValidationSelectionSample,
    construct_validation_selection_draw,
    derive_eligible_population_from_manifest,
)
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod

from tests.evaluation.corpus_cases import build_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases

_MANIFEST_PATH = Path(__file__).resolve().parents[2] / "data" / "corpus_v1" / "manifest.json"

_PREREGISTERED_AT = dt.datetime(2026, 9, 30, tzinfo=dt.timezone.utc)
_DRAWN_AT = dt.datetime(2026, 9, 30, tzinfo=dt.timezone.utc)


def _already_used_in_development_company_ids() -> frozenset:
    """The real, current set of company_ids used anywhere in the 13
    DEVELOPMENT cases -- derived by actually building the corpus, not by
    maintaining a separate list that could drift out of sync with it."""
    cases = [c for c, _ in build_corpus()] + [c for c, _ in build_bridge_variant_cases()]
    return frozenset(c.company_id for c in cases)


def _preregistered_sample(sample_size_target: int = 4, seed: str = "EVALUATION_FOUNDATION_VALIDATION_DRAW_001") -> ValidationSelectionSample:
    return ValidationSelectionSample(
        sample_id="VALIDATION-SAMPLE-001",
        population_definition=(
            "Every (company_id, document_version_id) pair in data/corpus_v1/manifest.json whose "
            "company_id was not already used in constructing any DEVELOPMENT case "
            "(tests.evaluation.corpus_cases.build_corpus() / corpus_cases_bridge.build_bridge_variant_cases())."
        ),
        manifest_source_path=str(_MANIFEST_PATH),
        excluded_company_ids=tuple(sorted(_already_used_in_development_company_ids())),
        population_window_start=dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc),
        population_window_end=dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc),
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1,
        sample_size_target=sample_size_target,
        random_seed=seed,
        preregistered_at=_PREREGISTERED_AT,
    )


class ContaminationAuditTests(unittest.TestCase):
    def test_all_13_development_cases_are_accounted_for(self) -> None:
        cases = [c for c, _ in build_corpus()] + [c for c, _ in build_bridge_variant_cases()]
        self.assertEqual(len(cases), 13)

    def test_the_real_manifest_has_ten_companies_six_already_used(self) -> None:
        import json
        manifest = json.loads(_MANIFEST_PATH.read_text())
        manifest_company_ids = {d["company_id"] for d in manifest["documents"]}
        self.assertEqual(manifest_company_ids, {"AMGN", "DOW", "HD", "HON", "JNJ", "JPM", "MCD", "TRV", "UNH", "WMT"})
        already_used = _already_used_in_development_company_ids()
        overlap = manifest_company_ids & already_used
        self.assertEqual(overlap, {"AMGN", "DOW", "HON", "MCD", "TRV", "WMT"})
        unexposed = manifest_company_ids - already_used
        self.assertEqual(unexposed, {"HD", "JNJ", "JPM", "UNH"})


class EligiblePopulationTests(unittest.TestCase):
    def test_eligible_population_excludes_every_already_used_company(self) -> None:
        excluded = _already_used_in_development_company_ids()
        population = derive_eligible_population_from_manifest(_MANIFEST_PATH, excluded_company_ids=excluded)
        population_company_ids = {m.company_id for m in population}
        self.assertEqual(population_company_ids & excluded, set())

    def test_eligible_population_is_exactly_the_four_unexposed_companies_two_documents_each(self) -> None:
        excluded = _already_used_in_development_company_ids()
        population = derive_eligible_population_from_manifest(_MANIFEST_PATH, excluded_company_ids=excluded)
        self.assertEqual(len(population), 8)
        self.assertEqual({m.company_id for m in population}, {"HD", "JNJ", "JPM", "UNH"})

    def test_population_is_canonically_sorted_and_deduplicated(self) -> None:
        excluded = _already_used_in_development_company_ids()
        population = derive_eligible_population_from_manifest(_MANIFEST_PATH, excluded_company_ids=excluded)
        ids = [m.population_id for m in population]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(set(ids)), len(ids))


class FrozenDrawTests(unittest.TestCase):
    """Locks in the real, reproducible draw. If this ever fails, either
    the manifest changed, the DEVELOPMENT corpus's own company_ids
    changed, or the sampling primitive changed -- any of which is worth
    knowing about explicitly, not silently re-drawing a different sample
    under the same frozen seed."""

    def test_the_frozen_draw_selects_exactly_this_real_reproducible_sample(self) -> None:
        draw = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        self.assertEqual(draw.population_size_at_draw, 8)
        self.assertEqual(
            draw.eligible_population_hash,
            "8549ddc5b64c6013182a80c6634c3b7a1ca9c31971c2855baf6539e416d05d91",
        )
        self.assertEqual(
            draw.selected_population_ids,
            ("JPM::JPM-Q4FY2025-EARNINGS_RELEASE", "UNH::UNH-Q1FY2026-EARNINGS_RELEASE",
             "JNJ::JNJ-Q1FY2026-EARNINGS_RELEASE", "HD::HD-Q4FY2025-EARNINGS_RELEASE"),
        )
        # Every selected company_id is genuinely unexposed.
        selected_company_ids = {pid.split("::")[0] for pid in draw.selected_population_ids}
        self.assertEqual(selected_company_ids, {"HD", "JNJ", "JPM", "UNH"})

    def test_the_draw_is_reproducible_from_the_same_frozen_inputs(self) -> None:
        first = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        second = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        self.assertEqual(first.eligible_population_ids, second.eligible_population_ids)
        self.assertEqual(first.selected_population_ids, second.selected_population_ids)

    def test_a_different_seed_selects_a_different_sample(self) -> None:
        draw_a = construct_validation_selection_draw(
            sample=_preregistered_sample(seed="SEED-A"), manifest_path=_MANIFEST_PATH,
            draw_id="DRAW-A", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        draw_b = construct_validation_selection_draw(
            sample=_preregistered_sample(seed="SEED-B"), manifest_path=_MANIFEST_PATH,
            draw_id="DRAW-B", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        self.assertEqual(draw_a.eligible_population_ids, draw_b.eligible_population_ids)  # same population
        self.assertNotEqual(draw_a.selected_population_ids, draw_b.selected_population_ids)  # different sample


class TamperDetectionTests(unittest.TestCase):
    def test_mismatched_population_hash_is_rejected(self) -> None:
        draw = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        with self.assertRaises(ValueError):
            dataclasses.replace(draw, eligible_population_hash="0" * 64)

    def test_mismatched_population_size_is_rejected(self) -> None:
        draw = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        with self.assertRaises(ValueError):
            dataclasses.replace(draw, population_size_at_draw=999)

    def test_a_selected_id_not_in_the_eligible_population_is_rejected(self) -> None:
        draw = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        with self.assertRaises(ValueError):
            dataclasses.replace(draw, selected_population_ids=("FAKE::NOT-REAL",))

    def test_a_hand_edited_selection_not_matching_the_hash_reproduction_is_rejected(self) -> None:
        draw = construct_validation_selection_draw(
            sample=_preregistered_sample(), manifest_path=_MANIFEST_PATH,
            draw_id="VALIDATION-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        # Swap in a real, eligible-but-not-actually-sampled id -- still rejected,
        # since selection must match a fresh re-run of the sampling primitive,
        # not merely be a subset of the eligible population.
        other_real_id = next(pid for pid in draw.eligible_population_ids if pid not in draw.selected_population_ids)
        tampered = (other_real_id,) + draw.selected_population_ids[1:]
        with self.assertRaises(ValueError):
            dataclasses.replace(draw, selected_population_ids=tampered)


class SampleValidationTests(unittest.TestCase):
    def test_population_window_start_must_precede_end(self) -> None:
        with self.assertRaises(ValueError):
            dataclasses.replace(_preregistered_sample(), population_window_start=dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc), population_window_end=dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc))

    def test_sample_size_target_must_be_positive(self) -> None:
        with self.assertRaises(ValueError):
            dataclasses.replace(_preregistered_sample(), sample_size_target=0)

    def test_random_seed_must_be_non_empty(self) -> None:
        with self.assertRaises(ValueError):
            dataclasses.replace(_preregistered_sample(), random_seed="")
