# Open-World Discovery V1 — Design (Design Only)

**Status:** Design only. No production code, schema, or migration exists yet. This document
does not modify canonical methodology — it identifies what a future Method Change RFC would
need to cover, and is explicit everywhere it is proposing rather than deciding.

**Domain placement (fixed by instruction, verified against canon, not reopened):**
`docs/ENGINE_SPEC.md` §82.1's six-domain classification places this inside **Discovery &
Attention**, alongside (not merged with) `change_discovery`. §82.9 already draws the exact
boundary this design must respect: *"DISCOVERY: What may deserve investigation? ATTENTION:
Where should scarce cognition/research effort go next?"* — Open-World Discovery is Discovery,
not Attention; it must not grow an Attention-shaped field (§10 below).

## 1. Failure mode being solved

Change Discovery (§18-21, shipped) is closed-world by construction — verified directly against
`ChangeCandidate`'s own schema, not assumed: `company_id`, `security_id`, and `metric_id` are
all **required, non-`Optional`** fields, and `ChangeCandidate.change_family` is a **required**
member of a closed 29-value enum (`ChangeFamily`, `enums.py`). Every one of these must already
exist and be populated before `ChangeDiscoveryEngine.evaluate()` can even be called. The engine
answers exactly one question: *"has this already-modeled thing changed, against an already-
defined comparison frame, in a material way?"*

The Meta Muse failure mode is structurally different: an economically meaningful new state can
appear — a new product surface, a new usage pattern, a new buyer/supplier relationship, a new
resource bottleneck — for which **no `metric_id` exists to compute a delta against, and possibly
no company_id yet identifies who benefits**. This is not a case Change Discovery evaluates
poorly; it is a case Change Discovery structurally **cannot be asked about at all**, because its
own required-field contract has no slot for "a state that didn't exist in our model until now."
Note the distinction from Universe Snapshot Manager (§8): that module handles a **new company**
entering the investable universe (IPOs, spin-offs) — a structural/identity concern already
solved. Meta itself was already a fully covered `company_id` in the Meta Muse case; the miss was
that the *state* (a new persistent-usage workload) had no representation, and its *economic
beneficiaries* were not necessarily Meta at all, but potentially uncovered infrastructure
suppliers several hops away (§9 below).

The system must be able to hold, explicitly, without coercion: *"this appears important, but our
current model does not yet know what it is."* Today it cannot hold that state at all — it can
only answer "no material change" about things it already tracks, or nothing about things it does
not.

## 2. Relationship to existing Change Discovery

