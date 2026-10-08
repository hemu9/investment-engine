# ThesisVersion Selection — Design Decision (Design Only)

**Status:** Design decision. No production code, migration, or schema exists yet. This
document does not implement Slice C and does not modify canonical Thesis Watch methodology
(`docs/ENGINE_SPEC.md` §46/§46.1).

**Implementation status (reconciled 2026-10-08, S0a):** implemented in `src/investment_engine/thesis_watch/head_selection.py` (commit `944b39e`) and `thesis_watch/caller_integration.py` (commit `bc517c2`), merged to `master` in `8b1473e` (2026-09-24). The status sentence above is preserved unchanged as this document's state when it was written.

**Problem:** Thesis Watch (Slices A+B, merged) can evaluate `ThesisVersion + qualified signal
→ ThesisWatchEvaluation` for a specific, already-identified `ThesisVersion`. Slice C (caller
integration with `discovery_engine.py`'s `PROMOTED`-candidate moment,
`docs/THESIS_WATCH_EVALUATION_DESIGN.md` §14) was marked **BLOCKED** because no selection rule
existed for "which `ThesisVersion`(s) should receive a newly promoted `ChangeCandidate`." This
document resolves that question by direct inspection of the real code, not by assumption.

**V1 terminology clarification (added alongside Slice C implementation — see the implementation's
own commit for the exact trigger): every mention of "current head"/"eligible version" below means
exactly one thing, and this document is renamed throughout to say so precisely.**

```text
CURRENT STRUCTURAL HEAD  -- derivable today (§4): a ThesisVersion not referenced as any
                            other PIT-eligible ThesisVersion's own previous_thesis_version_id.
                            A purely graph-structural fact.

OPEN / LIVE THESIS       -- NOT derivable today (§5): whether a lineage is still being
                            actively researched, as opposed to abandoned, invalidated, or
                            quietly superseded by an unrelated replacement lineage. No field
                            anywhere records this.
```

