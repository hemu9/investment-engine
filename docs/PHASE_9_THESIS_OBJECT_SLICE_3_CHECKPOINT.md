# Phase 9 Checkpoint — Thesis Object, Slice 3 (Golden Cases)

**Status: implemented.** Covers Slice 3 only (end-to-end golden-case tests), per `docs/PHASE_9_THESIS_OBJECT_DESIGN.md` §14 and the Slice 1/2 checkpoints' own "carried into Slice 3" notes. Branch `phase9/thesis-object`, starting commit `1818d37` (Slice 2). Full suite: **1162/1162 passing** (1159 pre-existing + 3 new golden cases, `tests/thesis/test_thesis_golden_cases.py`). `docs/ENGINE_SPEC.md` was not touched; no upstream Phase 1-8 schema was modified; no Slice 1/2 behavior was changed.

## 1. Golden cases added

All three build and store real objects through their own real repositories (`new_thesis_bundle()`, `new_validated_asymmetry_bundle()` transitively) — no mocks, no simplified stand-in models. Phase 8's own proven golden-path builders (`_build_full_validated_asymmetry_case`/`_make_assessment`, imported directly from `tests/forecasts/test_validated_asymmetry_assessment.py`) and Slice 1's own minimal-ingredients builder (`_build_minimal_thesis_ingredients`, imported directly from `tests/thesis/test_thesis_version.py`) are reused as-is — this file contains no reimplementation of Phase 8 classification/validation logic.

1. **`FullObjectGraphGoldenCaseTests`** — one `ThesisVersion` referencing all four upstream artifact kinds at once: a real `ChangeCandidate`, the real `ScenarioSet`/`ValidatedAsymmetryAssessment` pair from Phase 8's own `VALIDATED_ASYMMETRY` golden path, and a real `ResearchSynthesis` built via the actual `ResearchSynthesizer` role sharing the same `causal_analysis_id`. Verifies: the thesis persists and is retrievable; every one of its four references resolves to the real, already-stored object; the real objects are mutually consistent (`ResearchSynthesis.causal_analysis_id == ScenarioSet.causal_analysis_id`, `ChangeCandidate.company_id == thesis.company_id`); and — the "stores only references" claim, checked directly rather than asserted — none of the four referenced objects' own content fields (`survival_status`, `validated_asymmetry_class`, `mispricing_state`, `payoff_state`, `confirmability_state`, `catalyst_alignment_state`, `required_validation_dimensions`, `validation_dimension_rationale`, `possible_causes`, `disagreements`, `branches`) exist anywhere on `ThesisVersion.__dataclass_fields__`.
2. **`TwoVersionChainGoldenCaseTests`** — a real root `ThesisVersion` and a real second version referencing it via `previous_thesis_version_id`, each with its own independently-real `ScenarioSet`/`ValidatedAsymmetryAssessment` pair. Verifies `for_thesis()` returns both in `as_of_time` order, and that resolving `second.previous_thesis_version_id` through the repository returns the identical root object.
3. **`RefusalPassthroughGoldenCaseTests`** — a `ThesisVersion` referencing a real, persisted `ValidatedAsymmetryAssessment` whose outcome is a genuine `REFUSAL` (`SURVIVAL_UNKNOWN`, via the same UNKNOWN-survival minimal ingredients Slice 1/2 already used). Verifies: `ThesisVersion` construction and storage succeed without exception (a refusal is not treated as invalid or as something requiring a real classification); the referenced `ValidatedAsymmetryAssessment`, read back through `ThesisVersion`'s own reference, is the *identical* object (`assertIs`) with its `outcome.classification is None`/`outcome.refusal_reason == SURVIVAL_UNKNOWN` completely unchanged; and `ThesisVersion` has no `outcome`/`validated_asymmetry_class`/`refusal_reason` field of its own that could have reinterpreted, rejected, or replaced it.

## 2. Whether any production code changed, and why

**No behavioral production code changed.** One production file, `src/investment_engine/thesis/thesis_version.py`, was edited — but only a docstring (the "Cycles" paragraph on `InMemoryThesisVersionRepository`), correcting an overreaching claim from Slice 2 (§3 below). No field, invariant, method signature, or control flow changed. No golden case exposed an implementation inconsistency requiring a production fix; all three passed on first run against the Slice 1/2 implementation exactly as it stood at `1818d37`.

