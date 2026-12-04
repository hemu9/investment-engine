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
        fact (363, 364, 365, 366 or 370 elapsed days under classification
        rule version 2, annual-period RFC stage 2) is stored under metric_id "REVENUE"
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

Annual-period RFC stage 1 (docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_
52_53_WEEK.md, owner approval 2026-10-10; D2-D7, merged in #26; stage 2,
D1, adds classification rule version 2: ANNUAL iff 363, 364, 365, 366 or 370
elapsed days, for revenue and diluted shares alike). For every covered duration fact
(`period_identity.COVERED_FACT_METRIC_IDS`):
  - the response is decoded with numeric-token hooks, and a value that is
    a string, `bool` or non-finite is refused, never coerced (D2a);
  - one canonical fact chunk is written, `frame` excluded (D2b), and the
    observation id names the variant (unit and value), so colliding
    variants are separate claims whatever their order or run (D2c);
  - a `ReportedPeriodIdentity` record is written last, after the same pure
    validators the repositories run, and nothing for the fact is written
    when any check fails (D3, D7). An observation that already references a
    chunk can gain its missing record only from an identical retrieval
    (verified attach); a legacy observation is never attached.
REVENUE_TTM is built under D6: the derived span must be 363-366 elapsed
days, and every visible governed candidate in each of the three input groups
must have a usable identity and agree on value, unit and period identity;
its id derives from the selected inputs. Instants (debt and cash) and
NET_DEBT are outside period-identity coverage.

Net-debt N2 (docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md,
owner approval 2026-10-13, §11). Each of the eight S0b-5 component
instants is written as one observation per distinct variant (taxonomy,
concept, unit, end, accession, canonical decimal), bound to a canonical
instant-fact chunk, under stage 1's value rule; its availability rests on
its own accession attribution. P0 compares the claims it uses exactly
(`point_in_time.net_debt_variants`). Valuation arithmetic stays float.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Sequence, Union

