"""Historical evaluation / replay harness for `orchestration.run_daily_engine`'s
own principal output, `DailyAttentionBrief`.

**This is an evaluation subsystem, not investment methodology.** It
produces no `ThesisVersion`, no `HumanDecision`, no trade, no score --
only frozen records of what the real, unmodified production pipeline
produced at a historical point in time, plus a place for judgments about
how good that was to live, kept structurally separate from what they
judge.

**Judgment authorship, stated honestly.** `CapabilityJudgment`/
`CaseFailureRecord` are DESIGNED to hold a human reviewer's own
determination (mirroring `outcomes.postmortem.PostmortemAssessment`'s
identical intent) -- but a schema designed for human input does not
itself certify that any particular populated instance received one. The
instances currently populating this repository's own corpus
(`tests/evaluation/corpus_cases.py::label_corpus`) were authored by
Claude (this session's own AI) reading the real source material, NOT by
an independent human reviewer -- they must not be described as "human-
authored," "human-reviewed," or independently validated anywhere in
this codebase's own documentation. Where a caller cannot establish who
authored a given judgment, its provenance should be treated as UNKNOWN,
never assumed to be human merely because the schema was designed to
accommodate one.

**Audit performed first.** The closest existing precedent is
`open_world_discovery.evaluation` (`EvaluationCase`/`ComparisonRun`/
`ImmediateQualityJudgment`/`DelayedOutcomeJudgment`/`MissAttribution`/
`FunnelMetrics`) -- a structured-vs-baseline, human-judgment-labeled,
no-composite-score harness for one extraction stage. This module reuses
its central conventions directly (`JudgmentValue` imported, not
redefined; JUDGMENT-category records kept structurally separate from
what they judge; named counts with explicit denominators, never a
score) but is NOT that module extended: it evaluates the FULL
`assemble_daily_engine_inputs -> run_daily_engine -> DailyAttentionBrief`
pipeline, not one extraction stage, and its own failure taxonomy
(`EvaluationFailureCategory`) is pipeline-stage-specific, per this
task's own explicit list. `outcomes.postmortem.PostmortemAssessment`
(a categorical judgment + rationale schema DESIGNED for human authorship,
never a numeric score, never inferred from returns) is the second
precedent this module's own `CapabilityJudgment`/`CaseFailureRecord`
shape mirrors -- see this module's own "Judgment authorship, stated
honestly" note above for why "designed for" is not the same claim as
"populated by."
`counterfactuals.ledger.DecisionCounterfactual` (free-text counterfactual
paths per decision) is unrelated to this module (portfolio-action
counterfactuals, not replay evaluation) and is not reused.

**No future leakage -- the central invariant.** This module does NOT
reconstruct a separate "state as of T" snapshot. It relies entirely on
the SAME point-in-time discipline every other query in this codebase
already enforces: every real object (`SourceDocument`, `ResearchClaim`,
`MetricObservation`, `ThesisVersion`, `ExpectedEventResolution`,
`HumanDecision`) carries its own real `publicly_available_at`/
`recorded_at`/`as_of_time`, and `assemble_daily_engine_inputs`/
`run_daily_engine` already gate every read on the caller's own `as_of`.
Running a historical case is therefore exactly: call those two real,
unmodified functions with `as_of=case.evaluation_date`, against
repositories that may already physically contain later-dated real
data (ingested once, up front, for the whole corpus) -- the SAME
"select-then-resolve" pattern `head_selection.select_current_thesis_heads`/
`effective_resolution` already established and this codebase already
tests everywhere else. This module adds explicit leakage tests (see
`tests/evaluation/test_historical_evaluation.py`) that attempt to
smuggle a later-dated object into a run and confirm it has zero effect,
rather than inventing a new gating mechanism.

**Baseline vs engine, operationalized.** "Baseline" = every raw
`ResearchClaim`/`ChangeDiscoveryRequest` produced this call, before any
Change Discovery materiality gate or Thesis Watch relevance gate is
applied. "Engine" = whatever the same call's `DailyAttentionBrief`
actually surfaces. Both come from ONE real `HistoricalCaseRunResult` --
never two separate runs that could drift."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.open_world_discovery.evaluation import JudgmentValue
from investment_engine.orchestration.daily_engine import DailyEngineRunResult
from investment_engine.orchestration.daily_input_acquisition import DailyEngineInputBundle
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "JudgmentValue",
    "EvaluationCapability",
    "EvaluationFailureCategory",
    "HistoricalEvaluationCase",
    "HistoricalCaseRunResult",
    "CapabilityJudgment",
    "CaseFailureRecord",
]


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


class EvaluationCapability(Enum):
    """Three separate capabilities, deliberately never collapsed into
    one (the task's own explicit instruction: "we need to know where
    failure occurs")."""

    DETECTION = "DETECTION"
    INTERPRETATION = "INTERPRETATION"
    ATTENTION = "ATTENTION"


class EvaluationFailureCategory(Enum):
    """Verbatim from the task's own taxonomy -- not derived from
    `open_world_discovery.evaluation.MissAttribution` (that enum
    describes one extraction stage's own miss modes; this one spans the
    full multi-stage pipeline this module evaluates)."""

    SOURCE_MISSING = "SOURCE_MISSING"
    EXTRACTION_FAILURE = "EXTRACTION_FAILURE"
    CHANGE_NOT_DETECTED = "CHANGE_NOT_DETECTED"
    CAUSAL_RELEVANCE_FAILURE = "CAUSAL_RELEVANCE_FAILURE"
    THESIS_WATCH_FAILURE = "THESIS_WATCH_FAILURE"
    ATTENTION_FAILURE = "ATTENTION_FAILURE"
    FALSE_POSITIVE = "FALSE_POSITIVE"
    METHODOLOGY_LIMITATION = "METHODOLOGY_LIMITATION"
    HUMAN_JUDGMENT_REQUIRED = "HUMAN_JUDGMENT_REQUIRED"
    UNKNOWABLE_AT_TIME = "UNKNOWABLE_AT_TIME"


@dataclass(frozen=True)
class HistoricalEvaluationCase:
    """The frozen evaluation unit. References REAL, already-persisted
    repository objects by id -- never copies, never constructs them
    itself. `expected_important_issue`/`later_outcome_notes` state what a
    reasonable investor should have noticed and what subsequently
    happened -- NEVER fed into `run_historical_case`'s own engine call
    (module docstring's own "no future leakage" + "avoid encoding
    hindsight as an engine input"). Their own authorship is whatever the
    caller who constructed this case actually was (module docstring's
    own "Judgment authorship, stated honestly" -- do not assume human
    authorship, and do not assume the text is free of error merely
    because it reads as fact: a documented case in this repository's own
    corpus was found, by review, to assert a disclosure from a document
    published AFTER the case's own `evaluation_date` -- see
    `tests/evaluation/corpus_cases.py`'s own audit note on
    `CASE-DOW-NARRATIVE-NUANCE`).
    `thesis_version_id`/`human_decision_id` reference real, already-
    persisted records when a genuine one exists; `None` is a legitimate,
    honestly-reported value when it does not (the task's own "if some
    desired cases cannot be evaluated... report that explicitly")."""

    case_id: str
    company_id: str
    security_id: Optional[str]
    evaluation_date: dt.datetime
    methodology_version: str

    thesis_version_id: Optional[str]
    human_decision_id: Optional[str]

    expected_important_issue: str
    later_outcome_notes: str
    analyst_notes: Optional[str] = None
    is_real_historical_thesis: bool = True
    """`False` marks a case built to demonstrate pipeline MECHANICS using
    real evidence plus a synthetic ThesisVersion/HumanDecision -- never
    presented as a genuine historical investment record (module
    docstring's own distinction, kept as an explicit, visible field
    rather than an implicit convention)."""

    def __post_init__(self) -> None:
        require_timezone_aware("evaluation_date", self.evaluation_date)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("company_id", self.company_id)
        _require_non_blank_optional("security_id", self.security_id)
        _require_non_blank("methodology_version", self.methodology_version)
        _require_non_blank_optional("thesis_version_id", self.thesis_version_id)
        _require_non_blank_optional("human_decision_id", self.human_decision_id)
        _require_non_blank("expected_important_issue", self.expected_important_issue)
        _require_non_blank("later_outcome_notes", self.later_outcome_notes)
        _require_non_blank_optional("analyst_notes", self.analyst_notes)


@dataclass(frozen=True)
class HistoricalCaseRunResult:
    """Everything one historical replay produced -- frozen the instant
    the run completes, before any evaluation label is attached. Baseline
    vs engine are BOTH read off this ONE real run (module docstring)."""

    case: HistoricalEvaluationCase
    run_result: DailyEngineRunResult
    input_bundle: DailyEngineInputBundle
    baseline_claim_texts: tuple
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "baseline_claim_texts", tuple(self.baseline_claim_texts))

    @property
    def engine_item_count(self) -> int:
        brief = self.run_result.daily_attention_brief
        return len(brief.thesis_or_decision_items) + len(brief.ambiguous_evidence_items) + len(brief.derived_research_questions)

    @property
    def baseline_item_count(self) -> int:
        return len(self.baseline_claim_texts)


