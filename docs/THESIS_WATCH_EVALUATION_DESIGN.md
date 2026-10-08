# Thesis Watch Evaluation — Design Checkpoint (Slice-Zero, Design Only)

**Status:** Design checkpoint. No production code, migration, or schema exists yet. This
document does not implement anything and does not modify canonical methodology.

**Implementation status (reconciled 2026-10-08, S0a):** the `ThesisWatchEvaluation` record and deterministic evaluator are implemented in `src/investment_engine/thesis_watch/evaluation.py` (commit `aae236e`) and merged to `master` in `429a467` (2026-09-23). Later Thesis Watch slices (promoted-change integration, ExpectedEvent resolution integration, review service, attention surfacing) shipped in `8b1473e` (2026-09-24) and PR #2 (`a918ec4`, 2026-09-29). The status sentence above is preserved unchanged as this document's state when it was written.

**Governing methodology (fixed, not reopened here):**
`docs/METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md` (approved 2026-09-23),
canonicalized at `docs/ENGINE_SPEC.md` §46.1. This document treats every trigger/materiality
rule in §46.1 as given. Where inspection below surfaces a field-level nuance the RFC's prose
did not spell out, it is resolved as an **implementation detail consistent with the approved
rule**, never as a reinterpretation of the rule itself — each such case is called out
explicitly so the distinction stays auditable.

**Scope:** design the smallest production slice needed to represent and deterministically
evaluate `ThesisVersion + qualified signal → ThesisWatchEvaluation`. Nothing else.