from investment_engine import __version__ as _PACKAGE_VERSION
from investment_engine.point_in_time.documents import (
    RawDocumentContent,
    SourceChunk,
    SourceChunkRepository,
    SourceDocument,
    SourceDocumentRepository,
)
from investment_engine.point_in_time.errors import TemporalIntegrityError
from investment_engine.point_in_time.metrics import (
    DerivationInfo,
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.net_debt_components import (
    CASH_PRIORITY,
    COMPONENT_CONCEPT_METRIC_IDS,
    COMPONENT_METRIC_IDS,
    DEBT_REPRESENTATIONS,
    LONG_TERM_DEBT_CROSS_CHECK_LABEL,
    R1_COMBINED_TOTAL,
    RepresentationOutcome,
    is_finite_number,
)
from investment_engine.point_in_time.net_debt_variants import (
    InstantVariantFailure,
    ReportedQuantity,
    VerifiedInstantVariant,
    assess_component_quantities,
    compare_component_claims,
    component_quantity,
    exact_decimal_text,
    instant_availability_is_uncertain,
    instant_chunk_locator,
    instant_fact_text,
    instant_variant_key,
    observation_quantity,
    verify_instant_variant,
    verify_instant_variant_chunk,
)
from investment_engine.point_in_time.period_identity import (
    ANNUAL_ELAPSED_DAYS_V2,
    SEC_XBRL_FILING_SOURCE_TYPE,
    DURATION_CLASSIFICATION_RULE_ID,
    DURATION_CLASSIFICATION_RULE_VERSION,
    QUARTER_ELAPSED_DAYS,
    TTM_CONSTRUCTION_RULE_ID,
    TTM_CONSTRUCTION_RULE_VERSION,
    TTM_DERIVED_ELAPSED_DAYS,
    YTD_HALF_ELAPSED_DAYS,
    YTD_THREE_QUARTER_ELAPSED_DAYS,
    FactValueRefusal,
    FactValueToken,
    JsonNonNumericConstant,
    JsonNumberToken,
    PeriodIdentityVariant,
    ReportedPeriodIdentity,
    ReportedPeriodIdentityRepository,
    ReportedPeriodKind,
    TtmInputGroupDiscovery,
    annual_length_class,
    canonical_fact_text,
    classify_elapsed_days,
    discover_prior_comparable_periods,
    discover_ttm_input_group,
    fact_chunk_id,
    fact_observation_id,
    fact_value_token,
    fact_variant_key,
    group_disagreement_fields,
    parse_canonical_fact,
    ttm_input_digest,
    ttm_observation_id,
    validate_derived_ttm_record,
    validate_fact_duration_record,
)
from investment_engine.point_in_time.temporal import AsOfMode, require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.repricing.prices import PriceObservation, PriceObservationRepository
from investment_engine.repricing.enums import PriceAdjustmentBasis
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = [
    "SEC_USER_AGENT",
    "SEC_USER_AGENT_ENV_VAR",
    "YAHOO_USER_AGENT",
    "SEC_CONCEPT_MAX_BYTES",
    "YAHOO_CHART_MAX_BYTES",
    "FILING_HEADER_MAX_BYTES",
    "SecUserAgentNotConfiguredError",
    "ResponseTooLargeError",
    "sec_user_agent",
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
    "decode_sec_json",
    "fetch_xbrl_concept",
    "fetch_filing_accepted_at",
    "metric_observations_from_xbrl_facts",
    "fetch_recent_quote",
    "price_observation_from_recent_quote",
    "fetch_historical_daily_bars",
    "trading_sessions_from_historical_bars",
    "price_observations_from_historical_bars",
]

# SEC's fair-access policy requires every automated request to carry a
# User-Agent that identifies the person or organisation making it, with a
# contact e-mail address. The software has no identity of its own to send,
# so whoever runs it supplies one in IE_SEC_USER_AGENT (`sec_user_agent()`).
# SEC fetches refuse to run while it is unset or still this placeholder.
# The placeholder stays exported because historical diagnostics import it.
SEC_USER_AGENT = "investment-engine-research contact@example.com"
SEC_USER_AGENT_ENV_VAR = "IE_SEC_USER_AGENT"

# Yahoo's chart endpoint is unofficial (README, "Live data"). Requests
# identify this software honestly instead of imitating a browser, and
# Yahoo may refuse them.
YAHOO_USER_AGENT = f"investment-engine/{_PACKAGE_VERSION} (+https://github.com/hemu9/investment-engine)"

# Upper bounds on how much of a response is read, so a misbehaving or
# hostile server cannot exhaust memory. They are generous ceilings for
# one company-concept document and one daily-bar chart series, not
# estimates of typical sizes.
SEC_CONCEPT_MAX_BYTES = 64 * 1024 * 1024
YAHOO_CHART_MAX_BYTES = 16 * 1024 * 1024
# The filing request asks for bytes 0-2000 only. A server that ignores the
# Range header is read no further than that, so the header search sees
# exactly what it would have seen had the range been honoured.
FILING_HEADER_MAX_BYTES = 2001


class SecUserAgentNotConfiguredError(RuntimeError):
    """An SEC request was attempted without an identifying User-Agent."""


class ResponseTooLargeError(RuntimeError):
    """A response exceeded the byte limit for its endpoint and was not read."""


def sec_user_agent() -> str:
    """The User-Agent for SEC requests, read from IE_SEC_USER_AGENT, for
    example "Example Research research@example.org". Raises
    `SecUserAgentNotConfiguredError` if it is unset, blank, the shipped
    placeholder, or has no e-mail address. Every SEC fetch calls this
    before any network access."""
    value = os.environ.get(SEC_USER_AGENT_ENV_VAR, "").strip()
    if not value or value == SEC_USER_AGENT or "@" not in value:
        raise SecUserAgentNotConfiguredError(
            f"SEC requests need a User-Agent that identifies you (SEC fair-access policy). Set "
            f"{SEC_USER_AGENT_ENV_VAR} to your name or organisation and a contact e-mail address. "
            f"The shipped placeholder is refused."
        )
    return value


def _read_at_most(resp, limit: int, url: str) -> bytes:
    body = resp.read(limit + 1)
    if len(body) > limit:
        raise ResponseTooLargeError(f"response from {url} exceeds {limit} bytes; it was not read")
    return body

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
# different quantities under one name. N2: the mapping is defined once in
# `point_in_time.net_debt_components`, so the reverse DCF can verify a
# component variant's concept without importing this module. This name is
# the same object, unchanged.
DEBT_COMPONENT_METRIC_IDS: Mapping[tuple[str, str], str] = COMPONENT_CONCEPT_METRIC_IDS

# S0b-5: the only COMPLETE representations of total debt, and the cash
# priority. They are defined once in `point_in_time.net_debt_components`, so
# the producer and the reverse DCF's consumer validation (C1) apply one
# definition. These names are kept as aliases. Tags overlap by their us-gaap
# definitions: DebtCurrent covers short-term borrowings AND current
# maturities of long-term debt; LongTermDebt usually covers current AND
# noncurrent maturities. So each representation names a disjoint, complete
# set. "Complete" is relative to those us-gaap definitions only: debt a filer
# reports under OTHER tags (convertible notes, finance leases, commercial
# paper or credit lines as separate lines, filer extensions) is invisible
# here, because the companyconcept API carries no calculation relationships.
# Those concepts await an owner decision; they are never added by assumption.
_DEBT_REPRESENTATIONS: tuple[tuple[str, tuple[str, ...]], ...] = DEBT_REPRESENTATIONS
# Cash: a priority, never a sum. Restricted-cash-inclusive concepts are
# deliberately NOT used (restricted cash cannot service debt).
_CASH_PRIORITY: tuple[str, ...] = CASH_PRIORITY
# The concept map and the shared component definitions must name exactly the same metric ids.
assert set(DEBT_COMPONENT_METRIC_IDS.values()) == COMPONENT_METRIC_IDS


# --------------------------------------------------------------------
# SEC XBRL -> MetricObservation
# --------------------------------------------------------------------


def decode_sec_json(raw: bytes | str) -> Any:
    """Decodes an SEC JSON response keeping each number's origin (RFC D2a):
    every JSON numeric token becomes a `JsonNumberToken` holding its exact
    text, and `NaN`/`Infinity`/`-Infinity` become `JsonNonNumericConstant`
    markers rather than floats. A quoted string stays a plain `str`, so it is
    never mistaken for a number. One type, three hooks; no other parsing."""
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(
        text, parse_int=JsonNumberToken, parse_float=JsonNumberToken, parse_constant=JsonNonNumericConstant,
    )


def fetch_xbrl_concept(cik: int, taxonomy: str, concept: str) -> Optional[dict]:
    """Thin, real network fetch of one SEC XBRL company-concept response
    (`data.sec.gov/api/xbrl/companyconcept/CIK{cik}/{taxonomy}/{concept}.json`).
    Returns `None` (never raises) when SEC has no such concept for this
    company at all (a real, expected, non-error case for a company that
    simply never reported that specific tag) -- any other HTTP failure
    propagates, since that is a genuine fetch problem, not an absent-
    concept signal. No transformation happens here; `metric_observations_
    from_xbrl_facts()` is the only place real values are interpreted. The
    body is decoded by `decode_sec_json`, so numbers arrive as
    `JsonNumberToken`s (annual-period RFC stage 1, D2a)."""
    user_agent = sec_user_agent()
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/{taxonomy}/{concept}.json"
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return decode_sec_json(_read_at_most(resp, SEC_CONCEPT_MAX_BYTES, url))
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

    user_agent = sec_user_agent()
    accn_no_dashes = accession_number.replace("-", "")
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn_no_dashes}/{accession_number}.txt"
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Range": f"bytes=0-{FILING_HEADER_MAX_BYTES - 1}"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        head = resp.read(FILING_HEADER_MAX_BYTES).decode("latin-1", errors="replace")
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
    # Existing chunk-bound observations that gained their missing period
    # identity record in this call (verified attach, RFC D7). Not new
    # observations, so not in `observations`.
    attached_observation_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class _CoveredFactBinding:
    """One covered fact's value token, canonical fact text, chunk id and
    variant-distinct observation id (annual-period RFC D2), computed from the
    fact alone."""

    token: FactValueToken
    text: str
    chunk_id: str
    observation_id: str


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
# The windows now live in `period_identity`, so that a period-identity
# record's kind is checked against the same rule the producer applied; these
# names are kept unchanged and follow the CURRENT rule version (2).
_QUARTER_DAYS = QUARTER_ELAPSED_DAYS  # 89-92 days inclusive
_YTD_HALF_DAYS = YTD_HALF_ELAPSED_DAYS  # 180-183 days inclusive
_YTD_THREE_QUARTER_DAYS = YTD_THREE_QUARTER_ELAPSED_DAYS  # 271-275 days inclusive
_ANNUAL_DAYS = ANNUAL_ELAPSED_DAYS_V2  # {363, 364, 365, 366, 370} elapsed days (rule version 2)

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
    annual-like spans other than 363-366 or 370 elapsed days) -- callers must treat
    "OTHER" as "do not ingest this fact", never as a bucket to guess a
    meaning for. The two YTD kinds are ingested only as REVENUE TTM
    inputs (S0b-6); diluted shares never use them. Delegates to
    `period_identity.classify_elapsed_days` under the current
    classification rule version (2 since annual-period RFC stage 2; version 1
    is kept so that earlier records keep validating under their own rule)."""
    return classify_elapsed_days((_parse_date(end_str) - _parse_date(start_str)).days)


def metric_observations_from_xbrl_facts(
    *,
    company_id: str,
    cik: int,
    concept_responses: Mapping[tuple[str, str], Optional[dict]],
    filing_accepted_at: Mapping[str, dt.datetime],
    documents: SourceDocumentRepository,
    metric_observations: MetricObservationRepository,
    chunks: SourceChunkRepository,
    period_identities: ReportedPeriodIdentityRepository,
    run_id: str,
    methodology_version: str,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
) -> MetricIngestionResult:
    """Pure transformation (no network I/O): maps already-fetched SEC XBRL
    company-concept responses onto real `MetricObservation`s.

    Annual-period RFC stage 1: `chunks` and `period_identities` are required
    and must be the SAME stores `metric_observations` validates against (the
    period-identity repository validates records against them). Every covered
    duration fact is written as document, canonical chunk, variant-id
    observation and period-identity record, in that order, only after every
    check passes (see the module docstring); a refused value, an unencodable
    fact or a failed check is recorded in `skipped` and writes nothing.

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
    in `concept_responses` (S0b-4), each fact as its own FACT observation.
    Annual-period RFC stage 1: a covered fact's `observation_id` is an
    opaque, variant-distinct key (a hash over taxonomy, concept, unit,
    start, end, accession and value, `period_identity.fact_variant_key`),
    so two concepts, units or values reported for the identical (accession,
    period) never collide into one id; nothing reads meaning back out of an
    id -- the concept, unit and period are in the verified period-identity
    record. The family's members are alternate tags for the SAME quantity
    (typically a pre-/post-ASC-606 tag change); they are never summed.
    Whether two claims agree or disagree for one period is decided
    downstream, never by list order, concept name or recency: disagreement
    becomes CONFLICTING_EVIDENCE, while agreement only establishes the
    absence of a value conflict. It is not independent corroboration -- an
    original filing and a later comparative column share one origin, the
    issuer -- and it does not establish an identical period or unit. A
    filer that reports BOTH a total (`Revenues`) and a differing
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
    COMPONENT representation of total debt (`_DEBT_REPRESENTATIONS`:
    noncurrent + DebtCurrent; or noncurrent + current maturities +
    short-term borrowings) minus cash (`_CASH_PRIORITY`: unrestricted
    first, never summed, restricted-inclusive never used). N1′ (owner
    authorization 2026-10-12): a combined total is never the sole basis for
    net debt. Where it is also complete it must agree exactly with the
    component representation, as a same-filing consistency check, never as
    independent corroboration.

    Every complete representation available for that accession and date
    must AGREE EXACTLY, and so must a reported `LongTermDebt` against
    noncurrent + current maturities when all three are present. Any
    disagreement is a recorded conflict and produces no NET_DEBT (no
    tolerance is invented). So are two differing claims of one component
    (the same concept, accession and date reported with two values): they
    block that date even when another representation is complete. A missing
    member, or missing cash, means no NET_DEBT: a missing debt or cash tag
    is never assumed to mean zero. Every concept is stored as its own FACT
    under its own metric id (`DEBT_COMPONENT_METRIC_IDS`), whichever
    representation is used, and a component recorded by an earlier run
    counts exactly like one ingested now.

    N2 (owner approval 2026-10-13): the component instants.
    - Each distinct variant (taxonomy, concept, unit, end, accession,
      canonical decimal) is its own observation, bound to its canonical
      instant chunk in the filing document. Its id is
      `fact_observation_id(cik, metric, instant_variant_key(...))`. A value
      that is a string, a boolean or non-finite is refused and never
      written (N2-B).
    - Writes are prevalidated (the repositories' timing checks, and V-N2 on
      the pair about to be written) and then staged: document, chunk,
      observation. There is no cross-repository transaction, so a failure
      part-way can leave a document or chunk without its observation, never
      an observation without them.
    - The same variant with the same chunk is a replay. With a different
      chunk (another spelling or other metadata), nothing is attached and a
      skip records it. Within one response, facts are taken in
      canonical-text order.
    - Availability (N2-D) is the accession's acceptance, unless the
      variant's own `filed` is missing, unparseable, or later than the
      acceptance anywhere in the world (00:00 at UTC+14). Then it is the
      latest plausible bound: max(acceptance, this run's `ingested_at`).
    - Legacy (pre-N2) instants are never re-identified, annotated or
      migrated. P0 reads them as stored components of their filing, with no
      recorded unit or exact value.

    P0 (a repair of this documented contract, owner authorization
    2026-10-12; repaired after the owner's review of #32 the same day;
    extended by N2):
    - Each accession and date this run touches is derived from the
      eligible observations among the current responses (new, or the
      variant already stored) and the components already stored for the
      same company, filing document and date. Stored components and filing
      documents are read under OPERATIONAL_REPLAY_AS_OF at this run's
      `recorded_at`, each read scoped to the relevant whole lineages before
      revision resolution.
    - Eligibility applies to every such observation alike: a FACT of this
      company and date, with a finite value, bound to the accession's
      filing document, and visible at this run; a chunk-bound one must also
      pass V-N2. That document must be a visible SEC filing document, or the
      date is refused. An excluded observation is named in a skip with its
      reason and is never used.
    - N2: every pair of eligible claims of each component is compared
      exactly, under the unit matrix, and so are the representations and
      the cross-check. A difference, incomparable units or an exact
      comparison that cannot be established refuses the date. NET_DEBT's
      value stays float arithmetic, and its id and formula are unchanged.
    - An existing NET_DEBT id is a replay only if it is the same derivation:
      same inputs and same value. Otherwise nothing is written, a skip
      records it, and the stored observation is left unchanged; the reverse
      DCF's consumer validation governs its use.
    - C09 is closed for values some run received: a differing value is
      stored as its own claim. A value no run received cannot be recovered.
    """
    observations: list[MetricObservation] = []
    skipped: list[str] = []
    concepts_used: dict[str, str] = {}
    attached: list[str] = []

    def _filing_document(accn: str, accepted_at: dt.datetime) -> SourceDocument:
        doc_id = f"SEC-XBRL-FILING-{accn}"
        raw = RawDocumentContent(f"SEC XBRL-tagged filing, accession {accn}, CIK {cik}")
        return SourceDocument(
            document_version_id=doc_id,
            source_id=doc_id,
            source_type=SEC_XBRL_FILING_SOURCE_TYPE,
            document_location=f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&accession_number={accn}",
            raw_content=raw,
            content_hash=raw.content_hash(),
            publicly_available_at=accepted_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
        )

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

    def _unit_facts_for(pair: tuple[str, str]) -> list[tuple[str, dict]]:
        # Every fact with its units-array key: a covered fact's or component
        # variant's unit is part of its identity (annual-period RFC D2c; N2),
        # so unit arrays are never flattened.
        response = concept_responses.get(pair)
        if response is None:
            return []
        return [(unit, fact) for unit, unit_facts in response.get("units", {}).items() for fact in unit_facts]

    def _covered_fact_binding(
        metric_id: str, concept_pair: tuple[str, str], unit: str, fact: Mapping[str, Any],
    ) -> tuple[Optional[_CoveredFactBinding], str]:
        # Pure (nothing read or written): the value token, canonical fact text,
        # chunk id and variant-distinct observation id of one covered fact, or
        # the reason it is refused (RFC D2a-c).
        token = fact_value_token(fact["val"])
        if isinstance(token, FactValueRefusal):
            return None, (
                f"refused ({token.value}): value {fact['val']!r} is neither a JSON numeric token nor an "
                "already-parsed finite number, and is never coerced"
            )
        try:
            text = canonical_fact_text(
                taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, start=fact.get("start"), end=fact["end"],
                accn=fact["accn"], form=fact.get("form"), filed=fact.get("filed"), fy=fact.get("fy"), fp=fact.get("fp"),
                val_token=token.text, val_token_origin=token.origin,
            )
            key = fact_variant_key(
                taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, start=fact.get("start"), end=fact["end"],
                accn=fact["accn"], val_token=token.text,
            )
        except (TypeError, ValueError) as exc:
            return None, f"malformed XBRL fact (a field cannot be canonically encoded: {exc})"
        return _CoveredFactBinding(
            token=token, text=text, chunk_id=fact_chunk_id(text), observation_id=fact_observation_id(cik, metric_id, key),
        ), ""

    def _fact_record(
        observation: MetricObservation, chunk: SourceChunk, *, taxonomy: str, concept: str, unit: str, accn: str,
        start: str, end: str,
    ) -> ReportedPeriodIdentity:
        start_date, end_date = _parse_date(start), _parse_date(end)
        elapsed = (end_date - start_date).days
        kind = classify_elapsed_days(elapsed)
        return ReportedPeriodIdentity(
            period_identity_id="PERIOD-" + observation.observation_id, observation_id=observation.observation_id,
            variant=PeriodIdentityVariant.FACT_DURATION, period_kind=ReportedPeriodKind(kind), period_start=start_date,
            period_end=end_date, elapsed_days=elapsed,
            annual_length_class=annual_length_class(elapsed) if kind == "ANNUAL" else None,
            classification_rule_id=DURATION_CLASSIFICATION_RULE_ID,
            classification_rule_version=DURATION_CLASSIFICATION_RULE_VERSION,
            publicly_available_at=observation.publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
            source_chunk_id=chunk.chunk_id, source_content_hash=chunk.content_hash, source_taxonomy=taxonomy,
            source_concept=concept, source_unit=unit, source_accession=accn,
        )

    def _dependency_failures(dependent: Any, dependencies: Sequence[tuple[Any, str]], label: str) -> list[str]:
        # The same evidence-chain timing checks the repositories' add() runs,
        # applied before anything is written (RFC D7).
        failures = []
        for dependency, dependency_label in dependencies:
            try:
                require_dependent_not_before_dependency(
                    dependent_publicly_available_at=dependent.publicly_available_at,
                    dependent_recorded_at=dependent.recorded_at,
                    dependency_publicly_available_at=dependency.publicly_available_at,
                    dependency_recorded_at=dependency.recorded_at,
                    dependent_label=label, dependency_label=dependency_label,
                )
            except TemporalIntegrityError as exc:
                failures.append(f"evidence chain: {exc}")
        return failures

    def _record_concept_used(metric_id: str, used: str) -> None:
        previous = concepts_used.get(metric_id)
        if previous is None:
            concepts_used[metric_id] = used
        elif used not in previous.split(" + "):
            concepts_used[metric_id] = f"{previous} + {used}"

    def _replay_existing_variant(
        existing: MetricObservation, binding: _CoveredFactBinding, label: str,
    ) -> None:
        # A retrieval never identifies an existing observation (RFC D7): only an
        # identical retrieval of a chunk-bound observation may attach its
        # missing record, verified against the STORED chunk.
        record = period_identities.get_exact(existing.observation_id)
        if existing.source_chunk_id is None:
            skipped.append(f"{label}: an observation with this variant id exists without a source chunk; it is never "
                           "attached (RFC D7)")
            return
        if existing.source_chunk_id != binding.chunk_id:
            skipped.append(
                f"{label}: the same variant was retrieved with different metadata (form, filed, fy, fp, token text or "
                f"token origin); the new chunk is not attached, and the stored observation"
                f"{' and its record are' if record is not None else ' is'} unchanged (RFC D2c)"
            )
            return
        if record is not None:
            return  # identical replay: a no-op
        stored_chunk = chunks.get(existing.source_chunk_id)
        fact = parse_canonical_fact(stored_chunk.raw_text.text) if stored_chunk is not None else None
        if fact is None:
            skipped.append(f"{label}: verified attach refused -- the stored chunk is missing or holds no canonical fact")
            return
        document = documents.get_version(existing.source_id) if existing.source_id is not None else None
        try:
            attach = _fact_record(
                existing, stored_chunk, taxonomy=fact["taxonomy"], concept=fact["concept"], unit=fact["unit"],
                accn=fact["accn"], start=fact["start"], end=fact["end"],
            )
        except (AttributeError, TypeError, ValueError) as exc:
            skipped.append(f"{label}: verified attach refused -- {exc}")
            return
        failures = validate_fact_duration_record(attach, observation=existing, chunk=stored_chunk, document=document)
        if failures:
            skipped.append(f"{label}: verified attach refused -- {list(failures)}")
            return
        period_identities.add(attach)
        attached.append(existing.observation_id)

    def _ingest_covered_fact(
        metric_id: str, concept_pair: tuple[str, str], unit: str, fact: Mapping[str, Any],
    ) -> Optional[MetricObservation]:
        # RFC D2/D7: build the document, chunk, observation and record in
        # memory, run the same pure validators the repositories run, and write
        # (document, chunk, observation, record) only if every check passes.
        accn, start, end = fact.get("accn"), fact.get("start"), fact.get("end")
        if accn is None or end is None or fact.get("val") is None:
            skipped.append(f"{metric_id}: malformed XBRL fact (missing accn/end/val): {fact!r}")
            return None
        concept_label = f"{concept_pair[0]}:{concept_pair[1]}"
        label = f"{metric_id}: fact {start!r}..{end!r} (accn {accn!r}, concept {concept_label}, unit {unit!r})"
        binding, refusal = _covered_fact_binding(metric_id, concept_pair, unit, fact)
        if binding is None:
            skipped.append(f"{label} {refusal}")
            return None
        accepted_at = filing_accepted_at.get(accn)
        if accepted_at is None:
            skipped.append(
                f"{metric_id}: skipped fact for accession {accn!r} (period end {end!r}) -- no real "
                "filing_accepted_at timestamp was supplied for this accession"
            )
            return None
        require_timezone_aware("filing_accepted_at", accepted_at)
        existing = metric_observations.get(binding.observation_id)
        if existing is not None:
            _replay_existing_variant(existing, binding, label)
            return None
        doc_id = f"SEC-XBRL-FILING-{accn}"
        stored_document = documents.get_version(doc_id)
        document = stored_document if stored_document is not None else _filing_document(accn, accepted_at)
        stored_chunk = chunks.get(binding.chunk_id)
        raw_text = RawDocumentContent(binding.text)
        chunk = stored_chunk if stored_chunk is not None else SourceChunk(
            chunk_id=binding.chunk_id, document_version_id=doc_id,
            locator=f"companyconcept {concept_label} units[{unit}] {start}..{end} accn {accn}",
            raw_text=raw_text, content_hash=raw_text.content_hash(),
            publicly_available_at=document.publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
        )
        observation = MetricObservation(
            observation_id=binding.observation_id, metric_id=metric_id, company_id=company_id,
            category=MetricValueCategory.FACT, reported_value=binding.token.value, effective_at=_period_effective_at(end),
            publicly_available_at=document.publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
            source_id=doc_id, source_chunk_id=chunk.chunk_id, source_content_hash=chunk.content_hash,
        )
        failures = _dependency_failures(chunk, ((document, "its document"),), "chunk") + _dependency_failures(
            observation, ((document, "its document"), (chunk, "its chunk")), "observation",
        )
        try:
            record = _fact_record(observation, chunk, taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit,
                                  accn=accn, start=start, end=end)
        except (AttributeError, TypeError, ValueError) as exc:
            failures.append(f"record: {exc}")
        else:
            failures.extend(validate_fact_duration_record(record, observation=observation, chunk=chunk, document=document))
        if failures:
            skipped.append(f"{label} not written -- {failures}")
            return None
        if stored_document is None:
            documents.add(document)
        if stored_chunk is None:
            chunks.add(chunk)
        metric_observations.add(observation)
        period_identities.add(record)
        _record_concept_used(metric_id, concept_label)
        return observation

    def _instant_text(concept_pair: tuple[str, str], unit: str, fact: Mapping[str, Any]) -> Optional[str]:
        # A component instant's canonical text, or None when its value is refused or a field cannot be encoded.
        val = fact.get("val")
        token = fact_value_token(val) if val is not None else None
        if not isinstance(token, FactValueToken):
            return None
        try:
            return instant_fact_text(
                taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=fact.get("end"), accn=fact.get("accn"),
                form=fact.get("form"), filed=fact.get("filed"), fy=fact.get("fy"), fp=fact.get("fp"), token=token,
            )
        except ValueError:
            return None

    def _ingest_component_instant(
        metric_id: str, concept_pair: tuple[str, str], unit: str, fact: Mapping[str, Any],
    ) -> tuple[Optional[MetricObservation], Optional[MetricObservation]]:
        # N2 (RFC §3.2-§3.8): one observation per distinct variant, bound to its canonical instant chunk. Returns the
        # observation written now (or None) and the variant's observation for this run's evidence (or None).
        accn, end, val = fact.get("accn"), fact.get("end"), fact.get("val")
        concept_label = f"{concept_pair[0]}:{concept_pair[1]}"
        label = f"{metric_id}: instant {end!r} (accn {accn!r}, concept {concept_label}, unit {unit!r})"
        if accn is None or end is None or val is None:
            skipped.append(f"{metric_id}: malformed XBRL fact (missing accn/end/val): {fact!r}")
            return None, None
        token = fact_value_token(val)
        if isinstance(token, FactValueRefusal):
            skipped.append(
                f"{label} refused ({token.value}): value {val!r} is neither a JSON numeric token nor an already-parsed "
                "finite number, and is never coerced (N2-B)"
            )
            return None, None
        accepted_at = filing_accepted_at.get(accn)
        if accepted_at is None:
            skipped.append(
                f"{metric_id}: skipped fact for accession {accn!r} (period end {end!r}) -- no real "
                "filing_accepted_at timestamp was supplied for this accession"
            )
            return None, None
        require_timezone_aware("filing_accepted_at", accepted_at)
        try:
            if type(accn) is not str or type(end) is not str:
                raise ValueError("the accession and the period end must be strings")
            effective_at = _period_effective_at(end)
            text = instant_fact_text(
                taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end, accn=accn, form=fact.get("form"),
                filed=fact.get("filed"), fy=fact.get("fy"), fp=fact.get("fp"), token=token,
            )
            chunk_id = fact_chunk_id(text)
            key = instant_variant_key(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end, accn=accn,
                                      val_token=token.text)
        except (TypeError, ValueError) as exc:
            skipped.append(f"{label}: malformed XBRL fact (a field cannot be canonically encoded: {exc})")
            return None, None
        observation_id = fact_observation_id(cik, metric_id, key)
        existing = metric_observations.get(observation_id)
        if existing is not None:
            # Replay (RFC §3.5): the same variant with the same chunk writes nothing. With another chunk (a different
            # spelling or other metadata) nothing is attached; the stored observation stays as recorded either way.
            if existing.source_chunk_id is None:
                skipped.append(f"{label}: an observation with this variant id exists without a source chunk; nothing is "
                               "attached, and the stored observation is unchanged")
            elif existing.source_chunk_id != chunk_id:
                skipped.append(f"{label}: the same variant was retrieved with a different spelling or metadata; the new "
                               "chunk is not attached, and the stored observation is unchanged (RFC §3.5)")
            return None, existing
        doc_id = f"SEC-XBRL-FILING-{accn}"
        stored_document = documents.get_version(doc_id)
        document = stored_document if stored_document is not None else _filing_document(accn, accepted_at)
        # N2-D (RFC §3.8): public at the accession's acceptance, unless the variant's own `filed` contradicts it; then
        # the latest plausible bound. Retrieval order, earlier claims and legacy floats are never evidence either way.
        public_at = document.publicly_available_at
        if instant_availability_is_uncertain(fact.get("filed"), public_at):
            public_at = max(public_at, ingested_at)
        stored_chunk = chunks.get(chunk_id)
        raw_text = RawDocumentContent(text)
        chunk = stored_chunk if stored_chunk is not None else SourceChunk(
            chunk_id=chunk_id, document_version_id=doc_id,
            locator=instant_chunk_locator(taxonomy=concept_pair[0], concept=concept_pair[1], unit=unit, end=end,
                                          accn=accn),
            raw_text=raw_text, content_hash=raw_text.content_hash(), publicly_available_at=public_at,
            ingested_at=ingested_at, recorded_at=recorded_at,
        )
        observation = MetricObservation(
            observation_id=observation_id, metric_id=metric_id, company_id=company_id,
            category=MetricValueCategory.FACT, reported_value=token.value, effective_at=effective_at,
            publicly_available_at=public_at, ingested_at=ingested_at, recorded_at=recorded_at, source_id=doc_id,
            source_chunk_id=chunk.chunk_id, source_content_hash=chunk.content_hash,
        )
        # Prevalidation: the repositories' own evidence-chain timing checks, and V-N2 on the pair about to be written,
        # so nothing is written that a consumer would refuse. Then staged writes, with no cross-repository
        # transaction: a failure part-way can leave a document or chunk without its observation, never the reverse.
        failures = _dependency_failures(chunk, ((document, "its document"),), "chunk") + _dependency_failures(
            observation, ((document, "its document"), (chunk, "its chunk")), "observation",
        )
        verification = verify_instant_variant_chunk(observation, chunk)
        if isinstance(verification, InstantVariantFailure):
            failures.append(f"V-N2: {verification.value}")
        if failures:
            skipped.append(f"{label} not written -- {failures}")
            return None, None
        if stored_document is None:
            documents.add(document)
        if stored_chunk is None:
            chunks.add(chunk)
        metric_observations.add(observation)
        _record_concept_used(metric_id, concept_label)
        return observation, observation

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
    # Annual-period RFC stage 1: each unit array is kept separate, and every
    # fact is written through `_ingest_covered_fact` (D2/D7).
    any_revenue_concept_populated = False
    for concept_pair in REVENUE_CONCEPTS:
        unit_facts = _unit_facts_for(concept_pair)
        if unit_facts:
            any_revenue_concept_populated = True
        for unit, fact in unit_facts:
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
            obs = _ingest_covered_fact(target_metric_id, concept_pair, unit, fact)
            if obs is not None:
                observations.append(obs)
    if not any_revenue_concept_populated:
        skipped.append(f"REVENUE: no concept in {REVENUE_CONCEPTS!r} was present/populated for CIK {cik}")

    # --- REVENUE_TTM: DERIVED, FY - prior comparable YTD + current YTD (S0b-6, U6;
    # annual-period RFC stage 1, D6, rule S0B_TTM_CONSTRUCTION/2) ---
    # Built per concept (inputs never mix concepts) for each filing's own
    # current fiscal year-to-date period: a fiscal first quarter, a half-year
    # or a three-quarter cumulative figure. Comparative columns are not a
    # filing's current period. Each input group (fiscal year, prior comparable,
    # current) is discovered from the repository under RESEARCH_AS_OF at the
    # current filing's availability, including variants stored by earlier runs
    # (`period_identity.discover_ttm_input_group`). A visible governed
    # candidate without a usable identity refuses construction (fail closed);
    # every member must agree on value, unit and period identity: no
    # latest-filed-wins. The period chain must close exactly (the current
    # period starts the day after the fiscal year ends; the prior comparable
    # period of the same kind starts the day the fiscal year starts), and the
    # derived span must be 363-366 elapsed days. Share counts are never TTM'd.
    def _metric_for(kind: str) -> str:
        if kind == "ANNUAL":
            return "REVENUE"
        return REVENUE_QUARTERLY_METRIC_ID if kind == "QUARTER" else REVENUE_YTD_METRIC_IDS[kind]

    def _group_refusal(where: str, group: TtmInputGroupDiscovery) -> str:
        label = {"fiscal_year": "fiscal year", "prior_comparable": "prior comparable period",
                 "current": "current period"}[group.role]
        candidates = [m[0].observation_id for m in group.members]
        if group.unresolved_observation_ids:
            return (
                f"{where} -- TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY: role {group.role}, {group.metric_id} ending "
                f"{group.period_end.isoformat()!r}: observation(s) {list(group.unresolved_observation_ids)} are visible "
                "at this filing's acceptance without a usable period identity and are not ruled out by validated "
                "source concept; no figure is chosen"
            )
        differing = group_disagreement_fields(group.members)
        tail = f"; role {group.role}, candidates {candidates}"
        if "period_start" in differing or "period_end" in differing:
            periods = sorted({(m[1].period_start.isoformat(), m[1].period_end.isoformat()) for m in group.members})
            head = (f"more than one annual period ends {group.period_end.isoformat()!r} {periods}"
                    if group.role == "fiscal_year" else f"more than one {label} {periods}")
            return f"{where} -- {head}; period coherence cannot be demonstrated{tail}"
        if "reported_value" in differing:
            values = sorted({m[0].reported_value for m in group.members})
            units = (f"; units also differ {sorted({m[1].source_unit for m in group.members})}"
                     if "source_unit" in differing else "")
            return (f"{where} -- visible figures disagree [({label!r}, {values})]{units}; correct supersession cannot "
                    f"be established, so no figure is chosen{tail}")
        units = sorted({m[1].source_unit for m in group.members})
        return (f"{where} -- visible figures disagree on unit [({label!r}, {units})]; no unit or currency conversion "
                f"exists, so no figure is chosen{tail}")

    for concept_pair in REVENUE_CONCEPTS:
        concept_label = f"{concept_pair[0]}:{concept_pair[1]}"
        dated: list[tuple[str, Mapping[str, Any], str]] = []
        for unit, fact in _unit_facts_for(concept_pair):
            if any(fact.get(k) is None for k in ("start", "end", "accn", "val")):
                continue
            kind = _classify_duration_kind(fact["start"], fact["end"])
            if filing_accepted_at.get(fact["accn"]) is not None and kind != "OTHER":
                dated.append((unit, fact, kind))
        latest_end_by_accn: dict[str, str] = {}
        for _, fact, _ in dated:
            latest_end_by_accn[fact["accn"]] = max(latest_end_by_accn.get(fact["accn"], fact["end"]), fact["end"])
        for unit, current, kind in dated:
            if kind == "ANNUAL" or current["end"] != latest_end_by_accn[current["accn"]]:
                continue
            accn, period = current["accn"], f"{current['start']}..{current['end']}"
            where = f"REVENUE_TTM: no TTM for current period {period} (accn {accn!r}, concept {concept_label})"
            filing = documents.get_version(f"SEC-XBRL-FILING-{accn}")
            bound = filing.publicly_available_at if filing is not None else filing_accepted_at[accn]
            current_start, current_end = _parse_date(current["start"]), _parse_date(current["end"])
            fy_end = current_start - dt.timedelta(days=1)
            interim_metric = _metric_for(kind)

            def _group(role: str, metric_id: str, end: dt.date) -> TtmInputGroupDiscovery:
                return discover_ttm_input_group(
                    role=role, metric_id=metric_id, company_id=company_id, period_end=end, concept=concept_pair,
                    as_of=bound, mode=AsOfMode.RESEARCH, metric_observations=metric_observations,
                    period_identities=period_identities, documents=documents, chunks=chunks,
                )

            fy_group = _group("fiscal_year", "REVENUE", fy_end)
            if not fy_group.members and not fy_group.unresolved_observation_ids:
                if kind != "QUARTER":  # a quarter is a candidate only as a fiscal first quarter
                    skipped.append(f"{where} -- no annual figure ending {fy_end.isoformat()!r} was public by this "
                                   "filing's acceptance")
                continue
            binding, _ = _covered_fact_binding(interim_metric, concept_pair, unit, current)
            current_obs = metric_observations.get(binding.observation_id) if binding is not None else None
            if current_obs is None:
                skipped.append(f"{where} -- the filing's own current figure has no stored observation (its value was "
                               "refused or it was not written)")
                continue
            if fy_group.unresolved_observation_ids or group_disagreement_fields(fy_group.members):
                skipped.append(_group_refusal(where, fy_group))
                continue
            fy_start = fy_group.members[0][1].period_start
            # The prior comparable period: the same kind, starting when the fiscal
            # year starts. Its end is chosen fail closed (owner clarification of
            # D6, 2026-10-11): a candidate that could be the prior period but has
            # no usable identity refuses before any end is chosen. Its group is
            # then discovered, fail closed, at that period end.
            prior_periods = discover_prior_comparable_periods(
                metric_id=interim_metric, company_id=company_id, fiscal_year_start=fy_start, concept=concept_pair,
                as_of=bound, mode=AsOfMode.RESEARCH, metric_observations=metric_observations,
                period_identities=period_identities, documents=documents, chunks=chunks,
            )
            if prior_periods.incomplete_observation_ids:
                skipped.append(
                    f"{where} -- TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY: role prior_comparable, {interim_metric} "
                    f"starting {fy_start.isoformat()!r}: observation(s) {list(prior_periods.incomplete_observation_ids)} "
                    "are visible at this filing's acceptance without a usable period identity and could be the prior "
                    "comparable period (not ruled out by validated source information or the approved duration "
                    "window); no prior period end is chosen"
                )
                continue
            if not prior_periods.period_ends:
                skipped.append(f"{where} -- no prior comparable period starting {fy_start.isoformat()!r} was public by "
                               "this filing's acceptance")
                continue
            if len(prior_periods.period_ends) > 1:
                periods = [(fy_start.isoformat(), e.isoformat()) for e in prior_periods.period_ends]
                skipped.append(f"{where} -- more than one prior comparable period {periods}; period coherence cannot "
                               "be demonstrated")
                continue
            (prior_end,) = prior_periods.period_ends
            derived_start = prior_end + dt.timedelta(days=1)
            elapsed = (current_end - derived_start).days
            if elapsed not in TTM_DERIVED_ELAPSED_DAYS:
                skipped.append(
                    f"{where} -- the derived period {derived_start.isoformat()}..{current_end.isoformat()} spans "
                    f"{elapsed} elapsed days ({elapsed + 1} inclusive), outside 363-366 (RFC D6 length guard)"
                )
                continue
            prior_group = _group("prior_comparable", interim_metric, prior_end)
            if prior_group.unresolved_observation_ids or group_disagreement_fields(prior_group.members):
                skipped.append(_group_refusal(where, prior_group))
                continue
            current_group = _group("current", interim_metric, current_end)
            if current_group.unresolved_observation_ids or group_disagreement_fields(current_group.members):
                skipped.append(_group_refusal(where, current_group))
                continue
            current_record = next(
                (r for o, r in current_group.members if o.observation_id == current_obs.observation_id), None,
            )
            if current_record is None:
                skipped.append(f"{where} -- the filing's own current figure is not a member of its current group")
                continue
            # Every member agrees, so the choice only sets lineage: the earliest
            # public annual figure, and the filing's own comparative column for
            # the prior period when it has one.
            fy_obs = min(fy_group.members, key=lambda m: (m[0].publicly_available_at, m[0].observation_id))[0]
            own_column = [m for m in prior_group.members if m[1].source_accession == current_record.source_accession]
            prior_obs = (own_column[0] if own_column else min(
                prior_group.members, key=lambda m: (m[0].publicly_available_at, m[0].observation_id)))[0]
            inputs = (fy_obs, prior_obs, current_obs)
            ttm_id = ttm_observation_id(cik, ttm_input_digest(
                fiscal_year=fy_obs.observation_id, prior_comparable=prior_obs.observation_id,
                current=current_obs.observation_id, rule_version=TTM_CONSTRUCTION_RULE_VERSION,
            ))
            if metric_observations.get(ttm_id) is not None:
                if period_identities.get_exact(ttm_id) is None:
                    skipped.append(f"{where} -- a TTM observation with this input-derived id exists without a period "
                                   "identity; a derived observation is never attached (RFC D7), so it stays unverified")
                continue  # identical inputs: an idempotent replay
            prior_record = next(r for o, r in prior_group.members if o.observation_id == prior_obs.observation_id)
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
                        f"revenue_ttm = annual[{fy_start.isoformat()}..{fy_end.isoformat()}] - prior {kind.lower()}"
                        f"[{prior_record.period_start.isoformat()}..{prior_end.isoformat()}] + current {kind.lower()}"
                        f"[{period}] ({concept_label}; inputs public by accession {accn!r}'s acceptance; every visible "
                        f"figure for each input period agrees; rule {TTM_CONSTRUCTION_RULE_ID}/"
                        f"{TTM_CONSTRUCTION_RULE_VERSION})"
                    ),
                ),
            )
            ttm_record = ReportedPeriodIdentity(
                period_identity_id="PERIOD-" + ttm_id, observation_id=ttm_id,
                variant=PeriodIdentityVariant.DERIVED_TTM, period_kind=ReportedPeriodKind.TTM,
                period_start=derived_start, period_end=current_end, elapsed_days=elapsed,
                annual_length_class=annual_length_class(elapsed), classification_rule_id=TTM_CONSTRUCTION_RULE_ID,
                classification_rule_version=TTM_CONSTRUCTION_RULE_VERSION,
                publicly_available_at=ttm_obs.publicly_available_at, ingested_at=ingested_at, recorded_at=recorded_at,
                ttm_fiscal_year_observation_id=fy_obs.observation_id,
                ttm_prior_comparable_observation_id=prior_obs.observation_id,
                ttm_current_observation_id=current_obs.observation_id,
            )
            failures = _dependency_failures(
                ttm_obs, tuple((o, f"its input {o.observation_id!r}") for o in inputs), "TTM observation",
            ) + list(validate_derived_ttm_record(
                ttm_record, observation=ttm_obs, metric_observations=metric_observations,
                period_identities=period_identities, documents=documents, chunks=chunks,
            ))
            if failures:
                skipped.append(f"{where} -- the TTM failed validation and was not written: {failures}")
                continue
            metric_observations.add(ttm_obs)
            period_identities.add(ttm_record)
            observations.append(ttm_obs)
            _record_concept_used(REVENUE_TTM_METRIC_ID, concept_label)

    # --- DILUTED_SHARES_OUTSTANDING: period-kind classified exactly like
    # REVENUE (S0b-1) -- ANNUAL routes to "DILUTED_SHARES_OUTSTANDING"
    # (ReverseDCFAssumptions's own default `diluted_shares_metric_id`),
    # QUARTER to "DILUTED_SHARES_OUTSTANDING_QUARTERLY", and YTD-cumulative,
    # unclassifiable, or instant (no `start`) facts are skipped with a
    # recorded reason, never guessed or substituted. Annual-period RFC stage 1:
    # written through `_ingest_covered_fact`, one unit array at a time.
    shares_picked = _pick_concept(DILUTED_SHARES_CONCEPTS)
    if shares_picked is None:
        skipped.append(f"DILUTED_SHARES_OUTSTANDING: no concept in {DILUTED_SHARES_CONCEPTS!r} was present/populated for CIK {cik}")
    else:
        concept_pair, _response = shares_picked
        for unit, fact in _unit_facts_for(concept_pair):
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
            obs = _ingest_covered_fact(target_metric_id, concept_pair, unit, fact)
            if obs is not None:
                observations.append(obs)

    # --- NET_DEBT: DERIVED from a complete component representation (S0b-5; N1′ and P0, owner authorization
    # 2026-10-12, RFC docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md §11; N2, owner approval 2026-10-13,
    # RFC docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md §11) ---
    # Current evidence: every component variant in this run's responses, by (accession, balance-sheet date), each
    # written now or already stored under its variant id. Within one response, facts are taken in canonical-text
    # order (RFC §3.5), so the first recorded chunk of a variant does not depend on response order. Like every
    # other observation, each is evidence only if it passes P0's eligibility checks below.
    by_key: dict[tuple[str, str], dict[str, dict[str, MetricObservation]]] = {}
    for concept_pair, component_metric_id in DEBT_COMPONENT_METRIC_IDS.items():
        def _canonical_order(item: tuple[str, dict], _pair: tuple[str, str] = concept_pair) -> tuple[int, str]:
            text = _instant_text(_pair, item[0], item[1])
            return (0, text) if text is not None else (1, "")

        for unit, fact in sorted(_unit_facts_for(concept_pair), key=_canonical_order):
            if fact.get("start") is not None:
                skipped.append(f"{component_metric_id}: skipped duration fact; balance-sheet items are instants: {fact!r}")
                continue
            written, variant = _ingest_component_instant(component_metric_id, concept_pair, unit, fact)
            if written is not None:
                observations.append(written)
            if variant is not None:
                by_key.setdefault((fact["accn"], fact["end"]), {}).setdefault(component_metric_id, {})[
                    variant.observation_id] = variant
    if not by_key:
        skipped.append(f"NET_DEBT: no derivation attempted -- no usable debt or cash instant fact for CIK {cik}")

    # P0: the derivation depends on what is recorded, never on which run happened to see each component first.
    # Each (accession, date) this run touches is evaluated on the eligible observations among:
    # - the current responses, new or reused through the replay path;
    # - the components already stored for the same company, filing document and date.
    # The producer acts at system time, so it sees exactly what the system has recorded by then: stored components
    # and filing documents are read under OPERATIONAL_REPLAY_AS_OF at this run's own `recorded_at`. Each read is
    # scoped to the relevant whole lineages BEFORE the shared resolver runs (owner review of #32, 2026-10-12): one
    # filing document's lineage, and this company's component lineages at one balance-sheet date. A revision tie
    # elsewhere cannot block the run; a tie inside that scope still raises.
    # Eligibility applies to current and stored observations alike: a FACT of this company and date, with a
    # finite value, bound by `source_id` to the filing document this producer creates for the accession
    # (reference identity; nothing is parsed), and visible at this run; that document must be a visible SEC
    # filing document. N2: a chunk-bound component must also pass V-N2, by recomputation from its chunk. An
    # excluded observation is named with its reason in a skip and is never used. Absence is never evidence: a
    # component that is not eligible can only prevent a derivation.
    stored_components: dict[tuple[str, dt.datetime], tuple[MetricObservation, ...]] = {}
    verifications: dict[str, Union[VerifiedInstantVariant, InstantVariantFailure]] = {}

    def _verification(observation: MetricObservation) -> Union[VerifiedInstantVariant, InstantVariantFailure]:
        if observation.observation_id not in verifications:
            verifications[observation.observation_id] = verify_instant_variant(observation, chunks)
        return verifications[observation.observation_id]

    def _quantity(observation: MetricObservation) -> ReportedQuantity:
        # Exactness and unit only from a verified chunk; a legacy observation is float-only, unit unrecorded.
        return observation_quantity(
            observation, _verification(observation) if observation.source_chunk_id is not None else None,
        )

    def _stored_components_at(metric_id: str, effective_at: dt.datetime) -> tuple[MetricObservation, ...]:
        if (metric_id, effective_at) not in stored_components:
            stored_components[(metric_id, effective_at)] = metric_observations.operational_replay_as_of_at_period(
                metric_id, company_id, recorded_at, effective_at=effective_at,
            )
        return stored_components[(metric_id, effective_at)]

    def _filing_document_exclusion(filing_document_id: str) -> Optional[str]:
        document = documents.get_version(filing_document_id)
        if document is None:
            return "FILING_DOCUMENT_MISSING"
        if document.source_type != SEC_XBRL_FILING_SOURCE_TYPE:
            return "FILING_DOCUMENT_NOT_SEC"
        current = documents.operational_replay_as_of_lineage(document.source_id, recorded_at)
        if current is None or current.document_version_id != filing_document_id:
            return "FILING_DOCUMENT_NOT_VISIBLE_AT_THIS_RUN"
        return None

    def _component_exclusion(
        metric_id: str, observation: MetricObservation, filing_document_id: str, effective_at: dt.datetime,
    ) -> Optional[str]:
        if observation.category is not MetricValueCategory.FACT:
            return "NOT_A_FACT"
        if observation.company_id != company_id:
            return "OTHER_COMPANY"
        if observation.source_id != filing_document_id:
            return "NOT_BOUND_TO_THIS_FILING_DOCUMENT"
        if observation.effective_at != effective_at:
            return "OTHER_BALANCE_SHEET_DATE"
        if not is_finite_number(observation.reported_value):
            return "NON_FINITE_VALUE"
        if all(o.observation_id != observation.observation_id for o in _stored_components_at(metric_id, effective_at)):
            return "NOT_VISIBLE_AT_THIS_RUN"  # recorded after this run, or no longer its lineage's current version
        if observation.source_chunk_id is not None:
            verification = _verification(observation)
            if isinstance(verification, InstantVariantFailure):
                return f"UNVERIFIED_VARIANT_PROVENANCE:{verification.value}"
        return None

    def _quantity_text(quantity: ReportedQuantity) -> Any:
        return exact_decimal_text(quantity.exact) if quantity.exact is not None else quantity.value

    cash_only: list[tuple[str, str]] = []
    derived_formulas: list[str] = []
    for key in sorted(by_key):
        accn, end = key
        effective_at = _period_effective_at(end)
        net_debt_id = f"XBRL-{cik}-NET_DEBT-{accn}-{end}"
        existing = metric_observations.get(net_debt_id)

        def _refuse(reason: str, *, _end: str = end, _accn: str = accn, _existing=existing, _id: str = net_debt_id) -> None:
            skipped.append(f"NET_DEBT: skipped period {_end!r} (accn {_accn!r}) -- {reason}")
            if _existing is not None:
                skipped.append(
                    f"NET_DEBT: stored {_id!r} is not reproduced by the current evidence set for period {_end!r} "
                    f"(accn {_accn!r}); it is left unchanged, and its use is governed by consumer validation (C1)"
                )

        filing_document_id = f"SEC-XBRL-FILING-{accn}"
        document_exclusion = _filing_document_exclusion(filing_document_id)
        if document_exclusion is not None:
            _refuse(
                f"{filing_document_id!r} is not a visible SEC filing document at this run ({document_exclusion}); no "
                "component bound to it is evidence, so no net debt is derived"
            )
            continue
        # Every observation this key touches: the current responses (new or reused) and the stored components bound
        # to this filing document at this date. Each one is evidence only if it is eligible.
        touched: dict[str, dict[str, MetricObservation]] = {}
        for metric_id, variants in by_key[key].items():
            touched.setdefault(metric_id, {}).update(variants)
        for metric_id in sorted(COMPONENT_METRIC_IDS):
            for stored in _stored_components_at(metric_id, effective_at):
                if stored.source_id == filing_document_id:
                    touched.setdefault(metric_id, {})[stored.observation_id] = stored
        evidence: dict[str, dict[str, MetricObservation]] = {}
        excluded: list[str] = []
        for metric_id in sorted(touched):
            for observation_id, obs in sorted(touched[metric_id].items()):
                exclusion = _component_exclusion(metric_id, obs, filing_document_id, effective_at)
                if exclusion is None:
                    evidence.setdefault(metric_id, {})[observation_id] = obs
                else:
                    excluded.append(f"{observation_id} ({metric_id}: {exclusion})")
        if excluded:
            skipped.append(
                f"NET_DEBT: period {end!r} (accn {accn!r}) -- excluded from the evidence set by P0 eligibility, never "
                f"used and never assumed to be zero: {'; '.join(excluded)}"
            )

        if all(m in _CASH_PRIORITY for m in touched):
            cash_only.append(key)
            if existing is not None:
                _refuse("no debt concept in the evidence set")
            continue
        # N2 (RFC §3.9, §3.12-§3.13): every pair of eligible claims of each component is compared exactly, under the
        # unit matrix. A difference, incomparable units or an exact comparison that cannot be established refuses
        # the date: no value is chosen, and no unit is converted or preferred.
        claims = {m: [_quantity(o) for o in observed.values()] for m, observed in evidence.items()}
        different, not_comparable, unestablished = compare_component_claims(claims)
        if different:
            _refuse(
                f"inconsistent component values {list(different)} in the evidence set (current responses plus stored "
                "components); no value is chosen, so no net debt is derived"
            )
            continue
        if not_comparable:
            _refuse(
                f"COMPONENT_UNITS_DIFFER: {list(not_comparable)} carry values in more than one recorded unit; no unit "
                "is converted or preferred, so no net debt is derived"
            )
            continue
        if unestablished:
            _refuse(
                f"EXACT_COMPARISON_UNESTABLISHED: {list(unestablished)} hold an exact claim and a float-only claim that "
                "agree only as floats; no value is chosen, so no net debt is derived"
            )
            continue
        recorded_units = sorted({q.unit for quantities in claims.values() for q in quantities if q.unit is not None})
        if len(recorded_units) > 1:
            _refuse(
                f"MIXED_UNITS: the filing's components at this date carry recorded units {recorded_units}; no unit is "
                "converted or preferred, so no net debt is derived"
            )
            continue
        debt_reported = sorted(m for m in evidence if m not in _CASH_PRIORITY)
        # Citation stays the lowest observation id; the assessment uses what is known exactly about each component.
        chosen = {m: sorted(observed.values(), key=lambda o: o.observation_id)[0] for m, observed in evidence.items()}
        assessment = assess_component_quantities({m: component_quantity(claims[m]) for m in chosen})
        totals = {name: _quantity_text(total) for name, total in assessment.complete}
        checks = [(label, result.value) for label, result in assessment.findings]
        if assessment.outcome in (
            RepresentationOutcome.NO_DEBT_COMPONENT, RepresentationOutcome.NO_COMPLETE_REPRESENTATION,
        ):
            _refuse(
                f"no complete debt representation (reported: {debt_reported}); a missing debt component is never "
                "assumed to be zero"
            )
            continue
        if assessment.outcome is RepresentationOutcome.COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION:
            _refuse(
                f"combined total uncorroborated: {R1_COMBINED_TOTAL} is the only complete representation "
                f"(reported: {debt_reported}); a combined total is never the sole basis for net debt (N1′), so no "
                "net debt is derived"
            )
            continue
        if assessment.outcome is RepresentationOutcome.NO_UNRESTRICTED_CASH:
            _refuse("no unrestricted cash concept reported")
            continue
        if assessment.outcome is RepresentationOutcome.REPRESENTATIONS_DISAGREE:
            _refuse(
                f"conflicting debt representations {totals} / cross-checks {checks}; the relationship cannot be "
                "established, so no net debt is derived"
            )
            continue
        if assessment.outcome in (RepresentationOutcome.MIXED_UNITS, RepresentationOutcome.EXACT_AGREEMENT_UNESTABLISHED):
            _refuse(
                f"{assessment.outcome.value}: representations {totals} / cross-checks {checks}; agreement cannot be "
                "established exactly, so no net debt is derived"
            )
            continue
        basis = assessment.basis
        cash_obs = chosen[assessment.cash_metric]
        debt_obs = [chosen[m] for m in assessment.basis_members]
        net_debt_value = sum(o.reported_value for o in debt_obs) - cash_obs.reported_value
        input_ids = tuple(o.observation_id for o in (*debt_obs, cash_obs))
        if existing is not None:
            # P0: an existing id is a replay only if it is the same derivation.
            if (existing.category is MetricValueCategory.DERIVED and existing.derivation is not None
                    and set(existing.derivation.input_observation_ids) == set(input_ids)
                    and existing.reported_value == net_debt_value):
                continue
            skipped.append(
                f"NET_DEBT: stored {net_debt_id!r} is not reproduced for period {end!r} (accn {accn!r}) -- the "
                f"re-derivation gives {net_debt_value!r} from {basis} (inputs {sorted(input_ids)}); the stored "
                "observation is left unchanged, and its use is governed by consumer validation (C1)"
            )
            continue
        base_formula = (
            f"net_debt = {' + '.join(m.lower() for m in assessment.basis_members)} - "
            f"{assessment.cash_metric.lower()} [{basis}]"
        )
        agreeing = [name for name, _total in assessment.complete if name not in (basis, R1_COMBINED_TOTAL)]
        cross = [label for label, _result in assessment.findings if label == LONG_TERM_DEBT_CROSS_CHECK_LABEL]
        formula = (
            base_formula
            + (f"; agrees with {', '.join(agreeing)}" if agreeing else "")
            + (f"; same-filing consistency check passed: {R1_COMBINED_TOTAL} agrees (not corroboration)"
               if R1_COMBINED_TOTAL in totals else "")
            + (f"; cross-check passed: {'; '.join(cross)}" if cross else "")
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
                input_observation_ids=input_ids,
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

    return MetricIngestionResult(
        observations=tuple(observations), skipped=tuple(skipped), concepts_used=concepts_used,
        attached_observation_ids=tuple(attached),
    )


# --------------------------------------------------------------------
# Recent market quote -> PriceObservation
# --------------------------------------------------------------------


def fetch_recent_quote(ticker: str, *, range_: str = "5d") -> dict:
    """Thin, real network fetch of a recent daily-bar quote series from
    Yahoo Finance's public chart endpoint. No transformation happens
    here; `price_observation_from_recent_quote()` decides which single
    bar, if any, can be honestly labeled UNADJUSTED."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range={range_}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": YAHOO_USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(_read_at_most(resp, YAHOO_CHART_MAX_BYTES, url).decode("utf-8"))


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
    req = urllib.request.Request(url, headers={"User-Agent": YAHOO_USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(_read_at_most(resp, YAHOO_CHART_MAX_BYTES, url).decode("utf-8"))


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
