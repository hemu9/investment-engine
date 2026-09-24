# Methodology Versions — Slice A Checkpoint (schema + repository)

**Status: Slice A implemented and tested.** Branch `methodology-versions/design`, base commit `c5b43ed`. Full design rationale lives in `docs/METHODOLOGY_VERSIONS_DESIGN.md` (finalized) — this checkpoint states only what was actually built and how it matches that design; it does not re-derive the reasoning.

**Scope of this slice:** `MethodologyVersion` schema, `MethodologyVersionRepository`/`InMemoryMethodologyVersionRepository`, all storage invariants, and focused tests. **No bootstrap rows** (`methodology_v2.1`/`v2.2`/`v2.4`) — that is Slice B, not started here. No `active()`/`active_as_of()`, no `methodology_trials`, no correction mechanism, no RFC parsing — all explicitly deferred, per the design.

---

## 1. Package placement

`src/investment_engine/methodology/` (new package: `__init__.py` + `versions.py`), matching the established one-package-per-domain-concept convention (`portfolio/`, `counterfactuals/`, `thesis/`). No existing governance/methodology package existed to extend (`external_components/` is component-level governance, a different concept from investment-methodology-version governance) and no generic governance framework was built to house this single component.

Tests: `tests/methodology/test_versions.py` (+ empty `tests/methodology/__init__.py`), mirroring every other package's test-directory convention exactly.

## 2. Final schema

```python
class EffectiveAtPrecision(Enum):
    EXACT = "EXACT"
    DATE_ONLY = "DATE_ONLY"
    UNKNOWN = "UNKNOWN"

@dataclass(frozen=True)
class MethodologyVersion:
    methodology_version: str            # opaque identity; never parsed for ordering
    previous_version: Optional[str]     # immediately preceding ADOPTED version; None only for the root

    effective_at: Optional[dt.datetime] # None iff effective_at_precision is UNKNOWN
    effective_at_precision: EffectiveAtPrecision

    adoption_rfc_ref: str               # the RFC file path whose approval established THIS version

    recorded_at: dt.datetime            # this repository's own system-time of persistence
```

