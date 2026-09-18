# METHOD CHANGE RFC — V2.2 Adversarial Design Review

**Status:** DRAFT — HUMAN APPROVAL REQUIRED
**Proposed methodology version:** `methodology_v2.2`
**Current active methodology:** `methodology_v2.1`
**Scope:** Evaluation integrity, historical outcome truth, evidence dependence, temporal execution context, and phase-local design controls.

## Problem

The V2.1 architecture protects point-in-time research data, provenance, disagreement and validated asymmetry, but several evaluation and learning paths could still produce false confidence: incorrect treatment of corporate actions or delistings, pre-information entry prices, false independence among derivative reports, overprecise reverse expectations, reference-class cherry-picking, repeated hidden-test use, incomplete scenarios, and raw-return or hit-rate optimization.

## Evidence

The adversarial design review identifies these as architectural blind spots that can corrupt historical truth, expected-value reasoning, evidence independence, decision evaluation and future learning even when the core research pipeline is otherwise sound.

## Proposed change

Add the V2.2 design controls in proposed `ENGINE_SPEC.md` §81:

- an explicit objective hierarchy;
- point-in-time market-truth and security-outcome records that preserve corporate actions and disappeared securities;
- separate decision, analysis, executable and evaluation-entry timestamps;
- uncertainty envelopes for public availability;
- evidence lineage and dependence groups beyond validator records;
- explicit `UNDERIDENTIFIED` reverse-expectations outputs;
- methodology-trial, partition-exposure and lockbox-retirement records;
- pre-registered reference-class alternatives and sensitivity;
- scenario-completeness/omitted-risk checks;
- separation of reality validation from relationship economics and investment attractiveness;
- attainable-return, factor, opportunity-set, research-latency and thesis-horizon context;
- joint-stress, human-sizing and explicit long-only/short-scope boundaries;
- rolling out-of-time evaluation and regime-warning decision-value tests.

The existing pipeline, V2.1 validated-asymmetry requirements, human decision ownership and no-autonomous-trading rule remain unchanged.

## Alternative explanations / risks

- More evaluation fields can create false precision or documentation burden without improving decisions.
- Outcome adjustments, factor attribution and cost assumptions can themselves encode methodology choices.
- Evidence lineage may be incomplete when source relationships cannot be established.
- Lockbox governance can still be weakened by repeated experiments or informal access.
- Completeness checks can become a narrative checklist rather than a useful control.

## Simple baseline comparison

Every future complex component must be compared with an explicit simpler baseline: direct source-counting versus lineage-aware evidence, scalar reverse valuation versus underidentified surfaces, static split versus rolling out-of-time evaluation, raw return versus cost/factor-aware outcome, and full scenario review versus a compact omitted-risk checklist.

## Validation plan

The relevant phase must add golden, regression, blind and evaluation cases for the scenarios listed in `ENGINE_SPEC.md` §81.17. Phase 11 must report calibration, decision quality, after-cost risk-aware outcomes, opportunity cost, timeliness, selection effects and complexity attribution. No specific statistical correction, factor model, valuation model, cost schedule or crash-warning formula is approved by this draft.

## Hidden-test result

Not yet run. Any hidden set exposed while evaluating this amendment must be recorded and retired according to proposed `ENGINE_SPEC.md` §81.7.

## Decision

Pending explicit human approval. Until approved, `methodology_v2.1` remains active; the proposed V2.2 controls may guide documentation and non-methodological infrastructure design but may not silently change investment conclusions.
