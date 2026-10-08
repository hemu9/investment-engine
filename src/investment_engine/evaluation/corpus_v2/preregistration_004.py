"""CORPUS-V2-PREREGISTRATION-004: the -003 protocol, with its trust boundary
completed (F1-F7) and three owner-approved rule corrections.

-004 supersedes -003, because the primary-processing implementation changed
after -003's freeze. Company selection is unchanged (`CORPUS-V2-DRAW-004`
reproduces the same companies), and so are the screen, the metric scope, the
labels and the analysis metrics. It adds:

- **F1. Acquisition boundary.** SEC EDGAR only. Raw captures are immutable
  and interpreted by frozen rules, and slots are recorded before their bodies
  are fetched.
- **F2. Structural extraction provenance.** A case consumes only extractions
  derived from persisted SUCCEEDED attempts.
- **F3. Claims.** One provider-call owner per identity, across threads and
  processes, and across hosts through the durable remote.
- **F4. Terminal outcomes.** The first completed run is terminal; at most
  three attempts per identity, in total.
- **F5. Durable records.** An owner-chosen git remote; attempt starts are
  published before the call, and outcomes before use.
- **F6. Prices.** Tied to the label lock through a sealed acquisition bundle.
- **F7. Frozen runtime.** Every primary result verifies the exact processing
  implementation it ran.
- **F8. Frozen provider.** A primary extraction is issued only by
  `primary_extract_document`, which builds the frozen Anthropic provider
  itself and writes only to the binding's own namespace.
- **F9. Acquired documents.** A primary case is run only by
  `run_primary_case`, from an issued `AcquiredCase` re-verified against its
  published acquisition chain and the company's frozen acquisition plan.
  Caller text never enters.
- **F10. Durable prices.** Every primary price capture, and its blob, is
  published before use.
- **F11. Frozen transport.** The acquisition transport is frozen as its own
  identity, alongside `H` and the processing identity, and every primary
  capture carries it.
- **P1-P5. Price boundary (owner-approved 2026-10-05).** Nothing about
  primary prices is the caller's choice:
  - P1: the securities are the frozen VALIDATION companies plus SPY, under an
    explicit frozen ticker mapping;
  - P2: one price series and one split-history evidence per security, under
    the one canonical label lock, never re-sampled;
  - P3: the bundle derives every capture from the published price stream;
  - P4: one request window, derived from the reporting window and the frozen
    NYSE calendar;
  - P5: split history derived from the provider's own split events, failing
    closed.
- **One canonical record store (owner-approved 2026-10-05).** Every primary
  entry point accepts only clones of the frozen records repository and
  branch, so no per-study rule can restart in another remote.
- **A1-A6. Persisted canonical records (owner-approved 2026-10-05).** The
  records repository is the study's single source of truth: canonical
  acquisition -> canonical extraction -> CASE_RUN -> labels and LABEL_LOCK
  -> canonical prices -> OUTCOME -> deterministic analysis ->
  PRIMARY_RESULTS. No primary step takes a case, label, lock, outcome,
  company list, window, calendar, time or runtime from its caller.

The owner-approved corrections (2026-10-03), made after the DEVELOPMENT
acquisition evidence:

- a bare `EX-99` counts as the lowest-numbered Exhibit 99;
- a US issuer's date-only Item 2.02 date starts at 00:00 America/New_York;
- acquisition is SEC-only.

**What `H` covers and what it does not.** `content_hash_004` hashes the
frozen protocol content: every rule, vocabulary, prompt, schema, calendar,
owner choice and DEVELOPMENT acceptance summary. It does not hash Python
function implementations. The implementation is bound separately by two
frozen identities, recorded in the freeze ledger at the freeze alongside `S`
and `H`:

- the processing identity (`runtime.py`);
- the transport identity (`acquisition/transport.py`).

The ledger itself is evidence, never part of `H`.

Nothing here acquires, fetches or reads any target-period document, price or
outcome."""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Optional

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery.comparison_semantics import PeriodScope, ValueKind
from investment_engine.change_discovery.materiality import SOURCE_TYPE_EVIDENCE_TIER
from investment_engine.evaluation.corpus_v2 import nyse_calendar
from investment_engine.evaluation.corpus_v2 import preregistration_003 as p3
from investment_engine.evaluation.corpus_v2.acquisition import edgar, text
from investment_engine.evaluation.corpus_v2.acquisition.captures import CaptureKind
from investment_engine.evaluation.corpus_v2.acquisition.collector import AcquisitionPlan
from investment_engine.evaluation.corpus_v2.availability import (
    AvailabilityEvidenceKind,
    EligibilityStatus,
    RepresentationKind,
    UnavailabilityReason,
)
from investment_engine.evaluation.corpus_v2.binding import (
    PRIMARY_PREREGISTRATION_IDS,
    PreregistrationBinding,
    _register_verified_primary_binding,
)
from investment_engine.evaluation.corpus_v2.cases import FROZEN_METRIC_DEFINITIONS, METRIC_DEFINITIONS_AVAILABLE_AT
from investment_engine.evaluation.corpus_v2.extraction import (
    ALLOWED_COMBINATIONS,
    CANONICAL_FORMS,
    CLAIM_ONLY_METRIC_TYPES,
    COMPARISON_BASES,
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    MATERIALIZED_METRIC_TYPES,
    RESPONSE_SCHEMA,
    SCALE_ALIASES,
    SCALE_FACTORS,
    SCOPES,
    UNITS,
    VALIDATOR_ID,
    FailureKind,
    response_schema_sha256,
)
from investment_engine.evaluation.corpus_v2.labels import (
    LABEL_SCHEMA_ID,
    REFERENCE_METRIC_TYPES,
    ActionLabel,
    ReasonCode,
    ReferenceDirection,
    RelevanceLabel,
    TriState,
)
from investment_engine.evaluation.corpus_v2.outcomes import OUTCOME_HORIZON_SESSIONS
from investment_engine.evaluation.corpus_v2.prices import (
    MARKET_BENCHMARK_SECURITY_ID,
    PRICE_SOURCE,
    PRIMARY_METHODOLOGY_VERSION,
    SPLIT_HISTORY_PERIOD2,
    PrimaryPricePlan,
    derive_price_window,
)
from investment_engine.evaluation.corpus_v2.provider import FROZEN_ANTHROPIC_SDK_VERSION
from investment_engine.evaluation.corpus_v2.runtime import (
    LEDGER_RELATIVE_PATHS,
    PACKAGE_ROOT,
    PROCESSING_COMPONENT_ID,
    REPOSITORY_ROOT,
    TRANSPORT_COMPONENT_ID,
    TRANSPORT_RELATIVE_PATHS,
    verify_runtime,
)
from investment_engine.evaluation.corpus_v2.screening import SCREEN_ID
from investment_engine.evaluation.corpus_v2_preregistration import (
    CorpusV2Preregistration,
    CorpusV2SelectionDraw,
    construct_corpus_v2_selection_draw,
)
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod

