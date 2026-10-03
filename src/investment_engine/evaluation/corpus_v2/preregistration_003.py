"""CORPUS-V2-PREREGISTRATION-003: the complete, frozen Corpus V2 protocol.

`-003` supersedes `-002` (which superseded `-001`). It keeps every
company-selection input unchanged, so `CORPUS-V2-DRAW-003` reproduces the
same companies. It freezes the complete case-construction protocol that
`-002` left open, and it moves the window to start at its own freeze. The
approved design is written out in `docs/CORPUS_V2_PREREGISTRATION_003.md`.

**What is frozen, and how it is checked.** The content hash `H` covers:

- the preregistration record;
- every frozen rule and value: source types and tiers, availability evidence
  and eligibility, body selection, baselines, the partial-document rule,
  engine configuration and MetricDefinitions;
- the extraction contract: prompt, response schema, model, parameters,
  vocabularies and canonical forms;
- the raw-change screen;
- the timing and outcome rules, including the NYSE calendar data;
- the label protocol, including the named primary labeller;
- the analysis plan;
- the DEVELOPMENT acceptance criteria and their recorded summary.

`H` is recomputed from the code's own constants every time a binding is
issued. Changing any frozen element therefore changes `H`, and
`binding_for` then refuses to issue the frozen binding.

**Freeze, validity and governance** (all from the append-only freeze ledger,
`freeze_ledger.json`):

- *Valid:* the earliest GitHub server-side record of the freeze commit `S`
  is at or before `preregistered_at` = `reporting_window_start` = `T₃`.
  Git author and committer dates are never evidence.
- *Governing:* only once merged to `master` with the same `H`.
- *Bound:* every primary artifact carries (id, `S`, `H`) as a
  `PreregistrationBinding`, and only `binding_for` issues one.

The ledger is append-only evidence about the frozen artifact. It is not part
of `H`: recording `S` and `H` inside the hashed content would be
self-referential. It is appended only after the freeze, by a ledger-only
change that touches nothing `H` covers.

Nothing here acquires, fetches or reads any target-period document,
price or outcome."""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Optional

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery.comparison_semantics import PeriodScope, ValueKind
from investment_engine.change_discovery.materiality import SOURCE_TYPE_EVIDENCE_TIER
from investment_engine.evaluation.corpus_v2 import nyse_calendar
from investment_engine.evaluation.corpus_v2.availability import (
    AvailabilityEvidenceKind,
    EligibilityStatus,
    RepresentationKind,
    UnavailabilityReason,
)
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.cases import FROZEN_METRIC_DEFINITIONS, METRIC_DEFINITIONS_AVAILABLE_AT
from investment_engine.evaluation.corpus_v2.extraction import (
    ALLOWED_COMBINATIONS,
    CANONICAL_FORMS,
    CLAIM_ONLY_METRIC_TYPES,
    COMPARISON_BASES,
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_003,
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
from investment_engine.evaluation.corpus_v2.outcomes import MARKET_BENCHMARK_SECURITY_ID, OUTCOME_HORIZON_SESSIONS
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
    "PRIMARY_LABELLER_ID",
    "DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH",
    "FREEZE_LEDGER_PATH",
    "preregistration_003",
    "selection_draw_003",
    "frozen_protocol_003",
    "content_hash_003",
    "FreezeLedgerError",
    "load_freeze_ledger",
    "binding_for",
]

PREREGISTRATION_ID = "CORPUS-V2-PREREGISTRATION-003"
SUPERSEDES_PREREGISTRATION_ID = "CORPUS-V2-PREREGISTRATION-002"
DRAW_ID = "CORPUS-V2-DRAW-003"

PREREGISTERED_AT = dt.datetime(2026, 10, 3, 12, 0, tzinfo=dt.timezone.utc)
"""`T₃`: a declared upper bound on the freeze instant, and the window start.
The freeze commit's earliest server-side record must not be later."""

REPORTING_WINDOW_DAYS = 270

EXCLUDED_COMPANY_IDS: tuple[str, ...] = (
    "AAPL", "AMGN", "DOW", "DOW-PRICING-BRIDGE", "HD", "HON", "HON-BRIDGE", "JNJ", "JPM", "MCD", "MCD-BRIDGE",
    "MERCK", "MRK", "SMG", "TRV", "UNH", "WMT",
)
"""`-002`'s exclusions, unchanged. `-002` derived them by building the
DEVELOPMENT corpus in test code. `src/` cannot import tests, so they are a
literal here, and a test checks the literal against that same derivation."""