Closed-world and open-world discovery ask categorically different questions and must remain two
components, not one generalized detector (per instruction, and for a structural reason found by
inspection): `ChangeCandidate`'s comparability/baseline/materiality machinery (`comparability.py`,
`materiality.py`) is built entirely around **numeric delta computation over `MetricObservation`
history** — `current_state`/`prior_state`/`historical_baselines` are all `MetricObservation`
references. An open-world lead, by definition, has no such history to compare against; forcing
one detector to handle both would mean either (a) making every `ChangeCandidate` field
`Optional` — degrading a currently-strong, fully-required schema for every existing caller — or
(b) building a second code path inside the same class, which is exactly "one generic detector"
the instruction forbids. Two components, sharing the evidence/PIT substrate underneath
(`point_in_time.documents`, `point_in_time.evidence_lineage`, `research.claims`'s
`EvidenceReference`), is both the smaller change and the one that matches how every other
domain boundary in this codebase is already drawn (Change Discovery and Mispricing Discovery
are two components sharing Phase 1's substrate, not one).

```text
WORLD
 │
 ├── Closed-World Discovery (change_discovery, shipped)
 │      known company + known metric + known comparison frame
 │      → ChangeCandidate
 │
 └── Open-World Discovery (this design)
        unmodeled/new state, evidence-grounded
        → OpenWorldDiscoveryLead
```

Both may feed a future Attention/research step; neither feeds the other automatically (§9, §10).

## 3. Epistemic boundary: evidence vs. lead vs. hypothesis

`docs/ENGINE_SPEC.md` §82.3/I3 ("cognition is not evidence") and `docs/data_model.md` §1's
FACT/DERIVED/INFERENCE/JUDGMENT categorization are not reopened — they are the exact rule this
section applies. Verified directly against `research/claims.py`'s already-shipped
`ResearchClaim`/`EvidenceReference`, which already implements precisely the "a claim references
evidence by id; the claim's text/interpretation is never itself evidence" boundary this design
needs:

```text
EVIDENCE     a real EvidenceReference (source_id [+ source_chunk_id/source_content_hash]) --
             a pointer to an actual ingested source_document, never the evidence itself.
             An LLM asserting "this seems novel" is not evidence and cannot substitute for one.

CLAIMED STATE   what the evidence is asserted to show -- FACT-category if it is a plain
             description of an observed state (e.g. "Company X's Q3 filing describes usage
             of feature Y exceeding Z"); this is the closest existing analogue to a
             MetricObservation for an unmodeled state.

LEAD (INFERENCE) the judgment that this claimed state (a) does not map to an existing
             monitored model and (b) may be economically meaningful -- an LLM/analyst
             interpretation, MetricValueCategory.INFERENCE, never promoted to FACT, exactly
             like every other Phase 5 analyst output.

HYPOTHESIS   a candidate propagation mechanism or exposed-entity guess a lead MAY carry
             (§9) -- kept in its own field, explicitly and permanently distinguishable from
             the evidence and the claimed-state fields, never collapsed into either.
```

A lead cannot exist without at least one real `EvidenceReference`. Pure model speculation with
no evidence reference is not a lead — it is not even a rejected lead; it is nothing, exactly as
an `INFERENCE`-category `ResearchClaim` today cannot be constructed without
`supporting_evidence`.

## 4. Is a persisted lead object justified?

**Yes — for the same class of reasons that already justified persisting `ChangeCandidate`,
`MethodologyVersion`, and `ThesisWatchEvaluation`, not for architectural neatness.** Concretely,
against this project's own stated bar ("do not persist merely for architectural neatness"):

- **PIT replay** (§13): a postmortem must be able to ask "was this observable and surfaced at
  T0" — impossible without a stored, timestamped record.
- **Deduplication** (§8): checking "has this underlying state already been surfaced" requires
  something to check against.
- **Missed-discovery postmortem** (§14, called "essential" by the task): distinguishing source-
  coverage failure from discovery failure from validation failure requires each stage's own
  determination to be a separate, inspectable, permanent record — the same reasoning
  `RejectionRecord`/`ExpectedEvent`/`ThesisWatchEvaluation` already rest on.
- **Preserving `UNMODELED`/`UNKNOWN` without coercion to reject**: an in-memory-only result
  would either be acted on immediately or discarded — there is no way to "hold" a state without
  storing it.

## 5. Minimal schema, if justified

**Do not adopt the task's illustrative field list mechanically.** Derived instead from what
`ResearchClaim` already proves is the right shape for an evidence-grounded INFERENCE record,
plus only the fields it genuinely lacks for this specific purpose.

```python
class LeadValidationStatus(Enum):
    """Mirrors CandidateStatus's own three-way shape (change_discovery/enums.py)
    exactly, and for the identical reason: a lead's validation determination
    is decided ONCE and never mutated in place -- append-only, matching every
    other status-bearing record in this codebase (ChangeCandidate, ExpectedEvent,
    MethodologyVersion's lineage tail, ThesisWatchEvaluation). A later
    re-look at the same underlying state is a NEW, independently linked
    record (see previous_lead_id below), never an in-place transition.
    No VALIDATING/in-progress member exists -- that would require mutation,
    which nothing else in this codebase does; see §7 for why."""

    PROMOTED_TO_RESEARCH = "PROMOTED_TO_RESEARCH"  # real, unmodeled, plausibly consequential
    UNMODELED_UNRESOLVED = "UNMODELED_UNRESOLVED"  # mirrors PENDING -- not yet determined; preserved, not discarded
    REJECTED = "REJECTED"                          # a genuine negative determination (not real / not new / implausible)


@dataclass(frozen=True)
class OpenWorldDiscoveryLead:
    """One permanent, immutable record: an evidence-grounded claim that an
    unmodeled state may exist and may be economically meaningful. Modeled
    directly on ResearchClaim's own shape (research/claims.py) -- reuses
    EvidenceReference rather than inventing a parallel evidence pointer."""

    lead_id: str
    run_id: str
    methodology_version: str

    discovery_type: str  # free text, §6 -- STATE_INCEPTION is the only real V1 value

    # Optional, NOT required -- unlike ChangeCandidate, a lead may exist
    # before any specific company/security is identified as the exposed
    # entity (§9's "candidate exposed entities" may be empty or tentative).
    company_id: Optional[str]
    security_id: Optional[str]

    claimed_state: str          # FACT-category description of the observed state
    supporting_evidence: tuple[EvidenceReference, ...]   # non-empty -- required, §3
    counterevidence: tuple[EvidenceReference, ...]

    # Hypothesis fields -- kept structurally separate from claimed_state/
    # evidence (§3, §9). Both optional: a lead may exist with no propagation
    # hypothesis at all yet.
    hypothesized_propagation: Optional[str]
    candidate_exposed_entities: tuple[str, ...]  # company_ids, tentative, NOT a causal claim

    validation_status: LeadValidationStatus
    validation_rationale: str    # required whenever status is set -- "show your work",
                                 # the same discipline PayoffAssessment.rationale established

    previous_lead_id: Optional[str]  # a later, independent look at the SAME underlying state
                                      # (§8) -- never a mutation of the earlier record

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    input_hash: Optional[str] = None
```

Deliberately excluded, and why:

- **No `investment_attractiveness`/`expected_return`/`materiality_score` field of any kind** —
  the task's own explicit prohibition, and consistent with `docs/ENGINE_SPEC.md` §82.6's
  anti-Goodhart extension ("must never become... an edge metric").
- **No Attention-shaped field** (`priority`, `explore_vs_exploit`, `research_queue_position`) —
  §10.
- **No `graduated_to_change_candidate_id` in V1** — nothing produces one yet (§9); adding the
  field now would be exactly the "empty infrastructure" anti-pattern this project has already
  named and avoided twice (Slice A/B precedents for `ThesisWatchEvaluation`,
  `methodology_versions`). Add it in the slice that actually builds the graduation path.
- **`confidence`/`falsifier` are on `ResearchClaim`, not duplicated here** — a lead's
  `claimed_state` should itself be represented as (or alongside) a real `ResearchClaim` where
  the evidence is genuinely claim-shaped; this schema adds only what `ResearchClaim` does not
  already provide (`discovery_type`, `hypothesized_propagation`, `candidate_exposed_entities`,
  `validation_status`). **Unresolved, flagged in §18:** whether `OpenWorldDiscoveryLead` should
  literally *be* a `ResearchClaim` subtype/wrapper rather than a sibling schema is a real open
  question this design does not close.

## 6. State-inception semantics

**`STATE_INCEPTION` should be the sole real V1 value, represented as free text (`discovery_type:
str`), not a closed enum — mirroring `ResearchClaim.claim_type`'s own precedent exactly
("`ENGINE_SPEC.md` defines no canonical claim-type vocabulary... inventing a closed enum here
would be an uncontrolled methodology decision").** Meaning: *a meaningful state now exists that
either did not previously exist or was not previously represented in the engine.* With exactly
one real, motivating failure mode (Meta Muse) and no second concrete case in canon, closing an
enum now would be inventing a taxonomy from `n=1` — precisely the "giant taxonomy" and "generic
world-model ontology" the task's own non-goals forbid. A closed vocabulary is the right move
*once* two or three more real discovery types are observed in practice; that is a future,
smaller methodology decision, not a V1 schema choice.

## 7. Lifecycle / status semantics

**Reuses `CandidateStatus`'s own exact three-way, decide-once, never-mutate shape** (§5's
`LeadValidationStatus`) — this is the single strongest, most load-bearing finding from
inspection: **every status-bearing record in this codebase decides its status once, at
construction, and represents any later change of mind as a new, separately-linked record, never
an in-place transition.** Verified directly, not assumed: `ChangeCandidate.status` is set once
by `_build_and_store()` and never mutated; `ExpectedEvent.resolution_status` — "a later
resolution is a new independent record"; `MethodologyVersion`'s "currently adopted" state is
recomputed from the lineage tail, never stored as a mutable flag (`versions.py`'s own docstring
explicitly rejects "the exact mutable-supersession-flag anti-pattern... already fixed once");
`ThesisWatchEvaluation` is permanent and immutable. A `VALIDATING`/in-progress status, adopted
mechanically from the task's illustrative list, would be the **first** mutable-status field
anywhere in this codebase — a real architectural inconsistency, not a stylistic preference.
Rejected for that concrete reason, not by assumption.

Consequence: "validation" is not a stage a lead passes through in place. It is the single
determination made when the lead is created (mirroring `ChangeDiscoveryEngine.evaluate()`'s own
one-shot shape: raw evidence in, one fully-resolved lead with a final `validation_status` out).
`UNMODELED_UNRESOLVED` (mirroring `PENDING`) is the genuine, permanent, non-mutating way to say
"we could not yet determine real/plausible economic consequence" without discarding the lead —
exactly `PENDING`'s own role for `ChangeCandidate`. A later, better-informed look at the same
underlying claimed state is a **new** `OpenWorldDiscoveryLead`, linked via `previous_lead_id`
(§8), not a resurrected or mutated old one.

## 8. Deduplication strategy

**Reuses `point_in_time.evidence_lineage`'s existing "established facts only, never inferred
from surface similarity" independence-group machinery — no entity-resolution infrastructure is
built.** That module's own stated purpose ("so that... ten wire reports of one press release are
never silently counted as ten independent validations") is exactly this problem, already solved
for the identical reason (avoiding double-counting corroboration) one layer down. Two concrete
mechanisms, both reusing existing primitives:

- **Within one lead:** `supporting_evidence: tuple[EvidenceReference, ...]` already lets one
  lead cite several sources for the same claimed state — the exact `ResearchClaim` pattern,
  reused verbatim. `resolve_independence_group`/`assess_independence` (unchanged) let a later
  reader determine whether those sources are independently corroborating or derivative copies.
- **Across leads, over time:** when a later source appears to describe the *same* underlying
  state a lead already surfaced, the producer creates a **new** lead with `previous_lead_id` set
  — an explicit, caller-asserted link (never a fuzzy/automatic match), mirroring exactly how
  `evidence_lineage` itself requires every relationship to be an *established fact* asserted by
  the extraction process, never inferred from text similarity. No new similarity/matching
  algorithm is introduced. **What this does not solve:** an automated "is this the same
  underlying state as an existing lead" check does not exist in V1 — a human/analyst step makes
  that determination when it creates the new lead. This is recorded as a real, accepted V1
  limitation (§18), not solved by inventing entity resolution to avoid it.

## 9. Causal-propagation handoff

**A lead may carry `hypothesized_propagation`/`candidate_exposed_entities`, but never a causal
conclusion — Causal Analyst (§26-27, shipped) owns validating any causal claim, exactly as
`docs/ENGINE_SPEC.md` §82.4 already requires** ("research describes reality; portfolio logic
consumes research" generalizes directly: a Discovery-domain component may not manufacture a
World/Causal Model-domain conclusion). Concretely, mirroring the task's own worked example:

```text
claimed_state:                 "Persistent consumer-facing AI agent workload observed at
                                 meaningful usage."
supporting_evidence:            [EvidenceReference(...), EvidenceReference(...)]
hypothesized_propagation:       "Sustained agent workloads plausibly increase orchestration/
                                 inference/memory/networking demand."
candidate_exposed_entities:     ("COMPANY-CHIPMAKER-1", "COMPANY-CLOUD-INFRA-2")
validation_status:              PROMOTED_TO_RESEARCH
```

The lead never states `"COMPANY-CHIPMAKER-1 definitely benefits"` — `candidate_exposed_entities`
is a plain tuple of company_ids the hypothesis names as *plausibly* exposed, not a scored or
ranked claim, and carries no field that could be mistaken for a causal conclusion. Handoff to
Causal Analyst is exactly that: a real `ChangeCandidate`/lead-derived observed-change input the
existing `CausalAnalyst` role already knows how to consume (`causal_analyst.py`'s existing
`ObservedChange` construction path) — no new causal-graph infrastructure, no
`Cross-Company Causal Graph` (explicitly out of scope), and no new interface on the Causal
Analyst side. This document does not design what happens after handoff.

## 10. Attention handoff

**V1 adds no Attention-shaped field to the lead schema at all — not even a minimal one.**
`docs/ENGINE_SPEC.md` §82.9 is explicit that Attention has *no persisted schema and no learned
model* today; adding `DO_NOT_RESEARCH_NOW`/`EXPLORE`/`PROMOTE_TO_RESEARCH` now would mean this
Discovery-domain design silently authoring the missing Attention schema by the back door —
precisely the "coupling the lead schema to a future task system" the task warns against, and
exactly the kind of premature schema `docs/ENGINE_SPEC.md` §82.10 already refuses to authorize
(`AnalysisTask`). **The handoff is `validation_status = PROMOTED_TO_RESEARCH` itself, and nothing
more** — the exact same shape Thesis Watch already uses (`TRIGGER_REEVALUATION` is a persisted
signal for a later, separate consumer; Thesis Watch does not decide what that consumer does).
A future Attention design slice, whenever it exists, reads `PROMOTED_TO_RESEARCH` leads
(`ChangeCandidateRepository.for_company`'s own query-method precedent applies directly: a
`for_status`/`for_validation_status` accessor, added only when that real consumer exists) exactly
as it would read a `PROMOTED` `ChangeCandidate` — no coupling either component to a system that
does not exist yet.

## 11. Relationship to ChangeCandidate

**A lead never becomes a `ChangeCandidate` object; the two schemas are structurally
incompatible by design (§2), and no lead is ever coerced into one.** The boundary, stated
precisely:

```text
Lead stays open-world              when no stable metric_id/comparability frame exists yet for
                                    the claimed state -- the ordinary, expected V1 case
                                    (e.g. "new workload exists" has no metric yet).

Lead's underlying finding becomes  once downstream research (Causal Analyst, a future metric-
a genuine, separate                definition effort) identifies a specific metric_id, a
ChangeCandidate input             specific baseline, and a specific observed change -- at
                                    that point ordinary Change Discovery (unchanged) is the
                                    right representation GOING FORWARD, via an ordinary new
                                    call to ChangeDiscoveryEngine.evaluate() with the newly
                                    identified metric.

Lead remains its own,              when the claimed state matters as evidence/context but
permanent evidence/research        never resolves into a trackable metric (e.g. a one-time
object, indefinitely              regulatory event with no ongoing quantity to monitor).
```

**Not built in V1:** any automatic "graduation" mechanism or a `graduated_to_change_candidate_id`
field (§5) — nothing produces one yet, and building the field first would be schema with no
caller, the exact anti-pattern already named and avoided for `ThesisWatchEvaluation`/
`methodology_versions`. When a real graduation flow exists, it is an *addition* to this schema,
not a redesign of it (the same non-breaking-addition pattern `get_by_signal` used for
`ThesisWatchEvaluationRepository`).

## 12. First producer / source scope

Inspected what evidence ingestion already exists: `point_in_time.documents.SourceDocumentRepository`/
`SourceChunkRepository` (shipped, source-agnostic), and `change_discovery.materiality
.SOURCE_TYPE_EVIDENCE_TIER` — a **free-text** `source_type` string (not a closed enum, confirmed
by `evidence_quality_for_source_type`'s own `.get(source_type, UNKNOWN)` fallback) already tiering
`REGULATORY_FILING`/`EARNINGS_RELEASE`/`GOVERNMENT_DATABASE`/`OFFICIAL_CONTRACT_REGISTRY` (HIGH),
`TRANSCRIPT`/`SECONDARY_REPORTING` (MEDIUM), `ANALYST_RESEARCH`/`COMMUNITY_SOCIAL` (LOW).

**First real V1 producer: an LLM-assisted extraction pass over already-ingested
`EARNINGS_RELEASE`/`TRANSCRIPT` source documents**, asking one narrow, schema-constrained
question per document — "does this document describe a state, behavior, or relationship that
does not correspond to any metric_id this engine currently monitors for this company?" — not an
internet-scale crawler, not a new ingestion pipeline (reuses whatever transcripts/filings are
already in `SourceDocumentRepository`), and bounded to a fixed, small, already-trusted source
tier. This is deliberately the **narrowest** real producer, not the most complete one: it misses
company blogs, developer docs, and social/industry chatter (the source types the task's own
example list names as often carrying the *earliest* signal) — recorded as a known, explicit
V1 scope limitation, not silently assumed away. **One small, non-blocking gap found:** the
"COMPANY_BLOG"/"PRODUCT_ANNOUNCEMENT"/"DEVELOPER_DOCS" source types this future producer would
eventually want are not yet present in `SOURCE_TYPE_EVIDENCE_TIER` — since that dict is a plain
data table (not a schema), extending it is a data addition, not a schema change, and is deferred
to the slice that actually adds that source, not decided here.

The prospective question this design must be able to answer (per instruction): *what is the
smallest real open-world scanning process we could run prospectively and measure?* — exactly the
one just described: a fixed, already-ingested document set, one schema-constrained extraction
question, run forward in time and measured (§15), not reconstructed in hindsight around Meta
Muse.

## 13. PIT / provenance requirements

Reuses the existing convention exactly — `publicly_available_at`/`ingested_at`/`recorded_at`,
the same three-field shape `ResearchClaim` already uses (no `as_of_time`/`detected_at` needed:
a lead is FACT-evidence-grounded like a claim, not a derived computation like `ChangeCandidate`/
`ThesisWatchEvaluation`, so it follows the FACT-record precedent, not the DERIVED-record one).
`RESEARCH_AS_OF(T)` replay must be able to answer "was this lead observable/surfaced by T" using
`publicly_available_at`; `OPERATIONAL_REPLAY_AS_OF(T)` must be able to answer "did this engine
actually know about it by T" using `recorded_at` — no new PIT mechanism, `point_in_time.temporal`'s
existing `AsOfMode`/`resolve_current_per_key` machinery applies unmodified once a real repository
exists (not designed in this document — §16).

## 14. Missed-discovery / postmortem requirements

This is the requirement the task calls essential, and it is answerable **only** because §4-§13
already establish a real, timestamped, evidence-linked, non-mutating record chain. A future
postmortem asking "was development D observable at T0" walks exactly this chain, stage by stage,
attributing the miss to whichever stage's own record is missing or negative:

```text
source coverage failure     no SourceDocument for D exists with publicly_available_at <= T0
                             at all -- nothing downstream could have seen it (§12's scope
                             limitation is the expected, honest source of most of these).

discovery failure           a real SourceDocument exists, but no OpenWorldDiscoveryLead
                             references it as supporting_evidence -- the producer (§12) ran
                             over that document and found nothing, or never ran over it.

validation failure           a lead exists and cites D, but validation_status = REJECTED or
                             UNMODELED_UNRESOLVED, and a postmortem later judges that
                             determination wrong given what was actually knowable at the time
                             (recorded rationale, §5, makes this judgment possible).

attention failure            a lead exists with validation_status = PROMOTED_TO_RESEARCH but
                             was never picked up by whatever attention/research process
                             existed -- NOT this design's own object to record (§10); a future
                             Attention slice's own record is what a postmortem would need here.

causal reasoning failure      a lead was promoted and picked up, but Causal Analyst's own
                             later output failed to establish the propagation the lead's
                             hypothesized_propagation correctly anticipated -- Causal
                             Analyst's own existing records (not this design's) hold this.
```

V1 need only guarantee the first three stages are inspectable (its own scope); the last two are
explicitly other components' future responsibility to make inspectable, not something this
design can or should retrofit onto them.

## 15. Prospective evaluation / baseline

**Reuses `research_timing`'s own already-shipped "preregister-then-select, zero access to
later-realized outcomes" discipline** (`rejected_idea_audit.py`'s `RejectedIdeaAuditSample`/
`RejectedIdeaAuditDraw`) rather than inventing a new evaluation methodology:

```text
1. Preregister, before the window starts: the fixed source set (§12's document population),
   the time window, and the extraction question -- exactly like a RejectedIdeaAuditSample
   freezes its population definition ex ante.
2. Run the V1 producer forward across the window (never reconstructed in hindsight).
3. Record: leads surfaced, leads PROMOTED_TO_RESEARCH, and (after the window closes,
   completely separately) which surfaced claimed states turned out to matter materially --
   using ONLY information available after the window, mirroring the audit module's own
   "zero access to any candidate's later-realized outcome" rule during the draw itself.
4. Compare against the simple baseline named in the task: the same fixed source bundle, fed
   to a frontier LLM with a generic "what important new developments occurred?" prompt --
   no schema, no evidence-linkage, no validation gate.
5. The engine earns its complexity (§82.8) only if it demonstrably beats that baseline on
   false-positive burden and/or time-to-discovery over the same window and source set -- not
   merely by surfacing Meta Muse in hindsight.
```

**No universal novelty score, no universal edge score** (explicit non-goals) — the comparison
above is outcome-counting (did a later-material development get surfaced, how much noise came
with it), never a single blended metric.

## 16. First implementation slice

**The task's own illustrative A/B/C/D decomposition is not adopted mechanically — it is
re-derived against this project's own established bar (`methodology_versions`/`ThesisWatchEvaluation`
Slice A/B precedent: a schema slice is only ripe when it has both real, present data AND a real
caller in the same slice; a schema slice with no producer would be exactly the "empty
infrastructure" pattern already rejected twice in this project).**

```text
Slice A -- OpenWorldDiscoveryLead schema + repository, together with the narrow V1 producer
           (§12) in the SAME slice, not split apart. Rationale: unlike ThesisWatchEvaluation
           (where the schema had ChangeCandidate/ExpectedEvent already producing real objects
           to reference), a bare OpenWorldDiscoveryLead schema with no producer would have zero
           real rows and zero real caller -- schema for its own sake. Bundling the schema with
           the one narrow producer (§12) is the smallest slice that is not empty infrastructure.

Slice B -- the prospective evaluation harness (§15), run against Slice A's real output over a
           real forward-looking window. Deliberately AFTER Slice A produces real leads, not
           designed in the abstract first.

Slice C -- causal-propagation handoff wiring (§9) to the existing Causal Analyst, once Slice A
           has produced at least one real PROMOTED_TO_RESEARCH lead worth handing off --
           mirrors Thesis Watch's own Slice C precedent (a caller-integration slice that waits
           for its own blocking question, here "does a real lead exist yet," to resolve itself
           through Slice A actually running, not through speculation).

Slice D -- Attention-side consumption of PROMOTED_TO_RESEARCH leads -- explicitly NOT this
           project's to schedule; owned by whatever future Attention design slice exists,
           consuming an already-stable §10 contract this design does not otherwise touch.
```

## 17. Explicit non-goals (all confirmed absent from §5-§16 above)

Cross-Company Causal Graph; generic world-model ontology; generic event bus; `AnalysisTask`;
`CognitionAssignment`; learned Attention router; portfolio optimizer; Opportunity Cost; Thesis
Watch changes; generic knowledge graph; autonomous trading; arbitrary web crawler; universal
novelty score; universal edge score.

## 18. Unresolved methodology questions (not decided here)

1. **Whether `OpenWorldDiscoveryLead` should be a `ResearchClaim` subtype/wrapper rather than a
   sibling schema** (§5) — both are evidence-grounded INFERENCE records; unifying them might
   avoid a second near-duplicate schema, but `ResearchClaim`'s own docstring reserves its shape
   for the seven named Phase 5 analyst roles specifically, and `OpenWorldDiscoveryLead` needs
   fields (`hypothesized_propagation`, `candidate_exposed_entities`, `validation_status`) that
   claim shape does not have a place for today. Left open; Slice A's own implementation review
   should decide, not this design.
2. **What counts as sufficient evidence for `PROMOTED_TO_RESEARCH` versus `UNMODELED_UNRESOLVED`**
   — this design deliberately does not specify a materiality-style rule (mirroring Change
   Discovery's own `MaterialityRuleFn` being an explicit, undecided, caller-supplied hook, per
   `docs/IMPLEMENTATION_PLAN.md`'s own "exact materiality thresholds... remain open" precedent).
   This is real, undecided methodology, not an implementation detail — likely needs its own
   Method Change RFC once Slice A's producer exists to give it real cases to calibrate against.
3. **Whether `discovery_type` should ever close into an enum, and when** (§6) — deferred until
   more than one real discovery type is observed.
4. **The automatic "same underlying state" detection gap** (§8) — V1 relies on a human/analyst
   asserting `previous_lead_id`; whether this needs to become automatic (and if so, on what
   basis, still never fuzzy/semantic matching per instruction) is unresolved.
5. **Whether `security_id`/`company_id` being `Optional` on a lead creates any downstream
   friction** for whatever eventually consumes `PROMOTED_TO_RESEARCH` leads (Causal Analyst,
   a future graduation path) — not exercised by any shipped consumer yet, so not resolvable by
   inspection today.

---

## Final decision

```text
READY FOR A NARROW IMPLEMENTATION SLICE
```

**Exact first slice:** Slice A (§16) — `OpenWorldDiscoveryLead` schema + repository, bundled with
the single narrow producer (§12: an LLM-assisted extraction pass over already-ingested
`EARNINGS_RELEASE`/`TRANSCRIPT` `SourceDocument`s, asking one schema-constrained "does this
describe a state outside our current monitored model" question), together — not the schema
alone, since a schema with no real producer in the same slice would repeat the "empty
infrastructure" mistake this project has already identified and avoided twice. Slices B/C/D
(§16) each wait on Slice A actually producing real leads before their own designs are finalized,
matching this project's own established pattern of not designing a downstream slice in the
abstract before its upstream dependency is real.

**Confirmation:** this document introduces no production code, no database/table migration, and
no change to `docs/ENGINE_SPEC.md` or any other canonical methodology text. §18's five open
questions are recorded as genuinely undecided, not silently resolved by this design.