__all__ = [
    "PREREGISTRATION_ID",
    "SUPERSEDES_PREREGISTRATION_ID",
    "DRAW_ID",
    "PREREGISTERED_AT",
    "REPORTING_WINDOW_DAYS",
    "EXCLUDED_COMPANY_IDS",
    "VALIDATION_ISSUERS",
    "DurableRecordDestination",
    "OwnerChoices",
    "OWNER_CHOICES",
    "DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH",
    "NotYetDeclaredError",
    "preregistration_004",
    "selection_draw_004",
    "acquisition_plans",
    "StudyFrame",
    "study_frame",
    "PRICE_TICKERS",
    "price_plan",
    "frozen_protocol_004",
    "content_hash_004",
    "binding_for",
]

PREREGISTRATION_ID = "CORPUS-V2-PREREGISTRATION-004"
SUPERSEDES_PREREGISTRATION_ID = "CORPUS-V2-PREREGISTRATION-003"
DRAW_ID = "CORPUS-V2-DRAW-004"
assert PREREGISTRATION_ID in PRIMARY_PREREGISTRATION_IDS

PREREGISTERED_AT: Optional[dt.datetime] = None
"""`T₄`: declared only at the freeze, as an upper bound on the freeze instant
and the window start. Until then, nothing in -004 can be hashed or bound."""

REPORTING_WINDOW_DAYS = 270
EXCLUDED_COMPANY_IDS = p3.EXCLUDED_COMPANY_IDS
VALIDATION_ISSUERS = p3.VALIDATION_ISSUERS
"""Unchanged from -003: the same exclusions, the same issuers and CIKs."""

PRICE_TICKERS: Mapping[str, str] = MappingProxyType({
    "AXP": "AXP", "BA": "BA", "CSCO": "CSCO", "DIS": "DIS", "GS": "GS", "IBM": "IBM", "MMM": "MMM", "MSFT": "MSFT",
    "PG": "PG", "V": "V", "SPY": "SPY",
})
"""The frozen security -> price-provider ticker mapping (P1): the ten
VALIDATION companies (company_id == security_id) and the market benchmark.
For this universe each ticker equals its security id."""

DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH = Path(__file__).resolve().with_name("development_acceptance_004.json")


@dataclass(frozen=True)
class DurableRecordDestination:
    remote_url: str
    branch: str
    policy: str


@dataclass(frozen=True)
class OwnerChoices:
    primary_labeller_id: str
    extraction_model_id: str
    extraction_effort: str
    durable_record_destination: DurableRecordDestination
    approved_rule_corrections: tuple[str, ...]
    decided_on: str
    decided_by: str


OWNER_CHOICES = OwnerChoices(
    primary_labeller_id="hemu9",
    extraction_model_id="claude-opus-5-5",
    extraction_effort="high",
    durable_record_destination=DurableRecordDestination(
        remote_url="https://github.com/hemu9/investment-engine-corpus-v2-records.git",
        branch="study-records",
        policy=(
            "A dedicated private GitHub repository, created at the freeze, holds every primary extraction record, "
            "acquisition record and raw capture. Each ATTEMPT_STARTED record is pushed before its provider call, "
            "and every outcome is pushed before it is used. History is never force-pushed. A rejected push on a "
            "contested stream quarantines the unpublished local records and stops; any other failed push stops "
            "collection. Primary processing reads only published records. No credentials are stored in any record."
        ),
    ),
    approved_rule_corrections=(
        "BARE_EX_99_IS_EXHIBIT_99: EX-99.1 wins if present; otherwise the lowest-numbered Exhibit 99, a bare EX-99 counting as the lowest",
        "US_ISSUER_EASTERN_MIDNIGHT: a date-only Item 2.02 date by an issuer whose business address is in one of the 50 states or DC starts its lower bound at 00:00 America/New_York",
        "SEC_ONLY_ACQUISITION: issuer IR copies are never captured; the body is the permitted SEC exhibit read at its EDGAR acceptance",
        "EFFORT_HIGH_NOT_MAX: the owner first chose effort max, then chose high with max_tokens 16000 after the DEVELOPMENT run showed max truncating 2 of 4 responses at the 16000-token limit",
    ),
    decided_on="2026-10-03",
    decided_by="the repository owner (hemu9), in session, by explicit answers to each choice",
)


class NotYetDeclaredError(ValueError):
    pass


