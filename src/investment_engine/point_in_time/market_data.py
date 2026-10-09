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
    "REVENUE_QUARTERLY_METRIC_ID",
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
)
CASH_CONCEPTS: tuple[tuple[str, str], ...] = (
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations"),
)

_NET_DEBT_FORMULA = "net_debt = long_term_debt_noncurrent + debt_current - cash_and_equivalents"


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


def _classify_duration_kind(start_str: str, end_str: str) -> str:
    """Returns one of "ANNUAL", "QUARTER", "YTD_HALF",
    "YTD_THREE_QUARTER", "OTHER" -- purely a function of the fact's own
    real `start`/`end` strings, per the exact day-count windows approved
    in docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md §4, applied identically
    to REVENUE and DILUTED_SHARES_OUTSTANDING (S0b-1). "OTHER" covers
    every span this module does not have an approved, disclosed rule for
    (YTD cumulative periods and genuine stub periods alike) -- callers
    must treat "OTHER" as "do not ingest this fact", never as a fourth
    bucket to guess a meaning for."""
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
    (S0b-1). A YTD-cumulative or unclassifiable span is skipped. Per
    docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md, this prevents a
    quarter-only and a YTD-cumulative fact sharing one period `end` date
    from colliding into a false VALUE_CONFLICT downstream -- for shares,
    the cause of 9 of Live Expectations Experiment #001's 10 conflicts. A
    diluted-share fact without a `start` (an instant) is malformed for this
    family and skipped, never accepted as a substitute.
    NET_DEBT is produced as a DERIVED observation
    (per docs/ENGINE_SPEC.md §3.2's Fact/Calculation distinction -- this
    is a deterministic combination of three separately reported facts,
    never itself one reported figure, so it is never stored as FACT) only
    for periods where a real LONG_TERM_DEBT_NONCURRENT, DEBT_CURRENT, and
    CASH_AND_EQUIVALENTS fact all exist for the identical accession number
    and identical instant date -- if any one component is missing for a
    given period, NET_DEBT is simply not produced for that period; a
    missing debt/cash tag is never assumed to mean zero.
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
        # `concept_in_id` (S0b-4): a metric sourced from a concept FAMILY must
        # name the concept in its id, or two concepts reporting the same
        # (accn, start, end) would collide and the second -- possibly a
        # DIFFERENT value -- would be skipped as an idempotent replay.
        concept_segment = f"-{concept_pair[1]}" if concept_in_id else ""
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
    # quarter-over-quarter comparisons), and everything else (YTD
    # cumulative periods, unclassifiable stub periods) is skipped rather
    # than guessed -- per docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md.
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
            else:
                skipped.append(
                    f"REVENUE: skipped fact for period {start!r}..{end!r} (accn {fact.get('accn')!r}, concept "
                    f"{concept_pair[0]}:{concept_pair[1]}) -- classified as {period_kind}, not a supported annual "
                    "or quarter-only duration; YTD-cumulative and unclassifiable stub periods are never ingested "
                    "as REVENUE"
                )
                continue
            obs = _make_fact_observation(target_metric_id, concept_pair, fact, concept_in_id=True)
            if obs is not None:
                observations.append(obs)
    if not any_revenue_concept_populated:
        skipped.append(f"REVENUE: no concept in {REVENUE_CONCEPTS!r} was present/populated for CIK {cik}")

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

    # --- NET_DEBT: DERIVED, only when all three components co-occur ---
    debt_picked = _pick_concept(LONG_TERM_DEBT_CONCEPTS)
    current_debt_picked = _pick_concept(CURRENT_DEBT_CONCEPTS)
    cash_picked = _pick_concept(CASH_CONCEPTS)
    if debt_picked is None or current_debt_picked is None or cash_picked is None:
        missing = [
            name for name, picked in (
                ("LONG_TERM_DEBT_NONCURRENT", debt_picked),
                ("DEBT_CURRENT", current_debt_picked),
                ("CASH_AND_EQUIVALENTS", cash_picked),
            ) if picked is None
        ]
        skipped.append(f"NET_DEBT: no derivation attempted -- missing component concept(s) {missing}")
    else:
        debt_pair, _ = debt_picked
        current_debt_pair, _ = current_debt_picked
        cash_pair, _ = cash_picked

        debt_by_key: dict[tuple[str, str], MetricObservation] = {}
        for fact in _facts_for(debt_pair):
            obs = _make_fact_observation("LONG_TERM_DEBT_NONCURRENT", debt_pair, fact)
            if obs is not None and fact.get("accn"):
                debt_by_key[(fact["accn"], fact["end"])] = obs
                observations.append(obs)

        current_debt_by_key: dict[tuple[str, str], MetricObservation] = {}
        for fact in _facts_for(current_debt_pair):
            obs = _make_fact_observation("DEBT_CURRENT", current_debt_pair, fact)
            if obs is not None and fact.get("accn"):
                current_debt_by_key[(fact["accn"], fact["end"])] = obs
                observations.append(obs)

        cash_by_key: dict[tuple[str, str], MetricObservation] = {}
        for fact in _facts_for(cash_pair):
            obs = _make_fact_observation("CASH_AND_EQUIVALENTS", cash_pair, fact)
            if obs is not None and fact.get("accn"):
                cash_by_key[(fact["accn"], fact["end"])] = obs
                observations.append(obs)

        common_keys = set(debt_by_key) & set(current_debt_by_key) & set(cash_by_key)
        if not common_keys:
            skipped.append(
                "NET_DEBT: components were individually available but no single (accession, period-end) "
                "reported all three for the same balance sheet date"
            )
        for key in sorted(common_keys):
            accn, end = key
            debt_obs, current_debt_obs, cash_obs = debt_by_key[key], current_debt_by_key[key], cash_by_key[key]
            seq += 1
            net_debt_id = f"XBRL-{cik}-NET_DEBT-{accn}-{end}"
            if metric_observations.get(net_debt_id) is not None:
                continue  # idempotent replay
            net_debt_value = debt_obs.reported_value + current_debt_obs.reported_value - cash_obs.reported_value
            # DERIVED, not FACT: per docs/ENGINE_SPEC.md §3.2, a
            # deterministic, reproducible "Calculation" over Fact inputs
            # (this module's own docstring example: "Funded backlog
            # increased 46.3% YoY") is its own legitimate category,
            # distinct from a directly reported Fact -- net_debt here is
            # exactly that: a small, disclosed, deterministic combination
            # of three separately reported line items, never itself one
            # reported figure. Mislabeling it FACT merely to satisfy a
            # consumer would violate CLAUDE.md's "Separate: raw facts /
            # derived metrics" and ENGINE_SPEC.md's "these categories must
            # never silently collapse into one another." `ReverseDCFEngine`
            # (reverse_dcf.py, round-4 review) now explicitly widens its
            # net_debt resolution to accept DERIVED for exactly this
            # reason, rather than this producer relabeling its output.
            net_debt_obs = MetricObservation(
                observation_id=net_debt_id,
                metric_id="NET_DEBT",
                company_id=company_id,
                category=MetricValueCategory.DERIVED,
                reported_value=net_debt_value,
                effective_at=_period_effective_at(end),
                publicly_available_at=debt_obs.publicly_available_at,
                ingested_at=ingested_at,
                recorded_at=recorded_at,
                derivation=DerivationInfo(
                    input_observation_ids=(
                        debt_obs.observation_id, current_debt_obs.observation_id, cash_obs.observation_id,
                    ),
                    methodology_version=methodology_version,
                    formula=_NET_DEBT_FORMULA,
                ),
            )
            metric_observations.add(net_debt_obs)
            observations.append(net_debt_obs)
            concepts_used["NET_DEBT"] = _NET_DEBT_FORMULA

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