**Thesis Watch V1's caller-selection rule is explicitly and only the first of these:** *all
PIT-valid structural heads of all matching thesis lineages for the relevant company/security.*
It does **not** claim, imply, or attempt to determine that a returned head is semantically
"open" or "live" — it is a deliberately limited V1 rule, adopted precisely because the schema
can support the first claim honestly and cannot support the second at all. The proposed API is
renamed `select_current_thesis_heads` (from an earlier draft's `select_eligible_thesis_versions`)
specifically so its name cannot be misread as having resolved openness/liveness — "eligible"
invited exactly that misreading; "current...head" states only the structural fact that is
actually computed. No `is_active`/`is_open`/`closed_at`/abandonment/authoritative-head/
single-head field or constraint is introduced by this document or its implementation — if real
operation later shows obsolete structural heads create material re-evaluation noise, that is
evidence for a separate lifecycle methodology/design change, not something to pre-empt here.

## 1. Existing repository facts inspected

Read directly (current code, not assumed from docs):

- `src/investment_engine/thesis/thesis_version.py` — `ThesisVersion`, `ThesisVersionRepository`,
  `InMemoryThesisVersionRepository` (full file, including its own module docstring's deliberate
  non-goals list).
- `src/investment_engine/decision/human_decision.py` — `HumanDecision`,
  `InMemoryHumanDecisionRepository` — the one real, shipped consumer of a "current thesis
  version" concept.
- `src/investment_engine/decision/thesis_comparison.py` — the deterministic diff assembly that
  reads `HumanDecision.current_thesis_version_id`/`previous_thesis_version_id`.
- `src/investment_engine/point_in_time/temporal.py` — `AsOfMode`, `timestamp_for_mode`,
  `resolve_current_per_key`, `resolve_current_state_per_key` (the engine's existing PIT/replay
  machinery, and specifically its "select-then-resolve, never resolve-then-select" corrected
  discipline, round 4).
- `src/investment_engine/change_discovery/change_candidate.py` — `ChangeCandidate`'s
  `company_id`/`security_id` fields (the typed path a future Slice C caller would start from).
- `docs/PHASE_9_THESIS_OBJECT_DESIGN.md`, `docs/PHASE_9_THESIS_OBJECT_SLICE_1_CHECKPOINT.md`,
  `docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md` — the canonical design history, including
  Slice 2's own explicitly unresolved fork policy question (§8 of that checkpoint).
- `tests/thesis/test_thesis_version.py` — every existing versioning-chain test, including
  `test_two_versions_may_share_the_same_previous_version` (the fork case).
- `docs/ENGINE_SPEC.md` — grepped for "current thesis"/"thesis lineage"/"multiple thesis"/"one
  thesis per"/"per company": **zero results**. §39 (Thesis Object) states no cardinality
  constraint between a company and its thesis lineage(s) at all.
- Two empirical checks run directly against the real, shipped code (not merely read) to settle
  what the code actually permits rather than what a docstring claims — see §3 and §6.

### 1.1 The one existing "current thesis" precedent, and what it actually shows

`HumanDecision.current_thesis_version_id: str` (required) is the **only** place the word
"current" appears attached to a `ThesisVersion` anywhere in shipped code. Its own repository
(`InMemoryHumanDecisionRepository.add()`) validates only: the referenced version **exists**,
**matches company/security**, and **point-in-time precedes** the decision. It does **not**
check that `current_thesis_version_id` is the lineage's structural tail, or that no later
version exists. `HumanDecision`'s own docstring is explicit that a human "may legitimately
compare against an earlier point in the thesis's history, not only the most recent prior
version" for `previous_thesis_version_id` — the same principle extends to
`current_thesis_version_id` itself: nothing anywhere enforces that it is any particular
structurally-privileged version.

**This is decisive evidence, not a stylistic footnote: the one real, shipped consumer of
"current" treats it as a human-supplied, per-use judgment, never as a repository-derivable
property.** Any design that tries to make the repository unilaterally decide "the" current
version would be inventing a stronger, more automatic concept than anything that exists in this
codebase today, for a component (`HumanDecision`) that deliberately chose not to need one.

## 2. Unit of continuity

A version lineage is identified by `thesis_id` — an opaque, caller-supplied string with **no
required relationship to `company_id`** (verified: `thesis_id` and `company_id` are validated
completely independently in `_validate_thesis_version_invariants`; nothing cross-checks them).
`ThesisVersion.thesis_id` is not derived from `company_id`/`security_id`, is not generated by
the repository, and carries no methodology-mandated shape (unlike, say, `methodology_version`,
which is at least documented as denoting a top-level lineage).

**A lineage is "one thesis evolving through time" — nothing more, nothing about "the" company's
thesis.** A company may have zero, one, or many independent lineages; a lineage may reference
any company/security combination its own root version asserts. This is confirmed empirically in
§3, not merely inferred from the absence of a counter-check.

## 3. Multiple simultaneous theses per company: legitimate, verified empirically

Ran directly against the real `InMemoryThesisVersionRepository`/`ThesisVersion` classes (not
merely read): constructed two independent root `ThesisVersion`s (`previous_thesis_version_id
= None`), different `thesis_id`s, the **same** `company_id`. Both `add()` calls succeeded with
no error. `for_company(company_id)` returned both, un-grouped by lineage.

```text
t1.company_id = COMPANY-1, t1.thesis_id = THESIS-A-V1
t2.company_id = COMPANY-1, t2.thesis_id = THESIS-B-V1
for_company("COMPANY-1") -> 2 results
```

**Conclusion: two (or more) independent, simultaneous thesis lineages about the same company are
structurally legitimate today.** A selection design that collapses a company down to "its one
current thesis" would be inventing a constraint the schema does not have and no canonical
document requires — exactly what this task's own instructions warn against.

## 4. Current head: mechanically derivable as a *set*, verified empirically

Investigated whether "no other stored version references this one as its own
`previous_thesis_version_id`" gives a valid, well-defined notion of "head." The schema gives
this predicate real teeth: `add()` already guarantees (i) a `previous_thesis_version_id`, when
present, resolves to a real, already-stored version, (ii) that predecessor shares the same
`thesis_id`, and (iii) point-in-time ordering holds. So "not referenced as anyone's predecessor"
is a sound, well-defined structural fact about the stored graph — not a guess.

**It does not, by itself, produce a single answer.** Two versions may legitimately share a
predecessor (§6), and independent lineages (§3) each contribute their own tip. So this predicate
correctly produces a **set** of zero, one, or many versions — never forces a single winner, and
must not be made to (see §7/§9's explicit rejection of timestamp/version-number/insertion-order
tie-breaking).

## 5. "Open"/"live" cannot be derived — the schema has no lifecycle vocabulary

Checked explicitly, per the task's own instruction not to conflate "latest version" with "open
thesis": there is **no field anywhere** on `ThesisVersion` recording whether a lineage is still
being actively researched, has been closed, invalidated, abandoned, or superseded by an
unrelated replacement lineage. `thesis_version.py`'s own module docstring confirms this is
deliberate: "Deliberately NOT introduced: ... active/closed thesis state." `HumanDecision`
reviewing a `ThesisVersion` does not mark it closed, superseded, or anything else on the
`ThesisVersion` side — a `HumanDecision` is its own independent, append-only record; nothing
about creating one mutates or annotates the thesis it reviewed.

**Consequence: a structural "tip" (§4) and a genuinely "open, still-worth-watching" thesis are
two different concepts, and only the first is derivable from existing fields.** A company that
started a thesis two years ago, made no further decisions, and simply moved on has no
distinguishing mark from a company whose single-version thesis is still actively followed —
both present as one structural tip with no way to tell them apart. This is the actual gap this
document must decide how to handle (§9's conclusion).

## 6. Fork semantics — analyzed and verified empirically

Constructed directly against the real repository: one root version, then two children (`V2A`,
`V2B`) both citing the root as `previous_thesis_version_id`, same `thesis_id`. Both `add()` calls
succeeded.

```text
for_thesis("TV-1") -> [TV-1, TV-2A, TV-2B]
"not referenced as predecessor" tips -> {TV-2A, TV-2B}
```

**Both branches are, structurally, equally valid current heads. Nothing in the existing schema
resolves which branch is "authoritative"; both are the same rank.** This exactly matches
`docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md` §8's own prediction: "a future phase (most
plausibly Decision Discipline or Thesis Watch...) should resolve this explicitly if the answer
turns out to matter, rather than this slice guessing." This document is that resolution: **do
not pick one branch** (§9) — timestamp, version-number, and insertion-order tie-breaking are all
explicitly rejected per the task's own instruction, and nothing in the schema provides any other
principled basis for choosing. Treating a fork's branches as independently eligible (not as an
error, and not as something to arbitrate) is the only option that requires no invented rule.

