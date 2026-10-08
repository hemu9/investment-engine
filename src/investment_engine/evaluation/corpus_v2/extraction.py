"""The Corpus V2 extraction contract: one frozen model call per document,
content-addressed, terminal and idempotent, followed by deterministic
validation.

**Identity.** An extraction identity is computed from:

- the document's content hash;
- the frozen prompt id and hash;
- the response-schema hash;
- the pinned model id;
- every output-affecting parameter.

Changed or amended content has a different content hash, and so a new
identity. A new prompt, model or parameter set is intentionally a new
identity, never an overwrite.

**One terminal outcome per identity (-004 F3/F4).** Each identity owns one
append-only, hash-chained record stream in a `RecordStore`. A run:

1. takes the identity's exclusive lease, held across threads and processes;
2. syncs the durable store and re-reads the stream.

If the stream already ends in a TERMINAL record (SUCCEEDED, or
EXTRACTION_FAILED after the frozen retry policy), that outcome is replayed
and no provider call is made. Otherwise the run continues the identity's
attempts:

- **Budget.** At most three provider attempts per identity, counted across
  all runs.
- **Order of records.** Each attempt is announced by an ATTEMPT_STARTED
  record, published durably before the call, and closed by an
  ATTEMPT_FINISHED record.
- **Lost attempts.** A started attempt left open by a dead process on this
  store is recorded as ATTEMPT_ABANDONED and counts against the budget. An
  open attempt from another host is never guessed about: the run stops.
- **Retries.** Within the budget, a request is retried only after a
  transport failure (including HTTP 408/409/429/5xx), a response that isn't
  parseable JSON (including a refusal or a truncation), or a structural
  schema violation. Nothing about the extracted values ever causes a retry.
- **Operator errors.** If the request was never sent (no connection could
  be made) or credentials were refused (HTTP 401/403), the attempt is
  closed as ATTEMPT_NOT_SENT, the budget is untouched, and the whole run
  aborts. Such an error says nothing about the document.
- **Terminal outcome.** The first completed run is terminal for the
  identity. Extraction failure is an evaluation outcome, never a reason to
  sample the model again.

**Validation.** Every item a successful response reports is checked
deterministically against:

- the frozen vocabularies and allowed combinations;
- consolidated scope;
- the verbatim quote;
- numeral and scale;
- the unit cue;
- value and direction rules.

Then at most one canonical form per metric type is materialized. Everything
else is kept in the validation record with its reason, never discarded and
never materialized. A validated extraction is only ever derived here, from
a persisted SUCCEEDED attempt (`derive_validated_extraction`), and is
never accepted from a caller (-004 F2).

**Primary extractions (-004 F8).** `extract_document` takes any provider, so
fake providers stay usable for DEVELOPMENT and unit tests. Its records go to
the shared namespace `extraction/<identity>`, which primary consumption
never reads. A primary extraction is issued only by
`primary_extract_document`, which:

- takes no provider, clock or sleep;
- requires a primary binding verified in this process;
- builds the frozen `AnthropicMessagesProvider` itself, and uses the real
  UTC clock and the frozen backoff;
- records the verified runtime and its own issuance on every
  ATTEMPT_STARTED record;
- writes only to the binding's own namespace,
  `extraction/<preregistration id>/<identity>`.

The extraction module alone can write either namespace."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery.comparison_semantics import PeriodScope, ValueKind
from investment_engine.change_discovery.enums import Direction
from investment_engine.evaluation.corpus_v2.binding import (
    PreregistrationBinding,
    require_binding,
    require_primary_store,
    verified_runtime,
)
from investment_engine.evaluation.corpus_v2.records import (
    ConcurrentWriterError,
    PublicationError,
    RecordStore,
    StoredRecord,
    protect_stream_prefix,
)
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "UNITS",
    "COMPARISON_BASES",
    "SCOPES",
    "SCALE_FACTORS",
    "SCALE_ALIASES",
    "ALLOWED_COMBINATIONS",
    "MATERIALIZED_METRIC_TYPES",
    "CLAIM_ONLY_METRIC_TYPES",
    "CANONICAL_FORMS",
    "FrozenPrompt",
    "EXTRACTION_PROMPT_003",
    "RESPONSE_SCHEMA",
    "ExtractorConfig",
    "EXTRACTOR_CONFIG_003",
    "EXTRACTOR_CONFIG_004",
    "PRICE_TABLE",
    "content_sha256",
    "extraction_identity",
    "ProviderRequest",
    "ProviderOutcome",
    "ProviderResult",
    "ExtractionProvider",
    "AttemptStatus",
    "FailureKind",
    "ExtractionAttempt",
    "RecordKind",
    "extraction_stream",
    "ExtractionRunAborted",
    "ExtractionStatus",
    "ExtractionOutcome",
    "extract_document",
    "primary_extraction_stream",
    "PRIMARY_PROVIDER_CLASS",
    "primary_issuance",
    "primary_extract_document",
    "declare_attempt_abandoned",
    "TerminalExtraction",
    "read_terminal_extraction",
    "ExtractionProvenance",
    "DerivedExtraction",
    "derive_validated_extraction",
    "structural_schema_violation",
    "ItemDisposition",
    "ItemReason",
    "ValidatedItem",
    "ValidatedExtraction",
    "VALIDATOR_ID",
    "validate_extraction",
]

# --- Frozen vocabularies -----------------------------------------------------

UNITS: tuple[str, ...] = ("PERCENT", "PERCENTAGE_POINTS", "USD", "COUNT")
COMPARISON_BASES: tuple[str, ...] = ("YOY", "YOY_ORGANIC", "YOY_CONSTANT_CURRENCY", "SEQUENTIAL", "NONE")
SCOPES: tuple[str, ...] = ("CONSOLIDATED", "SEGMENT", "OTHER")
SCALE_FACTORS: Mapping[str, float] = {"NONE": 1.0, "THOUSAND": 1e3, "MILLION": 1e6, "BILLION": 1e9}
SCALE_ALIASES: Mapping[str, tuple[str, ...]] = {
    "THOUSAND": ("thousand", "k"),
    "MILLION": ("million", "mn", "mm", "m"),
    "BILLION": ("billion", "bn", "b"),
}

_RATE, _FLOW, _STOCK = ValueKind.RATE_OF_CHANGE, ValueKind.FLOW_AMOUNT, ValueKind.STOCK_LEVEL
_Q, _FY, _YTD, _PIT = PeriodScope.QUARTER, PeriodScope.FULL_YEAR, PeriodScope.YEAR_TO_DATE, PeriodScope.POINT_IN_TIME

ALLOWED_COMBINATIONS: Mapping[ValueKind, tuple[frozenset, frozenset, frozenset]] = {
    _RATE: (frozenset({"PERCENT"}), frozenset({"YOY", "YOY_ORGANIC", "YOY_CONSTANT_CURRENCY", "SEQUENTIAL"}), frozenset({_Q, _FY, _YTD, _PIT})),
    _FLOW: (frozenset({"USD", "COUNT"}), frozenset({"NONE"}), frozenset({_Q, _FY, _YTD})),
    _STOCK: (frozenset({"USD", "COUNT"}), frozenset({"NONE"}), frozenset({_PIT})),
}

MATERIALIZED_METRIC_TYPES: tuple[str, ...] = ("ORDERS", "BACKLOG", "COMPARABLE_SALES", "PRICING")
CLAIM_ONLY_METRIC_TYPES: tuple[str, ...] = ("GUIDANCE", "CAPACITY", "CAPITAL_ALLOCATION_ACTION")

CANONICAL_FORMS: Mapping[str, tuple[tuple[ValueKind, str, str, PeriodScope], ...]] = {
    "COMPARABLE_SALES": ((_RATE, "PERCENT", "YOY", _Q), (_RATE, "PERCENT", "YOY_CONSTANT_CURRENCY", _Q)),
    "ORDERS": (
        (_RATE, "PERCENT", "YOY", _Q), (_RATE, "PERCENT", "YOY_ORGANIC", _Q),
        (_FLOW, "USD", "NONE", _Q), (_FLOW, "COUNT", "NONE", _Q),
    ),
    "BACKLOG": ((_STOCK, "USD", "NONE", _PIT), (_RATE, "PERCENT", "YOY", _PIT)),
    "PRICING": ((_RATE, "PERCENT", "YOY", _Q), (_RATE, "PERCENT", "SEQUENTIAL", _Q)),
}

# --- Frozen prompt, schema and model configuration --------------------------

_FIELD_NAMES = (
    "metric_type", "value_kind", "unit", "comparison_basis", "period_scope", "scope",
    "stated_numeral", "scale", "value", "direction", "quote",
)

RESPONSE_SCHEMA: Mapping[str, Any] = {
    "type": "object",
    "properties": {
        "developments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "metric_type": {"type": "string"},
                    "value_kind": {"type": "string"},
                    "unit": {"type": "string"},
                    "comparison_basis": {"type": "string"},
                    "period_scope": {"type": "string"},
                    "scope": {"type": "string"},
                    "stated_numeral": {"type": "string"},
                    "scale": {"type": "string"},
                    "value": {"type": "number"},
                    "direction": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                    "quote": {"type": "string"},
                },
                "required": list(_FIELD_NAMES),
                "additionalProperties": False,
            },
        },
    },
    "required": ["developments"],
    "additionalProperties": False,
}
"""Structural only (types and required keys). Vocabulary membership is
checked deterministically afterwards, never forced by the decoder."""


@dataclass(frozen=True)
class FrozenPrompt:
    prompt_id: str
    system: str
    user_template: str
    """Contains exactly one `{document_text}` placeholder."""

    def __post_init__(self) -> None:
        if self.user_template.count("{document_text}") != 1:
            raise ValueError("user_template must contain exactly one {document_text} placeholder")

    @property
    def prompt_sha256(self) -> str:
        return canonical_hash({"prompt_id": self.prompt_id, "system": self.system, "user_template": self.user_template})

    def render_user(self, document_text: str) -> str:
        return self.user_template.replace("{document_text}", document_text)


EXTRACTION_PROMPT_003 = FrozenPrompt(
    prompt_id="CORPUS-V2-EXTRACTION-PROMPT-003-V1",
    system="""You extract a small set of explicitly stated quantitative developments from one company's quarterly or annual earnings release, for a research database. You report only what the release itself states. You never infer, estimate, compute new figures, convert units, or add outside knowledge.

