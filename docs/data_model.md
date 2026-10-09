# Data Model

**Phase:** 0 (§73, §79). **Source of truth:** `docs/ENGINE_SPEC.md`, especially §3.1–3.3 (point-in-time correctness, fact/calculation/interpretation separation, `UNKNOWN` as legitimate output), §9 (evidence provenance), §17–21 (company state and change schema), §67 (core tables), §81 (V2.2 adversarial design addendum), and §82 (V2.4 compressed-core architecture addendum). Consistent with `docs/target_architecture.md`, `docs/security.md`, and `docs/IMPLEMENTATION_PLAN.md`.

**Active methodology:** `methodology_v2.5` (`docs/ENGINE_SPEC.md` §83, approved with amendments 2026-10-08), superseding `methodology_v2.4`. Its new schemas land only in their own gated stages (`ENGINE_SPEC.md` §83.14, D17); none is added here. `methodology_v2.4` (`docs/ENGINE_SPEC.md` §82, approved 2026-09-23) superseded `methodology_v2.2` directly (`methodology_v2.3` was never adopted as an active version). §10 below states this document's `methodology_v2.4` implications; it authorizes no new production schema beyond documenting two already-shipped schemas' own semantics — `portfolio_snapshots`/`positions` (§10.4) and, now implemented, `methodology_versions` (§10.6).

This document defines the logical data model: entities, their category (fact vs. derived vs. inference vs. judgment), the point-in-time/bitemporal fields each requires, and immutability rules. It does not choose a physical schema (column types, indexes) beyond what's needed to state these rules — that is implementation-phase work, done against the recommended DuckDB + Parquet backend behind repository interfaces (§66), and does not change based on which storage engine is chosen.

---

## 1. Four categories every record must be tagged with

Per `CLAUDE.md`'s engineering principles ("Separate: raw facts / derived metrics / model inference / human judgment") and spec §3.2 (fact vs. calculation vs. interpretation) and §47 (`MODEL_JUDGMENT`, `HUMAN_JUDGMENT`, `SUBSEQUENT_EVIDENCE`, `EVENTUAL_OUTCOME` stored separately):

| Category | Definition | Example | Rule |
|---|---|---|---|
| **FACT** | A faithfully captured, source-grounded observation or assertion — *"the source reports X"* — not a claim that X is objectively true. See §1.1. | "10-Q filed 2026-08-01 states funded backlog = $420M" | Must carry provenance and evidence-anchor fields (§1.2). Never overwritten; corrections/restatements are new rows, never edits. |
| **DERIVED** | A deterministic, reproducible calculation over FACT (and/or other DERIVED) records | "Funded backlog increased 46.3% YoY" | Must be reproducible from its inputs plus `methodology_version`; no LLM involved. |
| **INFERENCE** | An LLM-produced interpretation, causal claim, reliability assessment, or judgment about FACT/DERIVED records | "The increase may imply accelerating demand" | Must carry `model`, `model_version`, `prompt_version`, `input_hash`, `confidence`, and — per §34 — `facts`, `inferences`, `unknowns`, `contradicting_evidence`, `source_ids`. Never promoted to FACT. |
| **JUDGMENT** | A human decision, label, or override | A `PROMOTE` label; a `TRIM` decision | Must carry the human's stated reason and timestamp; never auto-generated (§48, §41). |

**Hard rule (§3.2, `CLAUDE.md`):** the database schema must keep these four categories separable at the field level, not just at the table level. A composite record like `theses`/`thesis_versions` (§39) contains fields from all four categories in one logical object — each field within it must still carry (implicitly via its owning sub-table/column, or explicitly via a `category` tag) which of the four it is. Collapsing an INFERENCE field into the same undifferentiated bucket as a FACT field would violate this rule even if the record as a whole "looks like" one table.

### 1.1 The epistemic meaning of FACT is "source-reported," not "world-true"

A sourced statement is not thereby objectively true. This system must represent the distinction between:

- **"The source reports X"** — a company press release states record bookings; an analyst estimate states a probability; a transcript quotes an executive's claim. This is what a FACT row asserts.
- **"X is objectively true"** — a claim this system does not and cannot make merely by having captured a source's statement.

**Successful extraction must never be silently read as truth-verification.** An Evidence Extractor call that cleanly parses "the company reports record bookings" out of a press release has succeeded at extraction — it has not thereby established that bookings actually set a record. Company statements, analyst estimates, press releases, and every other tier of the evidence hierarchy (§9) are captured as **claims attributable to their source**, with that source's identity and type preserved precisely so downstream reasoning can weigh them accordingly (§9's tiered ordering — regulatory filings above community sources — exists exactly because sources are not equally reliable, which would be meaningless if FACT rows already meant "verified true").