## 3. Slice 2 documentation correction: cycles

Slice 2's checkpoint and `InMemoryThesisVersionRepository`'s own docstring claimed cycles were "structurally impossible" without qualification. Corrected, per instruction, to the precise claim: **cycles cannot be created through normal repository `add()` operations under append-only usage** — `add()` requires a `previous_thesis_version_id` to already exist in storage and offers no update/replace operation, so a cycle `A -> B -> A` would require each side to exist before the other under a single, strictly-ordered sequence of `add()` calls, which is impossible.

This is **not** the same as claiming deliberate post-storage corruption is impossible, and the corrected wording says so explicitly: a caller holding a direct reference to an already-stored `ThesisVersion` could still mutate it in place afterward via `object.__setattr__` (the repository's internal `dict` holds that object by reference, not by copy), and nothing here prevents that. **No graph-cycle detection and no defensive-copy machinery were added** to guard against this — every other Phase 1-8 repository in this codebase carries the identical exposure and is not treated as needing hardening against it; this is consistent with, not a departure from, existing convention. Both `docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md` §3 and the repository's own docstring were updated to this precise wording.

## 4. Tests added and results

3 new tests, `tests/thesis/test_thesis_golden_cases.py`.

```
tests.thesis (discover): Ran 72 tests — OK   (69 Slice 1+2 + 3 Slice 3)
full suite:              Ran 1162 tests — OK  (1159 baseline + 3 new)
```

## 5. Confirmation: the REFUSAL outcome passes through unchanged

Directly verified in `RefusalPassthroughGoldenCaseTests` (§1 item 3): the exact same `ValidatedAsymmetryAssessment` object (identity-checked via `assertIs`, not merely equality) is reachable before and after `ThesisVersion` construction/storage, with its `outcome.classification`/`outcome.refusal_reason` untouched, and `ThesisVersion` itself has no field capable of holding a competing interpretation.

## 6. Confirmation: `ENGINE_SPEC.md` untouched; scope discipline held

`git diff` against `1818d37` confirms zero changes to `docs/ENGINE_SPEC.md`. No upstream Phase 1-8 schema was modified. No scoring/classification/LLM behavior was added. Fork policy remains unresolved, exactly as left by Slice 2 (untouched in this slice). Thesis Watch, Decision Discipline, and Decision Journal were not implemented or referenced beyond the citations Slice 1's design already made.

## 7. Remaining Phase 9 open issues (carried forward, none block completion of Slices 1-3)

- **Unresolved fork policy** (Slice 2, restated): whether two `ThesisVersion`s may share a predecessor is intentionally left an open policy question — this slice's own chain golden case exercises only the non-forking (linear) path; the forking case itself was already covered by a dedicated Slice 2 test and is not revisited here.
- **`variant_view`'s exact source** (design doc §9 item 1): `ResearchSynthesis.disagreements` was adopted per instruction and exercised structurally in the full-object-graph golden case (a synthesis with zero disagreements, since the reused synthesis fixture asserts none) — no test in this slice populates a non-empty `disagreements` tuple and inspects it through a `ThesisVersion` reference, since `ThesisVersion` does not expose `disagreements` itself (by design — reference-only). This remains an accurate but not exhaustively-exercised design choice.
- **`evidence_confidence`/`action_urgency`/`financial_transmission`** (design doc §1/§9 items 3-4): still not implemented; no producer exists anywhere in Phase 5-8. Untouched by this slice.
- **`HorizonSpec`'s shape** (design doc §9 item 2): resolved and implemented (Slice 1); no further open question.
- **Whether `ThesisVersionRepository` needs additional query accessors** beyond `get`/`for_company`/`for_thesis`: none identified as necessary by golden-case testing; not added speculatively.

This closes the three-slice Phase 9 (project-local numbering) Thesis Object implementation as scoped by the design doc. No further Thesis Object work is planned under this design; the next phase (Decision Discipline, Thesis Watch, or ENGINE_SPEC's own canonical "Phase 9 — Decision Journal/Counterfactuals") is not begun here.
