"""Pre-acquisition preregistration for a genuinely unexposed historical
corpus ("Corpus V2"), per `docs/ENGINE_SPEC.md` §§49/53-54/81.8/81.12.

**Why this module exists.** Independent review found that Corpus V1
(`data/corpus_v1/manifest.json`, 10 DJIA companies) is NOT clean
VALIDATION evidence: `docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md`
(lines 9, 53-54, 77) documents that all 20 of its documents, across all
10 companies, were read and had real extraction/judgment output produced
during the Open-World Discovery experiment -- 4 documents (UNH/HD) read
directly by a Claude session, the remaining 16 by scope-limited
subagents. A company's absence from the 13 DEVELOPMENT
`HistoricalEvaluationCase`s says nothing about whether its content was
ever read by any process, anywhere in this repository's history.

**The exposure rule this module applies (conservative, company-level).**
A company counts as exposed if EITHER: (a) its real document content was
read, extracted from, or judged by any process (a Claude session or a
subagent) anywhere in this repository's documented history, or (b) its
company_id was used to construct any DEVELOPMENT `HistoricalEvaluationCase`.
Absence from one specific corpus or case list is never, by itself, treated
as proof of non-exposure -- the whole repository's real-data history must
be checked.

**Repository-wide exposure audit performed before writing this module
(not assumed):**

1. `data/corpus_v1/manifest.json` (Open-World Discovery Corpus V1) -- all
   10 companies exposed (AMGN, DOW, HD, HON, JNJ, JPM, MCD, TRV, UNH,
   WMT), per the finding above.
2. `tests.evaluation.corpus_cases`/`corpus_cases_bridge` (the 13
   DEVELOPMENT cases) -- adds AAPL and MRK (Merck) beyond Corpus V1's
   own 10; SMG is also used there but is not a DJIA-30 constituent, so
   it does not affect this module's universe.
3. `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md` (a second, independent,
   ~50-document real corpus) -- sampled via `simple_random_hash_v1` over
   1,020 real companies that filed an 8-K on 2026-09-25, an entirely
   different universe-construction mechanism than the DJIA-30. Every
   company ticker actually disclosed in that document's own results
   (LPBBU, INGM, HCWB, KTB, IPW, CNVS, BRT, SMTK, CBRL, SMG, PGR, ALL-PB,
   IE, KBH, TONX, STRW) was checked directly against the DJIA-30 list
   below; none match. The complete 50-name list is not enumerated in one
   place in that document, so this is not a byte-for-byte exhaustive
   check of all 50 -- but every name actually surfaced is confirmed
   non-DJIA, and the selection mechanism (CIK-based hash sampling over
   real same-day 8-K filers) has no structural relationship to DJIA-30
   membership.
4. Every one of the 18 DJIA-30 tickers this module treats as eligible
   for the target period (below) was independently grep-checked across
   the entire repository (`docs/`, `tests/`, `src/`) for any other
   mention of real target-period document content; the only hits were
   the DJIA-30 preregistration table itself and unrelated substring
   coincidences (e.g. `CAT` inside `"OBS-NONE-CAT"`, `V` as a local
   `JudgmentValue` alias) -- confirmed by reading the actual matching
   lines, not assumed from a bare grep count. This check establishes
   that none of these 18 has had ITS TARGET-PERIOD CONTENT touched
   anywhere in this repository; it says nothing about, and does not
   need to say anything about, general public knowledge of these (very
   well-known) companies.

**Universe reused, not invented.** The eligible company universe is the
already-frozen, externally-specified 30 DJIA constituents as of
2023-12-31, verbatim from `docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md`
§2 (itself independently verified there against contemporaneous S&P
Dow Jones Indices announcements) -- reused exactly per instruction to
prefer an already-frozen historical universe over inventing a new one.

**The exact, defensible guarantee (corrected wording, independent
review).** This module does NOT claim the 18 eligible companies have
never been researched, mentioned, or discussed anywhere -- they are
DJIA constituents; some level of general public discussion of each is
unavoidable and irrelevant. The guarantee is narrower and is the one
that actually matters for blind evaluation: **Corpus V2 is
prospectively blind with respect to its frozen target documents and
their subsequent outcomes, at preregistration time -- every target
document is published at or after the preregistration instant**
(enforced structurally by `CorpusV2Preregistration`, below).
Concretely: no target-period document for any eligible company has been
fetched or read by any process; no target-period outcome has been
inspected; no per-company selection decision was made based on engine
behavior, expected difficulty, or any other outcome-adjacent judgment. Real, general-purpose historical knowledge about a DJIA
constituent (its business, its sector, coverage of its OLDER, non-target
filings) is not equivalent to having seen the target-period documents
this preregistration will eventually evaluate, and is not what this
module's exclusion rule tries to eliminate.

**What this module does NOT do.** It does not acquire, fetch, read,
summarize, or evaluate any selected company's target-period documents.
It does not inspect any company's subsequent investment outcome.
Selection is determined entirely by frozen identifiers and frozen
rules, before any target-period document is looked at.

**The reporting window is prospective -- enforced, not asserted.**
`reporting_window_start` may never precede `preregistered_at`
(`__post_init__` refuses construction otherwise); a window starting
exactly AT the preregistration instant is allowed, since nothing in it
was published before the record was frozen. Correction (independent
audit M1): the first preregistration (`CORPUS-V2-PREREGISTRATION-001`,
frozen 2026-09-30 with a 2026-07-01 to 2026-12-01 window) claimed its
window was "in the future relative to this preregistration" while three
of its five months -- and one of each selected company's two target
releases -- were already public, with realized outcomes. Nothing checked
it. That record is superseded, never silently edited: its replacement
(`-002`, see `tests/evaluation/test_corpus_v2_preregistration.py`)
keeps every company-selection input unchanged (population, exclusions,
sampling method, seed, sample sizes -- so the drawn companies are
identical) and moves only the window, past its own freeze, so that every
in-window target document is a genuinely future one. July-September 2026
documents are never VALIDATION targets; if ever used at all, it is only
as explicitly non-prospective context.

The corpus is NOT complete, and must not be evaluated as if it were,
until either (a) the window has genuinely elapsed and
`documents_per_company` real documents have actually been acquired for
a given company, or (b) the frozen `missing_document_replacement_rule`
has been explicitly applied to that company. `reporting_window_has_elapsed()`
below is the mechanical check for (a); nothing in this module performs
acquisition or marks any company complete."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod, canonical_population_hash, simple_random_hash_v1

__all__ = [
    "DJIA_30_AS_OF_2023_12_31",
    "CORPUS_V1_EXPOSED_COMPANY_IDS",
    "eligible_djia30_company_ids",
    "CorpusV2Preregistration",
    "CorpusV2SelectionDraw",
    "construct_corpus_v2_selection_draw",
]

# Verbatim from docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md §2
# ("The universe, alphabetically by ticker (30 names)") -- an already-frozen,
# externally-specified, independently-verified historical universe, reused
# here rather than invented fresh.
DJIA_30_AS_OF_2023_12_31: tuple[str, ...] = (
    "AAPL", "AMGN", "AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS", "DOW",
    "GS", "HD", "HON", "IBM", "INTC", "JNJ", "JPM", "KO", "MCD", "MMM",
    "MRK", "MSFT", "NKE", "PG", "TRV", "UNH", "V", "VZ", "WBA", "WMT",
)

# All 10 companies whose real document content was read and had extraction/
# judgment output produced during the Open-World Discovery Corpus V1
# experiment -- per docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md
# lines 9 ("every structured and baseline answer, for all 20 documents, was
# authored"), 53-54 and 77 (UNH/HD read directly; the rest by scope-limited
# subagents). NOT limited to the subset that also appears in the 13
# DEVELOPMENT HistoricalEvaluationCases -- exposure via Open-World Discovery
# is independent of, and strictly larger than, exposure via DEVELOPMENT case
# construction.
CORPUS_V1_EXPOSED_COMPANY_IDS: frozenset = frozenset({
    "AMGN", "DOW", "HD", "HON", "JNJ", "JPM", "MCD", "TRV", "UNH", "WMT",
})

# A real, confirmed exposure a naive company_id string match misses: the
# DEVELOPMENT corpus's "CASE-MERCK-SUCCESS" case uses the literal, synthetic
# company_id="MERCK" (tests/evaluation/corpus_cases.py), NOT the real ticker
# "MRK" -- but it constructs its ChangeCandidate from Merck's own REAL XBRL
# revenue facts (REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE, CIK 310158, in
# tests/point_in_time/test_market_data.py). Real Merck financial data was
# genuinely read and used; the ticker "MRK" must be excluded from DJIA-30
# even though "MERCK" (the case's own company_id string) would never
# textually match "MRK" in a plain set-difference. Found and fixed during
# this module's own audit -- an equivalent AAPL check found no such
# mismatch (its DEVELOPMENT case's company_id is literally "AAPL").
_DEVELOPMENT_REAL_TICKER_EXPOSURE_NOT_MATCHING_ITS_OWN_CASE_COMPANY_ID: frozenset = frozenset({"MRK"})


def eligible_djia30_company_ids(*, additional_excluded_company_ids: frozenset = frozenset()) -> tuple[str, ...]:
    """A PLANNING/PREVIEW helper only -- NOT the source of truth a real
    draw relies on (see `construct_corpus_v2_selection_draw()`, which
    derives the eligible population itself from a frozen
    `CorpusV2Preregistration.excluded_company_ids`, never from this
    function or from any other caller-supplied list). Useful before a
    preregistration exists, to see what `excluded_company_ids` should
    be set to. DJIA-30 minus `CORPUS_V1_EXPOSED_COMPANY_IDS` (fixed,
    hardcoded here, cited above) unioned with `additional_excluded_company_ids`
    -- a caller-supplied set this module never computes itself (this
    module has no dependency on `tests.evaluation.corpus_cases`, keeping
    `src/` from importing test code; the caller is responsible for
    deriving the DEVELOPMENT-case portion honestly, e.g. from
    `build_corpus()`/`build_bridge_variant_cases()`, never by
    hand-typing it)."""
    excluded = (
        CORPUS_V1_EXPOSED_COMPANY_IDS
        | _DEVELOPMENT_REAL_TICKER_EXPOSURE_NOT_MATCHING_ITS_OWN_CASE_COMPANY_ID
        | frozenset(additional_excluded_company_ids)
    )
    return tuple(sorted(t for t in DJIA_30_AS_OF_2023_12_31 if t not in excluded))


def _known_required_exclusions() -> frozenset:
    """The exclusions this module itself already knows about and can
    verify mechanically -- `CorpusV2Preregistration` refuses to be
    constructed without excluding at least these, regardless of what a
    caller separately supplies (a real, mechanical guard against
    accidentally forgetting a known exposure, not merely documentation)."""
    return CORPUS_V1_EXPOSED_COMPANY_IDS | _DEVELOPMENT_REAL_TICKER_EXPOSURE_NOT_MATCHING_ITS_OWN_CASE_COMPANY_ID


@dataclass(frozen=True)
class CorpusV2Preregistration:
    """Every element §-required to be frozen BEFORE any document is
    acquired. No field here is derived from, or influenced by, any
    company's actual document content or investment outcome -- none of
    that exists yet at preregistration time."""

    preregistration_id: str
    methodology_version: str

    eligible_company_universe_source: str
    excluded_company_ids: tuple[str, ...]
    exclusion_rationale: str

    document_type: str
    reporting_window_start: dt.datetime
    reporting_window_end: dt.datetime
    documents_per_company: int
    primary_source_hierarchy: str
    missing_document_replacement_rule: str

    sampling_method: SamplingMethod
    validation_sample_size_target: int
    unallocated_reserve_sample_size_target: int
    random_seed: str

    preregistered_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("reporting_window_start", self.reporting_window_start)
        require_timezone_aware("reporting_window_end", self.reporting_window_end)
        require_timezone_aware("preregistered_at", self.preregistered_at)
        object.__setattr__(self, "excluded_company_ids", tuple(sorted(set(self.excluded_company_ids))))
        if self.reporting_window_start >= self.reporting_window_end:
            raise ValueError("reporting_window_start must be strictly before reporting_window_end")
        if self.reporting_window_start < self.preregistered_at:
            raise ValueError(
                f"reporting_window_start ({self.reporting_window_start.isoformat()}) precedes preregistered_at "
                f"({self.preregistered_at.isoformat()}) -- a prospective VALIDATION window must not begin before "
                "its own preregistration; documents already public at freeze time can never be prospective targets"
            )
        if not isinstance(self.sampling_method, SamplingMethod):
            raise ValueError(f"sampling_method must be a SamplingMethod member, got {self.sampling_method!r}")
        if self.documents_per_company <= 0:
            raise ValueError("documents_per_company must be a positive integer")
        if self.validation_sample_size_target <= 0 or self.unallocated_reserve_sample_size_target <= 0:
            raise ValueError("validation_sample_size_target and unallocated_reserve_sample_size_target must both be positive")
        if not self.random_seed:
            raise ValueError("random_seed must be a non-empty string")
        for field_name, value in (
            ("eligible_company_universe_source", self.eligible_company_universe_source),
            ("exclusion_rationale", self.exclusion_rationale),
            ("document_type", self.document_type),
            ("primary_source_hierarchy", self.primary_source_hierarchy),
            ("missing_document_replacement_rule", self.missing_document_replacement_rule),
        ):
            if not value or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        missing_known_exclusions = _known_required_exclusions() - set(self.excluded_company_ids)
        if missing_known_exclusions:
            raise ValueError(
                f"excluded_company_ids is missing already-known-required exclusion(s) {sorted(missing_known_exclusions)} "
                "-- CORPUS_V1_EXPOSED_COMPANY_IDS and the MRK/MERCK exposure must always be excluded; this is a "
                "mechanical guard against silently forgetting a known exposure, not merely documentation"
            )

    def reporting_window_has_elapsed(self, as_of: dt.datetime) -> bool:
        """Whether the frozen reporting window has genuinely passed as
        of `as_of`. `False` before `reporting_window_end` -- the corpus
        must not be treated as acquirable-in-full, let alone complete,
        while this is `False`. This module performs no acquisition and
        marks no company complete regardless of this value; it exists so
        a later, separate acquisition task has a mechanical check to
        call rather than relying on a human remembering the date."""
        require_timezone_aware("as_of", as_of)
        return as_of >= self.reporting_window_end


@dataclass(frozen=True)
class CorpusV2SelectionDraw:
    """The deterministic application of an already-frozen
    `CorpusV2Preregistration`, at the COMPANY level only -- no document
    has been identified or acquired for any selected company yet.

    **Population-source integrity (independent review, found real): a
    caller could previously supply an arbitrary, cherry-picked
    `eligible_company_ids` directly, and the draw would validate as
    internally reproducible while resting on a hand-picked population.**
    Fixed: `eligible_company_ids` is no longer a constructor input a
    caller freely chooses -- `__post_init__` independently re-derives
    the population from `DJIA_30_AS_OF_2023_12_31` minus
    `self.preregistration.excluded_company_ids` and refuses construction
    if the supplied `eligible_company_ids` differs at all.
    `construct_corpus_v2_selection_draw()` (the only production entry
    point) never accepts a caller-supplied population parameter at all --
    it derives the same value itself, so there is no code path through
    which a cherry-picked population could reach a real draw.

    **Naming correction (independent review): the second pool is no
    longer called `HIDDEN_TEST`.** These 8 (or however many) company ids
    are disclosed the moment this draw is constructed and read by anyone
    -- including the development process itself. Calling a disclosed set
    "hidden" would misrepresent what it actually is. It is named
    `unallocated_reserve_company_ids`: a reserved pool for a LATER,
    separate `HIDDEN_TEST` cohort, which would need its own, larger,
    genuinely untouched population and a lockbox process that keeps
    identities undisclosed during methodology development -- neither of
    which exists yet, and neither of which this class claims to provide.

    `validation_selected_company_ids` and `unallocated_reserve_company_ids`
    are disjoint by construction (the second draw's own eligible
    population explicitly excludes the first draw's selections), not
    merely asserted disjoint after the fact."""

    draw_id: str
    preregistration: CorpusV2Preregistration
    eligible_company_ids: tuple[str, ...]
    eligible_company_ids_hash: str
    validation_selected_company_ids: tuple[str, ...]
    unallocated_reserve_company_ids: tuple[str, ...]
    drawn_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("drawn_at", self.drawn_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "eligible_company_ids", tuple(self.eligible_company_ids))
        object.__setattr__(self, "validation_selected_company_ids", tuple(self.validation_selected_company_ids))
        object.__setattr__(self, "unallocated_reserve_company_ids", tuple(self.unallocated_reserve_company_ids))

        expected_eligible = tuple(sorted(t for t in DJIA_30_AS_OF_2023_12_31 if t not in self.preregistration.excluded_company_ids))
        if self.eligible_company_ids != expected_eligible:
            raise ValueError(
                "eligible_company_ids does not match the population implied by this draw's own preregistration "
                "(DJIA_30_AS_OF_2023_12_31 minus preregistration.excluded_company_ids) -- a draw's population must "
                "be derivable from its preregistration alone, never a separately supplied or cherry-picked list"
            )
        if tuple(sorted(self.eligible_company_ids)) != tuple(self.eligible_company_ids):
            raise ValueError("eligible_company_ids must already be canonically (ascending) sorted")
        if len(set(self.eligible_company_ids)) != len(self.eligible_company_ids):
            raise ValueError("eligible_company_ids must not contain duplicates")
        if self.eligible_company_ids_hash != canonical_population_hash(self.eligible_company_ids):
            raise ValueError("eligible_company_ids_hash does not match canonical_population_hash(eligible_company_ids)")

        overlap = set(self.validation_selected_company_ids) & set(self.unallocated_reserve_company_ids)
        if overlap:
            raise ValueError(f"VALIDATION and the unallocated reserve are not disjoint: {sorted(overlap)}")
        for company_id in (*self.validation_selected_company_ids, *self.unallocated_reserve_company_ids):
            if company_id not in self.eligible_company_ids:
                raise ValueError(f"{company_id!r} is not a member of eligible_company_ids")

        expected_validation = simple_random_hash_v1(
            eligible_population_candidate_ids=self.eligible_company_ids,
            random_seed=self.preregistration.random_seed,
            sample_size_target=self.preregistration.validation_sample_size_target,
        )
        if tuple(self.validation_selected_company_ids) != tuple(expected_validation):
            raise ValueError("validation_selected_company_ids does not match a fresh re-run of simple_random_hash_v1()")

        remaining = tuple(sorted(set(self.eligible_company_ids) - set(self.validation_selected_company_ids)))
        expected_reserve = simple_random_hash_v1(
            eligible_population_candidate_ids=remaining,
            random_seed=self.preregistration.random_seed,
            sample_size_target=self.preregistration.unallocated_reserve_sample_size_target,
        )
        if tuple(self.unallocated_reserve_company_ids) != tuple(expected_reserve):
            raise ValueError(
                "unallocated_reserve_company_ids does not match a fresh re-run of simple_random_hash_v1() over "
                "the population remaining after VALIDATION selection"
            )


def construct_corpus_v2_selection_draw(
    *, preregistration: CorpusV2Preregistration, draw_id: str, drawn_at: dt.datetime, recorded_at: dt.datetime,
) -> CorpusV2SelectionDraw:
    """Applies an already-frozen `CorpusV2Preregistration`, exactly
    once. Takes NO population parameter -- the eligible population is
    derived here, directly and only, from `DJIA_30_AS_OF_2023_12_31`
    minus `preregistration.excluded_company_ids`, so there is no
    argument through which a caller could substitute a cherry-picked
    population. VALIDATION is drawn first from the full population; the
    unallocated reserve is drawn from whatever remains, guaranteeing
    disjointness by construction."""
    eligible_company_ids = tuple(sorted(t for t in DJIA_30_AS_OF_2023_12_31 if t not in preregistration.excluded_company_ids))
    validation_selected = simple_random_hash_v1(
        eligible_population_candidate_ids=eligible_company_ids,
        random_seed=preregistration.random_seed,
        sample_size_target=preregistration.validation_sample_size_target,
    )
    remaining = tuple(sorted(set(eligible_company_ids) - set(validation_selected)))
    unallocated_reserve = simple_random_hash_v1(
        eligible_population_candidate_ids=remaining,
        random_seed=preregistration.random_seed,
        sample_size_target=preregistration.unallocated_reserve_sample_size_target,
    )
    return CorpusV2SelectionDraw(
        draw_id=draw_id, preregistration=preregistration,
        eligible_company_ids=eligible_company_ids,
        eligible_company_ids_hash=canonical_population_hash(eligible_company_ids),
        validation_selected_company_ids=validation_selected,
        unallocated_reserve_company_ids=unallocated_reserve,
        drawn_at=drawn_at, recorded_at=recorded_at,
    )
