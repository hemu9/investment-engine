# Methodology Versions — Slice B Checkpoint (historical bootstrap)

**Status: Slice B implemented and tested (idempotency semantics corrected post-review — see §5).** Branch `methodology-versions/design`, Slice A commit `9baa219`. Builds on `docs/METHODOLOGY_VERSIONS_DESIGN.md` (finalized) and `docs/METHODOLOGY_VERSIONS_SLICE_A_CHECKPOINT.md` without redesigning either — this checkpoint documents only the bootstrap operation added in this slice.

**Revision note:** the initial Slice B cut treated any repository state other than "empty" or "exactly the full expected lineage" as a conflict — including a genuinely valid partial prefix (e.g. only `v2.1` present). Human review corrected this: a valid prefix must be *completed*, not rejected, while existing rows and their original `recorded_at` are left untouched. §5 below reflects the corrected behavior; §7's test list reflects the corrected/added tests.

**Scope:** one explicit `bootstrap_methodology_versions()` function inserting the three real, already-adopted methodology versions through the ordinary Slice A `add()` API. No new schema, no new repository method, no `active()`/`active_as_of()`, no `methodology_trials`, no correction mechanism.

---

## 1. Authoritative sources (verified directly against the approved RFCs, not Git history)

| Version | Adoption date | Source |
|---|---|---|
| `methodology_v2.1` | 2026-09-17 | `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md`'s own Decision line: "Approved by the user on 2026-09-17 for inclusion in the source-of-truth design..." |
| `methodology_v2.2` | 2026-09-17 | `docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`'s own header: "**Approval date:** 2026-09-17" |
| `methodology_v2.4` | 2026-09-23 | `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`'s own header: "**Approval date:** 2026-09-23" |

None of the three RFCs states a time-of-day for its own approval — only a calendar date. No time-of-day is invented; `effective_at_precision = DATE_ONLY` for all three, per Slice A's own contract.

## 2. Exact bootstrapped lineage

```
methodology_v2.1  (root, previous_version=None)
  effective_at=2026-09-17T00:00:00Z, precision=DATE_ONLY
  adoption_rfc_ref=docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md
        │
        ▼
methodology_v2.2  (previous_version=methodology_v2.1)
  effective_at=2026-09-17T00:00:00Z, precision=DATE_ONLY
  adoption_rfc_ref=docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md
        │
        ▼
methodology_v2.4  (previous_version=methodology_v2.2)
  effective_at=2026-09-23T00:00:00Z, precision=DATE_ONLY
  adoption_rfc_ref=docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md
```

`methodology_v2.1` and `methodology_v2.2` share the identical calendar date. This is not treated as a tie or an ordering problem: succession is decided entirely by the `previous_version` chain (already true since Slice A, exercised here for the first time against real data), never by comparing `effective_at` values — `test_v2_2_chains_to_v2_1_and_v2_4_chains_to_v2_2` and the temporal-semantics tests inherited from Slice A both confirm this directly.

**Why `methodology_v2.3` is absent:** it was proposed during the drafting of `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md` but the user's actual approval advanced directly from `v2.2` to `v2.4` (that RFC's own Decision section records this explicitly). `v2.3` was never adopted, so it has no `MethodologyVersion` record, and the bootstrap data (`_ADOPTED_LINEAGE` in `bootstrap.py`) never mentions it at all — not as a skipped placeholder, not as a rejected/superseded row, not in any form. Nothing in `bootstrap.py` or `versions.py` parses "v2.1"/"v2.2"/"v2.4" as numbers or assumes contiguity; the gap simply never enters the data.

## 3. `effective_at` vs. `recorded_at`