Return JSON matching the provided schema: an object with one key, "developments", whose value is a list. Each item reports ONE number that the release states, with these fields:

metric_type: one of
- ORDERS: a figure the release itself calls orders, order intake, or new orders (not bookings, backlog, or revenue).
- BACKLOG: a figure the release itself calls backlog.
- COMPARABLE_SALES: a figure the release itself calls comparable sales, comparable store sales, comp sales, or same-store sales.
- PRICING: a figure the release itself describes as a change in price or pricing.
- GUIDANCE: a forward-looking outlook figure the company gives for a future period.
- CAPACITY: a figure the release itself calls capacity.
- CAPITAL_ALLOCATION_ACTION: a share repurchase authorization or a dividend amount the release announces.
Report nothing else. In particular, do not report revenue, earnings, margins, cash flow, or any other metric.

value_kind: RATE_OF_CHANGE (a percentage change against a comparison, e.g. "orders up 23%"), FLOW_AMOUNT (an amount accumulated over a period, e.g. "orders of $5.2 billion in the quarter"), or STOCK_LEVEL (a level at a point in time, e.g. "backlog of $37 billion at quarter end").

unit: PERCENT, PERCENTAGE_POINTS, USD, or COUNT (a number of physical units, such as aircraft).

comparison_basis: for RATE_OF_CHANGE, one of YOY (versus the same period a year earlier, as reported), YOY_ORGANIC (the release calls the growth organic), YOY_CONSTANT_CURRENCY (the release calls it constant currency or currency-neutral), or SEQUENTIAL (versus the immediately preceding period). For FLOW_AMOUNT and STOCK_LEVEL, NONE.

period_scope: QUARTER (one fiscal quarter), FULL_YEAR (a full fiscal year), YEAR_TO_DATE, or POINT_IN_TIME (a level at a date, or a change in such a level).

scope: CONSOLIDATED (the whole company), SEGMENT (a segment, region, brand, or product line), or OTHER.

stated_numeral: the number exactly as written in the quote, using only digits, commas, and a decimal point; no sign, currency symbol, percent sign, or scale word. For "down 8%" write "8"; for "$37.2 billion" write "37.2".

scale: the scale word written immediately after the number: THOUSAND, MILLION, BILLION, or NONE.

value: the stated number with its sign, multiplied by the scale. For "down 8%" write -8; for "$37.2 billion" write 37200000000.

direction: for RATE_OF_CHANGE, INCREASE, DECREASE, or UNCHANGED, matching the sign of value. For FLOW_AMOUNT and STOCK_LEVEL, null.

quote: a short passage copied character for character from the release that contains the stated number.

