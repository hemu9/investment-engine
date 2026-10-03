"""The Corpus V2 -003 extraction contract: one frozen model call per document,
content-addressed and idempotent, followed by deterministic validation.

**No-duplicate-call invariant (reproducibility, not performance).** Before
any provider call, an extraction identity is computed from the document's
content hash, the frozen prompt id and hash, the response-schema hash, the
pinned model id and every output-affecting parameter. If a successful
attempt is already recorded for that identity, it is reused and no call is
made. Changed or amended content has a different content hash and so a new
identity; a new prompt, model or parameter set is intentionally a new
identity, never an overwrite. Failed or invalid attempts are recorded but
are never cache hits. Records are immutable and append-only, so every
observation stays traceable to the exact document, prompt and model
configuration that produced it.

**Retries.** Within one run a request is attempted at most three times, and
only after a transport failure (connection error, timeout, HTTP 429/5xx), a
response that isn't parseable JSON (including a refusal or a truncated
response), or a structural schema violation. These checks happen before any
content is examined; nothing about the extracted values ever causes a
retry. A run that ends without a successful attempt leaves the document
`EXTRACTION_FAILED`; a later run may try again only because no successful
record exists, which is equally content-blind.

**Validation.** Every item a successful response reports is checked
deterministically against the frozen vocabularies, allowed combinations,
consolidated scope, verbatim quote, numeral and scale, unit cue, value and
direction rules; then at most one canonical form per metric type is
materialized. Everything else is preserved in the validation record with
its reason, never discarded and never materialized."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery.comparison_semantics import PeriodScope, ValueKind
from investment_engine.change_discovery.enums import Direction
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
    "ExtractionStore",
    "InMemoryExtractionStore",
    "FileExtractionStore",
    "ExtractionStatus",
    "ExtractionOutcome",
    "extract_document",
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
    max_attempts_per_run: int = 3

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
"""The pinned model (owner decision) and the frozen output-affecting
parameters. No sampling parameters (the model rejects them), no tools, and
no server-side fallbacks: a fallback would substitute a different model."""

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
    HTTP_ERROR = "HTTP_ERROR"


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


# --- Attempt records and the immutable store ---------------------------------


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


class ExtractionStore(ABC):
    """Append-only. At most one SUCCEEDED attempt per identity; attempt
    numbers are consecutive; nothing is ever overwritten or deleted."""

    @abstractmethod
    def attempts(self, identity: str) -> tuple[ExtractionAttempt, ...]: ...

    @abstractmethod
    def _append(self, attempt: ExtractionAttempt) -> None: ...

    def successful(self, identity: str) -> Optional[ExtractionAttempt]:
        succeeded = [a for a in self.attempts(identity) if a.status is AttemptStatus.SUCCEEDED]
        return succeeded[0] if succeeded else None

    def add(self, attempt: ExtractionAttempt) -> None:
        existing = self.attempts(attempt.identity)
        if attempt.attempt_number != len(existing) + 1:
            raise ValueError(
                f"attempt {attempt.attempt_number} for {attempt.identity} is out of order; {len(existing)} recorded"
            )
        if any(a.status is AttemptStatus.SUCCEEDED for a in existing):
            raise ValueError(f"identity {attempt.identity} already has a successful extraction; it is never replaced")
        self._append(attempt)


class InMemoryExtractionStore(ExtractionStore):
    def __init__(self) -> None:
        self._by_identity: dict[str, list[ExtractionAttempt]] = {}

    def attempts(self, identity: str) -> tuple[ExtractionAttempt, ...]:
        return tuple(self._by_identity.get(identity, ()))

    def _append(self, attempt: ExtractionAttempt) -> None:
        self._by_identity.setdefault(attempt.identity, []).append(attempt)


class FileExtractionStore(ExtractionStore):
    """One write-once JSON file per attempt, under `root/<identity>/`."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)

    def attempts(self, identity: str) -> tuple[ExtractionAttempt, ...]:
        directory = self._root / identity
        if not directory.is_dir():
            return ()
        records = [ExtractionAttempt.from_json_dict(json.loads(p.read_text())) for p in sorted(directory.glob("attempt-*.json"))]
        return tuple(sorted(records, key=lambda a: a.attempt_number))

    def _append(self, attempt: ExtractionAttempt) -> None:
        directory = self._root / attempt.identity
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"attempt-{attempt.attempt_number:04d}-{attempt.status.value}.json"
        with path.open("x", encoding="utf-8") as handle:  # write-once: refuses to overwrite
            json.dump(attempt.to_json_dict(), handle, sort_keys=True, indent=1)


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
        if status >= 500:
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


class ExtractionStatus(Enum):
    SUCCEEDED = "SUCCEEDED"
    EXTRACTION_FAILED = "EXTRACTION_FAILED"


@dataclass(frozen=True)
class ExtractionOutcome:
    identity: str
    status: ExtractionStatus
    succeeded_attempt: Optional[ExtractionAttempt]
    attempts_this_run: tuple[ExtractionAttempt, ...]
    provider_calls_made: int
    reused_recorded_success: bool


def extract_document(
    *, document_text: str, prompt: FrozenPrompt, config: ExtractorConfig, provider: ExtractionProvider,
    store: ExtractionStore, clock: Callable[[], dt.datetime], sleep: Callable[[float], None] = time.sleep,
) -> ExtractionOutcome:
    doc_hash = content_sha256(document_text)
    identity = extraction_identity(document_content_sha256=doc_hash, prompt=prompt, config=config)
    recorded = store.successful(identity)
    if recorded is not None:
        return ExtractionOutcome(identity, ExtractionStatus.SUCCEEDED, recorded, (), 0, True)

    request = ProviderRequest(
        model=config.model_id, max_tokens=config.max_tokens, system=prompt.system,
        user_text=prompt.render_user(document_text), response_schema=RESPONSE_SCHEMA,
        effort=config.effort, thinking=dict(config.thinking),
    )
    attempts: list[ExtractionAttempt] = []
    for run_attempt in range(1, config.max_attempts_per_run + 1):
        started_at = clock()
        result = provider.call(request)
        completed_at = clock()
        failure, details = _classify(result, config)
        attempt = ExtractionAttempt(
            identity=identity, attempt_number=len(store.attempts(identity)) + 1,
            status=AttemptStatus.SUCCEEDED if failure is None else AttemptStatus.FAILED,
            failure_kind=failure, retryable=failure in _RETRYABLE if failure is not None else False,
            document_content_sha256=doc_hash, prompt_id=prompt.prompt_id, prompt_sha256=prompt.prompt_sha256,
            response_schema_sha256=response_schema_sha256(), model_id=config.model_id,
            parameters=config.output_affecting_parameters(), provider_id=provider.provider_id,
            cost_estimate_usd=_estimate_cost(config.model_id, details["usage"]), price_table_id=PRICE_TABLE_ID,
            started_at=started_at, completed_at=completed_at, **details,
        )
        store.add(attempt)
        attempts.append(attempt)
        if failure is None:
            return ExtractionOutcome(identity, ExtractionStatus.SUCCEEDED, attempt, tuple(attempts), len(attempts), False)
        if not attempt.retryable or run_attempt == config.max_attempts_per_run:
            break
        sleep(result.retry_after_seconds if result.retry_after_seconds is not None else 2.0 * 4 ** (run_attempt - 1))
    return ExtractionOutcome(identity, ExtractionStatus.EXTRACTION_FAILED, None, tuple(attempts), len(attempts), False)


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