## 7. Cardinality: represented as a plain set, no distinguished "AMBIGUOUS" state

Given §3 (multiple lineages) and §6 (forks within one lineage) both legitimately produce more
than one structural tip for the same company/security scope, the natural representation of
"eligible current `ThesisVersion`s for company X at time T" is a **tuple of zero, one, or many
real `ThesisVersion` objects** — not a single `Optional[ThesisVersion]`, and not a distinguished
"AMBIGUOUS" sentinel. A multi-element result is not an error condition under the policy this
document adopts (§9): it is the correct, honest answer that more than one branch is structurally
current, and Thesis Watch's own per-`(thesis_version_id, signal_type, signal_id)` idempotency
already treats every `ThesisVersion` as independently, separately evaluable (no assumption
anywhere in Slices A/B that there is only ever one relevant version per company). No new
"invalid lineage" state is introduced, because nothing about a legitimate fork or a legitimate
second lineage is actually invalid against this schema.

## 8. Company scoping — exact typed path, no fuzzy matching

`ChangeCandidate.company_id: str` (required) and `ChangeCandidate.security_id: str` (required,
non-`Optional` — confirmed in `change_candidate.py`) give an exact starting point. The typed
path a future Slice C caller would use:

```text
candidate.company_id
    -> ThesisVersionRepository.for_company(candidate.company_id)   # existing method, no change
    -> filter: thesis.security_id is None OR thesis.security_id == candidate.security_id
       (the same Optional-tolerant match convention thesis_version.py's own
       _require_matching_entity already uses everywhere else a ThesisVersion's
       Optional security_id is compared against a required one)
    -> filter: PIT-eligible at the caller's chosen `as_of`/mode (§9)
    -> filter: not referenced as any OTHER eligible version's own previous_thesis_version_id (§4)
    -> the eligible set (§7)
```

Every step uses an existing field and an existing matching convention already established
elsewhere in this codebase. No semantic inference, no fuzzy company/security matching.

## 9. Point-in-time correctness

`ThesisVersion` has no `publicly_available_at` field — like every other Phase 5-9 record, it
uses `as_of_time` for that role and `recorded_at` for system-time, matching the convention every
existing `ThesisVersion`-referencing repository (`InMemoryThesisVersionRepository.add()` itself,
`InMemoryHumanDecisionRepository.add()`) already applies via
`require_dependent_not_before_dependency`'s named parameters. **Verified, not assumed: the
generic `point_in_time.temporal.timestamp_for_mode()`/`resolve_current_per_key()` helpers cannot
be called directly on a `ThesisVersion`** — `timestamp_for_mode` accesses `record.publicly_available_at`
literally, an attribute `ThesisVersion` does not have (confirmed against the `TemporalRecord`
Protocol and every real Phase 5-9 repository, none of which calls these generic functions on
their own objects either; they all hand-roll the same `as_of_time`/`recorded_at` substitution
`require_dependent_not_before_dependency` uses instead). This is not a defect introduced here —
it is the same, already-accepted shape difference these later-phase records have always had.

