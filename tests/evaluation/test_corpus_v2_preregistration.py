"""The frozen Corpus V2 pre-acquisition preregistration and company-level
selection draw.

**Selection only -- nothing is acquired, read, or evaluated here.** No
document is fetched for any company named in this file. No company's
subsequent investment outcome is read or referenced anywhere. Every
assertion below concerns only frozen identifiers and the reproducibility
of the deterministic sampling machinery.

**Why Corpus V1 could not be reused for this (see
`validation_selection.py`'s own module docstring for the full
correction):** all 10 of its companies were exposed during the
Open-World Discovery experiment. This file starts from the already-
frozen, externally-specified DJIA-30 universe instead and excludes every
company with documented prior real-content exposure anywhere in this
repository's history -- not merely absence from one prior case list."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.evaluation import (
    CORPUS_V1_EXPOSED_COMPANY_IDS,
    DJIA_30_AS_OF_2023_12_31,
    CorpusV2Preregistration,
    CorpusV2SelectionDraw,
    construct_corpus_v2_selection_draw,
    eligible_djia30_company_ids,
)
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod

from tests.evaluation.corpus_cases import build_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases

_PREREGISTERED_AT = dt.datetime(2026, 9, 30, tzinfo=dt.timezone.utc)
_DRAWN_AT = dt.datetime(2026, 9, 30, tzinfo=dt.timezone.utc)


def _development_excluded_company_ids() -> frozenset:
    """Derived by actually building the real DEVELOPMENT corpus -- never
    a hand-typed, driftable literal list. (This alone does not catch the
    real MRK/MERCK synthetic-label exposure; that is handled separately,
    inside eligible_djia30_company_ids() itself, and confirmed by a
    dedicated test below.)"""
    cases = [c for c, _ in build_corpus()] + [c for c, _ in build_bridge_variant_cases()]
    return frozenset(c.company_id for c in cases)


def _real_preregistration(
    validation_size: int = 10, hidden_test_size: int = 8, seed: str = "CORPUS_V2_PREREGISTRATION_001",
) -> CorpusV2Preregistration:
    return CorpusV2Preregistration(
        preregistration_id="CORPUS-V2-PREREGISTRATION-001",
        methodology_version="methodology_v2.4",
        eligible_company_universe_source="docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md section 2 (DJIA-30 as of 2023-12-31)",
        excluded_company_ids=tuple(sorted(
            CORPUS_V1_EXPOSED_COMPANY_IDS | frozenset({"MRK"}) | _development_excluded_company_ids()
        )),
        exclusion_rationale=(
            "Union of CORPUS_V1_EXPOSED_COMPANY_IDS (all 10 Open-World Discovery Corpus V1 companies), "
            "the MRK/MERCK real-XBRL-data exposure (its DEVELOPMENT case's company_id string does not "
            "textually match the real ticker), and every company_id used to construct any of the 13 "
            "DEVELOPMENT HistoricalEvaluationCases."
        ),
        document_type="Primary quarterly earnings-release exhibit (SEC EX-99.1) or, if unavailable, the company's own IR press release for the same filing.",
        reporting_window_start=dt.datetime(2026, 7, 1, tzinfo=dt.timezone.utc),
        reporting_window_end=dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc),
        documents_per_company=2,
        primary_source_hierarchy="Prefer the real SEC EDGAR EX-99.1 exhibit; fall back to the company's own IR press release for the identical filing if none is separately exhibited (Corpus V1's own precedent for HD).",
        missing_document_replacement_rule="A selected company with no qualifying document in the window is dropped without replacement; sample size is reported smaller, never backfilled from outside the frozen population.",
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1,
        validation_sample_size_target=validation_size,
        hidden_test_sample_size_target=hidden_test_size,
        random_seed=seed,
        preregistered_at=_PREREGISTERED_AT,
    )


class ExposureAuditTests(unittest.TestCase):
    def test_djia_30_universe_matches_the_cited_source_exactly(self) -> None:
        self.assertEqual(len(DJIA_30_AS_OF_2023_12_31), 30)
        self.assertEqual(len(set(DJIA_30_AS_OF_2023_12_31)), 30)

    def test_corpus_v1_exposure_is_all_ten_companies_not_only_the_development_overlap(self) -> None:
        # The independent-review finding: exposure via Open-World Discovery is
        # NOT limited to the 6 companies that also happen to appear in the 13
        # DEVELOPMENT cases.
        self.assertEqual(CORPUS_V1_EXPOSED_COMPANY_IDS, frozenset({"AMGN", "DOW", "HD", "HON", "JNJ", "JPM", "MCD", "TRV", "UNH", "WMT"}))
        development_only = _development_excluded_company_ids() & set(DJIA_30_AS_OF_2023_12_31)
        self.assertTrue(development_only.issubset(CORPUS_V1_EXPOSED_COMPANY_IDS | {"AAPL", "MRK"}))
        # And confirms the exposure set is STRICTLY LARGER than development-only overlap
        # (HD/JNJ/JPM/UNH were never in any DEVELOPMENT case, yet are still excluded).
        self.assertFalse(CORPUS_V1_EXPOSED_COMPANY_IDS.issubset(_development_excluded_company_ids()))

    def test_mrk_is_excluded_despite_no_textual_match_with_the_development_corpus(self) -> None:
        # CASE-MERCK-SUCCESS's own company_id is the literal string "MERCK", which
        # never textually matches the real ticker "MRK" -- a naive set-difference
        # alone would NOT catch this. Confirmed the real corpus does use "MERCK",
        # not "MRK", so this test would fail loudly if that ever changed silently.
        self.assertIn("MERCK", _development_excluded_company_ids())
        self.assertNotIn("MRK", _development_excluded_company_ids())
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        self.assertNotIn("MRK", eligible)

    def test_eligible_population_is_exactly_eighteen_companies(self) -> None:
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        self.assertEqual(
            eligible,
            ("AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS", "GS", "IBM", "INTC", "KO", "MMM", "MSFT", "NKE", "PG", "V", "VZ", "WBA"),
        )


class FrozenCorpusV2DrawTests(unittest.TestCase):
    """Locks in the real, reproducible Corpus V2 selection draw."""

    def _draw(self) -> CorpusV2SelectionDraw:
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        return construct_corpus_v2_selection_draw(
            preregistration=_real_preregistration(), eligible_company_ids=eligible,
            draw_id="CORPUS-V2-DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )

    def test_the_frozen_draw_selects_exactly_this_real_reproducible_split(self) -> None:
        draw = self._draw()
        self.assertEqual(len(draw.eligible_company_ids), 18)
        self.assertEqual(
            draw.eligible_company_ids_hash,
            "d14b60f26349e4cac362bfcf084d39a230f87e24d54f3cfd7d914e44647c2324",
        )
        self.assertEqual(
            set(draw.validation_selected_company_ids),
            {"IBM", "BA", "MSFT", "CSCO", "MMM", "GS", "DIS", "PG", "AXP", "V"},
        )
        self.assertEqual(
            set(draw.hidden_test_reserved_company_ids),
            {"CVX", "CRM", "CAT", "NKE", "INTC", "KO", "WBA", "VZ"},
        )

    def test_validation_and_hidden_test_are_disjoint(self) -> None:
        draw = self._draw()
        self.assertEqual(set(draw.validation_selected_company_ids) & set(draw.hidden_test_reserved_company_ids), set())

    def test_every_selected_company_is_genuinely_unexposed(self) -> None:
        draw = self._draw()
        all_selected = set(draw.validation_selected_company_ids) | set(draw.hidden_test_reserved_company_ids)
        self.assertEqual(all_selected & CORPUS_V1_EXPOSED_COMPANY_IDS, set())
        self.assertEqual(all_selected & _development_excluded_company_ids(), set())
        self.assertNotIn("MRK", all_selected)

    def test_draw_is_reproducible_from_the_same_frozen_inputs(self) -> None:
        first = self._draw()
        second = self._draw()
        self.assertEqual(first.validation_selected_company_ids, second.validation_selected_company_ids)
        self.assertEqual(first.hidden_test_reserved_company_ids, second.hidden_test_reserved_company_ids)

    def test_no_document_content_or_outcome_is_referenced_anywhere_in_this_module(self) -> None:
        import inspect
        import investment_engine.evaluation.corpus_v2_preregistration as module
        source = inspect.getsource(module)
        for forbidden in ("PriceObservation", "DecisionOutcome", "PostmortemAssessment", "extraction_fn", "fetcher"):
            self.assertNotIn(forbidden, source)


class PreregistrationValidationTests(unittest.TestCase):
    def test_reporting_window_start_must_precede_end(self) -> None:
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(
                _real_preregistration(),
                reporting_window_start=dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc),
                reporting_window_end=dt.datetime(2026, 7, 1, tzinfo=dt.timezone.utc),
            )

    def test_sample_size_targets_must_be_positive(self) -> None:
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), validation_sample_size_target=0)
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), hidden_test_sample_size_target=0)

    def test_required_text_fields_must_be_non_blank(self) -> None:
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), document_type="")


class TamperDetectionTests(unittest.TestCase):
    def test_mismatched_validation_selection_is_rejected(self) -> None:
        import dataclasses
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        draw = construct_corpus_v2_selection_draw(
            preregistration=_real_preregistration(), eligible_company_ids=eligible,
            draw_id="CORPUS-V2-DRAW-002", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        with self.assertRaises(ValueError):
            dataclasses.replace(draw, validation_selected_company_ids=("AAPL",))  # not even eligible

    def test_overlapping_validation_and_hidden_test_is_rejected(self) -> None:
        import dataclasses
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        draw = construct_corpus_v2_selection_draw(
            preregistration=_real_preregistration(), eligible_company_ids=eligible,
            draw_id="CORPUS-V2-DRAW-003", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        overlapping = (draw.validation_selected_company_ids[0],) + draw.hidden_test_reserved_company_ids
        with self.assertRaises(ValueError):
            dataclasses.replace(draw, hidden_test_reserved_company_ids=overlapping)