_UNIVERSE_SOURCE = "docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md section 2 (DJIA-30 as of 2023-12-31)"
_EXCLUSION_RATIONALE = (
    "Union of CORPUS_V1_EXPOSED_COMPANY_IDS (all 10 Open-World Discovery Corpus V1 companies), "
    "the MRK/MERCK real-XBRL-data exposure, and every company_id used to construct any of the 13 "
    "DEVELOPMENT HistoricalEvaluationCases."
)
_PRIMARY_SOURCE_HIERARCHY = (
    "Prefer the real SEC EDGAR EX-99.1 exhibit; fall back to the company's own IR press release for the identical "
    "filing if none is separately exhibited (Corpus V1's own precedent for HD)."
)
_DOCUMENT_TYPE = (
    "A quarterly results announcement qualifies only if, from metadata alone and before any body is opened: "
    "(Q1) it is filed by the selected company itself, under its frozen CIK; "
    "(Q2) it is an original Form 8-K (not an 8-K/A) furnished under Item 2.02; "
    "(Q3) its permitted copies are the 8-K's EX-99.1, otherwise its lowest-numbered EX-99.x, and the issuer's own IR "
    "release of the same announcement (newswire copies are availability evidence only, never a body; amendments, "
    "corrections and re-issues are recorded but never a body); "
    "(Q4) its announcement availability envelope is ELIGIBLE under the frozen eligibility table: the whole envelope "
    "lies in [reporting_window_start, reporting_window_end)."
)
_MISSING_DOCUMENT_RULE = (
    "Slots are the company's first two eligible announcements by (latest, earliest, EDGAR accession); later eligible "
    "ones are QUALIFYING_NOT_SELECTED and never targets. Each slot is recorded append-only from metadata before its "
    "body is opened, and is never reassigned or refilled. A slot becomes UNAVAILABLE only if no permitted copy is "
    "knowable, or the text cannot be obtained, is corrupt, or its version identity cannot be resolved, recorded with "
    "evidence when it occurs. At window end, k available slots: k=2 COMPLETE; k=1 PARTIAL, the one document evaluated "
    "like any other; k=0 NO_EVALUABLE_DOCUMENT, the company stays in the denominator. No replacement from the reserve "
    "or outside the frozen population, no per-company widening of the window, no refill. Engine or extraction failures "
    "are outcomes, never grounds for exclusion. The document case is the unit of evaluation; the company is the unit "
    "of sampling and clustering."
)

VALIDATION_ISSUERS: Mapping[str, tuple[int, str]] = {
    "AXP": (4962, "AMERICAN EXPRESS CO"),
    "BA": (12927, "BOEING CO"),
    "CSCO": (858877, "CISCO SYSTEMS, INC."),
    "DIS": (1744489, "Walt Disney Co"),
    "GS": (886982, "GOLDMAN SACHS GROUP INC"),
    "IBM": (51143, "INTERNATIONAL BUSINESS MACHINES CORP"),
    "MMM": (66740, "3M CO"),
    "MSFT": (789019, "MICROSOFT CORP"),
    "PG": (80424, "PROCTER & GAMBLE Co"),
    "V": (1403161, "VISA INC."),
}
"""The VALIDATION issuers' CIKs and titles, frozen from SEC's own
`company_tickers.json`. The source is the copy captured on 2026-09-24 into
`data/corpus_v1/company_tickers.json`, sha256 below. Only identifier rows
were read from it."""
_ISSUER_SOURCE = {
    "source": "https://www.sec.gov/files/company_tickers.json (SEC)",
    "local_copy": "data/corpus_v1/company_tickers.json",
    "local_copy_sha256": "357320d31017d07c21dbbe75c163b7da5d9026c1c307f41352a0b092093e86af",
}

PRIMARY_LABELLER_ID: Optional[str] = "hemu9"
"""The owner-designated primary human labeller (the repository owner,
GitHub handle `hemu9`, designated 2026-10-03 under the blinding commitment).
`content_hash_003` refuses to hash an unnamed labeller."""
SECOND_LABELLER_POLICY = (
    "Optional. A second labeller, if any, is registered on the ledger before their first label, works blind to the "
    "primary labeller, and is reported per labeller; disagreements are LABEL_DISPUTED, never averaged. Primary "
    "results use the primary labeller only."
)

