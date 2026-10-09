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
        REVENUE (FACT, from EVERY concept in the disclosed REVENUE_CONCEPTS
        family -- S0b-4: a filer's legacy tag can never hide its successor
        tag's current data, and two concepts agreeing or disagreeing for
        one period are compared downstream, never decided by list order),
        DILUTED_SHARES_OUTSTANDING (FACT, single real XBRL concept, from a
        fixed, disclosed list -- never a cross-concept "best guess";
        diluted shares come ONLY from
        the diluted weighted-average concept, never from a basic or
        cover-page count -- S0b-1). Both are classified by their own real
        (start, end) span (DILUTED_SHARES_OUTSTANDING mirrors REVENUE
        exactly: annual -> "DILUTED_SHARES_OUTSTANDING", quarter-only ->
        "DILUTED_SHARES_OUTSTANDING_QUARTERLY"). REVENUE is classified
        by its own real (start, end) span
        (docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md): an annual-duration
        fact (~364-366 days) is stored under metric_id "REVENUE"
        (ReverseDCFAssumptions's own existing default, unchanged); a
        quarter-only fact (~89-92 days) is stored under
        "REVENUE_QUARTERLY"; a fiscal year-to-date cumulative fact is
        stored under its own per-length id (`REVENUE_YTD_METRIC_IDS`,
        S0b-6), never under either; an unclassifiable span is skipped,
        never guessed -- this is what closes the real, observed bug where
        a quarter-only and a YTD-cumulative REVENUE fact sharing one
        filing's period `end` date collapsed into a false VALUE_CONFLICT
        in both ReverseDCFEngine and ChangeDiscoveryEngine. REVENUE_TTM
        (DERIVED, S0b-6 / U6) = annual - prior comparable YTD + current
        YTD, built only from facts public by the current filing's
        acceptance, all agreeing, with an exactly closed period chain.
        NET_DEBT (DERIVED -- per
        docs/ENGINE_SPEC.md §3.2 a deterministic "Calculation" over Fact
        inputs is its own legitimate category, never itself relabeled
        FACT merely to satisfy a consumer -- from a COMPLETE,
        cross-checked representation of total debt minus unrestricted
        cash, all real facts for the SAME filing and SAME balance-sheet
        date (S0b-5; see `_DEBT_REPRESENTATIONS`) -- never produced if a
        member is missing or the representations disagree; a missing tag
        is never assumed to mean zero. `ReverseDCFEngine` (round-4 review)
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
from typing import Any, Mapping, Optional, Sequence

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
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = [
    "SEC_USER_AGENT",
    "REVENUE_CONCEPTS",
    "DILUTED_SHARES_CONCEPTS",
    "LONG_TERM_DEBT_CONCEPTS",
    "CURRENT_DEBT_CONCEPTS",
    "CASH_CONCEPTS",
    "TOTAL_DEBT_CONCEPTS",
    "DEBT_COMPONENT_METRIC_IDS",
    "REVENUE_QUARTERLY_METRIC_ID",
    "REVENUE_YTD_METRIC_IDS",
    "REVENUE_TTM_METRIC_ID",
    "DILUTED_SHARES_QUARTERLY_METRIC_ID",
    "MetricIngestionResult",
    "fetch_xbrl_concept",
    "fetch_filing_accepted_at",
    "metric_observations_from_xbrl_facts",
    "fetch_recent_quote",
    "price_observation_from_recent_quote",
    "fetch_historical_daily_bars",
    "trading_sessions_from_historical_bars",
    "price_observations_from_historical_bars",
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
# Deliberately a single-member family (S0b-1, owner decision D13 of
# docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md). The
# `dei:EntityCommonStockSharesOutstanding` cover-page fact that used to be
# listed here is a BASIC share count at an INSTANT (the cover-page date,
# often weeks after the fiscal period end) -- not a diluted, per-period
# weighted average. Accepting it whenever the diluted tag was absent
# silently changed the divisor of every per-share valuation built on this
# metric. It is no substitute: a filer that does not report
# `WeightedAverageNumberOfDilutedSharesOutstanding` now yields no
# DILUTED_SHARES_OUTSTANDING observation at all (INSUFFICIENT_EVIDENCE
# downstream), never a fabricated or substituted one.
DILUTED_SHARES_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"),
)
LONG_TERM_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "LongTermDebtNoncurrent"),
    ("us-gaap", "LongTermDebt"),
)
CURRENT_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "DebtCurrent"),
    ("us-gaap", "ShortTermBorrowings"),
    ("us-gaap", "LongTermDebtCurrent"),
)
# S0b-5: a single reported total of long- AND short-term debt.
TOTAL_DEBT_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "DebtLongtermAndShorttermCombinedAmount"),
)
CASH_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations"),
)

# S0b-5: every debt/cash concept is stored under its OWN metric id. Before
# S0b-5 a first-match pick stored `LongTermDebt` facts under
# LONG_TERM_DEBT_NONCURRENT, `ShortTermBorrowings` under DEBT_CURRENT and
# the discontinued-operations cash variant under CASH_AND_EQUIVALENTS --
# different quantities under one name.
DEBT_COMPONENT_METRIC_IDS: Mapping[tuple[str, str], str] = {
    ("us-gaap", "LongTermDebtNoncurrent"): "LONG_TERM_DEBT_NONCURRENT",
    ("us-gaap", "LongTermDebt"): "LONG_TERM_DEBT",
    ("us-gaap", "DebtCurrent"): "DEBT_CURRENT",
    ("us-gaap", "ShortTermBorrowings"): "SHORT_TERM_BORROWINGS",
    ("us-gaap", "LongTermDebtCurrent"): "LONG_TERM_DEBT_CURRENT",
    ("us-gaap", "DebtLongtermAndShorttermCombinedAmount"): "DEBT_TOTAL_LONGTERM_AND_SHORTTERM",
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): "CASH_AND_EQUIVALENTS",
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations"):
        "CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS",
}