**Round 2 (design correction, this revision):** the original draft's `ChangeCandidate`
PIT invariant (§5) rested on an unverified assumption about `detected_at`'s semantics, and
the `ThesisVersion`-selection question (§10) was left as a soft "unresolved question" rather
than a hard slice dependency. Both are now verified against the real code and resolved
precisely — §5 documents a genuine, pre-existing schema limitation (not fixed here, since
fixing it would be a production-code change outside this task's scope) rather than asserting
an invariant the schema cannot actually support; §14 now marks Slice C explicitly **BLOCKED**
rather than merely "flagged." Nothing in §46.1 or the approved RFC was reopened or reinterpreted
to produce these corrections — see each section for the exact evidence.

---

## 1. Existing repository facts inspected

Read: the approved RFC, `docs/ENGINE_SPEC.md` §46/§46.1/§82, `docs/IMPLEMENTATION_PLAN.md`
§10.2/§10.4/§10.5, `docs/data_model.md`, `docs/target_architecture.md`.

Inspected directly (current code, not assumed from docs):

- `src/investment_engine/thesis/thesis_version.py` — `ThesisVersion`, `ThesisVersionRepository`.
- `src/investment_engine/underwriting/scenarios.py` — `ScenarioSet`, `ScenarioSetRepository`.
- `src/investment_engine/research/causal.py` — `CausalAnalysis`, `ObservedChange`,
  `ObservedChangeProvenance`, `CausalAnalysisRepository`.
- `src/investment_engine/change_discovery/change_candidate.py` — `ChangeCandidate`,
  `ChangeCandidateRepository`.
- `src/investment_engine/change_discovery/enums.py` — `ChangeFamily`, `CandidateStatus`.
- `src/investment_engine/forecasts/calendar.py` — `ExpectedEvent`, `EventResolutionStatus`,
  `ExpectationCalendarRepository`.
- `src/investment_engine/methodology/versions.py` — `MethodologyVersion`,
  `InMemoryMethodologyVersionRepository` (the recorded_at-monotonicity precedent, below).
- `src/investment_engine/point_in_time/temporal.py` — `require_dependent_not_before_dependency`,
  `require_timezone_aware`, `AsOfMode`.
- `src/investment_engine/change_discovery/discovery_engine.py` — the one production call site
  that constructs a `CandidateStatus.PROMOTED` `ChangeCandidate`.
- `src/investment_engine/change_discovery/rejection_memory.py`,
  `src/investment_engine/decision/human_decision.py` — checked for composite-natural-key or
  downstream-consumer precedent (see §4, §10).
- `tests/` directory layout — one test package per `src/investment_engine/` package, 1:1
  (`tests/methodology/` ↔ `src/investment_engine/methodology/`, etc.).

### 1.1 Facts that directly shape this design

1. **`ThesisVersion.scenario_set_id: str` is required.** `ScenarioSet.causal_analysis_id: str`
   is required. `CausalAnalysis.change_candidate_id: Optional[str]` — `None` when the analysis's
   `observed_change.provenance` is `LLM_DESCRIBED` rather than `PHASE_2_CHANGE_CANDIDATE`. This
   is the exact chain the RFC's "causal-grounding reference" (§46.1) means:
   `ThesisVersion.scenario_set_id → ScenarioSet.causal_analysis_id →
   CausalAnalysis.change_candidate_id`.

2. **`ThesisVersion` also carries its own, separate, directly-optional
   `change_candidate_id: Optional[str]` field** (module docstring: "the material-change entry
   point"). This is **not** the grounding reference the RFC resolves against. The RFC's §46.1
   text is explicit and field-level precise about using the `scenario_set_id →
   causal_analysis_id → change_candidate_id` chain, and never engages with
   `ThesisVersion.change_candidate_id` at all (RFC lines 24-25, 50). This is not a contradiction
   to resolve — it is a considered choice already made in the approved RFC, most likely because
   the `CausalAnalysis`'s own grounding is what the causal *story* the thesis rests on is
   actually about, whereas `ThesisVersion.change_candidate_id` only records which candidate
   happened to start the pipeline and is not guaranteed to be the same metric the eventual
   preferred causal chain settled on. **This design follows the RFC's chain exactly and does
   not use `ThesisVersion.change_candidate_id` for relevance resolution.** Flagged here only so
   a future implementer does not "correct" the evaluator to use the more obviously-named field.

3. **The authoritative grounding fields live on `ChangeCandidate`, not on
   `CausalAnalysis.observed_change`.** `ChangeCandidate.metric_id: str` and
   `ChangeCandidate.change_family: ChangeFamily` are both **required** (non-`Optional`) on every
   stored candidate, PROMOTED or not. `ObservedChange.metric_id: Optional[str]` and
   `ObservedChange.change_family: Optional[str]` are copies, and are only actually populated
   because `causal_analyst.py`'s one production construction path
   (`causal_analyst.py:503-508`) copies them verbatim from the real `ChangeCandidate` — but
   `ObservedChange.__post_init__` does **not** enforce this; nothing in the schema itself
   guarantees `observed_change.metric_id` is non-`None` merely because
   `provenance = PHASE_2_CHANGE_CANDIDATE`. The RFC calls the two paths "equivalently reachable"
   (line 50) — this design resolves that ambiguity in favor of the **structurally guaranteed**
   source: fetch the real `ChangeCandidate` via `ChangeCandidateRepository.get(analysis.change_candidate_id)`
   and read its required `metric_id`/`change_family` directly, rather than trusting
   `observed_change`'s optional, copied, string-typed fields. `CausalAnalysisRepository`
   already guarantees (at `add()` time) that a non-`None` `change_candidate_id` resolves to a
   real, existing `ChangeCandidate`, so this lookup cannot fail for a validly-stored
   `CausalAnalysis`.

4. **A consequence of fact 3: "missing typed data" collapses into "grounding unresolvable."**
   The RFC's §46.1 UNKNOWN_RELEVANCE condition is "grounding unresolvable... or required typed
   data is missing." Because `ChangeCandidate.metric_id`/`change_family` are schema-required
   (not `Optional`), once a grounding `ChangeCandidate` is actually resolved via fact 3's lookup,
   its `metric_id`/`change_family` **cannot** be missing. The only way to reach
   `UNKNOWN_RELEVANCE` on the `ChangeCandidate` path, given the current schema, is
   `CausalAnalysis.change_candidate_id is None`. This does not narrow the RFC's rule (the rule's
   stated outcome for "missing typed data" is unchanged — `UNKNOWN_RELEVANCE`); it just means
   that sub-case is not independently constructible against real objects today. Recorded plainly
   rather than silently dropped — see §11's test-plan note.

5. **`ChangeCandidate.metric_id`/`change_family` themselves cannot be missing on the incoming
   candidate side either** (both required fields), so "missing incoming `metric_id`" is likewise
   not constructible against a real `ChangeCandidate` object. See §11.

6. **`ExpectedEvent` is never mutated to add a resolution.** Per its own module docstring: "a
   later, better-informed record about the same milestone is a new, independent `ExpectedEvent`."
   So "a resolved `ExpectedEvent`" concretely means: a **newly-created** `ExpectedEvent` record
   whose `resolution_status` is already one of `OCCURRED`/`DELAYED`/`FAILED_TO_OCCUR` at
   construction time — never a transition on an existing stored record.

7. **The RFC's ExpectedEvent dispatch filter is a precondition, not a fourth output state.**
   RFC line 84: an event whose `scenario_set_id` does not match the thesis's own "is simply not
   dispatched to it at all — not a `NO_TRIGGER` verdict, just out of scope for this pair." RFC
   line 97: "No `UNKNOWN_RELEVANCE` case arises on this path once the dispatch filter... is
   satisfied." This means the `ExpectedEvent` evaluator function itself should treat
   non-matching `scenario_set_id` and still-`UNKNOWN` `resolution_status` as **caller-contract
   violations** (raise, don't return a state) — see §5, §6.

8. **`ExpectedEvent` carries no `methodology_version` field** (unlike `ChangeCandidate`,
   `CausalAnalysis`, `ScenarioSet`, `ThesisVersion`, `CausalEdge`, all of which do). Not relevant
   to the evaluator's own logic, but relevant to §3's schema choice below (an evaluation record
   still gets its own `methodology_version`, following the FACT/DERIVED-record precedent, not
   the `ExpectedEvent` precedent).

9. **`MethodologyVersion` (Governance domain, shipped) is the closest existing precedent for a
   record with no `publicly_available_at`/`as_of_time` concept at all** — it carries only
   `recorded_at`, because it describes an internal governance fact, not a market/evidentiary
   fact with its own public-availability timestamp. `ThesisWatchEvaluation` is the same kind of
   thing (an internal deterministic computation over already-recorded internal objects, not a
   new fact about the world) — see §3, §5.

10. **`MethodologyVersion`'s own `recorded_at`-monotonicity check (added this session, commit
    `be8e980`) is the direct precedent for `ThesisWatchEvaluation`'s PIT check**, precisely
    because both records lack a `publicly_available_at`/`as_of_time` dimension and therefore
    cannot reuse `require_dependent_not_before_dependency` (which requires both a
    `publicly_available_at` and a `recorded_at` argument on each side). See §5.

11. **`ChangeCandidate` has no `recorded_at` field at all** — a pre-existing, already-documented
    schema difference (`thesis_version.py`'s own docstring: "a genuine, pre-existing schema
    difference from every other Phase 1-8 record"). Every place in the codebase that needs a
    system-time ordering check against a `ChangeCandidate` substitutes `detected_at` for that
    role (e.g. `ThesisVersion`'s own repository, `CausalAnalysis`'s own repository). This design
    follows the same substitution — see §5.

12a. **`ChangeCandidate.detected_at` is not an independent system-time field — verified against
    `discovery_engine.py`, not assumed.** `DiscoveryEngine.evaluate()` (`discovery_engine.py:263`)
    defaults `detected_at` to `as_of` whenever the caller does not explicitly override it:
    `detected_at = detected_at if detected_at is not None else as_of`. Every `ChangeCandidate`
    also unconditionally sets `evaluation_as_of=as_of` (`discovery_engine.py:766`, `:796`). In
    the one production call site, and in every test in `tests/change_discovery/` (grepped — no
    test ever passes an explicit `detected_at`), `detected_at == evaluation_as_of == as_of`
    always. `evaluation_as_of` and `as_of` are both explicitly documented, world-time,
    RESEARCH_AS_OF-style perspective cutoffs (§1's own comment on `evaluation_as_of`;
    `ChangeCandidateRepository.for_company_as_of` filters on `evaluation_as_of`, not
    `detected_at`) — not wall-clock ingestion/system time. `ChangeCandidate` has no field that
    is unconditionally, independently a true system-time value: no `ingested_at`/`recorded_at`
    exist on the class at all (already documented as "a genuine, pre-existing schema
    difference" by `thesis_version.py`'s own docstring), and `detected_at` — the one field
    prior code already substitutes for that role (`ThesisVersion`'s and `CausalAnalysis`'s own
    repositories both do this) — collapses to the same world-time value as `evaluation_as_of`
    in every actual, exercised code path today. **This is a genuine, pre-existing schema gap in
    `ChangeCandidate`, not something invented or overlooked by this design** — see §5 for how it
    is handled without inventing a new field or a false guarantee.

12b. **`ExpectedEvent.recorded_at` is a true, independent system-time field — verified against
    `tests/forecasts/test_calendar.py`.** Its fixture (`_event()`, line ~14-20) sets
    `as_of_time`, `detected_at`, `ingested_at`, and `recorded_at` as four independently-supplied
    values with no default-coupling between them — matching the universal Phase 1+ convention
    `point_in_time/temporal.py`'s own header docstring defines (`recorded_at`: "this engine's own
    system-time record of when it persisted this fact"). No default-derivation shortcut couples
    it to `as_of_time`/`detected_at` anywhere. `ExpectedEvent.recorded_at` requires no correction.

12c. **No point in the grounding chain other than `CausalAnalysis.change_candidate_id` can be
    unresolvable, verified by re-reading the repository `add()` methods, not assumed.**
    `ThesisVersionRepository.add()` already guarantees `scenario_set_id` resolves to a real,
    stored `ScenarioSet` before a `ThesisVersion` can be stored at all (`thesis_version.py:329-334`).
    `InMemoryScenarioSetRepository.add()` already guarantees `causal_analysis_id` resolves to a
    real, stored `CausalAnalysis` before a `ScenarioSet` can be stored at all
    (`scenarios.py:309-314`). So for any validly-stored `ThesisVersion`, the `ScenarioSet` and
    `CausalAnalysis` two hops up the chain are unconditionally guaranteed to exist and be
    fetchable — the *only* point where the chain can genuinely fail to resolve is
    `CausalAnalysis.change_candidate_id is None` (§1.1 fact 1). This confirms
    `GROUNDING_UNRESOLVABLE` is the complete, correct reason for that entire branch — no second
    "chain broken partway through" reason code is needed, because that failure mode cannot
    occur against validly-stored objects.

13. **No production code produces a resolved `ExpectedEvent` yet.** `discovery_engine.py` is the
    only production call site that constructs a `PROMOTED` `ChangeCandidate`; nothing anywhere
    constructs an `ExpectedEvent` with a terminal `resolution_status` outside of tests. The
    Expectation Calendar's own module docstring frames "the deterministic MONITOR that would
    watch real evidence over time and transition a stored event's `resolution_status`" as
    "Thesis Watch (§46) territory" — a pre-RFC framing that reads as conflating *event
    resolution* (which the approved RFC assigns to the Expectation Calendar, §46.1's
    "Expectation Calendar owns event resolution" boundary) with *thesis relevance evaluation*
    (which is this design's actual scope). This design does **not** change that docstring (no
    production code changes) but does not follow its framing either — see §8's ownership
    boundary. This also means there is, today, no real first caller at all for the
    `ExpectedEvent` path — see §10.

## 2. V1 scope

Exactly what §46.1 approves, no more:

- Two signal types only: a `PROMOTED` `ChangeCandidate`, and a resolved `ExpectedEvent`.
- Exactly three output states: `TRIGGER_REEVALUATION`, `NO_TRIGGER`, `UNKNOWN_RELEVANCE`.
- A deterministic function of already-stored, already-immutable objects — no LLM call, no
  learned model, no confidence score, no scoring.
- Idempotent per `(thesis_version_id, signal_type, signal_id)`.
- Never mutates `ThesisVersion`. Never performs thesis synthesis, portfolio logic, or any
  BUY/SELL/HOLD/sizing action. Never creates evidence.

This design covers: the evaluation record's schema (if persisted), its repository, and the
deterministic evaluator functions. It explicitly does **not** cover: any live caller/scheduler
wiring beyond identifying the first candidate integration point (§10), the downstream
re-evaluation process that consumes `TRIGGER_REEVALUATION` (§9), or any Attention/`AnalysisTask`
concept.

## 3. Proposed minimal schema

**Decision: yes, `ThesisWatchEvaluation` should be a persisted, immutable record.**
Rationale, matching the RFC's own considerations: idempotency cannot be enforced across process
restarts without persistence; `UNKNOWN_RELEVANCE` is a genuine, auditable result the RFC
explicitly forbids discarding or auto-coercing (§46.1); a later thesis-reevaluation process
needs a durable, queryable handoff surface (§9); and every other decision-shaped record in this
codebase with comparable auditability requirements (`ChangeCandidate`, `CausalAnalysis`,
`MethodologyVersion`) is persisted, not computed-and-discarded.

**Minimal audit-provenance check, against the three questions a historical evaluation must
answer:**

- *What result did the gate return?* — `result: ThesisWatchOutcome`.
- *Why did it return that result?* — `reason_code: ThesisWatchReasonCode` (a small closed enum,
  never free text — see below).
- *Which immutable records did that reasoning depend on?* — `thesis_version_id` (the frozen
  thesis) plus `(signal_type, signal_id)` (the qualifying signal) name every input the decision
  used; every object in between (`ScenarioSet`, `CausalAnalysis`, the grounding
  `ChangeCandidate`) is itself permanently, immutably reachable by re-walking the exact chain in
  §7 starting from `thesis_version_id` — reference-only is sufficient (§4 confirms this
  formally). `result`/`reason_code` are therefore both necessary in addition to the six identity/
  timing fields — dropping either would leave one of the three questions unanswerable from the
  stored record alone.

`reason_code`'s exact seven-member vocabulary is derived from §7's decision rules, not adopted
from the task's own illustrative list mechanically: six of the task's seven suggested codes map
directly onto one real branch each; the seventh, `MISSING_REQUIRED_SIGNAL_FIELD`, is **excluded**
because fact 4/fact 5 (§1) establish it has no reachable branch against the real schema — every
field it would report as "missing" (`ChangeCandidate.metric_id`/`change_family`, on either the
incoming candidate or, via fact 3's authoritative lookup, the resolved grounding candidate) is a
required, non-`Optional` field on `ChangeCandidate` itself, so it can never actually be missing
once the object exists. Including an enum member with no constructible firing condition would be
exactly the kind of untestable, half-real branch CLAUDE.md's "no half-finished implementations"
principle warns against. `GROUNDING_UNRESOLVABLE` already covers the one real way the
`ChangeCandidate` path reaches `UNKNOWN_RELEVANCE` (fact 4, fact 12c).

```python
class ThesisWatchSignalType(Enum):
    """Closed, V1-only vocabulary. Not a generic signal/event registry —
    adding a third value is itself a methodology question (§46.1's own
    V1 signal universe), not a schema extension to make casually."""

    CHANGE_CANDIDATE = "CHANGE_CANDIDATE"
    EXPECTED_EVENT = "EXPECTED_EVENT"


class ThesisWatchOutcome(Enum):
    """§46.1's exactly-three output states. No more may be added without
    a Method Change RFC."""

    TRIGGER_REEVALUATION = "TRIGGER_REEVALUATION"
    NO_TRIGGER = "NO_TRIGGER"
    UNKNOWN_RELEVANCE = "UNKNOWN_RELEVANCE"


class ThesisWatchReasonCode(Enum):
    """The smallest set of reasons that makes each deterministic branch
    in §6 independently inspectable and testable. Not a general
    diagnostics taxonomy — one code per branch, no more."""

    METRIC_MATCH = "METRIC_MATCH"                                # ChangeCandidate primary path -> TRIGGER
    GROUNDING_FAMILY_MATCH = "GROUNDING_FAMILY_MATCH"             # ChangeCandidate secondary path -> TRIGGER
    NO_GROUNDING_OVERLAP = "NO_GROUNDING_OVERLAP"                 # ChangeCandidate, resolvable, no overlap -> NO_TRIGGER
    GROUNDING_UNRESOLVABLE = "GROUNDING_UNRESOLVABLE"             # ChangeCandidate, CausalAnalysis.change_candidate_id is None -> UNKNOWN_RELEVANCE
    EXPECTED_EVENT_OCCURRED = "EXPECTED_EVENT_OCCURRED"           # ExpectedEvent -> TRIGGER
    EXPECTED_EVENT_DELAYED = "EXPECTED_EVENT_DELAYED"             # ExpectedEvent -> TRIGGER
    EXPECTED_EVENT_FAILED_TO_OCCUR = "EXPECTED_EVENT_FAILED_TO_OCCUR"  # ExpectedEvent -> TRIGGER


@dataclass(frozen=True)
class ThesisWatchEvaluation:
    """One permanent, immutable record of evaluating exactly one
    qualifying signal against exactly one frozen ThesisVersion, per
    docs/ENGINE_SPEC.md §46.1. Never mutated; a later re-evaluation of
    the same signal against a LATER ThesisVersion is a new, independent
    record (a different thesis_version_id), never a revision of this one.

    Deliberately has no as_of_time/detected_at/ingested_at/
    publicly_available_at: this record describes an internal
    deterministic computation over already-recorded internal objects,
    not a new fact about the world with its own public-availability
    timestamp -- the same reasoning that gives MethodologyVersion only
    a recorded_at, not the full FACT/DERIVED four-field timing bundle.
    """

    thesis_watch_evaluation_id: str

    thesis_version_id: str
    signal_type: ThesisWatchSignalType
    signal_id: str

    result: ThesisWatchOutcome
    reason_code: ThesisWatchReasonCode

    methodology_version: str
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("recorded_at", self.recorded_at)
        if not isinstance(self.signal_type, ThesisWatchSignalType):
            raise ValueError(f"signal_type must be a ThesisWatchSignalType member, got {self.signal_type!r}")
        if not isinstance(self.result, ThesisWatchOutcome):
            raise ValueError(f"result must be a ThesisWatchOutcome member, got {self.result!r}")
        if not isinstance(self.reason_code, ThesisWatchReasonCode):
            raise ValueError(f"reason_code must be a ThesisWatchReasonCode member, got {self.reason_code!r}")
        _require_consistent_result_and_reason(self.result, self.reason_code)


_REASON_TO_RESULT = {
    ThesisWatchReasonCode.METRIC_MATCH: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.GROUNDING_FAMILY_MATCH: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.NO_GROUNDING_OVERLAP: ThesisWatchOutcome.NO_TRIGGER,
    ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE: ThesisWatchOutcome.UNKNOWN_RELEVANCE,
    ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED: ThesisWatchOutcome.TRIGGER_REEVALUATION,
    ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR: ThesisWatchOutcome.TRIGGER_REEVALUATION,
}


def _require_consistent_result_and_reason(result: ThesisWatchOutcome, reason_code: ThesisWatchReasonCode) -> None:
    expected = _REASON_TO_RESULT[reason_code]
    if result is not expected:
        raise ValueError(
            f"result {result.value} is inconsistent with reason_code {reason_code.value}, which always implies "
            f"{expected.value} — this pairing can never legitimately occur"
        )
```

**Fields deliberately excluded, and why:**

- `run_id` — every other derived record carries this as an LLM/batch-pipeline run identity. The
  evaluator has no LLM call and no batch/run concept (it is a pure function, callable ad hoc);
  `MethodologyVersion` — the nearest precedent for a non-LLM governance/control record — also
  omits it. Excluded.
- `as_of_time` / `detected_at` / `ingested_at` / `publicly_available_at` — see the schema
  docstring and fact 9 above.
- Any snapshot of the resolved grounding chain (e.g. the grounding `ChangeCandidate`'s own
  `metric_id`/`change_family` value at evaluation time) — not stored, because every input in the
  chain (`ThesisVersion`, `ScenarioSet`, `CausalAnalysis`, `ChangeCandidate`) is itself
  permanent and immutable, so the exact grounding used for any past evaluation is always
  exactly reproducible from `thesis_version_id` alone, at any future time. Flagged as the one
  plausible "richer" alternative if audit experience later shows re-derivation is inconvenient
  (unresolved question, §12) — not adopted now, matching the RFC's own "reject a richer
  alternative absent demonstrated need" pattern for its (B) rejected design.
- A snapshot of `ExpectedEvent.resolution_status` beyond what `reason_code` already encodes —
  redundant; the three `EXPECTED_EVENT_*` reason codes already carry this exact information,
  and the underlying `ExpectedEvent` record itself is immutable and always resolvable via
  `signal_id`.

**Snapshot question, resolved formally (verified, not assumed): references are sufficient — no
snapshot of the grounding chain is needed.** Every object the evaluator's reasoning depends on
is confirmed immutable at the repository-API level, with no update/replace/mutate method on any
of them: `ThesisVersion` (`ThesisVersionRepository` exposes only `add`/`get`/`for_company`/
`for_thesis`), `ScenarioSet` (`add`/`get` only; "permanent facts... never mutated," its own
docstring), `CausalAnalysis` (`add`/`get`/`research_as_of` only; "analyses are permanent," its
own repository docstring), `ChangeCandidate` (`add`/`get`/`for_company`/`for_company_as_of` only;
"candidates are immutable once recorded"), `ExpectedEvent` (`add`/`get`/`for_subject`/
`for_scenario_set` only; a later resolution is always a new, independent record, never a
mutation). None of the five objects the grounding chain traverses (§7) can be updated in place
through any repository this design or any existing code depends on. The one theoretical mutation
vector — a caller that already holds a direct Python reference forcibly bypassing a frozen
dataclass via `object.__setattr__` — is explicitly acknowledged by `thesis_version.py`'s own
repository docstring as a universal, already-accepted exposure across **every** repository in
this codebase (not something unique to `ThesisVersion` or introduced by Thesis Watch), and no
existing repository defends against it with a snapshot. Requiring `ThesisWatchEvaluation` alone
to snapshot its inputs against a threat model every other repository in the codebase already
accepts would be inconsistent, not more correct. **Conclusion: reference-only (`thesis_version_id`
+ `signal_type`/`signal_id`) is the correct, sufficient design; no upstream record can mutate
destructively through any sanctioned code path, so no snapshot is warranted.**

## 4. Identity / idempotency semantics

- **Storage identity:** `thesis_watch_evaluation_id`, a caller-generated, permanent opaque
  string — matching every other entity in this codebase (`candidate_id`, `analysis_id`,
  `scenario_set_id`, `thesis_version_id`, `methodology_version`, none of which are
  auto-generated by their own repository).
- **Uniqueness invariant, enforced by the repository, not by the dataclass:** no two stored
  evaluations may share `(thesis_version_id, signal_type, signal_id)`. This is deliberately a
  repository-level `add()` check (raise `ValueError` and write nothing on violation), the same
  "reject a duplicate identity outright, zero partial mutation" discipline
  `ChangeCandidateRepository`/`InMemoryMethodologyVersionRepository`/`CausalAnalysisRepository`
  all already use for their own single-field identities — just applied to a composite key here.
  This is a genuinely new pattern in this codebase (no existing repository enforces a
  *composite* natural-key uniqueness today), so it is called out explicitly rather than assumed
  to already exist somewhere.
- **What idempotency means in practice:** calling the evaluator twice for the same
  `(thesis_version_id, signal_type, signal_id)` and attempting to persist both results raises on
  the second `add()`. The evaluator function itself (§6) is a pure computation and may be called
  any number of times safely — idempotency is a **storage-layer** guarantee, not something the
  pure decision function needs to know about. A caller that wants to avoid the exception path in
  normal operation should check `for_signal(signal_type, signal_id)` (or
  `for_thesis_version(thesis_version_id)`) first; the repository's own rejection remains as
  defense-in-depth, matching this codebase's consistent "never trust the caller to have checked
  first" posture.
- **A later `ThesisVersion` may independently re-evaluate the same signal** — this falls out
  directly from `thesis_version_id` being part of the natural key, no special-casing needed.

## 5. Timing / PIT invariants

`ThesisWatchEvaluation` has one timing field: `recorded_at`. The required invariant, enforced in
the repository's `add()`:

```text
evaluation.recorded_at >= thesis_version.recorded_at
evaluation.recorded_at >= <signal's own system-time-equivalent field>
```

where the signal's system-time-equivalent field is:

- **`ExpectedEvent.recorded_at`, when `signal_type is EXPECTED_EVENT`.** Verified (fact 12b, §1)
  against `tests/forecasts/test_calendar.py`'s own fixture: `as_of_time`/`detected_at`/
  `ingested_at`/`recorded_at` are four independently-supplied values, matching the universal
  Phase 1+ system-time convention (`point_in_time/temporal.py`'s own header). This field is
  correct as originally proposed; no change needed.

- **`ChangeCandidate.detected_at`, when `signal_type is CHANGE_CANDIDATE` — a documented,
  pre-existing schema limitation, not a clean guarantee (revised from the original draft, which
  presented this as equivalent in strength to the `ExpectedEvent` case).** Verified (fact 12a,
  §1) against `discovery_engine.py:263` and every test in `tests/change_discovery/`:
  `detected_at` defaults to, and in every actually-exercised code path today equals, `as_of` —
  the same world-time RESEARCH_AS_OF cutoff `evaluation_as_of` also holds, not an independent
  wall-clock system timestamp. `ChangeCandidate` has no field that unconditionally, independently
  represents "system time this record became available to the engine" — it has no
  `ingested_at`/`recorded_at` at all (already documented elsewhere as a genuine, pre-existing
  schema gap), and its one candidate substitute, `detected_at`, collapses to a world-time value
  in practice.

  **Resolution, per the task's own instruction not to invent a new timestamp:** this design
  still uses `detected_at` for this check — not because it is a sound system-time guarantee, but
  because it is the exact same substitution two other shipped repositories already make for the
  identical object (`ThesisVersion.add()` and `CausalAnalysis.add()` both order against
  `ChangeCandidate.detected_at` in their own `require_dependent_not_before_dependency` calls).
  Using anything else here would make `ThesisWatchEvaluation` *less* internally consistent with
  the rest of the codebase, not more correct — the gap is in `ChangeCandidate` itself, not in
  which existing field best approximates the missing one. **This is flagged as a concrete,
  pre-existing blocker to a fully sound `ChangeCandidate`-path PIT guarantee, not fixed here**:
  fixing it would mean adding a real `ingested_at`/`recorded_at` pair to `ChangeCandidate`
  itself, a production schema change to a Phase 2 entity that is explicitly out of this
  correction task's scope (and would need its own review, since two other shipped repositories'
  existing `detected_at`-substitution calls would need to be revisited too). Until that schema
  gap is closed, the `ChangeCandidate`-path invariant enforces "not before the same world-time
  cutoff the candidate was evaluated under" rather than "not before the candidate was truly
  possessed by the engine" — a materially weaker (but not zero) guarantee than the
  `ExpectedEvent` path gets. **This does not block Slice A or Slice B**: the check is still
  well-defined, still deterministic, still uses an existing field with an established precedent,
  and still fails closed (raises) rather than silently passing; it is a documented limitation of
  the guarantee's strength, not an unresolvable design gap in the schema being proposed here.

This is **not** implemented by calling `require_dependent_not_before_dependency` — that helper's
signature requires a `publicly_available_at` value on both sides, and `ThesisWatchEvaluation` has
no such dimension (§3). Reusing it would mean fabricating a fake `publicly_available_at` for an
internal governance-style record, which is exactly the kind of dishonest schema-shoehorning
CLAUDE.md's "do not hide missing data" principle warns against. The direct precedent instead is
`InMemoryMethodologyVersionRepository.add()`'s own hand-written `recorded_at`-only monotonicity
check (added this session, commit `be8e980`) — a small, local check, raising `ValueError` (not
`TemporalIntegrityError`, matching that exact precedent) with a message naming both records and
their timestamps.

This also structurally satisfies §46.1's "cannot use evidence that was unavailable at evaluation
time" requirement and "evaluation records append-only so later evidence cannot retroactively
change a historical result" — since evaluations are permanent (§4) and every dependency check
runs once, at `add()` time, against already-immutable inputs.

## 6. Evaluator API

Two small, explicitly-typed entry points — not a generic dispatch/event framework, per the
task's own anti-overengineering constraint and matching this codebase's existing preference for
named functions over generic handlers (e.g. `causal_analyst.py`'s role-specific functions).

```python
def evaluate_change_candidate(
    thesis: ThesisVersion,
    candidate: ChangeCandidate,
    *,
    scenario_sets: ScenarioSetRepository,
    causal_analyses: CausalAnalysisRepository,
    change_candidates: ChangeCandidateRepository,
) -> tuple[ThesisWatchOutcome, ThesisWatchReasonCode]:
    """Pure decision function — no I/O beyond the read-only repository
    lookups needed to resolve the thesis's own grounding chain, no
    timestamps, no identity, no persistence. Requires candidate.status
    is CandidateStatus.PROMOTED (raises ValueError otherwise — an
    unpromoted candidate is not a V1 signal at all, per §46.1's V1
    signal universe; this is a caller-contract violation, not a
    NO_TRIGGER/UNKNOWN_RELEVANCE branch)."""


def evaluate_expected_event(
    thesis: ThesisVersion,
    event: ExpectedEvent,
) -> tuple[ThesisWatchOutcome, ThesisWatchReasonCode]:
    """Pure decision function. Requires event.scenario_set_id ==
    thesis.scenario_set_id and event.resolution_status is not UNKNOWN
    (raises ValueError otherwise, per fact 7 — a non-matching or
    unresolved event is simply not dispatched to this evaluator at
    all, never a NO_TRIGGER/UNKNOWN_RELEVANCE branch). Given the
    precondition holds, this function is total and always returns
    TRIGGER_REEVALUATION with one of the three EXPECTED_EVENT_* reason
    codes — no UNKNOWN_RELEVANCE case exists on this path (fact 7,
    RFC line 97)."""
```

Both are deterministic, perform no LLM calls, no portfolio logic, no thesis mutation, and no
generic task routing — structurally, by only ever reading their typed inputs and repository
arguments and returning a plain `(outcome, reason_code)` tuple.

**Persistence is a separate, thin orchestration step**, not part of either pure function:

```python
def record_change_candidate_evaluation(
    thesis: ThesisVersion,
    candidate: ChangeCandidate,
    *,
    thesis_watch_evaluations: ThesisWatchEvaluationRepository,
    scenario_sets: ScenarioSetRepository,
    causal_analyses: CausalAnalysisRepository,
    change_candidates: ChangeCandidateRepository,
    thesis_watch_evaluation_id: str,
    recorded_at: dt.datetime,
    methodology_version: str,
) -> ThesisWatchEvaluation:
    """Calls evaluate_change_candidate, builds the ThesisWatchEvaluation
    record, and persists it via thesis_watch_evaluations.add() (which
    re-validates independently, per this codebase's universal
    defense-in-depth convention). One equivalent function for the
    ExpectedEvent path."""
```

This split (pure decision vs. thin persistence wrapper) mirrors the existing separation between
`_validate_methodology_version_invariants` (pure) and
`InMemoryMethodologyVersionRepository.add()` (persists + re-validates) already used in
`methodology/versions.py`.

## 7. Exact deterministic decision rules

Restated precisely against the real field names resolved in §1 (methodology unchanged from
§46.1 — this is purely a field-accurate restatement):

**ChangeCandidate path** (`candidate.status` must be `PROMOTED`):

```text
causal_analysis = causal_analyses.get(scenario_sets.get(thesis.scenario_set_id).causal_analysis_id)

IF causal_analysis.change_candidate_id is None:
    -> UNKNOWN_RELEVANCE, GROUNDING_UNRESOLVABLE

ELSE:
    grounding = change_candidates.get(causal_analysis.change_candidate_id)   # guaranteed to exist

    IF candidate.metric_id == grounding.metric_id:
        -> TRIGGER_REEVALUATION, METRIC_MATCH

    ELIF candidate.change_family == grounding.change_family:                 # ChangeFamily enum equality
        -> TRIGGER_REEVALUATION, GROUNDING_FAMILY_MATCH

    ELSE:
        -> NO_TRIGGER, NO_GROUNDING_OVERLAP
```

**ExpectedEvent path** (precondition: `event.scenario_set_id == thesis.scenario_set_id` and
`event.resolution_status is not UNKNOWN` — enforced by raising, not branching, per §6):

```text
IF event.resolution_status is OCCURRED:        -> TRIGGER_REEVALUATION, EXPECTED_EVENT_OCCURRED
IF event.resolution_status is DELAYED:         -> TRIGGER_REEVALUATION, EXPECTED_EVENT_DELAYED
IF event.resolution_status is FAILED_TO_OCCUR: -> TRIGGER_REEVALUATION, EXPECTED_EVENT_FAILED_TO_OCCUR
```

## 8. Dependency / repository requirements

`evaluate_change_candidate` needs read access to exactly three repositories:
`ScenarioSetRepository`, `CausalAnalysisRepository`, `ChangeCandidateRepository` — the exact
three hops in the grounding chain (§1.1 fact 1, fact 3), no more. `evaluate_expected_event`
needs none (everything it uses is already on the two objects passed in).

`record_change_candidate_evaluation`/`record_expected_event_evaluation` additionally need the
new `ThesisWatchEvaluationRepository` itself. Neither needs `ThesisVersionRepository`,
`ValidatedAsymmetryAssessmentRepository`, or `PayoffAssessmentRepository` — the caller is assumed
to already hold a real `ThesisVersion` object (obtained however the caller obtains one; this
design does not add a new way to look one up).

**Ownership boundary (explicit, since fact 13 shows the existing `calendar.py` docstring blurs
this):** the Expectation Calendar owns *whether and how* an `ExpectedEvent` gets resolved
(`OCCURRED`/`DELAYED`/`FAILED_TO_OCCUR`/still-`UNKNOWN`) — nothing in this design constructs,
resolves, or judges an `ExpectedEvent`. Thesis Watch's evaluator only ever consumes an
already-resolved, already-stored `ExpectedEvent` and decides *whether it is relevant to one
specific thesis*. Symmetrically, Change Discovery's own Materiality Gate (§21) owns whether a
candidate is company-level material enough to be `PROMOTED` at all; nothing here re-runs or
second-guesses that gate — `evaluate_change_candidate` requires an already-`PROMOTED` candidate
as a precondition, never evaluates a `PENDING`/`REJECTED` one.

## 9. Package placement

New sibling package: `src/investment_engine/thesis_watch/`, matching the existing 1:1
package-per-domain-component convention (`thesis/`, `forecasts/`, `underwriting/`, etc. are all
separate top-level packages under `investment_engine/`, and the architecture map already treats
"C. THESIS/VALUATION WATCH §46" as its own box, not a sub-concern of `thesis/`).

```text
src/investment_engine/thesis_watch/
    __init__.py
    evaluation.py     # ThesisWatchSignalType, ThesisWatchOutcome, ThesisWatchReasonCode,
                       # ThesisWatchEvaluation, ThesisWatchEvaluationRepository,
                       # InMemoryThesisWatchEvaluationRepository,
                       # evaluate_change_candidate, evaluate_expected_event,
                       # record_change_candidate_evaluation, record_expected_event_evaluation

tests/thesis_watch/
    __init__.py
    test_evaluation.py
```

No new top-level package beyond this one; no generic "monitoring" or "watch" framework module.

## 10. First caller / integration boundary

**ChangeCandidate path:** `discovery_engine.py`'s `PROMOTED`-candidate construction point
(`discovery_engine.py:737`) is the one real, existing, deterministic production trigger — the
moment a new material change is confirmed is exactly the moment Thesis Watch would need to know
about it. Wiring this in is explicitly **not** part of this design (per the task's own
instruction) and is deferred to Slice C (§13).

**ExpectedEvent path:** there is currently **no** real caller to integrate against (fact 13) —
no production code resolves an `ExpectedEvent` at all yet. Caller integration on this path is
therefore not merely deferred but genuinely blocked on a component that does not exist (the
Expectation Calendar's own resolution monitor), which is outside this design's scope entirely.

**ThesisVersion selection for Slice C — resolved as a confirmed, hard blocker, not a soft
open question (revised from the original draft's framing).**

*Does the existing model already provide an unambiguous "current/open thesis version(s) for
company X" concept?* **No — verified, not assumed.** `ThesisVersionRepository` exposes only
`get`/`for_company`/`for_thesis`, none of which single out a "current" subset;
`for_company`/`for_thesis` return every stored version ever recorded for that scope.
`thesis_version.py`'s own module docstring states this is a **deliberate** omission: "Deliberately
NOT introduced: a no-fork/single-head constraint (two versions may share the same predecessor —
no canonical document requires otherwise...), a current/head-version concept, active/closed
thesis state, optimistic locking." This is not merely "no query method exists yet" — it is
structurally stronger than that: the model explicitly **permits forking** (two distinct
`ThesisVersion`s may legitimately share the same `previous_thesis_version_id`), so even a
purely-derived "latest version by lineage traversal" (the same kind of derivation
`MethodologyVersion`'s own tail-resolution already does) is not well-defined here — unlike
`MethodologyVersion`'s lineage, which structurally enforces a single linear chain (tail-only
extension, no forking possible), `ThesisVersion`'s lineage can have multiple simultaneous "tips"
with no existing tie-break rule for which one is canonical. A "most recent by `as_of_time`
across all of a company's versions" heuristic would silently ignore this — it would pick a
single winner across possibly-unrelated thesis lineages/forks without any policy basis for doing
so.

*Does resolving this require a repository-derived current-head selection, or a separate design
decision?* **A separate design decision — this is a genuine, confirmed model gap, not an
engineering task this document can close by writing a query.** Per the task's own instruction,
no `is_active`/`status` field is invented here casually; introducing one would itself be a
product decision about whether forking should now be disallowed or how "current" should be
defined, resolved with new information about how Decision Discipline / Slice C's caller actually
wants to use the concept — not something to decide as a side effect of a Thesis Watch design
correction.

**Slice C is therefore explicitly BLOCKED on this open question — see §14.** This blocks
*only* Slice C's caller-orchestration logic (which specific `ThesisVersion`s to fetch and pass to
the evaluator). It does **not** block Slice A (schema/repository, which stores whatever
`thesis_version_id` a caller supplies, with no opinion on how that caller chose it) or Slice B
(the pure evaluator functions, which take an already-resolved `ThesisVersion` object as a direct
argument and have no selection logic of their own at all — see §6's signatures, unchanged by this
correction).

## 11. Test plan

Restating the task's own list against the real, resolvable objects (with the two adjustments
fact 4/fact 5 above require, called out explicitly):

**ChangeCandidate:**
- exact `metric_id` match against the grounding candidate → `TRIGGER_REEVALUATION` /
  `METRIC_MATCH`.
- `metric_id` differs, `change_family` matches the grounding candidate's own family →
  `TRIGGER_REEVALUATION` / `GROUNDING_FAMILY_MATCH`.
- unrelated promoted candidate (neither `metric_id` nor `change_family` overlaps a resolvable
  grounding) → `NO_TRIGGER` / `NO_GROUNDING_OVERLAP`.
- `CausalAnalysis.change_candidate_id is None` (grounding unresolvable) →
  `UNKNOWN_RELEVANCE` / `GROUNDING_UNRESOLVABLE`.
- ~~missing incoming `metric_id`~~ — **not constructible**: `ChangeCandidate.metric_id` is a
  required, non-`Optional` field (fact 5); no test can build a real `PROMOTED` candidate without
  one. Dropped, with this note in place of the test, per fact 5.
- a non-`PROMOTED` candidate passed to `evaluate_change_candidate` → raises `ValueError`
  (precondition violation, §6) — added, since the task's own boundary tests already require the
  evaluator to reject inputs outside V1's signal universe.
- same signal against two different theses (different grounding chains) → different outcomes for
  each — confirms per-`(thesis_version_id, signal)` evaluation, not a global answer.

**ExpectedEvent:**
- matching `scenario_set_id` + `OCCURRED` → `TRIGGER_REEVALUATION` / `EXPECTED_EVENT_OCCURRED`.
- matching `scenario_set_id` + `DELAYED` → `TRIGGER_REEVALUATION` / `EXPECTED_EVENT_DELAYED`.
- matching `scenario_set_id` + `FAILED_TO_OCCUR` → `TRIGGER_REEVALUATION` /
  `EXPECTED_EVENT_FAILED_TO_OCCUR`.
- non-matching `scenario_set_id` → `evaluate_expected_event` raises `ValueError` (fact 7; **not**
  a `NO_TRIGGER`/"not applicable" return value — adjusted from the task's own phrasing to match
  the RFC's explicit "not dispatched at all" framing).
- still-`UNKNOWN` `resolution_status` → `evaluate_expected_event` raises `ValueError` (same
  reasoning; not evaluated, not returned as a state).

**Idempotency:**
- `add()`-ing a second `ThesisWatchEvaluation` for the same `(thesis_version_id, signal_type,
  signal_id)` raises `ValueError`, and the repository's stored state is unchanged after the
  failed call.
- the same signal against a *later* `ThesisVersion` (different `thesis_version_id`) succeeds and
  produces an independent record.

**PIT:**
- `add()` rejects an evaluation whose `recorded_at` precedes `thesis_version.recorded_at`.
- `add()` rejects an `EXPECTED_EVENT`-typed evaluation whose `recorded_at` precedes
  `ExpectedEvent.recorded_at` — a genuine system-time guarantee (§5, fact 12b).
- `add()` rejects a `CHANGE_CANDIDATE`-typed evaluation whose `recorded_at` precedes
  `ChangeCandidate.detected_at` — enforced identically, but this test should be labeled (in a
  comment, not a weaker assertion) as covering the documented weaker guarantee from §5/fact 12a,
  not a true system-time check, so a future reader does not mistake it for one.
- once persisted, a `ThesisWatchEvaluation`'s `result`/`reason_code` cannot be changed — no
  update/replace method exists on the repository at all (append-only, matching every other
  repository in this codebase).

**Boundaries:**
- `evaluate_change_candidate`/`evaluate_expected_event` never call any method that could mutate
  a `ThesisVersion`, `ScenarioSet`, `CausalAnalysis`, `ChangeCandidate`, or `ExpectedEvent` (all
  of these repositories only expose `get`/`add`/read accessors in this codebase already, so this
  is enforced structurally by the types accepted, not merely by a test — but a test asserting no
  such call happens is still worth having as a regression guard).
- no test constructs, references, or asserts the existence of `AnalysisTask`,
  `CognitionAssignment`, an Attention queue, or any portfolio/decision object anywhere in this
  slice's tests.
- `UNKNOWN_RELEVANCE` round-trips through `add()`/`get()`/`for_thesis_version()` unchanged — it
  is not filtered, coerced, or hidden by any repository method.

## 12. Explicit non-goals

Everything the task's anti-overengineering list names: `AnalysisTask`, `CognitionAssignment`, an
Attention queue, a generic signal/event abstraction, an event bus, a graph framework, an LLM
relevance scorer, a trigger score, a learned classifier, portfolio logic, Opportunity Cost,
automatic trading, a thesis synthesis engine, and the full re-evaluation workflow. None of these
is introduced, referenced as a dependency, or left as a stub anywhere in this design.

Also explicitly not in scope: any change to `ExpectedEvent`, `ChangeCandidate`, `CausalAnalysis`,
`ScenarioSet`, or `ThesisVersion` themselves (all read-only inputs); any change to the
Expectation Calendar's event-resolution logic (fact 13's flagged docstring tension is noted, not
fixed); a decision on which `ThesisVersion`s Slice C should evaluate against (§10, left open);
whether the resolved grounding chain should be snapshotted into the evaluation record (§3, left
open).

## 13. Backward compatibility / migration

None required. `ThesisWatchEvaluation` is an entirely new table/module with no existing rows, no
existing readers, and no existing schema it supersedes or restates. No existing repository,
dataclass, or migration is touched by this design.

## 14. Recommended implementation slices

Revised from the original draft: the sequence itself is unchanged, but Slice C's status is now
stated as an explicit, hard **BLOCKED** — not a soft "resolves this as part of its own design" —
per §10's confirmed finding that `ThesisVersion` selection is a genuine model gap, not an
engineering task. Four slices (Slice C split into "the part that is ready" and "the part that is
blocked" would be premature — Slice C simply does not start until its blocker clears), mirroring
the `methodology_versions` Slice A/B precedent (schema+repository first, behavior second, live
wiring last):

```text
Slice A — ThesisWatchEvaluation schema + repository            [READY]
    ThesisWatchSignalType, ThesisWatchOutcome, ThesisWatchReasonCode, ThesisWatchEvaluation;
    ThesisWatchEvaluationRepository (add/get/for_thesis_version/for_signal) with the
    referential-integrity, composite-uniqueness, and recorded_at-monotonicity invariants from
    §4/§5 (including the documented, not fixed, ChangeCandidate detected_at limitation). No
    evaluator logic yet — matches Methodology Versions' own Slice A scope exactly (schema +
    repository, no bootstrap/behavior). Not blocked by §10's ThesisVersion-selection gap: the
    repository stores whatever thesis_version_id a caller supplies and has no selection logic
    of its own.

Slice B — deterministic evaluator                               [READY]
    evaluate_change_candidate, evaluate_expected_event (pure functions, §6/§7), plus
    record_change_candidate_evaluation/record_expected_event_evaluation (thin persistence
    wrappers over Slice A's repository). Full test suite from §11. Not blocked by §10's gap
    either: both functions take an already-resolved ThesisVersion object as a direct argument
    and never decide which ThesisVersion to evaluate — that decision is entirely the caller's,
    which is exactly what makes it a Slice C concern and not a Slice B one.

Slice C — narrow caller integration (ChangeCandidate path only)     [BLOCKED]
    Wire discovery_engine.py's PROMOTED-candidate moment to call
    record_change_candidate_evaluation for the relevant ThesisVersion(s) for the affected
    company. BLOCKED on §10's confirmed finding: ThesisVersionRepository has no current/open-
    version concept, and the model structurally permits forking (no no-fork/single-head
    constraint), so there is no existing, unambiguous selection rule to implement against —
    resolving this requires a separate design decision (see §10), not an engineering task this
    slice can absorb silently. Slice C does not begin until that decision is made.

Slice D / Later — ExpectedEvent-path integration                [NOT SCHEDULED]
    Not scheduled at all, separately from Slice C's blocker: no production code resolves an
    ExpectedEvent yet (fact 13), so there is no real caller to integrate against regardless of
    how §10's ThesisVersion-selection question is eventually resolved. Out of scope until the
    Expectation Calendar's own resolution mechanism is itself designed.
```

**Slices ready to implement now, unaffected by this correction: A and B.** Slice C remains
explicitly blocked pending the separate design decision identified in §10; Slice D/Later remains
unscheduled pending a component that does not yet exist.

## Unresolved design questions carried forward (not decided by this document)

Revised from the original draft: item 1 below is upgraded from a soft "efficiency question" to a
confirmed hard blocker (§10, §14); item 2 is downgraded from "unresolved" to a closed decision,
since §3/§4 now formally resolve it (reference-only, no snapshot) rather than merely leaning that
way; a new item 4 records the `ChangeCandidate` schema gap fact 12a (§1, §5) surfaced this round.

1. **(Hard blocker, Slice C, confirmed §10/§14.)** Which `ThesisVersion`(s) for a company should
   be evaluated against a newly-promoted candidate — `ThesisVersionRepository` has no
   current/open-version concept, and the model structurally permits forking, so there is no
   existing basis for a selection rule. This requires a separate design decision before Slice C
   can begin; it is not something Slice C's own implementation can resolve on its own initiative.
2. **(Closed, not merely leaning this way — §3/§4.)** No snapshot of the resolved grounding
   chain is stored. Every input `ThesisWatchEvaluation` depends on is confirmed immutable at the
   repository-API level (§3/§4's formal review of all five objects' repository surfaces), so
   reference-only (`thesis_version_id` + `signal_type`/`signal_id`) is sufficient by construction,
   not merely "good enough until proven otherwise." Revisiting this would require new evidence
   that re-derivation is genuinely inconvenient in practice, not a pre-emptive change.
3. The RFC's own recorded, non-blocking empirical concern (`OCCURRED`-triggering frequency,
   `docs/IMPLEMENTATION_PLAN.md` §10.5) remains unresolved and is explicitly not addressed by
   this design — it requires real evaluation volume to assess, and any change to the trigger
   rule itself would require its own governance/RFC process, not a schema decision here.
4. **(New this round, §1 fact 12a / §5.)** `ChangeCandidate` has no independent system-time
   field (no `ingested_at`/`recorded_at`; `detected_at` collapses to a world-time value in every
   exercised code path today). This design uses the same `detected_at` substitution two other
   shipped repositories already rely on, documented as a real limitation rather than a clean
   guarantee, but does not fix the underlying gap — that would be a `ChangeCandidate` schema
   change (Phase 2, out of this correction's scope) with its own review implications for the two
   other repositories that already make the same substitution.

---

**Confirmation:** this document introduces no production code, no database/table migration, and
no change to `docs/ENGINE_SPEC.md` §46.1 or any other canonical methodology text. Every rule
restated in §7 is identical in substance to the approved RFC; only field-level resolution
(§1.1) is new, and each such resolution is called out as an implementation detail, not a
methodology change.