_PACKAGE_DIR = Path(__file__).resolve().parent
DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH = _PACKAGE_DIR / "development_acceptance_003.json"
FREEZE_LEDGER_PATH = _PACKAGE_DIR / "freeze_ledger.json"

_AMENDMENT_REASON = (
    "-002 froze company selection and a window only. It left the case-construction protocol open (extraction, "
    "theses, baselines, evaluation dates and horizons, labels) and had no screening convention. It typed sources with "
    "role-less labels. Its window-membership rule rested on undefined timestamps. -003 freezes the complete protocol: "
    "no materiality rule plus an evaluation-only raw-change screen, availability envelopes, representation "
    "knowability, a single-call extraction contract with typed comparison semantics, explicit evaluation and outcome "
    "times, tri-state thesis provenance, labels, the analysis plan and the freeze rules. Its window starts at its own "
    "freeze and runs for 270 days. Company selection is unchanged."
)
_EXPOSURE_ATTESTATION = (
    "Before this freeze, no process fetched, read or inspected any target-period document body, results release, "
    "price, return or outcome for any of the 18 eligible companies (the 10 VALIDATION and the 8 reserve companies). "
    "The same holds for their pre-window releases. Inspected: the 18 company identities; the VALIDATION issuers' "
    "rows (CIK, ticker, title) in SEC's company_tickers.json; NYSE's published holiday calendar; and DEVELOPMENT "
    "(Corpus V1) documents of excluded companies only. The extraction prompt was written and tested only on those "
    "DEVELOPMENT documents. Disclosure: the designing model holds general public background knowledge of these "
    "companies from before its training cutoff (June 2026, before any target period). It briefly considered which "
    "metrics some of them typically report, and set that aside: metric scope follows a cohort-independent rule."
)

_ANALYSIS_PLAN = {
    "primary_results": [
        "In-scope recall: the primary labeller's attested reference developments of a materialized type "
        "(ORDERS, BACKLOG, COMPARABLE_SALES, PRICING) matched by a SCREENED_IN candidate of the same target slot and "
        "metric type, as n/d.",
        "All-scope recall: the same numerator over every attested reference development (claim-only and "
        "OUT_OF_SCOPE included), as n/d.",
        "Screen precision: SCREENED_IN candidates whose effective primary label is RELEVANT_INTERESTING, over "
        "SCREENED_IN candidates with an effective label, as n/d.",
        "Extraction accuracy: effective labels with extraction_correct TRUE over TRUE plus FALSE, as n/d.",
        "Corpus V2 Benchmark B: repricing vectors grouped by label class, descriptive only (counts and medians).",
        "Completeness: COMPLETE / PARTIAL / NO_EVALUABLE_DOCUMENT counts; every selected company stays in the "
        "denominator.",
    ],
    "reporting": "Every figure as n/d, overall and per company; a COMPLETE-companies-only sensitivity reported "
                 "alongside. Exposed labels are counted and reported, never used in primary results.",
    "not_allowed": ["composite scores", "significance tests", "investment-edge claims", "pooling with DEVELOPMENT",
                    "post-hoc horizons or metrics"],
    "lock": "No aggregate result before study close: every company COMPLETE, or the window end, and in either case "
            "+5 NYSE sessions; then the label lock; then price acquisition; then outcomes; then the analysis, once.",
}

_FREEZE_RULES = {
    "validity": "The earliest GitHub server-side record (pull-request created_at or push event) of freeze commit S "
                "must be at or before preregistered_at = reporting_window_start = T3. Git author or committer dates "
                "are never evidence. The evidence is copied into the append-only freeze ledger.",
    "governance": "-003 governs only once merged to master with content hash equal to H; every primary artifact "
                  "records (id, S, H).",
    "later_code": "Any later change to code that touches targets produces post-freeze results only; they never "
                  "replace the primary result.",
    "amendments": "Any change at all needs a new, never-reused id, a supersedes link, a reason and an exposure "
                  "attestation; its window starts at or after its own freeze; no grandfathering; a company exposed "
                  "before the amendment loses VALIDATION status.",
    "history": "-001 and -002 are preserved verbatim with their SHAs.",
}