**The correct, existing-convention-consistent PIT rule, reusing `AsOfMode`'s own vocabulary
without calling functions that don't fit this record's shape:**

```text
timestamp(t, RESEARCH_AS_OF)           = t.as_of_time
timestamp(t, OPERATIONAL_REPLAY_AS_OF) = t.recorded_at
```

**Selection at T must filter to PIT-eligible versions FIRST, then compute tip-status only within
that filtered set** — mirroring `resolve_current_state_per_key`'s own round-4 correction
("select-then-resolve, not resolve-then-select": a group that isn't going to be selected must
never be allowed to raise or otherwise influence the answer). Concretely: a version whose
`timestamp(t, mode) > T` is excluded from consideration entirely, including from the
"referenced as predecessor" computation — so a version recorded after T can never retroactively
make an earlier version look "superseded" at an earlier replay time T, and a version not yet
knowable at T never appears as a false eligible tip either. This directly satisfies both
requirements the task poses: a too-late version cannot participate, and a later supersession
cannot leak backward into an earlier replay.

No new temporal model, no new helper reused incorrectly — `AsOfMode`'s two-mode vocabulary is
reused conceptually; the two-line field mapping above is written locally, exactly mirroring how
every existing Phase 5-9 repository already substitutes `as_of_time`/`recorded_at` for the
generic Protocol's `publicly_available_at`/`recorded_at` names.

## 10. Proposed selection contract (design only — not implemented in this task)

```python
def select_current_thesis_heads(
    thesis_versions: ThesisVersionRepository,
    *,
    company_id: str,
    security_id: Optional[str],
    as_of: dt.datetime,
    mode: AsOfMode,
) -> tuple[ThesisVersion, ...]:
    """Every ThesisVersion that is (a) for the given company (exact) and
    security (Optional-tolerant, §8), (b) knowable to the engine at
    `as_of` under `mode` (§9), and (c) not referenced as any OTHER
    version satisfying (a)+(b)'s own previous_thesis_version_id (§4) --
    i.e. a structural lineage tip within the PIT-eligible view.

    Returns 0, 1, or N versions. N > 1 is not an error (§6/§7): it
    means multiple independent lineages and/or a fork are all
    structurally current for this company/security at this time.
    Deliberately does NOT filter for "open"/"still actively researched"
    (§5) -- no field exists to determine that, and this function does
    not invent one.
    """
```

**Intended eventual Slice C flow** (not implemented here):

```text
PROMOTED ChangeCandidate
  -> select_current_thesis_heads(company_id=candidate.company_id,
                                      security_id=candidate.security_id,
                                      as_of=<candidate's own detected_at/evaluation_as_of>,
                                      mode=OPERATIONAL_REPLAY_AS_OF)
  -> for each returned ThesisVersion, independently:
       record_change_candidate_evaluation(thesis_version, candidate, ...)
  -> each call persists its own ThesisWatchEvaluation, idempotent per
     (thesis_version_id, signal_type, signal_id) -- already true today
     with zero changes to Slices A/B
```