Matches `docs/METHODOLOGY_VERSIONS_DESIGN.md` §3 exactly, field-for-field and name-for-name (including the `adoption_rfc_ref` rename and `effective_at`'s `Optional` type from the finalization pass). No field was added, removed, or renamed during implementation.

## 3. Repository API

```python
class MethodologyVersionRepository(ABC):
    def add(self, version: MethodologyVersion) -> None: ...
    def get(self, methodology_version: str) -> Optional[MethodologyVersion]: ...
    def all_versions(self) -> tuple[MethodologyVersion, ...]: ...
```

Exactly the three methods the design specifies — no `active()`, `active_as_of()`, or `operational_replay_as_of()` is exposed. Two private helpers (`_root_methodology_version()`, `_tail_methodology_version()`, plus `_child_of()` for `all_versions()`'s ordering) exist solely to enforce the invariants below and are not part of the public API.

`all_versions()` returns every stored record in **lineage order** (root first, tail last), recomputed by walking the chain — never insertion order, never version-label order, since `methodology_version` is opaque.

## 4. Lineage invariants (enforced by `add()`, defense-in-depth against `__post_init__`-only reliance)

- **Unique identity** — a duplicate `methodology_version` is rejected.
- **Single root** — at most one stored record may have `previous_version = None`; a second root attempt is rejected.
- **Existing predecessor** — a non-root record's `previous_version` must already be a stored record; a dangling reference is rejected.
- **Linear lineage, no branches** — a non-root record's `previous_version` must equal the lineage's *current tail* at the moment of insertion. This single check is sufficient to reject a branch (two records both claiming the same predecessor): whichever is added second finds the predecessor is no longer the tail (the first child already occupies that position) and is rejected.
- **No cycles, structurally** — every non-root `add()` requires its `previous_version` to already exist. By induction, no record can ever reference one added after it, so a cycle cannot form. This is a structural consequence of the existing-predecessor check, not a separate graph-traversal cycle detector — `test_self_reference_is_rejected_as_a_missing_predecessor` demonstrates the base case directly (a record cannot reference itself, since it doesn't exist yet at the moment its own `previous_version` is checked).
- **The currently adopted version is never stored.** No `status`/`ACTIVE`/`SUPERSEDED` field exists anywhere. It is derivable, whenever a real caller needs it, as the unique lineage tail (`_tail_methodology_version()`), recomputed fresh from the full stored set — never cached, never mutated.
- **`recorded_at` is monotonic along the chain** (added post-Slice-B-review, `docs/METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md` §11 — this list is updated here for accuracy, not re-litigated) — a non-root record's `recorded_at` must be `>=` its predecessor's; equality is allowed.

## 5. `effective_at`/`effective_at_precision` semantics

```text
EXACT:      effective_at required; the exact timestamp is authoritative; no normalization applied.
DATE_ONLY:  effective_at required; normalized to exactly 00:00:00 UTC (hour=minute=second=
            microsecond=0, utcoffset()==0). This is a storage-representation convention
            only -- it does NOT assert adoption occurred at midnight -- and it exists so
            that an arbitrary time-of-day component can never make two records describing
            the same calendar date compare unequal. The time-of-day component (always
            00:00:00 by construction) never participates in ordering, because nothing in
            this module compares effective_at values for ordering at all (see §6).
UNKNOWN:    effective_at must be None. No sentinel timestamp is ever stored.
```

**DATE_ONLY normalization decision:** 00:00:00 UTC, exactly as `docs/METHODOLOGY_VERSIONS_DESIGN.md` preferred. Enforced at construction and re-verified at `add()` (`_validate_effective_at`, shared by `__post_init__` and the repository).

## 6. Succession is decided entirely by the chain, never by `effective_at`

No function anywhere in `versions.py` compares two `effective_at` values, sorts by `effective_at`, or uses it to break a tie. This is verified by test, not merely asserted:

- `test_same_date_only_effective_at_across_parent_and_child_is_accepted` — a parent and child sharing the *identical* `DATE_ONLY` `effective_at` (mirroring the real `methodology_v2.1`/`v2.2` same-calendar-date history) succeed, because succession is decided by `previous_version`, not by comparing dates.
- `test_child_effective_at_may_precede_parent_effective_at` — a child whose own `effective_at` is chronologically *before* its parent's is still accepted, since the repository never validates that ordering at all.
- `test_recorded_at_may_be_later_than_effective_at_backfill` / `test_recorded_at_may_be_earlier_than_effective_at_proactive_recording` — no ordering is required between `effective_at` and `recorded_at` in either direction.

## 7. `methodology_version: str` fields elsewhere: untouched

No existing `methodology_version: str` field across the ~36 constructor sites surveyed in `docs/METHODOLOGY_VERSIONS_DESIGN.md` §9 was modified, migrated, or converted into a reference. No foreign key or object reference was introduced anywhere. This package is purely additive; the rest of the codebase is unaware of its existence.

## 8. Explicitly NOT part of this slice

`methodology_trials`; `active()`/`active_as_of()`/any historical-replay resolver; a correction/supersession mechanism for an already-stored record; automatic methodology promotion; RFC parsing or any RFC entity; performance evaluation; learned methodology selection; `AnalysisTask`/comparative cognition; portfolio logic; the three real historical bootstrap rows (Slice B).

## 9. Tests

39 tests, `tests/methodology/test_versions.py`:

| Category | Count |
|---|---|
| `MethodologyVersion` construction (valid root/non-root, blank identity/predecessor/RFC-ref rejected, naive `recorded_at` rejected, `EXACT`/`DATE_ONLY`/`UNKNOWN` × required/missing/naive/normalization-consistency, invalid precision type rejected) | 16 |
| Repository happy-path (root persist/retrieve, unknown id, later lineage add, `all_versions()` empty + lineage order, normal tail extension, version-label gaps, the real `v2.1`→`v2.2`→`v2.4` scenario with `v2.3` skipped) | 8 |
| Repository referential integrity (duplicate identity, second root, missing predecessor, branch from non-tail predecessor, self-reference as structural cycle-impossibility demonstration) | 5 |
| Temporal semantics (backfill, proactive recording, same-`DATE_ONLY`-date parent/child, child `effective_at` preceding parent's) | 4 |
| Repository tampering (`methodology_version`, `previous_version`, `adoption_rfc_ref`, `recorded_at`, `effective_at`, and precision/`effective_at` consistency, each tampered post-construction and re-caught at `add()`) | 6 |

## 10. Results

```
tests.methodology.test_versions: Ran 39 tests — OK
full suite:                      Ran 1362 tests — OK   (1323 pre-existing + 39 new)
```

## 11. Canonical contradiction check

None found during implementation. The finalized design (`docs/METHODOLOGY_VERSIONS_DESIGN.md`, including its own `data_model.md` §6/§10.6 correction from the prior finalization pass) was implemented exactly as specified — no new contradiction with `ENGINE_SPEC.md`, `data_model.md`, or `IMPLEMENTATION_PLAN.md` was uncovered. No canonical document is modified by this slice.

## 12. Remaining Slice B work (not started)

- Bootstrap the three real historical rows (`methodology_v2.1` → `methodology_v2.2` → `methodology_v2.4`, `methodology_v2.3` receiving no row), each `DATE_ONLY`-precision with `effective_at` taken from its RFC's own approval date and `recorded_at` set to actual bootstrap-insertion time (never backdated) — per `docs/METHODOLOGY_VERSIONS_DESIGN.md` §8.
- Bootstrap-specific tests proving the same-date `v2.1`/`v2.2` succession resolves correctly and `methodology_v2.3` is genuinely absent.
- Deferred beyond Slice B, per the design: an `effective_at`-keyed as-of resolution API, `methodology_trials` persistence, and any correction mechanism — none has a real caller or real need yet.
