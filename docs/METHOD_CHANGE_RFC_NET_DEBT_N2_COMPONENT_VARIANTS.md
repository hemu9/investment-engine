# METHOD CHANGE RFC — Net Debt N2: Preserving Every Distinct Debt and Cash Component Value (C09)

**Status:** PROPOSED, **Revision 1** (2026-10-12 UTC). A design and evidence proposal only.
- **N2 is unapproved.** The owner deferred it in `docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md` §11, and it stays unapproved until a separate decision.
- **Nothing is changed:** no production code, test, schema, `ENGINE_SPEC.md`, historical record, earlier diagnostic or legacy store.
- **Base:** master `0338f5c`. The approved net-debt contract (N1′, P0, C1, N1b, COMPARISON_ONLY) is merged and unchanged.
- **Unchanged status:** outputs remain `SHADOW_ONLY`, TTM comparison and valuation stay disabled, v2.5 is inactive, and the S0 gate is not passed.

**Evidence:** `diagnostics/s0_net_debt_blockers/n2_component_variants.py` → `n2_component_variants.json` (part J, appended). Parts A–I and their outputs are untouched, and each stays tied to the code version it was produced with.

**Scope of this authorization:** diagnostic and design work only. Implementation needs a separate decision (§9).

## Decision table

| # | Proposal | Type |
|---|---|---|
| N2-A | Variant-distinct identity for the eight S0b-5 component instants, bound to canonical-fact chunks (§3.1–§3.6) | Producer change; persisted data in **existing** types (`MetricObservation`, `SourceChunk`); a new observation-id form for these instants |
| N2-B | Value rule: stage 1's covered-fact rule for these instants (non-finite, string and boolean values refused) (§3.2) | Producer change (today such values are written) |
| N2-C | Units: kept as part of identity, never converted, and mixed recorded units refused (§3.7, §3.9) | Producer and consumer rule (P0, C1) |
| N2-D | Public availability of a late variant: its retrieval time, the latest plausible bound (§3.8) | Point-in-time rule |
| N2-E | Legacy stores: never migrated; unit-unrecorded instants stay eligible as today (§3.10) | Consumer rule (unchanged behaviour) |
| N2-F | NET_DEBT ids: unchanged, one per (filing, date) (§3.11) | Unchanged |

## 1. Problem and evidence

**C09** (`docs/S0_NET_DEBT_R1_IMPLEMENTATION.md` §7.6–§7.7; pinned by `test_p11_…`). Today's instant identity is `XBRL-{cik}-{metric}-{accn}-INSTANT-{end}`. It carries neither the value nor the unit, so a second value for the same component, filing and date collides with the first:
- **Across runs:** the later value is never written. P0 refuses only in the run that sees it, and every later evaluation sees only the stored value.
- **Within one response:** S0b-5's in-run inconsistent-duplicate refusal applies, but the second value is still never stored.
- **Units:** `_facts_for` flattens unit arrays. Equal numbers in different units are silently treated as a replay, and the unit is lost.
- **Precision:** values are compared as floats, so two different reported decimals that round to one float are treated as one value.

**Measured with today's production** (part J, synthetic cases J1–J12; current production is the baseline):

| Case | Current production | Effect |
|---|---|---|
| J1: R2 → NET_DEBT 600 and an evaluation; a later retrieval reports DebtCurrent 150 | 150 is never stored; every evaluation stays SOLVED 600 | The disagreement is invisible to C1 forever |
| J2: J1 with the values in the opposite order | SOLVED **650** | The usable value depends on retrieval order |
| J3: 100 and 150 in one response | Refused in each run; 150 never stored | The refusal exists only in run skips |
| J6: DebtCurrent 100 USD and 100 EUR | SOLVED 600 | Equal numbers in different units are merged |
| J7: debt in USD, cash only in EUR | SOLVED 600 | Units are mixed silently |
| J9: DebtCurrent = `Infinity` | Written as a FACT (+inf), then excluded by P0 | A non-numeric reading is stored as a fact |
| J10: 9007199254740992 then 9007199254740993 | SOLVED (the second value is a "replay") | Different reported decimals are conflated |