Reliability/corroboration assessment (e.g., does an independent source agree; does the evidence hierarchy tier suggest higher trust; does the Causal Analyst's `evidence_quality` judgment flag it as weak) is a **separate, explicitly DERIVED or INFERENCE** signal layered on top of a FACT row — it never rewrites or upgrades the FACT row itself. Two sources disagreeing about the same effective-time fact is exactly the `CONFLICTING_EVIDENCE` state §3.3 requires the system to be able to hold, not a case to be silently resolved by picking one source and calling it "the fact."

The category name **`FACT`** is retained (it matches the spec's own §3.2 terminology and the `docs/IMPLEMENTATION_PLAN.md`/`docs/target_architecture.md` usage already in place), but its meaning throughout this document set is this source-grounded, non-infallible sense — never "ground truth."

### 1.2 Provenance and evidence-anchor fields (per `docs/security.md` §1, correction re: traceability)

Every FACT row must carry enough to trace the claim back to the exact source evidence that supports it, not merely to the document as a whole:

- `source_id` — the *logical* source document/feed series (stable across corrections — e.g. "10-Q-ACME-Q2-2026")
- `document_version_id` — the *immutable* identity of the exact ingested document version a claim cites (reconciled with the Phase 1 implementation: introduced to fix a gap where `source_id` alone was both the logical series identity and the version-lookup key, so a later correction filed under the same `source_id` could silently change which document an old evidence anchor resolved to). A FACT observation's `source_id` field (§6) and a `SourceChunk`'s document reference both hold a `document_version_id` value, not the logical series id — "Source X reported Y" must anchor to the precise version actually read, resolved via an exact, atemporal lookup that a later correction can never change.
- `source_type` — tier per the evidence hierarchy (§9)
- `source_date` — nominally the source's own date (see §2 below for why this alone is insufficient for point-in-time purposes)
- `document_location` — where within the source (§9)
- `source_chunk_id` / **locator** — the specific page, section, span, or chunk the claim was drawn from, not just the parent document
- `source_content_hash` — a content hash of the exact source chunk/span, so the anchor is verifiable even if the source document is later altered, re-hosted, or re-scraped
- `extractor_model_version` — which extraction model/version produced this candidate observation, for reproducibility and for revisiting extractions if a model is later found to be unreliable (ties to §59's model-lifecycle discipline)

This is what makes a downstream INFERENCE claim (e.g., a Causal Analyst's causal edge) traceable back to the precise evidence that supports it, rather than to a document-level citation a human would have to re-search to verify.

---

## 2. Seven time dimensions, with public availability kept separate from system ingestion

§3.1 names four fields: `effective_at`, `available_at`, `recorded_at`, `superseded_at`. An earlier version of this document collapsed "when information became obtainable by this system" and "when it was actually publicly/market available" into a single `available_at` field. **That conflation is wrong and is corrected here**, because it produces two distinct failure modes if left uncorrected:

1. Using system-ingestion time as the historical-investor leakage boundary would make a *late-ingested* document (e.g., a filing this system backfills today that was in fact public a year ago) look like it "wasn't available" to a historical research query run against last year — even though a real investor could have read it last year. This would make historical backtests artificially pessimistic about information that genuinely existed.
2. Conversely, using true public-availability time as the record of what *this engine* actually possessed at a past operational moment would overstate the system's own historical knowledge — the engine cannot claim to have "known" something at a past date merely because it was public then, if the engine hadn't ingested it yet.

These are two different questions requiring two different fields and two different query rules (§2.1). The seven dimensions:

| # | Dimension | Meaning | Field name |
|---|---|---|---|
| 1 | **Event/effective time** | When the underlying fact was true in the world (e.g., the fiscal quarter a metric describes) | `effective_at` |
| 2 | **Source publication time** | When the source document/data point was published or released by its originator | `source_published_at` |
| 3 | **Public/market information availability time** | When the information actually became obtainable by a reasonably diligent market participant — the *true historical* date, independent of when this engine happened to ingest it; exactness is governed by the availability envelope in §9.1 | `publicly_available_at` plus `public_availability_earliest` / `public_availability_latest` where needed |
| 4 | **System ingestion time** | When this system's ingestion pipeline actually fetched/received the raw source | `ingested_at` |
| 5 | **System recording time** | When this system persisted the resulting structured observation (after any extraction/validation), always ≥ `ingested_at` | `recorded_at` |
| 6 | **Revision/restatement time** | When a value was later corrected or restated | Represented by the **new row's own** `publicly_available_at` / `ingested_at` / `recorded_at` — a restatement is a new row, never an edit (see §3) |
| 7 | **Supersession time** | When a record stopped being the current/active view because a later revision replaced it — tracked separately for each of the two query modes below | `superseded_publicly_at`, `superseded_in_system_at` |

Dimensions 3–5 and 7 are where the correction lands: **`publicly_available_at` is set to the true historical public-availability date, regardless of when this system ingests or backfills the record.** Backfilling a document today does not change what date goes in `publicly_available_at` — it changes `ingested_at`/`recorded_at` (today), which are a separate pair of fields entirely. **Do not allow a historical backfill performed today to make old information appear unavailable until today's ingestion date** — that is precisely the bug this correction prevents.

Not every entity needs every dimension populated distinctly (e.g., a raw, never-revised source document has no meaningful revision/supersession time, and for a document ingested same-day, `ingested_at` and `publicly_available_at` may be close together — but they remain conceptually distinct fields, not merged). Which dimensions apply to which entity is stated per-entity in §5.

### 2.1 Two separate as-of query rules

**Research / backtesting query — "what could an investor reasonably have known at T?"** Uses public availability only, independent of this system's own ingestion history:

```
RESEARCH_AS_OF(T): a record R is visible if and only if
    R.publicly_available_at <= T
    AND (R.superseded_publicly_at IS NULL OR R.superseded_publicly_at > T)
```

This is the leakage boundary for historical evaluation, golden cases, and blind evaluation (§3.1, §53-54). It must give the same answer for a given T regardless of when this system happened to ingest the underlying document — including documents backfilled long after T.

**Operational replay query — "what did this specific engine actually possess at T?"** Uses this system's own ingestion/recording history:

```
OPERATIONAL_REPLAY_AS_OF(T): a record R is visible if and only if
    R.recorded_at <= T
    AND (R.superseded_in_system_at IS NULL OR R.superseded_in_system_at > T)
```

This answers a different question — reconstructing what the running system actually had on hand at a past operational moment (useful for auditing what a live decision was actually based on, or diagnosing a past data-health incident) — and will correctly *exclude* backfilled data for dates before the backfill's own `recorded_at`, because the engine genuinely did not possess it then.

**These two rules will diverge whenever ingestion lags publication — which is expected, not an error.** A document with `publicly_available_at` = 2026-08-01 but `ingested_at`/`recorded_at` = 2026-09-15 (a 45-day backfill) is correctly visible to a `RESEARCH_AS_OF('2026-08-15')` query and correctly invisible to an `OPERATIONAL_REPLAY_AS_OF('2026-08-15')` query. Both answers are right for the question each is asking.

When exact public availability is not established, strict `RESEARCH_AS_OF(T)` uses `public_availability_latest <= T` as the conservative leakage boundary. A `BOUNDED`, `DATE_ONLY` or `UNKNOWN` record is never silently treated as an exact timestamp; exploratory use of a looser boundary must be labeled separately from a strict historical result. The system's own `recorded_at` remains the independent operational-replay boundary in all cases (§9.1).

**Reconciled with the Phase 1 implementation (supersession is computed, not mutated):** the paragraph above describes the *logical* meaning of `superseded_publicly_at`/`superseded_in_system_at` — the point at which a row stopped being current. The reference implementation does **not** achieve this by writing to the prior row when a new one arrives. Mutating a "prior current" row at insertion time is only correct if versions arrive in non-decreasing timestamp order; a real ingestion process can encounter a restatement before its own original is backfilled, which would make naive mutation pick the wrong row as "current." Instead, "which version was current at T" is **recomputed from the full, untouched set of versions for a logical key on every query** (`resolve_current_per_key`/`resolve_current_state_per_key` in `temporal.py`): among versions with a qualifying timestamp `<= T`, the one with the latest such timestamp wins — order of insertion is irrelevant. `superseded_publicly_at`/`superseded_in_system_at` remain part of the schema and are validated for internal consistency when a caller does populate them (they must not precede the row's own `publicly_available_at`/`recorded_at`), but they are informational annotations, not the mechanism the query engine relies on. This does not change the *rule* stated above — a query at T still sees exactly the row that rule describes — it changes how "current" is determined so that the answer is correct regardless of insertion order.

For entities that describe a **state** whose validity begins at its own effective date (e.g. `universe_snapshots`, see §6) rather than a single unchanging historical fact, resolution is two-tiered: versions sharing the same effective date are first resolved against each other by knowledge/recording time (exactly as above — so a same-effective-date correction is chosen by knowledge time, not insertion order), and only then is the effective-date gate applied across different effective dates for that key (the latest effective date that has itself arrived by T wins). This is what simultaneously supports same-date corrections and prevents an early-announced future state from activating before its own effective date.

### 2.2 Worked example 1: a revenue restatement (same-day ingestion, no backfill)

1. Company reports Q2 revenue = $100M in its original 10-Q, publicly filed 2026-08-01, ingested by this system the same day.
   - `effective_at` = Q2 2026
   - `source_published_at` = 2026-08-01
   - `publicly_available_at` = 2026-08-01T16:00Z (filing time)
   - `ingested_at` = 2026-08-01T18:00Z
   - `recorded_at` = 2026-08-01T18:05Z
   - `superseded_publicly_at` = NULL, `superseded_in_system_at` = NULL (never set by the reference implementation — see the reconciliation note in §2.1)
2. Six months later, the company restates Q2 revenue to $95M in a subsequent filing, publicly filed 2027-02-01, ingested the same day.
   - A **new row**: `effective_at` = Q2 2026 (unchanged), `source_published_at` = 2027-02-01, `publicly_available_at` = 2027-02-01T16:00Z, `ingested_at` = 2027-02-01T19:00Z, `recorded_at` = 2027-02-01T19:05Z.
   - The **original row is never edited at all.** Both rows exist, unmodified, permanently; which one is "current" at a given T is computed at query time (§2.1), not recorded by writing to the original (§75 generalized: never overwrite historical fact rows).
3. `RESEARCH_AS_OF('2026-12-01')` returns the $100M row (`publicly_available_at` ≤ T is the latest qualifying version). `RESEARCH_AS_OF('2027-03-01')` returns the $95M row (now the latest qualifying version). Since ingestion tracked publication closely here, `OPERATIONAL_REPLAY_AS_OF` gives the same answers in this example — the divergence only shows up under backfill, per example 2.

### 2.3 Worked example 2: a backfill (the case this correction specifically fixes)

Suppose this system did not exist, or did not yet cover this company, when the original 10-Q above was filed. The engine begins covering the company and backfills its filing history on 2027-06-01.

- The backfilled row for the original $100M figure: `effective_at` = Q2 2026, `source_published_at` = 2026-08-01, **`publicly_available_at` = 2026-08-01T16:00Z (the true historical filing time — not today)**, `ingested_at` = 2027-06-01, `recorded_at` = 2027-06-01.
- `RESEARCH_AS_OF('2026-09-01')`, run *after* this backfill has happened, correctly returns this row — a real investor could have read the 10-Q in September 2026, and the research query must reflect that, even though this system only just ingested it in mid-2027. **This is the specific behavior the earlier, uncorrected model would have gotten wrong**, since a shared `available_at` field would have forced the ingestion date (2027-06-01) to also serve as the public-knowability date, making the fact wrongly appear unavailable for all of 2026.
- `OPERATIONAL_REPLAY_AS_OF('2026-09-01')`, by contrast, correctly returns nothing for this row — this specific engine genuinely did not possess this data in September 2026; it wasn't running yet. If anyone reconstructs "what did the engine know when it made decisions in September 2026," the true (empty) answer must stand, distinct from what a diligent investor could have known.

---

## 3. Immutability rules

- **FACT rows are append-only.** Corrections/restatements create new rows with their own `publicly_available_at`/`ingested_at`/`recorded_at`; a prior row is never edited at all — not even to set `superseded_publicly_at`/`superseded_in_system_at` — in the reference implementation. Current-ness is computed at query time from the full version set (§2.1), which is what keeps this rule correct under any insertion order (§3.1, §75).
- **A restatement only supersedes its own revision lineage, never a merely-similar independent claim.** For `metric_observations` specifically, two observations sharing `(metric_id, company_id, effective_at)` are NOT thereby the same claim — a `claim_id` field identifies the lineage explicitly (defaulting to the observation's own `observation_id`, i.e. independent unless a caller asserts continuity). Only observations sharing `(metric_id, company_id, effective_at, category, claim_id)` supersede one another; independently sourced, potentially disagreeing observations about the same metric/period both remain visible (§3.4: disagreement is information). Category (`FACT`/`DERIVED`/`INFERENCE`/`JUDGMENT`) is part of that identity too, so a derived recomputation can never silently replace a sourced fact or vice versa.
- **Observation identity is permanent and exact.** `observation_id` (like `document_version_id`, §1.2) must be unique and is never reused; a genuine revision receives a *new* `observation_id` under the same `claim_id`. A `derivation.input_observation_ids` reference resolves through an exact, atemporal lookup (`get(observation_id)`, independent of any as-of resolution) — a later revision of an input can never change what an already-stored derived observation's reference resolves to.
- **Evidence-chain temporal consistency is enforced across dependency edges, not just within a single record.** A chunk cannot be knowable/recorded before the document it anchors to; an observation cannot be knowable/recorded before the document/chunk it cites; a derived observation cannot be knowable/recorded before the inputs it was computed from. This is checked at `add()` time against the actual referenced record's timestamps, not merely against the dependent record's own internal field ordering — a plausible-looking but evidence-inconsistent record (e.g. a January-dated fact citing a document not public until March) is rejected before it can ever reach a query.
- **A revision tied with another version on the relevant timestamp is rejected explicitly, never resolved by insertion order or an identifier.** If two versions of the same logical key share the exact same `publicly_available_at` (for `RESEARCH_AS_OF`) or the exact same `recorded_at` (for `OPERATIONAL_REPLAY_AS_OF`) — e.g. two document versions ingested in the same batch — the resolution functions raise rather than silently pick the first-encountered one. This can happen independently per query mode: two versions can tie under one mode while resolving cleanly under the other (their other timestamp genuinely differs). No source-ranking or ID-based tie-break is implemented; a genuine tie must be resolved by the caller supplying a distinguishing timestamp, or by a future, explicitly documented revision-order field (not yet designed — see §7).
- **An ambiguous tie only ever blocks the scope it actually belongs to.** Every scoped accessor (a metric's observations for one company, a metric definition, corporate actions involving one security, a ticker lookup) restricts to its own scope *before* resolving current-ness, not after. An ambiguous revision for an unrelated company/metric/security/ticker must never abort a query that has nothing to do with it.
- **Scoping by a mutable field must not filter individual versions — it must select whole revision lineages, then filter the resolved winner.** Filtering raw versions (e.g. "only the versions naming this security," "only the versions with this ticker") *before* resolution can silently discard the very version that supersedes the one being kept, resurrecting a stale answer (a corporate action corrected to name a different security; a security that has since changed ticker). The correct order is: (1) identify candidate lineages using only information eligible under the query mode by T; (2) preserve each candidate's *complete* version history for resolution; (3) resolve normally; (4) filter the *resolved* winners by the requested scope. Candidate selection itself must also be point-in-time-aware — a future, not-yet-knowable-or-effective version matching the requested scope must not qualify a lineage as a candidate at all, or it can drag an otherwise-unrelated lineage's own unrelated ambiguity into an earlier query's scope.
- **State selection happens before within-state tie resolution, not after.** For entities with an effective-date gate (`universe_snapshots`), the applicable effective-dated state for a key is selected first — using only whether a candidate is knowable/recorded by T, not resolving which one — and the tie (if any) is resolved only within that one selected state. A tie in a future-effective or already-obsolete state must never block a query whose true answer lies in a different, unambiguous state.
- **`MetricObservation.category` is validated as a genuine `MetricValueCategory` enum member, never coerced.** A same-named string (or any other non-enum value) is rejected at construction — it must never be able to silently skip the FACT/DERIVED validation branches, which would otherwise let an observation with unchecked evidence references through undetected. `INFERENCE`/`JUDGMENT` are valid enum members but currently have no defined construction rules and are rejected for now — see §7.
- **`DerivationInfo.input_observation_ids` is copied into a fresh tuple at construction**, regardless of what iterable a caller passes — a caller-owned mutable list can never affect an already-stored derivation after the fact.
- **`thesis_versions` are frozen once used for a decision** (§39: "Freeze after decision"). A revision creates a new `thesis_version_id` referencing the prior one; the prior version's content is never edited (§75: "never overwrite historical thesis versions").
- **Forecasts are immutable once used for a decision** (§37: "Once used for a decision, forecasts are immutable. Revisions create new versions.").
- **Human labels are never rewritten** — disputes or corrections produce `LABEL_DISPUTED`/`LABEL_REVISED` states referencing the original, which is preserved (§49).
- **`data_health_runs`, `model_runs`, and `agent_traces` are append-only logs** by nature — there is nothing to "correct" about a historical run record; a bad run is superseded by a new run, not edited.
- **External-component acceptance criteria are frozen before results are viewed** (see `docs/open_source_policy.md` §2.1) — if criteria change after a shadow-evaluation's results are visible, that change is itself recorded as a new, dated criteria version and the evaluation is rerun against it; the original evaluation and its original criteria are preserved, not overwritten.

---

## 4. FACT rows remain untrusted candidate observations until validated (per `docs/security.md`)

Extraction output (from the sandboxed Evidence Extractor, §16/§33.1) does not become a trusted FACT row merely by being schema-valid. Schema validation constrains *structure* (this output cannot express a trade order, a methodology change, or an unbounded free-text instruction) — it says nothing about whether the *content* of a structurally valid field is an accurate rendering of the source. Concretely: extraction candidates carry the same provenance/evidence-anchor fields as any FACT row (§1.2) precisely so a downstream, deterministic or human check — comparing the candidate against the source chunk it cites, via its `source_content_hash`/locator — can confirm the extraction actually reflects the source before the observation is relied upon by materiality, repricing, or thesis logic. See `docs/security.md` §1 and §5 for the full treatment of why this distinction matters for hostile-input handling specifically.

---

## 5. Preserving disagreement through the Research Synthesizer

The Research Synthesizer's INFERENCE output (`research_claims`, populated from Causal Analyst / Adversarial Analyst / Expectations Analyst outputs) must retain, per claim, rather than collapsing into a single confidence number:

- `claim`
- `supporting_evidence_ids`
- `counterevidence_ids`
- `source_provenance` (traceable back to `source_documents`/`source_chunks` via the evidence-anchor fields in §1.2)
- `confidence`
- `falsifier`
- `unresolved_disagreement` (nullable; populated when Causal/Adversarial/Expectations outputs did not converge)
- `missing_information`

Agreement between separate LLM calls is explicitly **not** treated as independent evidence and must not silently raise `confidence` (§3.4, Principle 2). The `disagreements` table (§67) is the durable record of cases where synthesis could not (and should not) resolve a conflict — between human/model, model/deterministic-calc, or two model calls (§58) — and is queried by, not replaced by, the Research Synthesizer's per-claim `unresolved_disagreement` field.

---

## 6. Entity inventory

Grouped as in `docs/IMPLEMENTATION_PLAN.md` §6. **All entities below carry `ingested_at`/`recorded_at` (system-possession fields) in addition to whatever is listed in the "PIT fields" column** — these two are omitted from the table for brevity since they apply uniformly and are used only by `OPERATIONAL_REPLAY_AS_OF` queries (§2.1); the table lists only the fields relevant to the entity's *research*-side point-in-time behavior (`effective_at`, `publicly_available_at`, `superseded_publicly_at`).

| Entity | Category | PIT fields (research-relevant) | Immutability | Spec § |
|---|---|---|---|---|
| `companies`, `securities` | FACT | publicly_available_at, superseded_publicly_at (for renames/reclassification) | append-only per change | §8 |
| `universe_snapshots` | FACT | effective_at (=snapshot_date), publicly_available_at | append-only; two-tier resolution (§2.1) — same-`snapshot_date` corrections resolve by knowledge time, then the latest arrived effective date wins | §8 |
| `source_documents`, `source_chunks`, `source_metadata` | FACT | source_published_at, publicly_available_at / availability envelope | append-only; keyed by logical `source_id` for as-of resolution, by immutable `document_version_id`/`chunk_id` for exact lookup (§1.2); a chunk/observation citing a document must not predate it (temporal-consistency check, §3) | §9, §81.4 |
| `metric_definitions` | DERIVED (methodology config) | publicly_available_at, superseded_publicly_at (definitions can change) | new version on change, old preserved | §17 |
| `metric_observations` | FACT (source-reported value — see §1.1; not verified truth) | effective_at, source_published_at, publicly_available_at, superseded_publicly_at | append-only; revision lineage keyed by (metric_id, company_id, effective_at, category, claim_id) — see §3; exact lookup by observation_id | §17-19 |
| `data_health_runs` | DERIVED | *(recorded_at only — no research-facing PIT fields)* | append-only log | §15 |
| `events`, `change_baselines` | FACT / DERIVED (baseline is computed) | effective_at, publicly_available_at | append-only | §17-19 |
| `change_candidates` | DERIVED | publicly_available_at (detection time), effective_at (event time) | append-only; status changes tracked, not overwritten | §18-21 |
| `price_observations` | FACT | effective_at, publicly_available_at | append-only | §22 |
| `event_repricing` | DERIVED | publicly_available_at (computed at) | append-only | §22 |
| `implied_expectations` | DERIVED (numerical solve) | effective_at (as_of_time), publicly_available_at | append-only; recompute = new row | §24-25 |
| `external_validators` | FACT/ENTITY | publicly_available_at, ingested_at, recorded_at | append/versioned | §9.1, §35.2 |
| `validation_relationships` | FACT + INFERENCE fields separated | effective_at, publicly_available_at, ingested_at, recorded_at, superseded_publicly_at, superseded_in_system_at | bitemporal/versioned | §9.1, §35.2 |
| `validation_evidence` | FACT | source_published_at, publicly_available_at, recorded_at | append-only | §9.1, §35.2 |
| `survival_assessments` | DERIVED + INFERENCE components separated | as_of_time, recorded_at | append-only/versioned | §35.1 |
| `validated_asymmetry_assessments` | DERIVED + INFERENCE (not human judgment) | as_of_time, recorded_at | append-only/versioned | §35.3 |
| `reference_classes` | DERIVED (statistical) | publicly_available_at (constructed at); must itself be point-in-time constructible when used historically (§28) | new version on reconstruction | §28-29 |
| `research_runs` | INFERENCE (metadata) | *(recorded_at only)* | append-only | §34 |
| `research_claims` | INFERENCE | publicly_available_at | append-only; superseded by newer research_run, not edited | §33.2-33.5 |
| `causal_nodes`, `causal_edges` | INFERENCE | publicly_available_at | append-only | §26-27 |
| `company_relationships` | **FACT or INFERENCE — category is unresolved, see §7 below** | publicly_available_at | append-only | §45 |
| `scenario_sets` | Hybrid: INFERENCE (assumptions) + DERIVED (valuation math) | effective_at (as_of), publicly_available_at | append-only per thesis version | §36 |
| `forecasts` | INFERENCE (question/probability, LLM- or human-authored) + FACT (`actual_outcome`, once resolved) | effective_at (target_date), publicly_available_at | immutable once used for a decision (§37); resolution appends `actual_outcome`, does not edit the original prediction | §37 |
| `expectation_calendar` | FACT (of resolution status) over INFERENCE (of the expected event definition) | effective_at (expected_date/window), publicly_available_at | status transitions append, not overwrite | §38 |
| `theses`, `thesis_versions` | Composite: DERIVED + INFERENCE + JUDGMENT (see §1's field-level tagging rule) | effective_at (as_of_time), publicly_available_at | frozen after decision; revisions create new version (§39, §75) | §39 |
| `human_labels` | JUDGMENT | *(recorded_at only)* | never rewritten; disputes create `LABEL_DISPUTED`/`LABEL_REVISED` referencing original (§49) | §48-49 |
| `model_judgments` | INFERENCE | *(recorded_at only)* | append-only | §47 |
| `disagreements` | DERIVED (detected divergence) | *(recorded_at only)* | append-only | §3.4, §58 |
| `decisions` | Composite: DERIVED (structured comparison) + JUDGMENT (action + reason) | *(recorded_at only)* | append-only; a later decision is a new row, not an edit to the prior one | §40-41 |
| `decision_counterfactuals` | DERIVED | *(recorded_at, tracked at 30/90/180d)* | append-only | §42 |
| `portfolio_snapshots` | FACT | effective_at (snapshot date), publicly_available_at | append-only | §44 |
| `positions` | FACT | *(none of its own — reached only via reference to its owning `portfolio_snapshots.portfolio_snapshot_id`; independently identified by permanent `position_id`, one row per atomic snapshot-scoped holding — see §10.4)* | append-only | §44 |
| `causal_driver_exposures` | DERIVED | effective_at, publicly_available_at | append-only | §44-45 |
| `regime_warnings` | **DERIVED — schema TBD, see §7 below** | effective_at, publicly_available_at | append-only (proposed; not finalized) | §81.15; detailed methodology remains open |
| `outcome_snapshots` | DERIVED | effective_at (30/90/180d horizon), publicly_available_at | append-only | §56 |
| `corporate_actions` | FACT | effective_at, publicly_available_at | append-only; action terms and later corrections versioned | §81.2 |
| `security_return_observations`, `security_outcome_events` | DERIVED / FACT inputs | effective_at, publicly_available_at | append-only; adjustment and total-return method retained; delisting/bankruptcy outcomes are not dropped | §81.2, §81.11 |
| `decision_execution_context` | FACT / DERIVED | decision_timestamp, earliest_executable_timestamp, recorded_at | immutable with the decision/counterfactual snapshot | §81.3 |
| `evidence_lineage_edges` | FACT / DERIVED relationship | effective_at, publicly_available_at, recorded_at | append-only; dependence is represented, not inferred from document count | §81.5 |
| `methodology_trials`, `evaluation_partitions` | DERIVED / JUDGMENT metadata | recorded_at, test-set exposure/retirement timestamps | append-only; exposure history and retired lockboxes preserved | §81.7 |
| `reference_class_queries` | DERIVED / INFERENCE metadata | as_of_time, recorded_at | append-only; candidate classes, exclusions and sensitivities retained | §81.8 |
| `scenario_completeness_assessments` | DERIVED + INFERENCE components | effective_at, publicly_available_at, recorded_at | append-only per scenario set | §81.9 |
| `factor_exposure_observations`, `opportunity_set_snapshots` | DERIVED / FACT inputs | effective_at, publicly_available_at | append-only; benchmark/opportunity choice frozen to decision time | §81.11-81.12 |
| `postmortems` | INFERENCE | *(recorded_at only)* | append-only | §33.6 |
| `model_runs`, `agent_traces` | Infra/observability (not FACT/DERIVED/INFERENCE/JUDGMENT in the investment sense — operational metadata) | *(recorded_at only)* | append-only log | §34 |
| `component_evaluations`, `oss_component_reviews` | DERIVED (test results) + JUDGMENT (promotion decision) | *(recorded_at only; criteria frozen before results, per `docs/open_source_policy.md` §2.1)* | append-only | §14 |
| `methodology_versions` | JUDGMENT (RFC-approved); **shipped** (`src/investment_engine/methodology/`) | `effective_at` (with `effective_at_precision`: `EXACT`/`DATE_ONLY`/`UNKNOWN` — a governance-effective-time fact, not a market-availability one), `recorded_at`; no `publicly_available_at` — see §10.6 | append-only; each version's own record is immutable; which version is currently adopted is derived from the `previous_version` lineage, never a stored/superseded flag; a non-root record's `recorded_at` must be `>=` its predecessor's (§10.6) | §64-65 |

---

## 7. Unresolved data-model questions (not decided here)

Per the instruction to surface ambiguities rather than silently choose:

- **`company_relationships` category is undecided.** Some relationship edges (e.g., a disclosed supplier relationship in a 10-K) are genuinely FACT-sourced; others (e.g., an LLM-inferred "this company competes with that one" edge) are INFERENCE. §45 does not specify how edges are sourced or whether the two are stored in the same table with a `source_type` discriminator or in separate tables. Recommend resolving this when Phase 13 (Cross-Company Graph) is actually built, not now. *(Not yet reflected in `docs/IMPLEMENTATION_PLAN.md`'s numbered ambiguity list — see the consistency review.)*
- **`regime_warnings` schema is a placeholder.** Its category is DERIVED in the sense that it aggregates warning-family signals deterministically, but the warning families themselves, their independence criteria, and combination logic are undefined (`docs/IMPLEMENTATION_PLAN.md` ambiguity #17 and proposed `ENGINE_SPEC.md` §81.15). No column list is committed here beyond the point-in-time fields every entity needs.
- **Bitemporal scope per table** (`docs/IMPLEMENTATION_PLAN.md` ambiguity #13): the table above states which PIT fields are "meaningfully distinct" per entity as a reasonable reading of §3.1's general principle, but this is this document's judgment call about applicability, not a spec-mandated per-table list — flagged in case a future methodology decision narrows or widens it.
- **Reference class point-in-time reconstruction mechanics** (§28's "must be point-in-time constructible where used historically") are stated as a requirement here but the actual reconstruction algorithm (how a reference class is rebuilt as of a past date without using information unavailable then) is not designed in this document — it depends on the reference-class matching methodology, which is ambiguity #8.
- **How `publicly_available_at` is actually determined at ingestion/backfill time is not designed here.** For same-day ingestion it's straightforward (approximately "now"); for a backfill, correctly setting it to the *true* historical public-availability date depends on the source itself carrying a reliable publication timestamp (which filings/press releases generally do, but which some secondary sources may not). Where a source's true public-availability time cannot be determined with confidence, the correct system behavior is to record that uncertainty explicitly (e.g., an `UNKNOWN`-bounded estimate) rather than silently defaulting to ingestion time — but the exact mechanism for this is left to implementation, not designed here.
- **`claim_id`'s default policy is an implementation judgment call, not a spec-mandated rule.** `ENGINE_SPEC.md` does not name a "claim identity" concept for raw metric observations (its `research_claims` table, §67, is a Phase 5+ LLM-synthesis concept, not this). Defaulting `claim_id` to the observation's own `observation_id` (independent-by-default) was chosen so that omitting it never silently creates an unintended restatement relationship; a caller must explicitly assert lineage continuity. This is documented here as a Phase 1 data-modeling choice worth revisiting once real multi-provider ingestion exists, not as settled methodology — it does not decide how (or whether) independent claims are ever reconciled, which remains entirely out of scope.
- **No revision-order mechanism exists yet for genuinely simultaneous versions.** When two versions of the same logical key are tied on the relevant timestamp, this document set now requires the tie to be rejected explicitly (`AmbiguousRevisionError`, §3) rather than resolved by insertion order or an arbitrary identifier. What a caller should DO about a real tie — retry with a distinguishing timestamp, or use some future explicit `revision_sequence`/`supersedes_version_id` field — is left to implementation; no such field is designed here, since designing it risks encoding an implicit source-ranking rule if done carelessly.
- **Whether `INFERENCE`/`JUDGMENT` `MetricObservation`s should be constructible at all in Phase 1 is an open question, currently answered "no."** They are legitimate `MetricValueCategory` members (reserved for later phases) but Phase 1 defines no validation rules for them, so construction is refused outright rather than allowing an object with no defined invariants. This is a conservative default, not a spec requirement; revisit when the LLM analyst / human-decision roles that would populate these categories are actually designed.

None of these are resolved by this document. They are tracked here so they are visible when the relevant phase begins.

The availability question above remains open at the source-specific derivation level, but proposed §9.1 now fixes the minimum representation and strict-query behavior. It does not authorize silently defaulting an uncertain historical timestamp to system ingestion time.


## 8. V2.1 validated-asymmetry data constraints

`validation_relationships` must preserve the raw relationship before any strength label is derived. Minimum fields should support: `validator_id`, `company_id`, `validator_type`, `relationship_type`, `effective_at`, `publicly_available_at`, `ingested_at`, `recorded_at`, `current_status`, `economic_exposure`, `reputational_exposure`, `domain_relevance`, `diligence_depth`, `recency`, `independence_group`, `confidence`, and source references.

Do not duplicate one underlying relationship into several independent validators merely because the same counterparty is simultaneously an investor, customer and board participant. Preserve each role if useful, but assign a shared `independence_group`.

`survival_assessments` must retain component observations rather than only `PASS/WATCH/FAIL/UNKNOWN`, so later evaluation can determine which checks actually added value.

`validated_asymmetry_assessments` stores the classification state and component references; it is not a trade recommendation and must remain separate from `human_decisions`.


## 9. V2.2 data extensions (approved methodology; phased implementation)

`methodology_v2.2` was approved by the user on 2026-09-17 (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`), so these structures are now binding design requirements, not a discussion draft. They are still design requirements **for later phases** per §81.16 — approval does not imply that the current Phase 1/2/3/4 implementation already supports them; see the Phase 1/3/4 adoption-gap audit for exactly what already exists versus what remains to be built.

### 9.1 Availability uncertainty

Records whose public availability cannot be established exactly must carry:

```text
public_availability_earliest
public_availability_latest
availability_precision = EXACT | BOUNDED | DATE_ONLY | UNKNOWN
availability_evidence
availability_confidence
```

`publicly_available_at` is retained as the exact canonical value when the evidence supports it. Otherwise the envelope is authoritative. Strict `RESEARCH_AS_OF(T)` excludes a record when `public_availability_latest > T`; an `UNKNOWN` record cannot pass a strict historical query. An exploratory query may use a different, explicitly labeled policy. `ingested_at` and `recorded_at` never substitute for public availability.

### 9.2 Security identity, corporate actions and outcome lineage

`corporate_actions` must identify the affected `security_id`/`company_id`, action type, terms, effective time, public availability and system possession times. The logical model must support split, dividend, merger/acquisition, tender, spin-off, delisting, bankruptcy, trading halt, ticker change and share-class change events. `security_return_observations` must retain the price/action inputs, adjustment basis, total-return method, liquidity/execution assumptions and any missing terminal outcome. A delisted or bankrupt security remains queryable by stable ID and cannot disappear because it is absent from today's universe.

### 9.3 Decision and execution context

Decision records and counterfactuals must preserve `decision_timestamp`, `market_session_state`, `earliest_executable_timestamp`, `evaluation_entry_price`, `execution_price_method`, `reference_execution_price`, `spread_slippage_assumption` and `liquidity_state`. These fields are frozen with the evaluated decision context. They answer which price was realistically available after the decision, rather than allowing an evaluation to select a pre-information price later.

### 9.4 Evidence lineage and independence

In addition to document-level provenance, an evidence lineage edge should preserve:

```text
origin_source_id
derived_from_source_ids
evidence_independence_group
is_primary_observation
is_derivative_reporting
claim_directness
```

Lineage may represent syndication, a management-originated claim, common datasets, common counterparties and circular citations. A downstream inference may cite many derivative documents while still depending on one originating source. Independence is an assessed relationship with evidence, not a count of rows.

### 9.5 Underidentified expectations

`implied_expectations` must retain `identifiability_status`, variables fixed and their justification, feasible parameter combinations or an expectation surface, sensitivity ranges, alternative model results and model disagreement. A single scalar is valid only when the model and constraints make the result sufficiently identified; otherwise the explicit `UNDERIDENTIFIED` state is preserved.

### 9.6 Trials, partitions and reference classes

`methodology_trials` must preserve the hypothesis, rules/features, parameter variants, datasets and periods examined, partition IDs, hidden-data exposure, information that influenced the change, validation result, final decision and complexity/ablation comparison. `evaluation_partitions` must preserve creation, access/exposure history and `test_set_retired_at`; a lockbox that influenced a methodology change is retired.

`reference_class_queries` must preserve ex-ante matching inputs, methodology/version, fallback rules, candidate classes considered, inclusions, exclusions, sample sizes, selected class and rationale, point-in-time reconstruction status, and sensitivity to alternative reasonable classes. The selected class must not be the only surviving record.

### 9.7 Scenario, horizon and evaluation context

Scenario sets must link to a `scenario_completeness_assessment` that records applicable omitted-risk mechanisms, probability anchors, reference-class prior, company-specific adjustments, probability uncertainty and any `OTHER/TAIL` state. Probabilities summing to 1 are not themselves a completeness proof.

Theses and forecasts must preserve the primary thesis horizon, expected catalyst window and expected fundamental realization period. Outcome records should retain research latency, opportunity-set snapshot, factor/common-risk attribution and attainable-return assumptions alongside standardized 30/90/180-day observations. These are separate dimensions: a correct thesis can be late, too slow, or economically unattractive after costs.

### 9.8 Portfolio dependence and sizing scope

Future portfolio records should support shared fundamental drivers, funding/liquidity dependencies, customer/counterparty exposure, common factors and joint stress scenarios. If sizing is evaluated, preserve current and proposed/actual weight, downside, liquidity, concentration, rationale and human override. The system may support and evaluate human sizing decisions; it does not allocate capital autonomously. Short-enabled analysis is not implied by these fields.

---

## 10. `methodology_v2.4` data-model implications (approved; classification/extension policy plus two shipped schemas)

`methodology_v2.4` (`docs/ENGINE_SPEC.md` §82, approved 2026-09-23 — `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`) became the active methodology version at that time, superseding `methodology_v2.2` directly; it was superseded by `methodology_v2.5` on 2026-10-08 (`ENGINE_SPEC.md` §83), and this section's policy remains in force under `v2.5` (`methodology_v2.3` was never adopted as an active version — see `ENGINE_SPEC.md` §64). Nothing in this section authorizes a new persisted table, repository, or field beyond documenting two schemas that were already shipped separately from this document — `portfolio_snapshots`/`positions` (§10.4) and `methodology_versions` (§10.6, implemented since this section was first written). Every other entity in §6's inventory remains exactly as shipped; this section states policy for how *future* `methodology_v2.4`-derived concepts should extend the data model, and explicitly defers the concepts `ENGINE_SPEC.md` §82.10 does not authorize.

### 10.1 Extension philosophy: prefer existing structure over new cross-domain tables

Any future capability introduced under `methodology_v2.4` should prefer, in this order:

1. an existing domain-specific entity, extended additively (e.g. the way `Position` gained `ingested_at`/`recorded_at` without altering `PortfolioSnapshot`, §10.4);
2. an additive sidecar record referencing an existing entity by id, rather than widening that entity's own schema;
3. an immutable reference — an id-only pointer to an already-stored record, per §1.2/§3's evidence-anchor convention — never a copy of the referenced record's own fields;
4. a derived view/projection computed on demand from existing tables, when no independent lifecycle or write path is actually needed;
5. a policy/configuration object — a caller-supplied rule, matching the `MaterialityRuleFn`/`change_family` convention already used throughout `change_discovery`/`repricing`/`expectations` — when the concept is a rule rather than a fact.

**A new cross-domain table is the last resort, not the default**, and requires the same justification any added complexity requires (§3.5; `ENGINE_SPEC.md` §82.8). **No generic artifact/blob schema is introduced or authorized** — every entity in §6 is, and every future entity should be, strongly and independently typed, exactly as `ENGINE_SPEC.md` §82's own "core extension envelope" question was resolved: a generic shared metadata schema was explicitly considered and rejected (`docs/ARCHITECTURE_V2_4_RECONCILIATION.md` §H.5, §M) in favor of this document's existing convention of adding fields to bespoke types.

### 10.2 Deferred primitives — extension points only, no schema authorized

`ENGINE_SPEC.md` §82.10 did not authorize production schemas for any of the seven compressed-core primitives. This subsection states only what kind of data each would eventually need to reference, per `docs/ARCHITECTURE_V2_4_RECONCILIATION.md`'s own classification. **It is not a schema: it assigns no table name, no column list, and no repository API, and it does not overturn the reconciliation's findings.** Detailed schema design for any of these requires its own later, separately approved design slice.

| Concept | Reconciliation classification | What it would eventually reference (not designed here) |
|---|---|---|
| `EvidenceSnapshot` | `DEFER` (as a persisted entity) + `POLICY_ONLY` (now) | A frozen, reference-only manifest of evidence/context ids available to some future task/perspective/decision — following the reference-not-duplicate pattern `evidence_lineage` and `decision.thesis_comparison`'s snapshot bundle already use. No consumer exists yet; no table exists. |
| `AnalysisTask` | `GENUINELY_NEW`, schema not yet authorized | A pre-assignment record of a decision-relevant analytical question, referencing whatever subject (company/security/thesis) it concerns. No table, field, or repository exists. |
| `CognitionAssignment` | `GENUINELY_NEW` schema / `REUSE_EXISTING` mechanics | Would reference an `AnalysisTask` (once it exists) plus an executor identity. The comparative-evaluation mechanism it needs already exists (`external_components.shadow.ShadowComparator`); the exploit/explore sampling mechanism it needs already exists (`research_timing.rejected_idea_audit`'s preregistered hash-based sampling) — reuse both rather than reinventing either. |
| `PerspectiveRecord` extensions | `REUSE_EXISTING` (AI side) / possible future human extension | Every Phase 5 analyst role's typed output (`ResearchClaim`, `CausalAnalysis`, etc.) already is a frozen, non-authoritative perspective in substance. No new field, including `influence_state` (§10.3), is added to any of them here. |
| `CapabilityBaselineSnapshot` | `DEFER` | Would eventually reference a model/process version epoch. No consumer exists (`CognitionAssignment` doesn't exist); no table exists. |
| `BenchmarkProtocol` | `REUSE_EXISTING` mechanism / `DEFER` standalone schema | `external_components.acceptance`'s `CriteriaSet`/`AcceptanceSuite` (freeze→run, versioned evaluator pinning) is the pattern to extend, generalized beyond software components, when a real comparative-cognition baseline need exists. No new schema is introduced now. |
| `EdgeTrial` | `REUSE_EXISTING` governance mechanism | The preregistration pattern it needs (a frozen rule fixed before outcomes are seen, reproducible/drift-rejecting re-derivation) already exists twice — `research_timing.rejected_idea_audit` and `reference_class.specification`'s `success_rule_signature()`. No new schema is introduced now. |

No conflict was found between these classifications and this document's own category system (§1) or entity inventory (§6) — each is consistent with the FACT/DERIVED/INFERENCE/JUDGMENT scheme and the existing "prefer references over duplicated state" convention already governing every shipped entity. If a future revision of this document finds a concrete contradiction, it must be documented as a conflict here, not silently resolved by overturning the reconciliation.

### 10.3 Influence-state semantics — not a field forced onto every table

`methodology_v2.4` (`ENGINE_SPEC.md` §82.5) formally defines three influence states — `SHADOW_ONLY`, `INFORMATIONAL_ONLY`, `DECISION_SUPPORT_ELIGIBLE` — with no fourth, autonomous-action state. **This vocabulary is not retrofitted onto any entity in §6 by this document.** The rule for when a future entity should carry or reference influence-state metadata:

> Only an artifact whose lifecycle genuinely requires production-influence gating — something that could otherwise be silently consumed by a downstream decision-support calculation before it has earned the right to be — should eventually carry or reference an influence-state field. A FACT row, a DERIVED calculation, or an already-gated INFERENCE role (every existing Phase 5 analyst output, already constrained by its own denylist/citation rules) does not automatically need one merely because the vocabulary now exists.

Where a future component does need this gating, it should reuse the existing shadow/acceptance mechanics (`external_components.shadow`, `external_components.acceptance`) generalized to the new vocabulary, rather than inventing a second promotion mechanism. No entity in §6 is changed by this section.

### 10.4 Portfolio point-in-time semantics (unchanged; documented for continuity with `methodology_v2.4`)

The `portfolio_snapshots`/`positions` schema (§44; `src/investment_engine/portfolio/snapshot.py`; `docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md`) is **unchanged** by `methodology_v2.4` and remains authoritative exactly as shipped. Documented here for consistency with the rest of this section, not as a revision:

- `PortfolioSnapshot` owns `snapshot_date` and `publicly_available_at` — the shared, research-side world-time envelope for every `Position` recorded against it.
- `Position` owns its own `ingested_at`/`recorded_at` — an independent system-time envelope, distinct from its snapshot's. It carries no `publicly_available_at` of its own (§6's corrected entity-table row, above).
- A later/backfilled `Position` (recorded well after its snapshot) is legitimate and must retain its own, later `recorded_at` — this visible gap is what makes operational replay auditable, not a defect to hide.
- `position.recorded_at >= snapshot.recorded_at` is a write/storage-time ordering invariant, enforced by `InMemoryPositionRepository.add()` — it is not, by itself, a read-time filter.
- A future "as known at system time T" portfolio reconstruction must independently filter **both** `snapshot.recorded_at <= T` **and** `position.recorded_at <= T` — one is never inferred from the other. This invariant is documented, not implemented, here (`docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md` §11); no replay API is added by this document.
- Any future portfolio replay implementation must reuse the existing `AsOfMode.OPERATIONAL_REPLAY`/`resolve_current_per_key` machinery (`point_in_time.temporal`) — exactly as `InMemoryPriceObservationRepository.operational_replay_as_of()` already does — rather than inventing a second temporal model. **No second PIT/replay mechanism is introduced anywhere in this document.**

### 10.5 Methodology version vs. schema version (independent axes)

- `methodology_v2.5` is the active methodology version (§64-65), superseding `methodology_v2.4` on 2026-10-08. Every record's own `methodology_version` field states which investment-methodology rules governed its creation and is **never rewritten retroactively** — a record created under `v2.1`/`v2.2` remains tagged `v2.1`/`v2.2` permanently (§3's immutability rules apply to this field exactly as to any other).
- Adopting `methodology_v2.4` does not imply rewriting, migrating, or reinterpreting any already-stored record. Nothing in §6's entity inventory changes shape as a result of this section.
- Schema/artifact version is independent of methodology version: a class's own shape may change additively for engineering reasons (e.g. `Position` gained its `ingested_at`/`recorded_at` fields within a single methodology version, `v2.2`, with no RFC required, since neither change altered investment logic) without any methodology-version change, and a methodology-version change does not by itself require any schema change.
- A future additive schema (when one of §10.2's deferred concepts is eventually designed and built) should record `methodology_v2.4` — or whichever version is then active — per whatever existing repository convention already governs how a record's `methodology_version` field is populated; this document does not introduce a new convention for that.

### 10.6 `methodology_versions` lineage — shipped (`src/investment_engine/methodology/`)

Unlike every other concept in this section, `methodology_versions` is no longer a future extension point: it is implemented and merged (`docs/METHODOLOGY_VERSIONS_SLICE_A_CHECKPOINT.md`, `docs/METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md`). This subsection states the shipped model's actual shape and semantics for canonical reference; it does not redesign it, and this document remains the *logical* data model, not the implementation — see `versions.py`/`bootstrap.py` for the authoritative code.

**Shipped schema (`MethodologyVersion`):**

```text
methodology_version      opaque identity string (e.g. "methodology_v2.4"); never parsed
                          for numeric/semantic ordering
previous_version          the immediately preceding ADOPTED version's own identity;
                          None only for the lineage's root
effective_at              Optional[datetime]; None iff effective_at_precision is UNKNOWN --
                          never a fabricated sentinel timestamp
effective_at_precision    EXACT | DATE_ONLY | UNKNOWN
adoption_rfc_ref          file path of the RFC whose approval established THIS version --
                          documentary provenance only, never parsed
recorded_at               this record's own system-time: when this repository actually
                          persisted it
```

**Lineage identity and the `previous_version` relationship.** Succession between versions is decided ENTIRELY by the `previous_version` chain — never by parsing or comparing `methodology_version` labels, and never by comparing `effective_at` values (two real adopted versions, `methodology_v2.1`/`methodology_v2.2`, share an identical `effective_at` date; the chain, not the timestamp, is what orders them). The repository enforces exactly one linear, single-rooted, single-tailed lineage: unique identity, at most one root, an existing predecessor for every non-root record, and tail-only extension (a non-root record's `previous_version` must be the lineage's current tail at insertion time, which also structurally rules out both branches and cycles).

**Recorded system time, and its monotonicity across the chain.** `recorded_at` is when this repository actually persisted a given record — independent of, and with no required ordering against, that record's own `effective_at` (a version may be recorded well after it became effective, or before, per §9's general seven-time-dimension treatment). Across the chain, though, a distinct invariant holds: a non-root record's `recorded_at` must be `>=` its predecessor's own `recorded_at` (equality allowed) — this engine cannot have recorded a later methodology version before it recorded the version that version succeeds. This is checked independently of the single-record `effective_at`/`recorded_at` freedom above; it compares `recorded_at` specifically, across two chained records.

**Bootstrap behavior (exact-lineage and valid-prefix completion).** The shipped `bootstrap_methodology_versions()` operation ensures the real, adopted lineage exists without ever rewriting history: an empty repository is populated in full; a repository already holding the exact complete lineage is left untouched (a no-op, original `recorded_at` values preserved); a repository holding an exact prefix of the expected lineage has only its missing rows appended (existing rows are never re-added or altered); anything else (a field mismatch, an unexpected record, or a longer-than-expected lineage) is rejected with zero writes, validated in full before any write is attempted. `recorded_at` supplied to a bootstrap call is applied only to newly inserted rows, never to rows that already exist.

**The currently known adopted lineage** is `methodology_v2.1` → `methodology_v2.2` → `methodology_v2.4` → `methodology_v2.5`; `methodology_v2.3` was proposed but never adopted (§64) and has, and will have, no `MethodologyVersion` record — its absence is not a gap, since the lineage only ever describes versions that actually governed the engine. **The repository itself places no ceiling on lineage length or on which version is "latest."** Nothing in this table's design assumes `methodology_v2.5` is final: a future adopted version would extend the same chain through its own later code revision (the bootstrap function's own hardcoded expectations are scoped to versions known today; the schema and repository invariants are not).

**Methodology version is independent of schema version** (§10.5, restated here for this specific table): this table's own field design may itself be revised additively without implying a methodology-version change, and a methodology-version change never requires a schema change here or anywhere else.

**Historical artifacts retain their recorded `methodology_version` string.** Every existing `methodology_version: str` field across the codebase (36+ constructor sites surveyed in the design doc) keeps its current value unconditionally; none is migrated, validated against, or converted into a reference into this table merely because it now exists — no foreign key or object reference was introduced anywhere by shipping this table.
