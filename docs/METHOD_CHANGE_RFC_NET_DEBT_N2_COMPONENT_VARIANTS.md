# METHOD CHANGE RFC — Net Debt N2: Preserving Every Distinct Debt and Cash Component Value (C09)

**Status:** PROPOSED, **Revision 3** (2026-10-12 UTC). A design and evidence proposal only.
- **N2 is unapproved.** The owner deferred it in `docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md` §11, and it stays unapproved until a separate decision.
- **Nothing is changed:** no production code, test, schema, `ENGINE_SPEC.md`, historical record, earlier diagnostic or legacy store.
- **Base:** master `0338f5c`, with the approved net-debt contract (N1′, P0, C1, N1b, COMPARISON_ONLY) merged and unchanged.
- **Unchanged status:** outputs remain `SHADOW_ONLY`, TTM comparison and valuation stay disabled, v2.5 is inactive, and the S0 gate is not passed.

**Revision history** (each revision is preserved in git; every evidence output is appended, never rewritten):
- **Revision 1** (`ccc9d1d`). Evidence: part J, `diagnostics/s0_net_debt_blockers/n2_component_variants.py` → `.json`, preserved unchanged.
- **Revision 2** (`34c26c9`). The owner independently reproduced three gaps in Revision 1's contract and reference model. Evidence: part K, `diagnostics/s0_net_debt_blockers/n2_revision2.py` → `n2_revision2.json`, appended. Part K reproduces each gap under a transcription of Revision 1's model (control K5: identical to part J's model), then measures Revision 2.
  1. **Exact decimals did not survive representation checks.** Take noncurrent debt 9007199254740992, current debt 0 and cash 0, with a combined total of 9007199254740993. Revision 1 wrote NET_DEBT and recorded that R1 agrees with R2, and its C1 accepted it. Distinct identities preserve distinct claims, but every later comparison was a float comparison. **Corrected in §3.12.**
  2. **Known different units became a same-quantity cash conflict.** A validated USD derivation (debt 800, cash 200) sat beside another filing's EUR combined total of 800 and EUR cash of 250. Revision 1 returned CASH_VALUE_CONFLICT, and its notes called unit identity unknown although the chunks record both units. **Corrected by the comparison matrix in §3.13.**
  3. **Legacy float equality was used as evidence of earlier visibility.** In Revision 1's late-variant rule (its N2-D), a new EUR claim matching a legacy float took the filing's February availability on the strength of that match. The rule also treated an earlier stored claim as proof that an earlier retrieval lacked a value, which partial or failed ingestion breaks. **Corrected in §3.8**, which also withdraws Revision 1's blanket claim that a research re-evaluation reproduces an earlier evaluation.

  Revision 2 also corrects two descriptions in Revision 1's §3.5:
  - The write is **not atomic**: D7 has no cross-repository transaction.
  - "No new record type or field" is not the same as "nothing new to authorize": the instant canonical-chunk format and its parser are a new trusted contract.
- **Revision 3** (this text). The owner reproduced four further gaps in Revision 2's reference model. Evidence: part L, `diagnostics/s0_net_debt_blockers/n2_revision3.py` → `n2_revision3.json`, appended. Part L reproduces each gap with part K's model as pinned at `34c26c9` (control L1 checks part K's source against that commit). Parts J and K and their outputs are unchanged.
  1. **Decimal arithmetic still rounded.** Revision 2 summed `decimal.Decimal` values in the ambient 28-digit context, so noncurrent 1E28 + current 1 "agreed" with a combined total of 1E28, and candidate differences had the same exposure. Part K's answers even change with the ambient precision: L1 resolves at precision 5 and 28 and is refused at 200, and L1d is falsely unreconciled at 5. **Corrected in §3.12:** exact rational arithmetic, independent of any context.
  2. **Exactly equal candidates still conflicted.** Revision 2 kept float conflict detection for NET_DEBT candidates, so exact 0.3 against exact 0.3 conflicted (stored as 0.30000000000000004 and 0.3). **Corrected in §3.14:** candidates are compared with the matrix in both directions, with deterministic representative selection.
  3. **Candidate-level UNESTABLISHED was ignored.** A float-only NET_DEBT FACT of 9007199254740992.0 beside an exact derivation of 9007199254740993 still resolved, because Revision 2 relabelled only some outcomes. **Corrected in §3.14:** a single coherent resolution path replaces the relabelling.
  4. **The cash matrix assumed total incompatibility.** A USD combined total that reconciles, with same-concept cash in EUR, only added a note, so the evaluation stayed SOLVED 600. **Corrected in §3.13:** the assumption is removed, and the outcome is proposed explicitly as a **further policy change** (cash policy A) beside the unchanged alternative (B).

**Scope of this authorization:** diagnostic and design work only. Implementation needs a separate decision (§9).

## Decision table

| # | Proposal | Type |
|---|---|---|
| N2-A | Variant-distinct identity for the eight S0b-5 component instants, bound to canonical-fact chunks (§3.1–§3.6) | Producer change. Data in **existing** types, with a new observation-id form **and a new trusted chunk format and parser contract** (§3.4) |
| N2-B | Value rule: stage 1's covered-fact rule for these instants (§3.2) | Producer change: non-finite, string and boolean values are refused, where today they are written |
| N2-C | Exact comparison, in exact rational arithmetic independent of any decimal context, wherever reported values are compared; valuation arithmetic unchanged (§3.12) | **Change to approved comparisons** in P0, C1 and N1b: stricter, with new refusal reasons |
| N2-D | Public availability from the variant's own accession attribution; uncertain availability only from the variant's own contradicting evidence (§3.8) | Point-in-time rule |
| N2-E | Unit comparability matrix for components, representations, the guard, cash and NET_DEBT candidates (§3.13) | **Change to the approved guard and conflict detection:** known-incompatible units give NOT_COMPARABLE, never a value conflict or agreement |
| N2-F | Legacy stores never migrated; unit-unrecorded instants evaluated as today and labelled; NET_DEBT ids unchanged (§3.10, §3.11). A2b and N2-ALT-6 stay pending legacy-policy choices | Consumer rule (today's legacy behaviour kept) |
| N2-G | NET_DEBT candidate resolution under the matrix, with precedence and representative selection (§3.14) | **Change to approved conflict detection and resolution:** an exact disagreement survives float equality; an established exact equality no longer conflicts on float arithmetic alone; candidate UNESTABLISHED and NOT_COMPARABLE are insufficiencies |
| N2-H | Cash policy A: same-concept cash in a different recorded unit, in a filing whose combined total is compared, makes the evaluation INSUFFICIENT (§3.13) | **A further policy change to the approved cash check**, requiring its own approval. Policy B (note only, no change) is the alternative |

## 1. Problem and evidence

**C09** (`docs/S0_NET_DEBT_R1_IMPLEMENTATION.md` §7.6–§7.7, pinned by `test_p11_…`). Today's instant id is `XBRL-{cik}-{metric}-{accn}-INSTANT-{end}`, carrying neither value nor unit, so a second value for one component, filing and date collides with the first:
- **Across runs:** the later value is never written.
- **Within one response:** the second value is refused for that run only.
- **Units:** they are flattened, so equal numbers in different units merge.
- **Precision:** everything is compared as floats.

Part J (Revision 1) and part K measure each consequence under current production:
- J1 / A4: C09's later value is never stored.
- J2: the resolved value depends on retrieval order.
- J6, J7: units merge.
- J9: `Infinity` is written as a fact.
- J10: decimals that collide as floats are conflated.
- X1 and X2 (part K): production also derives NET_DEBT where the exact reported totals differ.
- X3: production refuses where the exact totals agree but the floats do not (0.1 + 0.2 against 0.3).

**Real-data incidence** (the hash-verified #24 DEVELOPMENT evidence, 13 issuers; parts J and K):
- 6,020 debt and cash instant facts in 62 concept responses, each with one unit array (USD);
- no duplicate (accession, date) within a response, no non-canonical spelling, and no non-finite or non-numeric value;
- **no decimal that is not an integer, none at or above 2^53, and none a float cannot represent exactly;**
- a cross-run differing value cannot occur: every layout replays one fetched snapshot.

**No C09, unit, availability or exactness condition occurs in this sample, so no real-data outcome can change, and none does (§6).**

## 2. Constraints this contract keeps

- **Append-only.** No stored observation, chunk, document or evaluation is modified, re-identified or migrated.
- **Claims, not truth.** A variant records that a response contained a value. Preserving it establishes neither correctness, scope, unit comparability nor supersession.
- **No inferred restatement or supersession.** There are no restatement links, no latest-wins and no preference by retrieval time, form, filing date or source.
- **Independence.** The same issuer repeating a figure, in a later filing or retrieval, is not corroboration.
- **No silent extension:** no currency conversion, unit normalization, debt-definition change, **rounding tolerance** or legacy migration (§7).
- **Two point-in-time semantics, never conflated.**
  - **RESEARCH_AS_OF** answers what was public. A research re-evaluation **may legitimately change** when earlier-public evidence is backfilled.
  - **OPERATIONAL_REPLAY_AS_OF** answers what this system had recorded. Reproducing what the system knew is its role, not research's.
  - **Stored evaluations are immutable** in both cases.
- **Identifiers are never parsed for meaning.** They are compared only by recomputation from stored provenance.

## 3. Proposed contract (exact)

### 3.1 Scope

- **Covered:** SEC XBRL `companyconcept` **instant** facts (no `start`) of the eight S0b-5 component concepts in `DEBT_COMPONENT_METRIC_IDS`.
- **Unchanged:** durations of these concepts (still skipped), every other metric, and NET_DEBT's approved contract except where §3.9, §3.12 and §3.13 state a change.

### 3.2 Value rule (N2-B)

Stage 1's covered-fact rule (`fact_value_token`, annual-period RFC D2a) applies:
- **Kept:** a JSON numeric token, as its exact text.
- **Canonicalized:** an already-parsed finite number, with no claim about its original spelling.
- **Refused:** strings, booleans, `NaN`, `±Infinity` and other values, each with a typed skip, never coerced or written.

The canonical value is `canonical_decimal(token)`: exact, with no rounding context.

### 3.3 Observation identity

One observation per **distinct variant**: (taxonomy, concept, unit, end, accession, canonical decimal).
- **key** = stage 1's `fact_variant_key` with `start = null`.
- **observation_id** = `fact_observation_id(cik, metric_id, key)`.
- **Other fields:** `claim_id` = its own id; category FACT; `reported_value` = float(token); `effective_at` = end at 00:00 UTC; `source_id` = the accession's filing document; `source_chunk_id` and `source_content_hash` = the canonical-fact chunk.
- **Consequences:** equivalent spellings are one variant, while different unit arrays and different canonical decimals are different variants. **Distinct identities alone do not preserve exact disagreement:** that needs §3.12's comparisons, because `reported_value` is a float.

### 3.4 Provenance: a canonical-fact chunk (existing `SourceChunk`; a new trusted format)

- **Text:** stage 1's `canonical_fact_text` with `start = null`, holding taxonomy, concept, unit, end, accession, form, filed, fy, fp, `val_token` and `val_token_origin`; `frame` is excluded.
- **Binding:** `chunk_id = fact_chunk_id(text)`, and the chunk belongs to the filing document.
- **Locator:** `companyconcept {taxonomy}:{concept} units[{unit}] INSTANT {end} accn {accn}`.

**This is a new trusted format and parser contract**, though no new record type or field is added. Stage 1's parser rejects `start: null`, and consumers would start trusting the chunk's `unit` and `val_token` for comparisons. Implementing it therefore needs explicit authorization of:
- the instant canonical-text format;
- an instant-only parser (exactly these twelve fields, `start` null);
- the verification rules below.

**Verification (V-N2), by recomputation only.** An observation with a chunk verifies only if:
- the chunk exists, its hash equals the observation's, and its id is derived from its text;
- it belongs to the observation's document;
- it is exactly one canonical instant fact;
- its concept maps to the observation's metric;
- its `end` is the observation's date, and the document is the accession's filing document;
- `float(val_token)` equals `reported_value`;
- the recomputed variant key matches the id.

Chunk-bound evidence that fails V-N2 is ineligible (`UNVERIFIED_VARIANT_PROVENANCE`). The id's `cik` segment is not independently verifiable, as in stage 1.

### 3.5 Writing, replay and failure handling (corrected)

**There is no cross-repository transaction** (annual-period D7 states the same).
- **Prevalidation.** The document (existing or new), the chunk and the observation are constructed in memory. The same pure dependency checks the repositories run are applied first. Any failure writes nothing for that variant and records a skip.
- **Staged writes.** Otherwise the document is written (idempotent), then the chunk, then the observation, as separate adds.
- **Interruption or a repository error part-way** can leave a document or chunk without its observation. Such orphans are not claims: nothing reads a chunk except through an observation.
- **No orphan observation:** the observation repository refuses an observation whose chunk does not exist.
- **The guarantee** is that a consumer never uses an instant variant whose chunk fails V-N2: a consumption guarantee, not storage atomicity.
- **Replay:**
  - the same variant id with the same chunk writes nothing;
  - the same id with a different chunk (another spelling or other metadata) attaches nothing, records a skip and leaves the stored observation unchanged.
- **Chunk order:** within one response, facts are taken in canonical-text order. Across runs, the first recorded chunk stays.

### 3.6 Claims, duplicates and disagreement

- **Each variant is an independent claim.** A disagreement is preserved within one response or across runs.
- **Repetition:** the same value under a different accession is a separate claim, never corroboration.
- **Verified duplicates.** A **verified duplicate** needs two verified claims with the same unit and the same exact decimal. N2's identity makes those one observation, so two stored observations are never verified duplicates of each other. In particular, a legacy record and a new claim with an equal float are **never** labelled verified duplicates (§3.10).

### 3.7 Units

The unit is part of identity and provenance, never converted, normalized or preferred. N2 does not decide which units are acceptable (§7). How units are compared is §3.13.

### 3.8 Public availability (N2-D, reworked)

**Evidence for filing-time availability** is the variant's own accession attribution: the response states the fact under accession *A* (and its `filed` date), and *A*'s filing document records its acceptance time. That is the same evidence every SEC fact relies on today, so a variant's `publicly_available_at` is the acceptance time. This holds whether the variant is retrieved first or later.

**What is never evidence about a variant's availability:**
- a legacy record's float, even an equal one: it does not establish the unit or the exact decimal the legacy record held;
- retrieval order;
- the presence of an earlier stored claim for the same component, filing and date. Earlier ingestion may have been partial or failed, so an earlier claim does not show that the earlier retrieval lacked this value;
- the absence of a claim.

**Uncertain availability.** It applies only when the variant's own canonical fact contradicts filing-time availability: `filed` is missing or unparseable, or the earliest instant of its `filed` date anywhere (00:00 at UTC+14) is after the accession's acceptance. Then `publicly_available_at` = max(acceptance, this retrieval's `ingested_at`), the latest plausible bound. That is recomputable from the chunk and the document, but **the precision (BOUNDED) and the earliest bound are not recorded**: no availability-envelope field exists (§81.4).

**Evidence of absence** (that a complete earlier retrieval did not contain a value) would need a retrieval-completeness record, which does not exist. It is **not proposed** (N2-ALT-5).

**Consequences:**
- **Research:** a later-retrieved, filing-attributed variant is visible to RESEARCH_AS_OF from the filing's acceptance. Re-evaluating an earlier date after it is retrieved can therefore change (A1, A2, A4): a legitimate backfill of earlier-public evidence.
- **Stored evaluations** are unchanged.
- **Operational replay:** OPERATIONAL_REPLAY_AS_OF at the earlier system time does not see the variant (A1, A4).
- **No promise:** Revision 2 makes no claim that research re-evaluation reproduces earlier evaluations.

### 3.9 Derivation and validation (additions to P0 and C1)

**P0** (OPERATIONAL_REPLAY_AS_OF at the run's `recorded_at`):
- **Eligibility:** A3′ unchanged, plus V-N2 for chunk-bound evidence.
- **Comparisons:** every pair of eligible claims of each component, then representation agreement and the long-term-debt cross-check, all under §3.12 and §3.13. The refusals are:
  - "inconsistent component values" (a DIFFERENT pair);
  - `COMPONENT_UNITS_DIFFER` (a NOT_COMPARABLE pair);
  - `EXACT_COMPARISON_UNESTABLISHED`;
  - `MIXED_UNITS` (recorded units across the filing's components);
  - `REPRESENTATIONS_DISAGREE` and failed cross-checks (exact);
  - `EXACT_AGREEMENT_UNESTABLISHED`.
- **What an assessment uses:** for each component, the recorded decimal when any consistent claim has one.
- **Citation is unchanged:** the lowest observation id among the component's eligible claims.

**C1** (RESEARCH_AS_OF):
- **Structural checks** run unchanged.
- **Numeric steps** run in the same order with §3.12 and §3.13's comparisons: R1-basis consistency, component consistency, units, representation agreement, the cross-check and cash priority.
- **New findings:** `UNVERIFIED_VARIANT_PROVENANCE`, `COMPONENT_UNITS_DIFFER`, `EXACT_COMPARISON_UNESTABLISHED` and `MIXED_UNITS`.
- **`VALUE_NOT_REPRODUCED` stays valuation arithmetic** (§3.12).
- **Reading chunks:** the reverse DCF would need read access to chunks; today it reads documents and period identities.

### 3.10 Existing (legacy) stores

- **Never touched:** legacy instants are never migrated, re-identified or annotated.
- **Unrecoverable:** their unit, original token, exact decimal and source fact, which N2 never infers.
- **Unit-unrecorded** and **exactness unknown**: they keep today's eligibility.
- **Comparisons:** a legacy record against anything follows §3.13's unrecorded-unit row, which is today's numeric behaviour, with precision loss detected where the other side records a decimal (§3.12).
- **Re-ingestion** writes variants beside legacy records:
  - **equal float:** labelled `EQUAL_AT_FLOAT_PRECISION` with the unit unrecorded on one side. Never a verified duplicate, never corroboration and never evidence of availability.
  - **a recorded decimal the legacy float cannot represent:** `EXACT_COMPARISON_UNESTABLISHED`, refused (X5).
  - **a different float:** a preserved disagreement, refused (C09 closed going forward for received values).

### 3.11 Existing NET_DEBT ids

NET_DEBT ids stay one per (filing, date).
- **Later variants or exact checks that make a stored derivation unreproducible:** P0 writes nothing and records "not reproduced", and the stored NET_DEBT and every evaluation are unchanged.
- **C1** then treats the stored NET_DEBT as a comparison-only claim (X4, A4).

### 3.12 Exact-decimal comparison (N2-C, new)

**Where it applies:** every comparison of **reported values**:
1. component claims against each other (P0, C1);
2. representation agreement, including R1's same-filing consistency check (P0, C1);
3. the long-term-debt cross-check (P0, C1);
4. the guard's combined total against a validated debt sum, and the same-concept cash comparison (N1b);
5. NET_DEBT candidates against each other (group conflict detection).

**How:** a reported quantity is (recorded decimal, if any; float; recorded unit, if any).
- **Exact arithmetic.** Every exact sum and difference (representation totals, debt sums, a candidate's debt minus cash) is computed in **exact rational arithmetic** from the recorded canonical decimals: each decimal becomes a rational number with no rounding. The result is therefore mathematically exact and **independent of any ambient `decimal` context, precision or rounding mode**.
- **Tested** (part L, L1–L1d, under ambient precisions 5, 28 and 200, with identical results): long coefficients (1E28 + 1), widely separated exponents (1E30 + 1E-30), cancellation (1E30 + 1 − 1E30) and agreement only exact arithmetic establishes (…789.5 + 0.5 = …790).
- **A sum's exact value** exists only when every member's decimal is recorded.

Two quantities compare as:
- **EQUAL:** both exact decimals are recorded and equal.
- **DIFFERENT:** both are recorded and differ, or the floats differ.
- **EQUAL_AT_FLOAT_PRECISION:** the floats are equal, and either neither has a recorded decimal, or the float-only side's exact binary value equals the other side's recorded decimal. No disagreement is established; exactness is unknown.
- **UNESTABLISHED:** the floats are equal, but a recorded decimal shows that the float-only side cannot represent it (X5). This is a refusal, never agreement.

**Where it does not apply: valuation arithmetic.**
- NET_DEBT's `reported_value` (debt sum minus cash) and every valuation input remain the engine's float arithmetic.
- C1's `VALUE_NOT_REPRODUCED` compares that arithmetic as today.
- X3 resolves on exact agreement with value 0.30000000000000004.
- **The float can depart from the exact amount** that the comparisons established. L1c resolves on an exact equality (both candidates exactly 1) with the representative's stored float 0.0, because float arithmetic cancelled 1E30 + 1 − 1E30. This proposal does not change valuation arithmetic. It reports the departure as a limitation (§8), and offers a fidelity requirement as a separate decision (N2-ALT-7).

**No rounding tolerance is introduced.** Equality is exact or not established.

**Authorization needed:** this changes approved float comparisons in P0, C1 and N1b. They become stricter where decimals are recorded, and they stop falsely disagreeing where exact sums agree. It also adds refusal reasons.

### 3.13 Comparison matrix for units (N2-E, new)

| Units of the two quantities | Numbers equal (§3.12) | Numbers differ |
|---|---|---|
| Both recorded, same unit | EQUAL (agreement in value only, never corroboration) | DIFFERENT: a **value conflict** |
| Both recorded, different units | **NOT_COMPARABLE**: never agreement | **NOT_COMPARABLE**: never a value conflict |
| Either unrecorded (legacy) | EQUAL_AT_FLOAT_PRECISION, or UNESTABLISHED (§3.12). Unit unknown; today's behaviour | DIFFERENT: today's behaviour, with the unit unknown, labelled so |

**Applied:**

| Comparison | DIFFERENT | NOT_COMPARABLE | UNESTABLISHED |
|---|---|---|---|
| Component claims (P0, C1) | refuse: inconsistent values / `INCONSISTENT_COMPONENT_VISIBLE` | refuse: `COMPONENT_UNITS_DIFFER` | refuse |
| Representations, cross-check | `REPRESENTATIONS_DISAGREE` / `LONG_TERM_DEBT_CROSS_CHECK_FAILED` | `MIXED_UNITS` | `EXACT_AGREEMENT_UNESTABLISHED` |
| Guard: combined total vs validated debt sum | `UNRECONCILED_COMBINED_DEBT_TOTAL` (approved) | **new** `COMBINED_TOTAL_NOT_COMPARABLE`, INSUFFICIENT | **new** `EXACT_COMPARISON_UNESTABLISHED`, INSUFFICIENT |
| Same-concept cash in a combined-total filing | `CASH_VALUE_CONFLICT` (approved) | **Never a conflict.** Policy A (proposed; a further policy change): **new** `COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE`, INSUFFICIENT. Policy B: a note only (Revision 2's behaviour) | INSUFFICIENT |
| NET_DEBT candidates (§3.14) | VALUE_CONFLICT, also when only the exact values differ (X8) | **new** `NET_DEBT_CANDIDATES_NOT_COMPARABLE`, INSUFFICIENT, unless comparable candidates conflict, which stays CONFLICTING | **new** `NET_DEBT_EXACT_COMPARISON_UNESTABLISHED`, INSUFFICIENT |

**Cash is assessed independently of the total.** Revision 2 assumed that cash in an incompatible unit always came with a combined total in an incompatible unit, whose NOT_COMPARABLE already made the evaluation insufficient. That assumption is removed. In L4, the total reconciles in USD (EQUAL) while the same-concept cash is in EUR:
- **Policy A:** the cash check the approved guard requires cannot be performed, so the evaluation is INSUFFICIENT (`COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE`). Incompatible cash never becomes a value conflict.
- **Policy B:** keeps Revision 2's note, and the evaluation stays SOLVED 600.

Policy A is **a further policy change requiring approval**. Nothing in the approved contract or earlier revisions authorizes it.

A candidate's unit is known only when all its inputs are verified variants in one unit. FACT NET_DEBT and other producers are unit-unrecorded.

**Two rules hold throughout:**
- A value conflict is reported only between comparable quantities.
- Inability to establish comparability is an insufficiency, never a conflict and never agreement.

**Explicit changes to the approved guard and conflict detection:**
- the new insufficiency reasons;
- cash in a known-different unit is no longer a conflict, and under policy A it is an insufficiency;
- an equal number in a known-different unit no longer reconciles (U2, U7);
- exact comparison (§3.12);
- candidate resolution (§3.14).

The approved outcomes for same-unit and unit-unrecorded evidence are unchanged (U4, U5, U6, U9).

### 3.14 NET_DEBT candidate resolution (N2-G, new in Revision 3)

**One resolution path.** It transcribes the approved `_resolve_net_debt`:
- MISSING and INCOHERENT_SNAPSHOT keep their meaning;
- C1 classification is unchanged in structure (§3.9);
- COMPARISON_ONLY is unchanged.

Where no candidate and no guard comparison involves a recorded unit or a recorded exact decimal, it **is** the approved resolver, unchanged (control L3: production reproduced row for row).

**Candidate quantities come only from validated provenance:**
- **A validated in-scope candidate whose every input is a verified variant** has an exact amount (exact debt sum minus exact cash) and a unit (its inputs' single recorded unit).
- **Comparison-only, retained-invalid and out-of-scope candidates** (FACT NET_DEBT, other producers, legacy derivations) are float-only with an unrecorded unit, exactly as the engine sees them today. Their exactness and unit are never inferred.

**Comparison.** Every pair of visible candidates, comparison-only claims included, is compared with the matrix (§3.12, §3.13). This works in both directions:
- an exact disagreement is a conflict even when the floats coincide (X8);
- an established exact equality is **not** a conflict, even when the stored floats differ only through float arithmetic (L2).

**Precedence** (approved order kept; new reasons inserted where stated):
1. **VALUE_CONFLICT:** any DIFFERENT pair. This includes comparable claims that disagree beside incompatible or unestablished ones (L3c, L5).
2. **CASH_VALUE_CONFLICT** (guard, same-unit cash).
3. **New** `NET_DEBT_CANDIDATES_NOT_COMPARABLE`: any NOT_COMPARABLE pair.
4. **New** `NET_DEBT_EXACT_COMPARISON_UNESTABLISHED`: any UNESTABLISHED pair (L3).
5. **NET_DEBT_NOT_REVALIDATED:** no permitted candidate.
6. **NON_NUMERIC:** on the representative.
7. **Guard insufficiencies:** UNRECONCILED (approved), then `COMBINED_TOTAL_NOT_COMPARABLE`, `EXACT_COMPARISON_UNESTABLISHED`, and under policy A `COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE`.
8. **Resolved.**

**Representative selection is deterministic and unchanged:** the permitted candidate with the lowest observation id (the engine's existing selector). Its **recorded float** is the valuation input, and every candidate stays in the evidence.
- With exactly equal candidates, the resolved float therefore depends on which candidate has the lower id. L2 resolves 0.30000000000000004; with the contents swapped between accessions (L2id), 0.3.
- Ingestion order does not matter (L2r).

## 4. Alternatives

| Alternative | Assessment |
|---|---|
| N2-ALT-0: status quo | C09 stays. Order-dependent values (J2), conflated units and decimals (J6, J7, J10), float-only representation checks (X1–X3) |
| N2-ALT-1: a separate variant-record type | Needs schema authorization, and gives nothing the chunk binding lacks |
| N2-ALT-2: input-digest NET_DEBT ids | No status change (part J); renames ids; multiplies NET_DEBT claims where derivations change. Not recommended |
| N2-ALT-3: **Revision 1's late-variant bound** (WITHDRAWN) | Used legacy float equality and earlier stored claims as evidence. Under partial ingestion (A1) it marks a value the filing always contained as late. Withdrawn for Revision 2's §3.8 |
| N2-ALT-4: the consumer requires a recorded unit on every input | Fresh N2 stores unchanged; legacy stores lose all 8 usable rows (part J). Not recommended |
| N2-ALT-5: schema for an availability envelope, a retrieval-completeness record, or a typed CIK/unit binding | Would record availability precision and allow evidence of absence. Separate schema decision; not proposed |
| N2-ALT-6: a component holding both a unit-unrecorded (legacy) claim and a unit-bearing claim cannot establish compatibility | Would refuse A2b. After one N2 re-ingestion it would refuse every legacy derivation (6,020 such pairs; the 8 usable rows lost), because stored legacy NET_DEBT ids cannot be re-derived. Not recommended; the gap is listed in §8 |
| Cash policy B (Revision 2's note only) | L4 and L4b stay SOLVED 600 although the required same-concept cash check could not be performed. The alternative to policy A (§3.13); no change to the approved guard |
| N2-ALT-7: require the representative's recorded float to equal the float nearest its exact amount | Would refuse L1c (exact 1, stored float 0.0) and L2 (exact 0.3, stored 0.30000000000000004). Not measured on real data, where no decimal needs more than float precision. A valuation-fidelity policy, separate from comparison; listed for the owner, not proposed |
| Rounding tolerance | Excluded by the constraints; not proposed |

## 5. Acceptance cases

Part K runs every case under five models. Immutability of every earlier observation and every stored evaluation is checked after every step, with 0 violations.
- current production;
- a transcription of production (control K1);
- part J's own model (control K5);
- a transcription of Revision 1;
- the Revision 2 model.

**Exact decimals** (evaluated 2026-10-15; status / net-debt condition):

| Case | Production | Revision 1 | Revision 2 |
|---|---|---|---|
| X1 Owner's case: R1 9007199254740993 vs R2 9007199254740992 + 0 | NET_DEBT written, "R1 agrees" | Same | Refused `REPRESENTATIONS_DISAGREE`; MISSING |
| X2 LongTermDebt 9007199254740993 vs 9007199254740992 + 0 (R3) | Written | Written | Refused; MISSING |
| X3 0.1 + 0.2 vs combined 0.3 | Refused (float disagreement) | Refused | Exact agreement; resolved **0.30000000000000004** (valuation arithmetic) |
| X4 X1's store written by Revision 1, then evaluated | Resolved | Resolved | C1 excludes it; INSUFFICIENT `NET_DEBT_NOT_REVALIDATED` |
| X5 Legacy float 9007199254740992 vs a later recorded 9007199254740993 | Resolved | Resolved (taken as a duplicate) | `EXACT_COMPARISON_UNESTABLISHED`; INSUFFICIENT |
| X6 Legacy and new with equal values | Resolved 600 | Resolved 600 | Resolved 600. Pairs labelled `EQUAL_AT_FLOAT_PRECISION`, not verified duplicates |
| X7 Guard: debt sum 9007199254740992 vs another filing's total 9007199254740993 | Reconciled | Reconciled | INSUFFICIENT `UNRECONCILED_COMBINED_DEBT_TOTAL` |
| X8 Candidates 9007199254740992 and 9007199254740993 | Resolved | Resolved | CONFLICTING |

**Units** (validated USD R2 in filing K: debt 800, cash 200):

| Case | Production / Revision 1 | Revision 2 |
|---|---|---|
| U1 Owner's case: EUR combined 800 + EUR cash 250 | CONFLICTING (`CASH_VALUE_CONFLICT`) | INSUFFICIENT `COMBINED_TOTAL_NOT_COMPARABLE`; cash NOT_COMPARABLE, no conflict |
| U2 EUR combined 800 (equal number) | SOLVED 600 (reconciled) | INSUFFICIENT `COMBINED_TOTAL_NOT_COMPARABLE` |
| U3 EUR combined 850 + EUR cash 200 | INSUFFICIENT (unreconciled) | INSUFFICIENT `COMBINED_TOTAL_NOT_COMPARABLE` |
| U4 USD combined 850 (control) | INSUFFICIENT (unreconciled) | Same |
| U5 USD combined 800 + USD cash 250 (control) | CONFLICTING (`CASH_VALUE_CONFLICT`) | Same |
| U6 Unit-unrecorded (legacy) combined 800 + cash 250 | CONFLICTING | Same (unrecorded-unit row: today's behaviour) |
| U7 Candidates USD 600 and EUR 600 | SOLVED 600 | INSUFFICIENT `NET_DEBT_CANDIDATES_NOT_COMPARABLE` |
| U8 Candidates USD 600 and EUR 650 | CONFLICTING | INSUFFICIENT `NET_DEBT_CANDIDATES_NOT_COMPARABLE`: not a conflict |
| U9 Candidates USD 600 and USD 650 (control) | CONFLICTING | Same |

**Availability:**

| Case | Revision 1 (late bound) | Revision 2 (attribution) |
|---|---|---|
| A1 **Partial ingestion:** run 1 got DebtCurrent 100; run 2 the full response, 100 and 150 | 150 dated October. September re-evaluation SOLVED 600 (wrong: the filing always contained 150) | 150 dated February. September re-evaluation INSUFFICIENT (backfill). Operational read at September: [100] only |
| A2 **Owner's case:** legacy R2 and NET_DEBT 600; a later retrieval with DebtCurrent 100 **EUR** and USD noncurrent and cash | EUR claim dated February **because its float matched the legacy record** | EUR claim dated February **because of its accession attribution**. The legacy/EUR pair is `EQUAL_AT_FLOAT_PRECISION`, never a verified duplicate. September before the retrieval: SOLVED 600; re-evaluated after it: INSUFFICIENT (`MIXED_UNITS`); stored evaluation unchanged |
| A2b Legacy R2; a later retrieval with only DebtCurrent 100 EUR | SOLVED 600 | SOLVED 600: unit-unrecorded legacy evidence cannot be compared with the EUR claim (§8, N2-ALT-6) |
| A3 **Uncertain availability:** 150 with its own `filed` date (2026-06-01) after acceptance (2026-02-20) | Dated October (by lateness) | Dated October (latest plausible bound, from its own evidence). September SOLVED 600; October INSUFFICIENT |
| A4 Part J's J1 (C09) under Revision 2 | September re-evaluation SOLVED 600 | September re-evaluation INSUFFICIENT (legitimate backfill); stored evaluation unchanged; operational read at September [100] |

**Part J's cases J1–J12 under Revision 2** (re-run in part K; part J's own output is unchanged): the outcomes equal Revision 1's except J1 and J8. There, accession attribution makes the later-retrieved 150 research-visible from the filing's acceptance:
- J1's re-evaluation of 2026-09-15 is INSUFFICIENT;
- J8's research evaluations from 2026-03-01 are INSUFFICIENT;
- operational reads and stored evaluations are unchanged.

**Controls** (any failure stops the run; all pass):
- **K1:** the transcription reproduces production exactly (fingerprints and skips) on 39 real-data stores and every synthetic case without a mixed policy.
- **K2:** the Revision 2 overlay reproduces the engine on every legacy row.
- **K3:** inputs are hash-verified.
- **K4:** legacy rows equal part I's.
- **K5:** the Revision 1 transcription equals part J's model.
- **K6:** on real data, no Revision 2 label differs from the engine's resolution.

The part K output reproduces byte for byte.

**Revision 3 (part L).** Every case runs three ways: under part K's Revision 2 model as pinned at `34c26c9`, under Revision 3 with cash policy A, and under Revision 3 with policy B. Immutability of every earlier observation and stored evaluation is checked after every step, with 0 violations. Evaluated 2026-10-15 unless stated.

| Case | Revision 2 (pinned) | Revision 3 |
|---|---|---|
| L1 **Owner's case:** noncurrent 1E28 + current 1 vs combined 1E28, cash 0 | NET_DEBT written; resolved (at ambient precision 5 or 28); refused at 200 | Refused `REPRESENTATIONS_DISAGREE` at every precision; MISSING |
| L1b 1E30 + 1E-30 vs 1E30 | Resolved (precision 5 or 28); refused at 200 | Refused at every precision |
| L1c Cancellation: filing 1 net (1E30 + 1) − 1E30 = 1 (float 0.0); filing 2 net 1 (float 1.0) | CONFLICTING | Exact equality: resolved; the representative's float is **0.0** (§3.12, N2-ALT-7) |
| L1d …789.5 + 0.5 vs combined …790 | Resolved at 28; falsely unreconciled at 5 | Resolved at every precision |
| L2 **Owner's case:** 0.1 + 0.2 (filing 1) and 0.3 (filing 2) | CONFLICTING | Resolved; representative filing 1 (lower id), value 0.30000000000000004 |
| L2r Reversed ingestion order | CONFLICTING | Same as L2 |
| L2id Contents swapped between accessions | CONFLICTING | Resolved; representative 0.3 (now the lower id) |
| L2b Filing 2 public 2026-05-01: RESEARCH 2026-04-15 / 2026-10-15 | Resolved 0.30000000000000004 / CONFLICTING | Resolved 0.30000000000000004 / resolved 0.30000000000000004 |
| L2c OPERATIONAL reads before and after filing 2 was recorded | [0.30000000000000004] / both | Same |
| L3 **Owner's case:** NET_DEBT FACT 9007199254740992.0 beside an exact derivation of 9007199254740993 | Resolved | INSUFFICIENT `NET_DEBT_EXACT_COMPARISON_UNESTABLISHED` |
| L3c L3 plus a comparable USD derivation of 9007199254741000 | CONFLICTING | CONFLICTING (the genuine conflict takes precedence) |
| L3o FACT 600.0 beside an exact derivation of 600 (control) | Resolved 600 | Resolved 600 |
| L3b FACT public from 2026-06-01: RESEARCH 2026-04-15 / 2026-10-15 | Resolved / resolved | Resolved / INSUFFICIENT (unestablished) |
| L4 **Owner's case:** USD derivation 600; other filing combined 800 USD, cash 250 EUR | SOLVED 600 | Policy A: INSUFFICIENT `COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE`. Policy B: SOLVED 600 |
| L4b As L4, cash 200 EUR | SOLVED 600 | A: INSUFFICIENT; B: SOLVED 600 |
| L4c Combined 850 USD, cash 250 EUR | INSUFFICIENT (unreconciled) | Same (UNRECONCILED precedes) |
| L4d L4's other filing public 2026-05-01: RESEARCH 2026-04-15 / 2026-10-15 | SOLVED / SOLVED | A: SOLVED / INSUFFICIENT; B: SOLVED / SOLVED |
| L5 Candidates USD 600, USD 650, EUR 600 | CONFLICTING | CONFLICTING (comparable conflict beside an incompatible candidate) |
| L5b USD 600; one filing combined 800 + USD cash 250; another combined 800 + EUR cash 250 | CONFLICTING | CONFLICTING (`CASH_VALUE_CONFLICT` beside incompatible cash) |

**Rechecks:** all 34 earlier synthetic cases (part K's 22, mixed-policy legacy cases included, and part J's 12) give the **same** net-debt outcomes under Revision 3 as under Revision 2, with 0 immutability violations.

**Controls** (any failure stops the run; all pass):
- **L1:** part K's source is the pinned `34c26c9`.
- **L2:** the Revision 3 producer's real-data stores equal part K's.
- **L3:** with no chunk-bound instant, the Revision 3 resolver reproduces production row for row.
- **L4:** Revision 3 outcomes are identical under ambient precisions 5, 28 and 200.
- **L5:** inputs and part K's recorded controls are hash-checked and rechecked.

Part L's output reproduces byte for byte.

## 6. Measured effects (#24 DEVELOPMENT data, 13 issuers × 19 dates; UNIMPLEMENTED reference model)

**Revision 3 (part L), on the 741 rows of each store type:**
- **Fresh stores:** Revision 3 equals part K's Revision 2 on every row (status, blocker, net-debt condition, value, evidence), under both cash policies; policy A and policy B do not differ. Against production, only the known id renames differ (28 rows per layout cite renamed component ids, in evidence and notes).
- **Legacy stores as is:** identical to production (delegation).
- **Legacy stores after one Revision 3 run:** statuses and conditions are unchanged; on 28 rows per layout, the evidence cites the legacy/new twin combined totals, as in part K.
- **Why nothing changes:** none of the four gaps' conditions occurs in this sample.

The Revision 2 results below remain as measured.

**Fresh stores** (CONFLICTING / INSUFFICIENT / SOLVED):

| Model | One run | Combined first | Components first |
|---|---|---|---|
| Production | 19/220/8 | 19/220/8 | 19/220/8 |
| Revision 2 | 19/220/8 | 19/220/8 | 19/220/8 |

- **Unchanged:** the usable set (MCD's 8 rows), every net-debt condition, and every id-free evidence descriptor. 28 rows per layout cite renamed component ids.
- **Guard:** only same-unit, exact comparisons (DIFFERENT or EQUAL), never NOT_COMPARABLE or UNESTABLISHED.
- **Availability:** all 6,020 variants are filing-attributed and 0 are uncertain.
- **Layout dependence is unchanged** (MRK 19, UNH 4 when components come first: stale stored derivations). **N2 does not remove it.**

**Legacy stores** (rebuilt from part H's verified master export):

| Store and model | One run | Combined first | Components first |
|---|---|---|---|
| As is: engine / Revision 2 consumer | 22/217/8, identical rows | 33/206/8, identical | 22/217/8, identical |
| Plus one run: production / Revision 2 | 22/217/8 / 22/217/8 | 33/206/8 / 33/206/8 | 22/217/8 / 22/217/8 |

- **After one Revision 2 run:**
  - each of the 6,020 legacy components gains a variant;
  - all 6,020 pairs are labelled `EQUAL_AT_FLOAT_PRECISION` (unit unrecorded on one side), **none a verified duplicate**;
  - statuses, usable rows and net-debt conditions are unchanged;
  - on 28 rows per layout (UNH 14, WMT 14) the guard cites the same combined total under both identity schemes.
- **Layout dependence is unchanged:** combined first differs from one run on 11 statuses and 48 conditions (MRK 19, UNH 15, WMT 14).

## 7. Persisted data, authorization and what N2 does not do

**Data:** existing types only (`MetricObservation`, `SourceChunk`), and no new record type or field.

**What needs explicit authorization:**
- **N2 itself** (§9).
- **The new trusted instant canonical-chunk format and its parser and verification contract** (§3.4).
- **Exact-decimal comparison** in P0, C1 and N1b (§3.12).
- **The unit matrix's changes to the approved guard and conflict detection,** and the new reasons `COMBINED_TOTAL_NOT_COMPARABLE`, `NET_DEBT_CANDIDATES_NOT_COMPARABLE`, `NET_DEBT_EXACT_COMPARISON_UNESTABLISHED` and `EXACT_COMPARISON_UNESTABLISHED`/`EXACT_AGREEMENT_UNESTABLISHED` (§3.13).
- **Candidate resolution under the matrix** (§3.14).
- **Cash policy A** (`COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE`): a further change to the approved cash check, decided separately from the rest of the matrix.
- **Reverse-DCF read access to chunks.**
- **Separately, only if wanted:** schema for an availability envelope, a retrieval-completeness record or a typed CIK/unit binding (N2-ALT-5), and any surfacing rule that collapses legacy/new pairs in evidence.

**Not part of N2:**
- currency conversion, unit normalization and which units are acceptable;
- debt definitions, rounding tolerance or materiality;
- legacy migration or re-fetch;
- restatement continuity or supersession;
- typed accession binding;
- any influence-state or gate change.

## 8. Limitations

- **No real-data benefit can be shown** on this sample (§1). Repeated retrievals over time would be needed to measure incidence.
- **Legacy unit-unrecorded evidence cannot be checked** against unit-bearing claims (A2b). A legacy derivation beside a claim in another recorded unit stays usable unless the recorded units themselves conflict. N2-ALT-6 would close this at the cost of every re-ingested legacy derivation. **A2b and N2-ALT-6 remain explicit pending legacy-policy choices:** this proposal does not require units for legacy records.
- **Valuation arithmetic is float.** The representative's stored float can depart from the exact amount the comparisons established: tiny in L2, total in L1c, where 0.0 stands for an exact 1. The comparisons are exact; the valuation input is not. N2-ALT-7 is the separate fidelity decision.
- **Representative choice:** among exactly equal candidates, the resolved float depends on observation-id order (L2 vs L2id). It is deterministic, but not value-neutral at float precision.
- **Legacy floats carry no exact decimal.** Exactness is established only where both sides record decimals; precision loss is detected (X5), and equality is never verified.
- **A late-retrieved, filing-attributed variant changes research re-evaluations of earlier dates** (backfill). Operational replay, not research, reproduces what the system knew. Exact reproduction of an earlier evaluation needs an operational-replay evaluation, which the reverse DCF does not provide (approved scope).
- **Availability:** its precision and earliest bound are not recorded, and evidence of absence is impossible without a retrieval-completeness record.
- **Order dependence that N2 does not remove:** stored stale derivations keep refusal reasons history-dependent, and the first recorded chunk of a variant stays.
- **No guarantee for values never received.** C09 is closed only for values some run received.
- **The CIK segment of an id is not verifiable.**
- **One 13-issuer DEVELOPMENT sample.**

## 9. Smallest owner decisions

1. **N2-A:** variant identity and chunk binding (§3.1–§3.6), **including** the instant canonical-chunk format, parser and V-N2 as a trusted contract (§3.4).
2. **N2-B:** the value rule (§3.2).
3. **N2-C:** exact comparison, in exact rational arithmetic independent of any context, wherever reported values are compared; valuation arithmetic unchanged; no tolerance (§3.12).
4. **N2-E and N2-G:** the unit matrix, and candidate resolution with its precedence and representative selection, with their explicit changes to the approved guard and conflict detection (§3.13, §3.14).
4a. **N2-H:** cash policy A (insufficiency) or B (note only) for same-concept cash in an incompatible unit. Policy A is a further policy change (§3.13).
5. **N2-D:** availability from accession attribution, uncertain only on the variant's own contradicting evidence (§3.8). Revision 1's late bound (N2-ALT-3) is withdrawn.
6. **N2-F:** legacy stores unchanged and labelled; NET_DEBT ids unchanged (§3.10, §3.11). **Pending legacy-policy choices:** A2b against N2-ALT-6, and N2-ALT-4.
7. **Separately, only if wanted:**
   - schema decisions (N2-ALT-5);
   - a surfacing rule for legacy/new pairs;
   - a valuation-fidelity rule (N2-ALT-7).

## 10. Recommendation

Approve decisions 1–6 as stated, with cash policy A for decision 4a, if C09 is to be closed for values the system receives. Policy A is recommended because the approved cash check cannot be performed when units differ; policy B is the no-change alternative.
- every distinct reported component value is preserved;
- comparisons of reported values become exact where decimals are recorded;
- known-incompatible units are never agreement or conflict;
- candidates are resolved on exact amounts, in both directions;
- availability rests only on each variant's own evidence.

On this sample, identities and provenance change and outcomes do not.

**What it does not do:** improve coverage, remove the history dependence of stored derivations, or establish any value's correctness. Nothing is implemented.

## Appendix: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 and the revision history |
| Evidence | §1, §5, §6 (parts J and K) |
| Proposed change | §3 |
| Alternative explanations | §1: C09 against real incidence; §8 |
| Historical cases affected | §6 (no status change); §3.10, §3.11 |
| Expected benefit | §5 synthetic cases; no measured real-data benefit |
| Potential failure mode | §8; N2-ALT-3, N2-ALT-4 and N2-ALT-6 |
| Simple baseline comparison | §5, §6, against current production (K1) |
| Validation results | Controls K1–K6, reproducibility |
| Hidden-test result | Not run: no VALIDATION or reserve evidence was read |
| Decision | Pending (§9) |