Rules:
- Report one item per stated number. If the release states the same development in several ways (for example as reported and as organic growth, or for the quarter and for the full year), report each as its own item.
- If you are unsure about any field of an item, leave the item out rather than guess.
- The quote must be an exact copy of the release text, including punctuation and capitalization.
- Use only the release provided.""",
    user_template="Earnings release:\n<release>\n{document_text}\n</release>",
)


@dataclass(frozen=True)
class ExtractorConfig:
    model_id: str
    max_tokens: int
    effort: str
    thinking: Mapping[str, Any] = field(default_factory=lambda: {"type": "adaptive"})
    max_attempts: int = 3
    """Provider attempts per extraction identity. -004 counts them in total,
    across every run (F4); -003 counted them per run."""

    def output_affecting_parameters(self) -> dict:
        """Every parameter that can change the provider's output. The retry
        count is deliberately excluded: it never changes a response."""
        return {
            "max_tokens": self.max_tokens,
            "output_config": {"effort": self.effort, "format": "json_schema(RESPONSE_SCHEMA)"},
            "thinking": dict(self.thinking),
            "tools": None,
            "fallbacks": None,
        }


EXTRACTOR_CONFIG_003 = ExtractorConfig(model_id="claude-opus-5-5", max_tokens=16000, effort="high")
"""-003's pinned model (owner decision) and frozen output-affecting
parameters, preserved verbatim. No sampling parameters (the model rejects
them), no tools, and no server-side fallbacks: a fallback would substitute a
different model."""

EXTRACTOR_CONFIG_004 = ExtractorConfig(model_id="claude-opus-5-5", max_tokens=16000, effort="high")
"""-004's extractor. Its model id and effort are owner choices made on
2026-10-03 and recorded in `preregistration_004.OWNER_CHOICES`, which must
agree with these values. The owner first chose effort `max`, then replaced
it with `high` after the DEVELOPMENT run showed `max` exceeding the frozen
16,000-token output limit (2 of 4 responses truncated)."""

PRICE_TABLE: Mapping[str, Mapping[str, float]] = {
    "claude-opus-5-5": {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00},
}
PRICE_TABLE_ID = "anthropic-first-party-usd-per-mtok-as-cached-2026-09-25"


def content_sha256(document_text: str) -> str:
    """Identical to `RawDocumentContent.content_hash()`."""
    return hashlib.sha256(document_text.encode("utf-8")).hexdigest()


def response_schema_sha256() -> str:
    return canonical_hash(RESPONSE_SCHEMA)


def extraction_identity(*, document_content_sha256: str, prompt: FrozenPrompt, config: ExtractorConfig) -> str:
    return canonical_hash({
        "document_content_sha256": document_content_sha256,
        "prompt_id": prompt.prompt_id,
        "prompt_sha256": prompt.prompt_sha256,
        "response_schema_sha256": response_schema_sha256(),
        "model_id": config.model_id,
        "parameters": config.output_affecting_parameters(),
    })


# --- Provider boundary --------------------------------------------------------


@dataclass(frozen=True)
class ProviderRequest:
    model: str
    max_tokens: int
    system: str
    user_text: str
    response_schema: Mapping[str, Any]
    effort: str
    thinking: Mapping[str, Any]


class ProviderOutcome(Enum):
    RESPONSE = "RESPONSE"
    TRANSPORT_ERROR = "TRANSPORT_ERROR"
    """The request may have reached the provider (e.g. a read timeout)."""
    HTTP_ERROR = "HTTP_ERROR"
    NOT_SENT = "NOT_SENT"
    """Operator-side failure: no connection could be made, or the provider
    refused the credentials (HTTP 401/403) before any model processing."""


@dataclass(frozen=True)
class ProviderResult:
    outcome: ProviderOutcome
    raw_response: Optional[Mapping[str, Any]] = None
    """The provider's full response object, as returned."""
    http_status: Optional[int] = None
    error_message: Optional[str] = None
    retry_after_seconds: Optional[float] = None


class ExtractionProvider(Protocol):
    provider_id: str

    def call(self, request: ProviderRequest) -> ProviderResult: ...


# --- Attempt records -------------------------------------------------------------


class AttemptStatus(Enum):
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class FailureKind(Enum):
    TRANSPORT = "TRANSPORT"
    RATE_LIMITED = "RATE_LIMITED"
    SERVER_ERROR = "SERVER_ERROR"
    REQUEST_REJECTED = "REQUEST_REJECTED"
    MODEL_MISMATCH = "MODEL_MISMATCH"
    REFUSAL = "REFUSAL"
    NON_JSON = "NON_JSON"
    SCHEMA_VIOLATION = "SCHEMA_VIOLATION"


_RETRYABLE = frozenset({
    FailureKind.TRANSPORT, FailureKind.RATE_LIMITED, FailureKind.SERVER_ERROR,
    FailureKind.REFUSAL, FailureKind.NON_JSON, FailureKind.SCHEMA_VIOLATION,
})


@dataclass(frozen=True)
class ExtractionAttempt:
    identity: str
    attempt_number: int
    status: AttemptStatus
    failure_kind: Optional[FailureKind]
    retryable: bool
    document_content_sha256: str
    prompt_id: str
    prompt_sha256: str
    response_schema_sha256: str
    model_id: str
    parameters: Mapping[str, Any]
    provider_id: str
    raw_response: Optional[Mapping[str, Any]]
    response_text: Optional[str]
    parsed_output: Optional[Mapping[str, Any]]
    served_model: Optional[str]
    stop_reason: Optional[str]
    request_id: Optional[str]
    usage: Mapping[str, Any]
    cost_estimate_usd: Optional[float]
    price_table_id: str
    http_status: Optional[int]
    error_message: Optional[str]
    started_at: dt.datetime
    completed_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("started_at", self.started_at)
        require_timezone_aware("completed_at", self.completed_at)
        if self.attempt_number < 1:
            raise ValueError("attempt_number starts at 1")
        if (self.status is AttemptStatus.SUCCEEDED) != (self.failure_kind is None):
            raise ValueError("a failure kind is recorded exactly when the attempt failed")
        if self.status is AttemptStatus.SUCCEEDED and self.parsed_output is None:
            raise ValueError("a succeeded attempt must carry its parsed output")

    def to_json_dict(self) -> dict:
        payload = asdict(self)
        payload["status"] = self.status.value
        payload["failure_kind"] = self.failure_kind.value if self.failure_kind else None
        payload["started_at"] = self.started_at.isoformat()
        payload["completed_at"] = self.completed_at.isoformat()
        return payload

    @classmethod
    def from_json_dict(cls, payload: Mapping[str, Any]) -> "ExtractionAttempt":
        data = dict(payload)
        data["status"] = AttemptStatus(data["status"])
        data["failure_kind"] = FailureKind(data["failure_kind"]) if data["failure_kind"] else None
        data["started_at"] = dt.datetime.fromisoformat(data["started_at"])
        data["completed_at"] = dt.datetime.fromisoformat(data["completed_at"])
        return cls(**data)


class RecordKind(Enum):
    ATTEMPT_STARTED = "ATTEMPT_STARTED"
    ATTEMPT_FINISHED = "ATTEMPT_FINISHED"
    ATTEMPT_NOT_SENT = "ATTEMPT_NOT_SENT"
    ATTEMPT_ABANDONED = "ATTEMPT_ABANDONED"
    TERMINAL = "TERMINAL"


_CAPABILITY = object()
protect_stream_prefix("extraction/", _CAPABILITY)


def extraction_stream(identity: str) -> str:
    """The shared, non-primary namespace (DEVELOPMENT and tests)."""
    if not re.fullmatch(r"[0-9a-f]{64}", identity or ""):
        raise ValueError(f"invalid extraction identity {identity!r}")
    return f"extraction/{identity}"


def primary_extraction_stream(binding: PreregistrationBinding, identity: str) -> str:
    """The binding's own primary namespace, written only by
    `primary_extract_document`."""
    if not binding.is_primary:
        raise ValueError(f"{binding.preregistration_id} is not a primary preregistration")
    return f"extraction/{binding.preregistration_id}/{extraction_stream(identity).split('/', 1)[1]}"