def preregistration_003() -> CorpusV2Preregistration:
    return CorpusV2Preregistration(
        preregistration_id=PREREGISTRATION_ID,
        methodology_version="methodology_v2.4",
        eligible_company_universe_source=_UNIVERSE_SOURCE,
        excluded_company_ids=EXCLUDED_COMPANY_IDS,
        exclusion_rationale=_EXCLUSION_RATIONALE,
        document_type=_DOCUMENT_TYPE,
        reporting_window_start=PREREGISTERED_AT,
        reporting_window_end=PREREGISTERED_AT + dt.timedelta(days=REPORTING_WINDOW_DAYS),
        documents_per_company=2,
        primary_source_hierarchy=_PRIMARY_SOURCE_HIERARCHY,
        missing_document_replacement_rule=_MISSING_DOCUMENT_RULE,
        sampling_method=SamplingMethod.SIMPLE_RANDOM_HASH_V1,
        validation_sample_size_target=10,
        unallocated_reserve_sample_size_target=8,
        random_seed="CORPUS_V2_PREREGISTRATION_001",
        preregistered_at=PREREGISTERED_AT,
    )


def selection_draw_003() -> CorpusV2SelectionDraw:
    return construct_corpus_v2_selection_draw(
        preregistration=preregistration_003(), draw_id=DRAW_ID, drawn_at=PREREGISTERED_AT, recorded_at=PREREGISTERED_AT,
    )


