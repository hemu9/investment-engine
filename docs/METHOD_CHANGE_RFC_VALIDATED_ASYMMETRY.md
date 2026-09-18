# METHOD CHANGE RFC — Validated Asymmetry

**Status:** APPROVED BY USER
**Methodology version:** `methodology_v2.1`
**Scope:** External validation, survival/reality gating, and asymmetric-opportunity classification.

## Problem

The prior design represented evidence confidence and payoff asymmetry but did not explicitly separate credible, externally validated convex opportunities from lottery/narrative stocks. This creates a risk that extreme theoretical upside, prestigious names, or generic institutional ownership will be over-weighted without enough underlying real-world evidence.

## Evidence / rationale

The investment process needs to distinguish: (1) whether the company can survive to the catalyst; (2) whether independent sophisticated parties have performed meaningful validation and retain exposure; (3) whether that validation is independent rather than duplicated; and (4) whether the improved probability distribution is still underpriced.

## Approved change

Add:

- Survival / Reality Gate (`PASS/WATCH/FAIL/UNKNOWN`);
- relationship-level External Validation evidence and assessment;
- validator de-duplication via independence groups;
- five-state classification: `VALIDATED_ASYMMETRY`, `EMERGING_VALIDATION`, `UNVALIDATED_OPTIONALITY`, `LOTTERY_NARRATIVE`, `BROKEN_OR_UNDERMINED`;
- explicit rule that prestige cannot substitute for underlying evidence;
- explicit rule that validation without mispricing is insufficient;
- golden cases and later outcome evaluation for the new layer.

## Alternative explanations / risks

- prestigious investors may select better companies rather than causally improve outcomes;
- institutions can be wrong together;
- customer/partner validation may already be fully priced;
- several apparent validators may trace to one economic relationship;
- adding qualitative features can increase overfitting and narrative bias.

## Validation requirement

The layer must be evaluated out of sample against simpler baselines. Components that fail to improve precision, calibration, drawdown avoidance, or opportunity capture should be simplified or removed.

## Decision

Approved by the user on 2026-09-17 for inclusion in the source-of-truth design before the relevant Claude Code implementation phases begin.