_DOCUMENT_TYPE = (
    "A quarterly results announcement qualifies only if, from captured metadata alone and before any body is opened: "
    "(Q1) it is filed by the selected company itself, under its frozen CIK, as named among the filers on the EDGAR "
    "filing index page; (Q2) it is an original Form 8-K (not an 8-K/A) furnishing Item 2.02; (Q3) its permitted "
    "copy is the 8-K's official-format EX-99.1, otherwise its lowest-numbered official-format Exhibit 99 (a bare "
    "EX-99 counting as the lowest); unofficial PDF copies, other exhibits, amendments and issuer IR copies are never "
    "a body (SEC-only acquisition); (Q4) its announcement availability envelope is ELIGIBLE under the frozen "
    "eligibility table: the whole envelope lies in [reporting_window_start, reporting_window_end)."
)
_MISSING_DOCUMENT_RULE = (
    "Slots are the company's first two eligible announcements by (latest, earliest, EDGAR accession), assessed only "
    "over announcements settled two days before the latest submissions capture and only while no settled candidate "
    "filing is uninterpreted; later eligible ones are QUALIFYING_NOT_SELECTED and never targets. Each slot is "
    "recorded append-only from captured metadata, published, and only then is its body fetched; a slot is never "
    "reassigned or refilled. A slot becomes UNAVAILABLE only if no permitted copy is knowable, or the text cannot be "
    "obtained, is corrupt, or its version identity cannot be resolved, recorded with evidence when it occurs. At "
    "window end, k available slots: k=2 COMPLETE; k=1 PARTIAL, the one document evaluated like any other; k=0 "
    "NO_EVALUABLE_DOCUMENT, the company stays in the denominator. No replacement from the reserve or outside the "
    "frozen population, no per-company widening of the window, no refill. Engine or extraction failures are outcomes, "
    "never grounds for exclusion. The document case is the unit of evaluation; the company is the unit of sampling "
    "and clustering."
)
_AMENDMENT_REASON = (
    "An independent code review found trust-boundary gaps in -003's implementation, so its primary processing had "
    "to change after its freeze. -004 corrects: F1, there was no acquisition implementation; F2, a caller-built "
    "validated extraction could enter a primary case; F3, concurrent callers could both call the provider; F4, a "
    "failed extraction could be re-sampled on every later run; F5, records lived only on a workstation; F6, price "
    "acquisition was not tied to the prices used; F7, the runtime was not verified. A second review found that a "
    "primary extraction, case document, price capture or capture transport could still come from outside the frozen "
    "implementation (F8-F11), and that the caller still chose the price securities, tickers, request window, capture "
    "pairing and split-history status, and could capture a security more than once (P1-P5), that a primary "
    "store could publish to any remote or branch, so every per-study rule could restart in another remote, and "
    "that case runs, labels, outcomes and the primary analysis were caller-held objects that could be omitted, "
    "re-selected or fabricated (A1-A6). The DEVELOPMENT "
    "acquisition run then showed that a bare EX-99 release had no permitted copy and that the widest date-only lower "
    "bound made every outcome session ambiguous. The owner approved the three rule corrections listed in "
    "OWNER_CHOICES. Company selection, the screen, the metric scope, the labels and the analysis metrics are unchanged."
)
_EXPOSURE_ATTESTATION = (
    "Before this freeze, no process fetched, read or inspected, for any of the 18 eligible companies (the 10 "
    "VALIDATION and the 8 reserve companies): any target-period document body or results release; any price, return "
    "or outcome; or any pre-window release. Inspected for -004: SEC EDGAR metadata, 8-K documents and exhibit bodies "
    "of the ten excluded Corpus V1 companies only (DEVELOPMENT data), plus the -003 inputs (the 18 identities, the "
    "VALIDATION issuers' CIK rows, NYSE's holiday page). To verify the price provider's split-event format, the "
    "chart responses of one excluded company (WMT) were inspected on 2026-10-05; no price of any eligible company or "
    "of the market benchmark was requested."
)


def _declared() -> dt.datetime:
    if PREREGISTERED_AT is None:
        raise NotYetDeclaredError("T4 (preregistered_at) has not been declared; -004 is not frozen")
    return PREREGISTERED_AT


def preregistration_004() -> CorpusV2Preregistration:
    t4 = _declared()
    return CorpusV2Preregistration(
        preregistration_id=PREREGISTRATION_ID, methodology_version="methodology_v2.4",
        eligible_company_universe_source=p3._UNIVERSE_SOURCE, excluded_company_ids=EXCLUDED_COMPANY_IDS,
        exclusion_rationale=p3._EXCLUSION_RATIONALE, document_type=_DOCUMENT_TYPE, reporting_window_start=t4,
        reporting_window_end=t4 + dt.timedelta(days=REPORTING_WINDOW_DAYS), documents_per_company=2,
        primary_source_hierarchy=p3._PRIMARY_SOURCE_HIERARCHY, missing_document_replacement_rule=_MISSING_DOCUMENT_RULE,
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1, validation_sample_size_target=10,
        unallocated_reserve_sample_size_target=8, random_seed="CORPUS_V2_PREREGISTRATION_001", preregistered_at=t4,
    )


def selection_draw_004() -> CorpusV2SelectionDraw:
    t4 = _declared()
    return construct_corpus_v2_selection_draw(preregistration=preregistration_004(), draw_id=DRAW_ID, drawn_at=t4, recorded_at=t4)


def acquisition_plans() -> dict[str, AcquisitionPlan]:
    record = preregistration_004()
    return {
        ticker: AcquisitionPlan(company_id=ticker, issuer_cik=cik, window_start=record.reporting_window_start,
                                window_end=record.reporting_window_end)
        for ticker, (cik, _) in sorted(VALIDATION_ISSUERS.items())
    }


