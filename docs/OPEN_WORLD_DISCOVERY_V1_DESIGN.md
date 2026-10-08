# Open-World Discovery V1 — Design (Design Only)

**Status:** Design only. No production code, schema, or migration exists yet. This document
does not modify canonical methodology — it identifies what a future Method Change RFC would
need to cover, and is explicit everywhere it is proposing rather than deciding.

**Implementation status (reconciled 2026-10-08, S0a):** implemented in `src/investment_engine/open_world_discovery/` (commit `7fe7302`), merged to `master` in `d2f0307` (2026-09-24); the evaluation harness and corpus followed in `58186a9` and `568b724`. The status sentence above is preserved unchanged as this document's state when it was written.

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

**Revised (Round 2 correction):** the original draft's `HYPOTHESIS` category
(`hypothesized_propagation`/`candidate_exposed_entities`) is removed from the foundational lead
entirely — see §5/§9's own corrections. What remains is the boundary the V1 capture slice
actually needs, and it is unchanged in substance: `docs/ENGINE_SPEC.md` §82.3/I3 ("cognition is
not evidence") and `docs/data_model.md` §1's FACT/DERIVED/INFERENCE/JUDGMENT categorization are
not reopened. Verified directly against `research/claims.py`'s already-shipped
`ResearchClaim`/`EvidenceReference`, which already implements precisely the "a claim references
evidence by id; the claim's text/interpretation is never itself evidence" boundary this design
needs:

```text
EVIDENCE     a real EvidenceReference (source_id [+ source_chunk_id/source_content_hash]) --
             a pointer to an actual ingested source_document, never the evidence itself.
             An LLM asserting "this seems novel" is not evidence and cannot substitute for one.

CLAIMED STATE   what the evidence is asserted to show -- an INFERENCE-category description
             of an observed state (e.g. "Company X's Q3 filing describes usage of feature Y
             exceeding Z, not represented by any currently monitored metric") -- the
             producer's one interpretive act: recognizing the state is unmodeled. This is the
             entire cognitive content V1 persists.

LEAD (the persisted OpenWorldDiscoveryLead)   the evidence-grounded record of that claimed
             state -- MetricValueCategory.INFERENCE, never promoted to FACT, exactly like
             every other Phase 5 analyst output. Owns NOTHING beyond the observation itself
             (§1 below): no validation lifecycle, no propagation hypothesis, no exposed-entity
             guess.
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
- **Preserving an observation without coercing it into an immediate accept/reject decision**
  (revised, §7): V1 makes no accept/reject determination at capture time at all — a lead simply
  *is*, permanently, once observed. An in-memory-only result would force some other process to
  either act on it immediately or lose it; persistence is what lets "this appears important, but
  we have not yet judged it" be held at all, with no judgment forced at the moment of capture.

## 5. Minimal schema, if justified

**Rewritten (Round 2 correction).** The original draft's `LeadValidationStatus`/
`validation_status`/`validation_rationale`/`hypothesized_propagation`/
`candidate_exposed_entities`/`previous_lead_id`/`discovery_type` are ALL removed from the
foundational record — each is addressed individually below. What remains is deliberately the
smallest object that represents *"a discovery observation was surfaced at a point in time,
grounded in real evidence"* and nothing more.

**Why the validation lifecycle does not belong on this record at all (not merely "not yet
decided"):** every status-bearing record already shipped in this codebase decides its status
**once, at construction, from information available at that moment** — `ChangeCandidate.status`
(materiality already assessed by the time the object exists), `ExpectedEvent.resolution_status`
(the resolution already known), `ThesisWatchEvaluation.result` (the trigger rule already
applied). None of them represents "we observed something and will decide what it means later" —
that determination is made by a *separate*, subsequent step consuming the base record, never
baked into the base record's own construction. A discovery-time capture object that also carries
a not-yet-decided `validation_status` would be the first record in this codebase whose own
"decided-once" field is set to a placeholder at construction, which is a genuine category
error, not a stylistic one: it conflates *what was observed* with *what we conclude about it*,
the exact two categories `docs/data_model.md` §1 requires kept separate at the field level. The
correct shape is not "add a not-yet-decided status field," it is "do not put that field on this
record at all" — a future, separate assessment record (mirroring `HumanDecision` reviewing a
`ThesisVersion`, or `ThesisWatchEvaluation` reviewing a `ThesisVersion` + signal) is what
consumes an `OpenWorldDiscoveryLead` once promotion methodology is actually defined. This design
does not design that future record (per instruction) beyond naming the precedent it will follow.

```python
@dataclass(frozen=True)
class OpenWorldDiscoveryLead:
    """One permanent, immutable record of a DISCOVERY OBSERVATION: evidence
    was found that describes a state not representable by any currently
    monitored metric/company-state. Owns nothing beyond the observation
    itself -- no validation lifecycle, no propagation hypothesis, no
    exposed-entity guess, no discovery-type discriminator (see this
    module's own docstring for why each was removed from the original
    draft). A future, separate assessment record -- not designed here --
    will consume this one, mirroring how HumanDecision/ThesisWatchEvaluation
    already consume ThesisVersion without ThesisVersion itself carrying a
    decision field.

    Modeled on ResearchClaim's own shape (research/claims.py) -- reuses
    EvidenceReference rather than inventing a parallel evidence pointer,
    and follows the identical `publicly_available_at`/`ingested_at`/
    `recorded_at` FACT-record timing shape, not ChangeCandidate/
    ThesisWatchEvaluation's DERIVED-record shape (§13).
    """

    open_world_discovery_lead_id: str
    run_id: str
    methodology_version: str

    # Optional, NOT required -- unlike ChangeCandidate, a lead may exist
    # before any specific company/security is identified at all (§4 below).
    company_id: Optional[str]
    security_id: Optional[str]

    claimed_state: str                                  # the one interpretive act (§3)
    supporting_evidence: tuple[EvidenceReference, ...]   # non-empty -- required, §3/§B

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    # Required, not Optional: this producer is always LLM-assisted (§F/§G);
    # there is no deterministic-only V1 path that would leave these unset.
    # Matches docs/data_model.md §1's INFERENCE-row minimum contract
    # ("must carry model, model_version, prompt_version, input_hash").
    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
```

Removed from the original draft, field by field, with the reason:

- **`discovery_type` removed entirely** — see §6. Every V1 lead is definitionally a state-
  inception observation (the only producer that exists creates only that kind); a single-member
  discriminator on every row carries zero information and can be reintroduced, additively, the
  day a second real discovery type exists — the same "add only when a second real case exists"
  discipline already applied to `ThesisWatchEvaluationRepository.get_by_signal()`.
- **`counterevidence` removed** — nothing in the V1 producer (§F/§G) ever proposes
  counterevidence; keeping an always-empty field is exactly "add fields for imagined future
  consumers," which the instruction forbids. Add it back the day a real producer populates it.
- **`hypothesized_propagation`/`candidate_exposed_entities` removed** — the V1 producer is
  explicitly not asked to propose propagation mechanisms or exposed entities (§G); these fields
  would have zero real producer and zero real value in this slice. A future research step, not
  this capture slice, is where a propagation hypothesis belongs (§9's own revision).
- **`validation_status`/`validation_rationale` removed** — see this section's opening rationale.
  `PROMOTED_TO_RESEARCH`'s sufficiency threshold (flagged unresolved in the original draft) is
  therefore not a V1 capture blocker at all; it blocks only the later, separate promotion slice.
- **`previous_lead_id` removed** — its only motivating use in the original draft was "a later
  independent look at the same underlying state," which is exactly the cross-source
  same-state-equivalence question §8 leaves genuinely unresolved. A link field whose semantics
  are not actually defined is not a smaller schema, it is an underspecified one; removing it is
  the honest choice until same-state equivalence has a real, non-guessed definition. If a
  genuine exact-continuation use emerges (§8's replay/idempotency case, which is NOT the same
  thing), it is scoped and named precisely there instead.
- **No `investment_attractiveness`/`expected_return`/`materiality_score`/priority/Attention
  field of any kind** — unchanged from the original draft's reasoning (§10; `docs/ENGINE_SPEC.md`
  §82.6's anti-Goodhart extension).
- **No `graduated_to_change_candidate_id`** — unchanged reasoning (§11): nothing produces one
  yet; add it in the slice that builds the graduation path.

## 6. State-inception semantics

**Revised (Round 2 correction): `discovery_type` is removed from the schema entirely, not kept
as free text.** V1 supports exactly one discovery concept, `STATE_INCEPTION` — *a meaningful
state now exists that either did not previously exist or was not previously represented in the
engine* — and every V1 `OpenWorldDiscoveryLead` is definitionally an instance of it, since the
only producer that exists (§12) produces only that kind. A field whose value is identical on
every single row today carries zero discriminating information; it is schema for a distinction
that does not yet exist, which the instruction explicitly asks to avoid ("if every V1 lead is
definitionally state inception and adding the field has no current value... omit"). This is a
smaller choice than the original draft's free-text field, not merely a different one. The field
is added back — as a real, closed enum at that point, since a second concrete case would finally
justify a taxonomy, unlike today's `n=1` — the day a second real discovery-generating producer
exists with a genuinely different discovery concept to distinguish. Until then, "every
`OpenWorldDiscoveryLead` is a state-inception observation" is a fact about the object's identity,
not a field on it.

## 7. Lifecycle / status semantics

**Revised (Round 2 correction): `OpenWorldDiscoveryLead` owns no lifecycle/status semantics at
all.** The original draft's `LeadValidationStatus` (`PROMOTED_TO_RESEARCH`/`UNMODELED_UNRESOLVED`/
`REJECTED`) is removed from the foundational record for the reason given in §5's own opening
rationale: it conflated *what was observed* with *what we conclude about it*. Restated precisely
here because it is the single most consequential correction in this revision — every
status-bearing record already shipped in this codebase (`ChangeCandidate.status`,
`ExpectedEvent.resolution_status`, `MethodologyVersion`'s lineage-tail-derived "currently
adopted," `ThesisWatchEvaluation.result`) decides its status from a determination **already
made** by the time the record is constructed; none of them represents "observed now, will be
judged later." A lead's own lifecycle is therefore simply: **it exists, permanently, from the
moment it is recorded.** There is no `NEW`, no `VALIDATING`, no promotion state on this object at
all.

**What this defers, precisely:** a later, separate assessment of a lead — "is this real, is it
plausibly consequential, does it warrant research" — belongs to a **future, immutable
assessment record layered on top of a lead**, exactly mirroring how `HumanDecision` reviews a
`ThesisVersion` without `ThesisVersion` itself carrying a decision field, or how
`ThesisWatchEvaluation` reviews a `ThesisVersion` + signal pair without either input carrying the
evaluation's own result. That future record is **not designed in this document** — its own
promotion methodology (what counts as sufficient evidence, §18) is real, undecided methodology
that this capture slice does not need answered to exist. The original draft's `PROMOTED_TO_RESEARCH`
sufficiency-threshold question is therefore **not a V1 capture blocker** — it blocks only that
later, not-yet-designed promotion slice (§16's revised conclusion).

## 8. Deduplication strategy

**Revised again (Round 3 correction — the Round 2 text above was itself still wrong in one
concrete way, found by direct audit of the implementation, not merely restated here for
tidiness).** Round 2 correctly separated evidence independence from semantic dedup, but then
conflated a THIRD, different concept — evidence identity — with lead identity, by proposing
"a lead's primary evidence anchor `(source_id, source_chunk_id)`... a genuine, deterministic,
non-guessed identity the repository can enforce uniqueness against." **That was a real
implementation bug, not a documentation imprecision:** the shipped Slice A briefly enforced
exactly this, which made the producer's own "propose zero or more distinct observations" contract
structurally unsatisfiable whenever two genuinely different observations were grounded in the
same chunk — precisely the case this design's own §9 worked example (one transcript passage
implying both "a new workload exists" and "new capacity is being provisioned for it") requires to
work. Fixed. Four concepts, not two, must be kept distinct:

```text
EVIDENCE IDENTITY             which real SourceDocument/SourceChunk a reference points at.
                               Many-to-many with leads -- the SAME evidence may legitimately
                               ground several distinct leads. NEVER a uniqueness key on a lead.

LEAD IDENTITY                  open_world_discovery_lead_id -- the permanent primary key, one
                               per persisted observation. Enforced by ordinary duplicate-id
                               rejection, exactly like every other permanent id in this codebase.

EXTRACTION REPLAY IDENTITY     input_hash -- a deterministic fingerprint of the exact extraction
                               INPUT + CONFIGURATION (document version, the offered chunk set,
                               model_name/model_version/prompt_version/methodology_version),
                               computed ONCE per producer call and shared by every lead that call
                               produces. Deliberately excludes run_id/recorded_at -- re-invoking
                               the same extraction under a different run or at a different time
                               is still "the same extraction." open_world_discovery_lead_id is
                               derived from it as `{input_hash}-{index}` (index = the candidate's
                               own position in the model's response, never derived from
                               claimed_state wording), so exact replay collides on ordinary LEAD
                               identity -- no separate repository mechanism, no new query method,
                               needed for this at all.

SEMANTIC STATE EQUIVALENCE     whether two INDEPENDENTLY-sourced leads describe the same
                               real-world development. Genuinely unresolved, on purpose.
```

`point_in_time.evidence_lineage`'s independence-group machinery answers a fifth, related but
distinct question — *"are these evidence SOURCES genuinely independent corroboration, or is one
a derivative copy of another"* — and was never claimed to answer the semantic-state-equivalence
question either; that distinction from Round 2 stands unchanged.

**Exact/replay idempotency is solved via extraction replay identity, not evidence identity**
(corrected from Round 2's wrong mechanism): reprocessing the identical extraction input under
the identical configuration regenerates the identical `open_world_discovery_lead_id`s and
collides on the repository's ordinary permanent-id rejection. Two DIFFERENT leads sharing the
exact same evidence anchor are unconditionally accepted — evidence reuse is not an edge case to
tolerate, it is the expected, normal shape of a chunk grounding multiple distinct observations.

**Semantic state equivalence remains genuinely unresolved in V1, unchanged from Round 2's
conclusion, and `previous_lead_id` remains removed from the schema** (§5) — two independently-
sourced leads (a blog post and, three weeks later, an earnings call) may describe the *same*
underlying development, and V1 does **not** merge, link, or automatically detect this: doing so
would require exactly the semantic-fingerprint/embedding-based matching the instruction forbids.
Two such leads simply both exist, independently, as separate records — "acceptable initially,"
per instruction. A future cross-source linking mechanism, if one is ever justified, needs its own
real semantics (what makes two claimed states "the same state," decided by what process) — not a
placeholder field speculatively added now.

**The zero-lead-replay gap is accepted, not solved, and no extraction-run schema is added to
close it:** if an extraction produces zero leads, there is nothing to collide on, so replaying it
is undetectable as "already attempted" (it simply produces zero leads again, harmlessly). No real
caller needs to answer "did we already scan this with zero results" today; adding a persisted
extraction-run record to support that would be exactly the speculative, no-real-consumer
infrastructure this project has repeatedly declined to build ahead of need elsewhere.

## 9. Causal-propagation handoff

**Revised (Round 2 correction): removed from V1's own scope entirely, not merely constrained.**
The original draft's `hypothesized_propagation`/`candidate_exposed_entities` fields are removed
from the foundational schema (§5) because the V1 capture producer (§F/§G) is not asked to
propose a propagation mechanism or an exposed-entity guess at all — there is no real producer in
this slice that would ever populate them, which is exactly the "empty field with no real
producer" pattern this project has already learned to avoid. The underlying principle from the
original draft is unchanged and still governs any *future* slice that does add a propagation
hypothesis: Causal Analyst (§26-27, shipped) owns validating any causal claim, per
`docs/ENGINE_SPEC.md` §82.4 ("research describes reality; portfolio logic consumes research"
generalizes directly — a Discovery-domain component may not manufacture a World/Causal
Model-domain conclusion), and a lead must never state a causal conclusion
(`"COMPANY-CHIPMAKER-1 definitely benefits"`) even when a propagation field exists. This
document does not design that future field or its handoff contract — only records that the
principle it must obey is already fixed by canon, whenever it is built.

## 10. Attention handoff

**Revised (Round 2 correction): with `validation_status` removed from the lead entirely (§7),
there is no "promoted" state on this object for Attention to read at all — V1 has no Attention
handoff, and does not need one yet.** `docs/ENGINE_SPEC.md` §82.9 is explicit that Attention has
*no persisted schema and no learned model* today; adding `DO_NOT_RESEARCH_NOW`/`EXPLORE`/
`PROMOTE_TO_RESEARCH` to this record — or even a `validation_status` a future Attention step
could key off of — would mean this Discovery-domain design silently authoring the missing
Attention schema by the back door, precisely what the task warns against, and exactly the kind
of premature schema `docs/ENGINE_SPEC.md` §82.10 already refuses to authorize (`AnalysisTask`).
**The correct V1 answer is not "the handoff is a specific field's value" (as the original draft
proposed with `PROMOTED_TO_RESEARCH`) — it is that no handoff exists in this slice at all.**
Once the future promotion/assessment record (§7) exists and defines its own real output vocabulary,
*that* record — not the base lead — is what a future Attention design slice would read, exactly
as Thesis Watch's `ThesisWatchEvaluation.result = TRIGGER_REEVALUATION` (a separate record layered
on `ThesisVersion`) is the signal a downstream consumer reads, never `ThesisVersion` itself.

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

validation failure           (revised, §7) a lead exists and cites D, but the SEPARATE, future
                             assessment record layered on top of it (not designed in this
                             document) reached a determination a postmortem later judges wrong
                             given what was actually knowable at the time -- this stage's own
                             inspectability is that future slice's responsibility, not this
                             capture slice's; V1 guarantees only that the lead itself exists to
                             be assessed.

attention failure            (revised, §10) a lead was assessed favorably by that future
                             record but was never picked up by whatever attention/research
                             process existed -- NOT this design's own object to record; a
                             future Attention slice's own record is what a postmortem would
                             need here.

causal reasoning failure      a lead (or its later assessment) was picked up, but Causal
                             Analyst's own later output failed to establish a propagation a
                             human/analyst had anticipated -- Causal Analyst's own existing
                             records (not this design's) hold this.
```

**V1 need only guarantee the first two stages are inspectable (its own scope)** — narrower than
the original draft's three, since §7's correction moved the validation determination itself out
of this capture slice entirely. The remaining three are explicitly other, future components'
responsibility to make inspectable, not something this design can or should retrofit onto them.

## 15. Prospective evaluation / baseline

**Reuses `research_timing`'s own already-shipped "preregister-then-select, zero access to
later-realized outcomes" discipline** (`rejected_idea_audit.py`'s `RejectedIdeaAuditSample`/
`RejectedIdeaAuditDraw`) rather than inventing a new evaluation methodology:

