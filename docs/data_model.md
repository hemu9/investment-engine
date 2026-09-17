# Data Model

**Phase:** 0 (§73, §79). **Source of truth:** `docs/ENGINE_SPEC.md`, especially §3.1–3.3 (point-in-time correctness, fact/calculation/interpretation separation, `UNKNOWN` as legitimate output), §9 (evidence provenance), §17–21 (company state and change schema), §67 (core tables). Consistent with `docs/target_architecture.md`, `docs/security.md`, and `docs/IMPLEMENTATION_PLAN.md`.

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

- `source_id` — which source document/feed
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
| 3 | **Public/market information availability time** | When the information actually became obtainable by a reasonably diligent market participant — the *true historical* date, independent of when this engine happened to ingest it | `publicly_available_at` |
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

`superseded_publicly_at` and `superseded_in_system_at` are set on the *prior* row when a superseding row is written, each taking the superseding row's corresponding availability field (the new row's `publicly_available_at` and `recorded_at`, respectively) — never the same value for both unless ingestion happened to be simultaneous with publication.

### 2.2 Worked example 1: a revenue restatement (same-day ingestion, no backfill)

1. Company reports Q2 revenue = $100M in its original 10-Q, publicly filed 2026-08-01, ingested by this system the same day.
   - `effective_at` = Q2 2026
   - `source_published_at` = 2026-08-01
   - `publicly_available_at` = 2026-08-01T16:00Z (filing time)
   - `ingested_at` = 2026-08-01T18:00Z
   - `recorded_at` = 2026-08-01T18:05Z
   - `superseded_publicly_at` = NULL, `superseded_in_system_at` = NULL
2. Six months later, the company restates Q2 revenue to $95M in a subsequent filing, publicly filed 2027-02-01, ingested the same day.
   - A **new row**: `effective_at` = Q2 2026 (unchanged), `source_published_at` = 2027-02-01, `publicly_available_at` = 2027-02-01T16:00Z, `ingested_at` = 2027-02-01T19:00Z, `recorded_at` = 2027-02-01T19:05Z.
   - The **original row** is touched only to set `superseded_publicly_at` = 2027-02-01T16:00Z and `superseded_in_system_at` = 2027-02-01T19:05Z. All of its other fields, including its own `publicly_available_at`, remain untouched (§75 generalized: never overwrite historical fact rows).
3. `RESEARCH_AS_OF('2026-12-01')` returns the $100M row (`publicly_available_at` ≤ T; `superseded_publicly_at` 2027-02-01 > T). `RESEARCH_AS_OF('2027-03-01')` returns the $95M row. Since ingestion tracked publication closely here, `OPERATIONAL_REPLAY_AS_OF` gives the same answers in this example — the divergence only shows up under backfill, per example 2.

### 2.3 Worked example 2: a backfill (the case this correction specifically fixes)

Suppose this system did not exist, or did not yet cover this company, when the original 10-Q above was filed. The engine begins covering the company and backfills its filing history on 2027-06-01.

- The backfilled row for the original $100M figure: `effective_at` = Q2 2026, `source_published_at` = 2026-08-01, **`publicly_available_at` = 2026-08-01T16:00Z (the true historical filing time — not today)**, `ingested_at` = 2027-06-01, `recorded_at` = 2027-06-01.
- `RESEARCH_AS_OF('2026-09-01')`, run *after* this backfill has happened, correctly returns this row — a real investor could have read the 10-Q in September 2026, and the research query must reflect that, even though this system only just ingested it in mid-2027. **This is the specific behavior the earlier, uncorrected model would have gotten wrong**, since a shared `available_at` field would have forced the ingestion date (2027-06-01) to also serve as the public-knowability date, making the fact wrongly appear unavailable for all of 2026.
- `OPERATIONAL_REPLAY_AS_OF('2026-09-01')`, by contrast, correctly returns nothing for this row — this specific engine genuinely did not possess this data in September 2026; it wasn't running yet. If anyone reconstructs "what did the engine know when it made decisions in September 2026," the true (empty) answer must stand, distinct from what a diligent investor could have known.

---

## 3. Immutability rules

