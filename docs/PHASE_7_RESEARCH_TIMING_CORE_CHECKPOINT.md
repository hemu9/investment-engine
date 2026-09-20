# Phase 7 Checkpoint — Research Timing Core (First Implementation Slice)

**Status: implemented.** This checkpoint covers Phase 7's first implementation slice: the pieces `docs/ENGINE_SPEC.md` §81.12's "Implementation staging" note marks safe to build now, per §30, §33.6, §81.4, §81.12, §81.16 and `docs/PHASE_7_RESEARCH_TIMING_AND_REJECTED_IDEA_AUDIT_DESIGN.md`. Full suite: **727/727 passing** (670 pre-existing + 57 new in `tests/research_timing/`). No existing package (`reference_class`, `research`, `inside_outside_view`, or any Phase 1-4 module) was modified — this slice is additive-only, in a new, self-contained package.

## 1. Architecture — a new, self-contained package

`investment_engine.research_timing` (`timing.py`, `value_of_delay.py`, `rejected_idea_audit.py`) imports nothing from `investment_engine.reference_class`, `investment_engine.research`, or `investment_engine.inside_outside_view`, and none of those import it (verified directly by AST-based import inspection, `test_package_does_not_import_other_phase_packages`). Every field that would otherwise require a cross-phase dependency (`subject_kind`/`subject_id`, `controlling_evidence_ids`, `eligible_population_candidate_ids`) is an opaque string reference, never a live lookup into another phase's repository. This matches the same decoupling discipline `investment_engine.reference_class` already established relative to `investment_engine.research`.

## 2. `RESEARCH_TIMING_RECORD` (`timing.py`)

- **`EvidenceAvailabilityPrecision`** — `EXACT`/`BOUNDED`/`DATE_ONLY`/`UNKNOWN`, §81.4's closed vocabulary reused verbatim, not a parallel model.
- **`ResearchTimingRecord`** — `research_timing_id`, `run_id`, `methodology_version`, `company_id`, `security_id`, `subject_kind`/`subject_id` (opaque), `research_opened_at`, `controlling_evidence_ids` (non-empty, unique), the envelope (`evidence_availability_earliest`/`_latest`/`_precision`, conditionally-populated `evidence_available_at`), `analysis_completed_at`, `usable_at`, and PIT/audit metadata (`as_of_time`/`detected_at`/`ingested_at`/`recorded_at`). `__post_init__` enforces every canonical invariant:
  - All timestamps timezone-aware (`require_timezone_aware`).
  - `evidence_available_at` is populated **if and only if** `evidence_availability_precision = EXACT`, and then only exactly equal to both `evidence_availability_earliest`/`_latest` — a non-EXACT envelope can never carry a fabricated exact instant, and EXACT can never be asserted without one (`test_exact_with_mismatched_earliest_is_rejected`, `test_non_exact_with_fabricated_exact_timestamp_is_rejected`).
  - `BOUNDED`/`DATE_ONLY` require both `earliest`/`latest` present (`test_bounded_envelope_without_exact_value_is_valid`).
  - `UNKNOWN` may legitimately have **no** bound on either side — none is invented (`test_unknown_with_absent_latest_is_accepted_without_inventing_one`).
  - `earliest <= latest` whenever both are present, regardless of precision (`test_earliest_after_latest_is_rejected`).
  - `analysis_completed_at >= research_opened_at` (`test_analysis_before_research_opened_is_rejected`).
  - `analysis_completed_at >= evidence_availability_latest` whenever a defensible latest bound exists (`test_analysis_before_known_latest_evidence_availability_is_rejected`) — but evidence may legitimately predate `research_opened_at` with no symmetric constraint (`test_evidence_may_predate_research_opened`).
  - `usable_at >= analysis_completed_at` (`test_usable_before_analysis_complete_is_rejected`).
