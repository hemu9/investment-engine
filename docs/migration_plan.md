# Migration Plan

> **Status note (2026-12-03).** This document dates from Phase 0 and is maintained for its design content. Its "Phase" line records when it was written, not the current state of the project. For current status, see [`IMPLEMENTATION_PLAN.md` §10](IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24).

**Phase:** 0 design document, maintained through the V2.2 review (§73, §79). **Source of truth:** `docs/ENGINE_SPEC.md`. Consistent with `docs/current_system_audit.md`, `docs/IMPLEMENTATION_PLAN.md`, and `docs/target_architecture.md`.

## There is no migration

`docs/current_system_audit.md` establishes that this repository contains no prior implementation: no application code, no database, no services, no data, no dependencies. There is nothing to migrate, no legacy system to decommission, and no cutover to sequence. A conventional "migration plan" that invented phased data migrations, dual-write periods, or legacy-system sunset dates would be fabricating requirements that do not exist, which this document does not do.

What this document instead provides, to satisfy the spirit of §79's request (a plan for getting from current state to target state), is the **build sequencing plan** from the original empty repository through the current incremental implementation and the remaining target architecture in `docs/target_architecture.md`. It is a sequencing plan, not a claim that the current checkout is still empty.

## Build sequence (from `ENGINE_SPEC.md` §73, restated for this repo's actual starting point)

| Step | Scope | Status |
|---|---|---|
| Phase 0 | Existing-system audit | **Done** — `docs/current_system_audit.md` (finding: greenfield) |
| Phase 0 (docs) | `current_system_audit.md`, `target_architecture.md`, `migration_plan.md`, `data_model.md`, `open_source_policy.md`, `security.md` | **Done; maintained as design documents** |
| Phase 0.5 | External component framework (`ExternalComponentAdapter`, `AcceptanceSuite`, `ShadowComparator`, `ComponentEvaluationReport`) — mechanism only, no library integrated | **Done** in the current repository |
| Phase 1 | Point-in-time data foundation: entity IDs, universe snapshots, raw source store, provenance, bitemporal fields, metric observations, data-health framework, leakage tests | **Done** in the current repository |
| Phase 2–15 | Per §73 and §81.16: Change Discovery → Repricing → Reverse Expectations → Structured Research → Reference Classes → EV-of-Information → Underwriting/Forecasts → Decision Journal/Counterfactuals → Portfolio Risk → Outcome Evaluation → Mispricing Engine → Cross-Company Graph → Judgment Dataset → Learned Models | **Later phases; Phase 2/3/4 are complete in the current repository (see `docs/PHASE_4_CHECKPOINT.md`)** |

No step in this table is a "migration" in the conventional sense (moving existing data/traffic from an old system to a new one). Each step is new construction.

## What would make this a real migration in the future

For completeness, and so this document doesn't need silent revision later: if a future backend swap occurs (e.g., DuckDB + Parquet → Postgres, per the replaceability requirement in §66 and §11's external-interface discipline), that *would* be a genuine migration — moving existing data from one store to another without changing investment methodology. When that need arises, it should go through the same OSS/component admission and shadow-mode discipline described in `docs/open_source_policy.md` (§10-14), with its own migration plan at that time (data backfill/verification, parallel-run comparison, cutover criteria). That plan does not exist yet because the triggering event (an actual backend replacement) has not happened, and per `CLAUDE.md`, this document does not invent it preemptively.

## Rollback / reversibility note

Per `CLAUDE.md`'s engineering principles ("make small reversible changes") and §79's instruction to keep the initial implementation "small, typed, testable and reversible": because Phase 0.5 and Phase 1 are new construction with no dependents yet, "rollback" at this stage simply means reverting the relevant commits — there is no production data or running system whose rollback would need special handling. This will change once Phase 1 begins accumulating real point-in-time data; at that point, reversibility of later phases depends on the immutability guarantees `data_model.md` defines (append-only observations, frozen thesis versions, no destructive overwrites), not on a separate migration-rollback mechanism.

## Unresolved items

None specific to this document. See `docs/IMPLEMENTATION_PLAN.md` §9 and §81 for the centrally tracked open methodology and architecture questions; none are resolved here.


## V2.1 validated-asymmetry sequencing note

The methodology amendment does not change Phase 1 scope. Its data requirements ride on the existing point-in-time/provenance foundation. The actual survival/validation analysis is introduced in Phase 5 and the combined validated-asymmetry underwriting state in Phase 8, with incremental-value evaluation in Phase 11. This preserves the current build order and avoids prematurely turning Phase 1 into a stock-scoring implementation.


## V2.2 sequencing note (approved 2026-09-17)

The adversarial design review extends the existing interfaces rather than creating a parallel pipeline. §81 stages availability uncertainty, evidence lineage and corporate-action-ready outcome interfaces around the existing foundation; event timing and underidentified expectations at Phases 3–4; validation economics and reference-class controls at Phases 5–6; research latency and selection-bias controls at Phase 7; scenario completeness and thesis horizons at Phase 8; executable-time and attainable-return context at Phase 9; joint stress at Phase 10; and market-truth, factor attribution, rolling walk-forward evaluation and lockbox governance at Phase 11. Approval (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`) fixes this sequencing as binding methodology; it does not itself build any of it — see the Phase 1/3/4 adoption-gap audit for what already exists. The detailed choices remain phase-local and methodology-controlled.