**Real-data incidence** (the hash-verified #24 DEVELOPMENT evidence, 13 issuers): 6,020 debt and cash instant facts in 62 concept responses. **Every response has exactly one unit array (USD).** None has a duplicate (accession, date) within one response, a non-canonical numeric spelling, or a non-finite or non-numeric value. A cross-run differing value cannot occur in this evidence at all: every layout replays one fetched snapshot. **N2 therefore cannot be expected to change any outcome on this sample**, and none changes (§6).

## 2. Constraints this contract keeps

- **Append-only.** No stored observation, chunk, document or evaluation is modified, re-identified or migrated.
- **Claims, not truth.** A variant is a claim that a response contained a value. Preserving it never establishes its correctness, scope, unit comparability or that it supersedes anything.
- **No inferred restatement or supersession.** There are no restatement links, no latest-wins and no preference by retrieval time, form, filing date or source.
- **Independence.** The same issuer repeating a figure, in a later filing or a later retrieval, is not corroboration.
- **No silent extension.** There is no currency conversion, unit normalization, debt-definition change, rounding tolerance or legacy migration (§7).
- **Point-in-time semantics.** The producer reads under OPERATIONAL_REPLAY_AS_OF at its run's `recorded_at`; the reverse DCF reads under RESEARCH_AS_OF. Both keep the scoped reads and the shared resolver (#32).
- **Identifiers are never parsed for meaning.** They are compared only by recomputation from stored provenance, as in stage 1's V5.

## 3. Proposed contract (exact)

### 3.1 Scope

- **Covered:** SEC XBRL `companyconcept` **instant** facts (no `start`) of the eight S0b-5 component concepts in `DEBT_COMPONENT_METRIC_IDS`, ingested by the SEC XBRL producer.
- **Unchanged:**
  - duration facts of these concepts (still skipped);
  - every other metric (covered durations already have stage 1's variant identity);
  - NET_DEBT's derivation contract (N1′, P0, C1, N1b, COMPARISON_ONLY), apart from §3.9's added checks.

### 3.2 Value rule (N2-B)

Stage 1's covered-fact rule (`fact_value_token`, annual-period RFC D2a) applies:
- **Kept:** a JSON numeric token, as its exact text.
- **Canonicalized:** an already-parsed finite number, with no claim about its original spelling.
- **Refused:** strings, booleans, `NaN`, `±Infinity` and other values. Each gets a typed skip (`refused (…)`) and is never coerced or written.

This changes today's behaviour, which writes `float(val)`, including non-finite values that P0 then excludes. The canonical value is `canonical_decimal(token)`: exact, with no rounding context.

### 3.3 Observation identity

One observation per **distinct variant**: (taxonomy, concept, unit, end, accession, canonical decimal).
- **key** = stage 1's `fact_variant_key` with `start = null`, a SHA-256 over those fields.
- **observation_id** = `fact_observation_id(cik, metric_id, key)`, that is `XBRL-{cik}-{metric_id}-V-{key}`. This cannot collide with legacy instant ids or with duration variant keys, because `start` differs.
- **Other fields:** `claim_id` = its own id (an independent claim); category FACT; `reported_value` = float(token); `effective_at` = end at 00:00 UTC; `source_id` = the accession's filing document; `source_chunk_id` and `source_content_hash` = the canonical-fact chunk (§3.4).
- **Consequences:**
  - equivalent spellings (`100`, `100.0`, `1e2`) are **one** variant;
  - equal numbers in **different unit arrays** are **different** variants;
  - different canonical decimals are different variants **even when their floats are equal**.

### 3.4 Provenance: a canonical-fact chunk (existing `SourceChunk`)

- **Text:** stage 1's `canonical_fact_text`, with `start = null`. It holds taxonomy, concept, unit, end, accession, form, filed, fy, fp, `val_token` and `val_token_origin`; `frame` is excluded.
- **Binding:** `chunk_id = fact_chunk_id(text)`, and the chunk belongs to the filing document.
- **Locator:** `companyconcept {taxonomy}:{concept} units[{unit}] INSTANT {end} accn {accn}`.
- **Parser:** stage 1's parser rejects `start: null`, so implementation needs an instant-aware parser accepting exactly these twelve fields with a null `start`.

**Identity is reproduced without parsing ids (verification V-N2).** An observation with a chunk verifies only if:
- the chunk exists, its hash equals the observation's, and its id is derived from its text;
- the chunk belongs to the observation's document;
- the text is exactly one canonical instant fact;
- the concept maps to the observation's metric;
- `end` is the observation's date, and the document is the accession's filing document;
- `float(val_token)` equals `reported_value`;
- the variant key recomputed from the chunk matches the observation id's suffix.

The `cik` segment is not independently verifiable (no field records it). That limitation is inherited from stage 1.

### 3.5 Writing and replay

- **Atomic.** The document, chunk and observation are built in memory, checked with the repositories' own dependency checks, and written only if every check passes (stage 1 D7).
- **Same variant id, same chunk:** a replay, writing nothing.
- **Same variant id, different chunk** (another spelling or other metadata): nothing is attached, a skip is recorded, and the stored observation is unchanged.
- **Within one response,** facts are taken in canonical-text order, so which chunk is attached never depends on response order. Across runs, the first recorded chunk stays.

### 3.6 Claims, duplicates and disagreement

- Each variant is an independent claim. Two variants with different values for one (concept, unit, filing, date) are a **preserved disagreement**, whether they came in one response or in different runs.
- **Duplicates:**
  - the same variant twice is one claim;
  - the same value under different accessions (a later filing repeating it) gives separate claims, used only within their own filing's derivation (J12) and never counted as corroboration.
- **S0b-5's in-run inconsistent-duplicate marker** is replaced, for these instants, by the stored disagreement. A differing value can no longer share an id.

### 3.7 Units (N2-C)

- **The unit is part of identity and of provenance.** It is never converted, normalized or preferred.
- **Equal numbers in different units never agree.**
- **N2 does not decide which units are acceptable.** Combining a filer's net debt with a market price in another currency stays an open question outside N2 (§7).

### 3.8 Public availability of a late variant (N2-D)

- **Default.** A variant's `publicly_available_at` is its filing document's acceptance time, as today.
- **Late variant.** Under OPERATIONAL_REPLAY_AS_OF at this run's `recorded_at`, an **earlier run** has already stored claims of the same component, filing and date, and none of them states this value (in this unit, where the unit is recorded). The earlier retrieval did not contain the value. So its public availability is bounded by this retrieval, and `publicly_available_at` = max(acceptance, this run's `ingested_at`): the latest plausible bound (AGENTS.md). The same holds for the chunk, and for any NET_DEBT derived from it.
- **Values first seen together in one retrieval** share the acceptance time.
- **Effect.** RESEARCH_AS_OF(T) for T before the late retrieval does not see the late value. So re-evaluating at an earlier evaluation's own as-of date reproduces it (J1, J8). The precision (BOUNDED) and the earliest bound are not recorded: no availability-envelope field exists (§81.4; §7).

### 3.9 Derivation and validation (additions to P0 and C1)

**P0, under OPERATIONAL_REPLAY_AS_OF at the run's `recorded_at`:**
- **Eligibility:** A3′ unchanged. In addition, a chunk-bound observation must pass V-N2; one that fails is excluded with `UNVERIFIED_VARIANT_PROVENANCE`.
- **Single value per component:** one float value among eligible observations, **and** one (unit, canonical decimal) among eligible chunk-bound ones. Otherwise the date is refused as "inconsistent component values". Today's message is kept.
- **Units:**
  - one component in more than one recorded unit → refused as `COMPONENT_UNITS_DIFFER`;
  - components of the filing at the date in more than one recorded unit → refused as `MIXED_UNITS`.

  No unit is converted or preferred.
- **Input citation:** unchanged. It is the lowest observation id among the eligible, equal-valued observations of each component (the engine's existing selector).

**C1, under RESEARCH_AS_OF:**
- **Eligibility:** unchanged, plus V-N2 for chunk-bound evidence.
- **New findings,** checked after every existing check passes:
  - `UNVERIFIED_VARIANT_PROVENANCE` (an input fails V-N2);
  - `COMPONENT_UNITS_DIFFER`;
  - `INCONSISTENT_COMPONENT_VISIBLE` (equal floats, different decimals);
  - `MIXED_UNITS`.

  A candidate with any of them becomes a comparison-only claim under the approved COMPARISON_ONLY rule.
- **Cross-run disagreement needs no new rule:** once a variant is stored, C1's existing `INCONSISTENT_COMPONENT_VISIBLE` sees it.
- **Implementation note:** the reverse DCF would need read access to chunks; today it reads documents and period identities only.
- **Unchanged:** the guard (N1b) and its precedence. The guard still compares numbers only, as documented.

### 3.10 Existing (legacy) stores (N2-E)

- **Never modified.** Legacy instants are never migrated, re-identified or annotated.
- **Unrecoverable:** their unit, original token and source fact cannot be recovered from the store, and N2 never infers them.
- **Eligibility:** they stay eligible exactly as today, as **unit-unrecorded** evidence. They contribute a value, never a unit.
- **Re-ingestion.** A later run under N2 writes variants beside them:
  - **equal value:** the variant is the same issuer fact recorded under a second identity scheme. It is not corroboration, and it agrees by value.
  - **different value:** a preserved disagreement, which refuses (C09 closed going forward).
- **Not proposed:** requiring a recorded unit on every input (N2-ALT-4). Measured, it removes every usable legacy row (§6).

### 3.11 Existing NET_DEBT ids (N2-F)

NET_DEBT ids stay one per (filing, date).
- **When later variants make a stored derivation unreproducible:** P0's existing rule applies. Nothing is written, a typed "not reproduced" skip is recorded, and the stored NET_DEBT and every evaluation made from it are unchanged.
- **Consumption** is governed by C1. The stored NET_DEBT becomes comparison-only once the variant is visible under RESEARCH_AS_OF (J1, J11).
- **A later retrieval repeating only the old value** does not restore it: the differing claim stays stored (J11).

## 4. Alternatives

| Alternative | Assessment (part J) |
|---|---|
| N2-ALT-0: status quo | C09 stays. The resolved value depends on retrieval order (J2), and units and decimals are conflated (J6, J7, J10) |
| N2-ALT-1: keep legacy ids and add a separate "variant record" type | Needs a new persisted record type (schema authorization). It gives nothing the chunk binding lacks for C09 |
| N2-ALT-2: input-digest NET_DEBT ids, so a differently derived NET_DEBT can be written beside the old one | No status change in any real-data store or synthetic case. It renames NET_DEBT ids (evidence ids change on 114 one-run rows) and, where derivations change, multiplies NET_DEBT claims. **Not recommended** |
| N2-ALT-3: the filing's acceptance time for every variant | Retroactive: J1's re-evaluation at the first evaluation's own as-of date changes from SOLVED 600 to INSUFFICIENT, and J8 refuses from 2026-03-01. It asserts public availability the evidence does not establish. **Not recommended** |
| N2-ALT-4: the consumer requires a recorded unit on every input | Fresh N2 stores are unchanged. Legacy stores lose all 8 usable rows (MCD), in every layout. **Not recommended**; a migration or re-fetch policy would be a separate decision |
| N2-ALT-5: a typed instant record carrying unit, CIK and an availability envelope | Would make the CIK and the availability precision verifiable, but is a schema change. **Not proposed**; listed for the owner (§9, decision 6) |

## 5. Acceptance cases (all run in `n2_component_variants.json`)

Every case runs under:
- current production, which is the baseline;
- the reference model's transcription of production (control K1: identical stores and skips);
- the N2 reference model;
- N2-ALT-2 and N2-ALT-3.

**Immutability is checked after every step:** every earlier observation and every stored evaluation must be unchanged. There were 0 violations, in every case and policy.

| Case | Current production | N2 (proposed) |
|---|---|---|
| J1 C09: NET_DEBT 600 and an evaluation stored; a later retrieval reports DebtCurrent 150 | 150 never stored; SOLVED 600 at every date | 150 stored as a late variant. P0 refuses and records "not reproduced". After the retrieval: INSUFFICIENT (`NET_DEBT_NOT_REVALIDATED`). At the first evaluation's own as-of: SOLVED 600, reproducing the stored evaluation, which is unchanged |
| J2 reversed order | SOLVED 650 (order-dependent) | Before the second retrieval: 650; after it: INSUFFICIENT. The final state is the same as J1's |
| J3 two values in one response | Refused per run; 150 never stored | Both stored; refused in every run |
| J4 identical replay | No new claim | No new claim |
| J5 spellings `100`, `100.0`, `1e2` | One claim | One variant; the later spellings are skips, never claims; SOLVED 600 |
| J6 100 USD and 100 EUR | SOLVED 600 (merged) | Two variants; `COMPONENT_UNITS_DIFFER`; no NET_DEBT |
| J7 debt USD, cash EUR | SOLVED 600 | `MIXED_UNITS`; no NET_DEBT |
| J8 boundaries | OPERATIONAL: 100 only. RESEARCH: MISSING before the filing, then 600 | OPERATIONAL: [100] before the second run, [100, 150] after. RESEARCH: MISSING before the filing public, 600 before the late retrieval, INSUFFICIENT after |
| J9 `Infinity` | Written (+inf), excluded by P0 | Refused at ingestion, never written |
| J10 equal floats, different decimals | SOLVED (conflated) | Two variants; refused; INSUFFICIENT |
| J11 a later retrieval repeats only 100 | SOLVED 600 | Stays INSUFFICIENT: the 150 claim remains |
| J12 a second filing repeats the same values | SOLVED 600 (two NET_DEBT claims) | The same; never counted as corroboration |

**Controls** (any failure stops the run; all pass):
- **K1.** The reference model's transcription of production reproduces production exactly: every observation, document and chunk fingerprint, and every component and NET_DEBT skip, on all 39 real-data fresh stores and all 12 synthetic cases.
- **K2.** The N2 consumer overlay is production C1 plus added findings. With no chunk-bound instant it reproduces the engine on every legacy row.
- **K3.** Every DEVELOPMENT input file is hash-checked against #24's manifest, and the master export against part H's record.
- **K4.** Legacy rows under the current engine equal part I's.

The output reproduces **byte for byte** on a rerun.

## 6. Measured effects (#24 DEVELOPMENT data, 13 issuers × 19 dates; UNIMPLEMENTED reference model)

**Fresh stores** (built from scratch per policy; CONFLICTING / INSUFFICIENT / SOLVED):

| Policy | One run | Combined first | Components first |
|---|---|---|---|
| Current production | 19/220/8 | 19/220/8 | 19/220/8 |
| N2 | 19/220/8 | 19/220/8 | 19/220/8 |
| N2-ALT-2, N2-ALT-4 | 19/220/8 | 19/220/8 | 19/220/8 |

- **Usable set:** MCD's 8 rows under every policy.
- **Stored claims:**
  - the same 6,020 component claims in 6,020 (metric, filing, date) groups;
  - under N2 all are chunk-bound (+6,020 chunks), with none under today's producer;
  - no group holds more than one value, and 0 variants are late;
  - NET_DEBT is unchanged: 247 / 247 / 413.
- **Evidence:** 28 rows per layout cite renamed component ids. Their id-free descriptors (metric, filing, date, value, category) are **identical** on every row. Notes differ only where they cite those ids.
- **Layout dependence is unchanged.** Statuses are layout-independent, and the net-debt condition still differs on MRK's 19 and UNH's 4 rows when components come first. Those are stale R2 derivations stored before the combined total. **N2 does not remove that history dependence**, because it concerns stored derivations, not component values.

**Legacy stores** (master's producer, rebuilt from part H's verified export):

| Store and engine | One run | Combined first | Components first |
|---|---|---|---|
| As is, current engine | 22/217/8 | 33/206/8 | 22/217/8 |
| As is, N2 consumer | 22/217/8 (identical rows) | 33/206/8 (identical) | 22/217/8 (identical) |
| As is, N2-ALT-4 consumer | 22/225/**0** | 33/214/**0** | 22/225/**0** |
| Plus one current-producer run | 22/217/8 (identical) | 33/206/8 | 22/217/8 |
| Plus one N2 run | 22/217/8 | 33/206/8 | 22/217/8 |

- **After one N2 run:**
  - every legacy component gains an equal-valued variant twin: 12,040 component claims, in 6,020 groups with a repeated equal value, none with differing values;
  - statuses, usable rows, net-debt inputs and values are unchanged;
  - evidence changes on 28 rows per layout (UNH 14, WMT 14), where the guard now cites the same combined total twice, once under each identity scheme. That repetition is the same issuer fact, not corroboration. Whether evidence and notes should collapse such twins is a surfacing rule and needs its own decision (§8).
- **Layout dependence is unchanged.** As before, combined-first legacy stores differ from one-run stores on 11 statuses and 48 net-debt conditions (MRK 19, UNH 15, WMT 14), because of the derivations today's producer stored.

## 7. Persisted data, authorization and what N2 does not do

**Within existing types:**
- new `MetricObservation`s with a new id form, and new `SourceChunk`s;
- no new type, field or schema;
- new internal C1 findings, and producer skip texts.

**What needs separate authorization:**
- **N2 itself** (decisions 1–5);
- a typed instant record, a CIK or unit field, or an availability-envelope field (N2-ALT-5; schema);
- reverse-DCF chunk access (implementation wiring, covered by an N2 implementation authorization);
- any de-duplication of same-fact twins in evidence or notes (a surfacing rule).

**Not part of N2:**
- currency conversion and unit normalization;
- which units are acceptable;
- debt definitions, rounding tolerance or materiality;
- legacy migration or re-fetch;
- restatement continuity or supersession;
- typed accession binding;
- any change to N1′, P0, C1, N1b or COMPARISON_ONLY beyond §3.9;
- any influence-state or gate change.

## 8. Limitations

- **No real-data benefit can be shown on this sample:** none of the C09, unit or precision conditions occurs in it (§1). The benefit is the synthetic cases'. A sample of repeated retrievals over time would be needed to measure real incidence.
- **Not everything order-dependent is removed:**
  - stored stale derivations still make refusal reasons history-dependent (§6);
  - which value of a disagreement is late, and so research-visible first, depends on retrieval order (J2). That is real retrieval history, not an artifact.
- **Retrieval order still matters in two places:**
  - with the late bound, the earliest public time of a late value is not recorded, and neither is the precision (no envelope field);
  - across runs, the first recorded chunk of a variant stays.
- **A value never retrieved cannot be preserved.** C09 is closed only for values some run actually received.
- **Legacy values stay as they are:** unit-unrecorded, never re-verified. A legacy value and an equal variant are treated as agreeing by value without a unit check.
- **Same-fact twins** appear in evidence after re-ingestion.
- **The guard compares numbers only.** A combined total in another unit is reported as unreconciled (conservative).
- **The CIK segment of an id is not verifiable** (as in stage 1).
- **One 13-issuer DEVELOPMENT sample.**

## 9. Smallest owner decisions

1. **N2-A:** variant-distinct, chunk-bound identity for the eight component instants (§3.1–§3.6), in existing types.
2. **N2-B:** the covered-fact value rule for these instants: refuse non-finite, string and boolean values at ingestion.
3. **N2-C:** units kept in identity, never converted; mixed recorded units refused in P0 and C1 (§3.7, §3.9).
4. **N2-D:** a late variant's public availability is its retrieval time, the latest plausible bound (§3.8). The alternative is N2-ALT-3.
5. **N2-E and N2-F:** legacy instants unchanged and eligible as unit-unrecorded; NET_DEBT ids unchanged. The alternatives are N2-ALT-4 and N2-ALT-2.
6. **Separately, only if wanted:** schema for an availability envelope or a typed CIK/unit binding (N2-ALT-5), and a rule for same-fact twins in evidence.

## 10. Recommendation

Approve N2-A through N2-F as stated, if C09 is to be closed for values the system actually receives:
- it preserves every distinct reported component value;
- it makes a later disagreement visible to P0 and C1 without changing any stored record;
- it never treats equal numbers in different units, or different reported decimals, as agreement.

On this sample it changes identities and stored provenance only, not outcomes.

**What it does not do:**
- improve coverage;
- remove the history dependence of refusal reasons that comes from stored derivations;
- establish any value's correctness.

Nothing is implemented.

## Appendix: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | §1, §5, §6 |
| Proposed change | §3 |
| Alternative explanations | §1: C09 against real incidence; §8: what N2 does not explain |
| Historical cases affected | §6 (none change status); §3.10 (legacy stores) |
| Expected benefit | §5 synthetic cases; no measured real-data benefit (§8) |
| Potential failure mode | §8; N2-ALT-3 and N2-ALT-4 in §4 |
| Simple baseline comparison | §4–§6, against current production (K1) |
| Validation results | §5 controls K1–K4, reproducibility |
| Hidden-test result | Not run: no VALIDATION or reserve evidence was read |
| Decision | Pending (§9) |