- **`exact_evidence_availability_envelope(ts)`** — the one narrow, honest helper this slice provides: packages an already-known exact timestamp into `(earliest, latest, EXACT, ts)`. It does not query any evidence repository and never infers a non-EXACT envelope — matching §81.12's "Evidence-envelope dependency" boundary exactly, since today's `SourceDocument`/`ResearchClaim` expose only a single exact `publicly_available_at`. A general resolver across arbitrary `controlling_evidence_ids` is **not** built (deferred per the dependency boundary).
- **`InMemoryResearchTimingRecordRepository`** — keyed by permanent `research_timing_id`; `add()` refuses a duplicate id (`test_duplicate_record_id_is_rejected`). No other repository dependency, since nothing in this record references another live repository in this slice.

## 3. `VALUE_OF_DELAY_ASSESSMENT` (`value_of_delay.py`)

- **`DelayStatus`** — exactly `NO_HARD_DEADLINE`/`WINDOW_OPEN`/`WINDOW_CLOSED`. No "closing soon" state exists.
- **`derive_delay_status(*, deadline_at, catalyst_window_end, as_of_time)`** — the exact four-step §81.12 rule: no applicable closing time → `NO_HARD_DEADLINE`; otherwise `effective_closing_at` = the earlier of whichever of `deadline_at`/`catalyst_window_end` are non-null; `as_of_time < effective_closing_at` → `WINDOW_OPEN`; otherwise (including exact equality) → `WINDOW_CLOSED`. Covered directly: deadline-only open/closed, catalyst-end-only open/closed, the earlier of the two controlling when both are present, and equality closing the window (`test_earlier_of_deadline_and_catalyst_end_controls`, `test_equality_at_closing_time_is_window_closed`).
- **`ValueOfDelayAssessment`** — references its `ResearchTimingRecord` by id, never copying timestamps. `catalyst_window_start` is preserved as a fact only and is asserted (by a dedicated test) to never affect `delay_status` (`test_catalyst_window_start_never_affects_delay_status`). `__post_init__` requires `catalyst_window_start <= catalyst_window_end` when both are present, and — as a first line of defense — re-derives `delay_status` itself and rejects any mismatch at construction time (`test_stored_delay_status_inconsistent_with_derivation_is_rejected_at_construction`).
- **`InMemoryValueOfDelayAssessmentRepository`** — requires a `ResearchTimingRecordRepository` dependency; `add()` independently re-verifies, against the actual referenced record: existence (`test_missing_referenced_timing_record_is_rejected`), `company_id` exact match / `security_id` Optional-tolerant match (`test_mismatched_company_id_is_rejected`), point-in-time integrity via `require_dependent_not_before_dependency` (`test_pit_violation_before_timing_record_is_rejected`), and — the specifically-requested defense-in-depth — re-deriving `delay_status` a second time and rejecting a tampered stored value that bypassed `__post_init__` via direct `object.__setattr__` (`test_tampered_stored_delay_status_is_rejected_at_repository_storage`).

No LLM anywhere in this module. No numeric "value of waiting" score anywhere in either schema (confirmed by field-name introspection, `ScopeTests`).

## 4. `REJECTED_IDEA_AUDIT_SAMPLE` / `REJECTED_IDEA_AUDIT_DRAW` (`rejected_idea_audit.py`)

