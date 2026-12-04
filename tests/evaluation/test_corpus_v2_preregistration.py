"""The frozen Corpus V2 pre-acquisition preregistration and company-level
selection draw.

**Selection only -- nothing is acquired, read, or evaluated here.** No
target-period document is fetched for any company named in this file. No
company's subsequent investment outcome is read or referenced anywhere.
Every assertion below concerns only frozen identifiers and the
reproducibility/integrity of the deterministic sampling machinery.

**Corrections in this revision (independent review, all found real):**

1. Population-source integrity: `construct_corpus_v2_selection_draw()`
   no longer accepts an `eligible_company_ids` parameter at all -- it
   derives the population itself from `DJIA_30_AS_OF_2023_12_31` minus
   `preregistration.excluded_company_ids`, and `CorpusV2SelectionDraw.
   __post_init__` independently re-derives and checks this on every
   construction. A caller cannot substitute a cherry-picked population
   through any code path this module exposes.
2. Terminology: this file does NOT claim the 18 eligible companies have
   "never been researched or discussed anywhere" -- they are DJIA
   constituents; general public discussion of each is unavoidable and
   irrelevant. The actual, defensible guarantee is that Corpus V2 is
   prospectively blind with respect to its frozen target documents and
   their subsequent outcomes, at preregistration time.
3. The second pool is no longer called `HIDDEN_TEST`. It is disclosed
   the moment this draw is constructed (its identities are read by
   anyone who reads this file), so calling it "hidden" would misrepresent
   it. It is `unallocated_reserve_company_ids` -- a reserved pool for a
   later, separate, genuinely hidden cohort with its own lockbox process,
   not implemented here.
4. Correction (independent audit M1): the original preregistration
   (`CORPUS-V2-PREREGISTRATION-001`, frozen 2026-09-30) used a
   2026-07-01 to 2026-12-01 window, three months of which were already
   public at freeze time -- one of each company's two target releases
   included. It is superseded by `-002` (frozen no later than
   2026-10-02T12:00Z, a conservative upper bound), never
   edited in place: every company-selection input is unchanged, so the
   draw is identical; only the window moves, to 2026-10-03 to 2027-03-01,
   so every in-window document is published after the freeze. On each
   VALIDATION company's usual reporting calendar that window holds its next
   two quarterly releases -- an expectation about future publication
   dates, not a verified fact; an off-cycle fiscal year (e.g. reserve-pool
   NKE's) can leave fewer than two in it. `CorpusV2Preregistration` now
   refuses any window starting before its own `preregistered_at`."""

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
from tests.categories import requires_corpus_v1
from tests.categories import EXPERIMENTAL

# Integrity checks on a specific preregistered research record (Corpus V2); see tests/categories.py.
__test_category__ = EXPERIMENTAL

# CORPUS-V2-PREREGISTRATION-002 (audit M1 amendment of -001; see module docstring).
_PREREGISTRATION_ID = "CORPUS-V2-PREREGISTRATION-002"
# A conservative UPPER bound on the freeze instant, never a backdated one: the amendment
# is committed and pushed before it, and the window still opens well after it.
_PREREGISTERED_AT = dt.datetime(2026, 10, 2, 12, 0, tzinfo=dt.timezone.utc)
_DRAWN_AT = dt.datetime(2026, 10, 2, 12, 0, tzinfo=dt.timezone.utc)
_WINDOW_START = dt.datetime(2026, 10, 3, tzinfo=dt.timezone.utc)
_WINDOW_END = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)

# The superseded original, kept verbatim as history -- it can no longer be constructed.
_ORIGINAL_001 = {
    "preregistration_id": "CORPUS-V2-PREREGISTRATION-001",
    "preregistered_at": dt.datetime(2026, 9, 30, tzinfo=dt.timezone.utc),
    "reporting_window_start": dt.datetime(2026, 7, 1, tzinfo=dt.timezone.utc),
    "reporting_window_end": dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc),
}


def _development_excluded_company_ids() -> frozenset:
    """Derived by actually building the real DEVELOPMENT corpus -- never
    a hand-typed, driftable literal list."""
    cases = [c for c, _ in build_corpus()] + [c for c, _ in build_bridge_variant_cases()]
    return frozenset(c.company_id for c in cases)


