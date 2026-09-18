# METHOD CHANGE RFC — V2.2 Adversarial Design Review

**Status:** APPROVED BY USER
**Active methodology version:** `methodology_v2.2`
**Previous methodology:** `methodology_v2.1`
**Approval date:** 2026-09-17
**Scope:** Evaluation integrity, historical outcome truth, evidence dependence, temporal execution context, and phase-local design controls.

**What approval means, and does not mean.** Approval makes the V2.2 design controls below authoritative methodology, effective immediately, superseding `methodology_v2.1` as the active version. It does **not** mean: every control is already implemented (implementation status is tracked separately per phase — see `docs/PHASE_4_CHECKPOINT.md` for Phases 1-4 and the adoption-gap audit accompanying this approval); every idea in this RFC has been empirically proven; or that unresolved phase-local choices — exact factor models, statistical corrections, cost schedules, valuation models, or crash-warning formulas — have been decided by this approval. Those choices remain open and must go through their own phase-local decision process (§81.16-81.17) when the relevant phase is built, not be silently assumed to be settled because this RFC exists. All approved `methodology_v2.1` validated-asymmetry requirements (Survival/Reality Gate, External Validation Assessment, the five-state classification, §9.1, §35.1-35.3) remain in force, unchanged and unweakened, under `methodology_v2.2`.

## Problem

The V2.1 architecture protects point-in-time research data, provenance, disagreement and validated asymmetry, but several evaluation and learning paths could still produce false confidence: incorrect treatment of corporate actions or delistings, pre-information entry prices, false independence among derivative reports, overprecise reverse expectations, reference-class cherry-picking, repeated hidden-test use, incomplete scenarios, and raw-return or hit-rate optimization.

## Evidence

The adversarial design review identifies these as architectural blind spots that can corrupt historical truth, expected-value reasoning, evidence independence, decision evaluation and future learning even when the core research pipeline is otherwise sound.

## Proposed change

Add the V2.2 design controls in `ENGINE_SPEC.md` §81:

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

## Historical cases affected

None. This repository is a greenfield build (`docs/current_system_audit.md`); no investment decision has ever been made under this system, so no prior decision or historical case is retroactively reinterpreted or reopened by this approval. The relevant retroactive question — whether Phase 1-4 output already satisfies the newly active §81 requirements — is a separate adoption-gap question, tracked outside this RFC (see the Phase 1/3/4 adoption-gap audit accompanying this approval), not a "historical case" in the outcome-evaluation sense this field is asking about.

## Expected benefit

Directly from the Problem/Evidence and Proposed change above, restated as expected benefits rather than invented anew: reduced risk of false confidence from (1) mistreating corporate actions/delistings in historical evaluation, (2) double-counting non-independent derivative evidence as if it were several independent validations, (3) overprecise reverse-expectations output when the price is genuinely consistent with a range of assumptions, (4) reference-class selection that favors a preferred conclusion, (5) hidden-test contamination across repeated methodology trials, (6) incomplete scenario coverage hiding behind probabilities that sum to 100%, and (7) optimizing the system toward raw return or hit-rate rather than decision quality relative to the objective hierarchy. These are expected directional benefits of building the described controls, not measured results — see Validation results below.

## Simple baseline comparison

Every future complex component must be compared with an explicit simpler baseline: direct source-counting versus lineage-aware evidence, scalar reverse valuation versus underidentified surfaces, static split versus rolling out-of-time evaluation, raw return versus cost/factor-aware outcome, and full scenario review versus a compact omitted-risk checklist.

## Validation results

No empirical or out-of-sample validation results exist as of this RFC. This section distinguishes three separate kinds of validation across time, so that none is mistaken for another:

1. **Design approval (this RFC, now).** The design controls listed under "Proposed change" have been reviewed and approved as methodology. This is a design/governance judgment, not an empirical result — it establishes *what must be built and why*, not that it has been built or that it works.
2. **Implementation verification (each relevant phase, as built).** Per `ENGINE_SPEC.md` §81.17, the relevant later phases must add golden, regression, blind and evaluation test cases proving each built control satisfies its own typed contract (e.g., that an `UNDERIDENTIFIED` reverse-expectations output is actually returned when the model is underidentified, not that the underlying methodology choice is correct). This is deterministic software verification, tracked per-phase in that phase's own checkpoint report — none of it exists yet beyond what Phases 1-4 already do (see the accompanying adoption-gap audit for exactly what already exists).
3. **Empirical / out-of-sample validation (later, primarily Phase 11).** Per §81.15, Phase 11 must report calibration, decision quality, after-cost risk-aware outcomes, opportunity cost, timeliness, selection effects and complexity attribution, using a rolling walk-forward protocol and an untouched final lockbox. This is the only stage that can actually confirm or refute whether these controls improve decisions rather than just adding process. It requires accumulated real decisions and outcomes and therefore cannot exist this early.

No specific statistical correction, factor model, valuation model, cost schedule or crash-warning formula is approved by this RFC; each remains an open, phase-local decision per §81.16.

## Hidden-test result

Not yet run. Any hidden set exposed while evaluating this amendment must be recorded and retired according to `ENGINE_SPEC.md` §81.7.

## Decision

**APPROVED BY USER on 2026-09-17.** `methodology_v2.2` is the active methodology version, superseding `methodology_v2.1` (whose validated-asymmetry requirements remain in force under V2.2, per the "What approval means" note above). This decision activates the V2.2 design controls as binding methodology and authorizes their phased implementation per §81.16. It does not itself implement any control, does not constitute the implementation verification or empirical validation described above, and does not resolve any of the phase-local methodology choices (factor models, statistical corrections, cost schedules, valuation models, crash-warning formulas) that §81 explicitly defers to the relevant later phase.