# S0b-5: the only COMPLETE representations of total debt this producer
# accepts. Each needs every member reported for the same accession and
# balance-sheet date; none assumes a missing member is zero; none adds
# concepts that may contain one another. Tags overlap by their us-gaap
# definitions: DebtCurrent covers short-term borrowings AND current
# maturities of long-term debt; LongTermDebt usually covers current AND
# noncurrent maturities. So each representation below names a disjoint,
# complete set. "Complete" is relative to those us-gaap definitions only:
# debt a filer reports under OTHER tags (convertible notes, finance leases,
# commercial paper or credit lines as separate lines, filer extensions) is
# invisible here, because the companyconcept API carries no calculation
# relationships. Those concepts await an owner decision; they are never
# added by assumption.
_DEBT_REPRESENTATIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("R1_COMBINED_TOTAL", ("DEBT_TOTAL_LONGTERM_AND_SHORTTERM",)),
    ("R2_NONCURRENT_PLUS_DEBT_CURRENT", ("LONG_TERM_DEBT_NONCURRENT", "DEBT_CURRENT")),
    ("R3_NONCURRENT_PLUS_CURRENT_MATURITIES_PLUS_SHORT_TERM",
     ("LONG_TERM_DEBT_NONCURRENT", "LONG_TERM_DEBT_CURRENT", "SHORT_TERM_BORROWINGS")),
)
# Cash: a priority, never a sum. Restricted-cash-inclusive concepts are
# deliberately NOT used (restricted cash cannot service debt).
_CASH_PRIORITY: tuple[str, ...] = ("CASH_AND_EQUIVALENTS", "CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS")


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
# is skipped, never forced into the nearest bucket.
_QUARTER_DAYS = range(89, 93)  # 89-92 days inclusive
_YTD_HALF_DAYS = range(180, 184)  # 180-183 days inclusive
_YTD_THREE_QUARTER_DAYS = range(271, 276)  # 271-275 days inclusive
_ANNUAL_DAYS = range(364, 367)  # 364-366 days inclusive

REVENUE_QUARTERLY_METRIC_ID = "REVENUE_QUARTERLY"
DILUTED_SHARES_QUARTERLY_METRIC_ID = "DILUTED_SHARES_OUTSTANDING_QUARTERLY"
# S0b-6 (U6): fiscal year-to-date revenue, one metric id per YTD length, so
# a half-year and a three-quarter cumulative figure never share a metric. These
# exist only as TTM inputs. They are never REVENUE, and never compared with
# quarter-only figures.
REVENUE_YTD_METRIC_IDS: Mapping[str, str] = {
    "YTD_HALF": "REVENUE_YTD_HALF",
    "YTD_THREE_QUARTER": "REVENUE_YTD_THREE_QUARTER",
}
REVENUE_TTM_METRIC_ID = "REVENUE_TTM"