Eligibility here never depends on portfolio ownership, weight, opportunity cost, expected
return, or `BUY`/`SELL`/`HOLD` state (per the task's own explicit instruction) — the selection
function above takes no portfolio input of any kind, only `ThesisVersionRepository` and the
candidate's own company/security/time.

## 11. Comparison of approaches

- **A — derive tip(s) entirely from existing immutable lineage.** What §4/§9 already establish.
  Zero schema change. Correctly produces a set, not a single answer.
- **B — introduce a future single-head/no-fork invariant.** Would require rejecting the
  already-shipped, already-tested fork case (`test_two_versions_may_share_the_same_previous_version`)
  or grandfathering it awkwardly — a behavior/methodology change to an existing, tested
  component, not a Thesis Watch design decision to make unilaterally. Rejected for this task;
  not ruled out forever, but not "smallest."
- **C — add explicit thesis lifecycle/open-closed state.** The only approach that actually
  answers §5's open/live question rather than sidestepping it. Real schema addition (a new field
  on `ThesisVersion`, or a new small record type) — exactly what the task instructs not to add
  "unless a later approved design explicitly requires one." Recorded as the natural richer
  alternative if evaluating every structural tip (approach D) proves too noisy in practice
  (§13), matching this project's own established pattern for handling a known, non-blocking
  limitation (the identical structure used for the RFC's own OCCURRED-frequency concern and for
  `ChangeCandidate.detected_at`'s system-time gap).
- **D — allow multiple current heads; evaluate all qualifying versions.** What §6/§7 already
  conclude is the only option requiring no invented tie-break rule. Zero schema change.
- **E — combine only where necessary.** Adopted, in the minimal sense: **A + D** is sufficient
  and is what this document recommends (§13); **C** is not combined in now, since nothing found
  in this inspection makes it *necessary* rather than merely nice-to-have.

Consistent with "prefer deriving correct behavior from existing state over adding schema" and
with the explicit instruction not to avoid a *necessary* change merely to keep Slice C small:
**A+D was tested against that bar and found sufficient** (§13) — the noise cost of evaluating
every structural tip is bounded and non-authoritative (§13), not a correctness defect that
schema alone could fix.

## 12. Zero/one/many, restated against the adopted policy

```text
0 eligible versions  -> no thesis exists yet for this company/security at this time; nothing to
                        evaluate (not an error).
1 eligible version   -> the ordinary case; evaluate it.
N eligible versions  -> multiple independent lineages and/or a fork; evaluate each independently
                        and persist N separate ThesisWatchEvaluations (already fully supported by
                        Slices A/B's own per-thesis_version_id idempotency, unchanged).
```

No distinguished "AMBIGUOUS/INVALID LINEAGE" state (§7) — every case above is a legitimate,
well-defined outcome under the adopted policy, never an error to raise or a state to special-case.

## 13. Required conclusion

```text
READY WITH EXISTING SCHEMA
```

`select_current_thesis_heads` (§10) is fully definable today, deterministically, from fields
that already exist: `ThesisVersionRepository.for_company()`, `ThesisVersion.security_id`,
`ThesisVersion.previous_thesis_version_id`, `ThesisVersion.as_of_time`/`recorded_at`. No new
field, no new repository method beyond the already-existing `for_company()`, no migration.

**What this conclusion deliberately does NOT claim:** it does not claim "open/live" eligibility
is derivable (§5 — it is not), only that *structural currentness* (§4) is derivable and
*sufficient to define a working, non-arbitrary selection rule* under the explicitly-adopted
policy of evaluating every structural tip rather than guessing which one is "the" real one.
The bounded cost of that choice — Thesis Watch may re-flag a long-abandoned lineage's tip for
reconsideration alongside a genuinely live one — is recorded here as a known, non-blocking
limitation (§14), in the same spirit and using the same disposition already established twice
elsewhere in this project (the RFC's own OCCURRED-frequency concern; `ChangeCandidate.detected_at`'s
documented PIT-guarantee weakness): not fixed preemptively, revisited via governance only if
real operational evidence shows it matters.

## 14. Slice C status

```text
READY
```

**Precise reason:** the sole blocker recorded in `docs/THESIS_WATCH_EVALUATION_DESIGN.md` §10/§14
was the absence of a justified `ThesisVersion` selection rule. §10-§13 above supply one, using
only existing schema and existing matching/PIT conventions, requiring no new field, no methodology
change, and no violation of any of this task's explicit constraints (no `is_active` field; no
single-head invariant; no evaluation of every historical version; no fuzzy matching). Slice C's
own implementation (wiring `select_current_thesis_heads` into `discovery_engine.py`'s
`PROMOTED`-candidate moment, per §10's intended flow) is **not done in this task** — this
document only removes the design blocker that was preventing it from starting.

**Known, non-blocking limitation carried forward (not a reason to keep Slice C blocked):** no
field distinguishes an "open" thesis lineage from an abandoned one (§5); the adopted policy
(§11 approach D) evaluates every structural tip regardless. If real operational volume later
shows this produces too much noise, the smallest addition to reconsider is approach C (§11) —
a single lifecycle field or a compact companion record — resolved through this project's own
governance/RFC process, not invented preemptively here.

## Explicitly not implemented in this document

Caller integration; any new `ThesisVersion` field; any repository change (Slice A's/§10's
`select_current_thesis_heads` is proposed, not implemented, and needs no repository method
beyond the already-existing `for_company()`); migrations; event-bus infrastructure; Attention;
`AnalysisTask`; portfolio logic; automatic thesis creation; automatic trading;
`discovery_engine.py` changes.
