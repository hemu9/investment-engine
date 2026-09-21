# Phase 9 Checkpoint — Thesis Object, Slice 1 (Schema + Repository)

**Status: implemented.** Covers Slice 1 only (schema + repository + invariants), per `docs/PHASE_9_THESIS_OBJECT_DESIGN.md` §14. Branch `phase9/thesis-object`, base commit `7ca8aae` (master, Phase 8 merged), design commit `0cd56f9`. Full suite: **1144/1144 passing** (1090 pre-existing + 54 new, all in `tests/thesis/`). `docs/ENGINE_SPEC.md` was not touched.

## 1. Two Slice-1-blocking design questions, resolved per instruction

- `variant_view` → `ResearchSynthesis.disagreements`, referenced via `ThesisVersion.research_synthesis_id` (Optional). No independent source of disagreement/variant information was introduced.
- `HorizonSpec` mirrors `ScenarioBranch.horizon_start`/`horizon_end` exactly: both bounds independently `Optional[dt.datetime]`, ordering checked only when both are present. No new horizon ontology.

## 2. Schema implemented (`investment_engine.thesis.thesis_version`)

```
HorizonSpec:
    start: Optional[dt.datetime]
    end: Optional[dt.datetime]

ThesisVersion:
    thesis_version_id: str                       # permanent identity
    thesis_id: str                                # present structurally; not yet cross-validated (Slice 2)
    previous_thesis_version_id: Optional[str]     # present structurally; not yet resolved (Slice 2)
    run_id, methodology_version

    company_id: str
    security_id: Optional[str]

    change_candidate_id: Optional[str]            # material-change entry point (§20)
    scenario_set_id: str                          # §36, required
    research_synthesis_id: Optional[str]          # §33.5, variant_view source
    validated_asymmetry_assessment_id: str        # §35.3, required

    primary_thesis_horizon: Optional[HorizonSpec]
    expected_catalyst_window: Optional[HorizonSpec]
    expected_fundamental_realization_period: Optional[HorizonSpec]
    thesis_horizon_rationale: Optional[str]       # required iff any horizon field above is set

    invalidation_conditions: tuple[str, ...]      # required non-empty, no blank entries

    as_of_time, detected_at, ingested_at, recorded_at
```

No scoring, classification, heuristic dimension selection, LLM call, or policy judgment anywhere in this module. `required_validation_dimensions`/`validation_dimension_rationale` are not present on `ThesisVersion` at all — they remain exactly where Phase 8 put them, on `ValidatedAsymmetryAssessment`, reached transitively through `validated_asymmetry_assessment_id`.

## 3. Repository (`InMemoryThesisVersionRepository`)

Takes five collaborator repositories (`change_candidates`, `scenario_sets`, `research_syntheses`, `validated_asymmetry_assessments`, `payoff_assessments` — the last needed only to resolve `ValidatedAsymmetryAssessment.payoff_assessment_id` → `PayoffAssessment.scenario_set_id` for the cross-consistency check below), following the same collaborator-repository pattern `forecasts/validated_asymmetry.py`'s own repository already established.

`add()` re-validates every local invariant, then independently:

- verifies `scenario_set_id` and `validated_asymmetry_assessment_id` both exist, belong to the same company/security, and point-in-time precede this thesis version;
- verifies the referenced `ValidatedAsymmetryAssessment`'s own `payoff_assessment_id` resolves to a real `PayoffAssessment` whose `scenario_set_id` equals this thesis version's own `scenario_set_id` — the two required references must describe the same scenario set, never silently diverge;
- when `research_synthesis_id` is cited: verifies it exists, matches company/security, precedes this version, and that its own `causal_analysis_id` equals the referenced `ScenarioSet`'s `causal_analysis_id`;
- when `change_candidate_id` is cited: verifies it exists, matches company/security, and precedes this version.

`for_company(company_id)` mirrors `ChangeCandidateRepository`'s own naming/shape; no `for_thesis(thesis_id)` accessor exists yet (Slice 2).

## 4. One reported conflict — `ChangeCandidate` has no `recorded_at` field

