# Phase 9 Checkpoint — Thesis Object, Slice 2 (Versioning Chain)

**Status: implemented.** Covers Slice 2 only (versioning-chain behavior), per `docs/PHASE_9_THESIS_OBJECT_DESIGN.md` §14 and the Slice 1 checkpoint's own "carried into Slice 2" note. Branch `phase9/thesis-object`, starting commit `88d6ebf` (Slice 1). Full suite: **1159/1159 passing** (1144 pre-existing + 15 new, all in `tests/thesis/test_thesis_version.py`). `docs/ENGINE_SPEC.md` was not touched; no Slice 1 schema/repository field was redesigned; no upstream Phase 1-8 schema was modified.

## 1. Chain rules implemented

`InMemoryThesisVersionRepository.add()`, when `thesis.previous_thesis_version_id is not None`:

1. **Existence.** The referenced `previous_thesis_version_id` must already resolve to a real, stored `ThesisVersion` — otherwise rejected (`... which does not exist`).
2. **`thesis_id` continuity.** The previous version's `thesis_id` must equal the new version's own `thesis_id` — otherwise rejected.
3. **Company/security compatibility.** Reuses the exact same `_require_matching_entity` helper every other reference already uses (company_id exact match; security_id Optional-tolerant match) — no new matching convention introduced.
4. **Point-in-time ordering.** `require_dependent_not_before_dependency`, unchanged — the new version must not be strictly earlier than its predecessor on either the `as_of_time` or `recorded_at` dimension. Equal timestamps are legal (verified by a dedicated test), matching that helper's existing, unmodified semantics.

`previous_thesis_version_id=None` remains legal and unconstrained — a thesis's first ("root") version. Nothing infers a predecessor or a `thesis_id`; both remain exactly what the caller asserts, per the design's explicit instruction.

All four checks are re-run, unconditionally, every time `add()` runs — including for an object whose fields were tampered via `object.__setattr__` after construction (there is no separate "was this freshly built or reused" branch), so post-construction tampering of either `previous_thesis_version_id` or `thesis_id` is caught at storage time, per the two dedicated tampering tests (§4 below).

## 2. `for_thesis(thesis_id)`

Added to both `ThesisVersionRepository` (abstract) and `InMemoryThesisVersionRepository`. Returns every `ThesisVersion` sharing the given `thesis_id`, sorted by `as_of_time` for caller convenience — a plain sort, not a "current version"/"head" resolution: every matching version is returned, and nothing decides which one is authoritative. Empty tuple when no version matches.

## 3. Cycles: cannot be created through normal `add()` usage; no additional machinery added

Checked directly rather than assumed: a cycle `A -> B -> A` would require `B` to already exist in storage before `A` is added (so `A` can reference it as `previous_thesis_version_id`) **and** `A` to already exist before `B` is added (so `B` can reference `A`) — contradictory under a single, strictly-ordered sequence of `add()` calls, since `add()` offers no update/replace operation to change a stored record's references later. Point-in-time ordering (§1.4) is a separate, independent requirement and is not what prevents cycles here (two versions could in principle share an identical timestamp and a cycle would still be impossible through `add()` alone).

This is a guarantee about the repository's own API under append-only usage, not an absolute guarantee about the underlying Python object graph: a caller who keeps a direct reference to an already-stored `ThesisVersion` and mutates it afterward via `object.__setattr__` (the same mechanism every tampering test in this codebase already uses to bypass a frozen dataclass) *would* be mutating the exact object the repository's own `dict` holds by reference — nothing prevents that, and it is not claimed to be impossible. **No graph-cycle detection and no defensive copying were added** to guard against this — the design's own instruction ("check whether cycles are already impossible... do not add graph-cycle machinery unless it is actually necessary") is satisfied by the `add()`-level reasoning above, which is what matters for ordinary, non-adversarial use; every other Phase 1-8 repository in this codebase carries the identical exposure and is not treated as needing hardening against it.

## 4. Explicitly not implemented (per instruction)

- **No no-fork/single-head constraint.** Two versions may legitimately share the same `previous_thesis_version_id` — proven by a dedicated test (`test_two_versions_may_share_the_same_previous_version`). No canonical document (`ENGINE_SPEC.md`, `data_model.md`, `IMPLEMENTATION_PLAN.md`, `target_architecture.md`) was found to require single-head/no-fork behavior for thesis versions — see the unresolved policy question below.
- **No current/head-version concept**, **no active/closed thesis state**, **no optimistic locking**, **no Decision Discipline or Thesis Watch behavior**. None of these were touched.
- **No golden-case tests** (Slice 3).
- **No modification to `docs/ENGINE_SPEC.md`** or to any upstream Phase 1-8 schema.

## 5. Docstring correction (Slice 1 wording, not behavior)

`ThesisVersion`'s own docstring previously said `thesis_horizon_rationale` is required "exactly when" a horizon field is set — imprecise, since a rationale may also legitimately be present with no horizon field set at all (already correct at runtime, and already covered by an existing Slice 1 test, `test_rationale_without_any_horizon_is_accepted`). Reworded to "whenever... populated... may also be present with no horizon field set at all — only the reverse... is rejected." No behavior changed; this is a documentation-only correction to a Slice 1 docstring, not a design-document correction (the design doc itself made no specific claim this contradicts).

## 6. Tests added (15, `tests/thesis/test_thesis_version.py`)

| Category | Count |
|---|---|
| Root version (no predecessor) / valid second version / equal-timestamp boundary | 3 |
| Missing predecessor / self-reference / `thesis_id` mismatch / company mismatch / security mismatch / PIT violation | 6 |
| Fork case (two versions sharing one predecessor) | 1 |
| `for_thesis()` ordering, cross-thesis exclusion, empty result | 3 |
| Tampering (`previous_thesis_version_id`, `thesis_id`) | 2 |

## 7. Results

```
tests.thesis.test_thesis_version: Ran 69 tests — OK  (54 Slice 1 + 15 Slice 2)
full suite: Ran 1159 tests — OK
```

## 8. Unresolved policy question, reported rather than resolved

The design does not state whether two `ThesisVersion`s may share the same `previous_thesis_version_id` (a "fork"). No canonical document was found to require single-head/linear-only versioning. This slice takes no position beyond "not forbidden, not enforced" and implements no fork/no-fork policy at all — a future phase (most plausibly Decision Discipline or Thesis Watch, which will actually decide what a fork *means* operationally) should resolve this explicitly if the answer turns out to matter, rather than this slice guessing.
