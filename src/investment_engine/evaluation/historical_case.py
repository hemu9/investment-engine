"""Historical evaluation / replay harness for `orchestration.run_daily_engine`'s
own principal output, `DailyAttentionBrief`.

**This is an evaluation subsystem, not investment methodology.** It
produces no `ThesisVersion`, no `HumanDecision`, no trade, no score --
only frozen records of what the real, unmodified production pipeline
produced at a historical point in time, plus human-authored judgments
about how good that was.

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
(human-authored categorical judgment + rationale, never a numeric
score, never inferred from returns) is the second precedent this
module's own `CapabilityJudgment`/`CaseFailureRecord` shape mirrors.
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

from investment_engine.evaluation.materiality_provenance import MaterialityRuleDescriptor
from investment_engine.open_world_discovery.evaluation import JudgmentValue
from investment_engine.orchestration.daily_engine import DailyEngineRunResult
from investment_engine.orchestration.daily_input_acquisition import DailyEngineInputBundle
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "JudgmentValue",
    "EvaluationCapability",
    "EvaluationFailureCategory",
    "EvaluationPartition",
    "CaseEvidenceProvenance",
    "HistoricalEvaluationCase",
    "HistoricalCaseRunResult",
    "HistoricalCaseReferenceJudgment",
    "HistoricalCaseOutcomeNote",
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


class EvaluationPartition(Enum):
    """Which corpus partition a case belongs to -- required on every
    `HistoricalEvaluationCase` (no default: every case must state this
    explicitly, never inherit one silently). `DEVELOPMENT` is the only
    partition populated by Slice 1 (the current 13-case corpus).
    `VALIDATION` (Slice 3's own, separate, not-yet-built selection
    mechanism) and `HIDDEN_TEST` are both reserved the same way: the
    member existing in code establishes the type-level vocabulary only --
    it does not itself make a case genuinely held out or hidden.
    `HIDDEN_TEST` specifically requires an operational lockbox that is
    NOT built in this slice; no real `HIDDEN_TEST` case exists yet, and
    none is created here."""

    DEVELOPMENT = "DEVELOPMENT"
    VALIDATION = "VALIDATION"
    HIDDEN_TEST = "HIDDEN_TEST"


class CaseEvidenceProvenance(Enum):
    """Whether ANY input a case's run consumes is synthetic, hand-
    constructed, or fixture-authored -- required on every
    `HistoricalEvaluationCase` (no default), and carried verbatim onto every
    evaluation output derived from that case (Benchmark A/B comparisons,
    `EvaluationMetrics`) so a result built on scaffolding can never be read
    as genuine historical evidence (independent audit H3: these outputs
    previously dropped the distinction entirely).

    Deliberately conservative: anything that cannot be verified as genuine
    is `SYNTHETIC_OR_FIXTURE_DERIVED`. Orthogonal to `EvaluationPartition`
    (a `DEVELOPMENT` case may be either; a golden/regression case built on
    scaffolding is legitimate for correctness testing, docs/ENGINE_SPEC.md
    §54) and broader than `thesis_provenance` (which covers only the
    thesis/decision inputs)."""

    GENUINE_HISTORICAL = "GENUINE_HISTORICAL"
    """Every input -- source documents and their availability timestamps,
    metric observations (current period AND every comparison baseline),
    extracted values, and any ThesisVersion/HumanDecision -- is a verified,
    genuine historical record obtained through the engine's own acquisition/
    extraction path. Nothing was synthesized, hand-derived, hand-transcribed
    by a curated extraction function, approximated, or substituted by a
    fixture fallback."""

    SYNTHETIC_OR_FIXTURE_DERIVED = "SYNTHETIC_OR_FIXTURE_DERIVED"
    """At least one input is synthetic, hand-constructed, or fixture-
    authored (e.g. a seeded comparison baseline, a hand-derived metric
    value, a curated hardcoded extraction function's output, an
    unverified/approximated availability timestamp, a fixture fallback, or
    a synthetic ThesisVersion/HumanDecision). Usable for DEVELOPMENT/golden
    correctness testing; never presentable as genuine historical
    discovery."""


class ThesisProvenance(Enum):
    """Where a case's ThesisVersion/HumanDecision inputs came from -- a
    tri-state, so "no thesis exists" is never conflated with "the thesis is
    synthetic" (Corpus V2 -003 RFC). Required on every
    `HistoricalEvaluationCase`, no default."""

    GENUINE_HISTORICAL = "GENUINE_HISTORICAL"
    """The case references a genuine, contemporaneous thesis/decision record."""

    SYNTHETIC_OR_FIXTURE_DERIVED = "SYNTHETIC_OR_FIXTURE_DERIVED"
    """The referenced thesis/decision is fixture-authored or synthetic."""

    NOT_APPLICABLE = "NOT_APPLICABLE"
    """The case references no thesis and no decision at all -- e.g. a
    thesis-free Corpus V2 case. Exactly when both ids are `None`."""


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
    """The frozen, EXECUTABLE evaluation unit -- inputs to
    `run_historical_case()` only. References REAL, already-persisted
    repository objects by id -- never copies, never constructs them
    itself. `thesis_version_id`/`human_decision_id` reference real,
    already-persisted records when a genuine one exists; `None` is a
    legitimate, honestly-reported value when it does not (the task's own
    "if some desired cases cannot be evaluated... report that
    explicitly").

    **Structural separation from human judgment (docs/ENGINE_SPEC.md
    §47: `MODEL_JUDGMENT`/`HUMAN_JUDGMENT`/`SUBSEQUENT_EVIDENCE`/
    `EVENTUAL_OUTCOME`, "never treat one source of judgment as truth...
    store... separately").** This record deliberately carries NO
    analyst-authored reference/outcome text at all -- no
    `expected_important_issue`, no `later_outcome_notes`. Those are
    `HistoricalCaseReferenceJudgment` (`HUMAN_JUDGMENT`) and
    `HistoricalCaseOutcomeNote` (`SUBSEQUENT_EVIDENCE`) below: separate,
    immutable records, linked only by `case_id`, that `run_historical_case()`
    neither takes as a parameter nor could physically reach even if it
    wanted to -- this is now a structural guarantee (no such field
    exists to read), not merely a convention nothing currently violates."""

    case_id: str
    company_id: str
    security_id: Optional[str]
    evaluation_date: dt.datetime
    methodology_version: str

    thesis_version_id: Optional[str]
    human_decision_id: Optional[str]

    partition: EvaluationPartition
    """No default: every case must state its partition explicitly.
    `DEVELOPMENT` for this slice's 13 cases; `VALIDATION` is reserved for
    Slice 3's own, separate, not-yet-built selection mechanism."""

    thesis_provenance: ThesisProvenance
    """Provenance of the case's thesis/decision inputs (`ThesisProvenance`).
    Required, like `partition` -- independent audit H3 found the boolean
    this replaces once defaulted to "real", silently labelling synthetic
    cases genuine; the Corpus V2 -003 RFC then replaced that boolean with
    this tri-state, so a case with no thesis at all is `NOT_APPLICABLE`
    rather than being forced to read as either "real" or "synthetic"."""

    evidence_provenance: CaseEvidenceProvenance
    """No default: every case must state whether any of its inputs is
    synthetic or fixture-authored (see `CaseEvidenceProvenance`). Carried
    onto every evaluation output derived from this case."""

    def __post_init__(self) -> None:
        require_timezone_aware("evaluation_date", self.evaluation_date)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("company_id", self.company_id)
        _require_non_blank_optional("security_id", self.security_id)
        _require_non_blank("methodology_version", self.methodology_version)
        _require_non_blank_optional("thesis_version_id", self.thesis_version_id)
        _require_non_blank_optional("human_decision_id", self.human_decision_id)
        if not isinstance(self.partition, EvaluationPartition):
            raise ValueError(f"partition must be an EvaluationPartition member, got {self.partition!r}")
        if not isinstance(self.thesis_provenance, ThesisProvenance):
            raise ValueError(f"thesis_provenance must be a ThesisProvenance member, got {self.thesis_provenance!r}")
        if not isinstance(self.evidence_provenance, CaseEvidenceProvenance):
            raise ValueError(f"evidence_provenance must be a CaseEvidenceProvenance member, got {self.evidence_provenance!r}")
        has_thesis_or_decision = self.thesis_version_id is not None or self.human_decision_id is not None
        if (self.thesis_provenance is ThesisProvenance.NOT_APPLICABLE) == has_thesis_or_decision:
            raise ValueError(
                f"case {self.case_id!r}: thesis_provenance={self.thesis_provenance.value} but the case "
                f"{'references' if has_thesis_or_decision else 'references no'} thesis/decision -- NOT_APPLICABLE "
                "applies exactly when thesis_version_id and human_decision_id are both None"
            )
        if (
            self.thesis_provenance is ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED
            and self.evidence_provenance is CaseEvidenceProvenance.GENUINE_HISTORICAL
        ):
            raise ValueError(
                f"case {self.case_id!r} declares a synthetic thesis/decision (thesis_provenance="
                "SYNTHETIC_OR_FIXTURE_DERIVED) but evidence_provenance=GENUINE_HISTORICAL -- a synthetic "
                "ThesisVersion/HumanDecision is itself a fixture-authored input, so the case cannot claim every input "
                "is genuine"
            )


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
    materiality_rule: Optional[MaterialityRuleDescriptor]
    """The caller-supplied §21 materiality rule this run executed, as data
    (audit M3, `materiality_provenance.py`) -- `None` when none was supplied
    (Change Discovery's own default: nothing is MATERIAL). Required, never
    defaulted: every run states it."""

    def __post_init__(self) -> None:
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "baseline_claim_texts", tuple(self.baseline_claim_texts))
        if self.materiality_rule is not None and not isinstance(self.materiality_rule, MaterialityRuleDescriptor):
            raise ValueError(f"materiality_rule must be a MaterialityRuleDescriptor or None, got {self.materiality_rule!r}")

    @property
    def engine_item_count(self) -> int:
        brief = self.run_result.daily_attention_brief
        return (
            len(brief.unresolved_trigger_items) + len(brief.unknown_relevance_items)
            + len(brief.ambiguous_evidence_items) + len(brief.derived_research_questions)
        )

    @property
    def baseline_item_count(self) -> int:
        return len(self.baseline_claim_texts)


@dataclass(frozen=True)
class HistoricalCaseReferenceJudgment:
    """`HUMAN_JUDGMENT` (docs/ENGINE_SPEC.md §47) -- an analyst's own
    reference assessment of what a reasonable investor should have
    noticed for this case. Corrected wording (independent review, found
    real): this record's own type does NOT establish, and its existing
    migrated content does NOT satisfy, "pre-outcome" or "authored
    independently of the engine's own output" -- the 13 cases currently
    attached to this type were written with full, contemporaneous
    knowledge of the engine's own real behavior and specific
    implementation details (e.g. naming exact XBRL concept-family
    coverage gaps), not as a blind, pre-registered prediction. Nothing
    about `HistoricalCaseReferenceJudgment` enforces authorship timing or
    independence from engine output either -- a genuinely blind,
    pre-registered judgment and a hindsight-informed one are both valid
    instances of this same type, and this record makes no claim about
    which kind any particular instance is. What IS structurally
    guaranteed, by construction rather than convention: `run_historical_case()`
    takes no parameter through which this record could reach the engine
    call, so whatever its own provenance, it cannot influence the run it
    describes. Linked to its case by `case_id` only -- never embedded on
    the executable case itself.

    `rationale` is `Optional[str] = None`: no separate rationale text
    exists in the migrated source data (`expected_important_issue`
    already carries the analyst's own reasoning inline), and none is
    invented here to fill it -- left `None` rather than fabricated,
    exactly this codebase's own "do not substitute fabricated values
    when data is unavailable" discipline applied to this field."""

    judgment_id: str
    case_id: str
    expected_important_issue: str
    recorded_at: dt.datetime
    rationale: Optional[str] = None

    def __post_init__(self) -> None:
        _require_non_blank("judgment_id", self.judgment_id)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("expected_important_issue", self.expected_important_issue)
        _require_non_blank_optional("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class HistoricalCaseOutcomeNote:
    """`SUBSEQUENT_EVIDENCE` (docs/ENGINE_SPEC.md §47) -- what was
    actually observed about this case after the fact (including "no
    production change was ever made" or "this remains a known
    limitation" -- an outcome note is not required to be flattering).
    Structurally separate from `HistoricalEvaluationCase` for the exact
    same reason as `HistoricalCaseReferenceJudgment` above: this is
    SUBSEQUENT evidence by definition, so a record type that could be
    read by `run_historical_case()` would already be a leakage risk by
    design, independent of whether any current caller happens to misuse
    it. Linked to its case by `case_id` only."""

    note_id: str
    case_id: str
    later_outcome_notes: str
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _require_non_blank("note_id", self.note_id)
        _require_non_blank("case_id", self.case_id)
        _require_non_blank("later_outcome_notes", self.later_outcome_notes)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class CapabilityJudgment:
    """One human-authored (never engine-inferred) judgment of a single
    capability for a single case. `rationale` is required -- an
    unexplained TRUE/FALSE is not an evaluation (mirrors
    `PostmortemAssessment`'s own "never a numeric score, always a
    rationale" convention).

    `supersedes_judgment_id` (audit M4) makes this judgment a
    `LABEL_REVISED` revision (docs/ENGINE_SPEC.md §49: "Allow
    LABEL_DISPUTED, LABEL_REVISED. Never rewrite the original label.") of
    an earlier judgment for the same case and capability. The original is
    never edited or deleted -- it stays in the label set as history;
    `compute_evaluation_metrics()` counts only the effective (unsuperseded)
    judgment."""

    judgment_id: str
    case_id: str
    capability: EvaluationCapability
    value: JudgmentValue
    rationale: str
    recorded_at: dt.datetime
    supersedes_judgment_id: Optional[str] = None

    def __post_init__(self) -> None:
        _require_non_blank("judgment_id", self.judgment_id)
        _require_non_blank("case_id", self.case_id)
        if not isinstance(self.capability, EvaluationCapability):
            raise ValueError(f"capability must be an EvaluationCapability member, got {self.capability!r}")
        if not isinstance(self.value, JudgmentValue):
            raise ValueError(f"value must be a JudgmentValue member, got {self.value!r}")
        _require_non_blank("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)
        _require_non_blank_optional("supersedes_judgment_id", self.supersedes_judgment_id)
        if self.supersedes_judgment_id == self.judgment_id:
            raise ValueError(f"judgment {self.judgment_id!r} cannot supersede itself")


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
    supersedes_record_id: Optional[str] = None
    """A `LABEL_REVISED` revision (§49) of an earlier failure record for the
    same case (audit M4) -- the original stays in the record set as
    history; only the effective (unsuperseded) record is counted."""

    def __post_init__(self) -> None:
        _require_non_blank("record_id", self.record_id)
        _require_non_blank("case_id", self.case_id)
        if not isinstance(self.category, EvaluationFailureCategory):
            raise ValueError(f"category must be an EvaluationFailureCategory member, got {self.category!r}")
        _require_non_blank("rationale", self.rationale)
        require_timezone_aware("recorded_at", self.recorded_at)
        _require_non_blank_optional("supersedes_record_id", self.supersedes_record_id)
        if self.supersedes_record_id == self.record_id:
            raise ValueError(f"failure record {self.record_id!r} cannot supersede itself")