def _classify_duration_kind(start_str: str, end_str: str) -> str:
    """Returns one of "ANNUAL", "QUARTER", "YTD_HALF",
    "YTD_THREE_QUARTER", "OTHER" -- purely a function of the fact's own
    real `start`/`end` strings, per the exact day-count windows approved
    in docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md §4, applied identically
    to REVENUE and DILUTED_SHARES_OUTSTANDING (S0b-1). "OTHER" covers
    every span outside the four windows (genuine stub periods, and
    52/53-week years that fall outside them) -- callers must treat
    "OTHER" as "do not ingest this fact", never as a bucket to guess a
    meaning for. The two YTD kinds are ingested only as REVENUE TTM
    inputs (S0b-6); diluted shares never use them."""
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

    REVENUE is ingested from EVERY concept in `REVENUE_CONCEPTS` present
    in `concept_responses` (S0b-4), each fact as its own FACT observation
    whose `observation_id` names its XBRL concept, so two concepts reporting
    the identical (accession, period) never collide into one id and get
    silently dropped as an "idempotent replay". The family's members are
    alternate tags for the SAME quantity (typically a pre-/post-ASC-606
    tag change); they are never summed. Whether two concepts agree or
    disagree for one period is decided downstream by the existing
    independent-claims machinery (agreement corroborates; disagreement
    becomes CONFLICTING_EVIDENCE), never by list order, concept name or
    recency. A filer that reports BOTH a total (`Revenues`) and a differing
    contract-revenue subset for the same period therefore surfaces as a
    conflict rather than a guessed choice -- a disclosed, conservative
    consequence. DILUTED_SHARES_OUTSTANDING is resolved from the first
    (and only) concept in its own list that appears in `concept_responses`
    with a usable unit array. Both are produced as FACT observations. Both are routed by their own real
    (start, end) span (see `_classify_duration_kind`): REVENUE into
    "REVENUE" (annual-duration only) or "REVENUE_QUARTERLY" (quarter-only
    duration); DILUTED_SHARES_OUTSTANDING identically into
    "DILUTED_SHARES_OUTSTANDING" or "DILUTED_SHARES_OUTSTANDING_QUARTERLY"
    (S0b-1). A YTD-cumulative diluted-share span is skipped; a
    YTD-cumulative REVENUE span is stored only under its own
    `REVENUE_YTD_METRIC_IDS` id, as a TTM input (S0b-6); an
    unclassifiable span is skipped. Per
    docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md, this prevents a
    quarter-only and a YTD-cumulative fact sharing one period `end` date
    from colliding into a false VALUE_CONFLICT downstream -- for shares,
    the cause of 9 of Live Expectations Experiment #001's 10 conflicts. A
    diluted-share fact without a `start` (an instant) is malformed for this
    family and skipped, never accepted as a substitute.
    NET_DEBT is produced as a DERIVED observation (per docs/ENGINE_SPEC.md
    §3.2's Fact/Calculation distinction -- a deterministic combination of
    separately reported facts, never itself one reported figure, so never
    stored as FACT). S0b-5 (owner decision D13 item 5) replaced the old
    first-match triad, which accepted `LongTermDebtNoncurrent +
    ShortTermBorrowings` (current maturities silently omitted) and
    `LongTermDebt + DebtCurrent` (current maturities counted twice
    whenever `LongTermDebt` includes them). For one accession and
    balance-sheet date, NET_DEBT is produced only from a COMPLETE
    representation of total debt (`_DEBT_REPRESENTATIONS`: a combined
    total; noncurrent + DebtCurrent; or noncurrent + current maturities +
    short-term borrowings) minus cash (`_CASH_PRIORITY`: unrestricted
    first, never summed, restricted-inclusive never used).

    Every complete representation available for that accession and date
    must AGREE EXACTLY, and so must a reported `LongTermDebt` against
    noncurrent + current maturities when all three are present. Any
    disagreement is a recorded conflict and produces no NET_DEBT (no
    tolerance is invented). So is an inconsistent duplicate (the same
    concept, accession and date reported with two values): it blocks that
    date even when another representation is complete. A missing member, or
    missing cash, means no NET_DEBT: a missing debt or cash tag is never
    assumed to mean zero. Every concept is stored as its own FACT under its
    own metric id (`DEBT_COMPONENT_METRIC_IDS`), whichever representation
    is used, and a component recorded by an earlier run counts exactly like
    one ingested now.
    """
    observations: list[MetricObservation] = []
    skipped: list[str] = []
    concepts_used: dict[str, str] = {}
    inconsistent_ids: set[str] = set()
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

    def _pick_concept(priority: Sequence[tuple[str, str]]) -> Optional[tuple[tuple[str, str], dict]]:
        for pair in priority:
            response = concept_responses.get(pair)
            if response is None:
                continue
            units = response.get("units", {})
            for unit_facts in units.values():
                if unit_facts:
                    return pair, response
        return None

    def _facts_for(pair: tuple[str, str]) -> list[dict]:
        response = concept_responses.get(pair)
        if response is None:
            return []
        facts: list[dict] = []
        for unit_facts in response.get("units", {}).values():
            facts.extend(unit_facts)
        return facts

    def _fact_observation_id(
        metric_id: str, concept_pair: tuple[str, str], fact: Mapping[str, Any], *, concept_in_id: bool = False,
    ) -> str:
        # `concept_in_id` (S0b-4): a metric sourced from a concept FAMILY must
        # name the concept in its id, or two concepts reporting the same
        # (accn, start, end) would collide and the second -- possibly a
        # DIFFERENT value -- would be skipped as an idempotent replay.
        concept_segment = f"-{concept_pair[1]}" if concept_in_id else ""
        return f"XBRL-{cik}-{metric_id}{concept_segment}-{fact['accn']}-{fact.get('start') or 'INSTANT'}-{fact['end']}"

    def _make_fact_observation(
        metric_id: str, concept_pair: tuple[str, str], fact: Mapping[str, Any], *, concept_in_id: bool = False,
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
        obs_id = _fact_observation_id(metric_id, concept_pair, fact, concept_in_id=concept_in_id)
        existing = metric_observations.get(obs_id)
        if existing is not None:
            if existing.reported_value != float(val):
                # S0b-5: the same concept, accession and period with a DIFFERENT
                # value is an inconsistent duplicate, not a replay. It is recorded,
                # never silently dropped, and the id is marked unusable for
                # derivations.
                inconsistent_ids.add(obs_id)
                skipped.append(
                    f"{metric_id}: inconsistent duplicate fact for accession {accn!r}, period {end!r} -- "
                    f"{existing.reported_value!r} already recorded vs {float(val)!r}; marked unusable for derivations"
                )
            return None  # idempotent replay (or recorded inconsistency): never a second write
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
        used = f"{concept_pair[0]}:{concept_pair[1]}"
        previous = concepts_used.get(metric_id)
        if previous is None:
            concepts_used[metric_id] = used
        elif used not in previous.split(" + "):
            concepts_used[metric_id] = f"{previous} + {used}"
        return observation

    # --- REVENUE: period-kind classified from the fact's own real
    # (start, end) -- ANNUAL routes to "REVENUE" (ReverseDCFAssumptions's
    # own existing default `revenue_metric_id`, unchanged), QUARTER routes
    # to "REVENUE_QUARTERLY" (for ChangeDiscoveryEngine-style like-for-like
    # quarter-over-quarter comparisons), and unclassifiable stub periods are
    # skipped rather than guessed -- per docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md.
    # S0b-6 (U6): fiscal year-to-date cumulative facts, previously skipped, are
    # now stored under their own per-length metric ids (REVENUE_YTD_METRIC_IDS),
    # never as REVENUE, solely as inputs to the TTM construction below.
    # S0b-4: every concept in the family, never only the first with any data
    # (the removed first-match pick let SMG's legacy `Revenues` tag, stale
    # since FY2015, permanently hide its current
    # `RevenueFromContractWithCustomerExcludingAssessedTax` data).
    any_revenue_concept_populated = False
    for concept_pair in REVENUE_CONCEPTS:
        facts = _facts_for(concept_pair)
        if facts:
            any_revenue_concept_populated = True
        for fact in facts:
            start, end = fact.get("start"), fact.get("end")
            if start is None or end is None:
                skipped.append(
                    f"REVENUE: malformed or non-duration fact (missing start/end; concept "
                    f"{concept_pair[0]}:{concept_pair[1]}): {fact!r}"
                )
                continue
            period_kind = _classify_duration_kind(start, end)
            if period_kind == "ANNUAL":
                target_metric_id = "REVENUE"
            elif period_kind == "QUARTER":
                target_metric_id = REVENUE_QUARTERLY_METRIC_ID
            elif period_kind in REVENUE_YTD_METRIC_IDS:
                target_metric_id = REVENUE_YTD_METRIC_IDS[period_kind]
            else:
                skipped.append(
                    f"REVENUE: skipped fact for period {start!r}..{end!r} (accn {fact.get('accn')!r}, concept "
                    f"{concept_pair[0]}:{concept_pair[1]}) -- classified as {period_kind}, not a supported annual, "
                    "quarter-only or fiscal year-to-date duration; unclassifiable stub periods are never ingested"
                )
                continue
            obs = _make_fact_observation(target_metric_id, concept_pair, fact, concept_in_id=True)
            if obs is not None:
                observations.append(obs)
    if not any_revenue_concept_populated:
        skipped.append(f"REVENUE: no concept in {REVENUE_CONCEPTS!r} was present/populated for CIK {cik}")

    # --- REVENUE_TTM: DERIVED, FY - prior comparable YTD + current YTD (S0b-6, U6) ---
    # Built per concept (inputs never mix concepts) for each filing's own
    # current fiscal year-to-date period: a fiscal first quarter, a half-year
    # or a three-quarter cumulative figure. Comparative columns are not a
    # filing's current period. Only facts public by that filing's acceptance
    # are used (no look-ahead). Every visible figure for an input period must
    # agree: no latest-filed-wins, so a disagreement means no TTM. The period
    # chain must close exactly: the current period starts the day after the
    # fiscal year ends, and the prior comparable period (same length) starts
    # the day the fiscal year starts. Share counts are never TTM'd (U6).
    def _metric_for(kind: str) -> str:
        if kind == "ANNUAL":
            return "REVENUE"
        return REVENUE_QUARTERLY_METRIC_ID if kind == "QUARTER" else REVENUE_YTD_METRIC_IDS[kind]

    for concept_pair in REVENUE_CONCEPTS:
        concept_label = f"{concept_pair[0]}:{concept_pair[1]}"
        dated: list[tuple[Mapping[str, Any], str, dt.datetime]] = []
        for fact in _facts_for(concept_pair):
            if any(fact.get(k) is None for k in ("start", "end", "accn", "val")):
                continue
            accepted = filing_accepted_at.get(fact["accn"])
            kind = _classify_duration_kind(fact["start"], fact["end"])
            if accepted is not None and kind != "OTHER":
                dated.append((fact, kind, accepted))
        latest_end_by_accn: dict[str, str] = {}
        for fact, _, _ in dated:
            latest_end_by_accn[fact["accn"]] = max(latest_end_by_accn.get(fact["accn"], fact["end"]), fact["end"])
        for current, kind, accepted in dated:
            if kind == "ANNUAL" or current["end"] != latest_end_by_accn[current["accn"]]:
                continue
            accn, period = current["accn"], f"{current['start']}..{current['end']}"
            where = f"REVENUE_TTM: no TTM for current period {period} (accn {accn!r}, concept {concept_label})"
            fy_end = (_parse_date(current["start"]) - dt.timedelta(days=1)).isoformat()
            visible = [(f, k, a) for f, k, a in dated if a <= accepted]
            fiscal_years = [(f, a) for f, k, a in visible if k == "ANNUAL" and f["end"] == fy_end]
            if not fiscal_years:
                if kind != "QUARTER":  # a quarter is a candidate only as a fiscal first quarter
                    skipped.append(f"{where} -- no annual figure ending {fy_end!r} was public by this filing's acceptance")
                continue
            fy_periods = {(f["start"], f["end"]) for f, _ in fiscal_years}
            if len(fy_periods) > 1:
                skipped.append(f"{where} -- more than one annual period ends {fy_end!r} {sorted(fy_periods)}; "
                               "period coherence cannot be demonstrated")
                continue
            ((fy_start, _),) = fy_periods
            priors = [(f, a) for f, k, a in visible if k == kind and f["start"] == fy_start]
            prior_periods = {(f["start"], f["end"]) for f, _ in priors}
            if not prior_periods:
                skipped.append(f"{where} -- no prior comparable period starting {fy_start!r} was public by this "
                               "filing's acceptance")
                continue
            if len(prior_periods) > 1:
                skipped.append(f"{where} -- more than one prior comparable period {sorted(prior_periods)}; "
                               "period coherence cannot be demonstrated")
                continue
            disagreeing = [
                (label, sorted({float(f["val"]) for f, _ in group}))
                for label, group in (("fiscal year", fiscal_years), ("prior comparable period", priors))
                if len({float(f["val"]) for f, _ in group}) > 1
            ]
            if disagreeing:
                skipped.append(f"{where} -- visible figures disagree {disagreeing}; correct supersession cannot be "
                               "established, so no figure is chosen")
                continue
            # The figures agree, so the choice below only sets lineage: the
            # earliest public annual figure, and the filing's own comparative
            # column for the prior period when it has one.
            fy_fact = min(fiscal_years, key=lambda fa: (fa[1], fa[0]["accn"]))[0]
            own_column = [f for f, _ in priors if f["accn"] == accn]
            prior_fact = own_column[0] if own_column else min(priors, key=lambda fa: (fa[1], fa[0]["accn"]))[0]
            inputs = [
                metric_observations.get(_fact_observation_id(_metric_for(k), concept_pair, f, concept_in_id=True))
                for f, k in ((fy_fact, "ANNUAL"), (prior_fact, kind), (current, kind))
            ]
            if any(o is None or o.observation_id in inconsistent_ids for o in inputs):
                skipped.append(f"{where} -- an input observation is missing or marked inconsistent")
                continue
            fy_obs, prior_obs, current_obs = inputs
            ttm_id = f"XBRL-{cik}-{REVENUE_TTM_METRIC_ID}-{concept_pair[1]}-{accn}-{current['end']}"
            if metric_observations.get(ttm_id) is not None:
                continue  # idempotent replay
            ttm_obs = MetricObservation(
                observation_id=ttm_id,
                metric_id=REVENUE_TTM_METRIC_ID,
                company_id=company_id,
                category=MetricValueCategory.DERIVED,
                reported_value=fy_obs.reported_value - prior_obs.reported_value + current_obs.reported_value,
                effective_at=_period_effective_at(current["end"]),
                publicly_available_at=max(o.publicly_available_at for o in inputs),
                ingested_at=ingested_at,
                recorded_at=recorded_at,
                derivation=DerivationInfo(
                    input_observation_ids=tuple(o.observation_id for o in inputs),
                    methodology_version=methodology_version,
                    formula=(
                        f"revenue_ttm = annual[{fy_start}..{fy_end}] - prior {kind.lower()}"
                        f"[{prior_fact['start']}..{prior_fact['end']}] + current {kind.lower()}[{period}] "
                        f"({concept_label}; inputs public by accession {accn!r}'s acceptance; every visible figure "
                        "for each input period agrees)"
                    ),
                ),
            )
            metric_observations.add(ttm_obs)
            observations.append(ttm_obs)
            previous = concepts_used.get(REVENUE_TTM_METRIC_ID)
            if previous is None:
                concepts_used[REVENUE_TTM_METRIC_ID] = concept_label
            elif concept_label not in previous.split(" + "):
                concepts_used[REVENUE_TTM_METRIC_ID] = f"{previous} + {concept_label}"

    # --- DILUTED_SHARES_OUTSTANDING: period-kind classified exactly like
    # REVENUE (S0b-1) -- ANNUAL routes to "DILUTED_SHARES_OUTSTANDING"
    # (ReverseDCFAssumptions's own default `diluted_shares_metric_id`),
    # QUARTER to "DILUTED_SHARES_OUTSTANDING_QUARTERLY", and YTD-cumulative,
    # unclassifiable, or instant (no `start`) facts are skipped with a
    # recorded reason, never guessed or substituted.
    shares_picked = _pick_concept(DILUTED_SHARES_CONCEPTS)
    if shares_picked is None:
        skipped.append(f"DILUTED_SHARES_OUTSTANDING: no concept in {DILUTED_SHARES_CONCEPTS!r} was present/populated for CIK {cik}")
    else:
        concept_pair, _response = shares_picked
        for fact in _facts_for(concept_pair):
            start, end = fact.get("start"), fact.get("end")
            if start is None or end is None:
                skipped.append(
                    f"DILUTED_SHARES_OUTSTANDING: malformed or non-duration fact (missing start/end) -- an instant "
                    f"share count is not a diluted weighted average and is never ingested as one: {fact!r}"
                )
                continue
            period_kind = _classify_duration_kind(start, end)
            if period_kind == "ANNUAL":
                target_metric_id = "DILUTED_SHARES_OUTSTANDING"
            elif period_kind == "QUARTER":
                target_metric_id = DILUTED_SHARES_QUARTERLY_METRIC_ID
            else:
                skipped.append(
                    f"DILUTED_SHARES_OUTSTANDING: skipped fact for period {start!r}..{end!r} (accn {fact.get('accn')!r}) -- "
                    f"classified as {period_kind}, not a supported annual or quarter-only duration; "
                    "YTD-cumulative and unclassifiable stub periods are never ingested as diluted shares"
                )
                continue
            obs = _make_fact_observation(target_metric_id, concept_pair, fact)
            if obs is not None:
                observations.append(obs)

    # --- NET_DEBT: DERIVED from a complete, cross-checked debt representation (S0b-5) ---
    # A component recorded by an earlier run (same id, same value) counts
    # too: the derivation depends on what is recorded, never on which run
    # happened to see each component first.
    by_key: dict[tuple[str, str], dict[str, MetricObservation]] = {}
    for concept_pair, component_metric_id in DEBT_COMPONENT_METRIC_IDS.items():
        for fact in _facts_for(concept_pair):
            if fact.get("start") is not None:
                skipped.append(f"{component_metric_id}: skipped duration fact; balance-sheet items are instants: {fact!r}")
                continue
            obs = _make_fact_observation(component_metric_id, concept_pair, fact)
            if obs is not None:
                observations.append(obs)
            elif all(fact.get(k) is not None for k in ("accn", "end", "val")):
                obs = metric_observations.get(_fact_observation_id(component_metric_id, concept_pair, fact))
            if obs is not None:
                by_key.setdefault((fact["accn"], fact["end"]), {})[component_metric_id] = obs
    if not by_key:
        skipped.append(f"NET_DEBT: no derivation attempted -- no usable debt or cash instant fact for CIK {cik}")
    cash_only: list[tuple[str, str]] = []
    derived_formulas: list[str] = []
    for key in sorted(by_key):
        accn, end = key
        reported = by_key[key]
        debt_reported = sorted(m for m in reported if m not in _CASH_PRIORITY)
        if not debt_reported:
            cash_only.append(key)
            continue
        inconsistent = sorted(m for m, o in reported.items() if o.observation_id in inconsistent_ids)
        if inconsistent:
            skipped.append(
                f"NET_DEBT: skipped period {end!r} (accn {accn!r}) -- inconsistent duplicate component(s) {inconsistent}; "
                "the filing's debt and cash relationships cannot be established, so no net debt is derived"
            )
            continue
        complete = [(name, members) for name, members in _DEBT_REPRESENTATIONS if all(m in reported for m in members)]
        if not complete:
            skipped.append(
                f"NET_DEBT: skipped period {end!r} (accn {accn!r}) -- no complete debt representation "
                f"(reported: {debt_reported}); a missing debt component is never assumed to be zero"
            )
            continue
        cash_metric = next((m for m in _CASH_PRIORITY if m in reported), None)
        if cash_metric is None:
            skipped.append(f"NET_DEBT: skipped period {end!r} (accn {accn!r}) -- no unrestricted cash concept reported")
            continue
        totals = {name: sum(reported[m].reported_value for m in members) for name, members in complete}
        checks = []
        if all(m in reported for m in ("LONG_TERM_DEBT", "LONG_TERM_DEBT_NONCURRENT", "LONG_TERM_DEBT_CURRENT")):
            checks.append((
                "LONG_TERM_DEBT == LONG_TERM_DEBT_NONCURRENT + LONG_TERM_DEBT_CURRENT",
                reported["LONG_TERM_DEBT"].reported_value
                == reported["LONG_TERM_DEBT_NONCURRENT"].reported_value + reported["LONG_TERM_DEBT_CURRENT"].reported_value,
            ))
        if len(set(totals.values())) > 1 or not all(ok for _, ok in checks):
            skipped.append(
                f"NET_DEBT: skipped period {end!r} (accn {accn!r}) -- conflicting debt representations "
                f"{totals} / cross-checks {checks}; the relationship cannot be established, so no net debt is derived"
            )
            continue
        chosen_name, chosen_members = complete[0]
        net_debt_id = f"XBRL-{cik}-NET_DEBT-{accn}-{end}"
        if metric_observations.get(net_debt_id) is not None:
            continue  # idempotent replay
        cash_obs = reported[cash_metric]
        debt_obs = [reported[m] for m in chosen_members]
        net_debt_value = sum(o.reported_value for o in debt_obs) - cash_obs.reported_value
        base_formula = f"net_debt = {' + '.join(m.lower() for m in chosen_members)} - {cash_metric.lower()} [{chosen_name}]"
        formula = (
            base_formula
            + (f"; agrees with {', '.join(n for n, _ in complete[1:])}" if len(complete) > 1 else "")
            + (f"; cross-check passed: {'; '.join(c for c, _ in checks)}" if checks else "")
        )
        # DERIVED, not FACT: per docs/ENGINE_SPEC.md §3.2, a deterministic,
        # reproducible "Calculation" over Fact inputs is its own category,
        # never relabeled FACT to satisfy a consumer.
        net_debt_obs = MetricObservation(
            observation_id=net_debt_id,
            metric_id="NET_DEBT",
            company_id=company_id,
            category=MetricValueCategory.DERIVED,
            reported_value=net_debt_value,
            effective_at=_period_effective_at(end),
            publicly_available_at=max(o.publicly_available_at for o in (*debt_obs, cash_obs)),
            ingested_at=ingested_at,
            recorded_at=recorded_at,
            derivation=DerivationInfo(
                input_observation_ids=tuple(o.observation_id for o in (*debt_obs, cash_obs)),
                methodology_version=methodology_version,
                formula=formula,
            ),
        )
        metric_observations.add(net_debt_obs)
        observations.append(net_debt_obs)
        if base_formula not in derived_formulas:
            derived_formulas.append(base_formula)
    if cash_only:
        skipped.append(
            f"NET_DEBT: {len(cash_only)} balance-sheet date(s) reported cash but no debt concept "
            f"{[f'{end} (accn {accn})' for accn, end in cash_only]}; a missing debt concept is never assumed to be zero"
        )
    if derived_formulas:
        concepts_used["NET_DEBT"] = " | ".join(derived_formulas)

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


# --------------------------------------------------------------------
# Historical daily bars -> PriceObservation (Benchmark B foundation)
# --------------------------------------------------------------------


def fetch_historical_daily_bars(ticker: str, *, period1: int, period2: int) -> dict:
    """Thin, real network fetch of a historical daily-bar series from the
    SAME Yahoo Finance public chart endpoint `fetch_recent_quote()` uses,
    over an explicit, caller-supplied `[period1, period2)` Unix-second
    window -- never a `range=` window relative to whenever this function
    happens to run, so a backfill over a fixed historical window is
    exactly reproducible regardless of when it is executed. No
    transformation happens here; `price_observations_from_historical_bars()`
    decides which bars are usable and on what adjustment basis."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={period1}&period2={period2}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def trading_sessions_from_historical_bars(quote_response: dict) -> tuple[dt.date, ...]:
    """Extracts the real set of genuinely-traded session dates from an
    already-fetched historical bar series (any bar with a non-null
    `close`), for building an `ExplicitTradingCalendar`.

    Callers should derive the calendar from a broad, highly liquid,
    rarely-halted instrument (e.g. a market-index ETF such as the
    security used as `market_benchmark_security_id`) rather than from the
    specific security being evaluated -- trading_calendar.py's own module
    docstring: session identity must never be inferred solely from
    whatever dates happen to have a price observation for ONE particular
    security, since a trading halt or data gap in that one series would
    then silently change what "the next session" or "5 sessions later"
    means for every candidate anchored to it."""
    result = quote_response.get("chart", {}).get("result")
    if not result:
        return ()
    series = result[0]
    timestamps = series.get("timestamp") or []
    quote = series.get("indicators", {}).get("quote", [{}])[0]
    closes = quote.get("close") or []
    sessions = {
        dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).date()
        for i, ts in enumerate(timestamps)
        if i < len(closes) and closes[i] is not None
    }
    return tuple(sorted(sessions))