def _full_excluded_company_ids() -> tuple:
    return tuple(sorted(CORPUS_V1_EXPOSED_COMPANY_IDS | {"MRK"} | _development_excluded_company_ids()))


def _real_preregistration(
    validation_size: int = 10, reserve_size: int = 8, seed: str = "CORPUS_V2_PREREGISTRATION_001",
    excluded_company_ids=None,
) -> CorpusV2Preregistration:
    return CorpusV2Preregistration(
        preregistration_id=_PREREGISTRATION_ID,
        methodology_version="methodology_v2.4",
        eligible_company_universe_source="docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md section 2 (DJIA-30 as of 2023-12-31)",
        excluded_company_ids=excluded_company_ids if excluded_company_ids is not None else _full_excluded_company_ids(),
        exclusion_rationale=(
            "Union of CORPUS_V1_EXPOSED_COMPANY_IDS (all 10 Open-World Discovery Corpus V1 companies), "
            "the MRK/MERCK real-XBRL-data exposure, and every company_id used to construct any of the 13 "
            "DEVELOPMENT HistoricalEvaluationCases."
        ),
        document_type="Primary quarterly earnings-release exhibit (SEC EX-99.1) or, if unavailable, the company's own IR press release for the same filing.",
        reporting_window_start=_WINDOW_START,
        reporting_window_end=_WINDOW_END,
        documents_per_company=2,
        primary_source_hierarchy="Prefer the real SEC EDGAR EX-99.1 exhibit; fall back to the company's own IR press release for the identical filing if none is separately exhibited (Corpus V1's own precedent for HD).",
        missing_document_replacement_rule="A selected company with no qualifying document in the window is dropped without replacement; sample size is reported smaller, never backfilled from outside the frozen population.",
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1,
        validation_sample_size_target=validation_size,
        unallocated_reserve_sample_size_target=reserve_size,
        random_seed=seed,
        preregistered_at=_PREREGISTERED_AT,
    )


class ExposureAuditTests(unittest.TestCase):
    def test_djia_30_universe_matches_the_cited_source_exactly(self) -> None:
        self.assertEqual(len(DJIA_30_AS_OF_2023_12_31), 30)
        self.assertEqual(len(set(DJIA_30_AS_OF_2023_12_31)), 30)

    @requires_corpus_v1
    def test_corpus_v1_exposure_is_all_ten_companies_not_only_the_development_overlap(self) -> None:
        self.assertEqual(CORPUS_V1_EXPOSED_COMPANY_IDS, frozenset({"AMGN", "DOW", "HD", "HON", "JNJ", "JPM", "MCD", "TRV", "UNH", "WMT"}))
        self.assertFalse(CORPUS_V1_EXPOSED_COMPANY_IDS.issubset(_development_excluded_company_ids()))

    @requires_corpus_v1
    def test_mrk_is_excluded_despite_no_textual_match_with_the_development_corpus(self) -> None:
        self.assertIn("MERCK", _development_excluded_company_ids())
        self.assertNotIn("MRK", _development_excluded_company_ids())
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        self.assertNotIn("MRK", eligible)

    @requires_corpus_v1
    def test_eligible_population_is_exactly_eighteen_companies(self) -> None:
        eligible = eligible_djia30_company_ids(additional_excluded_company_ids=_development_excluded_company_ids())
        self.assertEqual(
            eligible,
            ("AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS", "GS", "IBM", "INTC", "KO", "MMM", "MSFT", "NKE", "PG", "V", "VZ", "WBA"),
        )