@dataclass(frozen=True)
class CapabilityJudgment:
    """One reviewer-authored (never engine-inferred) judgment of a single
    capability for a single case -- "reviewer" states no claim about
    whether that reviewer was human (module docstring's own "Judgment
    authorship, stated honestly"). `rationale` is required -- an
    unexplained TRUE/FALSE is not an evaluation (mirrors
    `PostmortemAssessment`'s own "never a numeric score, always a
    rationale" convention)."""

    judgment_id: str
    case_id: str
    capability: EvaluationCapability
    value: JudgmentValue
    rationale: str
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("judgment_id", self.judgment_id)
        _require_non_blank("case_id", self.case_id)
        if not isinstance(self.capability, EvaluationCapability):
            raise ValueError(f"capability must be an EvaluationCapability member, got {self.capability!r}")
        if not isinstance(self.value, JudgmentValue):
            raise ValueError(f"value must be a JudgmentValue member, got {self.value!r}")
        _require_non_blank("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class CaseFailureRecord:
    """The central "where did we fail" record -- mirrors
    `open_world_discovery.evaluation.MissAttributionRecord`'s own shape
    exactly, generalized to this module's own pipeline-stage taxonomy. A
    case may have zero (nothing meaningful was missed), one, or several
    of these; `category=None` is never used -- a case with no failure
    simply has no `CaseFailureRecord` at all (never forced, per the
    task's own "do not force a failure category when evidence is
    ambiguous")."""

    record_id: str
    case_id: str
    category: EvaluationFailureCategory
    rationale: str
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("record_id", self.record_id)
        _require_non_blank("case_id", self.case_id)
        if not isinstance(self.category, EvaluationFailureCategory):
            raise ValueError(f"category must be an EvaluationFailureCategory member, got {self.category!r}")
        _require_non_blank("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)