def _plain(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dt.datetime):
        return value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {str(_plain(k)): _plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    if isinstance(value, (frozenset, set)):
        return sorted(_plain(v) for v in value)
    return value


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_protocol_003() -> dict:
    """Every frozen -003 rule and value as plain data. Values are read from
    the implementing code's own constants, so the hash binds the code."""
    record = preregistration_003()
    record_fields = {f.name: _plain(getattr(record, f.name)) for f in dataclasses.fields(record)}
    return {
        "record": record_fields,
        "supersedes_preregistration_id": SUPERSEDES_PREREGISTRATION_ID,
        "amendment_reason": _AMENDMENT_REASON,
        "amendment_exposure_attestation": _EXPOSURE_ATTESTATION,
        "draw_id": DRAW_ID,
        "reporting_window_days": REPORTING_WINDOW_DAYS,
        "validation_issuers": {t: {"cik": cik, "title": title} for t, (cik, title) in sorted(VALIDATION_ISSUERS.items())},
        "validation_issuers_source": _ISSUER_SOURCE,
        "thesis_scope": "B: Change Discovery, the raw-change screen and Benchmarks A/B only. No theses, decisions or "
                        "expected events; thesis provenance NOT_APPLICABLE; INTERPRETATION and ATTENTION not evaluated.",
        "source_types": {
            "evidence_tier": {t: _plain(SOURCE_TYPE_EVIDENCE_TIER.get(t)) for t in (
                "SEC_8K_ITEM_2_02_EXHIBIT", "IR_EARNINGS_RELEASE", "SEC_XBRL_FILING", "SEC_EXHIBIT", "IR_RELEASE",
            )},
            "representation_source_type": {"SEC_ITEM_2_02_EXHIBIT": "SEC_8K_ITEM_2_02_EXHIBIT",
                                           "ISSUER_IR_RELEASE": "IR_EARNINGS_RELEASE"},
        },
        "availability": {
            "evidence_kinds": [k.value for k in AvailabilityEvidenceKind],
            "lower_bound_kinds": ["ITEM_2_02_ANNOUNCEMENT_STATEMENT"],
            "upper_bound_kinds": ["EDGAR_ACCEPTANCE", "ISSUER_CHANNEL_PUBLICATION"],
            "combination": "earliest = max(lower bounds); latest = min(upper bounds); earliest > latest is a conflict",
            "date_only": "lower bound 00:00 at UTC+14, upper bound 24:00 at UTC-12, unless the source states its zone",
            "never_evidence": ["8-K cover date of earliest event reported", "EDGAR filing date", "period of report",
                               "fiscal period end", "retrieval or file times"],
            "representation_latest": "SEC exhibit copy: its own EDGAR acceptance only; IR copy: its own issuer-channel "
                                     "upper bound only; an Item 2.02 statement is never representation evidence",
            "eligibility_statuses": [s.value for s in EligibilityStatus],
            "eligible_if": "EXACT: window_start <= t < window_end; BOUNDED or DATE_ONLY: window_start <= earliest and "
                           "latest < window_end; UNKNOWN or conflict: never",
        },
        "body_selection": {
            "precedence": {RepresentationKind.SEC_ITEM_2_02_EXHIBIT.value: 1, RepresentationKind.ISSUER_IR_RELEASE.value: 2},
            "t_eval": "the minimum representation latest over the permitted copies (lag 0)",
            "body": "the highest-precedence permitted copy whose representation latest <= T_eval",
            "engine_timestamp": "the body's representation latest",
        },
        "selection": {"documents_per_company": 2, "order": ["latest", "earliest", "edgar_accession"],
                      "issuer_filed": "every target and baseline announcement was filed under the issuer's frozen CIK (Q1)"},
        "baselines": {
            "count": 4,
            "rule": "the company's other qualifying announcements (eligibility table without the window: not UNKNOWN, "
                    "not conflicting) with latest(b) < earliest(target), most recent 4 by latest, each read through "
                    "its highest-precedence permitted copy public by the target's T_eval; never chosen by content",
        },
        "unavailability_reasons": [r.value for r in UnavailabilityReason],
        "engine": {
            "mode": "RESEARCH", "materiality_rule": None, "max_baseline_periods": 8, "extraction_fn": None,
            "partition": "VALIDATION", "evidence_provenance": "GENUINE_HISTORICAL", "thesis_provenance": "NOT_APPLICABLE",
            "company_id_equals_security_id": True, "as_of": "T_eval", "ingested_and_recorded_at": "actual processing time",
            "bundle": "fresh repositories holding only the target body and its baseline bodies",
        },
        "metric_definitions": {
            "available_at": METRIC_DEFINITIONS_AVAILABLE_AT.isoformat(),
            "definitions": [list(d) for d in FROZEN_METRIC_DEFINITIONS],
            "unit": None,
        },
        "extraction": {
            "prompt_id": EXTRACTION_PROMPT_003.prompt_id,
            "prompt_sha256": EXTRACTION_PROMPT_003.prompt_sha256,
            "prompt_system": EXTRACTION_PROMPT_003.system,
            "prompt_user_template": EXTRACTION_PROMPT_003.user_template,
            "response_schema": _plain(RESPONSE_SCHEMA),
            "response_schema_sha256": response_schema_sha256(),
            "model_id": EXTRACTOR_CONFIG_003.model_id,
            "output_affecting_parameters": EXTRACTOR_CONFIG_003.output_affecting_parameters(),
            "max_attempts_per_run": EXTRACTOR_CONFIG_003.max_attempts_per_run,
            "retryable_failure_kinds": sorted(k.value for k in (
                FailureKind.TRANSPORT, FailureKind.RATE_LIMITED, FailureKind.SERVER_ERROR, FailureKind.REFUSAL,
                FailureKind.NON_JSON, FailureKind.SCHEMA_VIOLATION,
            )),
            "calls_per_document": 1,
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
            "horizon_sessions": OUTCOME_HORIZON_SESSIONS,
            "market_benchmark_security_id": MARKET_BENCHMARK_SECURITY_ID,
            "sector_benchmark": None, "classification_rule": None,
            "event_session": "first sessions whose close is at or after earliest and latest; if they differ, "
                             "EVENT_SESSION_AMBIGUOUS with no vector; otherwise anchor = latest, S = that session",
            "outcome_as_of": "close of session S+5",
            "prices": "acquired once, after the label lock, from the existing source with its split-verification "
                      "rule; never backfilled",
        },
        "labels": {
            "label_schema_id": LABEL_SCHEMA_ID,
            "primary_labeller_id": PRIMARY_LABELLER_ID,
            "second_labeller_policy": SECOND_LABELLER_POLICY,
            "reference_metric_types": list(REFERENCE_METRIC_TYPES),
            "reference_directions": [d.value for d in ReferenceDirection],
            "relevance": [r.value for r in RelevanceLabel],
            "action": [a.value for a in ActionLabel],
            "tri_state": [t.value for t in TriState],
            "reason_codes": [c.value for c in ReasonCode],
            "shown": "metric, current and prior values with quotes and documents, comparability, direction",
            "hidden": "screen disposition, Benchmark B, prices, returns, news, later documents, the other labeller",
            "order": "reference step per target first; candidate step only after it; one global label lock at study "
                     "close before any price is acquired",
            "blinding": "every record carries the labeller's attestation of no post-release price, return or news "
                        "exposure; exposed records are kept, flagged and excluded from primary results; primary "
                        "results use the last attested label of each append-only revision chain",
        },
        "analysis_plan": _ANALYSIS_PLAN,
        "development_acceptance": {
            "criteria": ["A1 every DEVELOPMENT release yields a successful extraction",
                         "A2 every known answer passes with the expected form and value",
                         "A3 MCD Q4 FY2025 -> Q1 FY2026 replays to a COMPARABLE 5.7 -> 3.8 COMPARABLE_SALES "
                         "candidate, PENDING / NEEDS_RESEARCH",
                         "A4 a full rerun makes zero provider calls"],
            "summary_sha256": _file_sha256(DEVELOPMENT_ACCEPTANCE_SUMMARY_PATH),
        },
        "freeze_rules": _FREEZE_RULES,
    }


def content_hash_003() -> str:
    """`H`. Refuses while a frozen owner decision is still open."""
    if not PRIMARY_LABELLER_ID:
        raise ValueError("the primary labeller has not been designated; -003 cannot be hashed or frozen")
    return canonical_hash(frozen_protocol_003())


# --- Freeze ledger ---------------------------------------------------------------


class FreezeLedgerError(ValueError):
    pass


def load_freeze_ledger(path: Path = FREEZE_LEDGER_PATH) -> tuple[Mapping[str, Any], ...]:
    entries = json.loads(path.read_text())["entries"]
    seen = set()
    for index, entry in enumerate(entries):
        key = (entry["preregistration_id"], entry["entry_type"])
        if key in seen:
            raise FreezeLedgerError(f"duplicate ledger entry {key}")
        seen.add(key)
        if entry["entry_sequence"] != index + 1:
            raise FreezeLedgerError("ledger entries must be numbered consecutively from 1")
    return tuple(entries)


def _instant(value: str) -> dt.datetime:
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise FreezeLedgerError(f"ledger instant {value!r} must carry a zone")
    return parsed


def binding_for(
    preregistration_id: str = PREREGISTRATION_ID, *, require_governing: bool = True, path: Path = FREEZE_LEDGER_PATH,
) -> PreregistrationBinding:
    """The only source of a primary-artifact binding. It requires:

    - a VALID freeze entry whose earliest server-side record is at or before
      the declared `preregistered_at`, which equals the code's;
    - a content hash equal to `H` recomputed from the code now;
    - unless `require_governing=False` (pre-merge checks only), a GOVERNANCE
      entry recording the merge to master with the same `H`."""
    if preregistration_id != PREREGISTRATION_ID:
        raise FreezeLedgerError(f"only {PREREGISTRATION_ID} can issue bindings; {preregistration_id} is not current")
    entries = load_freeze_ledger(path)
    freeze = next((e for e in entries if e["preregistration_id"] == preregistration_id and e["entry_type"] == "FREEZE"), None)
    if freeze is None:
        raise FreezeLedgerError(f"{preregistration_id} has no freeze entry; it is not frozen")
    if freeze["validity"] != "VALID":
        raise FreezeLedgerError(f"{preregistration_id}'s freeze is {freeze['validity']}")
    declared = _instant(freeze["declared_preregistered_at"])
    if declared != PREREGISTERED_AT:
        raise FreezeLedgerError("the ledger's declared preregistered_at differs from the code's")
    if not _instant(freeze["earliest_server_side_record_at"]) <= declared:
        raise FreezeLedgerError("the freeze commit's earliest server-side record is after the declared preregistered_at")
    current = content_hash_003()
    if freeze["content_hash"] != current:
        raise FreezeLedgerError("the frozen content hash differs from the code's current content hash")
    if require_governing:
        governance = next(
            (e for e in entries if e["preregistration_id"] == preregistration_id and e["entry_type"] == "GOVERNANCE"), None,
        )
        if governance is None:
            raise FreezeLedgerError(f"{preregistration_id} does not govern yet: it is not recorded as merged to master")
        if governance["content_hash"] != current:
            raise FreezeLedgerError("the merged content hash differs from the frozen one")
    return PreregistrationBinding(preregistration_id, freeze["commit_sha"], current)
