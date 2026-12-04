"""Reported period identity for SEC XBRL duration facts and derived TTM revenue: stage 1 of
docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md (owner approval 2026-10-10 of
Revision 6; stage 1 = D2-D7, merged in #26). Stage 2 (D1, owner implementation authorization 2026-10-12) adds
classification rule version 2: ANNUAL iff end - start is in {363, 364, 365, 366, 370} elapsed days.

What this module provides, each mapped to the RFC:

- D2(a) numeric-token origin: `JsonNumberToken`, the only type the SEC response decoder's numeric hooks
  construct, and `fact_value_token()`, the covered-fact value rule (strings, `bool` and non-finite values
  are refused, never coerced; already-parsed numbers are canonicalized with no original-token claim).
- D2(b) canonical fact chunks: `canonical_fact_text()`; `frame` is excluded.
- D2(c) variant-distinct identity: `fact_variant_key()` / `fact_observation_id()`.
- D3 `ReportedPeriodIdentity` (FACT_DURATION and DERIVED_TTM) and its append-only repository. `add()` runs
  the full validation (S1-S7, V1-V6 or T1-T12) and writes nothing on failure.
- D4 the governed predicate (`requires_period_identity`) and the consumer-side group assessment.
- D5 the neutral length classes, the annual comparison matrix and the reverse-DCF base policy.
- D6 the shared fail-closed candidate discovery for TTM input groups (`discover_ttm_input_group`), used
  identically at construction, at record validation (T11) and on replay, in either point-in-time mode.

Point-in-time semantics: a record is visible under RESEARCH_AS_OF(T) when its `publicly_available_at`
(always the observation's own) is <= T, and under OPERATIONAL_REPLAY_AS_OF(T) when its own `recorded_at` is
<= T. A record is never revised: there is at most one per observation, so no supersession applies.
Candidate discovery reads observations only through the metric repository's existing point-in-time
queries, so the shared temporal resolver is unchanged.

Nothing here infers meaning from an identifier, a formula, a locator, `form`, `fy`, `fp` or `frame`.
Identifier components are compared only by recomputation. No currency conversion, unit normalization,
restatement continuity or instant normalization exists here.
"""

from __future__ import annotations

import datetime as dt
import decimal
import hashlib
import json
import math
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional, Union

from investment_engine.point_in_time.documents import (
    SourceChunk,
    SourceChunkRepository,
    SourceDocument,
    SourceDocumentRepository,
)
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.metrics import (
    MetricObservation,
    MetricObservationRepository,
    MetricValueCategory,
)
from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware, timestamp_for_mode, validate_temporal_fields

__all__ = [
    "SEC_XBRL_FILING_SOURCE_TYPE",
    "COVERED_FACT_METRIC_IDS",
    "DERIVED_TTM_METRIC_ID",
    "DURATION_CLASSIFICATION_RULE_ID",
    "DURATION_CLASSIFICATION_RULE_VERSION",
    "ANNUAL_ELAPSED_DAYS",
    "ANNUAL_ELAPSED_DAYS_V2",
    "TTM_CONSTRUCTION_RULE_ID",
    "TTM_CONSTRUCTION_RULE_VERSION",
    "TTM_DERIVED_ELAPSED_DAYS",
    "PeriodIdentityVariant",
    "ReportedPeriodKind",
    "AnnualLengthClass",
    "NumericTokenOrigin",
    "FactValueRefusal",
    "JsonNumberToken",
    "JsonNonNumericConstant",
    "FactValueToken",
    "fact_value_token",
    "canonical_decimal",
    "classify_elapsed_days",
    "annual_length_class",
    "canonical_fact_text",
    "parse_canonical_fact",
    "fact_chunk_id",
    "fact_variant_key",
    "fact_observation_id",
    "ttm_input_digest",
    "ttm_observation_id",
    "ReportedPeriodIdentity",
    "PeriodIdentityValidationError",
    "validate_fact_duration_record",
    "validate_derived_ttm_record",
    "ReportedPeriodIdentityRepository",
    "InMemoryReportedPeriodIdentityRepository",
    "requires_period_identity",
    "TtmInputGroupDiscovery",
    "discover_ttm_input_group",
    "PriorPeriodDiscovery",
    "discover_prior_comparable_periods",
    "group_disagreement_fields",
    "GroupPeriodIdentityStatus",
    "GroupPeriodIdentity",
    "assess_group_period_identity",
    "PeriodComparability",
    "compare_reported_periods",
    "annual_classes_comparable",
    "AnnualBasePolicy",
    "annual_base_policy",
]

SEC_XBRL_FILING_SOURCE_TYPE = "SEC_XBRL_FILING"

# Exact coverage (RFC §6.3.1). Instants, NET_DEBT and every other producer's observations are not covered.
_ANNUAL_FACT_METRIC_IDS = frozenset({"REVENUE", "DILUTED_SHARES_OUTSTANDING"})
_QUARTER_FACT_METRIC_IDS = frozenset({"REVENUE_QUARTERLY", "DILUTED_SHARES_OUTSTANDING_QUARTERLY"})
_YTD_FACT_METRIC_KINDS = {"REVENUE_YTD_HALF": "YTD_HALF", "REVENUE_YTD_THREE_QUARTER": "YTD_THREE_QUARTER"}
COVERED_FACT_METRIC_IDS = frozenset(_ANNUAL_FACT_METRIC_IDS | _QUARTER_FACT_METRIC_IDS | set(_YTD_FACT_METRIC_KINDS))
DERIVED_TTM_METRIC_ID = "REVENUE_TTM"
_TTM_INTERIM_METRIC_IDS = frozenset({"REVENUE_QUARTERLY", "REVENUE_YTD_HALF", "REVENUE_YTD_THREE_QUARTER"})