# --- One extraction ------------------------------------------------------------


def structural_schema_violation(parsed: Any) -> Optional[str]:
    """The structural check only: types and required keys, no vocabulary."""
    if not isinstance(parsed, dict) or set(parsed) != {"developments"} or not isinstance(parsed["developments"], list):
        return "top level must be an object with exactly one key, 'developments', holding a list"
    for index, item in enumerate(parsed["developments"]):
        if not isinstance(item, dict) or set(item) != set(_FIELD_NAMES):
            return f"developments[{index}] must be an object with exactly the keys {list(_FIELD_NAMES)}"
        for name in _FIELD_NAMES:
            value = item[name]
            if name == "value":
                ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
            elif name == "direction":
                ok = value is None or isinstance(value, str)
            else:
                ok = isinstance(value, str)
            if not ok:
                return f"developments[{index}].{name} has the wrong type"
    return None


def _estimate_cost(model_id: str, usage: Mapping[str, Any]) -> Optional[float]:
    prices = PRICE_TABLE.get(model_id)
    if prices is None or not usage:
        return None
    tokens = {
        "input": usage.get("input_tokens") or 0, "output": usage.get("output_tokens") or 0,
        "cache_read": usage.get("cache_read_input_tokens") or 0, "cache_write": usage.get("cache_creation_input_tokens") or 0,
    }
    return round(sum(tokens[k] * prices[k] / 1_000_000 for k in tokens), 6)


def _classify(result: ProviderResult, config: ExtractorConfig) -> tuple[Optional[FailureKind], dict]:
    details: dict = {
        "raw_response": None, "response_text": None, "parsed_output": None, "served_model": None,
        "stop_reason": None, "request_id": None, "usage": {}, "http_status": result.http_status,
        "error_message": result.error_message,
    }
    if result.outcome is ProviderOutcome.TRANSPORT_ERROR:
        return FailureKind.TRANSPORT, details
    if result.outcome is ProviderOutcome.HTTP_ERROR:
        status = result.http_status or 0
        if status == 429:
            return FailureKind.RATE_LIMITED, details
        if status >= 500 or status in (408, 409):
            return FailureKind.SERVER_ERROR, details
        return FailureKind.REQUEST_REJECTED, details
    raw = dict(result.raw_response or {})
    details.update(
        raw_response=raw, served_model=raw.get("model"), stop_reason=raw.get("stop_reason"),
        request_id=raw.get("id"), usage=dict(raw.get("usage") or {}),
    )
    texts = [block.get("text", "") for block in raw.get("content") or [] if isinstance(block, dict) and block.get("type") == "text"]
    details["response_text"] = "".join(texts) if texts else None
    if details["served_model"] != config.model_id:
        return FailureKind.MODEL_MISMATCH, details
    if details["stop_reason"] == "refusal":
        return FailureKind.REFUSAL, details
    try:
        parsed = json.loads(details["response_text"]) if details["response_text"] is not None else None
    except json.JSONDecodeError:
        parsed = None
    if parsed is None:
        return FailureKind.NON_JSON, details
    violation = structural_schema_violation(parsed)
    if violation is not None:
        details["error_message"] = violation
        return FailureKind.SCHEMA_VIOLATION, details
    details["parsed_output"] = parsed
    return None, details


def _backoff_seconds(attempt_number: int, retry_after: Optional[float]) -> float:
    """Frozen backoff before attempt `attempt_number + 1`: 30 s, then 120 s, or
    the provider's retry-after when longer (capped at 15 minutes)."""
    return min(900.0, max(retry_after or 0.0, 30.0 * 4 ** (attempt_number - 1)))


class ExtractionStatus(Enum):
    SUCCEEDED = "SUCCEEDED"
    EXTRACTION_FAILED = "EXTRACTION_FAILED"


class ExtractionRunAborted(RuntimeError):
    """An operator-side failure (request not sent, credentials refused, or the
    durable store could not be published before a call): the run stops, and
    no document's attempt budget is consumed by it."""


@dataclass(frozen=True)
class ExtractionOutcome:
    identity: str
    status: ExtractionStatus
    terminal_record: StoredRecord
    succeeded_attempt: Optional[ExtractionAttempt]
    succeeded_attempt_record: Optional[StoredRecord]
    attempts_this_run: tuple[ExtractionAttempt, ...]
    provider_calls_made: int
    replayed_terminal: bool


@dataclass
class _StreamState:
    terminal: Optional[StoredRecord] = None
    open_started: list = field(default_factory=list)
    consumed: int = 0
    attempt_record_hashes: list = field(default_factory=list)
    next_attempt_number: int = 1


def _stream_state(records: Sequence[StoredRecord]) -> _StreamState:
    state = _StreamState()
    open_by_hash: dict[str, StoredRecord] = {}
    for record in records:
        if state.terminal is not None:
            raise ValueError(f"stream {record.stream!r} has records after its TERMINAL record")
        kind = RecordKind(record.kind)
        if kind is RecordKind.ATTEMPT_STARTED:
            if record.payload["attempt_number"] != state.next_attempt_number:
                raise ValueError(f"stream {record.stream!r}: attempt numbers must be consecutive")
            open_by_hash[record.record_hash] = record
            state.next_attempt_number += 1
        elif kind in (RecordKind.ATTEMPT_FINISHED, RecordKind.ATTEMPT_NOT_SENT, RecordKind.ATTEMPT_ABANDONED):
            started = open_by_hash.pop(record.payload["started_record_hash"], None)
            if started is None:
                raise ValueError(f"stream {record.stream!r}: {kind.value} closes no open attempt")
            if kind is not RecordKind.ATTEMPT_NOT_SENT:
                state.consumed += 1
                state.attempt_record_hashes.append(record.record_hash)
        else:
            state.terminal = record
    state.open_started = list(open_by_hash.values())
    return state


def _attempt_from_finished(record: StoredRecord) -> ExtractionAttempt:
    return ExtractionAttempt.from_json_dict(record.payload["attempt"])


def _replay(store: RecordStore, stream: str, identity: str, terminal: StoredRecord) -> ExtractionOutcome:
    status = ExtractionStatus(terminal.payload["status"])
    succeeded_record = None
    succeeded = None
    if status is ExtractionStatus.SUCCEEDED:
        succeeded_record = store.find(stream, terminal.payload["succeeded_attempt_record_hash"])
        succeeded = _attempt_from_finished(succeeded_record)
    return ExtractionOutcome(identity, status, terminal, succeeded, succeeded_record, (), 0, True)


def _terminal(
    store: RecordStore, stream: str, identity: str, status: ExtractionStatus, reason: str,
    attempt_record_hashes: Sequence[str], succeeded_record: Optional[StoredRecord],
) -> StoredRecord:
    return store.append(stream, RecordKind.TERMINAL.value, capability=_CAPABILITY, payload={
        "identity": identity, "status": status.value, "reason": reason,
        "succeeded_attempt_record_hash": succeeded_record.record_hash if succeeded_record else None,
        "attempt_record_hashes": list(attempt_record_hashes),
    })