- **FACT rows are append-only.** Corrections/restatements create new rows with their own `publicly_available_at`/`ingested_at`/`recorded_at`; a prior row is never edited except to set `superseded_publicly_at` and/or `superseded_in_system_at` (§3.1, §75).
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
| `universe_snapshots` | FACT | effective_at (=snapshot_date), publicly_available_at | append-only, one per snapshot date | §8 |
| `source_documents`, `source_chunks`, `source_metadata` | FACT | source_published_at, publicly_available_at | append-only | §9 |
| `metric_definitions` | DERIVED (methodology config) | publicly_available_at, superseded_publicly_at (definitions can change) | new version on change, old preserved | §17 |
| `metric_observations` | FACT (source-reported value — see §1.1; not verified truth) | effective_at, source_published_at, publicly_available_at, superseded_publicly_at | append-only; restatements = new row (§2.2) | §17-19 |
| `data_health_runs` | DERIVED | *(recorded_at only — no research-facing PIT fields)* | append-only log | §15 |
| `events`, `change_baselines` | FACT / DERIVED (baseline is computed) | effective_at, publicly_available_at | append-only | §17-19 |
| `change_candidates` | DERIVED | publicly_available_at (detection time), effective_at (event time) | append-only; status changes tracked, not overwritten | §18-21 |
| `price_observations` | FACT | effective_at, publicly_available_at | append-only | §22 |
| `event_repricing` | DERIVED | publicly_available_at (computed at) | append-only | §22 |
| `implied_expectations` | DERIVED (numerical solve) | effective_at (as_of_time), publicly_available_at | append-only; recompute = new row | §24-25 |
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
| `portfolio_snapshots`, `positions` | FACT | effective_at (snapshot date), publicly_available_at | append-only | §44 |
| `causal_driver_exposures` | DERIVED | effective_at, publicly_available_at | append-only | §44-45 |
| `regime_warnings` | **DERIVED — schema TBD, see §7 below** | effective_at, publicly_available_at | append-only (proposed; not finalized) | *(plan-level; not in spec — see `docs/target_architecture.md` §5)* |
| `outcome_snapshots` | DERIVED | effective_at (30/90/180d horizon), publicly_available_at | append-only | §56 |
| `postmortems` | INFERENCE | *(recorded_at only)* | append-only | §33.6 |
| `model_runs`, `agent_traces` | Infra/observability (not FACT/DERIVED/INFERENCE/JUDGMENT in the investment sense — operational metadata) | *(recorded_at only)* | append-only log | §34 |
| `component_evaluations`, `oss_component_reviews` | DERIVED (test results) + JUDGMENT (promotion decision) | *(recorded_at only; criteria frozen before results, per `docs/open_source_policy.md` §2.1)* | append-only | §14 |
| `methodology_versions` | JUDGMENT (RFC-approved) | publicly_available_at, superseded_publicly_at | append-only; new version supersedes old, old preserved | §64-65 |

---

## 7. Unresolved data-model questions (not decided here)

Per the instruction to surface ambiguities rather than silently choose:

- **`company_relationships` category is undecided.** Some relationship edges (e.g., a disclosed supplier relationship in a 10-K) are genuinely FACT-sourced; others (e.g., an LLM-inferred "this company competes with that one" edge) are INFERENCE. §45 does not specify how edges are sourced or whether the two are stored in the same table with a `source_type` discriminator or in separate tables. Recommend resolving this when Phase 13 (Cross-Company Graph) is actually built, not now. *(Not yet reflected in `docs/IMPLEMENTATION_PLAN.md`'s numbered ambiguity list — see the consistency review.)*
- **`regime_warnings` schema is a placeholder.** Its category is DERIVED in the sense that it aggregates warning-family signals deterministically, but the warning families themselves, their independence criteria, and combination logic are undefined (`docs/IMPLEMENTATION_PLAN.md` ambiguity #17). No column list is committed here beyond the point-in-time fields every entity needs.
- **Bitemporal scope per table** (`docs/IMPLEMENTATION_PLAN.md` ambiguity #13): the table above states which PIT fields are "meaningfully distinct" per entity as a reasonable reading of §3.1's general principle, but this is this document's judgment call about applicability, not a spec-mandated per-table list — flagged in case a future methodology decision narrows or widens it.
- **Reference class point-in-time reconstruction mechanics** (§28's "must be point-in-time constructible where used historically") are stated as a requirement here but the actual reconstruction algorithm (how a reference class is rebuilt as of a past date without using information unavailable then) is not designed in this document — it depends on the reference-class matching methodology, which is ambiguity #8.
- **How `publicly_available_at` is actually determined at ingestion/backfill time is not designed here.** For same-day ingestion it's straightforward (approximately "now"); for a backfill, correctly setting it to the *true* historical public-availability date depends on the source itself carrying a reliable publication timestamp (which filings/press releases generally do, but which some secondary sources may not). Where a source's true public-availability time cannot be determined with confidence, the correct system behavior is to record that uncertainty explicitly (e.g., an `UNKNOWN`-bounded estimate) rather than silently defaulting to ingestion time — but the exact mechanism for this is left to implementation, not designed here.

None of these are resolved by this document. They are tracked here so they are visible when the relevant phase begins.