@dataclass(frozen=True)
class StudyFrame:
    """What the primary study is about, from the frozen record alone: the
    VALIDATION companies (sorted) and the reporting window."""

    company_ids: tuple[str, ...]
    window_start: dt.datetime
    window_end: dt.datetime


def study_frame() -> StudyFrame:
    record = preregistration_004()
    validation = tuple(sorted(selection_draw_004().validation_selected_company_ids))
    if set(validation) != set(VALIDATION_ISSUERS):
        raise ValueError("the drawn VALIDATION companies differ from the frozen VALIDATION issuers")
    return StudyFrame(company_ids=validation, window_start=record.reporting_window_start, window_end=record.reporting_window_end)


def price_plan() -> PrimaryPricePlan:
    """The frozen primary price plan (P1, P4): the VALIDATION companies in
    sorted order, then SPY, each under its frozen ticker, over the one window
    derived from the frozen reporting window and the frozen NYSE calendar."""
    frame = study_frame()
    securities = (*frame.company_ids, MARKET_BENCHMARK_SECURITY_ID)
    if set(PRICE_TICKERS) != set(securities):
        raise ValueError("the frozen ticker mapping does not name exactly the frozen price securities")
    window = derive_price_window(
        window_start=frame.window_start, window_end=frame.window_end,
        calendar=nyse_calendar.nyse_trading_calendar(), horizon_sessions=OUTCOME_HORIZON_SESSIONS,
    )
    return PrimaryPricePlan(securities=securities, tickers=tuple((s, PRICE_TICKERS[s]) for s in securities), window=window)


