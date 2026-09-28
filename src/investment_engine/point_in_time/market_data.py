"""Real, live-data producers for `MetricObservation`/`PriceObservation`,
per `docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`.

Closes the root cause that review identified: `ReverseDCFEngine`
(`expectations/reverse_dcf.py`) and closed-world `ChangeDiscoveryEngine`
are both already real, deterministic, and complete — neither has ever
been given real data to run on, because no producer anywhere in this
codebase writes a real `MetricObservation`/`PriceObservation` from a
real, public source. This module is that producer, and nothing else:
it does not modify `ReverseDCFEngine`, `ExpectationsGap`,
`ChangeDiscoveryEngine`, or any methodology; it only writes into the
already-real, unmodified repositories those engines already consume.

Two independent halves, each split into a thin, separately-testable
network-fetch function and a pure, deterministic transformation
function (mirroring `point_in_time.corpus_import`'s own
fetch/parse split):

    SEC XBRL company-facts  -> metric_observations_from_xbrl_facts()
        REVENUE, DILUTED_SHARES_OUTSTANDING (FACT, from a fixed, disclosed
        FAMILY of economically equivalent alternate XBRL concepts each --
        every concept in the family is ingested, never just the first one
        with any historical data, so a legacy tag-name a filer has since
        replaced can never permanently hide a fresher, real successor
        concept's own current data; two concepts in the same family
        agreeing or genuinely disagreeing for the same real period is
        never decided by concept-list order or name -- see this
        function's own docstring). REVENUE is additionally
        classified by its own real (start, end) span
        (docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md): an annual-duration
        fact (~364-366 days) is stored under metric_id "REVENUE"
        (ReverseDCFAssumptions's own existing default, unchanged); a
        quarter-only fact (~89-92 days) is stored under
        "REVENUE_QUARTERLY"; a YTD-cumulative or otherwise unclassifiable
        span is skipped, never guessed -- this is what closes the real,
        observed bug where a quarter-only and a YTD-cumulative REVENUE
        fact sharing one filing's period `end` date collapsed into a
        false VALUE_CONFLICT in both ReverseDCFEngine and
        ChangeDiscoveryEngine. NET_DEBT (DERIVED -- per
        docs/ENGINE_SPEC.md §3.2 a deterministic "Calculation" over Fact
        inputs is its own legitimate category, never itself relabeled
        FACT merely to satisfy a consumer -- from real
        LONG_TERM_DEBT_NONCURRENT + DEBT_CURRENT - CASH_AND_EQUIVALENTS
        facts for the SAME filing and SAME balance-sheet date -- never
        produced if any one component is missing; a missing tag is
        never assumed to mean zero. `ReverseDCFEngine` (round-4 review)
        was minimally adapted to resolve DERIVED net_debt rather than
        this producer mislabeling its category.).

    A recent market quote                -> price_observation_from_recent_quote()
        Exactly one real PriceObservation per call: the MOST RECENT
        bar in an already-fetched quote series. See that function's
        own docstring for why this is the only bar this module will
        ever honestly tag UNADJUSTED -- every provider empirically
        checked while building this module (Yahoo Finance's own
        "close" field, confirmed directly against AAPL's real August
        2020 4-for-1 split) retroactively rescales OLDER bars for
        every SPLIT that has occurred since, which is exactly the
        look-ahead-bias-shaped corruption `reverse_dcf.py`'s own
        Round-3 review already fixed once for this identical reason.
        This module never mislabels that data as UNADJUSTED to make
        it usable -- it simply does not produce a PriceObservation for
        any bar it cannot honestly certify.

Neither transformation function performs any network I/O itself --
each takes an already-fetched, already-parsed response (a real fixture
in tests, a real live call from the paired fetch function in
production) so the deterministic mapping logic is fully unit-testable
without a live network dependency, exactly mirroring
`point_in_time.corpus_import.import_corpus()`'s own "load already-
fetched content, never fetch inside the deterministic transform" shape.

Both `Jsonl*`/`InMemory*` repository idempotency: re-running either
producer over identical real input against a repository that already
holds the resulting observation is a safe no-op (checked via `get()`
before `add()`, mirroring `import_corpus()`'s own "already_present"
handling), never a duplicate-id error and never a silent second write.
"""

from __future__ import annotations

import datetime as dt
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping, Optional

from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument, SourceDocumentRepository
from investment_engine.point_in_time.metrics import (
    DerivationInfo,
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.prices import PriceObservation, PriceObservationRepository
from investment_engine.repricing.enums import PriceAdjustmentBasis

__all__ = [
    "SEC_USER_AGENT",
    "REVENUE_CONCEPTS",
    "DILUTED_SHARES_CONCEPTS",
    "LONG_TERM_DEBT_NONCURRENT_CONCEPT",
    "LONG_TERM_DEBT_GENERIC_CONCEPT",
    "LONG_TERM_DEBT_CONCEPTS",
    "CURRENT_DEBT_CONCEPTS",
    "ADDITIONAL_DEBT_CONCEPTS",
    "TOTAL_DEBT_CONCEPT",
    "TOTAL_DEBT_CONCEPTS",
    "CASH_CONCEPTS",
    "REVENUE_QUARTERLY_METRIC_ID",
    "DILUTED_SHARES_QUARTERLY_METRIC_ID",
    "REVENUE_YTD_HALF_METRIC_ID",
    "REVENUE_YTD_THREE_QUARTER_METRIC_ID",
    "REVENUE_TTM_METRIC_ID",
    "MetricIngestionResult",
    "fetch_xbrl_concept",
    "fetch_filing_accepted_at",
    "metric_observations_from_xbrl_facts",
    "fetch_recent_quote",
    "price_observation_from_recent_quote",
]

# A descriptive User-Agent is required by SEC's own access policy for
# data.sec.gov -- never omitted, matching this session's own prior
# EDGAR-acquisition convention.
SEC_USER_AGENT = "investment-engine-research contact@example.com"

# Fixed, disclosed concept-priority lists -- never a silent cross-concept
# "best guess": a company's data is used only via ONE of these, tried in
# this exact order, and which one was actually used is recorded on every
# resulting MetricObservation's own metric_id (REVENUE/DILUTED_SHARES_
# OUTSTANDING are the metric_id this codebase already uses everywhere
# else, e.g. reverse_dcf.py's own default `revenue_metric_id`/
# `diluted_shares_metric_id` -- this module reuses those exact names,
# never invents new ones).
REVENUE_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "Revenues"),
    ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
)
# Deliberately a single-member family. `dei:EntityCommonStockSharesOutstanding`
# was removed (docs/DILUTED_SHARES_SEMANTICS_AUDIT.md) after auditing what
# ReverseDCF's `equity_value / diluted_shares` division actually requires:
# a share count on the SAME diluted, per-period basis as the revenue/
# net_debt it is compared against. `EntityCommonStockSharesOutstanding` is
# a BASIC (not diluted) count, INSTANT as of the filing's cover-page date
# (routinely weeks/months after the fiscal period end it would be paired
# with) -- it fails all three of concept-family membership's own
# requirements (economic quantity, dilution treatment, and accounting-
# period alignment), never a genuine substitute the way REVENUE_CONCEPTS'
# two members are for each other. Silently accepting it here previously
# risked a silent valuation error (wrong divisor, never surfaced as a
# conflict) rather than OPTT/SMG's fail-closed CONFLICTING_EVIDENCE. No
# replacement/fallback concept is added in its place: a company that does
# not report `WeightedAverageNumberOfDilutedSharesOutstanding` for the
# matching period now correctly yields INSUFFICIENT_EVIDENCE for shares,
# never a fabricated substitute.
DILUTED_SHARES_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"),
)

