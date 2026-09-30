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
4. Every one of the 18 DJIA-30 tickers this module treats as unexposed
   (below) was independently grep-checked across the entire repository
   (`docs/`, `tests/`, `src/`) for any other mention; the only hits were
   the DJIA-30 preregistration table itself and unrelated substring
   coincidences (e.g. `CAT` inside `"OBS-NONE-CAT"`, `V` as a local
   `JudgmentValue` alias) -- confirmed by reading the actual matching
   lines, not assumed from a bare grep count.

**Universe reused, not invented.** The eligible company universe is the
already-frozen, externally-specified 30 DJIA constituents as of
2023-12-31, verbatim from `docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md`
§2 (itself independently verified there against contemporaneous S&P
Dow Jones Indices announcements) -- reused exactly per instruction to
prefer an already-frozen historical universe over inventing a new one.

**What this module does NOT do.** It does not acquire, fetch, read,
summarize, or evaluate any selected company's actual documents. It does
not inspect any company's subsequent investment outcome. Selection is
determined entirely by frozen identifiers and frozen rules, before any
document is looked at."""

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
    """DJIA-30 minus every already-exposed company: `CORPUS_V1_EXPOSED_COMPANY_IDS`
    (fixed, hardcoded here, cited above) unioned with `additional_excluded_company_ids`
    -- a caller-supplied set this module never computes itself (this module has
    no dependency on `tests.evaluation.corpus_cases`, keeping `src/` from
    importing test code; the caller is responsible for deriving the
    DEVELOPMENT-case portion honestly, e.g. from `build_corpus()`/
    `build_bridge_variant_cases()`, never by hand-typing it)."""
    excluded = (
        CORPUS_V1_EXPOSED_COMPANY_IDS
        | _DEVELOPMENT_REAL_TICKER_EXPOSURE_NOT_MATCHING_ITS_OWN_CASE_COMPANY_ID
        | frozenset(additional_excluded_company_ids)
    )
    return tuple(sorted(t for t in DJIA_30_AS_OF_2023_12_31 if t not in excluded))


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
    hidden_test_sample_size_target: int
    random_seed: str

    preregistered_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("reporting_window_start", self.reporting_window_start)
        require_timezone_aware("reporting_window_end", self.reporting_window_end)
        require_timezone_aware("preregistered_at", self.preregistered_at)
        object.__setattr__(self, "excluded_company_ids", tuple(sorted(set(self.excluded_company_ids))))
        if self.reporting_window_start >= self.reporting_window_end:
            raise ValueError("reporting_window_start must be strictly before reporting_window_end")
        if not isinstance(self.sampling_method, SamplingMethod):
            raise ValueError(f"sampling_method must be a SamplingMethod member, got {self.sampling_method!r}")
        if self.documents_per_company <= 0:
            raise ValueError("documents_per_company must be a positive integer")
        if self.validation_sample_size_target <= 0 or self.hidden_test_sample_size_target <= 0:
            raise ValueError("validation_sample_size_target and hidden_test_sample_size_target must both be positive")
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


@dataclass(frozen=True)
class CorpusV2SelectionDraw:
    """The deterministic application of an already-frozen
    `CorpusV2Preregistration`, at the COMPANY level only -- no document
    has been identified or acquired for any selected company yet.
    `validation_selected_company_ids` and `hidden_test_reserved_company_ids`
    are disjoint by construction (the second draw's own eligible
    population explicitly excludes the first draw's selections), not
    merely asserted disjoint after the fact."""

    draw_id: str
    preregistration: CorpusV2Preregistration
    eligible_company_ids: tuple[str, ...]
    eligible_company_ids_hash: str
    validation_selected_company_ids: tuple[str, ...]
    hidden_test_reserved_company_ids: tuple[str, ...]
    drawn_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("drawn_at", self.drawn_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "eligible_company_ids", tuple(self.eligible_company_ids))
        object.__setattr__(self, "validation_selected_company_ids", tuple(self.validation_selected_company_ids))
        object.__setattr__(self, "hidden_test_reserved_company_ids", tuple(self.hidden_test_reserved_company_ids))

        if tuple(sorted(self.eligible_company_ids)) != tuple(self.eligible_company_ids):
            raise ValueError("eligible_company_ids must already be canonically (ascending) sorted")
        if len(set(self.eligible_company_ids)) != len(self.eligible_company_ids):
            raise ValueError("eligible_company_ids must not contain duplicates")
        if self.eligible_company_ids_hash != canonical_population_hash(self.eligible_company_ids):
            raise ValueError("eligible_company_ids_hash does not match canonical_population_hash(eligible_company_ids)")

        overlap = set(self.validation_selected_company_ids) & set(self.hidden_test_reserved_company_ids)
        if overlap:
            raise ValueError(f"VALIDATION and HIDDEN_TEST selections are not disjoint: {sorted(overlap)}")
        for company_id in (*self.validation_selected_company_ids, *self.hidden_test_reserved_company_ids):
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
        expected_hidden_test = simple_random_hash_v1(
            eligible_population_candidate_ids=remaining,
            random_seed=self.preregistration.random_seed,
            sample_size_target=self.preregistration.hidden_test_sample_size_target,
        )
        if tuple(self.hidden_test_reserved_company_ids) != tuple(expected_hidden_test):
            raise ValueError(
                "hidden_test_reserved_company_ids does not match a fresh re-run of simple_random_hash_v1() over "
                "the population remaining after VALIDATION selection"
            )


def construct_corpus_v2_selection_draw(
    *, preregistration: CorpusV2Preregistration, eligible_company_ids: tuple[str, ...],
    draw_id: str, drawn_at: dt.datetime, recorded_at: dt.datetime,
) -> CorpusV2SelectionDraw:
    """Applies an already-frozen `CorpusV2Preregistration` to an
    already-frozen eligible company population, exactly once. VALIDATION
    is drawn first from the full population; HIDDEN_TEST is then drawn
    from whatever remains, guaranteeing disjointness by construction."""
    eligible_company_ids = tuple(sorted(eligible_company_ids))
    validation_selected = simple_random_hash_v1(
        eligible_population_candidate_ids=eligible_company_ids,
        random_seed=preregistration.random_seed,
        sample_size_target=preregistration.validation_sample_size_target,
    )
    remaining = tuple(sorted(set(eligible_company_ids) - set(validation_selected)))
    hidden_test_reserved = simple_random_hash_v1(
        eligible_population_candidate_ids=remaining,
        random_seed=preregistration.random_seed,
        sample_size_target=preregistration.hidden_test_sample_size_target,
    )
    return CorpusV2SelectionDraw(
        draw_id=draw_id, preregistration=preregistration,
        eligible_company_ids=eligible_company_ids,
        eligible_company_ids_hash=canonical_population_hash(eligible_company_ids),
        validation_selected_company_ids=validation_selected,
        hidden_test_reserved_company_ids=hidden_test_reserved,
        drawn_at=drawn_at, recorded_at=recorded_at,
    )