- **`SamplingMethod`** — has exactly **one** member, `SIMPLE_RANDOM_HASH_V1`. `STRATIFIED_RANDOM`/`SYSTEMATIC` are deliberately **not** enum members: constructing `SamplingMethod("STRATIFIED_RANDOM")` fails at Python's own enum-construction boundary (`test_unsupported_sampling_method_name_is_rejected`), which is a stronger, more structural rejection than a runtime `if` check against a member that exists but always errors.
- **`RejectedIdeaAuditSample`** — `audit_sample_id`, `run_id`, `methodology_version`, `population_definition`, `population_window_start`/`_end`, `sampling_method`, `sample_size_target`, `random_seed`, `preregistered_at`. **No `stratification_rules` field** — §81.12 requires a typed, enforceable representation before any stratification rule can be used, and none is canonically specified yet; adding an untyped placeholder would itself violate that requirement, so the field is simply absent (`test_no_stratification_rules_field_exists`). `__post_init__` requires a non-empty `population_definition`, a valid population window, a real `SamplingMethod` member (rejecting a raw string, `test_sample_construction_rejects_a_non_enum_sampling_method`), a positive `sample_size_target`, and a non-empty `random_seed`.
- **`InMemoryRejectedIdeaAuditSampleRepository`** — keyed by permanent `audit_sample_id`; `add()` refuses a duplicate id.
- **`RejectedIdeaAuditDraw`** — freezes the **exact eligible population**, not only its size: `eligible_population_candidate_ids` (canonical ascending tuple), `eligible_population_hash` (via `canonical_population_hash`, built on `investment_engine._immutable.canonical_hash` — the codebase's existing stable-hashing convention, not a new one), `population_size_at_draw`, `sampled_rejected_candidate_ids`. `__post_init__` enforces: canonical ascending order (`test_noncanonical_population_order_is_rejected`), no duplicate eligible ids (`test_duplicate_population_ids_are_rejected`), `population_size_at_draw == len(eligible_population_candidate_ids)` (`test_wrong_population_size_is_rejected`), the hash matches exactly (`test_tampered_population_hash_is_rejected`), no duplicate sampled ids (`test_duplicate_sampled_ids_are_rejected`), and every sampled id is a real population member (`test_sampled_id_outside_population_is_rejected`).
- **`InMemoryRejectedIdeaAuditDrawRepository`** — requires a `RejectedIdeaAuditSampleRepository` dependency; `add()` independently re-verifies, against the actual referenced sample: existence (`test_missing_referenced_sample_is_rejected_at_storage`), `drawn_at >= sample.preregistered_at` (`test_draw_before_sample_preregistration_is_rejected`), the sampled count equals `min(sample_size_target, population_size_at_draw)` exactly (`test_wrong_sampled_count_is_rejected_at_storage`), and — the strongest check, and the one specifically requested — **re-running `SIMPLE_RANDOM_HASH_V1`** against the draw's own frozen `eligible_population_candidate_ids` and the sample's own `random_seed`/`sample_size_target`, then rejecting the draw outright if the stored `sampled_rejected_candidate_ids` does not match the freshly recomputed result **exactly**, including order (`test_tampered_sampled_set_is_rejected_by_repository_recomputation`, `test_tampered_sampled_order_is_rejected_by_repository_recomputation`). A `sampling_method` other than `SIMPLE_RANDOM_HASH_V1` — structurally impossible today since no other enum member exists, but defended anyway — raises rather than executing anything ad hoc.

### Population source integrity — what this slice deliberately does NOT expose

Per §81.12's "Population source integrity" and "Implementation staging": this module does **not** expose a production population-builder/drawer that accepts a caller-supplied population and presents it as an honestly-derived rejected-idea population. A real population must be deterministically derived from a real, persisted candidate/decision repository (§39/§81.14) — that repository does not exist in this codebase yet. `RejectedIdeaAuditDraw`/its repository accept an already-derived `eligible_population_candidate_ids` and validate its *internal* consistency exactly (canonical order, no duplicates, hash match, sample membership, reproducibility) — but internal consistency is necessary, not sufficient, to prove the population was honestly derived rather than hand-assembled, exactly as the spec warns. Every fixture and test in this slice hand-constructs its population, which is legitimate **only** for exercising the schema/hash/sampling primitive, never as a claim that a real audited draw exists.

## 5. `SIMPLE_RANDOM_HASH_V1` primitive

`simple_random_hash_v1(*, eligible_population_candidate_ids, random_seed, sample_size_target)`: canonicalizes (dedupe + sort ascending) the ids, computes `SHA-256(UTF8(random_seed) + b"|" + UTF8(candidate_id))` per id, ranks ascending by that digest interpreted as a big-endian unsigned integer (tie-broken by ascending candidate id), returns the first `min(sample_size_target, population_size)`. Pure function, no runtime PRNG. Verified against an **independently computed** expected ranking built directly with `hashlib` inside the test itself, not by calling the function under test to generate its own expected value (`test_known_vector_matches_independent_manual_computation`) — plus input-order invariance, exact reproducibility for the same seed/population, seed-sensitivity, no-replacement, and full-population return when the target exceeds the population size.

`canonical_population_hash(candidate_ids)` reuses `investment_engine._immutable.canonical_hash` directly rather than inventing a parallel hashing convention.

## 6. Files changed

- `src/investment_engine/research_timing/__init__.py`, `timing.py`, `value_of_delay.py`, `rejected_idea_audit.py` — new package (4 files).
- `tests/research_timing/__init__.py`, `fixtures.py`, `test_research_timing.py` — new, 57 tests.
- `docs/PHASE_7_RESEARCH_TIMING_CORE_CHECKPOINT.md` — this file, new.
- No existing file anywhere else in the repository was modified.

## 7. Tests and results

57 tests in `test_research_timing.py`, full suite green:

```
Ran 727 tests in 0.360s — OK
```

(670 pre-existing tests untouched and passing, + 57 new.)

| Category | Count | Covered by |
|---|---|---|
| Research timing / evidence envelope | 13 | `ResearchTimingRecordTests` |
| Value-of-delay derivation and storage | 14 | `ValueOfDelayAssessmentTests` |
| `SIMPLE_RANDOM_HASH_V1` primitive | 7 | `SimpleRandomHashV1Tests` |
| `RejectedIdeaAuditSample` | 5 | `RejectedIdeaAuditSampleTests` |
| `RejectedIdeaAuditDraw` schema/repository | 16 | `RejectedIdeaAuditDrawTests` |
| Scope (no EV/scenario/sizing fields; package decoupling) | 2 | `ScopeTests` |

## 8. Intentionally deferred

Exactly the pieces §81.12's "Implementation staging" note marks as deferred, none of which are built here:

- **A production rejected-population builder/drawer** that actually derives `eligible_population_candidate_ids` from a real, persisted candidate/decision repository — deferred until that repository (§39/§81.14, a Thesis object and decision taxonomy) exists. This slice's `RejectedIdeaAuditDraw`/repository remain usable for testing the schema/hash/sampling primitive against a hand-constructed population, but expose no API that claims such a population is an honestly-derived, audited production draw.
- **General, automatic evidence-availability-envelope resolution** across arbitrary `controlling_evidence_ids`/evidence types — only the one honest `EXACT`-from-a-known-timestamp case is implemented (`exact_evidence_availability_envelope`); `BOUNDED`/`DATE_ONLY`/`UNKNOWN` resolution requires upstream §81.4 interfaces that do not exist yet.
- **The semantic `REJECTED_IDEA_AUDIT_RECORD` producer** (the extended §33.6 Postmortem Analyst call) — its typed contract and integrity rules remain documentation-only in `docs/ENGINE_SPEC.md` §81.12; no code for it exists in this package.
- **Postmortem Analyst audit-classification execution** of any kind.
- Phase 8 scenarios/scenario probabilities, §35.3 Validated-Asymmetry classification, Phase 9 opportunity-set snapshots, expected value, position sizing, portfolio optimization, and trading — none started.

## 9. Genuinely unresolved implementation issues

None blocking. Two points worth flagging for future review, both already anticipated in the design note:

1. The exact typed representation for a future `stratification_rules` field, and the semantics of `STRATIFIED_RANDOM`/`SYSTEMATIC`, remain open — this slice deliberately adds no scaffolding for either (§81.12).
2. How `evidence_availability_earliest`/`_latest` should be aggregated once a real multi-record resolver exists (e.g. mixing an `EXACT` record with an `UNKNOWN` one) is not decided here — this slice's own helper only ever handles the single-record `EXACT` case, so the question does not yet arise in code, only in the design note's own list of open items.

## Scope confirmation

- `methodology_v2.2` remains active (this pass touches no `docs/ENGINE_SPEC.md` content).
- No LLM/semantic_fn call site anywhere in this package.
- No numeric "value of waiting" score, research-quality score, or hit rate anywhere in either schema.
- No BUY/SELL/HOLD, sizing, expected-value, Validated-Asymmetry, or scenario-probability field anywhere (`ScopeTests`).
- No cross-phase import in either direction between `research_timing` and `reference_class`/`research`/`inside_outside_view` (`ScopeTests`).

**Not continuing automatically** — stopping here for review, per instructions.
