"""N2: preserved debt and cash component variants, exact comparison of reported values, and valuation float
fidelity. Owner approval 2026-10-13 of `docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md` Revision 5 (§11):
N2-A to N2-I as approved, with cash policy A and N2-ALT-8 at evaluation time only.

Shared by the SEC XBRL producer (`point_in_time.market_data`: P0, under OPERATIONAL_REPLAY_AS_OF) and the reverse
DCF (`expectations.reverse_dcf`: C1 and N1b, under RESEARCH_AS_OF), so both apply one definition. Pure: no network
access and no writes. `verify_instant_variant` only reads the chunk store it is given, so the reverse DCF never
imports the network-fetching acquisition module.

What it provides, mapped to the RFC:
- §3.3-§3.4 variant identity and the trusted canonical-fact chunk format for the eight S0b-5 component instants:
  `instant_fact_text`, the strict `parse_instant_fact_text`, `instant_variant_key`, `instant_chunk_locator`.
- §3.4 V-N2, by recomputation only: `verify_instant_variant_chunk` and `verify_instant_variant`.
- §3.8 N2-D: `instant_availability_is_uncertain`.
- §3.12-§3.13 N2-C (with the R4 correction) and N2-E: `ReportedQuantity`, `quantity_total`, `compare_quantities`.
- §3.9 the exact component assessment: `component_quantity`, `assess_component_quantities`.
- §3.15 N2-I: `binary64`, `exact_decimal_text`, `check_valuation_fidelity`.

**Exactness.** An exact amount is a `fractions.Fraction` of a verified canonical decimal. Every sum and difference is
therefore mathematically exact and independent of any ambient `decimal` context, precision or rounding mode, and
no tolerance exists. Valuation arithmetic is not here: a stored NET_DEBT value stays the engine's float arithmetic,
and fidelity only judges whether that float is the correctly rounded binary64 value of the exact amount.

**Digit strings of any length** (owner review of #35, 2026-10-14). The value rule accepts tokens such as `1e-5000`,
whose exact digits are longer than CPython's integer-string conversion limit (4,300 digits by default). Exact values
are therefore parsed from, and rendered to, decimal digits in bounded chunks (`exact_decimal_value`,
`exact_decimal_text`). No process-wide setting (the integer-string limit or any `decimal` context) is read or
changed, and no amount is truncated, approximated or cut off at any magnitude.

Nothing here reads meaning from an identifier: an observation id is only compared with the id recomputed from its
chunk, and the CIK segment is not verifiable. No unit is converted, normalized or preferred.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import Any, Iterable, Mapping, Optional, Sequence, Union

from investment_engine.point_in_time.documents import SourceChunk, SourceChunkRepository
from investment_engine.point_in_time.metrics import MetricObservation
from investment_engine.point_in_time.net_debt_components import (
    CASH_PRIORITY,
    COMPONENT_CONCEPT_METRIC_IDS,
    DEBT_COMPONENT_IDS,
    DEBT_REPRESENTATIONS,
    LONG_TERM_DEBT_CROSS_CHECK,
    LONG_TERM_DEBT_CROSS_CHECK_LABEL,
    R1_COMBINED_TOTAL,
    RepresentationOutcome,
    is_finite_number,
)
from investment_engine.point_in_time.period_identity import (
    FactValueToken,
    JsonNumberToken,
    NumericTokenOrigin,
    canonical_decimal,
    canonical_fact_text,
    fact_chunk_id,
    fact_variant_key,
)

__all__ = [
    "INSTANT_FACT_FIELDS",
    "InstantVariantFailure",
    "VerifiedInstantVariant",
    "instant_fact_text",
    "parse_instant_fact_text",
    "instant_variant_key",
    "instant_chunk_locator",
    "verify_instant_variant_chunk",
    "verify_instant_variant",
    "instant_availability_is_uncertain",
    "ReportedQuantity",
    "observation_quantity",
    "quantity_total",
    "Comparison",
    "compare_quantities",
    "compare_component_claims",
    "component_quantity",
    "QuantityAssessment",
    "assess_component_quantities",
    "binary64",
    "exact_decimal_value",
    "exact_decimal_text",
    "VALUATION_FIDELITY_RULE",
    "VALUATION_FIDELITY_POLICY",
    "FidelityResult",
    "FidelityCheck",
    "check_valuation_fidelity",
]

# ---------------------------------------------------------------------------------------------------------------
# Decimal digits of any length (owner review of #35, 2026-10-14)
# ---------------------------------------------------------------------------------------------------------------

# CPython limits each conversion between an int and a decimal string: 4,300 digits by default, and a process may set
# any limit of at least 640 digits (or none). Every such conversion here handles at most this many digits, below the
# smallest limit a process can set, so the results never depend on the limit in force and nothing global is changed.
_DIGIT_CHUNK = 512
_DIGIT_CHUNK_BOUND = 10 ** _DIGIT_CHUNK


def _int_from_digits(digits: str) -> int:
    """The integer a string of ASCII decimal digits denotes, at any length (the caller has validated the digits)."""
    if len(digits) <= _DIGIT_CHUNK:
        return int(digits)
    low = len(digits) // 2
    return _int_from_digits(digits[:-low]) * 10 ** low + _int_from_digits(digits[-low:])


def _digits_from_int(value: int) -> str:
    """The decimal digits of a non-negative integer, at any length."""
    if value < _DIGIT_CHUNK_BOUND:
        return str(value)
    low = (value.bit_length() * 1233 >> 12) // 2  # about half its digits (1233 / 4096 is just below log10(2))
    high, rest = divmod(value, 10 ** low)
    return _digits_from_int(high) + _digits_from_int(rest).rjust(low, "0")


_PLAIN_DECIMAL = re.compile(r"(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?")


def exact_decimal_value(text: str) -> Fraction:
    """The exact value of a decimal written in plain notation, as `canonical_decimal` writes it, built from its digits:
    no decimal context, no float, and no conversion that CPython's integer-string limit applies to. Raises ValueError
    for any other text."""
    match = _PLAIN_DECIMAL.fullmatch(text) if type(text) is str else None
    if match is None:
        raise ValueError("not a decimal in plain notation")
    sign, whole, fraction = match.groups()
    fraction = fraction or ""
    value = Fraction(_int_from_digits(whole + fraction), 10 ** len(fraction))
    return -value if sign else value


def _multiplicity(value: int, prime: int) -> tuple[int, int]:
    """(e, value // prime**e) for the largest e such that prime**e divides the positive integer `value`, found by
    repeated squaring, so the number of divisions grows with log(e) rather than e."""
    if value % prime:
        return 0, value
    powers = [prime]  # prime ** (2 ** i)
    while value % (powers[-1] * powers[-1]) == 0:
        powers.append(powers[-1] * powers[-1])
    exponent = 0
    for i in range(len(powers) - 1, -1, -1):
        if value % powers[i] == 0:
            value //= powers[i]
            exponent += 1 << i
    return exponent, value


def _rational_text(value: Fraction) -> str:
    """An exact text for any rational, for representations: its exact decimal, or numerator/denominator when it has
    no terminating decimal. Never limited by CPython's integer-string conversion limit."""
    try:
        return exact_decimal_text(value)
    except ValueError:
        sign = "-" if value < 0 else ""
        return f"{sign}{_digits_from_int(abs(value.numerator))}/{_digits_from_int(value.denominator)}"


# ---------------------------------------------------------------------------------------------------------------
# Identity and the trusted instant chunk format (RFC §3.3-§3.4)
# ---------------------------------------------------------------------------------------------------------------

# Stage 1's twelve canonical-fact fields; an instant's `start` is null. `frame` is excluded.
INSTANT_FACT_FIELDS: tuple[str, ...] = (
    "taxonomy", "concept", "unit", "start", "end", "accn", "form", "filed", "fy", "fp", "val_token", "val_token_origin",
)
_STRING_FIELDS: tuple[str, ...] = ("taxonomy", "concept", "unit", "end", "accn", "val_token", "val_token_origin")


def instant_fact_text(
    *, taxonomy: str, concept: str, unit: str, end: Any, accn: Any, form: Any, filed: Any, fy: Any, fp: Any,
    token: FactValueToken,
) -> str:
    """The canonical text of one component instant: stage 1's `canonical_fact_text` with `start` null. Raises
    ValueError when a field cannot be canonically encoded."""
    return canonical_fact_text(
        taxonomy=taxonomy, concept=concept, unit=unit, start=None, end=end, accn=accn, form=form, filed=filed, fy=fy,
        fp=fp, val_token=token.text, val_token_origin=token.origin,
    )


def _reject_constant(name: str) -> Any:
    raise ValueError(f"the non-numeric constant {name} is never part of a canonical fact")


def parse_instant_fact_text(text: Any) -> Optional[dict]:
    """The one canonical instant fact `text` encodes, or None (strict; RFC §3.4, implementation note R2).

    `text` must be exactly the canonical encoding of its own fields: the twelve fields with `start` null; taxonomy,
    concept, unit, end, accession, value token and token origin as strings; a known token origin; a value token in
    the JSON number grammar; and a byte-for-byte canonical round trip. Numbers are read as tokens, so every text the
    producer writes round-trips, while duplicate keys, whitespace and non-canonical spellings do not."""
    if type(text) is not str:
        return None
    try:
        parsed = json.loads(
            text, parse_int=JsonNumberToken, parse_float=JsonNumberToken, parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError):
        return None
    if type(parsed) is not dict or set(parsed) != set(INSTANT_FACT_FIELDS) or parsed["start"] is not None:
        return None
    if any(type(parsed[key]) is not str for key in _STRING_FIELDS):
        return None
    try:
        JsonNumberToken(parsed["val_token"])
        origin = NumericTokenOrigin(parsed["val_token_origin"])
        canonical = canonical_fact_text(
            taxonomy=parsed["taxonomy"], concept=parsed["concept"], unit=parsed["unit"], start=None, end=parsed["end"],
            accn=parsed["accn"], form=parsed["form"], filed=parsed["filed"], fy=parsed["fy"], fp=parsed["fp"],
            val_token=parsed["val_token"], val_token_origin=origin,
        )
    except ValueError:
        return None
    return parsed if canonical == text else None


def instant_variant_key(*, taxonomy: str, concept: str, unit: str, end: str, accn: str, val_token: str) -> str:
    """RFC §3.3: stage 1's `fact_variant_key` with `start` null. Its value field is the canonical decimal, so
    equivalent spellings of one value are one variant."""
    return fact_variant_key(taxonomy=taxonomy, concept=concept, unit=unit, start=None, end=end, accn=accn,
                            val_token=val_token)


def instant_chunk_locator(*, taxonomy: str, concept: str, unit: str, end: str, accn: str) -> str:
    return f"companyconcept {taxonomy}:{concept} units[{unit}] INSTANT {end} accn {accn}"


class InstantVariantFailure(Enum):
    """Why a chunk-bound component observation fails V-N2. Such evidence is ineligible everywhere."""

    NO_CHUNK_REPOSITORY = "NO_CHUNK_REPOSITORY"
    CHUNK_MISSING = "CHUNK_MISSING"
    CHUNK_HASH_OR_ID_MISMATCH = "CHUNK_HASH_OR_ID_MISMATCH"
    CHUNK_OF_ANOTHER_DOCUMENT = "CHUNK_OF_ANOTHER_DOCUMENT"
    NOT_ONE_CANONICAL_INSTANT_FACT = "NOT_ONE_CANONICAL_INSTANT_FACT"
    CONCEPT_NOT_THIS_COMPONENT = "CONCEPT_NOT_THIS_COMPONENT"
    END_NOT_THE_OBSERVATION_DATE = "END_NOT_THE_OBSERVATION_DATE"
    NOT_THE_ACCESSIONS_FILING_DOCUMENT = "NOT_THE_ACCESSIONS_FILING_DOCUMENT"
    VALUE_TOKEN_NOT_FINITE = "VALUE_TOKEN_NOT_FINITE"
    VALUE_NOT_THE_OBSERVATIONS = "VALUE_NOT_THE_OBSERVATIONS"
    VARIANT_ID_NOT_RECOMPUTED = "VARIANT_ID_NOT_RECOMPUTED"


@dataclass(frozen=True)
class VerifiedInstantVariant:
    """What V-N2 establishes for one chunk-bound component observation: its recorded unit and its exact value."""

    taxonomy: str
    concept: str
    unit: str
    accn: str
    canonical_decimal: str
    exact: Fraction

    def __repr__(self) -> str:
        return (f"VerifiedInstantVariant(taxonomy={self.taxonomy!r}, concept={self.concept!r}, unit={self.unit!r}, "
                f"accn={self.accn!r}, canonical_decimal={self.canonical_decimal!r})")


def verify_instant_variant_chunk(
    observation: MetricObservation, chunk: Optional[SourceChunk],
) -> Union[VerifiedInstantVariant, InstantVariantFailure]:
    """V-N2 for one observation against one chunk, by recomputation only (RFC §3.4). The producer applies it to the
    pair it is about to write; consumers apply it through `verify_instant_variant`."""
    if chunk is None:
        return InstantVariantFailure.CHUNK_MISSING
    text = chunk.raw_text.text
    try:
        recomputed_chunk_id = fact_chunk_id(text)
    except ValueError:  # text that cannot be encoded as UTF-8
        return InstantVariantFailure.CHUNK_HASH_OR_ID_MISMATCH
    if (chunk.chunk_id != observation.source_chunk_id or chunk.content_hash != observation.source_content_hash
            or chunk.chunk_id != recomputed_chunk_id):
        return InstantVariantFailure.CHUNK_HASH_OR_ID_MISMATCH
    if chunk.document_version_id != observation.source_id:
        return InstantVariantFailure.CHUNK_OF_ANOTHER_DOCUMENT
    fact = parse_instant_fact_text(text)
    if fact is None:
        return InstantVariantFailure.NOT_ONE_CANONICAL_INSTANT_FACT
    if COMPONENT_CONCEPT_METRIC_IDS.get((fact["taxonomy"], fact["concept"])) != observation.metric_id:
        return InstantVariantFailure.CONCEPT_NOT_THIS_COMPONENT
    effective = observation.effective_at
    if not (isinstance(effective, dt.datetime) and effective.utcoffset() == dt.timedelta(0)
            and effective.time() == dt.time(0) and effective.date().isoformat() == fact["end"]):
        return InstantVariantFailure.END_NOT_THE_OBSERVATION_DATE
    if observation.source_id != f"SEC-XBRL-FILING-{fact['accn']}":
        return InstantVariantFailure.NOT_THE_ACCESSIONS_FILING_DOCUMENT
    value = float(fact["val_token"])  # the parser admits JSON numbers only
    if not math.isfinite(value):
        return InstantVariantFailure.VALUE_TOKEN_NOT_FINITE
    if type(observation.reported_value) is not float or observation.reported_value != value:
        return InstantVariantFailure.VALUE_NOT_THE_OBSERVATIONS
    decimal_text = canonical_decimal(fact["val_token"])
    key = instant_variant_key(taxonomy=fact["taxonomy"], concept=fact["concept"], unit=fact["unit"], end=fact["end"],
                              accn=fact["accn"], val_token=decimal_text)
    if re.fullmatch(rf"XBRL-[0-9]+-{re.escape(observation.metric_id)}-V-{key}", observation.observation_id) is None:
        return InstantVariantFailure.VARIANT_ID_NOT_RECOMPUTED
    return VerifiedInstantVariant(
        taxonomy=fact["taxonomy"], concept=fact["concept"], unit=fact["unit"], accn=fact["accn"],
        canonical_decimal=decimal_text, exact=exact_decimal_value(decimal_text),
    )


def verify_instant_variant(
    observation: MetricObservation, chunks: Optional[SourceChunkRepository],
) -> Union[VerifiedInstantVariant, InstantVariantFailure]:
    """V-N2 for a chunk-bound component observation, reading its chunk from `chunks` (read only). Without a chunk
    store nothing can be verified, so the evidence fails closed."""
    if chunks is None:
        return InstantVariantFailure.NO_CHUNK_REPOSITORY
    if observation.source_chunk_id is None:
        return InstantVariantFailure.CHUNK_MISSING
    return verify_instant_variant_chunk(observation, chunks.get(observation.source_chunk_id))


# ---------------------------------------------------------------------------------------------------------------
# Public availability (N2-D, RFC §3.8)
# ---------------------------------------------------------------------------------------------------------------

_EARLIEST_UTC_OFFSET = dt.timezone(dt.timedelta(hours=14))


def instant_availability_is_uncertain(filed: Any, acceptance: dt.datetime) -> bool:
    """Whether the variant's own canonical fact contradicts filing-time availability: its `filed` is missing or
    unparseable, or the earliest instant of its `filed` date anywhere (00:00 at UTC+14) is after the accession's
    acceptance. Then availability takes the latest plausible bound; otherwise it is the acceptance. Retrieval order,
    earlier stored claims and legacy floats are never evidence either way."""
    if type(filed) is not str:
        return True
    try:
        filed_date = dt.date.fromisoformat(filed)
    except ValueError:
        return True
    return dt.datetime.combine(filed_date, dt.time(0), tzinfo=_EARLIEST_UTC_OFFSET) > acceptance


# ---------------------------------------------------------------------------------------------------------------
# Reported quantities and exact comparison (N2-C with the R4 correction; N2-E)
# ---------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ReportedQuantity:
    """A reported quantity: its exact amount (from verified canonical decimals only; None for legacy, unverified or
    otherwise float-only evidence), the stored value the engine uses for valuation arithmetic, and its recorded unit
    (None when unrecorded)."""

    exact: Optional[Fraction]
    value: Any
    unit: Optional[str]

    def __repr__(self) -> str:
        exact = "None" if self.exact is None else _rational_text(self.exact)
        return f"ReportedQuantity(exact={exact}, value={self.value!r}, unit={self.unit!r})"


def observation_quantity(
    observation: MetricObservation, verification: Union[VerifiedInstantVariant, InstantVariantFailure, None],
) -> ReportedQuantity:
    """An observation's quantity. Exactness and unit come only from a successful V-N2; nothing is inferred."""
    if isinstance(verification, VerifiedInstantVariant):
        return ReportedQuantity(verification.exact, observation.reported_value, verification.unit)
    return ReportedQuantity(None, observation.reported_value, None)


def quantity_total(quantities: Iterable[ReportedQuantity]) -> ReportedQuantity:
    """A sum. Its value is the engine's float sum in member order; its exact amount exists only when every member
    has one; its unit is known only when every member records the same unit."""
    members = list(quantities)
    value = sum(q.value for q in members)
    exact = sum((q.exact for q in members), Fraction(0)) if all(q.exact is not None for q in members) else None
    units = {q.unit for q in members}
    unit = next(iter(units)) if len(units) == 1 and None not in units else None
    return ReportedQuantity(exact, value, unit)


class Comparison(Enum):
    EQUAL = "EQUAL"                                        # both exact amounts recorded and equal
    EQUAL_AT_FLOAT_PRECISION = "EQUAL_AT_FLOAT_PRECISION"  # no difference established; exactness unknown
    DIFFERENT = "DIFFERENT"                                # a difference is established
    UNESTABLISHED = "UNESTABLISHED"                        # equal only to a rounded conversion: never agreement
    NOT_COMPARABLE = "NOT_COMPARABLE"                      # recorded units differ: neither agreement nor conflict


def binary64(amount: Fraction) -> Optional[float]:
    """The single correctly rounded binary64 value of an exact rational (Python's int / int true division is
    correctly rounded), or None when the amount is beyond binary64's finite range."""
    try:
        return amount.numerator / amount.denominator
    except OverflowError:
        return None


def compare_quantities(a: ReportedQuantity, b: ReportedQuantity) -> Comparison:
    """The comparison matrix (RFC §3.12-§3.13, with the R4 correction):
    - recorded units that differ: NOT_COMPARABLE;
    - two exact amounts: EQUAL or DIFFERENT;
    - two float-only values: today's comparison (`!=`), DIFFERENT or EQUAL_AT_FLOAT_PRECISION;
    - a float-only value against an exact amount, never against that side's stored float: EQUAL_AT_FLOAT_PRECISION
      when the float's exact binary value is the amount; UNESTABLISHED when the float is only the amount's correctly
      rounded conversion; DIFFERENT otherwise, and always when the value is not a finite number (implementation
      note R7: a non-numeric claim never establishes agreement)."""
    if a.unit is not None and b.unit is not None and a.unit != b.unit:
        return Comparison.NOT_COMPARABLE
    if a.exact is not None and b.exact is not None:
        return Comparison.EQUAL if a.exact == b.exact else Comparison.DIFFERENT
    if a.exact is None and b.exact is None:
        return Comparison.DIFFERENT if a.value != b.value else Comparison.EQUAL_AT_FLOAT_PRECISION
    amount, other = (a.exact, b.value) if a.exact is not None else (b.exact, a.value)
    if not is_finite_number(other):
        return Comparison.DIFFERENT
    if Fraction(other) == amount:
        return Comparison.EQUAL_AT_FLOAT_PRECISION
    conversion = binary64(amount)
    return Comparison.UNESTABLISHED if conversion is not None and other == conversion else Comparison.DIFFERENT


# ---------------------------------------------------------------------------------------------------------------
# The exact component assessment (RFC §3.9)
# ---------------------------------------------------------------------------------------------------------------

def compare_component_claims(
    claims: Mapping[str, Sequence[ReportedQuantity]],
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """Every pair of eligible claims of each component, compared exactly under the unit matrix (P0 and C1). Returns
    the components with a DIFFERENT pair, with a NOT_COMPARABLE pair and with an UNESTABLISHED pair, each sorted."""
    found: dict[Comparison, set[str]] = {Comparison.DIFFERENT: set(), Comparison.NOT_COMPARABLE: set(),
                                         Comparison.UNESTABLISHED: set()}
    for metric_id, quantities in claims.items():
        for i, a in enumerate(quantities):
            for b in quantities[i + 1:]:
                result = compare_quantities(a, b)
                if result in found:
                    found[result].add(metric_id)
    return (tuple(sorted(found[Comparison.DIFFERENT])), tuple(sorted(found[Comparison.NOT_COMPARABLE])),
            tuple(sorted(found[Comparison.UNESTABLISHED])))


def component_quantity(claims: Sequence[ReportedQuantity]) -> ReportedQuantity:
    """What one component contributes to an assessment, once its claims are known to be consistent: a claim with
    an exact amount when one exists (all such claims are then EQUAL), otherwise the first claim. This chooses what
    is known about the value, never which claim is cited."""
    return next((q for q in claims if q.exact is not None), claims[0])


@dataclass(frozen=True)
class QuantityAssessment:
    """One filing's components at one balance-sheet date, assessed under S0b-5, N1′ and N2's exact comparison."""

    outcome: RepresentationOutcome
    complete: tuple[tuple[str, ReportedQuantity], ...]  # every complete representation and its total, in S0b-5 order
    basis: Optional[str]                                 # when DERIVABLE: the first complete non-R1 representation
    basis_members: tuple[str, ...]
    cash_metric: Optional[str]
    findings: tuple[tuple[str, Comparison], ...]         # each pair of complete representations, then the cross-check


def assess_component_quantities(values: Mapping[str, ReportedQuantity]) -> QuantityAssessment:
    """`assess_component_values` with exact comparison. `values`: component metric id -> its quantity for one filing
    and balance-sheet date; the caller must already have refused inconsistent claims. For float-only quantities the
    outcome equals `assess_component_values`'s. Outcomes in order: NO_DEBT_COMPONENT, NO_COMPLETE_REPRESENTATION,
    COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION, NO_UNRESTRICTED_CASH, REPRESENTATIONS_DISAGREE (any DIFFERENT),
    MIXED_UNITS (any NOT_COMPARABLE), EXACT_AGREEMENT_UNESTABLISHED (any UNESTABLISHED), DERIVABLE."""
    complete = tuple((name, quantity_total(values[m] for m in members)) for name, members in DEBT_REPRESENTATIONS
                     if all(m in values for m in members))
    cash_metric = next((m for m in CASH_PRIORITY if m in values), None)
    basis = next((name for name, _total in complete if name != R1_COMBINED_TOTAL), None)
    findings = [(f"{name_a} vs {name_b}", compare_quantities(total_a, total_b))
                for i, (name_a, total_a) in enumerate(complete) for name_b, total_b in complete[i + 1:]]
    if all(m in values for m in LONG_TERM_DEBT_CROSS_CHECK):
        ltd, noncurrent, current = (values[m] for m in LONG_TERM_DEBT_CROSS_CHECK)
        findings.append((LONG_TERM_DEBT_CROSS_CHECK_LABEL, compare_quantities(ltd, quantity_total([noncurrent, current]))))
    results = {result for _label, result in findings}
    if not any(m in DEBT_COMPONENT_IDS for m in values):
        outcome = RepresentationOutcome.NO_DEBT_COMPONENT
    elif not complete:
        outcome = RepresentationOutcome.NO_COMPLETE_REPRESENTATION
    elif basis is None:
        outcome = RepresentationOutcome.COMBINED_TOTAL_WITHOUT_COMPONENT_REPRESENTATION
    elif cash_metric is None:
        outcome = RepresentationOutcome.NO_UNRESTRICTED_CASH
    elif Comparison.DIFFERENT in results:
        outcome = RepresentationOutcome.REPRESENTATIONS_DISAGREE
    elif Comparison.NOT_COMPARABLE in results:
        outcome = RepresentationOutcome.MIXED_UNITS
    elif Comparison.UNESTABLISHED in results:
        outcome = RepresentationOutcome.EXACT_AGREEMENT_UNESTABLISHED
    else:
        outcome = RepresentationOutcome.DERIVABLE
    derivable = outcome is RepresentationOutcome.DERIVABLE
    return QuantityAssessment(
        outcome=outcome, complete=complete, basis=basis if derivable else None,
        basis_members=dict(DEBT_REPRESENTATIONS)[basis] if derivable else (), cash_metric=cash_metric,
        findings=tuple(findings),
    )


# ---------------------------------------------------------------------------------------------------------------
# Valuation float fidelity (N2-I, N2-ALT-8 at evaluation time; RFC §3.15)
# ---------------------------------------------------------------------------------------------------------------

VALUATION_FIDELITY_RULE = "N2_VALUATION_FLOAT_FIDELITY/1"
VALUATION_FIDELITY_POLICY = "N2-ALT-8"


def exact_decimal_text(amount: Fraction) -> str:
    """The exact decimal of a terminating rational, built from its digits with no decimal context. Plain notation
    (integers stay plain), with scientific notation only when the adjusted exponent is below -6 (`1E-400`,
    `1.5E-7`): the notation Python's `decimal` uses, without depending on any context setting. Digits of any length
    are rendered in bounded chunks, so CPython's integer-string conversion limit never applies and the amount is
    never truncated. Raises ValueError for a rational that has no terminating decimal."""
    if amount == 0:
        return "0"
    twos, rest = _multiplicity(amount.denominator, 2)
    fives, rest = _multiplicity(rest, 5)
    if rest != 1:
        raise ValueError("the amount has no terminating decimal")
    places = max(twos, fives)  # the fewest decimal places that hold the amount exactly
    digits = _digits_from_int(abs(amount.numerator) * 10 ** places // amount.denominator)
    sign, exponent = ("-" if amount < 0 else ""), -places
    adjusted = exponent + len(digits) - 1
    if adjusted >= -6:
        if exponent == 0:
            return sign + digits
        point = len(digits) + exponent
        return sign + (digits[:point] + "." + digits[point:] if point > 0 else "0." + "0" * -point + digits)
    return sign + digits[0] + ("." + digits[1:] if len(digits) > 1 else "") + "E" + "%+d" % adjusted


class FidelityResult(Enum):
    FAITHFUL = "FAITHFUL"
    FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO = "FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO"
    UNFAITHFUL = "UNFAITHFUL"
    NO_BINARY64_CONVERSION = "NO_BINARY64_CONVERSION"


@dataclass(frozen=True)
class FidelityCheck:
    """One performed fidelity check: a candidate's stored float against the correctly rounded binary64 value of its
    verified exact net amount, compared with IEEE equality (no tolerance)."""

    observation_id: str
    exact: Fraction
    stored: Any
    correctly_rounded: Optional[float]
    result: FidelityResult

    def __repr__(self) -> str:
        return (f"FidelityCheck(observation_id={self.observation_id!r}, exact={_rational_text(self.exact)}, "
                f"stored={self.stored!r}, correctly_rounded={self.correctly_rounded!r}, result={self.result})")

    @property
    def faithful(self) -> bool:
        return self.result in (FidelityResult.FAITHFUL, FidelityResult.FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO)

    def text(self) -> str:
        """The check as recorded in the stored evaluation (RFC §3.15, "Recording")."""
        result = self.result.value
        if self.result is FidelityResult.FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO:
            result += " (the nonzero exact amount correctly rounds to zero; information below binary64 precision is not kept)"
        return (f"valuation fidelity [rule {VALUATION_FIDELITY_RULE}; policy {VALUATION_FIDELITY_POLICY}]: "
                f"{self.observation_id}: exact {exact_decimal_text(self.exact)}, stored {self.stored!r}, "
                f"correctly rounded {self.correctly_rounded!r}, {result}")


def check_valuation_fidelity(observation_id: str, stored: Any, exact: Fraction) -> FidelityCheck:
    """FAITHFUL when the stored value equals the correctly rounded conversion; FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_
    ZERO when that conversion of a nonzero amount is zero (correct rounding itself loses the amount, and this is
    disclosed); NO_BINARY64_CONVERSION when the amount is beyond binary64's range; UNFAITHFUL otherwise."""
    conversion = binary64(exact)
    if conversion is not None and stored == conversion:
        result = (FidelityResult.FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO if exact != 0 and conversion == 0.0
                  else FidelityResult.FAITHFUL)
    elif conversion is None:
        result = FidelityResult.NO_BINARY64_CONVERSION
    else:
        result = FidelityResult.UNFAITHFUL
    return FidelityCheck(observation_id, exact, stored, conversion, result)