Every other Phase 1-8 record uses the same four-field timing envelope (`as_of_time`/`detected_at`/`ingested_at`/`recorded_at`), which `require_dependent_not_before_dependency` checks on both its `publicly_available_at`-equivalent and `recorded_at` dimensions. `ChangeCandidate` (Phase 2) predates this convention and instead carries `detected_at`/`event_time`/`publicly_available_at`/`evaluation_as_of` — no `recorded_at` field exists on it at all.

Per the design doc's own "stop and report, don't silently redesign the upstream model" instruction: `ChangeCandidate`'s schema was **not** changed. `ThesisVersion`'s point-in-time check against a referenced `ChangeCandidate` uses `publicly_available_at` directly (unchanged) and uses `ChangeCandidate.detected_at` — "when detection happened" — as the closest existing field to the "when this engine came to possess the record" role `recorded_at` plays everywhere else. This is documented directly in `InMemoryThesisVersionRepository`'s own docstring. It is a narrow, local implementation choice (which of `ChangeCandidate`'s own existing fields to read for this one check), not a schema change to `ChangeCandidate` itself, and does not require a design-doc correction — the design doc did not make any specific claim about `ChangeCandidate`'s exact field names that this contradicts.

## 5. Invariants enforced

- All four timestamp fields timezone-aware.
- `thesis_version_id`, `thesis_id`, `company_id`, `scenario_set_id`, `validated_asymmetry_assessment_id` non-blank.
- `previous_thesis_version_id`/`change_candidate_id`/`research_synthesis_id` non-blank when present (no existence/resolution check — Slice 2).
- `HorizonSpec.start`/`end`: timezone-aware when present; ordering checked only when both present.
- `thesis_horizon_rationale` non-blank exactly when at least one of the three horizon fields is set; may also be present (non-blank) with no horizon set.
- `invalidation_conditions`: non-empty tuple, no blank entries.
- Repository: existence, company/security match (exact for required refs, Optional-tolerant for security_id, exact for `ChangeCandidate.security_id` since that field is not Optional on `ChangeCandidate` itself), PIT ordering, and the two cross-consistency checks in §3, for every reference.
- Tampering: `object.__setattr__`-after-construction on `scenario_set_id`, `company_id`, `invalidation_conditions`, and a *nested* `HorizonSpec`'s own `start`/`end` are all caught at `add()` time, not merely at construction.
- Duplicate `thesis_version_id` rejected. Storage/retrieval preserves the identical object (`get()` returns the same instance via `assertIs` in tests).

## 6. Tests added

54 tests, `tests/thesis/test_thesis_version.py` (plus `tests/thesis/fixtures.py`, `tests/thesis/__init__.py`):

| Category | Count |
|---|---|
| `HorizonSpec` construction invariants | 7 |
| `ThesisVersion` construction invariants (ids, horizons, rationale, invalidation conditions, naive datetimes) | 24 |
| Repository happy-path (persist/retrieve, `for_company`, duplicate id, optional references) | 6 |
| Repository referential integrity (missing refs, cross-consistency, company/security mismatch, PIT violations) | 13 |
| Repository tampering | 4 |

## 7. Results

```
tests.thesis.test_thesis_version: Ran 54 tests — OK
full suite: Ran 1144 tests — OK
```

## 8. Explicitly not in this slice

- Version-chain behavior: no resolution/existence check on `previous_thesis_version_id`, no `thesis_id` continuity check, no `for_thesis()` accessor. (Slice 2.)
- Golden-case, end-to-end, multi-object-graph tests. (Slice 3.)
- Any modification to `docs/ENGINE_SPEC.md`.
- Any modification to an existing shipped file — this slice is additive-only (`src/investment_engine/thesis/`, `tests/thesis/`).

## 9. Open issues carried into Slice 2

None block Slice 2. The two design questions flagged as Slice-1-blocking in `docs/PHASE_9_THESIS_OBJECT_DESIGN.md` §15 are resolved (§1 above). The `ChangeCandidate.recorded_at` gap (§4 above) is a documented, narrow implementation choice, not an open question requiring resolution before Slice 2 begins.