def _plain(value: Any) -> Any:
    return p3._plain(value)


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_protocol_004() -> dict:
    record = preregistration_004()
    plan = next(iter(acquisition_plans().values()))
    choices = OWNER_CHOICES
    return {
        "record": {f.name: _plain(getattr(record, f.name)) for f in dataclasses.fields(record)},
        "supersedes_preregistration_id": SUPERSEDES_PREREGISTRATION_ID,
        "amendment_reason": _AMENDMENT_REASON,
        "amendment_exposure_attestation": _EXPOSURE_ATTESTATION,
        "draw_id": DRAW_ID,
        "reporting_window_days": REPORTING_WINDOW_DAYS,
        "validation_issuers": {t: {"cik": cik, "title": title} for t, (cik, title) in sorted(VALIDATION_ISSUERS.items())},
        "validation_issuers_source": p3._ISSUER_SOURCE,
        "owner_choices": _plain(dataclasses.asdict(choices)),
        "thesis_scope": "B: Change Discovery, the raw-change screen and Benchmarks A/B only. No theses, decisions or "
                        "expected events; thesis provenance NOT_APPLICABLE; INTERPRETATION and ATTENTION not evaluated.",
        "source_types": {
            "evidence_tier": {t: _plain(SOURCE_TYPE_EVIDENCE_TIER.get(t)) for t in (
                "SEC_8K_ITEM_2_02_EXHIBIT", "IR_EARNINGS_RELEASE", "SEC_XBRL_FILING", "SEC_EXHIBIT", "IR_RELEASE",
            )},
            "representation_source_type": {"SEC_ITEM_2_02_EXHIBIT": "SEC_8K_ITEM_2_02_EXHIBIT"},
        },
        "availability": {
            "evidence_kinds": [k.value for k in AvailabilityEvidenceKind],
            "lower_bound_kinds": ["ITEM_2_02_ANNOUNCEMENT_STATEMENT"],
            "upper_bound_kinds": ["EDGAR_ACCEPTANCE"],
            "combination": "earliest = max(lower bounds); latest = min(upper bounds); earliest > latest is a conflict",
            "date_only": "lower bound 00:00 America/New_York for a US issuer (business address in one of the 50 states or "
                         "DC); otherwise 00:00 at UTC+14; upper bound 24:00 at UTC-12; a stated zone overrides both",
            "us_states_and_dc": sorted(edgar._US_STATES_AND_DC),
            "never_evidence": ["8-K cover date of earliest event reported", "EDGAR filing date", "period of report",
                               "fiscal period end", "submissions acceptanceDateTime", "retrieval or file times"],
            "representation_latest": "an SEC exhibit copy's own EDGAR acceptance only; an Item 2.02 statement is never "
                                     "representation evidence",
            "eligibility_statuses": [s.value for s in EligibilityStatus],
            "eligible_if": "EXACT: window_start <= t < window_end; BOUNDED or DATE_ONLY: window_start <= earliest and "
                           "latest < window_end; UNKNOWN or conflict: never",
        },
        "body_selection": {
            "representation_kinds": [RepresentationKind.SEC_ITEM_2_02_EXHIBIT.value],
            "exhibit_precedence": "EX-99.1; otherwise the lowest-numbered Exhibit 99, a bare EX-99 counting as the lowest",
            "exhibit_type_pattern": edgar._EX99.pattern,
            "official_formats": list(edgar._OFFICIAL_FORMATS),
            "t_eval": "the minimum representation latest over the permitted copies (lag 0)",
            "body": "the highest-precedence permitted copy whose representation latest <= T_eval",
            "engine_timestamp": "the body's representation latest",
        },
        "selection": {"documents_per_company": 2, "order": ["latest", "earliest", "edgar_accession"],
                      "settle_delay_days": plan.settle_delay.days,
                      "issuer_filed": "the issuer's frozen CIK among the filing index page's filers (Q1)"},
        "baselines": {
            "count": plan.baseline_count,
            "rule": "the company's other qualifying announcements (eligibility table without the window: not UNKNOWN, "
                    "not conflicting) with latest(b) < earliest(target), most recent 4 by latest, each read through its "
                    "highest-precedence permitted copy public by the target's T_eval; never chosen by content",
        },
        "unavailability_reasons": [r.value for r in UnavailabilityReason],
        "acquisition": {
            "boundary": "SEC EDGAR only: the submissions index and its older pages, filing index pages, each 8-K's own "
                        "primary document, and the chosen exhibit bodies. Never a price, an outcome, an IR page, or a "
                        "body before its authorizing slot or baseline-selection record is published.",
            "parser_id": edgar.PARSER_ID, "converter_id": text.CONVERTER_ID,
            "capture_kinds": [k.value for k in CaptureKind],
            "lookback_days": plan.lookback_days, "latest_filing_date_margin_days": 4,
            "candidate_filing": "form exactly 8-K, item 2.02 among its items, filing date in [window_start - lookback, "
                                "window_end + 4 days]",
            "accepted_time_zone": "America/New_York, DST-aware; nonexistent or ambiguous local times are refused",
            "item_2_02_heading_pattern": edgar._ITEM_HEADING.pattern,
            "item_2_02_signature_pattern": edgar._SIGNATURE.pattern,
            "item_2_02_date_pattern": edgar._STATEMENT_DATE.pattern,
            "text_conversion": {"block_tags": sorted(text._BLOCK_TAGS), "cell_tags": sorted(text._CELL_TAGS),
                                "skipped_tags": sorted(text._SKIPPED_TAGS),
                                "decoding": "BOM, HTTP charset, meta charset, strict UTF-8, then Windows-1252"},
            "transport": f"{TRANSPORT_COMPONENT_ID}: separately identified and frozen as the transport identity in the freeze "
                         "ledger; every primary capture is made by the frozen HttpTransport that capture itself uses for the "
                         "capture kind (no caller transport is accepted, not even an instance of the frozen class), carries "
                         "the frozen transport identity, and a changed transport can never produce a primary capture",
            "namespaces": "every acquisition and price record lives in its binding's own namespace and records that binding",
            "plans": "under a primary binding every acquisition step runs only under the company's frozen plan "
                     "(acquisition_plans(): the frozen issuer CIK, reporting window, lookback, settle delay, slot count and "
                     "baseline count); any other plan is refused before anything is fetched or recorded",
        },
        "engine": {
            "mode": "RESEARCH", "materiality_rule": None, "max_baseline_periods": 8, "extraction_fn": None,
            "partition": "VALIDATION", "evidence_provenance": "GENUINE_HISTORICAL", "thesis_provenance": "NOT_APPLICABLE",
            "company_id_equals_security_id": True, "as_of": "T_eval", "ingested_and_recorded_at": "actual processing time",
            "bundle": "fresh repositories holding only the target body and its baseline bodies",
            "extractions": "derived only from persisted, published SUCCEEDED attempts in the binding's primary namespace, "
                           "started by the verified runtime and issued by primary_extract_document",
            "primary_runner": "run_primary_case only: it takes no document or text, reads its issued AcquiredCase itself, and "
                              "re-verifies, for the target and every baseline: the published SLOT or BASELINE_SELECTION "
                              "authorization, with the slot and the baseline selection re-derived under the frozen plan; the "
                              "ANNOUNCEMENT re-derived from its captures with the frozen issuer CIK; the BODY_CAPTURE; the raw "
                              "CAPTURE and its published blob; the exact body hash; the frozen transport identity; capture after "
                              "authorization; and the text re-derived under the frozen converter. It takes no processing "
                              "time (the actual time is used), and its run is recorded only under its acquired case's slot "
                              "and announcement",
        },
        "metric_definitions": {
            "available_at": METRIC_DEFINITIONS_AVAILABLE_AT.isoformat(),
            "definitions": [list(d) for d in FROZEN_METRIC_DEFINITIONS], "unit": None,
        },
        "extraction": {
            "prompt_id": EXTRACTION_PROMPT_003.prompt_id, "prompt_sha256": EXTRACTION_PROMPT_003.prompt_sha256,
            "prompt_system": EXTRACTION_PROMPT_003.system, "prompt_user_template": EXTRACTION_PROMPT_003.user_template,
            "response_schema": _plain(RESPONSE_SCHEMA), "response_schema_sha256": response_schema_sha256(),
            "model_id": EXTRACTOR_CONFIG_004.model_id,
            "output_affecting_parameters": EXTRACTOR_CONFIG_004.output_affecting_parameters(),
            "max_attempts_total_per_identity": EXTRACTOR_CONFIG_004.max_attempts,
            "terminal_policy": "the first completed run is terminal (SUCCEEDED, or EXTRACTION_FAILED after the frozen "
                               "retry policy); later runs replay it with zero provider calls",
            "retryable_failure_kinds": sorted(k.value for k in (
                FailureKind.TRANSPORT, FailureKind.RATE_LIMITED, FailureKind.SERVER_ERROR, FailureKind.REFUSAL,
                FailureKind.NON_JSON, FailureKind.SCHEMA_VIOLATION,
            )),
            "retryable_http_statuses": "408, 409, 429 and 5xx",
            "operator_errors": "a request never sent (a connect failure of the SDK's own HTTP library: httpx2 for SDK "
                               "1.11.0, or httpx) or refused for credentials (HTTP 401/403) closes the attempt as "
                               "ATTEMPT_NOT_SENT, consumes no budget and aborts the run",
            "primary_issuance": "a primary attempt is issued only by primary_extract_document, which takes no provider, "
                                "clock or sleep, builds the frozen AnthropicMessagesProvider itself, uses the real UTC clock "
                                "and the frozen backoff, records the verified runtime and its own issuance, and writes only "
                                "extraction/<preregistration id>/<identity>; records written with any other provider live in "
                                "extraction/<identity> and are never read by a primary case",
            "abandoned_attempts": "an attempt started on this store and never closed counts against the budget; one "
                                  "started by another host stops the run until an attested abandonment",
            "backoff_seconds": [30, 120], "backoff_cap_seconds": 900,
            "claims": "a per-identity lease across threads (lock) and processes (flock), re-checked after acquisition; "
                      "across hosts, the start record is pushed before the call",
            "anthropic_sdk_version": FROZEN_ANTHROPIC_SDK_VERSION,
            "model_unavailable": "remaining documents are EXTRACTION_FAILED, never substituted",
            "validator_id": VALIDATOR_ID,
            "units": list(UNITS), "comparison_bases": list(COMPARISON_BASES), "scopes": list(SCOPES),
            "value_kinds": [v.value for v in ValueKind], "period_scopes": [p.value for p in PeriodScope],
            "scale_factors": dict(SCALE_FACTORS), "scale_aliases": _plain(SCALE_ALIASES),
            "allowed_combinations": _plain(ALLOWED_COMBINATIONS),
            "materialized_metric_types": list(MATERIALIZED_METRIC_TYPES),
            "claim_only_metric_types": list(CLAIM_ONLY_METRIC_TYPES),
            "canonical_forms": _plain(CANONICAL_FORMS),
        },
        "durable_records": _plain(dataclasses.asdict(choices.durable_record_destination)),
        "canonical_records": {
            "invariant": "canonical acquisition -> canonical extraction -> persisted CASE_RUN -> persisted labels and "
                         "LABEL_LOCK -> canonical prices -> persisted OUTCOME -> deterministic primary analysis -> "
                         "persisted PRIMARY_RESULTS; the frozen records repository is the single source of truth",
            "decision": "A1-A6 directed by the repository owner (hemu9) on 2026-10-05, in session: the persisted "
                        "canonical-record architecture, not analysis-time re-execution",
            "cases": "cases/<preregistration id>/<company>/slot-<n>: CASE_STARTED (the frozen processing time, published "
                     "before execution) then exactly one CASE_RUN (case, company, slot, announcement, SLOT and "
                     "BASELINE_SELECTION record hashes, document capture hashes, extraction terminal and attempt "
                     "provenance, candidate summaries with the full candidate hash, screenings, Benchmark A, verified "
                     "runtime), written only by primary_case.run_primary_case, never for a slot recorded UNAVAILABLE; a "
                     "rerun replays it",
            "labels": "labels/<preregistration id>: an optional SECOND_LABELLER before any label, then REFERENCE_LABEL, "
                      "REFERENCE_STEP_COMPLETED and CANDIDATE_LABEL records (revisions, retractions and exposure "
                      "attestations included), each time-stamped when recorded and naming a canonical case and "
                      "candidate, then one terminal LABEL_LOCK committing to the persisted label-set hash and count, "
                      "recorded only after the study close and once every evaluable slot has its CASE_RUN; the ledger "
                      "is rebuilt from the stream, never taken from a caller; prices use only this lock",
            "outcomes": "outcomes/<preregistration id>/<company>/slot-<n>: exactly one OUTCOME per SCREENED_IN candidate "
                        "of the slot's CASE_RUN, measured from that CASE_RUN, its exact SLOT record, the canonical "
                        "LABEL_LOCK and the canonical price bundle (case-run, slot, screening, label-lock and bundle "
                        "references, status, anchor, event session, return vector, visible observations and their "
                        "hashes, verified runtime); a measured candidate is replayed",
            "analysis": "compute_primary_results(binding, store) takes no caller study contents: companies from the "
                        "frozen draw, the window from the frozen record, the frozen NYSE calendar, slots and "
                        "unavailabilities from the acquisition streams (each company's slot state re-derived at its "
                        "final submissions view), cases, labels, lock and outcomes from their canonical records, the "
                        "verified runtime and the actual time; it refuses any missing, duplicate, foreign, unpublished, "
                        "inconsistent or unexpected record, never analysing a subset; every case's announcement, cutoff, "
                        "target, documents and extractions and every outcome are re-derived from the canonical records "
                        "and must match",
            "results": "results/<preregistration id>: exactly one PRIMARY_RESULTS record (input record hashes, label-set "
                       "hash, completeness, every frozen headline metric overall, per company and for COMPLETE "
                       "companies only, Benchmark B, exposed-label count, second-labeller agreement when registered, "
                       "verified runtime, computed_at); any later computation must reproduce it exactly or is refused",
            "capabilities": "each namespace is written only by its owning module (primary_case, labels, outcomes, "
                            "analysis) through the record store's capability check; non-primary work keeps its "
                            "caller-held objects, which a primary binding refuses",
        },
        "durable_records_enforcement": "one canonical study history: every primary entry point (acquisition steps and "
                                       "captures, the canonical study state, extraction and its replay, primary case runs "
                                       "and their reads, every label step and the label lock, price acquisition and the "
                                       "price bundle, outcome measurement and reads, and the primary analysis) refuses a "
                                       "store unless it is the frozen "
                                       "RecordStore with the frozen GitPublisher on the same clone, and every "
                                       "effective fetch URL and every effective push URL of its publisher's remote is the "
                                       "frozen repository (credentials stripped; for a network URL a trailing slash and one "
                                       "trailing .git ignored; scheme, host, port, owner and name exact, so SSH is refused), "
                                       "its remote-tracking refspec is Git's default, and its publisher branch is the frozen "
                                       "branch; a store whose destination cannot be established is refused; any number of "
                                       "clones and hosts of that one repository coordinate through it",
        "runtime": {
            "processing_component": f"{PROCESSING_COMPONENT_ID}: every file under src/investment_engine except byte-code "
                                    "caches, dotfiles, the freeze ledger and the transport",
            "excluded_paths": sorted(LEDGER_RELATIVE_PATHS | TRANSPORT_RELATIVE_PATHS),
            "transport_component": f"{TRANSPORT_COMPONENT_ID}: the files {sorted(TRANSPORT_RELATIVE_PATHS)}",
            "requirement": "primary results only from a clean git checkout whose processing manifest and transport manifest "
                           "equal the frozen processing and transport identities recorded in the freeze ledger; the "
                           "runtime attestation is recorded on every primary run artifact and every extraction start",
        },
        "screen": {
            "screen_id": SCREEN_ID,
            "first_match": [
                "comparability_status != COMPARABLE -> SCREENING_UNKNOWN (NOT_COMPARABLE)",
                "evidence_quality != HIGH -> SCREENING_UNKNOWN (EVIDENCE_NOT_HIGH)",
                "direction == UNCHANGED -> SCREENED_OUT (UNCHANGED)",
                "direction in {INCREASE, DECREASE} -> SCREENED_IN",
            ],
            "benchmark_a": "the SCREENED_IN set",
        },
        "outcomes": {
            "calendar_content_hash": nyse_calendar.calendar_content_hash(),
            "calendar_holidays": [d.isoformat() for d in nyse_calendar.NYSE_HOLIDAYS],
            "calendar_early_closes": [d.isoformat() for d in nyse_calendar.NYSE_EARLY_CLOSES],
            "calendar_source": {"url": nyse_calendar.SOURCE_URL, "captured_at": nyse_calendar.CAPTURED_AT.isoformat(),
                                "html_sha256": nyse_calendar.SOURCE_HTML_SHA256},
            "horizon_sessions": OUTCOME_HORIZON_SESSIONS, "market_benchmark_security_id": MARKET_BENCHMARK_SECURITY_ID,
            "sector_benchmark": None, "classification_rule": None,
            "event_session": "first sessions whose close is at or after earliest and latest; if they differ, "
                             "EVENT_SESSION_AMBIGUOUS with no vector; otherwise anchor = latest, S = that session",
            "outcome_as_of": "close of session S+5",
            "prices": f"{PRICE_SOURCE}, captured once after the label lock through the frozen transport; every capture "
                      "and its blob published to the durable store before use; every observation derived from a capture "
                      "retrieved after the lock with ingested_at = its retrieval time; the repricing engine serves only "
                      "the bundle's sealed observations; split-history rule unchanged; never backfilled",
            "price_plan": price_plan().to_json_dict(),
            "price_boundary_decision": "P1-P5 directed by the repository owner (hemu9) on 2026-10-05, in session: freeze "
                                       "the security universe and ticker mapping, capture each security once per label "
                                       "lock, derive every capture from the published price stream, freeze the request "
                                       "window, and derive split history from captured provider evidence, failing closed",
            "price_securities": "exactly the frozen VALIDATION companies (company_id == security_id), in sorted order, "
                                "then the market benchmark SPY; each under its frozen ticker (PRICE_TICKERS); no ticker is "
                                "ever supplied by a caller",
            "price_window": "one request window for every security: from the session immediately preceding the first "
                            "session closing at or after reporting_window_start (the earliest possible event session) "
                            f"through session S+{OUTCOME_HORIZON_SESSIONS} after the first session closing at or after "
                            "reporting_window_end (the latest possible event session), on the frozen NYSE calendar; "
                            "period1 = 00:00 America/New_York on the first session, period2 = 00:00 America/New_York on "
                            "the day after the last; never caller-supplied",
            "price_capture": "prices only after the one canonical LABEL_LOCK of the label stream, never a caller's lock; "
                             "per security, exactly one PRICE_SERIES attempt and then exactly one SPLIT_HISTORY attempt "
                             "under that lock, each recorded and published before its request; a second attempt is "
                             "refused; a failed, interrupted or unusable attempt is kept as that security's explicit "
                             "failure and never re-sampled",
            "price_bundle": "built only by primary_price_bundle from the binding's published price stream: no caller "
                            "captures, pairings, split decisions, calendar or methodology version; every record must "
                            "belong to the frozen plan, every member's two attempts must be closed, and every member's "
                            "status (failures included) is recorded in the bundle; methodology "
                            f"{PRIMARY_METHODOLOGY_VERSION} and the frozen NYSE calendar; outcomes use the bundle's own "
                            "calendar",
            "split_history": "derived, never supplied: a bar is backdated to its session close only if the security's own "
                             "SPLIT_HISTORY capture (the provider's events=split chart for the security's ticker from "
                             f"period1 through period2={SPLIT_HISTORY_PERIOD2}, i.e. its latest session), retrieved at or "
                             "after the price capture, is one well-formed result for that ticker whose bars start no "
                             "later than the price series and reach the last session closed before the price capture, "
                             "and lists no split; otherwise every bar of that security is only available from its "
                             "ingestion (fail closed). The provider reports a split in the requested range under "
                             "events.splits and omits the key otherwise (checked on 2026-10-05 on WMT, an excluded "
                             "DEVELOPMENT company: its 2024-02-26 3:1 split is reported)",
        },
        "labels": {
            "label_schema_id": LABEL_SCHEMA_ID, "primary_labeller_id": choices.primary_labeller_id,
            "second_labeller_policy": p3.SECOND_LABELLER_POLICY,
            "reference_metric_types": list(REFERENCE_METRIC_TYPES),
            "reference_directions": [d.value for d in ReferenceDirection], "relevance": [r.value for r in RelevanceLabel],
            "action": [a.value for a in ActionLabel], "tri_state": [t.value for t in TriState],
            "reason_codes": [c.value for c in ReasonCode],
            "shown": "metric, current and prior values with quotes and documents, comparability, direction",
            "hidden": "screen disposition, Benchmark B, prices, returns, news, later documents, the other labeller",
            "order": "reference step per target first; candidate step only after it; one global label lock at study "
                     "close before any price is acquired",
            "blinding": "every record carries the labeller's attestation of no post-release price, return or news "
                        "exposure; exposed records are kept, flagged and excluded from primary results; primary results "
                        "use the last attested label of each append-only revision chain",
        },
        "analysis_plan": p3._ANALYSIS_PLAN,
        "development_acceptance": {
            "criteria": ["A1 every target extraction reaches a SUCCEEDED terminal record",
                         "A2 every known answer is materialized with the expected form and value",
                         "A3 MCD's Q1 FY2026 case built from acquisition records is a COMPARABLE 5.7 -> 3.8 candidate, "
                         "PENDING / NEEDS_RESEARCH and SCREENED_IN",
                         "A4 a full rerun makes zero provider calls"],
            "summary_sha256": _file_sha256(DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH),
        },
        "freeze_rules": {
            "validity": "The earliest GitHub server-side record of freeze commit S must be at or before preregistered_at "
                        "= reporting_window_start = T4. Git dates are never evidence.",
            "governance": "-004 governs only once merged to master with content hash equal to H and processing and "
                          "transport identities equal to the frozen ones, all recorded in the append-only freeze ledger.",
            "runtime": "The FREEZE and GOVERNANCE ledger entries record the processing identity and the transport "
                       "identity; binding_for issues a primary binding only after verifying the running implementation "
                       "against both from a clean checkout; primary artifacts record that runtime.",
            "later_code": "Any later change to the processing implementation or the transport yields a different "
                          "processing or transport identity and can never produce primary -004 results.",
            "amendments": p3._FREEZE_RULES["amendments"],
            "history": "-001, -002 and -003 are preserved verbatim with their SHAs; -003 issues no primary binding.",
            "ledger": "The freeze ledger is evidence about the frozen artifact and is not part of H.",
        },
    }