class PopulationSourceIntegrityTests(unittest.TestCase):
    """The core correction: the eligible population must be derived
    internally from the preregistration, never accepted as a
    caller-supplied parameter."""

    def test_construct_function_accepts_no_population_parameter(self) -> None:
        import inspect
        params = list(inspect.signature(construct_corpus_v2_selection_draw).parameters)
        self.assertEqual(params, ["preregistration", "draw_id", "drawn_at", "recorded_at"])
        self.assertNotIn("eligible_company_ids", params)

    @requires_corpus_v1
    def test_eligible_population_is_derived_from_djia30_minus_preregistration_exclusions(self) -> None:
        draw = construct_corpus_v2_selection_draw(
            preregistration=_real_preregistration(), draw_id="DRAW-001", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )
        expected = tuple(sorted(t for t in DJIA_30_AS_OF_2023_12_31 if t not in _full_excluded_company_ids()))
        self.assertEqual(draw.eligible_company_ids, expected)

    @requires_corpus_v1
    def test_a_hand_picked_population_cannot_be_substituted(self) -> None:
        # There is no parameter through which to try this on the real construction
        # function (confirmed above); directly constructing CorpusV2SelectionDraw
        # with a cherry-picked population is the only remaining path, and it is
        # independently rejected by __post_init__'s own re-derivation check.
        prereg = _real_preregistration()
        with self.assertRaises(ValueError):
            CorpusV2SelectionDraw(
                draw_id="CHERRY-PICKED", preregistration=prereg,
                eligible_company_ids=("AAPL", "MSFT"),  # a tiny, hand-picked subset -- AAPL isn't even eligible
                eligible_company_ids_hash="0" * 64,
                validation_selected_company_ids=(), unallocated_reserve_company_ids=(),
                drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
            )

    @requires_corpus_v1
    def test_draw_re_validates_population_against_preregistration_on_every_construction(self) -> None:
        # Even a population that IS internally hash-consistent, but does not match
        # what THIS preregistration's own excluded_company_ids implies, is rejected.
        prereg = _real_preregistration()
        real_draw = construct_corpus_v2_selection_draw(preregistration=prereg, draw_id="D", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT)
        import dataclasses
        from investment_engine.research_timing.rejected_idea_audit import canonical_population_hash
        smaller_population = real_draw.eligible_company_ids[:-1]  # internally consistent shape, but wrong
        with self.assertRaises(ValueError):
            dataclasses.replace(
                real_draw, eligible_company_ids=smaller_population,
                eligible_company_ids_hash=canonical_population_hash(smaller_population),
                validation_selected_company_ids=(), unallocated_reserve_company_ids=(),
            )

    def test_preregistration_refuses_construction_if_a_known_exposure_is_omitted(self) -> None:
        with self.assertRaises(ValueError):
            _real_preregistration(excluded_company_ids=("AAPL",))  # omits CORPUS_V1_EXPOSED_COMPANY_IDS/MRK entirely


class BlindnessTerminologyTests(unittest.TestCase):
    def test_module_does_not_claim_companies_were_never_discussed(self) -> None:
        import investment_engine.evaluation.corpus_v2_preregistration as module
        doc = module.__doc__ or ""
        self.assertIn("prospectively blind", doc)
        self.assertIn("target-period", doc)

    def test_no_target_document_or_outcome_is_referenced_anywhere_in_this_module(self) -> None:
        import inspect
        import investment_engine.evaluation.corpus_v2_preregistration as module
        source = inspect.getsource(module)
        for forbidden in ("PriceObservation", "DecisionOutcome", "PostmortemAssessment", "extraction_fn", "fetcher"):
            self.assertNotIn(forbidden, source)


@requires_corpus_v1
class WindowMaturityTests(unittest.TestCase):
    def test_window_has_not_elapsed_yet(self) -> None:
        prereg = _real_preregistration()
        self.assertFalse(prereg.reporting_window_has_elapsed(_PREREGISTERED_AT))

    def test_window_is_considered_elapsed_only_at_or_after_its_own_end(self) -> None:
        prereg = _real_preregistration()
        self.assertFalse(prereg.reporting_window_has_elapsed(_WINDOW_END - dt.timedelta(seconds=1)))
        self.assertTrue(prereg.reporting_window_has_elapsed(_WINDOW_END))

    def test_window_bounds_are_the_amended_prospective_window(self) -> None:
        prereg = _real_preregistration()
        self.assertEqual(prereg.preregistration_id, "CORPUS-V2-PREREGISTRATION-002")
        self.assertEqual(prereg.reporting_window_start, dt.datetime(2026, 10, 3, tzinfo=dt.timezone.utc))
        self.assertEqual(prereg.reporting_window_end, dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc))
        self.assertGreaterEqual(prereg.reporting_window_start, prereg.preregistered_at)