def extract_document(
    *, document_text: str, prompt: FrozenPrompt, config: ExtractorConfig, provider: ExtractionProvider,
    store: RecordStore, clock: Callable[[], dt.datetime], sleep: Callable[[float], None] = time.sleep,
    runtime: Optional[Mapping[str, Any]] = None,
) -> ExtractionOutcome:
    """Runs (or replays) the one terminal extraction of `document_text` in the
    shared, non-primary namespace, with any provider. `runtime` (a
    `RuntimeAttestation.to_json_dict()`) is recorded on every ATTEMPT_STARTED
    record. Nothing written here can ever serve a primary case."""
    doc_hash = content_sha256(document_text)
    identity = extraction_identity(document_content_sha256=doc_hash, prompt=prompt, config=config)
    return _run_extraction(
        stream=extraction_stream(identity), identity=identity, doc_hash=doc_hash, document_text=document_text, prompt=prompt,
        config=config, provider=provider, store=store, clock=clock, sleep=sleep, runtime=runtime, issuance=None,
    )


PRIMARY_PROVIDER_CLASS = "investment_engine.evaluation.corpus_v2.provider.AnthropicMessagesProvider"


def primary_issuance(binding: PreregistrationBinding) -> dict:
    """What `primary_extract_document` records on every primary ATTEMPT_STARTED."""
    from investment_engine.evaluation.corpus_v2.provider import FROZEN_ANTHROPIC_SDK_VERSION, provider_id_for

    return {
        "binding": binding.as_list(), "provider_class": PRIMARY_PROVIDER_CLASS,
        "provider_id": provider_id_for(FROZEN_ANTHROPIC_SDK_VERSION), "prompt_id": EXTRACTION_PROMPT_003.prompt_id,
        "model_id": EXTRACTOR_CONFIG_004.model_id, "effort": EXTRACTOR_CONFIG_004.effort,
    }


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def primary_extract_document(*, binding: PreregistrationBinding, document_text: str, store: RecordStore) -> ExtractionOutcome:
    """The only issuer of primary -004 extraction attempts (F8). It takes no
    provider, prompt, configuration, clock or sleep. It requires a primary
    binding verified in this process and a durable store. It builds the
    frozen Anthropic provider itself, so no caller-supplied object can stand
    in for it. It also uses the real UTC clock and the frozen backoff, so a
    caller can neither re-date an attempt nor skip a backoff."""
    require_binding("primary_extract_document", binding)
    if not binding.is_primary:
        raise ValueError("primary_extract_document issues only primary extractions; use extract_document otherwise")
    runtime = verified_runtime(binding)
    require_primary_store("primary_extract_document", binding, store)
    from investment_engine.evaluation.corpus_v2 import provider as provider_module

    provider = provider_module._frozen_provider()
    if type(provider) is not provider_module.AnthropicMessagesProvider:
        raise ValueError("a primary extraction is issued only through the frozen AnthropicMessagesProvider")
    doc_hash = content_sha256(document_text)
    identity = extraction_identity(document_content_sha256=doc_hash, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004)
    outcome = _run_extraction(
        stream=primary_extraction_stream(binding, identity), identity=identity, doc_hash=doc_hash, document_text=document_text,
        prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004, provider=provider, store=store, clock=_utc_now,
        sleep=time.sleep, runtime=runtime.to_json_dict(), issuance=primary_issuance(binding),
    )
    published = store.is_published(outcome.terminal_record) and (
        outcome.succeeded_attempt_record is None or store.is_published(outcome.succeeded_attempt_record)
    )
    if not published:
        raise PublicationError(f"the primary extraction records of {identity} are not published")
    return outcome


def _run_extraction(
    *, stream: str, identity: str, doc_hash: str, document_text: str, prompt: FrozenPrompt, config: ExtractorConfig,
    provider: ExtractionProvider, store: RecordStore, clock: Callable[[], dt.datetime], sleep: Callable[[float], None],
    runtime: Optional[Mapping[str, Any]], issuance: Optional[Mapping[str, Any]],
) -> ExtractionOutcome:
    request = ProviderRequest(
        model=config.model_id, max_tokens=config.max_tokens, system=prompt.system,
        user_text=prompt.render_user(document_text), response_schema=RESPONSE_SCHEMA,
        effort=config.effort, thinking=dict(config.thinking),
    )
    request_sha256 = canonical_hash({
        "model": request.model, "max_tokens": request.max_tokens, "system": request.system,
        "user_text": request.user_text, "response_schema": request.response_schema, "effort": request.effort,
        "thinking": dict(request.thinking),
    })
    with store.lease(stream):
        store.sync()
        state = _stream_state(store.records(stream))
        if state.terminal is not None:
            return _replay(store, stream, identity, state.terminal)

        for started in state.open_started:
            if not started.writer.startswith(f"{store.host_id}/"):
                raise ConcurrentWriterError(
                    f"attempt {started.payload['attempt_number']} of {identity} was started by another host "
                    f"({started.writer}) and never closed; resolve it with declare_attempt_abandoned"
                )
            abandoned = store.append(stream, RecordKind.ATTEMPT_ABANDONED.value, capability=_CAPABILITY, payload={
                "started_record_hash": started.record_hash, "attempt_number": started.payload["attempt_number"],
                "reason": "STARTED_BY_A_PROCESS_OF_THIS_STORE_THAT_DID_NOT_FINISH", "declared_by": store.writer,
            })
            state.consumed += 1
            state.attempt_record_hashes.append(abandoned.record_hash)
        attempt_hashes = list(state.attempt_record_hashes)
        if state.consumed >= config.max_attempts:
            terminal = _terminal(store, stream, identity, ExtractionStatus.EXTRACTION_FAILED, "ATTEMPT_BUDGET_EXHAUSTED",
                                 attempt_hashes, None)
            store.publish(f"Terminal extraction failure {identity}")
            return ExtractionOutcome(identity, ExtractionStatus.EXTRACTION_FAILED, terminal, None, None, (), 0, False)

        attempts: list[ExtractionAttempt] = []
        consumed = state.consumed
        next_number = state.next_attempt_number
        while True:
            started_at = clock()
            started = store.append(stream, RecordKind.ATTEMPT_STARTED.value, capability=_CAPABILITY, payload={
                "identity": identity, "attempt_number": next_number, "document_content_sha256": doc_hash,
                "prompt_id": prompt.prompt_id, "prompt_sha256": prompt.prompt_sha256,
                "response_schema_sha256": response_schema_sha256(), "model_id": config.model_id,
                "parameters": config.output_affecting_parameters(), "provider_id": provider.provider_id,
                "request_sha256": request_sha256, "started_at": started_at.isoformat(), "runtime": runtime,
                "primary_issuance": issuance,
            })
            try:
                store.publish(f"Start extraction attempt {next_number} of {identity}")
            except PublicationError as exc:
                store.append(stream, RecordKind.ATTEMPT_NOT_SENT.value, capability=_CAPABILITY, payload={
                    "started_record_hash": started.record_hash, "attempt_number": next_number,
                    "reason": "STARTED_RECORD_NOT_PUBLISHED", "error_message": str(exc),
                })
                raise ExtractionRunAborted(f"could not publish the start of attempt {next_number}: {exc}") from exc
            try:
                result = provider.call(request)
            except Exception as exc:  # an unexpected client error: the request may have been sent
                result = ProviderResult(outcome=ProviderOutcome.TRANSPORT_ERROR, error_message=f"{type(exc).__name__}: {exc}")
            completed_at = clock()
            if result.outcome is ProviderOutcome.NOT_SENT:
                store.append(stream, RecordKind.ATTEMPT_NOT_SENT.value, capability=_CAPABILITY, payload={
                    "started_record_hash": started.record_hash, "attempt_number": next_number,
                    "reason": "OPERATOR_ERROR", "error_message": result.error_message, "http_status": result.http_status,
                })
                store.publish(f"Attempt {next_number} of {identity} was not sent")
                raise ExtractionRunAborted(f"the provider request was not sent: {result.error_message}")
            failure, details = _classify(result, config)
            attempt = ExtractionAttempt(
                identity=identity, attempt_number=next_number,
                status=AttemptStatus.SUCCEEDED if failure is None else AttemptStatus.FAILED,
                failure_kind=failure, retryable=failure in _RETRYABLE if failure is not None else False,
                document_content_sha256=doc_hash, prompt_id=prompt.prompt_id, prompt_sha256=prompt.prompt_sha256,
                response_schema_sha256=response_schema_sha256(), model_id=config.model_id,
                parameters=config.output_affecting_parameters(), provider_id=provider.provider_id,
                cost_estimate_usd=_estimate_cost(config.model_id, details["usage"]), price_table_id=PRICE_TABLE_ID,
                started_at=started_at, completed_at=completed_at, **details,
            )
            finished = store.append(stream, RecordKind.ATTEMPT_FINISHED.value, capability=_CAPABILITY, payload={
                "started_record_hash": started.record_hash, "attempt": attempt.to_json_dict(),
            })
            attempts.append(attempt)
            attempt_hashes.append(finished.record_hash)
            consumed += 1
            next_number += 1
            if failure is None:
                terminal = _terminal(store, stream, identity, ExtractionStatus.SUCCEEDED, "SUCCEEDED", attempt_hashes, finished)
                store.publish(f"Extraction succeeded {identity}")
                return ExtractionOutcome(identity, ExtractionStatus.SUCCEEDED, terminal, attempt, finished, tuple(attempts),
                                         len(attempts), False)
            if not attempt.retryable or consumed >= config.max_attempts:
                reason = "NON_RETRYABLE_FAILURE" if not attempt.retryable else "ATTEMPT_BUDGET_EXHAUSTED"
                terminal = _terminal(store, stream, identity, ExtractionStatus.EXTRACTION_FAILED, reason, attempt_hashes, None)
                store.publish(f"Terminal extraction failure {identity}")
                return ExtractionOutcome(identity, ExtractionStatus.EXTRACTION_FAILED, terminal, None, None, tuple(attempts),
                                         len(attempts), False)
            store.publish(f"Extraction attempt {attempt.attempt_number} of {identity} failed")
            sleep(_backoff_seconds(attempt.attempt_number, result.retry_after_seconds))


