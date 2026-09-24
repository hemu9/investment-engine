# `methodology_versions` Persistence — Design Checkpoint (finalized)

**Status: DESIGN FINALIZED. Still design-only — no production code or schema is implemented by this checkpoint.** `docs/data_model.md` §6/§10.6 was corrected as part of this finalization pass (a stale field-expectation fix, not a new schema authorization — see §12).

**Branch:** `methodology-versions/design`, based on `master` at `c5b43ed` (the merged `methodology_v2.4` architecture redesign — reconciliation, governance RFC, and the Slice 1/Slice 2 canonical-doc updates to `ENGINE_SPEC.md`, `target_architecture.md`, `data_model.md`, `IMPLEMENTATION_PLAN.md`).

**Revision note (finalization pass):** the initial checkpoint proposed `effective_at: dt.datetime` (always populated) and `approving_rfc_ref`. Human review corrected two things: (1) `UNKNOWN` precision must not force a fabricated datetime — `effective_at` is now `Optional[datetime]`, `None` exactly when precision is `UNKNOWN`; (2) the field is renamed `adoption_rfc_ref` to state precisely what it identifies — the RFC whose approval established the top-level methodology version, not any RFC that merely influenced it. The predecessor-chain wording was also tightened to state explicitly that `methodology_v2.3`'s absence is a skipped label, never a chain gap. All of §3, §6, §7, §8, and §12 below reflect these corrections; nothing else in the original checkpoint's reasoning changed.

**Why this component, why now:** `docs/IMPLEMENTATION_PLAN.md` §10.5 (added in the prior slice) recommends `methodology_versions` persistence as the next design slice, re-derived independently of `docs/ARCHITECTURE_V2_4_RECONCILIATION.md`'s own earlier, provisional guess (`AnalysisTask`) — see that section for the full rationale. This checkpoint re-verifies that recommendation against a fresh, direct inspection of the repository (not merely inherited) before proposing a design.

**Classification (re-confirmed, not assumed):** **FEATURE EVOLUTION** under `ENGINE_SPEC.md` §82.7. This persists governance history that has already been decided by approved Method Change RFC; it invents no investment methodology, and it fits entirely within the Governance domain's existing boundaries. **No new Method Change RFC is required** for this design or its eventual implementation.

---

## 1. What was inspected

- `docs/ENGINE_SPEC.md` §64 (Methodology versioning), §65 (Method Change RFC template), §67 (core tables), §82 (V2.4 addendum, re-read in full for its own methodology-version-transition text).
- `docs/data_model.md` §6 (the `methodology_versions` entity-inventory row) and §10.5 (the methodology-version-vs-schema-version independence rule added in the prior slice).
- `docs/IMPLEMENTATION_PLAN.md` §10.2, §10.4, §10.5, §13.
- All four `docs/METHOD_CHANGE_RFC_*.md` files, read for their exact header conventions, approval-date fields, and cross-references to `methodology_versions`/`methodology_versions` table.
- Every `methodology_version` field definition and assignment across `src/investment_engine/` (36 occurrences across 13+ files — `research/*`, `repricing/repricing_engine.py`, and others) via direct grep, to confirm its current type and usage.
- `src/investment_engine/_immutable.py` (the one shared cross-module helper in this codebase) — confirmed it is a narrow config-freezing utility for arbitrary nested dict/list parameters (used by `external_components`), not a dataclass base; there is no shared base class for domain records anywhere in this codebase, so this design follows the same bare-`@dataclass(frozen=True)`-plus-repository convention as every other module.
- `src/investment_engine/point_in_time/temporal.py` in full (already read this session) — `AsOfMode`, `resolve_current_per_key`/`resolve_current_state_per_key`, `_pick_unambiguous_winner`, `AmbiguousRevisionError`, `require_dependent_not_before_dependency` — the existing PIT/tie-rejection mechanism this design reuses rather than reinventing.
- Repository/storage patterns across `portfolio/snapshot.py`, `counterfactuals/ledger.py`, `reference_class/specification.py`, and `research_timing/rejected_idea_audit.py` — confirmed the universal conventions: frozen dataclass, `__post_init__` validation shared with a repository `add()` re-validation, append-only (no update method anywhere in this codebase), permanent-id duplicate rejection, and — specifically from `portfolio/snapshot.py` and `thesis/thesis_version.py` — the explicit precedent of **not** building a "current"/"latest" resolver merely because one can be imagined (`all_snapshots()`/`for_thesis()` return everything, sorted, and let the caller decide).
- `docs/migration_plan.md` — confirmed there is no formal migration convention in this repository ("There is no migration... reframes itself as a build sequencing plan"); nothing here needs one either.

