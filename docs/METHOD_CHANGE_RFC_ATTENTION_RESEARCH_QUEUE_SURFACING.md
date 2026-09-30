# Method Change RFC: Attention / Research Queue Surfacing Policy

**Status:** Approved by owner, 2026-09-29. **Depends on:** `docs/METHOD_CHANGE_RFC_EXPECTED_EVENT_RESOLUTION_LEDGER.md` for the fact `AMBIGUOUS_EVIDENCE` relies on. Does not reopen `docs/ENGINE_SPEC.md` §46/§46.1 or either Thesis Watch evaluation design document.

## Scope

The presentation/prioritization layer surfacing `ThesisWatchEvaluation` records to a human.

## Approved methodology

1. **Severity presentation.** Four unranked semantic sections — `UNRESOLVED_TRIGGER`, `UNKNOWN_RELEVANCE`, `AMBIGUOUS_EVIDENCE`, `SUPERSEDED`. No cross-category importance claim.
2. **Ordering within a section: recency only.** `linked_decision_ids` is display metadata, never a sort input. The deterministic tiebreak for exact-timestamp ties uses a stable, non-semantic identifier (`signal_id`) — necessary because two items can share an identical `most_recent_change_at`, and this codebase's own convention never relies on insertion order for determinism.
3. **`NO_TRIGGER`** is suppressed from every surface; the underlying record is permanently retained for audit/replay.
4. **State name: exactly `SUPERSEDED`** — communicates only the structural fact (a newer thesis version exists), never that the issue was reviewed or resolved.
5. **"Next step" text:** a closed, deterministic, non-LLM vocabulary; research-process actions only; never buy/sell/sizing/portfolio-action language; each string follows directly and only from the structural state. Approved literal vocabulary:
   - `UNRESOLVED_TRIGGER`: `"Review this signal against the current thesis version."`
   - `UNKNOWN_RELEVANCE`: `"Determine whether this signal is relevant to the thesis."`
   - `AMBIGUOUS_EVIDENCE`: `"Review the competing resolutions of this expected event before treating it as settled."`
   - `SUPERSEDED`: no generated next-step text.
6. **Grouping:** `(signal_type, signal_id, semantic_category)` — one item per distinct combination, not per `(signal_type, signal_id)` alone. Two simultaneous current `ThesisVersion` heads (a documented, legitimate state) can produce genuinely different categories for the same signal; when they do, that signal legitimately appears in more than one section at once. This is never arbitrated by a category-precedence rule — there is no ranking among `UNRESOLVED_TRIGGER`/`UNKNOWN_RELEVANCE`/`AMBIGUOUS_EVIDENCE`/`SUPERSEDED` to break a tie with. Multiple evaluations that land in the *same* category for the same signal are still deduplicated into one item, using only non-semantic, deterministic tie-breaking (recency, then a stable id) to pick a representative for the rendered reason text.
7. **Linked explanatory/contradictory context** may be surfaced; it must never affect category or ordering absent a future methodology change.
8. **`holdings_only`:** opt-in presentation filtering only; unscoped view remains the default; never alters severity or ordering.
9. **`AMBIGUOUS_EVIDENCE`** relies on `EffectiveResolutionStatus.AMBIGUOUS` (`docs/METHOD_CHANGE_RFC_EXPECTED_EVENT_RESOLUTION_LEDGER.md`) for `EXPECTED_EVENT`-sourced signals. The Attention layer consumes this derived structural fact; it does not independently re-derive resolution ambiguity.
10. **Daily orchestrator:** remains `SHADOW_ONLY` pending: this methodology implemented as approved; the correctness-fix queue applied; tests passing; representative historical/real cases evaluated; a separate, explicit promotion approval.
11. **Discovery-universe scope (clarification, not new methodology).** An explicit, caller-supplied `company_ids` is an exact override/subset for scoped execution (e.g. a one-company historical replay) — it replaces the default universe entirely, it is never additive to it. This is distinct from the separate, already-approved architectural rule that portfolio holdings may expand the *default* universe only through an explicit opt-in.

## Non-goals

`AnalysisTask`, `CognitionAssignment`, a learned/scoring ranking model, portfolio decision logic, Opportunity Cost, automatic trading, automatic `ThesisVersion` creation, an LLM-generated priority score.

## Approval record

Approved by owner, 2026-09-29.