# Approved in docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md -- expands the
# original fixed three-concept triad with additional standard, generally
# applicable us-gaap concepts real filers commonly use instead of (or in
# addition to) the original three, e.g. `LongTermDebtCurrent` ("current
# portion of long-term debt", entirely absent from the original list) and
# `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` (the
# post-ASU-2016-18 combined presentation many filers switched to). None of
# these is company-specific; see market_data.py's own NET_DEBT derivation
# logic below for exactly how they are combined, and the feasibility
# review for why each inclusion/exclusion decision was made.
LONG_TERM_DEBT_NONCURRENT_CONCEPT: tuple[str, str] = ("us-gaap", "LongTermDebtNoncurrent")
# docs/NET_DEBT_GENERIC_MAPPING_SAFETY_REVIEW.md: verified directly against
# real SEC filings' own embedded us-gaap taxonomy documentation (not
# inferred from any one issuer's balance-sheet presentation) --
# `LongTermDebtAndCapitalLeaseObligations`'s own definition is "Amount of
# long-term debt and capital lease obligation due after one year or beyond
# the normal operating cycle, if longer" -- it EXCLUDES current maturities
# by definition (its own sibling concept,
# LongTermDebtAndCapitalLeaseObligationsCurrent, covers those separately),
# making it structurally equivalent to LongTermDebtNoncurrent: an
# alternate NONCURRENT-only anchor, never a complete total by itself. The
# two are alternate representations of the SAME thing for a given issuer
# (an issuer uses one or the other), never additive, and never assumed to
# agree if somehow both are present at once (see
# LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS' resolution below).
LONG_TERM_DEBT_AND_CAPITAL_LEASE_CONCEPT: tuple[str, str] = ("us-gaap", "LongTermDebtAndCapitalLeaseObligations")
LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS: tuple[tuple[str, str], ...] = (
    LONG_TERM_DEBT_NONCURRENT_CONCEPT,
    LONG_TERM_DEBT_AND_CAPITAL_LEASE_CONCEPT,
)
LONG_TERM_DEBT_GENERIC_CONCEPT: tuple[str, str] = ("us-gaap", "LongTermDebt")
LONG_TERM_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (
    *LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS,
    LONG_TERM_DEBT_GENERIC_CONCEPT,
)
CURRENT_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "LongTermDebtCurrent"),
    ("us-gaap", "DebtCurrent"),
    ("us-gaap", "ShortTermBorrowings"),
    # docs/NET_DEBT_GENERIC_MAPPING_SAFETY_REVIEW.md: each is a genuinely
    # distinct current-debt instrument category (revolving credit, secured
    # term debt) confirmed via real balance-sheet cross-checks to coexist
    # additively with the three above, never a synonym for any of them --
    # unlike the convertible-debt concepts below, these do not need
    # substitute-family treatment. `NotesPayableCurrent` was evaluated and
    # REJECTED (not merely downgraded): it matched CNVS's real consolidated
    # balance sheet exactly, but the identical concept, for QIND, turned
    # out to be tagged EXCLUSIVELY under per-lender dimensional contexts
    # (us-gaap:DebtInstrumentAxis with individual lender-name members, e.g.
    # "RBCapitalPartnersInc") in the real filing's own XBRL instance -- SEC's
    # companyconcept API (this pipeline's only data source) silently
    # flattens away that dimensional qualifier, surfacing what looks like a
    # clean, consolidated $9,000,000 current-notes balance that does not
    # correspond to any real line on QIND's actual balance sheet at all.
    # Its safety is therefore proven issuer-dependent, not generic -- the
    # exact class of risk this review's own required test ("safe only if
    # the generic rule itself is safe, not merely correct for the issuer
    # that motivated it") exists to catch.
    ("us-gaap", "LinesOfCreditCurrent"),
    ("us-gaap", "SecuredDebtCurrent"),
)
# Substitute families: synonymous alternate tags real filers use for the
# IDENTICAL convertible-debt quantity (current or noncurrent) -- never
# additive. Resolved via `_resolve_debt_alternatives` below: agreeing
# values corroborate (one representative used, never summed); disagreeing
# values are a genuine, surfaced conflict, exactly the same principle
# REVENUE_CONCEPTS already established for revenue concept families.
CONVERTIBLE_DEBT_CURRENT_FAMILY: tuple[tuple[str, str], ...] = (
    ("us-gaap", "ConvertibleNotesPayableCurrent"),
    ("us-gaap", "ConvertibleDebtCurrent"),
)
CONVERTIBLE_DEBT_NONCURRENT_FAMILY: tuple[tuple[str, str], ...] = (
    ("us-gaap", "ConvertibleDebtNoncurrent"),
    ("us-gaap", "ConvertibleLongTermNotesPayable"),
)
ADDITIONAL_DEBT_SUBSTITUTE_FAMILIES: tuple[tuple[tuple[str, str], ...], ...] = (
    CONVERTIBLE_DEBT_CURRENT_FAMILY,
    CONVERTIBLE_DEBT_NONCURRENT_FAMILY,
)
ADDITIONAL_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "FinanceLeaseLiabilityNoncurrent"),
    ("us-gaap", "FinanceLeaseLiabilityCurrent"),
    *CONVERTIBLE_DEBT_CURRENT_FAMILY,
    *CONVERTIBLE_DEBT_NONCURRENT_FAMILY,
    # SecuredLongTermDebt's own name is definitionally PARTIAL -- "secured"
    # implies unsecured long-term debt could exist elsewhere -- so it is
    # never a primary/total anchor, only ever an additive component
    # alongside a defensible anchor/total.
    ("us-gaap", "SecuredLongTermDebt"),
)
TOTAL_DEBT_CONCEPT: tuple[str, str] = ("us-gaap", "DebtLongtermAndShorttermCombinedAmount")
# docs/NET_DEBT_GENERIC_MAPPING_SAFETY_REVIEW.md: verified directly against
# a real SEC filing's own embedded taxonomy documentation --
# `NotesAndLoansPayable`'s own definition is "Including the current and
# noncurrent portions, carrying value as of the balance sheet date of all
# notes and loans payable" -- unlike LongTermDebtAndCapitalLeaseObligations
# above, its OWN definition explicitly claims completeness across BOTH
# current and noncurrent for its category, making it a genuine alternate
# TOTAL-debt representation, trusted alone exactly like
# DebtLongtermAndShorttermCombinedAmount -- never inferred from any one
# issuer merely reporting nothing else.
NOTES_AND_LOANS_PAYABLE_CONCEPT: tuple[str, str] = ("us-gaap", "NotesAndLoansPayable")
TOTAL_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (TOTAL_DEBT_CONCEPT, NOTES_AND_LOANS_PAYABLE_CONCEPT)
CASH_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations"),
    ("us-gaap", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"),
)

# Every concept that can contribute to a NET_DEBT derivation is stored as
# its own real FACT observation first (never skipped merely because it
# ends up on the "debt" side of a Calculation) -- this maps each concept
# to the metric_id its own FACT observation is stored under, exactly the
# same convention the original three-concept implementation already used
# for LONG_TERM_DEBT_NONCURRENT/DEBT_CURRENT/CASH_AND_EQUIVALENTS. Every
# concept has its OWN distinct metric_id (never shared, even within a
# substitute family) so two synonymous concepts can never collide into one
# observation_id regardless of which one a given derivation resolves to.
_DEBT_COMPONENT_METRIC_IDS: Mapping[tuple[str, str], str] = {
    LONG_TERM_DEBT_NONCURRENT_CONCEPT: "LONG_TERM_DEBT_NONCURRENT",
    LONG_TERM_DEBT_AND_CAPITAL_LEASE_CONCEPT: "LONG_TERM_DEBT_AND_CAPITAL_LEASE_OBLIGATIONS",
    LONG_TERM_DEBT_GENERIC_CONCEPT: "LONG_TERM_DEBT",
    ("us-gaap", "LongTermDebtCurrent"): "LONG_TERM_DEBT_CURRENT",
    ("us-gaap", "DebtCurrent"): "DEBT_CURRENT",
    ("us-gaap", "ShortTermBorrowings"): "SHORT_TERM_BORROWINGS",
    ("us-gaap", "LinesOfCreditCurrent"): "LINES_OF_CREDIT_CURRENT",
    ("us-gaap", "SecuredDebtCurrent"): "SECURED_DEBT_CURRENT",
    ("us-gaap", "FinanceLeaseLiabilityNoncurrent"): "FINANCE_LEASE_LIABILITY_NONCURRENT",
    ("us-gaap", "FinanceLeaseLiabilityCurrent"): "FINANCE_LEASE_LIABILITY_CURRENT",
    ("us-gaap", "ConvertibleNotesPayableCurrent"): "CONVERTIBLE_NOTES_PAYABLE_CURRENT",
    ("us-gaap", "ConvertibleDebtCurrent"): "CONVERTIBLE_DEBT_CURRENT",
    ("us-gaap", "ConvertibleDebtNoncurrent"): "CONVERTIBLE_DEBT_NONCURRENT",
    ("us-gaap", "ConvertibleLongTermNotesPayable"): "CONVERTIBLE_LONG_TERM_NOTES_PAYABLE",
    ("us-gaap", "SecuredLongTermDebt"): "SECURED_LONG_TERM_DEBT",
    TOTAL_DEBT_CONCEPT: "DEBT_TOTAL_LONGTERM_AND_SHORTTERM",
    NOTES_AND_LOANS_PAYABLE_CONCEPT: "DEBT_TOTAL_NOTES_AND_LOANS_PAYABLE",
}


