# Open-Source & External Component Policy

> **Status note (2026-12-03).** This document dates from Phase 0 and is maintained for its design content. Its "Phase" line records when it was written, not the current state of the project. For current status, see [`IMPLEMENTATION_PLAN.md` §10](IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24).

**Phase:** 0 governance document, maintained through the V2.2 review. The Phase 0.5 mechanism now exists in the current repository; this policy still does not approve any external component. **Source of truth:** `docs/ENGINE_SPEC.md` §10-14 and §81. Consistent with `docs/target_architecture.md` §6/§9 and `docs/IMPLEMENTATION_PLAN.md`.

This document defines the policy and mechanism for admitting external code into the system. **It does not adopt, approve, or pre-select any specific library.** No library named anywhere in this document (or in `ENGINE_SPEC.md` §10, which lists examples like EdgarTools, OpenBB, FinRobot, Qlib, TradingAgents, FinMem, LEAN) is thereby approved for use. Provider/library selection remains open (`docs/IMPLEMENTATION_PLAN.md` ambiguity #1).

---

## 1. Core rule: external code may accelerate, never define, investment methodology

Per §10: all external libraries are **untrusted dependencies**. External code may provide:

- retrieval
- parsing
- normalized APIs
- deterministic mathematics
- workflow plumbing
- backtesting utilities

External code may **not** silently define:

- what constitutes material change
- expectations gaps
- ranking methodology
- portfolio decisions
- investment attractiveness
- thesis validity

This is enforced structurally, not by convention: per §11, every external system sits behind **our interface**, in this order:

```
OUR METHODOLOGY
      ↓
OUR CONTRACT
      ↓
OUR ACCEPTANCE TESTS
      ↓
PROVIDER ADAPTER
      ↓
OSS LIBRARY / PAID DATA / INTERNAL IMPLEMENTATION
```

Never the reverse (`OSS library → investment methodology`, §11). Concretely: no external library's own output types, scoring, or classification logic are used directly as an investment signal. A provider adapter translates the library's raw output into *our* typed contract (e.g., a raw fact, a parsed document, a price series) — never into a materiality verdict, a ranking, or a decision.

## 2. Admission procedure (§12)

Before any external component enters a material workflow, it must be evaluated on:

```
correctness, test coverage, maintenance, point-in-time behavior, error handling,
licensing, API stability, dependency risk, historical leakage, data provenance,
silent fallback behavior, performance
```

and classified as one of:

| Classification | Meaning |
|---|---|
| `USE` | Adopt as-is behind our adapter |
| `WRAP` | Adopt with a compatibility/correction layer |
| `EXTRACT_SELECTED_COMPONENT` | Take only a specific internal piece (e.g., a parser), not the whole library |
| `REIMPLEMENT` | Do not use; build our own to our contract |
| `REJECT` | Do not use at all |

Special attention to **point-in-time behavior** and **historical leakage**: a library that silently uses "latest known" data, doesn't distinguish public availability from its own ingestion time, or overwrites corrected values in place fails this admission criterion regardless of its other quality, because it would violate `docs/data_model.md`'s bitemporal requirements (the `publicly_available_at` vs. `ingested_at`/`recorded_at` distinction, §2 of that document) the moment it entered a material workflow.

### 2.1 Acceptance criteria must be defined and frozen before results are viewed

Acceptance thresholds may legitimately differ from component to component (a price-data provider and a filings parser are evaluated on different things), but for any given component, the criteria that will decide `USE`/`WRAP`/`EXTRACT_SELECTED_COMPONENT`/`REIMPLEMENT`/`REJECT` must be fixed **before** its shadow-evaluation results are inspected. The required sequence is:

```
1. define intended use            (what this component is for, and what it is explicitly
                                    NOT to be used for — see §4's "DO NOT USE FOR" field)
2. define contract                (the typed interface it must satisfy, per §1's adapter boundary)
3. define and FREEZE acceptance criteria   (thresholds/pass conditions, timestamped, before
                                    step 4 runs)
4. run candidate                  (shadow mode, §3 below)
5. inspect results
6. human promotion/rejection decision
```

This ordering exists to prevent the ordinary human tendency to unconsciously rationalize a threshold once the results are already visible ("it's close enough, let's call 8% disagreement acceptable" — decided *after* seeing 8%). Concretely: the frozen criteria (and their freeze timestamp) are recorded as part of the component's evaluation record before step 4 executes.

**If criteria need to change after results are visible, that is not a retroactive edit.** A new, dated criteria version is recorded, referencing why it changed, and the candidate is **rerun** against the new criteria — the original evaluation, run under the original frozen criteria, is preserved rather than overwritten or reinterpreted. This mirrors the append-only/no-overwrite discipline `docs/data_model.md` §3 already requires for FACT rows, applied here to evaluation criteria and results.

## 3. Shadow mode before promotion (§13)

Material external replacements must run in parallel with the current implementation before promotion:

```
CURRENT IMPLEMENTATION ─────┐
                            ├→ COMPARISON
CANDIDATE IMPLEMENTATION ───┘
```

Tracked metrics:

```
disagreement_rate, missingness, error_rate, historical_leakage,
latency, provider_disagreement, false_change_rate
```

Promotion happens only after passing acceptance criteria **defined and frozen before this shadow run started** (§2.1) — the specific numeric thresholds are component-specific and not pre-decided here (see §7 below), but the requirement that they precede the results, not follow them, is fixed policy. Promotion is a **human sign-off**, not an automatic outcome of the metrics clearing a bar, per `docs/IMPLEMENTATION_PLAN.md` §5 ("OSS component promotion... reduced to a short report for human sign-off").

## 4. Acceptance report format (§14)

To keep human review burden low, evaluations are reduced to a short, structured report:

```
COMPONENT           <name>
PURPOSE             <what it's used for>
CRITERIA_FROZEN_AT  <timestamp — set before the run in step 4 of §2.1, never after>
CRITERIA_VERSION     <n — increments only if criteria changed and the candidate was rerun>
TESTS               <n>
PASS                <n>
FAILURES            <n>
FAILURE TYPES       <list>
RISK                LOW | MEDIUM | HIGH
PROPOSED USE        <scope>
DO NOT USE FOR      <explicit exclusions>
DECISION            USE | WRAP | EXTRACT_SELECTED_COMPONENT | REIMPLEMENT | REJECT
```

This is the `ComponentEvaluationReport` referenced in `docs/target_architecture.md`. The "DO NOT USE FOR" field is mandatory whenever the decision is `USE` or `WRAP` — it is how the "may not silently define methodology" rule (§1 above) stays enforced even for an accepted component (§14's own worked example: EdgarTools accepted for "document retrieval + base parsing" but explicitly excluded from "temporal truth / restatement precedence").

## 5. Phase 0.5 scope: mechanism only

Per §79's explicit instruction, Phase 0.5 builds:

- `ExternalComponentAdapter` — the interface boundary described in §1 above.
- `AcceptanceSuite` — the test contract implementing §2's admission criteria.
- `ShadowComparator` — the parallel-run comparison harness implementing §3.
- `ComponentEvaluationReport` — the structured output format in §4.

**No specific library is integrated at Phase 0.5.** This document defines the mechanism so that when a real candidate (e.g., a filings parser, a price-data provider) is proposed in a later phase, it has a pre-existing, consistent process to go through — rather than an ad hoc integration decided case-by-case.

## 6. Model lifecycle uses the same discipline (§59)

LLM model version changes (not just OSS libraries) are treated as system changes subject to the same shadow-then-review-then-promote discipline:

```
run golden cases → run blind validation → compare extraction → compare causal
judgments → compare forecasts → compare costs → compare disagreement
→ SHADOW → REVIEW → PROMOTE / REJECT
```

Model versions are pinned wherever possible (§59). This policy document treats "which external component" and "which model version" as the same governance question with the same answer: nothing material is silently swapped in.

## 6.1 V2.2 admission implications (approved; not yet enforced by any built admission tooling)

The following controls come from the approved V2.2 addendum (`ENGINE_SPEC.md` §81; `methodology_v2.2`, approved 2026-09-17 — see `docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`). They are now active methodology requirements governing admission review, superseding the "if and when approved" framing this section previously carried. Approval does not mean an admission-review mechanism enforcing these checks has been built — Phase 0.5's `AcceptanceSuite`/`ComponentEvaluationReport` mechanism (§5 above) predates V2.2 and has not yet been extended to check the items below; that extension is unimplemented work, not a methodology question. An external data, valuation, backtesting or evaluation component must be assessed against the repository's temporal and evaluation contracts before it enters a material workflow. Where relevant, the candidate must preserve:

- stable security identity and corporate-action/delisting outcomes;
- public-availability uncertainty separately from system ingestion/recording time;
- source and evidence lineage, including derivative reporting and dependence groups;
- decision/execution timing and the entry-price convention used for evaluation;
- explicit missing, underidentified, error and unavailable states.

An external component may supply data, parsing, calculations or comparison results, but cannot choose the objective hierarchy, define investment truth, select a favorable reference class, collapse an expectation surface to one scalar, or turn a human decision into an automated action. These are contract and methodology boundaries, not features to be delegated to a popular library.

## 7. What this document does not decide

- No specific data provider, parsing library, or backtesting utility is named, evaluated, or approved (ambiguity #1 in `docs/IMPLEMENTATION_PLAN.md`).
- No numeric acceptance thresholds (e.g., what disagreement rate is too high, what error rate fails admission) are set here — these would themselves be methodology-adjacent decisions and are deferred to when a real candidate is evaluated, at which point they should be documented in that component's own acceptance report (§4), frozen before that candidate's shadow run per §2.1, not standardized prematurely and not set retroactively.
- No LLM vendor/model is named (ambiguity #10) — the model-lifecycle discipline in §6 applies regardless of which vendor is eventually chosen.

These are intentionally left open rather than filled in with conventional defaults, per `CLAUDE.md`'s instruction not to silently invent domain rules.