def _stream_for(identity: str, binding: Optional[PreregistrationBinding]) -> str:
    if binding is not None and binding.is_primary:
        require_binding("extraction records", binding)
        return primary_extraction_stream(binding, identity)
    return extraction_stream(identity)


def declare_attempt_abandoned(
    *, store: RecordStore, identity: str, attempt_number: int, operator: str, evidence: str,
    binding: Optional[PreregistrationBinding] = None,
) -> StoredRecord:
    """The explicit, attested resolution for an attempt another host started
    and never closed (e.g. a lost workstation). The attempt counts against
    the identity's budget; nothing is ever deleted. With a primary binding,
    it resolves the attempt in that binding's primary namespace."""
    if not operator.strip() or not evidence.strip():
        raise ValueError("an abandonment must name its operator and evidence")
    stream = _stream_for(identity, binding)
    if binding is not None:
        require_primary_store("declare_attempt_abandoned", binding, store)
    with store.lease(stream):
        store.sync()
        state = _stream_state(store.records(stream))
        started = next((r for r in state.open_started if r.payload["attempt_number"] == attempt_number), None)
        if started is None:
            raise ValueError(f"attempt {attempt_number} of {identity} is not open")
        record = store.append(stream, RecordKind.ATTEMPT_ABANDONED.value, capability=_CAPABILITY, payload={
            "started_record_hash": started.record_hash, "attempt_number": attempt_number,
            "reason": "DECLARED_BY_OPERATOR", "declared_by": operator, "evidence": evidence,
        })
        store.publish(f"Declare attempt {attempt_number} of {identity} abandoned")
        return record


# --- Reading terminal outcomes (F2) ---------------------------------------------


@dataclass(frozen=True)
class TerminalExtraction:
    identity: str
    status: ExtractionStatus
    terminal_record: StoredRecord
    succeeded_attempt: Optional[ExtractionAttempt]
    succeeded_attempt_record: Optional[StoredRecord]


def read_terminal_extraction(
    store: RecordStore, identity: str, *, binding: Optional[PreregistrationBinding] = None,
) -> Optional[TerminalExtraction]:
    """The verified terminal outcome of `identity`, or `None` if it has none:
    from the binding's primary namespace under a primary binding, otherwise
    from the shared namespace. The whole stream's hash chain and record
    grammar are re-verified. A primary binding reads only the frozen records
    repository and branch."""
    stream = _stream_for(identity, binding)
    if binding is not None:
        require_primary_store("read_terminal_extraction", binding, store)
    records = store.records(stream)
    state = _stream_state(records)
    terminal = state.terminal
    if terminal is None:
        return None
    if terminal.payload.get("identity") != identity:
        raise ValueError(f"terminal record of {identity} names another identity")
    status = ExtractionStatus(terminal.payload["status"])
    if status is ExtractionStatus.EXTRACTION_FAILED:
        return TerminalExtraction(identity, status, terminal, None, None)
    finished = store.find(stream, terminal.payload["succeeded_attempt_record_hash"])
    if finished is None or finished.kind != RecordKind.ATTEMPT_FINISHED.value:
        raise ValueError(f"terminal record of {identity} does not reference a finished attempt")
    attempt = _attempt_from_finished(finished)
    if attempt.status is not AttemptStatus.SUCCEEDED or attempt.identity != identity:
        raise ValueError(f"terminal record of {identity} references an attempt that did not succeed")
    return TerminalExtraction(identity, status, terminal, attempt, finished)


@dataclass(frozen=True)
class ExtractionProvenance:
    """What a case consumed for one document: always a persisted terminal
    record, never a caller-supplied object."""

    document_version_id: str
    document_content_sha256: str
    identity: str
    status: ExtractionStatus
    terminal_record_hash: str
    succeeded_attempt_record_hash: Optional[str]
    request_id: Optional[str]
    published: bool
    stream: str
    primary: bool


@dataclass(frozen=True)
class DerivedExtraction:
    provenance: ExtractionProvenance
    validated: Optional["ValidatedExtraction"]


