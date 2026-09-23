# Methodology Versions — Slice B Checkpoint (historical bootstrap)

**Status: Slice B implemented and tested.** Branch `methodology-versions/design`, Slice A commit `9baa219`. Builds on `docs/METHODOLOGY_VERSIONS_DESIGN.md` (finalized) and `docs/METHODOLOGY_VERSIONS_SLICE_A_CHECKPOINT.md` without redesigning either — this checkpoint documents only the bootstrap operation added in this slice.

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

## 5. Idempotency / conflict behavior, and the tradeoff considered

Three outcomes, by design:

1. **Empty repository** → all three records are inserted (in lineage order) and returned.
2. **Repository already contains exactly these three records, with matching `previous_version`/`effective_at`/`effective_at_precision`/`adoption_rfc_ref`** (i.e., a prior bootstrap already ran) → no-op. Nothing is re-added, nothing is duplicated, and the *original* stored records — including their original `recorded_at` — are returned unchanged. `recorded_at` is deliberately excluded from this match check, since it correctly differs between two real bootstrap calls made at different times; treating it as a required match would make the "already bootstrapped, do nothing" case impossible to ever satisfy.
3. **Anything else non-empty** — a genuinely different history, or an incomplete/partial subset of this lineage (e.g., only `methodology_v2.1` present) — raises `ValueError` immediately. Nothing is added, rewritten, or reconciled.

**Tradeoff considered and rejected:** auto-completing a partial-but-consistent prefix (e.g., adding the missing `v2.2`/`v2.4` if only a correct `v2.1` is already present) was considered and deliberately rejected. In real usage this bootstrap is called once, near the start of the application's life, as a single operation; a partial state can only arise from an earlier, incomplete run (e.g., a prior call that failed partway through `add()`), which is itself a signal something already went wrong and deserves a human look rather than an automatic "finish the job" continuation. Building that continuation logic would also be the first piece of exactly the general migration/reconciliation framework this slice is explicitly not meant to build. The simpler three-way split above was chosen instead, and is fully covered by `BootstrapIdempotencyTests` (`tests/methodology/test_bootstrap.py`), including the partial-prefix case specifically.

## 6. RFC references

Each `adoption_rfc_ref` is the file path of the one RFC whose approval established that specific top-level version — never a tuple, never a "supporting RFC" that merely influenced it (per `docs/METHODOLOGY_VERSIONS_DESIGN.md` §2/§3's own naming rationale for `adoption_rfc_ref`). No RFC content is parsed anywhere; the three paths are hardcoded plain strings in `bootstrap.py`'s own `_ADOPTED_LINEAGE` data, verified by direct human/agent inspection of each RFC's own header before being written down — not read from disk at runtime, and no filesystem existence check is performed at construction or storage time (no existing repository convention requires one for any other RFC-path-citing field in this codebase either).

## 7. Tests

20 new tests, `tests/methodology/test_bootstrap.py`:

| Category | Count |
|---|---|
| Historical contents (exact lineage produced, root/chain correctness, `v2.3` absent) | 4 |
| Dates/precision (each of the three effective dates matches its RFC, `DATE_ONLY` precision, midnight-UTC normalization) | 4 |
| `recorded_at` semantics (uses supplied timestamp, never equals the historical `effective_at`, naive `recorded_at` rejected, differs correctly across separate calls) | 4 |
| RFC provenance (each `adoption_rfc_ref` matches its correct RFC) | 3 |
| Idempotency/conflict (repeated call is a no-op and preserves original `recorded_at`, no duplication across 3 repeated calls, partial-prefix conflict rejected, unrelated-history conflict rejected, matching-shape-but-wrong-field conflict rejected) | 5 |

Plus all 39 pre-existing Slice A tests (`tests/methodology/test_versions.py`), run unchanged — none was modified, since nothing about Slice A's own schema or repository behavior needed to change for this slice.

## 8. Results

```
tests.methodology (versions + bootstrap): Ran 59 tests — OK
full suite:                               Ran 1382 tests — OK   (1362 pre-existing + 20 new)
```

## 9. Canonical contradiction check

None found during implementation. No canonical document (`ENGINE_SPEC.md`, `target_architecture.md`, `data_model.md`, `IMPLEMENTATION_PLAN.md`, `docs/METHODOLOGY_VERSIONS_DESIGN.md`) is modified by this slice.

## 10. Remaining deferrals (unchanged from the design)

`active()`/`active_as_of()`/any historical-replay/operational-replay-as-of query; `methodology_trials` persistence; a correction/supersession mechanism for an already-stored record; automatic methodology promotion; RFC parsing or filesystem-driven RFC discovery; schema migrations for any existing artifact; foreign keys from any existing `methodology_version: str` field; `AnalysisTask`; comparative cognition; portfolio logic; any generic governance infrastructure. None has a real caller or a real need yet.
