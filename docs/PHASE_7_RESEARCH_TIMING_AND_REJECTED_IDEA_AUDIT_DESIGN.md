# Phase 7 Design Note — Research Timing, Value-of-Delay, and Frozen Rejected-Idea Audit Sampling

**Status: documentation-only, implementation-ready. Nothing in this note is built.** This is a design note, not a checkpoint — no code exists yet for Phase 7. It summarizes, for the implementer, the canonical contracts now committed to `docs/ENGINE_SPEC.md` (§30, §33.6, §81.12), so a future implementation pass does not need to re-derive them from spec prose alone. `docs/ENGINE_SPEC.md` remains the authoritative source; if this note and the spec ever disagree, the spec wins.

**Round 2** closed five implementation ambiguities identified in review: evidence-availability precision on `RESEARCH_TIMING_RECORD` (now reuses §81.4's envelope), the exact `delay_status` derivation, the frozen eligible population on `REJECTED_IDEA_AUDIT_DRAW`, a fully specified initial sampling algorithm (`SIMPLE_RANDOM_HASH_V1`), and an unambiguous workflow-stage discriminator for the six `audit_outcome` values plus fine-grained grounding.

**Round 3 (this revision)** closes two implementation-boundary ambiguities: (a) a production `REJECTED_IDEA_AUDIT_DRAW` must derive its eligible population from a real, persisted candidate/decision repository, never accept it as an arbitrary caller-supplied argument — see §3; (b) the §81.4 evidence-availability envelope is the approved contract, but today's evidence models (`SourceDocument`/`ResearchClaim`) only expose an exact `publicly_available_at`, so an `EXACT`-only envelope is honest while `BOUNDED`/`DATE_ONLY`/`UNKNOWN` resolution must wait for real upstream interfaces — see §1 and the new §7 "Implementation staging." No approved methodology (sampling algorithm, audit taxonomy, `delay_status` derivation, or timing schema) changed. See §81.12 for the authoritative text; this note is updated to match.

## 1. Scope

Per `docs/ENGINE_SPEC.md` §81.16's Phase 7 row: "Add research latency, value-of-delay and frozen rejected-idea audit sampling." Concretely, three responsibilities:

1. **Research timing / usability timing** — when a question was opened, when the controlling evidence became available (preserving §81.4's EXACT/BOUNDED/DATE_ONLY/UNKNOWN availability envelope, never collapsed to a guessed exact time), when analysis completed, and when the result became actually usable — with explicit ordering constraints between them. Today's evidence models (`point_in_time.documents.SourceDocument`, `research.claims.ResearchClaim`) expose only a single exact `publicly_available_at` — an honest `EXACT` envelope may be derived from that, but `BOUNDED`/`DATE_ONLY`/`UNKNOWN` resolution requires upstream interfaces that do not exist yet (§81.12 "Evidence-envelope dependency," §7 below).
2. **Value-of-delay / deadline / catalyst-window tracking** — preserving a hard deadline and/or catalyst window, and a closed, deterministically-derived three-state time-sensitivity status — never a numeric "value of waiting" score.
3. **Frozen rejected-idea audit sampling** — a preregistered, ex-ante sampling rule over rejected/non-promoted candidates, a fully frozen (population + draw) and reproducible outcome-blind sampling procedure, and a later, separate, semantically-classified audit of each drawn candidate's outcome.

Explicitly out of scope for this phase (per the kickoff and §81.16's own phase table): Phase 8 scenarios/scenario probabilities, §35.3 Validated-Asymmetry classification, expected-return calculation, position sizing, portfolio optimization, trading decisions, and Phase 9's opportunity-set snapshot construction (Phase 7 only reserves a linkage to it).

## 2. The four structurally separate record types

Per §81.12, these must never be merged into one object — merging them would let a later-observed outcome retroactively alter an earlier timing fact or an already-frozen sample:

| Record | Purpose | Frozen once persisted? |
|---|---|---|
| `RESEARCH_TIMING_RECORD` | `research_opened_at`, a §81.4-style evidence-availability envelope, `analysis_completed_at`, `usable_at`, with explicit ordering constraints between them | Yes — a correction is a new record, never a mutation (matches every other Phase 1-6 fact repository's append-only-by-identity convention) |
| `VALUE_OF_DELAY_ASSESSMENT` | Deadline/catalyst-window facts + a closed, deterministically-derived `delay_status` | Yes |
| `REJECTED_IDEA_AUDIT_SAMPLE` + `REJECTED_IDEA_AUDIT_DRAW` | The ex-ante sampling rule, and the deterministic, outcome-blind, fully-reproducible act of applying it to a frozen eligible population | Yes — see §3 below, this is the load-bearing integrity boundary |
| `REJECTED_IDEA_AUDIT_RECORD` | The later, semantically-classified audit outcome for one already-drawn candidate | Yes |

## 3. The sampling/draw split is the core integrity mechanism

`REJECTED_IDEA_AUDIT_SAMPLE` (the rule: population definition, sampling method, stratification, sample size, random seed, `preregistered_at`) and `REJECTED_IDEA_AUDIT_DRAW` (the rule's deterministic application) are separate types, mirroring `ReferenceClassSpecification`/`ReferenceClassSelectionResult`'s own preregister-then-select split (§81.8) — and, at a finer grain, `HistoricalCase`/`CaseOutcome`'s structural separation, since the draw must be computed with **zero access to any candidate's later-realized outcome**. A future `RejectedIdeaAuditDrawer`-equivalent should take the same shape as `ReferenceClassSelector`: a pure function of the (already-frozen) sample rule and the (point-in-time) rejected-candidate population, with no outcome data ever passed in.

**Population source integrity — the eligible population is derived, never caller-selected.** A *production* drawer must not accept an arbitrary caller-supplied `eligible_population_candidate_ids` list as its source of truth; that would let the population itself be cherry-picked at draw time, the exact failure mode §81.8 already forecloses for `ReferenceClassSpecification.candidate_case_universe`. The population must instead be deterministically derived from a real, persisted candidate/decision repository by applying `population_definition`/the population window/`drawn_at` against it; only the derived ids are then frozen and sampled. A repository-level `add()` can validate that a supplied draw's `population_size_at_draw`/`eligible_population_hash`/`sampled_rejected_candidate_ids` are internally consistent with each other — but that check alone cannot confirm the population was honestly derived rather than hand-assembled, since no real candidate/decision repository exists yet to derive it from (§39/§81.14). This is why a genuine production population-builder/drawer is deferred (§7), even though the immutable schema, repository, and internal-consistency validation are not.

**The draw freezes the population, not only its size.** `REJECTED_IDEA_AUDIT_DRAW` persists `eligible_population_candidate_ids` (the canonical, ascending-sorted tuple of every candidate that satisfied `population_definition` as of `drawn_at`) and `eligible_population_hash` (a stable content hash over that exact tuple) alongside `sampled_rejected_candidate_ids` and `population_size_at_draw`. This is the core anti-cherry-picking boundary: every sampled id must be a real member of the frozen population, `population_size_at_draw` must equal the population tuple's own length, and — because the full population is stored, not summarized away — the draw is independently reproducible and auditable by anyone holding the same frozen `REJECTED_IDEA_AUDIT_SAMPLE`. A `RejectedIdeaAuditDrawRepository`-equivalent should re-validate all of this at storage time (population/sample-size consistency, sample-subset-of-population), matching every other Phase 5/6 repository's defense-in-depth convention.

**Initial sampling method is now fully specified: `SIMPLE_RANDOM_HASH_V1`.** Sort `eligible_population_candidate_ids` ascending; compute `SHA-256(UTF8(random_seed) + b"|" + UTF8(candidate_id))` per candidate; rank ascending by that digest (interpreted as a big-endian unsigned integer), tie-broken by ascending candidate id; take the first `min(sample_size_target, population_size_at_draw)`. This is deterministic and reproducible with no dependence on runtime PRNG state or library version — a future implementation can literally hash-and-sort, no external randomness source needed. `STRATIFIED_RANDOM`/`SYSTEMATIC` are reserved vocabulary values, explicitly **not implemented** until their own semantics and a typed stratification-rule representation are canonically specified — do not build them now, and do not treat their mere presence in the vocabulary as authorization to implement them ad hoc. Reusing `reference_class.MatchingCriterion`'s shape (named feature / operator / value) is a reasonable future basis for that typed representation, but Phase 7 should define its own equivalent type rather than importing `investment_engine.reference_class` directly, to avoid an unnecessary cross-package dependency between two otherwise-independent phases (mirroring why `investment_engine.reference_class` itself does not import `investment_engine.research`).

## 4. Later realized-outcome audit and its LLM boundary

`REJECTED_IDEA_AUDIT_RECORD` is produced **strictly after** its `REJECTED_IDEA_AUDIT_DRAW` is frozen, and only for ids that draw already fixed. It references (never copies) the original rejection's own top-level recorded decision (`original_decision_reference_id`) **and** the specific, fine-grained pieces of reasoning the audit actually relies on (`original_reasoning_reference_ids` — e.g. specific causal edges, findings or claims that composed the rejection; a bare top-level decision id is not sufficiently specific to ground a finding, exactly as a bare `synthesis_id` cannot ground a §29 disagreement). It reserves (never builds) a link to the Phase 9 opportunity-set snapshot (`opportunity_set_snapshot_reference`).

`audit_outcome` is a closed six-member taxonomy, disambiguated by the candidate's own original workflow stage rather than left to arbitrary judgment — checked in this order:

1. Not realistically discoverable/eligible then → `HINDSIGHT_ONLY_VISIBILITY`.
2. Insufficient evidence (now or then) to judge the rest → `INSUFFICIENT_DATA`.
3. Discoverable but never surfaced/meaningfully considered → `MISSED_DISCOVERY`.
4. Surfaced/considered but improperly deprioritized relative to the contemporaneous research queue, without an explicit rejection → `BAD_RANKING`.
5. Explicitly evaluated and rejected, with materially flawed reasoning → `INCORRECT_THESIS_REJECTION`; with sound reasoning → `GOOD_REJECTION` (even if the outcome later turned out favorable — realized price/outcome alone never determines or overrides this category).

No numeric research-quality score, hit rate, or aggregate audit metric is derived from this taxonomy in this phase.

Classifying which of the six applies is genuinely semantic (distinguishing "the reasoning was flawed" from "the outcome was merely unknowable" is not reducible to a numeric rule without inventing an arbitrary one) — so this is handled by the **existing** §33.6 Postmortem Analyst role, extended rather than duplicated into a new LLM role, per CLAUDE.md's "keep the number of LLM components small" and §33's own instruction. The extension's boundary, per §81.12/§33.6:

- Never selects which candidates enter the sample (that is the deterministic draw's job, already done).
- Never re-litigates a candidate the draw did not already fix.
- Never judges merely from price/outcome magnitude alone (§33.6's pre-existing constraint).
- Never forces `INSUFFICIENT_DATA` into one of the other five categories merely to produce an answer.
- Must ground `audit_rationale` in the specific `original_reasoning_reference_ids` and `outcome_evidence_reference_ids` actually cited — never freestanding prose, never an invented reference; deterministic validation must verify both citation sets resolve to real records (the same grounding discipline §81.18 established for the §29 comparator: TYPED INPUT → LLM → STRICT DETERMINISTIC VALIDATION → TYPED OUTPUT).
- Subject to the same word-boundary denylist every other role already uses (no BUY/SELL/HOLD, sizing, expected-value, Validated-Asymmetry, or scenario-probability language).

**Dependency boundary.** `original_decision_reference_id`/`original_reasoning_reference_ids` presuppose a real, queryable decision/reasoning store (a Thesis object and decision taxonomy, §39/§81.14) and `opportunity_set_snapshot_reference` presupposes Phase 9's opportunity-set snapshot construction — neither exists in code today. Phase 7 defines `REJECTED_IDEA_AUDIT_RECORD`'s typed contract and integrity rules now; it does not fabricate either dependency. A fully grounded producer of `REJECTED_IDEA_AUDIT_RECORD` (the extended Postmortem Analyst call) can only run once those repositories actually exist and are populated. The immutable `REJECTED_IDEA_AUDIT_SAMPLE`/`REJECTED_IDEA_AUDIT_DRAW` schemas, repositories, and the `SIMPLE_RANDOM_HASH_V1` primitive itself are independently implementable and testable well before the audit-record producer is possible — but note §3's population-source-integrity caveat: a genuine *production* population-derivation still depends on the same not-yet-existing decision/candidate repository.

## 5. What remains genuinely unresolved

1. The exact `stratification_rules` typed representation, and the semantics of `STRATIFIED_RANDOM`/`SYSTEMATIC` themselves — deliberately deferred (§3 above); `SIMPLE_RANDOM_HASH_V1` is the only method this phase actually specifies and requires.
2. `population_definition`'s exact rule for "rejected/non-promoted" once a real decision taxonomy (§81.14: `BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION`) and a Thesis object (§39) actually exist in code — today neither is implemented, so `subject_kind`/`subject_id` and `rejected_candidate_id` are necessarily opaque forward references.
3. How `opportunity_set_snapshot_reference` is populated before Phase 9 builds real snapshot construction — until then this field is reserved and may remain unset without blocking an audit record's other content.
4. How `evidence_availability_earliest`/`latest` are aggregated when `controlling_evidence_ids` names more than one record with differing precisions — §81.12 gives the general rule (use the latest of the controlling records' own latest-plausible bounds for strict historical timing) but does not prescribe every aggregation edge case (e.g. mixing an `EXACT` record with an `UNKNOWN` one); an implementer should default to the most conservative (least precise, latest-bounding) input among the controlling set.

Explicitly **not** unresolved, now that this revision has landed: the `delay_status` derivation (§81.12 gives the exact three-branch rule), the frozen-population representation on `REJECTED_IDEA_AUDIT_DRAW`, and the initial sampling algorithm (`SIMPLE_RANDOM_HASH_V1`) are all fully specified and require no further methodology decision to implement.

## 6. Not started

§35.3 Validated-Asymmetry classification, §36/Phase 8 scenarios and scenario probabilities, expected value, position sizing, portfolio optimization, and any trading decision remain untouched. Phase 9's opportunity-set snapshot construction is referenced but not built.

## 7. Implementation staging

**Safe to build in the first Phase 7 implementation slice:**

- The typed `RESEARCH_TIMING_RECORD` schema, its immutable repository, and the internal ordering validation (`analysis_completed_at >= research_opened_at`/`evidence_availability_latest`; `usable_at >= analysis_completed_at`). An `EXACT`-only envelope derived from today's `SourceDocument`/`ResearchClaim.publicly_available_at` is a legitimate, honest input.
- The deterministic `VALUE_OF_DELAY_ASSESSMENT` and its four-branch `delay_status` derivation.
- The typed `REJECTED_IDEA_AUDIT_SAMPLE`.
- The immutable `REJECTED_IDEA_AUDIT_DRAW` schema and repository, including population/sample/hash internal-consistency validation (population size matches the frozen population tuple's length; every sampled id is a member of it).
- The `SIMPLE_RANDOM_HASH_V1` deterministic sampling primitive, with its own reproducibility validation (the same frozen inputs must reproduce the same sample).

**Must be deferred:**

- A *production* rejected-population builder/drawer that actually derives `eligible_population_candidate_ids` from a real source repository — until persisted decision/candidate infrastructure (§39/§81.14) exists to derive it from. Until then, the drawer's schema/repository/hash-ranking primitive can be built and unit-tested against hand-constructed populations, but no production code path may claim those populations are real, derived, audited draws.
- Automatic, general evidence-envelope resolution across arbitrary `controlling_evidence_ids` (i.e. anything beyond a single-source `EXACT` envelope) — until the upstream §81.4 availability-envelope interfaces those evidence types would need actually exist.
- The semantic `REJECTED_IDEA_AUDIT_RECORD` producer — until its `original_decision_reference_id`/`original_reasoning_reference_ids` and `outcome_evidence_reference_ids` dependencies (a real decision/reasoning store and real outcome evidence) exist and are populated.

None of the above changes the approved sampling algorithm, audit taxonomy, `delay_status` derivation, or timing schema — this section only states when each already-approved piece may be safely and honestly built.