- `effective_at` (`DATE_ONLY`, normalized to `00:00:00 UTC` per Slice A's own convention) states *when the historical methodology transition actually happened*, per the authoritative RFC — a world/governance-time fact, fixed regardless of when this bootstrap runs.
- `recorded_at` states *when this bootstrap operation actually ran* — supplied by the caller via the required `recorded_at` keyword argument, never defaulted, never derived from `effective_at`, and never backdated to 2026-09-17/2026-09-23. The ledger did not exist as data before this bootstrap ran, so the engine cannot have "recorded" these versions any earlier than that moment — exactly the same lesson already applied to `Position`'s own backfill semantics in the Portfolio Snapshot work.
- No clock/time-injection abstraction exists elsewhere in this codebase, so a single explicit `recorded_at` argument is used rather than inventing one. This keeps tests fully deterministic (`tests/methodology/test_bootstrap.py` uses a fixed `BOOTSTRAP_TIME` constant throughout).

## 4. Bootstrap API

```python
def bootstrap_methodology_versions(
    repository: MethodologyVersionRepository, *, recorded_at: dt.datetime,
) -> tuple[MethodologyVersion, ...]: ...
```

No import-time side effects: nothing runs merely because `investment_engine.methodology` is imported. No hidden global repository or singleton exists anywhere in this package. A caller must construct its own `MethodologyVersionRepository` and pass it in explicitly; the package remains fully usable with an empty repository in every other context (exactly as `tests/methodology/test_versions.py`'s 39 Slice A tests continue to do, unchanged).

Insertion goes through the ordinary `repository.add()` call for each of the three records, in lineage order — `add()` is never bypassed, so every Slice A invariant (unique identity, single root, existing predecessor, tail-only extension) is exercised naturally by this bootstrap, not re-implemented or special-cased for it.

## 5. Idempotency / conflict behavior (corrected: a valid prefix is completed, never rewritten)

The expected lineage (`v2.1` → `v2.2` → `v2.4`) is treated as an ordered sequence. Whatever already exists is compared against it **as a prefix**, entry by entry, on the historically authoritative fields only (`methodology_version`, `previous_version`, `effective_at`, `effective_at_precision`, `adoption_rfc_ref`) — `recorded_at` is deliberately excluded from this comparison, since it correctly differs between separate bootstrap calls and must never be required to match, let alone be rewritten, on an already-stored row. Four outcomes:

1. **Empty repository** → all three records are inserted (in lineage order) using the supplied `recorded_at`, and returned.
2. **Exact complete lineage already present** → a no-op. No `add()` call is made at all; the already-stored records, with their own original `recorded_at` untouched, are returned exactly as they are.
3. **Exact valid prefix already present** (only `v2.1`, or `v2.1` → `v2.2`) → the existing rows are left completely alone — never re-added, never touched, their original `recorded_at` preserved — and only the missing rows are appended, through the ordinary `add()` API, using *this* call's supplied `recorded_at`.
4. **Anything else** — an existing record's fields disagree with what is expected at that chain position, an unexpected record occupies a position in the lineage, or the existing lineage is longer than the three expected records — raises `ValueError`, with **no writes performed at all**. The entire existing lineage (up to the length actually present) is validated against the expected sequence before any `add()` call is attempted, specifically so a detected conflict never leaves the repository partially modified.

**One structural note, found while implementing the corrected behavior:** a "wrong `previous_version` already stored" conflict is only actually constructible at the root position (a second record with `previous_version = None` is rejected by Slice A's own single-root invariant before this function is ever involved). Beyond the root, Slice A's tail-only-extension invariant means the *only* record that could ever have been legally added at a given chain position already has the correct `previous_version` for that position — a wrong-predecessor conflict there is structurally impossible to construct through the ordinary `add()` API, not merely untested. The constructible "wrong content at a chain position" conflict beyond the root is instead: the right position, right predecessor, but an unexpected identity or mismatched field value — both are covered by tests (§7).

**Boundary case:** if the stored lineage is *longer* than the three expected records (e.g. a real future `methodology_v2.5` already chained after `v2.4`), this is treated as out of this bootstrap's scope and rejected as a conflict, rather than silently accepted as "our three are already a satisfied sub-prefix." Nothing in the current codebase can produce such a state, and handling it would add speculative generality with no present need — this boundary is documented, not silently assumed away.

## 6. RFC references

Each `adoption_rfc_ref` is the file path of the one RFC whose approval established that specific top-level version — never a tuple, never a "supporting RFC" that merely influenced it (per `docs/METHODOLOGY_VERSIONS_DESIGN.md` §2/§3's own naming rationale for `adoption_rfc_ref`). No RFC content is parsed anywhere; the three paths are hardcoded plain strings in `bootstrap.py`'s own `_ADOPTED_LINEAGE` data, verified by direct human/agent inspection of each RFC's own header before being written down — not read from disk at runtime, and no filesystem existence check is performed at construction or storage time (no existing repository convention requires one for any other RFC-path-citing field in this codebase either).

## 7. Tests

25 tests, `tests/methodology/test_bootstrap.py`:

| Category | Count |
|---|---|
| Historical contents (exact lineage produced, root/chain correctness, `v2.3` absent) | 4 |
| Dates/precision (each of the three effective dates matches its RFC, `DATE_ONLY` precision, midnight-UTC normalization) | 4 |
| `recorded_at` semantics (uses supplied timestamp, never equals the historical `effective_at`, naive `recorded_at` rejected, differs correctly across separate calls) | 4 |
| RFC provenance (each `adoption_rfc_ref` matches its correct RFC) | 3 |
| Idempotency/prefix-completion/conflict — empty bootstrap; repeated bootstrap is a no-op; repeated bootstrap preserves original `recorded_at`; no duplication across repeated calls; a valid `v2.1`-only prefix is completed correctly (existing row untouched, only missing rows get the new `recorded_at`); a valid `v2.1`→`v2.2` prefix is completed correctly; conflicting unrelated history fails without mutation; a conflicting field value on an otherwise-matching row fails without mutation; an unexpected record at a non-root chain position fails without mutation; a lineage longer than expected fails without mutation | 10 |

Plus all 39 pre-existing Slice A tests (`tests/methodology/test_versions.py`), run unchanged — none was modified, since nothing about Slice A's own schema or repository behavior needed to change for this slice.

## 8. Results

```
tests.methodology (versions + bootstrap): Ran 64 tests — OK
full suite:                               Ran 1387 tests — OK   (1362 pre-existing + 25 new)
```

## 9. Canonical contradiction check

None found during implementation. No canonical document (`ENGINE_SPEC.md`, `target_architecture.md`, `data_model.md`, `IMPLEMENTATION_PLAN.md`, `docs/METHODOLOGY_VERSIONS_DESIGN.md`) is modified by this slice.

## 10. Remaining deferrals (unchanged from the design)

`active()`/`active_as_of()`/any historical-replay/operational-replay-as-of query; `methodology_trials` persistence; a correction/supersession mechanism for an already-stored record; automatic methodology promotion; RFC parsing or filesystem-driven RFC discovery; schema migrations for any existing artifact; foreign keys from any existing `methodology_version: str` field; `AnalysisTask`; comparative cognition; portfolio logic; any generic governance infrastructure. None has a real caller or a real need yet.
