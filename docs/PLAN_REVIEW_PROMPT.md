Before producing the six required pre-implementation documents, make a targeted revision to `docs/IMPLEMENTATION_PLAN.md`.

Do not redesign the system and do not write source code.

Preserve the existing architecture, but make the following requirements explicit.

## 1. Restore portfolio/regime crash monitoring as a distinct operational function

The Portfolio Causal Model handles shared assumptions and position-level risk, but the architecture must also explicitly represent portfolio/regime severe-drawdown monitoring.

Keep these concepts separate:

* company thesis deterioration
* valuation/expectations deterioration
* shared-driver portfolio risk
* broader regime/crash warning

The crash/regime warning must use multiple independent warning families and include non-price evidence.

A warning triggers review; it does not autonomously sell, hedge, or change portfolio weights.

## 2. Make the action-decision framework explicit

The final investment decision remains human-owned.

However, before a human chooses:

`BUY / ADD / HOLD / TRIM / EXIT / WATCH / AVOID / NO_ACTION`

the engine must produce a consistent structured comparison covering at minimum:

* thesis change
* evidence change
* valuation / implied-expectations change
* catalyst or expectation-calendar change
* downside / falsification evidence
* opportunity cost
* portfolio/shared-driver risk
* relevant uncertainty and missing information

The purpose is to make repeated action decisions comparable over time rather than allowing the reasoning framework to change from case to case.

Do not convert this into autonomous capital allocation.

## 3. Do not assume LLM roles require autonomous agents

Treat named roles such as:

* Evidence Extractor
* Expectations Analyst
* Causal Analyst
* Adversarial Analyst
* Research Synthesizer
* Scenario Builder
* Postmortem Analyst

as logical responsibilities initially.

Default implementation should be the simplest schema-constrained LLM operation capable of performing the role.

Do not introduce autonomous agent loops, independent memories, agent frameworks, multi-agent orchestration, or agent-to-agent debate unless later benchmarking demonstrates measurable incremental value.

Agentization is an architectural choice requiring evidence, not the default interpretation of the word "Analyst."

## 4. Preserve disagreement through synthesis

The Research Synthesizer must not convert unresolved disagreement into artificial consensus.

Its output must preserve, where applicable:

* claim
* supporting evidence
* counterevidence
* source provenance
* confidence
* falsifier
* unresolved disagreement
* missing information

Agreement between LLM calls is not independent evidence.

## 5. Strengthen point-in-time semantics

The forthcoming `data_model.md` must explicitly distinguish where relevant:

* event/effective time
* source publication time
* time information became available to the system
* ingestion/recording time
* revision/restatement time
* supersession time

Historical evaluation must query the information state that was actually knowable at time T.

Pay special attention to consensus revisions, restatements, transcripts, estimates, corrected provider data, and delayed ingestion.

Do not collapse these timestamps merely for implementation convenience.

## 6. Correct documentation accounting

The required pre-implementation set contains six documents:

* `current_system_audit.md`
* `target_architecture.md`
* `migration_plan.md`
* `data_model.md`
* `open_source_policy.md`
* `security.md`

Correct the statement that currently refers to "the other five" remaining.

## Constraints

Do not resolve the existing 16 ambiguities merely because this revision touches nearby architecture.

Do not choose materiality thresholds, scoring formulas, valuation methodologies, LLM vendors/models, reference-class matching methodology, or investment-methodology rules without the appropriate methodology decision process.

Do not add new infrastructure merely to satisfy these clarifications.

After modifying `IMPLEMENTATION_PLAN.md`, show me a concise diff summary of the conceptual changes.

Do not create source code and do not begin Phase 0.5.