# --------------------------------------------------------------------
# SEC XBRL -> MetricObservation
# --------------------------------------------------------------------


def fetch_xbrl_concept(cik: int, taxonomy: str, concept: str) -> Optional[dict]:
    """Thin, real network fetch of one SEC XBRL company-concept response
    (`data.sec.gov/api/xbrl/companyconcept/CIK{cik}/{taxonomy}/{concept}.json`).
    Returns `None` (never raises) when SEC has no such concept for this
    company at all (a real, expected, non-error case for a company that
    simply never reported that specific tag) -- any other HTTP failure
    propagates, since that is a genuine fetch problem, not an absent-
    concept signal. No transformation happens here; `metric_observations_
    from_xbrl_facts()` is the only place real values are interpreted."""
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/{taxonomy}/{concept}.json"
    req = urllib.request.Request(url, headers={"User-Agent": SEC_USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def fetch_filing_accepted_at(cik: int, accession_number: str) -> Optional[dt.datetime]:
    """Thin, real network fetch of one filing's own exact
    `<ACCEPTANCE-DATETIME>` header from its full submission text file --
    the identical technique already used and verified this session for
    `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md`'s own real corpus
    acquisition. Returns `None` (never raises, never fabricates a
    fallback timestamp) if the header cannot be found."""
    import re

    accn_no_dashes = accession_number.replace("-", "")
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn_no_dashes}/{accession_number}.txt"
    req = urllib.request.Request(url, headers={"User-Agent": SEC_USER_AGENT, "Range": "bytes=0-2000"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        head = resp.read().decode("latin-1", errors="replace")
    match = re.search(r"<ACCEPTANCE-DATETIME>(\d{14})", head)
    if match is None:
        return None
    raw = match.group(1)
    naive = dt.datetime(
        int(raw[0:4]), int(raw[4:6]), int(raw[6:8]), int(raw[8:10]), int(raw[10:12]), int(raw[12:14])
    )
    # SEC EDGAR acceptance timestamps are always Eastern time.
    return naive.replace(tzinfo=dt.timezone(dt.timedelta(hours=-5)))


@dataclass(frozen=True)
class MetricIngestionResult:
    """Everything one `metric_observations_from_xbrl_facts()` call
    produced, successes and honest non-productions alike (CLAUDE.md:
    preserve negative evidence -- a metric that could not be produced,
    and exactly why, is information too, never silently dropped)."""

    observations: tuple[MetricObservation, ...]
    skipped: tuple[str, ...]
    concepts_used: Mapping[str, str]


def _duration_key(fact: Mapping[str, Any]) -> tuple[Optional[str], str]:
    return (fact.get("start"), fact["end"])


def _period_effective_at(end_date_str: str) -> dt.datetime:
    year, month, day = (int(p) for p in end_date_str.split("-"))
    return dt.datetime(year, month, day, tzinfo=dt.timezone.utc)


def _parse_date(date_str: str) -> dt.date:
    year, month, day = (int(p) for p in date_str.split("-"))
    return dt.date(year, month, day)


# Approved in docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md §4/§10 -- a real,
# non-fabricated collision was found in MRK's own real 10-Q XBRL data: a
# quarter-only REVENUE duration fact and a year-to-date REVENUE duration
# fact routinely share the exact same period `end` date, so keying only on
# `effective_at` (as this module did before this fix) silently collapses
# them into one false VALUE_CONFLICT downstream (both in ReverseDCFEngine
# and ChangeDiscoveryEngine). These bounds classify a duration fact's
# period kind directly from its own already-present `(start, end)` --
# never a new fetch, never a guess: any span outside all four windows
# (a YTD half-year/three-quarter cumulative fact, or a genuine stub period
# from a mid-year IPO/spin-off/fiscal-year change) is UNCLASSIFIABLE and
# is skipped, never forced into the nearest bucket. Originally built for
# REVENUE only; docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md approved
# reusing the identical classifier, unmodified, for
# DILUTED_SHARES_OUTSTANDING -- the exact same real collision (a
# quarter-only and a year-to-date-cumulative weighted-average-diluted-
# shares fact sharing one period `end` date) was independently confirmed
# in 9 of the 16 real companies in
# docs/EXPECTATIONS_GAP_LIVE_EXPERIMENT_001.md.
_QUARTER_DAYS = range(89, 93)  # 89-92 days inclusive
_YTD_HALF_DAYS = range(180, 184)  # 180-183 days inclusive
_YTD_THREE_QUARTER_DAYS = range(271, 276)  # 271-275 days inclusive
_ANNUAL_DAYS = range(364, 367)  # 364-366 days inclusive

REVENUE_QUARTERLY_METRIC_ID = "REVENUE_QUARTERLY"
DILUTED_SHARES_QUARTERLY_METRIC_ID = "DILUTED_SHARES_OUTSTANDING_QUARTERLY"

# docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md: YTD-cumulative REVENUE facts
# were previously discarded entirely after classification (never stored
# under any metric_id) -- the quarter/YTD collision fix above only ever
# needed to keep them from colliding with QUARTER/ANNUAL, not to erase
# them. They are now stored under their own metric_ids so a later,
# explicit REVENUE_TTM derivation (FY + current YTD - prior-year
# comparable YTD) has real, PIT-safe, provenance-preserving observations
# to build on, rather than needing a second, separate re-fetch/re-parse
# of the same raw facts.
REVENUE_YTD_HALF_METRIC_ID = "REVENUE_YTD_HALF"
REVENUE_YTD_THREE_QUARTER_METRIC_ID = "REVENUE_YTD_THREE_QUARTER"
REVENUE_TTM_METRIC_ID = "REVENUE_TTM"


# TTM construction tolerances (docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md):
# a fiscal year immediately preceding a period should end right before
# that period starts (a few days' slack for 52/53-week filers whose
# fiscal year-end floats, e.g. "closest Saturday to Dec 31"); two periods
# "one year apart" are never assumed to be exactly 365 days apart for the
# same reason -- a 53-week fiscal year adds a full extra week, and the
# year after one removes it. Both windows are deliberately generous
# (roughly +/-2 weeks) rather than a tight, issuer-tuned number, since no
# issuer-specific exception is permitted.
_TTM_FY_ANCHOR_GAP_DAYS = range(0, 11)
_TTM_YEAR_APART_DAYS = range(355, 381)


def _classify_duration_kind(start_str: str, end_str: str) -> str:
    """Returns one of "ANNUAL", "QUARTER", "YTD_HALF",
    "YTD_THREE_QUARTER", "OTHER" -- purely a function of a duration fact's
    own real `start`/`end` strings, per the exact day-count windows
    approved in docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md §4. "OTHER"
    covers every span this module does not have an approved, disclosed
    rule for (YTD cumulative periods and genuine stub periods alike) --
    callers must treat "OTHER" as "do not ingest this fact", never as a
    fourth bucket to guess a meaning for. Used identically for both
    REVENUE and DILUTED_SHARES_OUTSTANDING duration facts (never for an
    INSTANT fact, which has no `start` at all and so never reaches this
    function)."""
    days = (_parse_date(end_str) - _parse_date(start_str)).days
    if days in _QUARTER_DAYS:
        return "QUARTER"
    if days in _YTD_HALF_DAYS:
        return "YTD_HALF"
    if days in _YTD_THREE_QUARTER_DAYS:
        return "YTD_THREE_QUARTER"
    if days in _ANNUAL_DAYS:
        return "ANNUAL"
    return "OTHER"


def _ttm_values_conflict(observations: list[MetricObservation]) -> bool:
    if len(observations) <= 1:
        return False
    first = observations[0].reported_value
    return any(o.reported_value != first for o in observations[1:])


def _ttm_representative(observations: list[MetricObservation]) -> Optional[MetricObservation]:
    """None if `observations` (all sharing one (concept, kind, start, end)
    key) genuinely disagree -- e.g. SMG's real Hawthorne-recast comparative
    quarters, reported differently across accessions for the identical
    period. TTM construction must never silently pick a side of a real
    disagreement; the caller treats None as "this leg is blocked", not
    "this leg is missing"."""
    if _ttm_values_conflict(observations):
        return None
    return sorted(observations, key=lambda o: o.observation_id)[0]


def _derive_revenue_ttm(
    *,
    cik: int,
    company_id: str,
    revenue_family_facts: list[tuple[tuple[str, str], str, Mapping[str, Any], MetricObservation]],
    metric_observations: MetricObservationRepository,
    observations: list[MetricObservation],
    skipped: list[str],
    concepts_used: dict[str, str],
    methodology_version: str,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
) -> None:
    """REVENUE_TTM (DERIVED): latest FY + current YTD - prior-year
    comparable YTD (docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md). A discrete
    QUARTER fact is itself eligible as a "current"/"prior" leg exactly
    when an FY anchor ends right before it starts -- i.e. it is a real Q1,
    the one-quarter-long "YTD" of its own fiscal year; a Q2/Q3/Q4 discrete
    quarter never has an FY ending immediately before it, so it is never
    mistaken for one.

    Never constructed from a bare numeric coincidence: FY anchor, current
    leg, and prior-comparable leg must all be the SAME real XBRL concept
    (concept-family membership alone does not establish economic
    equivalence -- the OPTT audit's own finding) and must temporally align
    as the same fiscal position one year apart, within a tolerant window
    (52/53-week fiscal calendars legitimately shift period boundaries a
    few days year over year; a bare 365-day assumption would wrongly
    reject or wrongly accept real data). Any leg whose own same-(concept,
    kind, period) candidates genuinely disagree (a real restatement/recast
    across accessions) blocks construction for that period entirely --
    never silently resolved by picking one side."""
    by_kind: dict[str, dict[tuple[tuple[str, str], str, str], list[MetricObservation]]] = {
        "QUARTER": {}, "YTD_HALF": {}, "YTD_THREE_QUARTER": {}, "ANNUAL": {},
    }
    for concept_pair, kind, fact, obs in revenue_family_facts:
        by_kind[kind].setdefault((concept_pair, fact["start"], fact["end"]), []).append(obs)

    annual_by_concept: dict[tuple[str, str], list[tuple[str, str, list[MetricObservation]]]] = {}
    for (concept_pair, start, end), group in by_kind["ANNUAL"].items():
        annual_by_concept.setdefault(concept_pair, []).append((start, end, group))

    for kind in ("QUARTER", "YTD_HALF", "YTD_THREE_QUARTER"):
        for (concept_pair, cur_start, cur_end), cur_group in by_kind[kind].items():
            current = _ttm_representative(cur_group)
            if current is None:
                skipped.append(
                    f"REVENUE_TTM: blocked -- independent {concept_pair[0]}:{concept_pair[1]} observations "
                    f"disagree for period {cur_start!r}..{cur_end!r}"
                )
                continue

            fy_candidates = [
                (fy_start, fy_end, group) for fy_start, fy_end, group in annual_by_concept.get(concept_pair, ())
                if (_parse_date(cur_start) - _parse_date(fy_end)).days in _TTM_FY_ANCHOR_GAP_DAYS
            ]
            if not fy_candidates:
                continue  # no FY anchor at all -- missing component, not a conflict; silently no TTM here
            if len(fy_candidates) > 1:
                skipped.append(
                    f"REVENUE_TTM: blocked -- more than one FY anchor candidate for "
                    f"{concept_pair[0]}:{concept_pair[1]} period ending {cur_end!r}"
                )
                continue
            fy_start, fy_end, fy_group = fy_candidates[0]
            fy_repr = _ttm_representative(fy_group)
            if fy_repr is None:
                skipped.append(
                    f"REVENUE_TTM: blocked -- independent {concept_pair[0]}:{concept_pair[1]} FY-anchor "
                    f"observations disagree for period ending {fy_end!r}"
                )
                continue

            prior_candidates = [
                (p_start, p_end, group) for (p_concept, p_start, p_end), group in by_kind[kind].items()
                if p_concept == concept_pair
                and (p_start, p_end) != (cur_start, cur_end)
                and (_parse_date(cur_start) - _parse_date(p_start)).days in _TTM_YEAR_APART_DAYS
                and (_parse_date(cur_end) - _parse_date(p_end)).days in _TTM_YEAR_APART_DAYS
            ]
            if not prior_candidates:
                continue  # no prior-year comparable -- missing component, not a conflict
            if len(prior_candidates) > 1:
                skipped.append(
                    f"REVENUE_TTM: blocked -- more than one prior-year-comparable candidate for "
                    f"{concept_pair[0]}:{concept_pair[1]} period ending {cur_end!r}"
                )
                continue
            prior_start, prior_end, prior_group = prior_candidates[0]
            # Sanity containment: the prior-year comparable leg must fall
            # (with a generous +/-15-day slack for 52/53-week calendars)
            # WITHIN the fiscal year FY anchor represents -- i.e. on/after
            # the fiscal year's own start and on/before its own end. (A Q1
            # or half-year comparable leg ends WELL BEFORE the fiscal
            # year's own end, by design -- checking closeness to fy_end
            # here, rather than containment within [fy_start, fy_end],
            # would wrongly reject every genuine Q1/half-year case.) Guards
            # against a fiscal-calendar mismatch that happened to satisfy
            # the two pairwise one-year-apart checks above in isolation.
            slack = dt.timedelta(days=15)
            if not (
                _parse_date(prior_start) >= _parse_date(fy_start) - slack
                and _parse_date(prior_end) <= _parse_date(fy_end) + slack
            ):
                skipped.append(
                    f"REVENUE_TTM: blocked -- fiscal-calendar mismatch between the FY anchor ({fy_start!r}.."
                    f"{fy_end!r}) and the prior-year-comparable period ({prior_start!r}..{prior_end!r}) for "
                    f"{concept_pair[0]}:{concept_pair[1]}"
                )
                continue
            prior_repr = _ttm_representative(prior_group)
            if prior_repr is None:
                skipped.append(
                    f"REVENUE_TTM: blocked -- independent {concept_pair[0]}:{concept_pair[1]} prior-year-"
                    f"comparable observations disagree for period ending {prior_end!r}"
                )
                continue

            ttm_id = f"XBRL-{cik}-REVENUE_TTM-{concept_pair[1]}-{cur_start}-{cur_end}"
            if metric_observations.get(ttm_id) is not None:
                continue  # idempotent replay

            ttm_value = fy_repr.reported_value + current.reported_value - prior_repr.reported_value
            formula = (
                f"REVENUE_TTM = ANNUAL[{fy_start}..{fy_end}] + {kind}[{cur_start}..{cur_end}] - "
                f"{kind}[{prior_start}..{prior_end}] (concept {concept_pair[0]}:{concept_pair[1]})"
            )
            ttm_obs = MetricObservation(
                observation_id=ttm_id,
                metric_id=REVENUE_TTM_METRIC_ID,
                company_id=company_id,
                category=MetricValueCategory.DERIVED,
                reported_value=ttm_value,
                effective_at=_period_effective_at(cur_end),
                publicly_available_at=max(
                    fy_repr.publicly_available_at, current.publicly_available_at, prior_repr.publicly_available_at,
                ),
                ingested_at=ingested_at,
                recorded_at=recorded_at,
                derivation=DerivationInfo(
                    input_observation_ids=(fy_repr.observation_id, current.observation_id, prior_repr.observation_id),
                    methodology_version=methodology_version,
                    formula=formula,
                ),
            )
            metric_observations.add(ttm_obs)
            observations.append(ttm_obs)
            concepts_used[REVENUE_TTM_METRIC_ID] = formula


def metric_observations_from_xbrl_facts(
    *,
    company_id: str,
    cik: int,
    concept_responses: Mapping[tuple[str, str], Optional[dict]],
    filing_accepted_at: Mapping[str, dt.datetime],
    documents: SourceDocumentRepository,
    metric_observations: MetricObservationRepository,
    run_id: str,
    methodology_version: str,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
) -> MetricIngestionResult:
    """Pure transformation (no network I/O): maps already-fetched SEC XBRL
    company-concept responses onto real `MetricObservation`s.

    `concept_responses` must map every `(taxonomy, concept)` pair named in
    `REVENUE_CONCEPTS`/`DILUTED_SHARES_CONCEPTS`/`LONG_TERM_DEBT_CONCEPTS`/
    `CURRENT_DEBT_CONCEPTS`/`CASH_CONCEPTS` this caller wants attempted to
    either the real, already-fetched `fetch_xbrl_concept()` result or
    `None` (concept not fetched/not present) -- a pair simply absent from
    this mapping is treated identically to `None`, never as an error.

    `filing_accepted_at` must map every real accession number
    (`fact["accn"]`) that might be encountered to its own real, already-
    fetched `fetch_filing_accepted_at()` result. A fact whose accession
    number is not present in this mapping is SKIPPED (recorded in
    `MetricIngestionResult.skipped`), never given a fabricated or
    approximated timestamp -- `publicly_available_at` must be a real,
    verified filing-acceptance instant or the fact is not used at all.

    REVENUE and DILUTED_SHARES_OUTSTANDING are each resolved from EVERY
    concept in their own family (`REVENUE_CONCEPTS`/`DILUTED_SHARES_CONCEPTS`)
    present in `concept_responses`, never just the first one with any
    data (this task's own fix -- see the module docstring and
    `_make_fact_observation`'s `disambiguate_by_concept` for why two
    concepts in a family never collide into one observation_id), and
    produced as FACT observations. Both are additionally routed by their
    own real (start, end) span into an annual-duration metric_id
    ("REVENUE"/"DILUTED_SHARES_OUTSTANDING") or a quarter-only-duration
    metric_id ("REVENUE_QUARTERLY"/"DILUTED_SHARES_OUTSTANDING_QUARTERLY");
    a YTD-cumulative or unclassifiable span is skipped (see
    `_classify_duration_kind`) -- per docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md
    (REVENUE) and docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md
    (DILUTED_SHARES_OUTSTANDING, the identical real collision independently
    confirmed for shares), this prevents a quarter-only and a YTD-cumulative
    fact sharing one period `end` date from colliding into a false
    VALUE_CONFLICT downstream. `DILUTED_SHARES_CONCEPTS` intentionally
    excludes any INSTANT, basic-share-count concept (e.g. the DEI cover-page
    `EntityCommonStockSharesOutstanding` fact) -- docs/DILUTED_SHARES_SEMANTICS_AUDIT.md
    found it is neither diluted nor period-matched to the fiscal date it
    would be paired with, so an instant fact reaching this function is
    treated as malformed data for this family and skipped, never silently
    accepted as a substitute.

    NET_DEBT is produced as a DERIVED observation (per docs/ENGINE_SPEC.md
    §3.2's Fact/Calculation distinction -- a deterministic combination of
    separately reported facts, never itself one reported figure, so it is
    never stored as FACT) using the general-rule normalizer approved in
    docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md: per (accession,
    period-end), `LONG_TERM_DEBT_NONCURRENT_CONCEPT` is trusted alone (its
    own XBRL definition already excludes current maturities) plus every
    `CURRENT_DEBT_CONCEPTS`/`ADDITIONAL_DEBT_CONCEPTS` fact also present at
    the identical period; failing that, `TOTAL_DEBT_CONCEPT` (a single
    reported aggregate) is trusted alone; failing that, the scope-ambiguous
    `LONG_TERM_DEBT_GENERIC_CONCEPT` is trusted only when accompanied by
    EXACTLY ONE corroborating current/additional concept at the same
    period (zero is unresolvable ambiguity; two or more compounds an
    already-uncertain scope with an unverifiable additivity assumption,
    exactly SAFX's real, correctly-unresolved case in that review). A
    missing debt/cash tag is never assumed to mean zero; an unresolvable
    combination is recorded in `skipped`, never guessed.
    """
    observations: list[MetricObservation] = []
    skipped: list[str] = []
    concepts_used: dict[str, str] = {}
    seq = 0

    def _ensure_filing_document(accn: str) -> Optional[str]:
        accepted_at = filing_accepted_at.get(accn)
        if accepted_at is None:
            return None
        require_timezone_aware("filing_accepted_at", accepted_at)
        doc_id = f"SEC-XBRL-FILING-{accn}"
        if documents.get_version(doc_id) is None:
            raw = RawDocumentContent(f"SEC XBRL-tagged filing, accession {accn}, CIK {cik}")
            documents.add(
                SourceDocument(
                    document_version_id=doc_id,
                    source_id=doc_id,
                    source_type="SEC_XBRL_FILING",
                    document_location=f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&accession_number={accn}",
                    raw_content=raw,
                    content_hash=raw.content_hash(),
                    publicly_available_at=accepted_at,
                    ingested_at=ingested_at,
                    recorded_at=recorded_at,
                )
            )
        return doc_id

    def _facts_for(pair: tuple[str, str]) -> list[dict]:
        response = concept_responses.get(pair)
        if response is None:
            return []
        facts: list[dict] = []
        for unit_facts in response.get("units", {}).values():
            facts.extend(unit_facts)
        return facts

    def _make_fact_observation(
        metric_id: str, concept_pair: tuple[str, str], fact: Mapping[str, Any], *, disambiguate_by_concept: bool = False,
    ) -> Optional[MetricObservation]:
        nonlocal seq
        accn = fact.get("accn")
        end = fact.get("end")
        val = fact.get("val")
        if accn is None or end is None or val is None:
            skipped.append(f"{metric_id}: malformed XBRL fact (missing accn/end/val): {fact!r}")
            return None
        doc_id = _ensure_filing_document(accn)
        if doc_id is None:
            skipped.append(
                f"{metric_id}: skipped fact for accession {accn!r} (period end {end!r}) -- no real "
                "filing_accepted_at timestamp was supplied for this accession"
            )
            return None
        document = documents.get_version(doc_id)
        seq += 1
        # `disambiguate_by_concept` embeds the real XBRL concept name in the
        # id -- required whenever a metric_id can legitimately be sourced
        # from more than one concept in the SAME call (a concept FAMILY,
        # e.g. REVENUE_CONCEPTS), so that two different concepts reporting
        # the identical (accn, start, end) never collide onto one
        # observation_id and get silently treated as an idempotent replay
        # of each other -- they are two independent claims, not one fact
        # seen twice, and both must reach the repository to be compared.
        # Never needed for a metric_id sourced from exactly one fixed
        # concept (all debt/cash/net_debt component metric_ids), so their
        # existing id format is left completely unchanged.
        concept_segment = f"-{concept_pair[1]}" if disambiguate_by_concept else ""
        obs_id = f"XBRL-{cik}-{metric_id}{concept_segment}-{accn}-{fact.get('start') or 'INSTANT'}-{end}"
        if metric_observations.get(obs_id) is not None:
            return None  # idempotent replay: already produced, safe no-op
        observation = MetricObservation(
            observation_id=obs_id,
            metric_id=metric_id,
            company_id=company_id,
            category=MetricValueCategory.FACT,
            reported_value=float(val),
            effective_at=_period_effective_at(end),
            publicly_available_at=document.publicly_available_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
            source_id=doc_id,
        )
        metric_observations.add(observation)
        concepts_used.setdefault(metric_id, f"{concept_pair[0]}:{concept_pair[1]}")
        return observation

    # --- REVENUE: every concept in the FAMILY is ingested, never just the
    # first with any data. `REVENUE_CONCEPTS` names economically
    # equivalent alternate XBRL tags for the SAME underlying quantity
    # (typically a pre-/post-ASC-606 tag-name transition) -- never a set
    # of concepts meant to be summed, unlike ADDITIONAL_DEBT_CONCEPTS'
    # genuinely additive relationship. The previous design (`_pick_concept`,
    # removed) committed to the FIRST concept in this list with ANY
    # historical data at all and never even looked at the others -- for a
    # real filer (SMG) whose legacy `Revenues` tag has data only through
    # 2015, this permanently hid the fresher, economically equivalent
    # `RevenueFromContractWithCustomerExcludingAssessedTax` tag's real,
    # current data. Every concept's facts are now individually classified
    # by their own real (start, end) span exactly as before, and stored
    # with a concept-disambiguated observation_id (see
    # `_make_fact_observation`) so that two concepts genuinely reporting
    # the SAME period never collide into one id. What happens next is
    # deliberately NOT decided here: two concepts agreeing on a period's
    # value are two independent, corroborating claims (`_values_conflict`
    # downstream already treats agreeing claims as corroboration, not
    # conflict -- this is the exact, already-tested "two agreeing
    # independent claims" semantic, now able to apply to a cross-concept
    # pair for the first time); two concepts genuinely DISAGREEING for the
    # same period become a real, visible CONFLICTING_EVIDENCE downstream,
    # exactly like any other independent-claims disagreement -- never
    # silently resolved by concept-list order, concept name, or recency.
    any_revenue_concept_populated = False
    # Every stored REVENUE-family observation, alongside the real concept
    # and classified period kind that produced it -- the only input
    # `_derive_revenue_ttm` (below) needs; never re-parses observation_id
    # strings to recover concept identity.
    revenue_family_facts: list[tuple[tuple[str, str], str, Mapping[str, Any], MetricObservation]] = []
    for concept_pair in REVENUE_CONCEPTS:
        facts = _facts_for(concept_pair)
        if facts:
            any_revenue_concept_populated = True
        for fact in facts:
            start, end = fact.get("start"), fact.get("end")
            if start is None or end is None:
                skipped.append(f"REVENUE: malformed or non-duration fact (missing start/end): {fact!r}")
                continue
            period_kind = _classify_duration_kind(start, end)
            if period_kind == "ANNUAL":
                target_metric_id = "REVENUE"
            elif period_kind == "QUARTER":
                target_metric_id = REVENUE_QUARTERLY_METRIC_ID
            elif period_kind == "YTD_HALF":
                target_metric_id = REVENUE_YTD_HALF_METRIC_ID
            elif period_kind == "YTD_THREE_QUARTER":
                target_metric_id = REVENUE_YTD_THREE_QUARTER_METRIC_ID
            else:
                skipped.append(
                    f"REVENUE: skipped fact for period {start!r}..{end!r} (accn {fact.get('accn')!r}, "
                    f"concept {concept_pair[0]}:{concept_pair[1]}) -- classified as {period_kind}, not a "
                    "supported annual, quarter, or year-to-date duration; unclassifiable stub periods are "
                    "never ingested as REVENUE"
                )
                continue
            obs = _make_fact_observation(target_metric_id, concept_pair, fact, disambiguate_by_concept=True)
            if obs is not None:
                observations.append(obs)
                revenue_family_facts.append((concept_pair, period_kind, fact, obs))
    if not any_revenue_concept_populated:
        skipped.append(f"REVENUE: no concept in {REVENUE_CONCEPTS!r} was present/populated for CIK {cik}")

    _derive_revenue_ttm(
        cik=cik, company_id=company_id, revenue_family_facts=revenue_family_facts,
        metric_observations=metric_observations, observations=observations, skipped=skipped,
        concepts_used=concepts_used, methodology_version=methodology_version,
        ingested_at=ingested_at, recorded_at=recorded_at,
    )

    # --- DILUTED_SHARES_OUTSTANDING: every concept in the family is
    # ingested, exactly like REVENUE above (same rationale, same
    # docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md/this task's own
    # concept-family fix). Every remaining member of DILUTED_SHARES_CONCEPTS
    # is a duration (weighted-average) fact on the SAME diluted, per-period
    # basis (docs/DILUTED_SHARES_SEMANTICS_AUDIT.md removed the one INSTANT,
    # basic-share-count member that was never a genuine substitute) -- an
    # instant fact reaching here at all is malformed data for this family,
    # never a valid alternate representation, so it is skipped exactly like
    # any other malformed fact rather than silently accepted.
    any_shares_concept_populated = False
    for concept_pair in DILUTED_SHARES_CONCEPTS:
        facts = _facts_for(concept_pair)
        if facts:
            any_shares_concept_populated = True
        for fact in facts:
            start, end = fact.get("start"), fact.get("end")
            if start is None or end is None:
                skipped.append(
                    f"DILUTED_SHARES_OUTSTANDING: malformed or non-duration fact (missing start/end): {fact!r}"
                )
                continue
            period_kind = _classify_duration_kind(start, end)
            if period_kind == "ANNUAL":
                target_metric_id = "DILUTED_SHARES_OUTSTANDING"
            elif period_kind == "QUARTER":
                target_metric_id = DILUTED_SHARES_QUARTERLY_METRIC_ID
            else:
                skipped.append(
                    f"DILUTED_SHARES_OUTSTANDING: skipped fact for period {start!r}..{end!r} "
                    f"(accn {fact.get('accn')!r}, concept {concept_pair[0]}:{concept_pair[1]}) -- classified "
                    f"as {period_kind}, not a supported annual or quarter-only duration; YTD-cumulative and "
                    "unclassifiable stub periods are never ingested as DILUTED_SHARES_OUTSTANDING"
                )
                continue
            obs = _make_fact_observation(target_metric_id, concept_pair, fact, disambiguate_by_concept=True)
            if obs is not None:
                observations.append(obs)
    if not any_shares_concept_populated:
        skipped.append(f"DILUTED_SHARES_OUTSTANDING: no concept in {DILUTED_SHARES_CONCEPTS!r} was present/populated for CIK {cik}")

    # --- NET_DEBT: DERIVED, general-rule normalizer -------------------
    # Approved in docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md, expanded
    # per docs/NET_DEBT_GENERIC_MAPPING_SAFETY_REVIEW.md. Explicit
    # precedence per (accession, period-end) key -- never a generic "sum
    # every debt-looking fact we happen to recognize" rule:
    #   1. a true TOTAL_DEBT_CONCEPTS representation, trusted ALONE,
    #      whenever its OWN taxonomy semantics establish completeness
    #      across current AND noncurrent (verified directly against real
    #      SEC filing documentation for each member -- never inferred from
    #      one issuer happening to report nothing else);
    #   2. otherwise a trusted LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS
    #      representation, additively combined with whatever
    #      CURRENT_DEBT_CONCEPTS/ADDITIONAL_DEBT_CONCEPTS facts co-occur at
    #      the SAME key;
    #   3. otherwise the scope-ambiguous LONG_TERM_DEBT_GENERIC_CONCEPT,
    #      trusted only with EXACTLY ONE corroborating current/additional
    #      concept at the same key;
    #   4. otherwise INSUFFICIENT EVIDENCE. Component-level facts
    #      (CURRENT_DEBT_CONCEPTS/ADDITIONAL_DEBT_CONCEPTS) ALONE, with no
    #      defensible anchor/total present, never establish that all debt
    #      has been captured -- e.g. SecuredDebtCurrent/SecuredLongTermDebt
    #      are definitionally partial ("secured" implies unsecured debt
    #      could exist elsewhere) and can never themselves prove
    #      completeness. This is a deliberate design choice, not an
    #      oversight: a company whose only debt evidence is component-level
    #      correctly remains INSUFFICIENT_EVIDENCE rather than risk a
    #      silently understated NET_DEBT.
    # Within each of TOTAL_DEBT_CONCEPTS and LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS,
    # members are ALTERNATE representations of the SAME quantity, never
    # additive -- if more than one is present at the same key, agreeing
    # values corroborate (one used, never summed) and disagreeing values
    # are a genuine, surfaced conflict, never arbitrarily resolved by
    # concept name or order (`_resolve_debt_alternatives`, reused
    # identically for the two convertible-debt substitute families inside
    # ADDITIONAL_DEBT_CONCEPTS). Cash is SELECTED (never summed) in
    # CASH_CONCEPTS's own fixed priority order per key -- unrestricted-only
    # cash is always preferred over a restricted-cash-inclusive figure when
    # both are reported for the same date, since restricted cash is not
    # economically available to service debt (confirmed as a real,
    # material difference for at least one real company in that review).
    # No issuer-specific handling exists anywhere below; every branch is a
    # fixed, general rule applied identically regardless of which
    # company's data is passed in.
    def _facts_by_key(pair: tuple[str, str]) -> dict[tuple[str, str], dict]:
        by_key: dict[tuple[str, str], dict] = {}
        for fact in _facts_for(pair):
            accn, end, val = fact.get("accn"), fact.get("end"), fact.get("val")
            if accn is None or end is None or val is None:
                continue
            by_key[(accn, end)] = fact
        return by_key

    def _resolve_debt_alternatives(
        key: tuple[str, str], group: tuple[tuple[str, str], ...], facts_by_concept: Mapping[tuple[str, str], dict],
    ) -> tuple[Optional[tuple[tuple[str, str], dict]], Optional[str], list[tuple[tuple[str, str], dict]]]:
        """Resolves a group of economically-equivalent ALTERNATE concepts
        (never additive) at one (accn, end) key. Returns
        (representative_or_None, ambiguous_reason_or_None, matches).
        0 matches: (None, None, []) -- genuinely missing, not ambiguous.
        1 match: that fact, unambiguous. 2+ matches agreeing on value: one
        representative (never summed -- summing would double-count the
        identical underlying obligation). 2+ matches disagreeing:
        (None, reason, matches) -- a genuine conflict, never arbitrarily
        resolved by concept name or order; `matches` is still returned so
        the caller can preserve every disagreeing observation as visible
        evidence."""
        matches = [(pair, facts_by_concept[pair][key]) for pair in group if key in facts_by_concept[pair]]
        if not matches:
            return None, None, matches
        if len(matches) == 1:
            return matches[0], None, matches
        values = {f["val"] for _, f in matches}
        if len(values) == 1:
            return sorted(matches, key=lambda m: m[0])[0], None, matches
        concept_names = ", ".join(f"{p[0]}:{p[1]}" for p, _ in matches)
        return None, f"independent representations ({concept_names}) disagree for the same accounting period", matches

    long_term_anchor_by_concept = {pair: _facts_by_key(pair) for pair in LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS}
    long_term_generic_by_key = _facts_by_key(LONG_TERM_DEBT_GENERIC_CONCEPT)
    total_debt_by_concept = {pair: _facts_by_key(pair) for pair in TOTAL_DEBT_CONCEPTS}
    current_debt_by_concept = {pair: _facts_by_key(pair) for pair in CURRENT_DEBT_CONCEPTS}
    additional_debt_by_concept = {pair: _facts_by_key(pair) for pair in ADDITIONAL_DEBT_CONCEPTS}
    cash_by_concept = {pair: _facts_by_key(pair) for pair in CASH_CONCEPTS}

    all_debt_keys: set[tuple[str, str]] = set(long_term_generic_by_key)
    for by_key in (
        list(long_term_anchor_by_concept.values()) + list(total_debt_by_concept.values())
        + list(current_debt_by_concept.values()) + list(additional_debt_by_concept.values())
    ):
        all_debt_keys |= set(by_key)

    if not all_debt_keys:
        skipped.append(
            "NET_DEBT: no derivation attempted -- no concept in LONG_TERM_DEBT_CONCEPTS/"
            f"TOTAL_DEBT_CONCEPTS/CURRENT_DEBT_CONCEPTS/ADDITIONAL_DEBT_CONCEPTS was present/populated for CIK {cik}"
        )

    for key in sorted(all_debt_keys):
        accn, end = key

        cash_fact, cash_pair = None, None
        for pair in CASH_CONCEPTS:
            fact = cash_by_concept[pair].get(key)
            if fact is not None:
                cash_fact, cash_pair = fact, pair
                break
        if cash_fact is None:
            skipped.append(
                f"NET_DEBT: skipped period {end!r} (accn {accn!r}) -- no cash concept reported for this exact period"
            )
            continue

        current_facts = [
            (pair, current_debt_by_concept[pair][key]) for pair in CURRENT_DEBT_CONCEPTS if key in current_debt_by_concept[pair]
        ]

        ambiguous_reason: Optional[str] = None

        def _preserve_disagreement(matches: list[tuple[tuple[str, str], dict]]) -> None:
            # A genuine conflict must remain visible, auditable evidence --
            # never silently dropped merely because the overall NET_DEBT
            # derivation for this period is withheld.
            for concept_pair, fact in matches:
                obs = _make_fact_observation(_DEBT_COMPONENT_METRIC_IDS[concept_pair], concept_pair, fact)
                if obs is not None:
                    observations.append(obs)

        # ADDITIONAL_DEBT_CONCEPTS mixes genuinely-additive, distinct
        # component concepts (FinanceLeaseLiabilityNoncurrent/Current,
        # SecuredLongTermDebt) with SUBSTITUTE FAMILIES of synonymous
        # alternate tags for the identical quantity (the two convertible-
        # debt families) -- the latter must never be summed with each
        # other. Resolve each declared family to at most one representative
        # first; every remaining, non-family concept is additive exactly as
        # before.
        additional_facts: list[tuple[tuple[str, str], dict]] = []
        family_members: set[tuple[str, str]] = set()
        for family in ADDITIONAL_DEBT_SUBSTITUTE_FAMILIES:
            family_members.update(family)
            representative, reason, matches = _resolve_debt_alternatives(key, family, additional_debt_by_concept)
            if reason is not None:
                _preserve_disagreement(matches)
                ambiguous_reason = f"convertible-debt {reason}"
                break
            if representative is not None:
                additional_facts.append(representative)
        if ambiguous_reason is None:
            for pair in ADDITIONAL_DEBT_CONCEPTS:
                if pair in family_members:
                    continue
                fact = additional_debt_by_concept[pair].get(key)
                if fact is not None:
                    additional_facts.append((pair, fact))

        noncurrent_fact_entry: Optional[tuple[tuple[str, str], dict]] = None
        if ambiguous_reason is None:
            noncurrent_fact_entry, noncurrent_reason, noncurrent_matches = _resolve_debt_alternatives(
                key, LONG_TERM_DEBT_NONCURRENT_ANCHOR_CONCEPTS, long_term_anchor_by_concept,
            )
            if noncurrent_reason is not None:
                _preserve_disagreement(noncurrent_matches)
                ambiguous_reason = f"noncurrent-debt-anchor {noncurrent_reason}"

        total_fact_entry: Optional[tuple[tuple[str, str], dict]] = None
        if ambiguous_reason is None:
            total_fact_entry, total_reason, total_matches = _resolve_debt_alternatives(
                key, TOTAL_DEBT_CONCEPTS, total_debt_by_concept,
            )
            if total_reason is not None:
                _preserve_disagreement(total_matches)
                ambiguous_reason = f"total-debt-representation {total_reason}"

        generic_fact = long_term_generic_by_key.get(key)

        component_facts: list[tuple[tuple[str, str], dict]] = []
        total_debt_value: Optional[float] = None

        if ambiguous_reason is None:
            if total_fact_entry is not None:
                total_concept, total_fact = total_fact_entry
                total_debt_value = total_fact["val"]
                component_facts = [(total_concept, total_fact)]
            elif noncurrent_fact_entry is not None:
                noncurrent_concept, noncurrent_fact = noncurrent_fact_entry
                total_debt_value = (
                    noncurrent_fact["val"] + sum(f["val"] for _, f in current_facts) + sum(f["val"] for _, f in additional_facts)
                )
                component_facts = [(noncurrent_concept, noncurrent_fact)] + current_facts + additional_facts
            elif generic_fact is not None:
                corroborators = current_facts + additional_facts
                if len(corroborators) == 0:
                    ambiguous_reason = (
                        "generic LongTermDebt present alone with no corroborating current/additional debt "
                        "concept at the same period -- its scope (does it already include current maturities?) "
                        "cannot be determined from concept presence alone"
                    )
                elif len(corroborators) == 1:
                    corroborator_pair, corroborator_fact = corroborators[0]
                    total_debt_value = generic_fact["val"] + corroborator_fact["val"]
                    component_facts = [(LONG_TERM_DEBT_GENERIC_CONCEPT, generic_fact), (corroborator_pair, corroborator_fact)]
                else:
                    ambiguous_reason = (
                        f"generic LongTermDebt present with {len(corroborators)} simultaneous current/additional "
                        "debt concepts -- cannot confirm they are additive rather than overlapping without "
                        "reading the filing's own footnote debt schedule"
                    )
            else:
                # No defensible total/anchor/generic representation exists
                # at this key -- component-only evidence (e.g. bare
                # CURRENT_DEBT_CONCEPTS/ADDITIONAL_DEBT_CONCEPTS facts with
                # no anchor) is deliberately NEVER treated as a complete
                # picture of total debt; missing debt is never assumed to
                # be zero, and seeing SOME components never proves no
                # unrecognized component also exists.
                continue

        if ambiguous_reason is not None:
            skipped.append(f"NET_DEBT: skipped period {end!r} (accn {accn!r}) -- {ambiguous_reason}")
            continue

        net_debt_id = f"XBRL-{cik}-NET_DEBT-{accn}-{end}"
        if metric_observations.get(net_debt_id) is not None:
            continue  # idempotent replay

        component_observations: list[MetricObservation] = []
        all_components_stored = True
        for concept_pair, fact in component_facts:
            obs = _make_fact_observation(_DEBT_COMPONENT_METRIC_IDS[concept_pair], concept_pair, fact)
            if obs is None:
                # Malformed, or (far more commonly) no real filing_accepted_at
                # timestamp was supplied for this accession -- already
                # recorded in `skipped` by _make_fact_observation itself.
                # NET_DEBT cannot be trusted without every real component
                # actually stored with real provenance.
                all_components_stored = False
                break
            component_observations.append(obs)
            observations.append(obs)
        if not all_components_stored:
            continue

        cash_obs = _make_fact_observation("CASH_AND_EQUIVALENTS", cash_pair, cash_fact)
        if cash_obs is None:
            continue
        component_observations.append(cash_obs)
        observations.append(cash_obs)

        net_debt_value = total_debt_value - cash_obs.reported_value
        formula = (
            "net_debt = (" + " + ".join(_DEBT_COMPONENT_METRIC_IDS[p] for p, _ in component_facts) + ") - CASH_AND_EQUIVALENTS"
        )
        # DERIVED, not FACT: per docs/ENGINE_SPEC.md §3.2, a deterministic,
        # reproducible "Calculation" over Fact inputs (this module's own
        # docstring example: "Funded backlog increased 46.3% YoY") is its
        # own legitimate category, distinct from a directly reported Fact
        # -- net_debt here is exactly that, never itself one reported
        # figure. Mislabeling it FACT merely to satisfy a consumer would
        # violate CLAUDE.md's "Separate: raw facts / derived metrics" and
        # ENGINE_SPEC.md's "these categories must never silently collapse
        # into one another." `ReverseDCFEngine` (round-4 review) explicitly
        # widens its net_debt resolution to accept DERIVED for exactly
        # this reason, rather than this producer relabeling its output.
        net_debt_obs = MetricObservation(
            observation_id=net_debt_id,
            metric_id="NET_DEBT",
            company_id=company_id,
            category=MetricValueCategory.DERIVED,
            reported_value=net_debt_value,
            effective_at=_period_effective_at(end),
            publicly_available_at=component_observations[0].publicly_available_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
            derivation=DerivationInfo(
                input_observation_ids=tuple(o.observation_id for o in component_observations),
                methodology_version=methodology_version,
                formula=formula,
            ),
        )
        metric_observations.add(net_debt_obs)
        observations.append(net_debt_obs)
        concepts_used["NET_DEBT"] = formula

    return MetricIngestionResult(observations=tuple(observations), skipped=tuple(skipped), concepts_used=concepts_used)


# --------------------------------------------------------------------
# Recent market quote -> PriceObservation
# --------------------------------------------------------------------


def fetch_recent_quote(ticker: str, *, range_: str = "5d") -> dict:
    """Thin, real network fetch of a recent daily-bar quote series from
    Yahoo Finance's public chart endpoint. No transformation happens
    here; `price_observation_from_recent_quote()` decides which single
    bar, if any, can be honestly labeled UNADJUSTED."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range={range_}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def price_observation_from_recent_quote(
    quote_response: dict,
    *,
    security_id: str,
    documents: SourceDocumentRepository,
    prices: PriceObservationRepository,
    fetched_at: dt.datetime,
    source_locator: str,
) -> Optional[PriceObservation]:
    """Produces at most ONE real `PriceObservation`, for the single most
    recent daily bar in an already-fetched quote series, tagged
    `PriceAdjustmentBasis.UNADJUSTED`.

    Why only the most recent bar, and why this one bar genuinely IS
    unadjusted even though the same provider's OLDER bars are not:
    a stock-split adjustment factor is, by construction, the cumulative
    product of every split ratio that occurred AFTER a given historical
    date and BEFORE the moment the series is fetched. For the single
    MOST RECENT bar in a series fetched right now, there is no "after
    this date and before now" window at all -- it IS now, so no future
    split can have been retroactively applied to it, regardless of the
    company's split history. This was verified empirically while
    building this module: Yahoo Finance's own `close` field for AAPL's
    real trading days immediately before its actual August 31, 2020
    4-for-1 split shows ~$109 (the POST-split-adjusted level), not the
    ~$435-440 the stock actually traded at on those dates -- proving
    that field is `SPLIT_ADJUSTED_ONLY` for historical bars, never
    `UNADJUSTED`, and this module never mislabels it as such. Only the
    newest bar in a freshly-fetched series is exempt from this problem,
    by the above construction argument, not by assumption about any
    specific company's split history.

    Returns `None` (produces nothing) if the response contains no usable
    bar at all -- never a fabricated price.
    """
    result = quote_response.get("chart", {}).get("result")
    if not result:
        return None
    series = result[0]
    timestamps = series.get("timestamp") or []
    quote = series.get("indicators", {}).get("quote", [{}])[0]
    closes = quote.get("close") or []
    if not timestamps or not closes:
        return None

    # The last entry with a real, non-null close is the most recent
    # genuinely-traded bar (a market holiday/half-day can leave a
    # trailing null in an otherwise-valid series).
    index = None
    for i in range(len(timestamps) - 1, -1, -1):
        if i < len(closes) and closes[i] is not None:
            index = i
            break
    if index is None:
        return None

    trading_dt = dt.datetime.fromtimestamp(timestamps[index], tz=dt.timezone.utc)
    trading_date = trading_dt.date()
    close_price = float(closes[index])

    doc_id = f"MARKET-QUOTE-{security_id}-{trading_date.isoformat()}"
    if documents.get_version(doc_id) is None:
        raw = RawDocumentContent(f"Market quote feed record for {security_id} on {trading_date.isoformat()}")
        documents.add(
            SourceDocument(
                document_version_id=doc_id,
                source_id=doc_id,
                source_type="PROVIDER_FEED",
                document_location=source_locator,
                raw_content=raw,
                content_hash=raw.content_hash(),
                publicly_available_at=fetched_at,
                ingested_at=fetched_at,
                recorded_at=fetched_at,
            )
        )

    observation_id = f"MARKET-PRICE-{security_id}-{trading_date.isoformat()}"
    if prices.get(observation_id) is not None:
        return None  # idempotent replay: already produced, safe no-op

    observation = PriceObservation(
        observation_id=observation_id,
        security_id=security_id,
        trading_date=trading_date,
        close_price=close_price,
        adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
        publicly_available_at=fetched_at,
        ingested_at=fetched_at,
        recorded_at=fetched_at,
        source_id=doc_id,
    )
    prices.add(observation)
    return observation
