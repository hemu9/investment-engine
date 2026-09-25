# Operational V1 Completion Review

A system-completion review, not an architecture or methodology redesign.
Traces one realistic investment through the actual current repository
(production code, tests, and canonical `methodology_v2.4` docs) to find
the shortest path to a genuinely end-to-end, prospectively usable
Investment Engine V1. No code, prompt, or canonical doc was modified to
produce this document.

**Definition of V1-complete used throughout:** a real opportunity can
move through Discovery → Evidence/Research → Causal Model →
Expectations → Underwriting → Thesis → Decision → Portfolio → Monitoring
→ Outcome → Learning without a critical stage existing only in the
user's head or requiring an undocumented manual reconstruction of state.
A documented, deliberate human decision point is fine. An undefined gap
where a human must hand-reconstruct state from unrelated objects is not.

---

## Part 1 — Tracing one real investment through current production APIs

| Stage | Status | Why |
|---|---|---|
| World / source data → PIT ingestion | **SHIPPED_AND_USABLE** (documents/chunks) / **SHIPPED_BUT_MANUAL_BRIDGE** (metrics) | Real `JsonlSourceDocumentRepository`/`JsonlSourceChunkRepository` exist and are proven (this session's real corpus). `MetricObservation` has no real storage backend and no extraction producer at all — a caller must hand-type every value. |
| Discovery — closed-world | **SHIPPED_BUT_MANUAL_BRIDGE** | `ChangeDiscoveryEngine.evaluate()` is real and deterministic, but requires pre-existing real `MetricObservation` history the system has no way to produce from a real document. Entirely test-fixture-driven today for any real company. |
| Discovery — open-world | **SHIPPED_AND_USABLE** (with disclosed recall limitations) | `extract_state_inception_leads` + `OpenWorldDiscoveryLead` — real, proven end-to-end this session against a real 20-document corpus. Not perfect recall (per this session's own diagnostic), but functional for prospective data collection today. |
| Evidence / research pipeline | **SHIPPED_BUT_MANUAL_BRIDGE** | All 7 Phase-5 roles (`EvidenceExtractor`, `CausalAnalyst`, `ExpectationsAnalyst`, survival/adversarial/validation analysts, `ResearchSynthesizer`) are shipped, tested, and individually correct. Zero real production callers construct any role's first `*Inputs` from a real discovered candidate. |
| Causal model | **PARTIAL** | Same upstream bridge as above; healthy real downstream wiring (`expectations.py`, `adversarial.py`, `synthesis.py`, `thesis_watch/*`, `underwriting/scenarios.py` all really depend on `CausalAnalysisRepository`). |
| Expectations | **PARTIAL** | Same pattern — shipped analyst, no real upstream wiring. |
| Underwriting / forecasts | **SHIPPED_WITH_EXPLICIT_HUMAN_STEP** | `ScenarioSet`/`PayoffAssessment` enforce a real contract (`causal_analysis_id` required); scenario *content* is deliberately left to human/LLM-assisted authorship per the module's own Phase 8 design docstring — a documented decision, not an oversight. |
| Thesis | **SHIPPED_WITH_EXPLICIT_HUMAN_STEP, unexercised** | `ThesisVersion`'s schema is complete and its contract explicit (real required upstream ids), but zero real construction call sites exist anywhere. A human can assemble one today using only real, persistable prior-stage objects — the path exists, it has just never been driven end to end. |
| Decision Discipline | **PARTIAL, unexercised but not undefined** | `HumanDecision`/`ThesisVersionComparison` are real, schema-complete, and have a real downstream consumer (`counterfactuals/ledger.py`). Zero real construction call sites for `HumanDecision` exist yet. |
| Portfolio decision support | **SHIPPED_BUT_MANUAL_BRIDGE** | `PortfolioSnapshot`/`Position` (real, FACT-tier) and `HumanDecision` (real) never reference each other. No query can answer "given current thesis + holdings + cash, what action, and why" without manual cross-referencing. |
| Thesis Watch | **SHIPPED_BUT_MANUAL_BRIDGE (acceptable as a human step if documented)** | `PROMOTED ChangeCandidate → thesis heads → ThesisWatchEvaluation` works and is real. `ThesisWatchEvaluation` is a terminal record — nothing produces a new `ThesisVersion` from it today. Reads as an oversight, not a documented decision, though the fix could simply be documenting the human step rather than building automation. |
| ExpectedEvent monitoring | **SHIPPED_WITH_EXPLICIT_HUMAN_STEP (acceptable)** | Real downstream consumers exist (`survival.py`, `confirmability.py`, `catalyst_alignment.py`, `thesis_watch/evaluation.py`). No live/automatic resolution driver — consistent with the codebase's own decide-once, no-hidden-polling convention; a human or scheduled step invoking the evaluator on demand is coherent. |
| Outcome / postmortem | **BLOCKED** | No `Outcome` type exists anywhere in the repo. `DecisionCounterfactual` records alternatives at decision time only, by design (its own docstring defers outcome tracking). `Forecast.actual_outcome` is a schema field that is never populated. `docs/ENGINE_SPEC.md` itself states this domain is unbuilt except one narrow, non-operational exception. |
| Learning loop | **BLOCKED** | `research_timing.rejected_idea_audit` is the one partial exception (a preregistered sampling mechanism for auditing rejected ideas), and even it admits its real population-builder doesn't exist yet. Nothing consumes an outcome record to inform any later decision. |

---

## Part 2 — Detailed audit

### A. Source / evidence ingestion

Real, non-test backends exist for documents and chunks
(`point_in_time/storage_jsonl.py:105,195`) — proven this session against
a real 20-document corpus with no crawler required. `MetricObservation`
(`point_in_time/metrics.py`) has real provenance validation (a `FACT`
observation must cite a real, existing `SourceDocument`) but **no real
storage backend and no extraction producer** — nothing analogous to
`extract_state_inception_leads` exists for turning a real document into
a real metric value. A caller must hand-type every number.

### B. Discovery

**Closed-world:** `ChangeDiscoveryEngine.evaluate()`
(`change_discovery/discovery_engine.py:274`) is real, deterministic, and
fully implemented, with an explicit caller contract
(`company_id, security_id, metric_id, change_family, as_of`). It calls
`MetricObservationRepository.research_as_of(...)` internally — meaning a
real caller must already hold real metric history, which (per A) nothing
in the system currently produces from real documents. Closed-world
discovery is entirely test-fixture-driven today.

**Open-world:** confirmed unchanged from this session's own extensive
work — capture-only `OpenWorldDiscoveryLead`, `add()`/`get()` only, no
promotion/validation lifecycle, real corpus proven.

### C/D/E. Evidence/research pipeline, causal analysis, expectations

The seven Phase-5 roles share one shape: typed `*Inputs` dataclass →
caller-supplied semantic_fn → strict validation → typed output — the
same pattern `open_world_discovery` uses. All are shipped and tested.
**Zero real production callers exist for any of the seven roles.** No
orchestrator/pipeline module exists anywhere in `src/`. Downstream
wiring, once an object exists, is real and healthy (`CausalAnalysisRepository`
is a genuine required dependency of `expectations.py`, `adversarial.py`,
`synthesis.py`, `thesis_watch/*`, and `underwriting/scenarios.py`).
**This is the same gap appearing three times, not three separate gaps**
— the entire research pipeline's input side, not any individual role, is
what's missing.

### F. Underwriting / forecasts

`ScenarioSet` (`underwriting/scenarios.py`) requires a real
`causal_analysis_id`; its own docstring explicitly states no Scenario
Builder function is built and none is intended at this slice — a
documented Phase 8 design decision ("Hybrid: LLM assumptions under
schema, deterministic valuation math"), not an oversight.
`PayoffAssessment` enforces real invariants (all three branches need
real valuation ranges before `FAVORABLE_ASYMMETRY` can be asserted).
`Forecast`/`ExpectedEvent` (`forecasts/ledger.py`, `forecasts/calendar.py`)
are real, immutable, and really referenced by `thesis/thesis_version.py`
and `decision/thesis_comparison.py`. Constructible and persistable today
given a human already holds valuation judgment in hand.

### G. Thesis

`ThesisVersion` (`thesis/thesis_version.py`) requires real
`scenario_set_id`/`validated_asymmetry_assessment_id`, non-empty
`invalidation_conditions`. Schema-complete, contract explicit. Zero real
construction call sites exist — only test fixtures construct one today.
Thesis-authorship-as-human-judgment is consistent with the engine's own
stated principle that human judgment remains deliberate where specified;
the gap is that this path has never actually been exercised with real
upstream data, which will surface friction on first real use even though
nothing is structurally missing.

### H. Decision Discipline

`HumanDecision` (`decision/human_decision.py`) hard-enforces
`expected_value_old/new`/`portfolio_impact` to `None` at construction
(no formula exists — a real, honest invariant, not a silent gap).
`ThesisVersionComparison` (`decision/thesis_comparison.py`) is real,
deterministic, and already assembles a genuine diff across
`ScenarioProbabilities`/`ImpliedExpectationsSnapshot`/`ResearchSynthesis`.
Zero real construction call sites for `HumanDecision` exist, but a real
downstream consumer does: `counterfactuals/ledger.py` references
`human_decision_id`.

### I. Portfolio decision support

`PortfolioSnapshot`/`Position` (`portfolio/snapshot.py`) are real,
FACT-tier only — no `risk_state`/`driver_clusters`/loss estimates exist
anywhere (explicitly deferred, blocked on its own unresolved methodology
RFC per `docs/IMPLEMENTATION_PLAN.md:320`, unrelated to
`methodology_v2.4`). **`HumanDecision` and `PortfolioSnapshot`/`Position`
never reference each other** — there is no code path answering "given
current thesis, alternatives, existing holdings and cash, what action is
being considered and why" as one query; a human must manually
cross-reference two unlinked repositories today. This is a genuine
missing bridge — the human judgment itself (`decision_reason`) is
already well-defined; what's missing is purely a structural link. The
Portfolio Risk DERIVED half is confirmed a genuine enhancement, not a
V1 blocker: nothing in the end-to-end loop structurally requires computed
risk clustering for a human to hold or decide.

### J. Thesis Watch

`PROMOTED ChangeCandidate → PIT-valid current structural thesis heads →
ThesisWatchEvaluation` is real and works
(`thesis_watch/caller_integration.py`, `thesis_watch/head_selection.py`,
`thesis_watch/evaluation.py`). No code anywhere constructs a new
`ThesisVersion` from a `ThesisWatchEvaluation` — confirmed by direct
search; it is a terminal record today. This is a real gap, but a cheap
one to close **conceptually**: `ThesisWatchEvaluation.result` is already
a real, queryable materiality judgment a human can act on by manually
authoring a new `ThesisVersion` through the existing, real Thesis
package. Nothing currently documents this as the intended V1 behavior,
though — it currently reads as an unfinished wire, not a decision.

### K. ExpectedEvent monitoring

`ExpectedEvent` (`forecasts/calendar.py`) has real, non-test consumers
(`research/survival.py`, `forecasts/confirmability.py`,
`forecasts/catalyst_alignment.py`, `thesis_watch/evaluation.py`'s
`evaluate_expected_event`). No live/automatic resolution driver exists —
consistent with this codebase's universal "decide-once from known
inputs, no hidden polling" convention throughout. A human or scheduled
batch step invoking the evaluator on demand is a coherent, low-cost V1
answer.

### L. Outcomes / counterfactuals / postmortem

`DecisionCounterfactual` (`counterfactuals/ledger.py`) captures one
alternative path per decision at decision time, and its own docstring
states outcome-tracking is a deliberately separate, still-unresolved
concern (execution/trading-cost assumptions undecided). `Forecast.
actual_outcome` (`forecasts/ledger.py:95`) is a schema field that is
never populated by anything. **No general `Outcome` type exists anywhere
in the repository** — confirmed both by direct search and by
`docs/ENGINE_SPEC.md` itself, which states the Outcome & Learning domain
is unbuilt except one narrow, non-operational exception.

### M. Learning loop

`research_timing/rejected_idea_audit.py` (`SIMPLE_RANDOM_HASH_V1`) is
that one exception — a real, deterministic sampling mechanism for
auditing rejected ideas — but its own docstring admits the real
population-builder doesn't exist yet, so it only runs against hand-built
test populations today. Nothing in the repository consumes any outcome
record to inform a later decision, methodology version, or feature
choice.

---

## Part 3 — Manual bridge table

| From | To | Current mechanism | Status | Human step intentional? | V1 blocker? |
|---|---|---|---|---|---|
| Real ingested `SourceDocument` | Real `MetricObservation` | None — hand-typed only | Missing | No — no doc frames this as deliberate | No (see Part 4 — Open-World Discovery or manual nomination substitutes) |
| `ChangeCandidate` / `OpenWorldDiscoveryLead` | 7 Phase-5 research roles' `*Inputs` | None — hand-constructed only | Missing | No — no orchestrator exists or is documented as deferred-to-human | **Yes** |
| `CausalAnalysis` + `ScenarioSet` (human-authored) | `ThesisVersion` | Real schema/contract exists; never exercised | Present but unexercised | Yes (thesis-authorship is explicit human judgment) | No |
| `ThesisVersion` | `HumanDecision` | Real schema/contract exists; never exercised | Present but unexercised | Yes (decision itself is explicit human judgment) | No |
| `HumanDecision` | `PortfolioSnapshot`/`Position` | None — no shared reference field | Missing | No | **Yes** |
| `ThesisWatchEvaluation` | new `ThesisVersion` (reevaluation) | None — terminal record | Missing | Not currently documented, but plausibly acceptable if declared | No, if explicitly blessed as the V1 human step |
| `ExpectedEvent` | live resolution trigger | Manual/on-demand only | Missing automation | Yes, consistent with codebase convention | No |
| `HumanDecision` | `Outcome`/postmortem | None — no `Outcome` type exists | Missing entirely | No | **Yes** |
| `Outcome` | future methodology/feature decisions | None | Missing entirely | No | No (only the *existence* of Outcome capture is required for V1; feeding it back into methodology decisions is a human reading the record, which requires no additional code) |

---

## Part 4 — Minimum operational path

| Capability | Classification |
|---|---|
| Discovery → research-role input construction | **MUST_BUILD_BEFORE_V1** |
| Decision ↔ Portfolio linkage | **MUST_BUILD_BEFORE_V1** |
| Minimal Outcome/postmortem capability | **MUST_BUILD_BEFORE_V1** |
| Real metric-observation extraction for closed-world Change Discovery | POST_V1_ENHANCEMENT (Open-World Discovery or manual nomination already originates opportunities) |
| ThesisVersion/HumanDecision real-world first use | CAN_BE_EXPLICIT_HUMAN_STEP (schema and contract already real) |
| Thesis Watch → new ThesisVersion automation | CAN_BE_EXPLICIT_HUMAN_STEP (document the human step; don't automate it) |
| ExpectedEvent live/automatic resolution | CAN_BE_EXPLICIT_HUMAN_STEP |
| Scenario content authorship | CAN_BE_EXPLICIT_HUMAN_STEP (already documented Phase 8 decision) |
| Portfolio Risk DERIVED half (risk clustering, loss estimates) | POST_V1_ENHANCEMENT |
| Open-World Discovery multi-pass extraction | POST_V1_ENHANCEMENT (this session's own recommendation) |
| Open-World lead promotion methodology | POST_V1_ENHANCEMENT |
| Counterfactual outcome methodology (execution/cost assumptions) | POST_V1_ENHANCEMENT |
| Attention/Research Queue, Opportunity Cost, Cross-Company Causal Graph, Regime/Crash Warning, `methodology_trials`, `AnalysisTask`, `CognitionAssignment`, Comparative Cognition | **NOT_CURRENTLY_JUSTIFIED** — none referenced by anything beyond deferred-future docstrings; a single-thesis human-mediated loop does not need any of them |

Exactly **three** items are genuinely `MUST_BUILD_BEFORE_V1` — everything
else in the entire reviewed system is either already usable, an
acceptable explicit human step, or a legitimate later enhancement.

---

## Part 5 — Reassessment of known unbuilt/partial capabilities

| Capability | Exists? | Does Operational V1 need it? |
|---|---|---|
| Attention / Research Queue | Not built | No — human manually queues research |
| Opportunity Cost | Not built | No — human judgment substitutes |
| Portfolio Risk DERIVED half | Not built (FACT half only) | No — enhancement |
| Cross-Company Causal Graph | Not built | No — not needed for a single-thesis loop |
| Thesis Watch downstream reevaluation | Not built (terminal record) | No, if declared an explicit human step |
| ExpectedEvent caller integration | Partially wired, no live driver | No — manual/on-demand is acceptable |
| Outcome & Learning | Essentially unbuilt | **Yes — the loop cannot close even once without it** |
| Counterfactual outcome methodology | Not built (ledger records alternatives only) | No — V1 can record alternatives without numerically evaluating them |
| Regime / Crash Warning | Not built, no references anywhere | No |
| `methodology_trials` | Docstring-only, no implementation | No |
| `AnalysisTask` | Docstring-only, no implementation | No |
| `CognitionAssignment` | Docstring-only, no implementation | No |
| Comparative Cognition | No references anywhere | No |
| Open-World multi-pass extraction | Designed this session, deferred | No — recorded as a legitimate future optimization, not required for V1 |
| Open-World lead promotion methodology | Deliberately deferred | No — V1 runs on capture-only leads |

---

## Part 6 — Critical path

The three `MUST_BUILD_BEFORE_V1` items are **structurally independent**
— none depends on another's implementation, only on already-real,
already-shipped schemas:

```text
Gap 1: Discovery → Research input bridge   ─┐
Gap 2: Decision ↔ Portfolio linkage         ─┼─→ END-TO-END V1 RUN
Gap 3: Minimal Outcome/postmortem capability─┘
```

Gap 1 unlocks turning any real discovered candidate/lead into real
research content (needed for the middle of the loop to run on real data
rather than fixtures). Gap 2 unlocks answering the portfolio-decision
question. Gap 3 unlocks closing the loop at all. All three can be
designed and built in parallel, or in any order, without blocking each
other.

---

## Part 7 — The first live V1 run

1. A real `SourceDocument`/`SourceChunk` is PIT-ingested (already real,
   proven this session).
2. A real opportunity is identified — either an `OpenWorldDiscoveryLead`
   from `extract_state_inception_leads`, or a human manually nominates
   one (both legitimate; closed-world Change Discovery's own metric gap
   does not block this).
3. Via the new Gap 1 bridge, the discovered candidate/lead's evidence is
   used to construct real `EvidenceExtractorInputs`, producing a real
   persisted evidentiary base, then a real `CausalAnalysis`.
4. `ExpectationsAnalyst` (and survival/adversarial/validation roles as
   relevant) run against the real `CausalAnalysis`, producing a real
   `ResearchSynthesis`.
5. A human authors a real `ScenarioSet` (Bull/Base/Bear) referencing the
   real `causal_analysis_id` — an explicit, already-documented human
   step — producing a real `PayoffAssessment`.
6. A human authors a real `ThesisVersion` referencing the real
   `scenario_set_id` and asymmetry assessment, with non-empty
   invalidation conditions — the first real exercise of this
   already-complete schema.
7. A human records a real `HumanDecision` (one of the 8 defined actions)
   with a required `decision_reason`, linked to the `ThesisVersion` —
   and, via the new Gap 2 link, connected to the real current
   `PortfolioSnapshot`/`Position` state.
8. Execution happens **outside** the engine — unchanged; the engine
   never places trades.
9. Later, a `PROMOTED ChangeCandidate` or new evidence triggers a real
   `ThesisWatchEvaluation`; a human reads its materiality judgment and,
   if warranted, manually authors a new `ThesisVersion` through the
   existing Thesis package (the declared V1 human step for Gap J).
10. After real time has passed, via the new Gap 3 capability, a human
    records a minimal `Outcome`/postmortem entry: what was decided, the
    frozen information available then (already reachable via the
    `HumanDecision → ThesisVersion → ScenarioSet → CausalAnalysis`
    chain), what actually happened, and whether the decision *process*
    was judged sound independent of the outcome.

**Expected artifacts after one full run:** `SourceDocument`/`SourceChunk`,
an `OpenWorldDiscoveryLead` or a recorded manual nomination,
`CausalAnalysis`, `ResearchSynthesis` (plus intermediate role outputs),
`ScenarioSet` + `PayoffAssessment`, `ThesisVersion`, `HumanDecision`
(linked to portfolio state), optionally a `DecisionCounterfactual`, one
or more `ThesisWatchEvaluation`s over time, and a new `Outcome`/
postmortem record. Human judgment remains explicit and recorded at
opportunity nomination (optionally), scenario authorship, thesis
authorship, the decision itself, re-thesis triggering, and outcome
classification — exactly where methodology already says it should.

---

## Part 8 — Definition of done

- A real, non-fixture investment opportunity can traverse every stage in
  Part 7 without an undocumented manual bridge (documented human steps
  are fine).
- Every stage emits a frozen, auditable artifact or an explicit,
  recorded human decision.
- Point-in-time reconstruction holds throughout, including across the
  three newly-built gaps.
- `HumanDecision` is linked to both `ThesisVersion` and portfolio state.
- New evidence can trigger `ThesisWatchEvaluation`, and a human can act
  on it via the existing Thesis-authoring path.
- A later `Outcome`/postmortem record exists and links back to the
  originating `HumanDecision`/`ThesisVersion`.
- The full test suite remains green throughout (currently 1562/1562).

---

## Part 9 — Architecture freeze test

**`NO_ARCHITECTURE_CHANGE_REQUIRED`.**

All three `MUST_BUILD_BEFORE_V1` gaps are small wiring/adapter functions
or a minimal new schema+repository (matching the exact shape already
used repeatedly across this codebase — e.g. `open_world_discovery`'s own
"Slice 1: schema+repository only" pattern) — none require a new
invariant, a new domain, or a change to any of `methodology_v2.4`'s six
domains. No capability found in this review literally cannot fit the
existing domain/invariant boundaries. Every gap identified is a missing
bridge or a missing small record type, never a structural contradiction.

---

## Part 10 — Priority ranking

Ranked by end-to-end blocking power × real decision usefulness ÷
implementation complexity (not conceptual sophistication or roadmap age):

1. **Gap 3 — minimal Outcome/postmortem capability.** Highest priority:
   blocks the loop from ever closing even once; directly serves the
   engine's own stated mission ("discover when it is wrong"); lowest
   implementation complexity of the three (a small immutable record
   referencing already-real `HumanDecision`/`ThesisVersion` ids, in the
   same "schema+repository first" shape already used throughout this
   codebase) — and can be built entirely independently, right now.
2. **Gap 1 — Discovery → Research input bridge.** Highest overall unlock
   value (turns the entire analytical middle of the engine from
   fixture-only to usable on real data); moderate complexity (one
   narrow adapter/orchestrator per role, following the exact typed-input/
   semantic_fn pattern already proven three times this session for
   Open-World Discovery).
3. **Gap 2 — Decision ↔ Portfolio linkage.** Real, moderate blocking
   power specifically for the portfolio-decision question; lowest
   complexity of the three (typed references/a query function — no
   optimizer, no risk model).

---

## Next task

Design (not implement) the minimal Outcome/postmortem slice (Gap 3):
its schema, required linkage to `HumanDecision`/`ThesisVersion`, and PIT
semantics — following this project's own established workflow (read
spec → state understanding → identify assumptions → plan → define
acceptance tests → implement smallest coherent component). This is the
cheapest, most independent, and highest-mission-alignment of the three
`MUST_BUILD_BEFORE_V1` gaps, and closing it first lets the other two
proceed in parallel without any sequencing risk.

**Not started here.** Per instruction, this review stops at identifying
the next task — no design or implementation begins in this document.