# V6: the concept families each covered metric may come from. These equal `market_data.REVENUE_CONCEPTS` and
# `market_data.DILUTED_SHARES_CONCEPTS` (pinned by a test); defined here so that validation does not depend
# on the network-fetching acquisition module.
_REVENUE_FAMILY = frozenset({("us-gaap", "Revenues"), ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax")})
_DILUTED_SHARES_FAMILY = frozenset({("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding")})
_METRIC_FAMILY = {
    "REVENUE": _REVENUE_FAMILY, "REVENUE_QUARTERLY": _REVENUE_FAMILY, "REVENUE_YTD_HALF": _REVENUE_FAMILY,
    "REVENUE_YTD_THREE_QUARTER": _REVENUE_FAMILY, "DILUTED_SHARES_OUTSTANDING": _DILUTED_SHARES_FAMILY,
    "DILUTED_SHARES_OUTSTANDING_QUARTERLY": _DILUTED_SHARES_FAMILY,
}

# The duration classifier (elapsed days = end - start). Every record names the rule version it was classified
# under, and S4 re-checks it under THAT version, so an older record keeps its original meaning.
# - Version "1": the rule enforced before and during stage 1 -- the windows approved in
#   docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md §4 plus S0b-6's YTD windows; ANNUAL is 364-366 elapsed days.
# - Version "2" (stage 2, RFC D1; owner implementation authorization 2026-10-12): identical except that ANNUAL
#   is exactly {363, 364, 365, 366, 370} elapsed days (52-week years, calendar years, 53-week years). Quarter and
#   YTD windows are unchanged. No annualization, rescaling or calendar inference.
# New records are classified under the current version, DURATION_CLASSIFICATION_RULE_VERSION.
DURATION_CLASSIFICATION_RULE_ID = "XBRL_ELAPSED_DAYS_PERIOD_KIND"
DURATION_CLASSIFICATION_RULE_VERSION = "2"
QUARTER_ELAPSED_DAYS = range(89, 93)
YTD_HALF_ELAPSED_DAYS = range(180, 184)
YTD_THREE_QUARTER_ELAPSED_DAYS = range(271, 276)
ANNUAL_ELAPSED_DAYS = range(364, 367)  # version 1
ANNUAL_ELAPSED_DAYS_V2 = frozenset({363, 364, 365, 366, 370})
_DURATION_RULES = {
    "1": (("QUARTER", QUARTER_ELAPSED_DAYS), ("YTD_HALF", YTD_HALF_ELAPSED_DAYS),
          ("YTD_THREE_QUARTER", YTD_THREE_QUARTER_ELAPSED_DAYS), ("ANNUAL", ANNUAL_ELAPSED_DAYS)),
    "2": (("QUARTER", QUARTER_ELAPSED_DAYS), ("YTD_HALF", YTD_HALF_ELAPSED_DAYS),
          ("YTD_THREE_QUARTER", YTD_THREE_QUARTER_ELAPSED_DAYS), ("ANNUAL", ANNUAL_ELAPSED_DAYS_V2)),
}

# The TTM construction rule. Version "1" is S0b-6 as merged (PR #19, unversioned in its ids). Version "2" is
# RFC D6: the derived-length guard, fail-closed agreement across all three input groups and input-derived ids.
TTM_CONSTRUCTION_RULE_ID = "S0B_TTM_CONSTRUCTION"
TTM_CONSTRUCTION_RULE_VERSION = "2"
TTM_DERIVED_ELAPSED_DAYS = frozenset({363, 364, 365, 366})

_CANONICAL_FACT_FIELDS = (
    "taxonomy", "concept", "unit", "start", "end", "accn", "form", "filed", "fy", "fp", "val_token", "val_token_origin",
)


class PeriodIdentityVariant(Enum):
    FACT_DURATION = "FACT_DURATION"
    DERIVED_TTM = "DERIVED_TTM"


class ReportedPeriodKind(Enum):
    QUARTER = "QUARTER"
    YTD_HALF = "YTD_HALF"
    YTD_THREE_QUARTER = "YTD_THREE_QUARTER"
    ANNUAL = "ANNUAL"
    TTM = "TTM"


class AnnualLengthClass(Enum):
    """Elapsed-day classes only (D5). A class says nothing about which fiscal calendar a filer follows."""

    ELAPSED_363 = "ELAPSED_363"
    ELAPSED_364_365 = "ELAPSED_364_365"
    ELAPSED_366 = "ELAPSED_366"
    ELAPSED_370 = "ELAPSED_370"


class NumericTokenOrigin(Enum):
    RAW_JSON_TOKEN = "RAW_JSON_TOKEN"
    PARSED_VALUE_CANONICALIZED = "PARSED_VALUE_CANONICALIZED"


class FactValueRefusal(Enum):
    STRING_VALUE = "STRING_VALUE"
    NON_NUMERIC_VALUE = "NON_NUMERIC_VALUE"
    NON_FINITE_VALUE = "NON_FINITE_VALUE"


_JSON_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
# The same grammar with its parts captured, for `canonical_decimal`; an exponent of more than nine digits is left
# to `decimal.Decimal`, as before.
_JSON_NUMBER_PARTS = re.compile(r"(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]{1,9}))?")


class JsonNumberToken:
    """The exact lexical text of one JSON numeric token (D2a). Constructed by the SEC response decoder's
    `parse_int`/`parse_float` hooks; a quoted string never becomes one. It is not a `str` subclass, so string
    handling can never mistake it for text. Immutable; `float()` gives `float(text)`."""

    __slots__ = ("_text",)

    def __init__(self, text: str) -> None:
        if type(text) is not str or _JSON_NUMBER.fullmatch(text) is None:
            raise ValueError(f"not a JSON number token: {text!r}")
        object.__setattr__(self, "_text", text)

    @property
    def text(self) -> str:
        return self._text

    def __float__(self) -> float:
        return float(self._text)

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError("JsonNumberToken is immutable")

    def __eq__(self, other: object) -> bool:
        return isinstance(other, JsonNumberToken) and other._text == self._text

    def __hash__(self) -> int:
        return hash(("JsonNumberToken", self._text))

    def __repr__(self) -> str:
        return f"JsonNumberToken({self._text!r})"


class JsonNonNumericConstant:
    """`NaN`, `Infinity` or `-Infinity` read by the decoder's `parse_constant` hook. It is never a float in a
    covered fact: such a value is refused (NON_FINITE_VALUE). `float()` reproduces the plain decoder's result so
    that instants, which are outside coverage, keep today's value handling."""

    __slots__ = ("_name",)

    def __init__(self, name: str) -> None:
        if name not in ("NaN", "Infinity", "-Infinity"):
            raise ValueError(f"not a JSON non-numeric constant: {name!r}")
        object.__setattr__(self, "_name", name)

    @property
    def name(self) -> str:
        return self._name

    def __float__(self) -> float:
        return float(self._name)

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError("JsonNonNumericConstant is immutable")

    def __eq__(self, other: object) -> bool:
        return isinstance(other, JsonNonNumericConstant) and other._name == self._name

    def __hash__(self) -> int:
        return hash(("JsonNonNumericConstant", self._name))

    def __repr__(self) -> str:
        return f"JsonNonNumericConstant({self._name!r})"


@dataclass(frozen=True)
class FactValueToken:
    text: str
    origin: NumericTokenOrigin
    value: float


def canonical_decimal(text: str) -> str:
    """The exact decimal value of a numeric literal in plain notation: no exponent, no trailing fractional
    zeros, `0` for any zero. `1e3`, `1000`, `1000.0` and `1000.00` all give `1000`. Computed from the digits
    directly, never through a rounding decimal context.

    JSON number text (every token the parser admits, and every `str` of an int or `repr` of a finite float) is read
    from its own characters, so the result does not depend on which `decimal` implementation the interpreter has.
    CPython built without libmpdec (as GitHub's Python 3.15 is) falls back to the pure-Python `decimal`, which
    converts digit strings through `int()` and so refuses coefficients longer than CPython's integer-string limit
    (4,300 digits by default). Any other numeric text (an exponent of more than nine digits, or syntax JSON does not
    allow, such as `+1`, `.5` or `1_0`) is read by `decimal.Decimal` exactly as before."""
    parts = _JSON_NUMBER_PARTS.fullmatch(text) if type(text) is str else None
    if parts is not None:
        sign_text, whole, fraction, exponent_text = parts.groups()
        fraction = fraction or ""
        digits = (whole + fraction).lstrip("0")
        if not digits:
            return "0"
        sign = sign_text == "-"
        exponent = int(exponent_text or "0") - len(fraction)
    else:
        number = decimal.Decimal(text)
        if not number.is_finite():
            raise ValueError(f"not a finite decimal: {text!r}")
        if number == 0:
            return "0"
        sign, digit_tuple, exponent = number.as_tuple()
        digits = "".join(str(d) for d in digit_tuple)
    coefficient = digits.rstrip("0")
    exponent += len(digits) - len(coefficient)
    if exponent >= 0:
        plain = coefficient + "0" * exponent
    else:
        point = len(coefficient) + exponent
        plain = coefficient[:point] + "." + coefficient[point:] if point > 0 else "0." + "0" * (-point) + coefficient
    return ("-" if sign else "") + plain


def fact_value_token(val: Any) -> Union[FactValueToken, FactValueRefusal]:
    """D2a's value rule for covered facts. `None` is the caller's existing malformed-fact skip and must not
    reach this function."""
    if isinstance(val, JsonNumberToken):
        value = float(val)
        if not math.isfinite(value):
            return FactValueRefusal.NON_FINITE_VALUE
        return FactValueToken(text=val.text, origin=NumericTokenOrigin.RAW_JSON_TOKEN, value=value)
    if isinstance(val, JsonNonNumericConstant):
        return FactValueRefusal.NON_FINITE_VALUE
    if isinstance(val, bool):
        return FactValueRefusal.NON_NUMERIC_VALUE
    if isinstance(val, int):
        try:
            value = float(val)
        except OverflowError:
            return FactValueRefusal.NON_FINITE_VALUE
        return FactValueToken(text=canonical_decimal(str(val)), origin=NumericTokenOrigin.PARSED_VALUE_CANONICALIZED,
                              value=value)
    if isinstance(val, float):
        if not math.isfinite(val):
            return FactValueRefusal.NON_FINITE_VALUE
        return FactValueToken(text=canonical_decimal(repr(val)), origin=NumericTokenOrigin.PARSED_VALUE_CANONICALIZED,
                              value=val)
    if isinstance(val, str):
        return FactValueRefusal.STRING_VALUE
    return FactValueRefusal.NON_NUMERIC_VALUE


def _parse_iso_date(value: Any) -> Optional[dt.date]:
    if type(value) is not str:
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def classify_elapsed_days(elapsed_days: int, *, rule_version: str = DURATION_CLASSIFICATION_RULE_VERSION) -> str:
    """"QUARTER", "YTD_HALF", "YTD_THREE_QUARTER", "ANNUAL" or "OTHER" under the named rule version. "OTHER"
    means "do not ingest", never a bucket to guess a meaning for. An unknown version raises."""
    for kind, window in _DURATION_RULES[rule_version]:
        if elapsed_days in window:
            return kind
    return "OTHER"


def annual_length_class(elapsed_days: int) -> Optional[AnnualLengthClass]:
    if elapsed_days == 363:
        return AnnualLengthClass.ELAPSED_363
    if elapsed_days in (364, 365):
        return AnnualLengthClass.ELAPSED_364_365
    if elapsed_days == 366:
        return AnnualLengthClass.ELAPSED_366
    if elapsed_days == 370:
        return AnnualLengthClass.ELAPSED_370
    return None


class _NonCanonical(ValueError):
    pass


def _canonical_json_value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, JsonNumberToken):
        return value.text
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise _NonCanonical(f"non-finite number {value!r}")
        return json.dumps(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    raise _NonCanonical(f"value of type {type(value).__name__} cannot be canonically encoded")


def canonical_fact_text(
    *, taxonomy: str, concept: str, unit: str, start: Any, end: Any, accn: Any, form: Any, filed: Any, fy: Any,
    fp: Any, val_token: str, val_token_origin: NumericTokenOrigin,
) -> str:
    """D2b: UTF-8 JSON with sorted keys and separators (",", ":"), holding exactly the twelve fields. `frame`
    is excluded: SEC reassigns frames as later filings arrive. A numeric token is written as the number it is
    (its exact text). Raises ValueError when a field cannot be canonically encoded."""
    fields = {
        "taxonomy": taxonomy, "concept": concept, "unit": unit, "start": start, "end": end, "accn": accn,
        "form": form, "filed": filed, "fy": fy, "fp": fp, "val_token": val_token,
        "val_token_origin": val_token_origin.value,
    }
    return "{" + ",".join(json.dumps(key) + ":" + _canonical_json_value(fields[key]) for key in sorted(fields)) + "}"


def parse_canonical_fact(text: str) -> Optional[dict]:
    """The canonical fact a chunk holds, or None when the text is not exactly one canonical fact."""
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    if not isinstance(parsed, dict) or set(parsed) != set(_CANONICAL_FACT_FIELDS):
        return None
    for key in ("taxonomy", "concept", "unit", "start", "end", "accn", "val_token", "val_token_origin"):
        if type(parsed[key]) is not str:
            return None
    return parsed


def fact_chunk_id(text: str) -> str:
    return "XBRL-FACT-" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def fact_variant_key(*, taxonomy: str, concept: str, unit: str, start: str, end: str, accn: str, val_token: str) -> str:
    """D2c: the variant key over the fact's identity and its canonical decimal value."""
    payload = {"taxonomy": taxonomy, "concept": concept, "unit": unit, "start": start, "end": end, "accn": accn,
               "value": canonical_decimal(val_token)}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def fact_observation_id(cik: int, metric_id: str, variant_key: str) -> str:
    return f"XBRL-{cik}-{metric_id}-V-{variant_key}"


def ttm_input_digest(*, fiscal_year: str, prior_comparable: str, current: str, rule_version: str) -> str:
    payload = {"fiscal_year": fiscal_year, "prior_comparable": prior_comparable, "current": current,
               "rule": f"{TTM_CONSTRUCTION_RULE_ID}/{rule_version}"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def ttm_observation_id(cik: int, digest: str) -> str:
    return f"XBRL-{cik}-{DERIVED_TTM_METRIC_ID}-V-{digest}"


def _period_end_datetime(period_end: dt.date) -> dt.datetime:
    return dt.datetime(period_end.year, period_end.month, period_end.day, tzinfo=dt.timezone.utc)


def _effective_at_date(effective_at: Any) -> Optional[dt.date]:
    """The period-end date an `effective_at` states, only when it is exactly 00:00 UTC (how the XBRL producer
    writes period ends). Anything else has no period end that can be read without guessing a timezone."""
    if not isinstance(effective_at, dt.datetime) or effective_at.utcoffset() is None:
        return None
    if effective_at.utcoffset() != dt.timedelta(0) or effective_at.time() != dt.time(0, 0):
        return None
    return effective_at.date()


@dataclass(frozen=True)
class ReportedPeriodIdentity:
    """One immutable, append-only period-identity record; at most one per observation (RFC §6.3.2).

    `publicly_available_at` always equals the observation's (RESEARCH_AS_OF visibility); `ingested_at` and
    `recorded_at` are when this system wrote the record (OPERATIONAL_REPLAY_AS_OF visibility). A DERIVED_TTM
    record carries no unit: its verified unit is reached only through its three typed inputs (T10)."""

    period_identity_id: str
    observation_id: str
    variant: PeriodIdentityVariant
    period_kind: ReportedPeriodKind
    period_start: dt.date
    period_end: dt.date
    elapsed_days: int
    annual_length_class: Optional[AnnualLengthClass]
    classification_rule_id: str
    classification_rule_version: str
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    source_chunk_id: Optional[str] = None
    source_content_hash: Optional[str] = None
    source_taxonomy: Optional[str] = None
    source_concept: Optional[str] = None
    source_unit: Optional[str] = None
    source_accession: Optional[str] = None
    ttm_fiscal_year_observation_id: Optional[str] = None
    ttm_prior_comparable_observation_id: Optional[str] = None
    ttm_current_observation_id: Optional[str] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at, recorded_at=self.recorded_at, publicly_available_at=self.publicly_available_at,
        )
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        if not isinstance(self.variant, PeriodIdentityVariant):
            raise ValueError(f"variant must be a PeriodIdentityVariant member, got {self.variant!r}")
        if not isinstance(self.period_kind, ReportedPeriodKind):
            raise ValueError(f"period_kind must be a ReportedPeriodKind member, got {self.period_kind!r}")
        if self.annual_length_class is not None and not isinstance(self.annual_length_class, AnnualLengthClass):
            raise ValueError(f"annual_length_class must be an AnnualLengthClass member or None, got {self.annual_length_class!r}")
        for name in ("period_start", "period_end"):
            if type(getattr(self, name)) is not dt.date:
                raise ValueError(f"{name} must be a date (not a datetime), got {getattr(self, name)!r}")
        if type(self.elapsed_days) is not int:
            raise ValueError(f"elapsed_days must be an int, got {self.elapsed_days!r}")
        for name in ("observation_id", "classification_rule_id", "classification_rule_version"):
            if type(getattr(self, name)) is not str or not getattr(self, name):
                raise ValueError(f"{name} must be a non-empty string")
        if self.period_identity_id != "PERIOD-" + self.observation_id:
            raise ValueError("period_identity_id must be 'PERIOD-' + observation_id")
        fact_fields = ("source_chunk_id", "source_content_hash", "source_taxonomy", "source_concept", "source_unit",
                       "source_accession")
        ttm_fields = ("ttm_fiscal_year_observation_id", "ttm_prior_comparable_observation_id",
                      "ttm_current_observation_id")
        if self.variant is PeriodIdentityVariant.FACT_DURATION:
            required, forbidden = fact_fields, ttm_fields
            if self.period_kind is ReportedPeriodKind.TTM:
                raise ValueError("a FACT_DURATION record cannot have period_kind TTM")
        else:
            required, forbidden = ttm_fields, fact_fields
            if self.period_kind is not ReportedPeriodKind.TTM:
                raise ValueError("a DERIVED_TTM record must have period_kind TTM")
        for name in required:
            if type(getattr(self, name)) is not str or not getattr(self, name):
                raise ValueError(f"{self.variant.value} requires {name}")
        for name in forbidden:
            if getattr(self, name) is not None:
                raise ValueError(f"{self.variant.value} must not carry {name}")
        needs_class = self.period_kind in (ReportedPeriodKind.ANNUAL, ReportedPeriodKind.TTM)
        if needs_class and self.annual_length_class is None:
            raise ValueError(f"annual_length_class is required for period_kind {self.period_kind.value}")
        if not needs_class and self.annual_length_class is not None:
            raise ValueError(f"annual_length_class must be None for period_kind {self.period_kind.value}")


class PeriodIdentityValidationError(ProvenanceError):
    """A record failed validation; nothing was written. `failures` names every failed check."""

    def __init__(self, observation_id: str, failures: tuple[str, ...]) -> None:
        self.observation_id = observation_id
        self.failures = failures
        super().__init__(f"period identity for {observation_id!r} failed validation: {'; '.join(failures)}")


def _routing_kind(metric_id: str) -> Optional[str]:
    if metric_id in _ANNUAL_FACT_METRIC_IDS:
        return "ANNUAL"
    if metric_id in _QUARTER_FACT_METRIC_IDS:
        return "QUARTER"
    return _YTD_FACT_METRIC_KINDS.get(metric_id)


def validate_fact_duration_record(
    record: ReportedPeriodIdentity, *, observation: Optional[MetricObservation], chunk: Optional[SourceChunk],
    document: Optional[SourceDocument],
) -> tuple[str, ...]:
    """S1-S7 and V1-V6 for a FACT_DURATION record (RFC §6.3.3). Pure: the caller supplies the observation, the
    chunk the record names and the observation's source document. Returns every failure; empty means valid."""
    failures: list[str] = []
    if record.variant is not PeriodIdentityVariant.FACT_DURATION:
        return ("S1: the record is not a FACT_DURATION record",)
    # S1
    if observation is None:
        return (f"S1: observation {record.observation_id!r} does not exist",)
    if observation.observation_id != record.observation_id:
        return ("S1: the supplied observation is not the record's observation",)
    if observation.category is not MetricValueCategory.FACT:
        failures.append(f"S1: observation category is {observation.category.value}, not FACT")
    if observation.metric_id not in COVERED_FACT_METRIC_IDS:
        failures.append(f"S1: metric {observation.metric_id!r} is not covered (instants, NET_DEBT and other metrics never "
                        "carry a period identity)")
    # S2, S3
    end_date = _effective_at_date(observation.effective_at)
    if end_date is None or end_date != record.period_end:
        failures.append(f"S2: period_end {record.period_end} is not the observation's effective_at date "
                        f"({observation.effective_at!r})")
    if not record.period_start < record.period_end:
        failures.append("S2: period_start is not before period_end")
    elapsed = (record.period_end - record.period_start).days
    if record.elapsed_days != elapsed:
        failures.append(f"S3: elapsed_days {record.elapsed_days} != end - start ({elapsed})")
    # S4
    kind_name: Optional[str] = None
    if record.classification_rule_id != DURATION_CLASSIFICATION_RULE_ID or record.classification_rule_version not in _DURATION_RULES:
        failures.append(f"S4: unknown classification rule {record.classification_rule_id}/{record.classification_rule_version}")
    else:
        kind_name = classify_elapsed_days(elapsed, rule_version=record.classification_rule_version)
        if kind_name == "OTHER":
            failures.append(f"S4: {elapsed} elapsed days classify as OTHER under rule version "
                            f"{record.classification_rule_version}; no record exists for an unclassified span")
        elif record.period_kind.value != kind_name:
            failures.append(f"S4: period_kind {record.period_kind.value} != the classifier's {kind_name}")
    # S5
    routed = _routing_kind(observation.metric_id)
    if routed is not None and record.period_kind.value != routed:
        failures.append(f"S5: metric {observation.metric_id!r} routes to {routed}, not {record.period_kind.value}")
    # S6
    if record.period_kind is ReportedPeriodKind.ANNUAL:
        expected_class = annual_length_class(elapsed)
        if expected_class is None or record.annual_length_class is not expected_class:
            failures.append(f"S6: annual_length_class {record.annual_length_class} is inconsistent with {elapsed} elapsed days")
    elif record.annual_length_class is not None:
        failures.append("S6: only ANNUAL records carry an annual_length_class")
    # S7
    if record.publicly_available_at != observation.publicly_available_at:
        failures.append("S7: publicly_available_at differs from the observation's")
    if record.recorded_at < observation.recorded_at or record.ingested_at < observation.ingested_at:
        failures.append("S7: the record was ingested or recorded before its observation")
    if chunk is not None and (record.recorded_at < chunk.recorded_at or record.ingested_at < chunk.ingested_at):
        failures.append("S7: the record was ingested or recorded before its chunk")
    # V1
    if observation.source_chunk_id is None or observation.source_content_hash is None:
        failures.append("V1: the observation is not bound to a source chunk")
    if record.source_chunk_id != observation.source_chunk_id or record.source_content_hash != observation.source_content_hash:
        failures.append("V1: the record's chunk id or hash differs from the observation's")
    if chunk is None:
        failures.append(f"V1: chunk {record.source_chunk_id!r} does not exist")
        return tuple(failures)
    if chunk.chunk_id != record.source_chunk_id or chunk.content_hash != record.source_content_hash:
        failures.append("V1: the chunk is not the one the record names")
    if chunk.chunk_id != fact_chunk_id(chunk.raw_text.text):
        failures.append("V1: the chunk id is not derived from its canonical fact text")
    # V2
    if chunk.document_version_id != observation.source_id:
        failures.append("V2: the chunk belongs to another document")
    if document is None or document.document_version_id != observation.source_id:
        failures.append("V2: the observation's source document does not exist")
    elif document.source_type != SEC_XBRL_FILING_SOURCE_TYPE:
        failures.append(f"V2: source type {document.source_type!r} is not {SEC_XBRL_FILING_SOURCE_TYPE}")
    # V3
    fact = parse_canonical_fact(chunk.raw_text.text)
    if fact is None:
        failures.append("V3: the chunk does not hold exactly one canonical fact")
        return tuple(failures)
    expected = {"start": record.period_start.isoformat(), "end": record.period_end.isoformat(),
                "taxonomy": record.source_taxonomy, "concept": record.source_concept, "unit": record.source_unit,
                "accn": record.source_accession}
    for key, value in expected.items():
        if fact[key] != value:
            failures.append(f"V3: the canonical fact's {key} {fact[key]!r} != the record's {value!r}")
    if fact["val_token_origin"] not in {o.value for o in NumericTokenOrigin}:
        failures.append(f"V3: unknown val_token_origin {fact['val_token_origin']!r}")
    # V4
    try:
        token_value = float(fact["val_token"])
        decimal_text = canonical_decimal(fact["val_token"])
    except (ValueError, decimal.InvalidOperation):
        failures.append(f"V4: val_token {fact['val_token']!r} is not a finite number")
        return tuple(failures)
    if not math.isfinite(token_value) or token_value != observation.reported_value:
        failures.append(f"V4: float(val_token) {token_value!r} != reported_value {observation.reported_value!r}")
    # V5: the observation-id component is compared by recomputation, never parsed for meaning.
    key = fact_variant_key(taxonomy=fact["taxonomy"], concept=fact["concept"], unit=fact["unit"], start=fact["start"],
                           end=fact["end"], accn=fact["accn"], val_token=decimal_text)
    if not (observation.observation_id.startswith("XBRL-")
            and observation.observation_id.endswith(f"-{observation.metric_id}-V-{key}")):
        failures.append("V5: the variant key recomputed from the chunk does not match the observation's")
    # V6
    if (fact["taxonomy"], fact["concept"]) not in _METRIC_FAMILY.get(observation.metric_id, frozenset()):
        failures.append(f"V6: concept {fact['taxonomy']}:{fact['concept']} is not in metric {observation.metric_id!r}'s family")
    return tuple(failures)


@dataclass(frozen=True)
class TtmInputGroupDiscovery:
    """One TTM input group under the shared fail-closed discovery rule (RFC §6.6). `members` have a usable
    identity with the TTM's concept; `unresolved_observation_ids` are scoped observations with neither a usable
    identity nor validated source information ruling them out. Any unresolved observation refuses."""

    role: str
    metric_id: str
    period_end: dt.date
    members: tuple[tuple[MetricObservation, ReportedPeriodIdentity], ...]
    unresolved_observation_ids: tuple[str, ...]
    ruled_out_observation_ids: tuple[str, ...]


def _verified_chunk_fact(observation: MetricObservation, chunks: Optional[SourceChunkRepository]) -> Optional[dict]:
    """The canonical fact of the observation's bound chunk, only when the chunk verifies against the observation
    (same document, same hash, id derived from its text) and holds exactly one canonical fact: validated source
    information, never read from an identifier."""
    if chunks is None or observation.source_chunk_id is None or observation.source_content_hash is None:
        return None
    chunk = chunks.get(observation.source_chunk_id)
    if chunk is None or chunk.content_hash != observation.source_content_hash:
        return None
    if chunk.document_version_id != observation.source_id or chunk.chunk_id != fact_chunk_id(chunk.raw_text.text):
        return None
    return parse_canonical_fact(chunk.raw_text.text)


def _scoped_observations(metric_observations: MetricObservationRepository, metric_id: str, company_id: str,
                         as_of: dt.datetime, mode: AsOfMode) -> tuple[MetricObservation, ...]:
    """The metric repository's existing point-in-time query for `mode`: the shared resolver decides visibility."""
    if mode is AsOfMode.RESEARCH:
        return metric_observations.research_as_of(metric_id, company_id, as_of)
    if mode is AsOfMode.OPERATIONAL_REPLAY:
        return metric_observations.operational_replay_as_of(metric_id, company_id, as_of)
    raise ValueError(f"unknown AsOfMode: {mode!r}")  # pragma: no cover - exhaustive enum


def discover_ttm_input_group(
    *, role: str, metric_id: str, company_id: str, period_end: dt.date, concept: tuple[str, str], as_of: dt.datetime,
    mode: AsOfMode, metric_observations: MetricObservationRepository,
    period_identities: Optional["ReportedPeriodIdentityRepository"], documents: Optional[SourceDocumentRepository],
    chunks: Optional[SourceChunkRepository],
) -> TtmInputGroupDiscovery:
    """Step 1 scopes from typed fields only, through the metric repository's existing point-in-time query for
    `mode` (so the shared resolver decides visibility): company, role metric, FACT, governed, `effective_at`
    equal to the role's period end. Nothing in that step depends on identity records. Step 2 classifies each
    scoped observation as a member, ruled out (validated source information shows another concept) or
    unresolved. Concept, unit and start are never inferred from identifiers."""
    scoped = _scoped_observations(metric_observations, metric_id, company_id, as_of, mode)
    members: list[tuple[MetricObservation, ReportedPeriodIdentity]] = []
    unresolved: list[str] = []
    ruled_out: list[str] = []
    for observation in scoped:
        if observation.category is not MetricValueCategory.FACT or not requires_period_identity(observation, documents):
            continue
        if _effective_at_date(observation.effective_at) != period_end:
            continue
        record = period_identities.get(observation.observation_id, as_of, mode) if period_identities is not None else None
        if record is not None and record.variant is PeriodIdentityVariant.FACT_DURATION:
            if (record.source_taxonomy, record.source_concept) == tuple(concept):
                members.append((observation, record))
            else:
                ruled_out.append(observation.observation_id)
            continue
        chunk_fact = _verified_chunk_fact(observation, chunks)
        if chunk_fact is not None and (chunk_fact["taxonomy"], chunk_fact["concept"]) != tuple(concept):
            ruled_out.append(observation.observation_id)
        else:
            unresolved.append(observation.observation_id)
    return TtmInputGroupDiscovery(
        role=role, metric_id=metric_id, period_end=period_end,
        members=tuple(sorted(members, key=lambda m: m[0].observation_id)),
        unresolved_observation_ids=tuple(sorted(unresolved)), ruled_out_observation_ids=tuple(sorted(ruled_out)),
    )


@dataclass(frozen=True)
class PriorPeriodDiscovery:
    """The fail-closed choice of a TTM's prior comparable period end (owner clarification of D6, 2026-10-11).
    `period_ends` are the distinct ends of eligible candidates with a usable identity; `incomplete_observation_ids`
    are candidates that could be the prior comparable period but have no usable identity. Any incomplete candidate
    refuses: it cannot disappear before the end is chosen."""

    metric_id: str
    fiscal_year_start: dt.date
    period_ends: tuple[dt.date, ...]
    incomplete_observation_ids: tuple[str, ...]
    ruled_out_observation_ids: tuple[str, ...]


def discover_prior_comparable_periods(
    *, metric_id: str, company_id: str, fiscal_year_start: dt.date, concept: tuple[str, str], as_of: dt.datetime,
    mode: AsOfMode, metric_observations: MetricObservationRepository,
    period_identities: Optional["ReportedPeriodIdentityRepository"], documents: Optional[SourceDocumentRepository],
    chunks: Optional[SourceChunkRepository], rule_version: str = DURATION_CLASSIFICATION_RULE_VERSION,
) -> PriorPeriodDiscovery:
    """Owner clarification of D6 (2026-10-11): the scope is the role metric's visible, governed FACT observations
    for the company, read through the metric repository's existing point-in-time query for `mode`. Each one is:
    - eligible, when its usable identity shows the TTM's concept and a start equal to the fiscal-year start (its
      end is a candidate end);
    - ruled out, when its usable identity, or else its verified bound chunk, shows another concept or another
      start; or, with neither, when its period end lies outside every end an eligible period could have under the
      approved duration window for the metric's kind (so it cannot start at the fiscal-year start);
    - incomplete, otherwise.
    Start and concept come only from verified records or chunks, never from identifiers."""
    kind = _routing_kind(metric_id)
    if kind not in ("QUARTER", "YTD_HALF", "YTD_THREE_QUARTER"):
        raise ValueError(f"{metric_id!r} is not a TTM prior-period metric")
    window = dict(_DURATION_RULES[rule_version])[kind]
    possible_ends = {fiscal_year_start + dt.timedelta(days=days) for days in window}
    ends: set[dt.date] = set()
    incomplete: list[str] = []
    ruled_out: list[str] = []
    for observation in _scoped_observations(metric_observations, metric_id, company_id, as_of, mode):
        if observation.category is not MetricValueCategory.FACT or not requires_period_identity(observation, documents):
            continue
        record = period_identities.get(observation.observation_id, as_of, mode) if period_identities is not None else None
        if record is not None and record.variant is PeriodIdentityVariant.FACT_DURATION:
            if (record.source_taxonomy, record.source_concept) != tuple(concept) or record.period_start != fiscal_year_start:
                ruled_out.append(observation.observation_id)
            else:
                ends.add(record.period_end)
            continue
        chunk_fact = _verified_chunk_fact(observation, chunks)
        if chunk_fact is not None:
            if (chunk_fact["taxonomy"], chunk_fact["concept"]) != tuple(concept) or chunk_fact["start"] != fiscal_year_start.isoformat():
                ruled_out.append(observation.observation_id)
            else:
                incomplete.append(observation.observation_id)
            continue
        end = _effective_at_date(observation.effective_at)
        if end is not None and end not in possible_ends:
            ruled_out.append(observation.observation_id)
        else:
            incomplete.append(observation.observation_id)
    return PriorPeriodDiscovery(
        metric_id=metric_id, fiscal_year_start=fiscal_year_start, period_ends=tuple(sorted(ends)),
        incomplete_observation_ids=tuple(sorted(incomplete)), ruled_out_observation_ids=tuple(sorted(ruled_out)),
    )


def group_disagreement_fields(members: tuple[tuple[MetricObservation, ReportedPeriodIdentity], ...]) -> tuple[str, ...]:
    """The fields on which a group's members disagree: `period_start`, `period_end`, `source_unit`,
    `reported_value` (in that order). Empty means every member agrees."""
    differing = []
    for name, getter in (
        ("period_start", lambda m: m[1].period_start), ("period_end", lambda m: m[1].period_end),
        ("source_unit", lambda m: m[1].source_unit), ("reported_value", lambda m: m[0].reported_value),
    ):
        if len({getter(m) for m in members}) > 1:
            differing.append(name)
    return tuple(differing)


def validate_derived_ttm_record(
    record: ReportedPeriodIdentity, *, observation: Optional[MetricObservation],
    metric_observations: MetricObservationRepository, period_identities: "ReportedPeriodIdentityRepository",
    documents: Optional[SourceDocumentRepository], chunks: Optional[SourceChunkRepository],
) -> tuple[str, ...]:
    """T1-T12 for a DERIVED_TTM record (RFC §6.3.3), from typed inputs only; formula text is never read. T5 and
    T11 read the repositories under RESEARCH_AS_OF at the TTM's `publicly_available_at`."""
    failures: list[str] = []
    if record.variant is not PeriodIdentityVariant.DERIVED_TTM:
        return ("T1: the record is not a DERIVED_TTM record",)
    # T1
    if observation is None:
        return (f"T1: observation {record.observation_id!r} does not exist",)
    if observation.observation_id != record.observation_id:
        return ("T1: the supplied observation is not the record's observation",)
    if (observation.category is not MetricValueCategory.DERIVED or observation.metric_id != DERIVED_TTM_METRIC_ID
            or observation.derivation is None):
        return ("T1: the observation is not a DERIVED REVENUE_TTM observation with a derivation",)
    # T2
    roles = {"fiscal_year": record.ttm_fiscal_year_observation_id,
             "prior_comparable": record.ttm_prior_comparable_observation_id,
             "current": record.ttm_current_observation_id}
    derivation_ids = tuple(observation.derivation.input_observation_ids)
    if len(set(roles.values())) != 3:
        failures.append("T2: the three role ids are not distinct")
    if len(derivation_ids) != 3 or set(derivation_ids) != set(roles.values()):
        failures.append("T2: the role ids are not exactly the derivation's three inputs")
    inputs = {role: metric_observations.get(oid) for role, oid in roles.items()}
    missing = [role for role, o in inputs.items() if o is None]
    if missing:
        failures.append(f"T5: input observation(s) for {missing} do not exist")
        return tuple(failures)
    fy, prior, current = inputs["fiscal_year"], inputs["prior_comparable"], inputs["current"]
    # T3
    if any(o.company_id != observation.company_id for o in inputs.values()):
        failures.append("T3: an input belongs to another company")
    # T4
    if any(o.category is not MetricValueCategory.FACT for o in inputs.values()):
        failures.append("T4: an input is not FACT")
    if fy.metric_id != "REVENUE":
        failures.append(f"T4: the fiscal-year input's metric is {fy.metric_id!r}, not REVENUE")
    if prior.metric_id != current.metric_id or current.metric_id not in _TTM_INTERIM_METRIC_IDS:
        failures.append(f"T4: prior and current metrics ({prior.metric_id!r}, {current.metric_id!r}) are not one quarter "
                        "or year-to-date metric")
    # T5: each input's verified record visible at the TTM's availability (RESEARCH_AS_OF) and recorded no later
    # than the TTM OBSERVATION's own recorded_at (OPERATIONAL_REPLAY_AS_OF; owner clarification, 2026-10-11). The
    # companion record's later writing time never makes an input identity count as earlier.
    records = {role: period_identities.get(o.observation_id, observation.publicly_available_at, AsOfMode.RESEARCH)
               for role, o in inputs.items()}
    not_usable = [role for role, r in records.items()
                  if r is None or r.variant is not PeriodIdentityVariant.FACT_DURATION
                  or r.recorded_at > observation.recorded_at]
    if not_usable:
        failures.append(f"T5: input(s) {not_usable} have no verified record visible at the TTM's availability and "
                        "recorded no later than the TTM observation's own recorded_at")
        return tuple(failures)
    fy_r, prior_r, current_r = records["fiscal_year"], records["prior_comparable"], records["current"]
    if fy_r.period_kind is not ReportedPeriodKind.ANNUAL:
        failures.append("T4: the fiscal-year input's record is not ANNUAL")
    if prior_r.period_kind is not current_r.period_kind or current_r.period_kind not in (
            ReportedPeriodKind.QUARTER, ReportedPeriodKind.YTD_HALF, ReportedPeriodKind.YTD_THREE_QUARTER):
        failures.append("T4: prior and current records are not one equal quarter or year-to-date kind")
    # T6
    if prior_r.period_start != fy_r.period_start:
        failures.append("T6: the prior comparable period does not start when the fiscal year starts")
    if current_r.period_start != fy_r.period_end + dt.timedelta(days=1):
        failures.append("T6: the current period does not start the day after the fiscal year ends")
    # T7: the kind comes from the variant; the duration classifier is never applied to a derived span.
    derived_start = prior_r.period_end + dt.timedelta(days=1)
    elapsed = (current_r.period_end - derived_start).days
    if record.period_start != derived_start or record.period_end != current_r.period_end:
        failures.append("T7: the derived dates are not (prior end + 1 day, current end)")
    if _effective_at_date(observation.effective_at) != record.period_end:
        failures.append("T7: period_end is not the observation's effective_at date")
    if record.elapsed_days != (record.period_end - record.period_start).days:
        failures.append("T7: elapsed_days != end - start")
    if elapsed not in TTM_DERIVED_ELAPSED_DAYS:
        failures.append(f"T7: derived span of {elapsed} elapsed days is outside 363-366")
    elif record.annual_length_class is not annual_length_class(elapsed):
        failures.append("T7: annual_length_class is inconsistent with the derived elapsed days")
    if (record.classification_rule_id != TTM_CONSTRUCTION_RULE_ID
            or record.classification_rule_version != TTM_CONSTRUCTION_RULE_VERSION):
        failures.append(f"T7: rule {record.classification_rule_id}/{record.classification_rule_version} is not "
                        f"{TTM_CONSTRUCTION_RULE_ID}/{TTM_CONSTRUCTION_RULE_VERSION}")
    # T8
    if observation.reported_value != fy.reported_value - prior.reported_value + current.reported_value:
        failures.append("T8: reported_value != fiscal year - prior + current")
    # T9
    if observation.publicly_available_at != max(o.publicly_available_at for o in inputs.values()):
        failures.append("T9: publicly_available_at is not the latest input availability")
    if record.publicly_available_at != observation.publicly_available_at:
        failures.append("T9: the record's publicly_available_at differs from the observation's")
    if record.recorded_at < observation.recorded_at or record.ingested_at < observation.ingested_at:
        failures.append("T9: the record was ingested or recorded before its observation")
    # T10
    if len({r.source_unit for r in records.values()}) != 1:
        failures.append("T10: the inputs' units differ")
    concepts = {(r.source_taxonomy, r.source_concept) for r in records.values()}
    if len(concepts) != 1:
        failures.append("T10: the inputs' concepts differ")
    # T11: fail-closed group agreement, under RESEARCH_AS_OF at the TTM's availability. The prior comparable
    # period's end must itself be established fail-closed (owner clarification of D6, 2026-10-11).
    if len(concepts) == 1:
        (concept,) = concepts
        if prior.metric_id in _TTM_INTERIM_METRIC_IDS:
            prior_periods = discover_prior_comparable_periods(
                metric_id=prior.metric_id, company_id=observation.company_id, fiscal_year_start=fy_r.period_start,
                concept=concept, as_of=observation.publicly_available_at, mode=AsOfMode.RESEARCH,
                metric_observations=metric_observations, period_identities=period_identities, documents=documents,
                chunks=chunks,
            )
            if prior_periods.incomplete_observation_ids:
                failures.append(f"T11: the prior comparable period cannot be chosen: observation(s) "
                                f"{list(prior_periods.incomplete_observation_ids)} could be it but have no usable identity")
            if prior_periods.period_ends != (prior_r.period_end,):
                failures.append(f"T11: the prior comparable period end is not uniquely {prior_r.period_end.isoformat()}: "
                                f"{[e.isoformat() for e in prior_periods.period_ends]}")
        for role, (metric_id, end, selected) in {
            "fiscal_year": ("REVENUE", fy_r.period_end, fy),
            "prior_comparable": (prior.metric_id, prior_r.period_end, prior),
            "current": (current.metric_id, current_r.period_end, current),
        }.items():
            group = discover_ttm_input_group(
                role=role, metric_id=metric_id, company_id=observation.company_id, period_end=end, concept=concept,
                as_of=observation.publicly_available_at, mode=AsOfMode.RESEARCH, metric_observations=metric_observations,
                period_identities=period_identities, documents=documents, chunks=chunks,
            )
            if group.unresolved_observation_ids:
                failures.append(f"T11: role {role} has scoped observation(s) without usable identity "
                                f"{list(group.unresolved_observation_ids)}")
            if selected.observation_id not in {m[0].observation_id for m in group.members}:
                failures.append(f"T11: the selected {role} input is not a member of its own group")
            differing = group_disagreement_fields(group.members)
            if differing:
                failures.append(f"T11: role {role} group disagrees on {list(differing)} "
                                f"{[m[0].observation_id for m in group.members]}")
    # T12: compared by recomputation, never parsed for meaning.
    digest = ttm_input_digest(fiscal_year=fy.observation_id, prior_comparable=prior.observation_id,
                              current=current.observation_id, rule_version=record.classification_rule_version)
    if not (observation.observation_id.startswith("XBRL-")
            and observation.observation_id.endswith(f"-{DERIVED_TTM_METRIC_ID}-V-{digest}")):
        failures.append("T12: observation_id is not the input-derived TTM id")
    return tuple(failures)


class ReportedPeriodIdentityRepository(ABC):
    @abstractmethod
    def add(self, record: ReportedPeriodIdentity) -> None:
        """Full validation, then an append. Re-adding identical content is a no-op; different content for an
        existing observation is rejected and never overwrites. On any failure nothing is written."""

    @abstractmethod
    def get(self, observation_id: str, as_of: dt.datetime, mode: AsOfMode) -> Optional[ReportedPeriodIdentity]:
        """The observation's record only when visible under `mode` at `as_of`: RESEARCH_AS_OF by
        `publicly_available_at`, OPERATIONAL_REPLAY_AS_OF by the record's own `recorded_at`."""

    @abstractmethod
    def get_exact(self, observation_id: str) -> Optional[ReportedPeriodIdentity]:
        """Atemporal lookup, for the producer's idempotency and verified-attach checks only. Consumers must use
        `get()`: a record that is not visible in the evaluation's mode is not a usable identity."""


class InMemoryReportedPeriodIdentityRepository(ReportedPeriodIdentityRepository):
    """Validates against the SAME document, chunk and metric repositories the observations were validated
    against."""

    def __init__(
        self, *, documents: SourceDocumentRepository, chunks: SourceChunkRepository,
        metric_observations: MetricObservationRepository,
    ) -> None:
        self._documents = documents
        self._chunks = chunks
        self._metric_observations = metric_observations
        self._by_observation_id: dict[str, ReportedPeriodIdentity] = {}

    def add(self, record: ReportedPeriodIdentity) -> None:
        if not isinstance(record, ReportedPeriodIdentity):
            raise TypeError(f"expected a ReportedPeriodIdentity, got {type(record).__name__}")
        existing = self._by_observation_id.get(record.observation_id)
        if existing is not None:
            if existing == record:
                return
            raise ProvenanceError(
                f"observation {record.observation_id!r} already has a period identity with different content; "
                "records are append-only and never overwritten"
            )
        observation = self._metric_observations.get(record.observation_id)
        if record.variant is PeriodIdentityVariant.FACT_DURATION:
            chunk = self._chunks.get(record.source_chunk_id) if record.source_chunk_id else None
            document = self._documents.get_version(observation.source_id) if observation and observation.source_id else None
            failures = validate_fact_duration_record(record, observation=observation, chunk=chunk, document=document)
        else:
            failures = validate_derived_ttm_record(
                record, observation=observation, metric_observations=self._metric_observations, period_identities=self,
                documents=self._documents, chunks=self._chunks,
            )
        if failures:
            raise PeriodIdentityValidationError(record.observation_id, failures)
        self._by_observation_id[record.observation_id] = record

    def get(self, observation_id: str, as_of: dt.datetime, mode: AsOfMode) -> Optional[ReportedPeriodIdentity]:
        require_timezone_aware("as_of", as_of)
        record = self._by_observation_id.get(observation_id)
        if record is None or timestamp_for_mode(record, mode) > as_of:
            return None
        return record

    def get_exact(self, observation_id: str) -> Optional[ReportedPeriodIdentity]:
        return self._by_observation_id.get(observation_id)


def requires_period_identity(observation: MetricObservation, documents: Optional[SourceDocumentRepository]) -> bool:
    """The governed predicate (RFC §6.4), from typed fields only. Without a documents repository, or when the
    observation's document cannot be found, a covered-metric FACT cannot be shown to be non-governed, so it is
    treated as governed (fail closed)."""
    if observation.category is MetricValueCategory.DERIVED:
        return observation.metric_id == DERIVED_TTM_METRIC_ID
    if observation.category is not MetricValueCategory.FACT or observation.metric_id not in COVERED_FACT_METRIC_IDS:
        return False
    if documents is None or observation.source_id is None:
        return True
    document = documents.get_version(observation.source_id)
    return document is None or document.source_type == SEC_XBRL_FILING_SOURCE_TYPE


class GroupPeriodIdentityStatus(Enum):
    """How one same-period group of observations stands with respect to period identity (consumer side)."""

    NOT_GOVERNED = "NOT_GOVERNED"
    CONSISTENT = "CONSISTENT"
    PERIOD_IDENTITY_MISSING = "PERIOD_IDENTITY_MISSING"
    MIXED_PERIOD_IDENTITY_GOVERNANCE = "MIXED_PERIOD_IDENTITY_GOVERNANCE"
    INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD = "INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD"
    TTM_COMPARISON_NOT_APPROVED = "TTM_COMPARISON_NOT_APPROVED"


@dataclass(frozen=True)
class GroupPeriodIdentity:
    status: GroupPeriodIdentityStatus
    identity: Optional[ReportedPeriodIdentity]
    affected_observation_ids: tuple[str, ...]
    differing_fields: tuple[str, ...] = ()


def assess_group_period_identity(
    group: list[MetricObservation], *, documents: Optional[SourceDocumentRepository],
    period_identities: Optional[ReportedPeriodIdentityRepository], as_of: dt.datetime, mode: AsOfMode,
) -> GroupPeriodIdentity:
    """Engine-side identity for one same-period group (D4). A missing repository, or no visible verified
    record, is MISSING; there is no both-missing match. `identity` is set only when CONSISTENT: every member
    is governed and verified, and all agree on period_start, period_end, period_kind and source_unit."""
    ids = tuple(sorted(o.observation_id for o in group))
    governed = [o for o in group if requires_period_identity(o, documents)]
    if not governed:
        return GroupPeriodIdentity(GroupPeriodIdentityStatus.NOT_GOVERNED, None, ())
    ttms = [o for o in governed if o.category is MetricValueCategory.DERIVED]
    if ttms:
        return GroupPeriodIdentity(GroupPeriodIdentityStatus.TTM_COMPARISON_NOT_APPROVED, None,
                                   tuple(sorted(o.observation_id for o in ttms)))
    if len(governed) != len(group):
        return GroupPeriodIdentity(GroupPeriodIdentityStatus.MIXED_PERIOD_IDENTITY_GOVERNANCE, None, ids)
    records = {
        o.observation_id: (period_identities.get(o.observation_id, as_of, mode) if period_identities is not None else None)
        for o in governed
    }
    missing = tuple(sorted(oid for oid, r in records.items()
                           if r is None or r.variant is not PeriodIdentityVariant.FACT_DURATION))
    if missing:
        return GroupPeriodIdentity(GroupPeriodIdentityStatus.PERIOD_IDENTITY_MISSING, None, missing)
    differing = tuple(
        name for name in ("period_start", "period_end", "period_kind", "source_unit")
        if len({getattr(r, name) for r in records.values()}) > 1
    )
    if differing:
        return GroupPeriodIdentity(GroupPeriodIdentityStatus.INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD, None, ids,
                                   differing)
    return GroupPeriodIdentity(GroupPeriodIdentityStatus.CONSISTENT, records[ids[0]], ids)


class PeriodComparability(Enum):
    COMPARABLE = "COMPARABLE"
    NOT_COMPARABLE = "NOT_COMPARABLE"
    UNKNOWN = "UNKNOWN"


_COMPARABLE_ANNUAL_CLASSES = frozenset({
    (AnnualLengthClass.ELAPSED_363, AnnualLengthClass.ELAPSED_363),
    (AnnualLengthClass.ELAPSED_364_365, AnnualLengthClass.ELAPSED_364_365),
    (AnnualLengthClass.ELAPSED_370, AnnualLengthClass.ELAPSED_370),
})


def annual_classes_comparable(current: AnnualLengthClass, prior: AnnualLengthClass) -> bool:
    """The D5 matrix (owner-adopted): COMPARABLE only for 363<->363, 364/365<->364/365 and 370<->370. Every
    comparison involving ELAPSED_366 is NOT_COMPARABLE, including 366<->366."""
    return (current, prior) in _COMPARABLE_ANNUAL_CLASSES


def compare_reported_periods(current: ReportedPeriodIdentity, prior: ReportedPeriodIdentity) -> tuple[PeriodComparability, str]:
    """Across periods (D4/D5): TTMs are never compared (no TTM comparison rule is approved); kind and unit must
    be equal; ANNUAL FACT records follow the matrix. Returns the status and a reason name."""
    if PeriodIdentityVariant.DERIVED_TTM in (current.variant, prior.variant):
        return PeriodComparability.UNKNOWN, "TTM_COMPARISON_NOT_APPROVED"
    if current.period_kind is not prior.period_kind:
        return PeriodComparability.NOT_COMPARABLE, "PERIOD_KIND_MISMATCH"
    if current.source_unit != prior.source_unit:
        return PeriodComparability.NOT_COMPARABLE, "UNIT_MISMATCH"
    if current.period_kind is ReportedPeriodKind.ANNUAL and not annual_classes_comparable(
            current.annual_length_class, prior.annual_length_class):
        return PeriodComparability.NOT_COMPARABLE, "ANNUAL_LENGTH_CLASS_NOT_COMPARABLE"
    return PeriodComparability.COMPARABLE, "MATCH"


class AnnualBasePolicy(Enum):
    CONSUMABLE = "CONSUMABLE"
    REFUSED = "REFUSED"


def annual_base_policy(length_class: AnnualLengthClass) -> AnnualBasePolicy:
    """The reverse-DCF base policy (D5, owner-approved). 363, 364/365 and 366 are consumable (366 keeps its
    treatment); a 370-day (53-week) base is refused. The 363 and 370 entries became reachable with
    classification rule version 2 (stage 2)."""
    if length_class is AnnualLengthClass.ELAPSED_370:
        return AnnualBasePolicy.REFUSED
    return AnnualBasePolicy.CONSUMABLE