def derive_validated_extraction(
    *, store: RecordStore, document_version_id: str, document_text: str, binding: PreregistrationBinding,
    prompt: FrozenPrompt = None, config: ExtractorConfig = None,
) -> DerivedExtraction:
    """Derives a validated extraction only from the persisted SUCCEEDED
    attempt for the document's exact frozen identity:

    - the identity is recomputed from the content, prompt and config;
    - every frozen field of the recorded attempt is re-verified;
    - the attempt's recorded parsed output is validated deterministically.

    Under a primary binding there are further requirements:

    - the prompt and config are the frozen -004 ones and the store is durable;
    - only the binding's primary namespace is read, so nothing written by
      `extract_document` with any other provider can ever qualify;
    - the terminal, finished and started records must all be published;
    - the started record must carry the verified frozen runtime and
      `primary_extract_document`'s own issuance (F8)."""
    require_binding("derive_validated_extraction", binding)
    prompt = prompt or EXTRACTION_PROMPT_003
    config = config or EXTRACTOR_CONFIG_004
    primary = binding.is_primary
    if primary:
        if (prompt, config) != (EXTRACTION_PROMPT_003, EXTRACTOR_CONFIG_004):
            raise ValueError("a primary extraction is derived only under the frozen -004 prompt and extractor")
        require_primary_store("derive_validated_extraction", binding, store)
    doc_hash = content_sha256(document_text)
    identity = extraction_identity(document_content_sha256=doc_hash, prompt=prompt, config=config)
    stream = _stream_for(identity, binding)
    terminal = read_terminal_extraction(store, identity, binding=binding)
    if terminal is None:
        raise ValueError(f"document {document_version_id!r} has no terminal extraction for its exact frozen identity")
    published = store.is_published(terminal.terminal_record) and (
        terminal.succeeded_attempt_record is None or store.is_published(terminal.succeeded_attempt_record)
    )
    if primary and not published:
        raise ValueError(f"the extraction records of {document_version_id!r} are not published to the durable store")
    attempt = terminal.succeeded_attempt
    provenance = ExtractionProvenance(
        document_version_id=document_version_id, document_content_sha256=doc_hash, identity=identity,
        status=terminal.status, terminal_record_hash=terminal.terminal_record.record_hash,
        succeeded_attempt_record_hash=terminal.succeeded_attempt_record.record_hash if attempt else None,
        request_id=attempt.request_id if attempt else None, published=published, stream=stream, primary=primary,
    )
    if attempt is None:
        return DerivedExtraction(provenance, None)
    expected = {
        "document_content_sha256": doc_hash, "prompt_id": prompt.prompt_id, "prompt_sha256": prompt.prompt_sha256,
        "response_schema_sha256": response_schema_sha256(), "model_id": config.model_id,
        "parameters": json.loads(json.dumps(config.output_affecting_parameters())), "served_model": config.model_id,
    }
    actual = {name: getattr(attempt, name) for name in expected}
    actual["parameters"] = json.loads(json.dumps(actual["parameters"]))
    if actual != expected:
        mismatched = sorted(name for name in expected if actual[name] != expected[name])
        raise ValueError(f"the recorded attempt for {document_version_id!r} does not match the frozen extractor: {mismatched}")
    if primary:
        started = store.find(stream, terminal.succeeded_attempt_record.payload["started_record_hash"])
        runtime = (started.payload.get("runtime") or {}) if started is not None else {}
        if (
            started is None or not store.is_published(started)
            or started.payload.get("primary_issuance") != primary_issuance(binding)
            or attempt.provider_id != primary_issuance(binding)["provider_id"]
            or runtime.get("verified_against") != binding.processing_identity
            or runtime.get("processing_manifest_sha256") != binding.processing_identity
            or runtime.get("verified_transport_against") != binding.transport_identity
            or runtime.get("transport_manifest_sha256") != binding.transport_identity
        ):
            raise ValueError(
                f"the succeeded attempt for {document_version_id!r} was not issued by primary_extract_document under the "
                "frozen, verified runtime"
            )
    return DerivedExtraction(provenance, validate_extraction(attempt.parsed_output, document_text, identity=identity))


# --- Deterministic validation -----------------------------------------------


class ItemDisposition(Enum):
    MATERIALIZED = "MATERIALIZED"
    CLAIM_ONLY = "CLAIM_ONLY"
    NOT_SELECTED = "NOT_SELECTED"
    REJECTED = "REJECTED"


class ItemReason(Enum):
    CANONICAL_FORM_SELECTED = "CANONICAL_FORM_SELECTED"
    CLAIM_ONLY_METRIC_TYPE = "CLAIM_ONLY_METRIC_TYPE"
    NON_QUARTER_PERIOD = "NON_QUARTER_PERIOD"
    NON_CANONICAL_FORM = "NON_CANONICAL_FORM"
    LOWER_PRECEDENCE_FORM = "LOWER_PRECEDENCE_FORM"
    DUPLICATE_OF_SELECTED = "DUPLICATE_OF_SELECTED"
    UNSUPPORTED_METRIC_TYPE = "UNSUPPORTED_METRIC_TYPE"
    INVALID_VOCABULARY = "INVALID_VOCABULARY"
    INVALID_SEMANTIC_COMBINATION = "INVALID_SEMANTIC_COMBINATION"
    NOT_CONSOLIDATED = "NOT_CONSOLIDATED"
    QUOTE_NOT_VERIFIED = "QUOTE_NOT_VERIFIED"
    INVALID_NUMERAL = "INVALID_NUMERAL"
    NUMERAL_NOT_IN_QUOTE = "NUMERAL_NOT_IN_QUOTE"
    NUMERAL_AMBIGUOUS = "NUMERAL_AMBIGUOUS"
    SCALE_MISMATCH = "SCALE_MISMATCH"
    UNIT_CUE_MISSING = "UNIT_CUE_MISSING"
    VALUE_MISMATCH = "VALUE_MISMATCH"
    DIRECTION_INCONSISTENT = "DIRECTION_INCONSISTENT"
    CONFLICTING_CANONICAL_VALUES = "CONFLICTING_CANONICAL_VALUES"


@dataclass(frozen=True)
class ValidatedItem:
    index: int
    metric_type: str
    disposition: ItemDisposition
    reason: ItemReason
    form: Optional[tuple[str, str, str, str]]
    value: Optional[float]
    item: Mapping[str, Any]


@dataclass(frozen=True)
class ValidatedExtraction:
    identity: str
    validator_id: str
    items: tuple[ValidatedItem, ...]
    developments: tuple[Mapping[str, Any], ...]
    """The materialized developments, in the document-derived bridge's
    contract (at most one per metric type)."""


VALIDATOR_ID = "CORPUS-V2-EXTRACTION-VALIDATOR-003"
_NUMERAL = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_ALIAS_PATTERN = re.compile(
    r"\s*(" + "|".join(sorted({a for aliases in SCALE_ALIASES.values() for a in aliases}, key=len, reverse=True)) + r")(?![A-Za-z])",
    re.IGNORECASE,
)
_ALIAS_TO_SCALE = {alias: scale for scale, aliases in SCALE_ALIASES.items() for alias in aliases}