---

## 2. Minimum semantic meaning of a `MethodologyVersion`

A `MethodologyVersion` record answers exactly one question: **"which top-level investment-methodology version governed the engine as of some moment, and what superseded it?"** It is a JUDGMENT-category, RFC-approved governance fact (`data_model.md` §6's own existing row already tags it this way), not a research/evidence object, not a schema-version record, and not a stand-in for the RFC documents themselves.

**A critical distinction found during inspection, not assumed beforehand:** not every approved Method Change RFC changes the top-level `methodology_vX.Y` identifier. Of the four existing RFCs, only three actually bump it — `METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md` (→ `v2.1`), `METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md` (→ `v2.2`), and `METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md` (→ `v2.4`). The other two — `METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` (Revision 7, approved) and `METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` (Revision 3, still DRAFT) — operate *within* an already-active version (`v2.2`) and carry no `Approval date`/top-level-version-bump field at all (confirmed by direct grep: neither file has one). **Only an RFC that changes the top-level version string gets a `MethodologyVersion` row.** A phase-local RFC that adds detail within an active version does not, and this design does not attempt to represent those.

**These "supporting" RFCs remain documentary history, not structured data, unless a concrete consumer later requires structured linkage.** `METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` and `METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` both influence what `v2.2` means in practice without themselves creating a version — they are findable by any reader through the existing cross-references already present in `ENGINE_SPEC.md`/`data_model.md` prose, and through the `docs/` directory itself. No field on `MethodologyVersion` enumerates them, and none is added merely because a future reader might someday want a programmatic link between a version and every RFC that ever touched it — that would be exactly the "multi-RFC relation for hypothetical future use" this design declines to build (§3).

---

## 3. Proposed minimal schema

```python
@dataclass(frozen=True)
class MethodologyVersion:
    methodology_version: str        # identity, e.g. "methodology_v2.4"; permanent, never reused
    previous_version: Optional[str] # the immediately preceding ADOPTED methodology-version
                                     # record's own identity; None only for the root (first-ever
                                     # recorded) version -- see §6.4 for exact chain semantics

    effective_at: Optional[dt.datetime]          # when this version began governing
                                                  # (world/governance time); None iff UNKNOWN
    effective_at_precision: EffectiveAtPrecision # EXACT | DATE_ONLY | UNKNOWN -- see below and §7

    adoption_rfc_ref: str            # the file path of the RFC whose approval established THIS
                                      # top-level methodology version, e.g.
                                      # "docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md"

    recorded_at: dt.datetime         # when THIS repository persisted this record (system time)
```

**`effective_at`/`effective_at_precision` semantics, corrected per human review:**

```text
EXACT:      effective_at is required (non-None); the exact timestamp is asserted.
DATE_ONLY:  effective_at is required (non-None); only the calendar date is authoritative --
            the stored time-of-day component must never be used to order or break ties
            between two DATE_ONLY versions sharing the same date (see §7).
UNKNOWN:    effective_at is None. No sentinel timestamp is ever stored for UNKNOWN --
            fabricating one would misrepresent a genuinely unknown value as a known one,
            exactly the failure mode §3.3/§9.1's existing availability-envelope discipline
            already exists to prevent for market data, now applied here.
```

Fields considered and deliberately **excluded**, with reasoning:

- **`status` (DRAFT/PROPOSED/UNDER_REVIEW/APPROVED/ACTIVE/SUPERSEDED/REJECTED)** — excluded entirely. See §5.
- **`publicly_available_at`** — excluded. It is a market-information-availability concept (`RESEARCH_AS_OF`'s own leakage boundary) that does not apply to an internal governance decision approved directly by the user — there is no "diligent market participant" who could have learned about a methodology-version change independently of this engine's own governance record. **This was found to be a genuine imprecision in `data_model.md` §6's existing row and has been corrected as part of this finalization** (see §12).
- **`ingested_at`** — excluded. This record is directly authored (via RFC approval), never ingested from an external source, exactly like `decisions`/`human_labels`/`model_judgments` (`data_model.md` §6: "*(recorded_at only)*" for each of those). `ingested_at == recorded_at` would be true by construction for every real row, adding a field with no independent value. No concrete repository convention requires it here, so it is not added.
- **`approved_by`** — excluded for now. Every approval in this repository's history to date is "the user" (a single-user system per the still-open `IMPLEMENTATION_PLAN.md` ambiguity #12); a field with only one possible value asserts nothing. Additive if multi-user governance is ever introduced.
- **A tuple of `adoption_rfc_refs`** (to support "one methodology version may incorporate multiple approved RFCs") — considered and rejected. Every real transition to date is 1:1 (one top-level-version-bumping RFC per version). Building a many-to-many structure for a case that has never occurred, and that the anti-overengineering doctrine (§3.5; `ENGINE_SPEC.md` §82.8) explicitly warns against pre-building, is not justified. If a future methodology version genuinely needs to cite more than one adopting RFC, widening `adoption_rfc_ref: str` to `adoption_rfc_refs: tuple[str, ...]` is a purely additive schema change at that time, not a migration (see §9).

**Field-naming decision:** the field is named `adoption_rfc_ref`, not `approving_rfc_ref`. "Approving" could be read as covering any RFC that approved *something* touching this methodology version, including a supporting RFC like `METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` (approved, but never bumped the top-level version). `adoption_rfc_ref` states precisely what this field identifies: the one RFC whose approval **adopted** — i.e., established — this specific top-level `methodology_vX.Y`.

**Answer to the RFC-relationship question (§3 of the task):** all three options were evaluated directly against the evidence above. The correct combination is **(b) and (c) together**: RFC documents remain pure documentation/governance artifacts — nothing here parses an RFC, tracks its own status, or represents its content as data (`docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md`'s DRAFT status, for example, is never represented in this table at all, since it never became an active version) — but the `MethodologyVersion` record does carry a direct reference to its adoption RFC's file path, as a plain string, not a foreign key into any RFC-document table (none exists, and none is created by this design). Supporting RFCs that influence a version without creating it are not referenced at all (see §2).

---

## 4. Repository API

Evaluated against the exact four candidates the task names, plus the established house convention of "return everything, let the caller decide" (`portfolio/snapshot.py`'s `all_snapshots()`, `thesis/thesis_version.py`'s `for_thesis()`):

| Method | Included in v1? | Reasoning |
|---|---|---|
| `add(version: MethodologyVersion) -> None` | **Yes** | Universal convention; re-validates every local invariant (§6) plus the cross-record chain/ordering checks, exactly like every other repository's `add()`. |
| `get(methodology_version: str) -> Optional[MethodologyVersion]` | **Yes** | Exact, atemporal lookup by permanent identity — the same convention used everywhere else (`PortfolioSnapshotRepository.get()`, `DecisionCounterfactualRepository`'s exact lookups, etc.). |
| `all_versions() -> tuple[MethodologyVersion, ...]` | **Yes** | Returns every stored version, sorted by the `previous_version` chain (§6) — mirrors `all_snapshots()`'s "sort, never a current/latest resolution" precedent exactly. |
| `active()` / `active_as_of(t)` | **No, deferred** | Nothing in the current codebase programmatically looks up "the active methodology" — every one of the 36 existing `methodology_version: str` usages is caller-supplied. Building a query method before a real caller needs it is exactly the pattern `docs/IMPLEMENTATION_PLAN.md` §10.4's own closing line warns against ("never merely because this architecture can imagine using it later"). Unlike `PortfolioSnapshotRepository`'s "no current-position resolver" precedent (which was driven by a genuine *ambiguity* — cross-snapshot continuity was undecided), there is no comparable ambiguity here: the currently adopted methodology can be derived as the **unique tail of the adopted-version lineage** — the one row that is not any other row's `previous_version` — whenever a real caller needs it. Adding a dedicated `active()`/`active_as_of(t)` method later is a purely additive change, not a migration, whenever a real consumer exists. |

No repository API beyond these three is proposed. Nothing here builds an editing, correction, or promotion API. **The repository's own job is to enforce a single, coherent lineage — never to store which row is "active."** `add()` must reject anything that would create more than one root, more than one tail, or a branch (two rows both claiming the same `previous_version`) — see §6.4. Enforcing a single coherent lineage is what makes deriving "active" from the tail safe, later, without the repository ever having stored that fact itself.

---

## 5. Lifecycle states: none are needed

The task's own candidate list (DRAFT/PROPOSED/UNDER_REVIEW/APPROVED/ACTIVE/SUPERSEDED/REJECTED) was evaluated against what this table actually needs to represent, per §2's finding:

- **DRAFT / PROPOSED / UNDER_REVIEW / REJECTED** never reach this table at all. These are states an RFC *document* passes through (already represented by that document's own `**Status:**` line — e.g. `docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md`'s "DRAFT — NOT APPROVED"). A `MethodologyVersion` row is only ever created for a version that *actually became active* — by definition, every row in this table has already passed through and out of these four states before it exists at all. Storing a state field whose value is always "the RFC was approved" on every single row asserts nothing.
- **APPROVED** is likewise always true of every stored row (approval is the precondition for existing) and therefore carries no information as a per-row field.
- **ACTIVE / SUPERSEDED** were the one candidate pair genuinely worth designing against — and the codebase has already solved this exact problem once and documented the fix: `point_in_time/temporal.py`'s own module docstring records that an earlier version of that module computed "current" by **mutating** a supersession field on the previously-current row at insertion time, and that this was **wrong** under non-monotonic insertion order, corrected by *computing* current-ness fresh from the full version set on every query instead of storing a mutable status flag. Storing `ACTIVE`/`SUPERSEDED` as a field on `MethodologyVersion` would reintroduce exactly the anti-pattern this codebase already burned itself on and fixed. **No `status` field is proposed.** The currently adopted methodology is a derived property — the unique tail of the adopted-version lineage (§6.4) — computed only when a real caller eventually needs it, never a stored, flip-able flag.

**No state machine is built.** This is the direct, evidence-grounded answer to the task's own instruction to "be skeptical of unnecessary workflow states."

---

## 6. Invariants

1. **Immutable after storage.** Frozen dataclass; no update/replace method exists on the repository, matching every other module in this codebase.
2. **Version identity uniqueness.** `methodology_version` must be non-empty and unique; `add()` rejects a duplicate exactly like `PortfolioSnapshotRepository`'s duplicate-`portfolio_snapshot_id` rejection.
3. **The currently adopted methodology is derived, never stored** (§5). It is the unique tail of the adopted-version lineage — the one row that is not any other row's `previous_version`. This is well-defined by construction (§6.4 below) and requires no timestamp comparison at all, and no persisted status field, to answer "what is adopted right now."
4. **Predecessor-chain semantics (corrected wording).** Every persisted methodology version except the root references, via `previous_version`, the immediately preceding **ADOPTED** methodology-version record. **The chain is authoritative for methodology succession.** `add()` re-verifies the referenced predecessor is real and is, at the moment of insertion, the lineage's current tail (defense-in-depth, matching every other repository's referential-integrity re-check) — this rejects branches (two rows claiming the same predecessor) and rejects a second root (a second row with `previous_version = None`), giving exactly one linear lineage with exactly one tail, which is what makes invariant 3 well-defined. **Numeric version labels need not be contiguous.** The valid history is `methodology_v2.1 → methodology_v2.2 → methodology_v2.4`; `methodology_v2.3` never became active and therefore has no `MethodologyVersion` record at all. **The skipped label is not treated as a chain gap** — the chain only ever describes the relationship between records that actually exist; a label with no record simply never enters the chain in the first place, exactly as §5/§8 already establish it should not.
5. **`effective_at`/`recorded_at`, corrected.** `recorded_at` must be tz-aware (`require_timezone_aware`-style checking). `effective_at` must be tz-aware **when present**, and must be `None` exactly when `effective_at_precision = UNKNOWN` — never a sentinel timestamp (§3). No fixed ordering is required between `effective_at` and `recorded_at` when both are present — a version may be recorded proactively before it takes effect, or (as with every version bootstrapped by this design, §8) recorded well after the fact. This is a deliberate, evidence-based departure from `validate_temporal_fields`'s existing `ingested_at <= recorded_at` assumption, not an oversight — noted explicitly so it is not "fixed" by a future contributor who assumes it should match the ingestion-time convention.
6. **No retroactive rewriting.** Once stored, a row's fields never change. **Open limitation, not solved here:** because `methodology_version` is both the identity and a real, meaningful label, there is no clean "new row supersedes old under the same logical key" correction path if an already-recorded row's metadata (e.g., an `adoption_rfc_ref` typo) is later found wrong — unlike `metric_observations`' `claim_id` lineage mechanism. This is flagged as an open question (§13) rather than solved by inventing a correction mechanism no real need has yet demonstrated.
7. **Methodology version is independent of schema version** — already-established house doctrine (`ENGINE_SPEC.md` §64; `data_model.md` §10.5), restated here as a binding invariant on this table specifically: this table's own schema may itself be revised additively (a new field) without that implying any methodology version change, and adopting a new methodology version never requires a schema change to this or any other table.

---

## 7. Point-in-time semantics: reuse, and a limit on reuse

`ENGINE_SPEC.md` §82.10 and this task both direct against inventing a second temporal model. Direct inspection of `point_in_time/temporal.py` confirms `resolve_current_per_key`/`AsOfMode` is built around exactly two fixed timestamp dimensions (`publicly_available_at` for `RESEARCH_AS_OF`, `recorded_at` for `OPERATIONAL_REPLAY_AS_OF`) — neither of which is the field this design actually needs to order by (`effective_at`, a governance/world-time concept with no market-availability analogue, per §3).

**Finding: methodology-version history does not need the dual `RESEARCH_AS_OF`/`OPERATIONAL_REPLAY_AS_OF` split at all.** There is no backfill-divergence scenario for a governance decision the way there is for market information — a methodology's effective moment is not something an investor could "have known independently earlier." What genuinely is needed is a single question: **"which methodology governed as of timestamp T?"** — answered by resolving `effective_at <= T` and taking the qualifying version with the latest such `effective_at`, using the exact same latest-qualifying-timestamp-with-ambiguous-tie-rejection algorithm `resolve_current_per_key`/`_pick_unambiguous_winner` already implements, just keyed on a different field than either of the two predefined modes.

**A genuine finding from the real historical data forces a refinement, not an invention:** `methodology_v2.1` and `methodology_v2.2` were both approved on the same calendar date (2026-09-17), with no time-of-day recorded in either RFC. Naively applying `resolve_current_per_key`'s existing tie-rejection rule to two same-date `effective_at` values would incorrectly raise `AmbiguousRevisionError` — even though the *order* is not actually ambiguous (V2.2's own RFC text explicitly states it supersedes V2.1). This is exactly why invariant §6.4's `previous_version` chain, not `effective_at` comparison, is designed as the *authoritative* ordering/succession mechanism: the chain is asserted exactly, at construction time, by whoever records the version, and is never subject to timestamp-precision limits. `effective_at`/`effective_at_precision` (§3) remain useful only as approximate, honestly-labeled world-time context for a future "which version governed as of this arbitrary date T" query — never as the mechanism for resolving succession or the current tail. Tie-rejection on `effective_at` values should apply only when comparing two `EXACT`-precision timestamps; a `DATE_ONLY` tie (as with `v2.1`/`v2.2`) is expected, not an error, exactly mirroring how `docs/data_model.md`/§81.4's existing availability envelope already treats `BOUNDED`/`DATE_ONLY`/`UNKNOWN` as "never silently treated as an exact timestamp." A row with `effective_at_precision = UNKNOWN` (`effective_at = None`) simply has nothing to compare for this purpose at all — it is fully identified and ordered by the chain (§6.4) regardless, since the chain never depends on `effective_at` being present.

**Recommendation for the implementation slice (not decided here):** whether to (a) extend `AsOfMode` with a third, `effective_at`-keyed mode, or (b) implement a narrow, standalone `effective_at`-keyed resolution reusing `_pick_unambiguous_winner` directly without touching `AsOfMode` at all, is left open. Either reuses the existing tie-rejection algorithm; neither invents a second temporal model. This design only fixes that the **chain**, not raw timestamp comparison, must be authoritative for "what is active," given the real, confirmed same-date ambiguity in the historical data.

---

## 8. Bootstrap / history treatment

Three real methodology-version transitions exist in canonical text today; none exists as data. Bootstrapping must not fabricate precision that was never recorded:

| `methodology_version` | `previous_version` | `effective_at` | `effective_at_precision` | `adoption_rfc_ref` |
|---|---|---|---|---|
| `methodology_v2.1` | `None` (root) | 2026-09-17 | `DATE_ONLY` (no time-of-day stated in the source RFC) | `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md` |
| `methodology_v2.2` | `methodology_v2.1` | 2026-09-17 | `DATE_ONLY` (same calendar date as `v2.1`; order known only from the RFC's own "supersedes v2.1" text, not from timestamp comparison — see §7) | `docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md` |
| `methodology_v2.4` | `methodology_v2.2` | 2026-09-23 | `DATE_ONLY` (no time-of-day stated in the source RFC) | `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md` |

All three real transitions happen to have a known calendar date, so none of them exercises `UNKNOWN`/`effective_at = None` — that state exists in the schema for a hypothetical future version whose exact adoption date genuinely cannot be established, not for any row bootstrapped here.

**`recorded_at` for all three bootstrap rows must be the actual wall-clock time the implementation slice inserts them — never backdated to 2026-09-17/2026-09-23.** This directly reuses the exact lesson already established and tested for `Position`'s own backfill semantics (`docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md`): a record persisted today describing a historical fact keeps today's own `recorded_at`; the historical date belongs on the world-time field (`effective_at`) only. Treating a bootstrap row as though the engine "recorded" it back in September would misrepresent this table's own `OPERATIONAL_REPLAY_AS_OF`-relevant meaning (§7) — the `methodology_versions` table itself did not exist as data until this design is implemented, so the engine could not have possessed these rows any earlier than that.

`methodology_v2.3` receives **zero rows.** This directly confirms the task's own default expectation against canonical text: `ENGINE_SPEC.md` §64 states verbatim that `v2.3` "was never adopted as an active version" and is "preserved here as historical design context, not as a version that was ever active"; `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`'s own Decision section confirms the approved transition went directly from `v2.2` to `v2.4`. A `MethodologyVersion` row exists only for a version that actually governed the engine — `v2.3` never did, and fabricating a row for it (even a `SUPERSEDED`-flavored one, if such a field existed, which it does not per §5) would misrepresent history that the canonical documents already correctly describe as design-history-only.

---

## 9. Migration requirements: none

Direct grep confirms `methodology_version` is a plain, caller-supplied `str` field on 36 separate constructor sites across 13+ files (`research/*`, `repricing/repricing_engine.py`, and others), with **no existing validation anywhere in the codebase that checks a `methodology_version` string against any real registry.** This is strong, direct evidence for the task's own default expectation:

- **No existing record is migrated, rewritten, or backfilled.** Every one of the 36 existing `methodology_version: str` assignments keeps its exact current string value, unconditionally.
- **`methodology_version: str` fields do NOT become foreign keys or object references.** Introducing that coupling now would be the *first* instance of a domain-object field being validated against a live repository reference for a field that has been a free string for every phase to date — a real architectural change with no concrete integrity benefit demonstrated yet, exactly the kind of coupling the task's own default bias (and `data_model.md` §10.1's "prefer references over duplicated state... a new cross-domain table is the last resort" extension philosophy) argues against absent one. The `methodology_versions` table exists to be *consulted for provenance/auditability*, not to gate construction of every other domain object in the codebase.
- **The engine remains fully able to read every historical artifact without this table existing at all**, and remains fully able to read every historical artifact after this table is built without any change to those artifacts. This table is additive, read-side, and optional to consult.

---

## 10. Classification (re-confirmed)

**FEATURE EVOLUTION**, per `ENGINE_SPEC.md` §82.7: this fits entirely within the Governance domain's existing boundaries (§64-65), invents no investment methodology, and touches none of I1-I12. Ordinary CLAUDE.md pre-implementation workflow applies when this is actually built (state understanding, identify assumptions, produce a plan, define acceptance tests, checkpoint) — **no new Method Change RFC is required**, consistent with `docs/IMPLEMENTATION_PLAN.md` §10.5's own prior conclusion, independently re-derived here rather than merely assumed.

---

## 11. Explicitly NOT part of this component

- `methodology_trials`/evaluation-lockbox persistence (§81.7) — a related, larger concept, deliberately not bundled into this slice (`docs/IMPLEMENTATION_PLAN.md` §10.5, point 3).
- Automatic methodology promotion of any kind — promotion is, and remains, human-approved only (§64-65).
- Performance evaluation of a methodology version's own decisions.
- Learned methodology selection.
- RFC parsing, RFC status tracking, or any representation of an RFC document's own content as data (§3).
- Architecture-evolution classification logic itself (already canonicalized in `ENGINE_SPEC.md` §82.7; this design only *uses* the FEATURE EVOLUTION tier it defines, adding nothing to it).
- Model routing, portfolio logic, `AnalysisTask`, `CognitionAssignment`/comparative cognition — none of these is touched, referenced, or made a prerequisite by this design.
- A "current position"-style ambiguity concern — deliberately checked (§4) and found not to apply here, but this design still declines to build an `active()` query method in v1 for the independent reason given there.
- Any correction/amendment mechanism for an already-recorded row (§6.6) — flagged as open, not solved.

---

## 12. Contradiction found and corrected (this finalization)

- **`data_model.md` §6's `methodology_versions` row previously listed `publicly_available_at, superseded_publicly_at` as its PIT fields.** Per §3/§6.5 above, `publicly_available_at` does not apply to a directly-authored internal governance record (there is no market-information-availability dimension), and `superseded_publicly_at` is exactly the mutable-supersession-flag anti-pattern §5 explains this design deliberately avoids. This was a small, low-stakes wording imprecision inherited from when this row was first written, before this design's own field-level analysis existed. Per this task's explicit instruction, it is now **corrected** — not merely recommended — as a targeted fix to the existing row's field description only (no new schema was added to the entity table; see the exact diff in `data_model.md` §6/§10.6).
- **`ENGINE_SPEC.md` was checked directly for the same contradiction and found clean.** §64's own text (added in the prior canonical-doc slice) never claims `publicly_available_at`/`superseded_publicly_at` for `methodology_versions`; §67's core-tables list is a bare table-name enumeration with no field claims at all. **No `ENGINE_SPEC.md` edit was made or is needed.**

No other contradiction was found. The recommendation in `docs/IMPLEMENTATION_PLAN.md` §10.5 (this component is next; it is FEATURE EVOLUTION; no new RFC required) is independently re-confirmed, not contradicted, by this deeper inspection.

---

## 13. Unresolved questions

- Whether `effective_at`/`effective_at_precision` should use a small, purpose-built enum (`EXACT`/`DATE_ONLY`/`UNKNOWN`) distinct from the existing market-availability `EvidenceAvailabilityPrecision`/availability-envelope enums, or reuse one of those directly. This design recommends a distinct, purpose-built enum (§3) to avoid conflating two semantically different concepts (market-information availability vs. internal governance effective-time) that happen to share a similar shape — but this is a naming/typing choice best finalized at implementation time.
- Whether `resolve_current_per_key`'s `AsOfMode` should be extended with a third mode, or whether a narrow standalone resolver is cleaner (§7) — left to the implementation slice.
- Whether a future correction mechanism is ever needed for an already-recorded row's metadata (§6.6) — no real need has arisen yet; not designed here.

---

## 14. Recommended implementation slices (reassessed after finalization — unchanged in shape)

The corrections in this finalization (Optional `effective_at`, the renamed `adoption_rfc_ref`, and the corrected chain wording) change field types and names, not the sequencing. The recommendation stands:

1. **Slice A (schema + repository):** `MethodologyVersion` dataclass (with `effective_at: Optional[dt.datetime]`, `adoption_rfc_ref: str`), `MethodologyVersionRepository`/`InMemoryMethodologyVersionRepository` with `add()`/`get()`/`all_versions()`, all invariants in §6 (including the corrected §6.4 chain semantics and §6.5 `Optional`/`UNKNOWN` handling), and the derived-tail "currently adopted" resolution. No `active()`/`active_as_of(T)` method yet (§4). **This slice is ready to implement as designed** — nothing in this finalization leaves Slice A blocked or underspecified.
2. **Slice B (bootstrap):** insert the three real historical rows per §8 (all `DATE_ONLY`, none `UNKNOWN`), with tests proving `methodology_v2.3` is correctly absent, that the same-date `v2.1`/`v2.2` succession resolves correctly via the chain rather than raising `AmbiguousRevisionError`, and that `recorded_at` for all three rows reflects actual insertion time, never a backdated value.
3. **Deferred, not scheduled:** an `effective_at`-keyed as-of resolution API (§7's open implementation question), `methodology_trials` persistence, and any correction mechanism for an already-recorded row (§6.6) — none has a real caller or a real need yet.

---

## Confirmation

- No production code was modified.
- No schema was created or migrated.
- `docs/data_model.md` §6/§10.6 **was** edited — a targeted correction of the existing `methodology_versions` row's stale field expectations plus a small canonical-wording addition (lineage immutability, methodology-version/schema-version independence, historical artifacts retain their recorded string, skipped labels need no row), per this task's explicit human decision. No new schema was added to the entity table.
- `docs/ENGINE_SPEC.md`, `docs/target_architecture.md`, and `docs/IMPLEMENTATION_PLAN.md` were checked and found to contain no contradiction requiring an edit (§12); none was modified.
- No Method Change RFC was drafted or implied to be needed (§10).
- Files changed by this finalization: `docs/METHODOLOGY_VERSIONS_DESIGN.md` (this file) and `docs/data_model.md`.