def price_observations_from_historical_bars(
    quote_response: dict,
    *,
    security_id: str,
    documents: SourceDocumentRepository,
    prices: PriceObservationRepository,
    trading_calendar: TradingCalendar,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    source_locator: str,
    split_history_verified: bool,
) -> tuple[PriceObservation, ...]:
    """Produces one real `PriceObservation` per genuinely-traded daily bar
    in an already-fetched historical quote series, using the provider's
    own `close` field, tagged `PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY`.

    **Correction (independent review, found real): this function
    previously read `adjclose` and tagged `SPLIT_AND_DIVIDEND_ADJUSTED`.**
    That was wrong for a FACT record, for a reason distinct from whether
    the resulting RETURN RATIO is numerically correct (it usually is --
    see below): `adjclose`, fetched today, is retroactively rescaled for
    every dividend paid between the historical date and today, so the
    EXACT LEVEL fetched today was not itself knowable at the historical
    close `publicly_available_at` claimed -- a real instance of
    "turning an uncertain/future-dependent value into a stored fact"
    (CLAUDE.md). Unlike a pure split adjustment (a single multiplicative
    factor applied uniformly to the whole pre-split series, which cancels
    exactly in a same-series ratio with nothing else to distinguish it
    from the raw ratio), a dividend adjustment accrues DIFFERENTLY per
    historical bar depending on how many ex-dividend dates have occurred
    between THAT bar and "now" -- so the claim embedded in the level
    itself, not merely the derived ratio, is what was dishonest.

    `close` has the SAME category of look-ahead property with respect to
    SPLITS that `price_observation_from_recent_quote()`'s own docstring
    already established (retroactively rescaled for every split since the
    historical date) -- this function does not relabel that risk away;
    it tags `close`-derived observations `SPLIT_ADJUSTED_ONLY`
    unconditionally, the conservative, general-purpose truth about this
    field regardless of whether any split actually occurred for a given
    security/window (this module makes no per-security assumption about
    split history). `SPLIT_ADJUSTED_ONLY` is one of the two bases
    `repricing_engine.py`'s own `_SUITABLE_ADJUSTMENT_BASES` already
    accepts for return computation -- no new basis, no `RepricingEngine`
    change. A return window containing a real ex-dividend date will show
    the mechanical ex-dividend drop as part of the measured move (a known,
    disclosed limitation of this basis, not a fabrication); callers
    evaluating a specific candidate should check whether a dividend record
    date fell inside its own event-to-+5-session window.

    **Split-history safety (independent review, found real): a current
    `close` fetched today can be retroactively rescaled by a stock split
    that occurred AFTER the historical bar, same as `adjclose` was for
    dividends above -- `SPLIT_ADJUSTED_ONLY` correctly names what the
    FIELD is, but does not by itself establish that THIS bar's exact
    fetched value is safe to backdate to the historical close.** Per
    CLAUDE.md ("do not substitute fabricated values... never turn an
    uncertain inference into a stored fact"), this function refuses to
    assume no later split occurred. `split_history_verified` is a
    required, caller-supplied assertion (no default -- mirrors
    `RepricingEngine`'s own `overlapping_event_reference_ids`/
    `session_state_is_normal` pattern: never inferred by this module,
    always explicit): the caller affirmatively states they have
    independently verified (e.g. a real `events=splits` query against the
    provider) that this security underwent ZERO stock splits from before
    the earliest bar in this call through AT LEAST `ingested_at` -- i.e.
    through the actual acquisition cutoff, not merely within whatever
    narrower window a consumer happens to use later. When `True`, a FRESH
    bar (see revision handling below) gets
    `publicly_available_at=trading_calendar.session_close_at(trading_date)`
    -- the honest historical-availability claim. When `False` (or the
    caller cannot make this assertion), every bar -- fresh or revised --
    gets `publicly_available_at=ingested_at`: conservatively "only known
    now", never a retroactive historical claim this function cannot
    verify. This module does not build a split-history acquisition
    subsystem; it only refuses to fabricate the guarantee silently.

    `publicly_available_at` for a FRESH, split-history-verified bar is the
    real trading session's own close instant
    (`trading_calendar.session_close_at`), never `ingested_at`/the fetch
    time -- for a genuine historical backfill, the real-world
    public-availability moment of a trading day's close IS that trading
    day's close; using fetch time here unconditionally (correct for
    `price_observation_from_recent_quote()`'s own near-real-time use case,
    where fetch time and true availability nearly coincide) would make
    every `RESEARCH_AS_OF` query at a historical `as_of` see nothing at
    all. `point_in_time.temporal.validate_temporal_fields` explicitly
    anticipates and allows this exact shape ("a legitimate historical
    backfill has publicly_available_at far in the past and
    ingested_at/recorded_at far in the future").

    **Revision handling (independent review, found real): a provider's
    historical value for a given `(security_id, trading_date)` can
    genuinely change between two calls of this function (e.g. a
    corporate-action rescale applied after the first ingestion, or a
    provider data correction).** The previous version's idempotency check
    was keyed on a (security_id, trading_date)-only `observation_id`, so a
    later call with a CHANGED value for an already-recorded date would
    silently no-op (`prices.get(observation_id) is not None`) rather than
    represent the revision -- discarding real information, never a safe
    no-op. This function now keys each bar's identity on a STABLE
    `claim_id` (`f"HIST-MARKET-PRICE-{security_id}-{trading_date}"`) and
    compares the newly-fetched value against whatever this function's own
    lineage already has on record for that claim, via
    `prices.research_as_of(security_id, ingested_at)`:

      - identical value under the SAME claim_id -> true no-op, skipped;
      - DIFFERENT value under the SAME claim_id -> a genuine revision:
        recorded as a NEW `PriceObservation` sharing the same `claim_id`
        (never overwriting or discarding the earlier one -- immutable,
        append-only, exactly `PriceObservation`'s own documented
        "independently sourced... might disagree... both must remain
        visible" discipline), but with `publicly_available_at=ingested_at`
        (now, regardless of `split_history_verified`) -- the REVISED
        figure only became knowable at re-ingestion time, not retroactively
        at the original close. `resolve_current_per_key`'s own "latest
        qualifying timestamp wins" rule then makes the revision the
        correctly-visible value for any `as_of` at or after `ingested_at`,
        while the original value remains correctly visible for any
        earlier historical `as_of` -- no explicit `superseded_*` field
        needs to be set for this to work;
      - a DIFFERENT, unrelated `claim_id` already covering this date
        (never produced by this function) -> untouched and never
        consulted at all. **Correction (independent review, found real):
        a prior version looked up "the existing observation for this
        date" by `trading_date` ALONE across ALL of `research_as_of`'s
        results, which could silently select an unrelated provider's
        independent claim for the same date (`PriceObservationRepository`
        explicitly permits several) INSTEAD of this function's own
        lineage, corrupting both idempotency and revision detection.**
        The lookup now filters to observations whose OWN `claim_id`
        already equals this function's own deterministic scheme for
        their OWN `trading_date` BEFORE indexing by date -- an unrelated
        claim can therefore never occupy this function's own per-date
        slot, regardless of how many independent claims exist for that
        date or what order `research_as_of` happens to return them in.

    Returns the observations actually produced (fresh inserts and real
    revisions alike), in trading-date order; a true no-op bar contributes
    nothing to the returned tuple."""
    result = quote_response.get("chart", {}).get("result")
    if not result:
        return ()
    series = result[0]
    timestamps = series.get("timestamp") or []
    quote_series = series.get("indicators", {}).get("quote") or [{}]
    closes = quote_series[0].get("close") or []
    if not timestamps or not closes:
        return ()

    def _own_claim_id(trading_date: dt.date) -> str:
        return f"HIST-MARKET-PRICE-{security_id}-{trading_date.isoformat()}"

    # Filtered to THIS function's own lineage (own claim_id for its own
    # trading_date) before indexing by date -- an unrelated independent
    # claim for the same date can never occupy a slot here (see the
    # revision-handling docstring section above).
    existing_own_lineage_by_date: dict[dt.date, PriceObservation] = {
        obs.trading_date: obs
        for obs in prices.research_as_of(security_id, ingested_at)
        if obs.claim_id == _own_claim_id(obs.trading_date)
    }

    produced: list[PriceObservation] = []
    for i, ts in enumerate(timestamps):
        if i >= len(closes) or closes[i] is None:
            continue
        trading_date = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).date()
        close_price = float(closes[i])
        claim_id = _own_claim_id(trading_date)

        existing = existing_own_lineage_by_date.get(trading_date)
        is_revision = existing is not None
        if is_revision and existing.close_price == close_price:
            continue  # true no-op: identical value already recorded under this lineage

        publicly_available_at = (
            ingested_at if (is_revision or not split_history_verified)
            else trading_calendar.session_close_at(trading_date)
        )
        observation_id = f"{claim_id}-{ingested_at.isoformat()}"
        if prices.get(observation_id) is not None:
            continue  # this exact (security, date, ingestion run) already produced

        doc_id = f"HIST-MARKET-QUOTE-{security_id}-{trading_date.isoformat()}-{ingested_at.isoformat()}"
        if documents.get_version(doc_id) is None:
            revision_note = (
                f" (revision of an earlier recorded value {existing.close_price!r} under the same claim)"
                if is_revision else ""
            )
            raw = RawDocumentContent(
                f"Historical daily close bar for {security_id} on "
                f"{trading_date.isoformat()}: close={close_price!r}{revision_note} "
                f"(source series fetched from {source_locator})"
            )
            documents.add(
                SourceDocument(
                    document_version_id=doc_id,
                    source_id=doc_id,
                    source_type="PROVIDER_FEED",
                    document_location=source_locator,
                    raw_content=raw,
                    content_hash=raw.content_hash(),
                    publicly_available_at=publicly_available_at,
                    ingested_at=ingested_at,
                    recorded_at=recorded_at,
                )
            )

        observation = PriceObservation(
            observation_id=observation_id,
            security_id=security_id,
            trading_date=trading_date,
            close_price=close_price,
            adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
            publicly_available_at=publicly_available_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
            claim_id=claim_id,
            source_id=doc_id,
        )
        prices.add(observation)
        produced.append(observation)
    return tuple(produced)