def _numeral_scales(quote: str, numeral: str) -> list[str]:
    """The scale written immediately after each occurrence of `numeral` in `quote`."""
    pattern = re.compile(r"(?<![\d.,])" + re.escape(numeral) + r"(?![\d]|[.,]\d)")
    scales = []
    for match in pattern.finditer(quote):
        alias = _ALIAS_PATTERN.match(quote, match.end())
        scales.append(_ALIAS_TO_SCALE[alias.group(1).lower()] if alias else "NONE")
    return scales


def _check_item(item: Mapping[str, Any], document_text: str) -> tuple[Optional[ItemReason], Optional[tuple], Optional[float]]:
    metric_type = item["metric_type"]
    if metric_type not in MATERIALIZED_METRIC_TYPES and metric_type not in CLAIM_ONLY_METRIC_TYPES:
        return ItemReason.UNSUPPORTED_METRIC_TYPE, None, None
    valid_kinds = {k.value for k in ValueKind}
    valid_periods = {p.value for p in PeriodScope}
    valid_directions = {d.value for d in Direction}
    if (
        item["value_kind"] not in valid_kinds or item["unit"] not in UNITS or item["comparison_basis"] not in COMPARISON_BASES
        or item["period_scope"] not in valid_periods or item["scope"] not in SCOPES or item["scale"] not in SCALE_FACTORS
        or (item["direction"] is not None and item["direction"] not in valid_directions)
    ):
        return ItemReason.INVALID_VOCABULARY, None, None
    kind, period = ValueKind(item["value_kind"]), PeriodScope(item["period_scope"])
    units, bases, periods = ALLOWED_COMBINATIONS[kind]
    if item["unit"] not in units or item["comparison_basis"] not in bases or period not in periods:
        return ItemReason.INVALID_SEMANTIC_COMBINATION, None, None
    if item["scope"] != "CONSOLIDATED":
        return ItemReason.NOT_CONSOLIDATED, None, None
    quote = item["quote"]
    if not quote.strip() or quote not in document_text:
        return ItemReason.QUOTE_NOT_VERIFIED, None, None
    numeral = item["stated_numeral"]
    if not _NUMERAL.fullmatch(numeral):
        return ItemReason.INVALID_NUMERAL, None, None
    scales = _numeral_scales(quote, numeral)
    if not scales:
        return ItemReason.NUMERAL_NOT_IN_QUOTE, None, None
    if len(set(scales)) > 1:
        return ItemReason.NUMERAL_AMBIGUOUS, None, None
    if scales[0] != item["scale"]:
        return ItemReason.SCALE_MISMATCH, None, None
    lowered = quote.lower()
    if item["unit"] == "PERCENT" and "%" not in quote and "percent" not in lowered:
        return ItemReason.UNIT_CUE_MISSING, None, None
    if item["unit"] == "USD" and "$" not in quote and "dollar" not in lowered:
        return ItemReason.UNIT_CUE_MISSING, None, None
    expected = float(numeral.replace(",", "")) * SCALE_FACTORS[item["scale"]]
    value = float(item["value"])
    if not math.isclose(abs(value), expected, rel_tol=1e-9, abs_tol=1e-12):
        return ItemReason.VALUE_MISMATCH, None, None
    direction = item["direction"]
    if kind is ValueKind.RATE_OF_CHANGE:
        sign_direction = "INCREASE" if value > 0 else "DECREASE" if value < 0 else "UNCHANGED"
        if direction != sign_direction:
            return ItemReason.DIRECTION_INCONSISTENT, None, None
    elif direction is not None:
        return ItemReason.DIRECTION_INCONSISTENT, None, None
    return None, (kind.value, item["unit"], item["comparison_basis"], period.value), value


def validate_extraction(parsed_output: Mapping[str, Any], document_text: str, *, identity: str) -> ValidatedExtraction:
    if structural_schema_violation(parsed_output) is not None:
        raise ValueError("validate_extraction requires a structurally valid succeeded extraction")
    checked = []
    for index, item in enumerate(parsed_output["developments"]):
        reason, form, value = _check_item(item, document_text)
        checked.append((index, item, reason, form, value))

    decisions: dict[int, tuple[ItemDisposition, ItemReason]] = {}
    for index, item, reason, form, value in checked:
        if reason is not None:
            decisions[index] = (ItemDisposition.REJECTED, reason)
        elif item["metric_type"] in CLAIM_ONLY_METRIC_TYPES:
            decisions[index] = (ItemDisposition.CLAIM_ONLY, ItemReason.CLAIM_ONLY_METRIC_TYPE)

    developments = []
    for metric_type in MATERIALIZED_METRIC_TYPES:
        forms = [tuple(x.value if isinstance(x, Enum) else x for x in f) for f in CANONICAL_FORMS[metric_type]]
        valid = [(i, item, form, value) for i, item, reason, form, value in checked if reason is None and item["metric_type"] == metric_type]
        for i, item, form, value in valid:
            if form not in forms:
                period = form[3]
                decisions[i] = (
                    ItemDisposition.NOT_SELECTED,
                    ItemReason.NON_QUARTER_PERIOD if period in (PeriodScope.FULL_YEAR.value, PeriodScope.YEAR_TO_DATE.value)
                    else ItemReason.NON_CANONICAL_FORM,
                )
        selected_form = next((f for f in forms if any(form == f for _, _, form, _ in valid)), None)
        if selected_form is None:
            continue
        at_form = [(i, item, value) for i, item, form, value in valid if form == selected_form]
        for i, item, form, value in valid:
            if form in forms and form != selected_form:
                decisions[i] = (ItemDisposition.NOT_SELECTED, ItemReason.LOWER_PRECEDENCE_FORM)
        if len({value for _, _, value in at_form}) > 1:
            for i, _, _ in at_form:
                decisions[i] = (ItemDisposition.REJECTED, ItemReason.CONFLICTING_CANONICAL_VALUES)
            continue
        first_index, first_item, first_value = at_form[0]
        decisions[first_index] = (ItemDisposition.MATERIALIZED, ItemReason.CANONICAL_FORM_SELECTED)
        for i, _, _ in at_form[1:]:
            decisions[i] = (ItemDisposition.NOT_SELECTED, ItemReason.DUPLICATE_OF_SELECTED)
        development = {
            "metric_type": metric_type, "value": first_value, "unit": first_item["unit"],
            "comparison_basis": first_item["comparison_basis"], "value_kind": first_item["value_kind"],
            "period_scope": first_item["period_scope"], "quote": first_item["quote"], "confidence": None,
            "direction": first_item["direction"],
        }
        developments.append(development)

    items = tuple(
        ValidatedItem(
            index=index, metric_type=item["metric_type"], disposition=decisions[index][0], reason=decisions[index][1],
            form=form, value=value, item=dict(item),
        )
        for index, item, reason, form, value in checked
    )
    return ValidatedExtraction(identity=identity, validator_id=VALIDATOR_ID, items=items, developments=tuple(developments))