```text
1. Preregister, before the window starts: the fixed source set (§12's document population),
   the time window, and the extraction question -- exactly like a RejectedIdeaAuditSample
   freezes its population definition ex ante.
2. Run the V1 producer forward across the window (never reconstructed in hindsight).
3. Record: leads surfaced (this slice's own full output, since V1 makes no promote/reject
   determination at all, §7), and (after the window closes, completely separately) which
   surfaced claimed states turned out to matter materially -- using ONLY information available
   after the window, mirroring the audit module's own "zero access to any candidate's
   later-realized outcome" rule during the draw itself.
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

**Revised (Round 2 correction), narrower than the original draft's four-slice plan, since §7's
correction removes an entire slice's worth of undesigned methodology (promotion) from V1's
critical path entirely.**

```text
Slice A (THIS TASK) -- fixed existing SourceDocument -> evidence-grounded LLM extraction ->
           immutable OpenWorldDiscoveryLead. Schema + repository + the one narrow producer
           (§12), together, not split apart -- unlike ThesisWatchEvaluation (where the schema
           had ChangeCandidate/ExpectedEvent already producing real objects to reference), a
           bare OpenWorldDiscoveryLead schema with no producer would have zero real rows and
           zero real caller. No promotion. No rejection. No Attention routing. No causal-
           propagation validation. This alone is enough to begin collecting real, timestamped,
           evidence-grounded prospective data (§15) -- it does not need the later slices below
           to be useful.