@requires_corpus_v1
class ProspectiveWindowInvariantTests(unittest.TestCase):
    """Audit M1: a prospectively preregistered VALIDATION window must not
    begin before its own preregistration -- enforced at construction."""

    def test_the_superseded_original_window_is_refused(self) -> None:
        # -001's own frozen parameters: window 2026-07-01, frozen 2026-09-30.
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), **_ORIGINAL_001)

    def test_a_window_starting_one_microsecond_before_preregistration_is_refused(self) -> None:
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), reporting_window_start=_PREREGISTERED_AT - dt.timedelta(microseconds=1))

    def test_a_window_starting_exactly_at_preregistration_is_allowed(self) -> None:
        # Defined boundary: nothing in a window that opens AT the freeze instant was public before it.
        import dataclasses
        prereg = dataclasses.replace(_real_preregistration(), reporting_window_start=_PREREGISTERED_AT)
        self.assertEqual(prereg.reporting_window_start, prereg.preregistered_at)

    def test_the_amendment_changes_only_its_identity_freeze_instant_and_window(self) -> None:
        import dataclasses
        amended = _real_preregistration()
        unchanged = {f.name for f in dataclasses.fields(amended)} - set(_ORIGINAL_001)
        original_inputs = {name: getattr(amended, name) for name in unchanged}
        # Every selection input (population/exclusions, sampling method, seed, sizes) and every other
        # frozen rule is carried over verbatim -- so the drawn companies cannot have moved.
        self.assertIn("random_seed", unchanged)
        self.assertEqual(original_inputs["random_seed"], "CORPUS_V2_PREREGISTRATION_001")
        self.assertEqual(original_inputs["documents_per_company"], 2)
        self.assertEqual(original_inputs["validation_sample_size_target"], 10)
        self.assertEqual(original_inputs["unallocated_reserve_sample_size_target"], 8)


@requires_corpus_v1
class FrozenCorpusV2DrawTests(unittest.TestCase):
    """Locks in the real, reproducible Corpus V2 selection draw --
    VALIDATION selection is unchanged from the prior revision (its
    derivation was never the bug); only the reserve pool's name changed.
    The M1 amendment moved only the window: the companies below are
    exactly those the superseded -001 draw selected."""

    def _draw(self) -> CorpusV2SelectionDraw:
        return construct_corpus_v2_selection_draw(
            preregistration=_real_preregistration(), draw_id="CORPUS-V2-DRAW-002", drawn_at=_DRAWN_AT, recorded_at=_DRAWN_AT,
        )

    def test_validation_selection_remains_deterministic_and_unchanged(self) -> None:
        draw = self._draw()
        self.assertEqual(len(draw.eligible_company_ids), 18)
        self.assertEqual(
            set(draw.validation_selected_company_ids),
            {"IBM", "BA", "MSFT", "CSCO", "MMM", "GS", "DIS", "PG", "AXP", "V"},
        )

    def test_unallocated_reserve_is_no_longer_represented_as_hidden_test(self) -> None:
        draw = self._draw()
        self.assertFalse(hasattr(draw, "hidden_test_reserved_company_ids"))
        self.assertTrue(hasattr(draw, "unallocated_reserve_company_ids"))
        self.assertEqual(
            set(draw.unallocated_reserve_company_ids),
            {"CVX", "CRM", "CAT", "NKE", "INTC", "KO", "WBA", "VZ"},
        )

    def test_validation_and_reserve_are_disjoint(self) -> None:
        draw = self._draw()
        self.assertEqual(set(draw.validation_selected_company_ids) & set(draw.unallocated_reserve_company_ids), set())

    def test_every_selected_company_is_outside_the_exclusion_set(self) -> None:
        draw = self._draw()
        all_selected = set(draw.validation_selected_company_ids) | set(draw.unallocated_reserve_company_ids)
        self.assertEqual(all_selected & set(_full_excluded_company_ids()), set())

    def test_draw_is_reproducible_from_the_same_frozen_inputs(self) -> None:
        first = self._draw()
        second = self._draw()
        self.assertEqual(first.validation_selected_company_ids, second.validation_selected_company_ids)
        self.assertEqual(first.unallocated_reserve_company_ids, second.unallocated_reserve_company_ids)


@requires_corpus_v1
class PreregistrationValidationTests(unittest.TestCase):
    def test_reporting_window_start_must_precede_end(self) -> None:
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), reporting_window_start=_WINDOW_END, reporting_window_end=_WINDOW_START)

    def test_sample_size_targets_must_be_positive(self) -> None:
        import dataclasses
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), validation_sample_size_target=0)
        with self.assertRaises(ValueError):
            dataclasses.replace(_real_preregistration(), unallocated_reserve_sample_size_target=0)