def content_hash_004() -> str:
    """`H`. Refuses until T4 is declared and the owner choices match the
    implementation."""
    _declared()
    if (OWNER_CHOICES.extraction_model_id, OWNER_CHOICES.extraction_effort) != (EXTRACTOR_CONFIG_004.model_id, EXTRACTOR_CONFIG_004.effort):
        raise ValueError("the owner's extraction choices differ from EXTRACTOR_CONFIG_004")
    return canonical_hash(frozen_protocol_004())


def _instant(value: str) -> dt.datetime:
    return p3._instant(value)


def binding_for(
    *, require_governing: bool = True, path: Path = p3.FREEZE_LEDGER_PATH, package_root: Path = PACKAGE_ROOT,
    repository_root: Path = REPOSITORY_ROOT,
) -> PreregistrationBinding:
    """The only source of a primary -004 binding. It requires:

    - a VALID freeze entry whose earliest server-side record is at or before
      the declared T4, which equals the code's;
    - a content hash equal to `H` recomputed now;
    - frozen processing and transport identities on the freeze entry;
    - unless `require_governing=False`, a GOVERNANCE entry with the same `H`
      and the same two identities;
    - the running implementation verified against both frozen identities,
      from a clean checkout (F7, F11).

    The binding is then registered as verified in this process."""
    entries = p3.load_freeze_ledger(path)
    freeze = next((e for e in entries if e["preregistration_id"] == PREREGISTRATION_ID and e["entry_type"] == "FREEZE"), None)
    if freeze is None:
        raise p3.FreezeLedgerError(f"{PREREGISTRATION_ID} has no freeze entry; it is not frozen")
    if freeze["validity"] != "VALID":
        raise p3.FreezeLedgerError(f"{PREREGISTRATION_ID}'s freeze is {freeze['validity']}")
    declared = _instant(freeze["declared_preregistered_at"])
    if declared != _declared():
        raise p3.FreezeLedgerError("the ledger's declared preregistered_at differs from the code's")
    if not _instant(freeze["earliest_server_side_record_at"]) <= declared:
        raise p3.FreezeLedgerError("the freeze commit's earliest server-side record is after the declared preregistered_at")
    current = content_hash_004()
    if freeze["content_hash"] != current:
        raise p3.FreezeLedgerError("the frozen content hash differs from the code's current content hash")
    processing_identity = freeze.get("processing_identity")
    transport_identity = freeze.get("transport_identity")
    if not processing_identity or not transport_identity:
        raise p3.FreezeLedgerError("the freeze entry must record both the processing identity and the transport identity")
    if require_governing:
        governance = next(
            (e for e in entries if e["preregistration_id"] == PREREGISTRATION_ID and e["entry_type"] == "GOVERNANCE"), None,
        )
        if governance is None:
            raise p3.FreezeLedgerError(f"{PREREGISTRATION_ID} does not govern yet: it is not recorded as merged to master")
        if (
            governance["content_hash"] != current or governance.get("processing_identity") != processing_identity
            or governance.get("transport_identity") != transport_identity
        ):
            raise p3.FreezeLedgerError("the merged content hash, processing identity or transport identity differs from the frozen one")
    attestation = verify_runtime(
        processing_identity, transport_identity, package_root=package_root, repository_root=repository_root,
    )
    binding = PreregistrationBinding(PREREGISTRATION_ID, freeze["commit_sha"], current, processing_identity, transport_identity)
    _register_verified_primary_binding(binding, attestation)
    return binding