Slice B (future, not this task) -- the prospective evaluation harness (§15), run against
           Slice A's real output over a real forward-looking window. Deliberately AFTER Slice A
           produces real leads, not designed in the abstract first.

Slice C (future, not this task, and not yet scoped) -- the promotion/assessment record §7
           defers -- what counts as sufficient evidence to warrant research, represented as a
           separate, immutable record layered on Slice A's leads (mirroring HumanDecision/
           ThesisWatchEvaluation's own precedent). Requires its own real methodology decision
           (§18) once Slice A has produced real leads to calibrate against; not designable in
           the abstract before that data exists.

Slice D (future, not this task) -- causal-propagation handoff (§9) and Attention-side
           consumption (§10), each gated on Slice C actually existing and producing a real
           "promoted" determination to hand off -- neither is this project's to schedule yet.
```

## 17. Explicit non-goals (all confirmed absent from §5-§16 above)

Cross-Company Causal Graph; generic world-model ontology; generic event bus; `AnalysisTask`;
`CognitionAssignment`; learned Attention router; portfolio optimizer; Opportunity Cost; Thesis
Watch changes; generic knowledge graph; autonomous trading; arbitrary web crawler; universal
novelty score; universal edge score.

## 18. Unresolved methodology questions (not decided here)

**Revised (Round 2 correction):** question 2 below is now explicitly **not a V1 capture
blocker** (§7's correction) — it blocks only the future promotion slice (§16 Slice C). The
`previous_lead_id` question is removed as its own item since the field itself was removed (§5,
§8) rather than left as an open question about its semantics.

1. **Whether `OpenWorldDiscoveryLead` should be a `ResearchClaim` subtype/wrapper rather than a
   sibling schema** (§5) — both are evidence-grounded INFERENCE records; unifying them might
   avoid a second near-duplicate schema, but `ResearchClaim`'s own docstring reserves its shape
   for the seven named Phase 5 analyst roles specifically. With the schema now reduced to
   `claimed_state` + `supporting_evidence` + identity/PIT/model-provenance fields (§5), the case
   for reuse is *stronger* than in the original draft (there is less left that `ResearchClaim`
   doesn't already provide) — still left open for Slice A's own implementation review to decide,
   not this design, but flagged as worth a harder look than before.
2. **What counts as sufficient evidence to warrant a future "promote to research" determination**
   (§7's deferred assessment record) — explicitly **does not block V1 capture**. Real, undecided
   methodology (mirroring Change Discovery's own `MaterialityRuleFn` being an explicit,
   undecided, caller-supplied hook) — likely needs its own Method Change RFC once Slice A's
   producer exists to give it real cases to calibrate against, not before.
3. **Whether a `discovery_type` discriminator should ever be reintroduced, and when** (§6) —
   deferred until a second real discovery-generating producer exists with a genuinely different
   concept to distinguish.
4. **The cross-source same-state-equivalence gap** (§8) — genuinely unresolved in V1; two
   independent sources may produce two separate leads about the same underlying development,
   and nothing links them. Whether this needs a real, non-guessed linking mechanism, and what
   its semantics would be, is unresolved.
5. **Whether `security_id`/`company_id` being `Optional` on a lead creates any downstream
   friction** for whatever eventually consumes leads (a future assessment record, Causal
   Analyst, a future graduation path) — not exercised by any shipped consumer yet, so not
   resolvable by inspection today.

---

## Final decision

```text
READY FOR A NARROW IMPLEMENTATION SLICE
```

**Exact first slice:** Slice A (§16) — `fixed existing SourceDocument -> evidence-grounded LLM
extraction -> immutable OpenWorldDiscoveryLead`. Schema + repository + the single narrow
producer (§12: an LLM-assisted extraction pass over already-ingested `EARNINGS_RELEASE`/
`TRANSCRIPT` `SourceDocument`s, asking one schema-constrained "does this describe a state outside
our current monitored model" question), together — not the schema alone, since a schema with no
real producer in the same slice would repeat the "empty infrastructure" mistake this project has
already identified and avoided twice. No promotion, no rejection, no Attention routing, no
causal-propagation validation — Slice A alone is sufficient to begin collecting real,
timestamped, evidence-grounded prospective data (§15), which is the actual near-term goal.
Slices B/C/D (§16) each wait on Slice A actually producing real leads — and, for Slice C
specifically, on a real, separately-scoped promotion-methodology decision (§18 item 2) — before
their own designs are finalized, matching this project's own established pattern of not
designing a downstream slice, or its methodology, in the abstract before its upstream dependency
is real.

**Confirmation:** this document introduces no production code, no database/table migration, and
no change to `docs/ENGINE_SPEC.md` or any other canonical methodology text. §18's five open
questions are recorded as genuinely undecided, not silently resolved by this design.
