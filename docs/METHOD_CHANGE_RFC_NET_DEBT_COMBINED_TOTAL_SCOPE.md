# METHOD CHANGE RFC — Net Debt: Combined-Total Representation (R1), Consumer Validation and Guard

**Status:** PROPOSED, **Revision 3** (2026-10-12 UTC). A design and evidence proposal only. **N1′, P0, N2, C1 and N1b are unapproved, and P0's implementation remains pending.** It changes no production code, test, schema, `ENGINE_SPEC.md`, historical record or legacy store. Outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.

**Revision history** (each revision is preserved in git; every evidence output is appended, never rewritten):
- **Revision 1** (`4bd526d`): N1 (absence-based) and N1b as a conflict-only claim. Evidence: `baseline_inventory.json`, `filing_evidence.json`.
- **Revision 2** (`9d006a0`): N1 withdrawn in favour of N1′; P0, N2, C1 added; N1b redefined as a guard. Evidence: `contract_simulation.py` → `contract_simulation.json`.
- **Revision 3** (this text). It corrects two defects the owner reproduced in Revision 2's reference model. Evidence: `contract_simulation_r3.py` → `contract_simulation_r3.json`.
  1. **Precedence.** Revision 2's `assess()` applied the guard before checking surviving NET_DEBT values. Two valid R2 derivations of 600 and 700 (cash 200 each), plus a third filing's combined total of 850 without cash, returned INSUFFICIENT and so **erased a real value conflict**. Revision 3 never lets the guard replace a conflict (§3.4).
  2. **Binding and roles.** Revision 2 accepted a NET_DEBT derived from DERIVED components with `source_id=None`, treating `{None}` as one filing, and resolved 600. The repository's structural provenance checks accept those observations, so they do not establish C1's filing-bound contract. Revision 3 defines the supported derivation scope, and the eligibility of each input and of the surrounding evidence (§3.0, §3.3).
  3. **Other producers.** Revision 2 also restricted other producers implicitly: it guarded a FACT NET_DEBT, and rejected a DERIVED NET_DEBT built from non-component inputs. Revision 3 states their treatment explicitly and leaves them unchanged (§3.0).

## Decision table (Revision 3)

| # | Proposal | Type |
|---|---|---|
| N1′ | R1 is never a sole basis. It may be used only when the same filing has another complete component representation that agrees exactly: a **same-filing consistency check, not independent corroboration** | Normalization rule (changes approved S0b-5 R1) |
| P0 | The producer derives from its evidence set (current responses plus stored eligible components of the same filing and date). A stored NET_DEBT with the same id is never assumed to be a replay | Proposed repair of a defect against S0b-5's documented contract; implementation pending |
| N2 | Persist each distinct value of a debt or cash instant (variant-distinct ids) | Producer change and persisted data in existing types |
| C1 | Consumer validation of in-scope NET_DEBT candidates under the evaluation's point-in-time mode, with an explicit input contract | Methodology (reverse-DCF consumption rule); one internal reason code |
| N1b | Unreconciled combined-total guard: adds INSUFFICIENT_EVIDENCE when no conflict exists; **never replaces a conflict** | Methodology (eligibility guard) |

## 1. Problem and evidence

Unchanged from Revision 2; see `docs/S0_DATA_BLOCKER_INVESTIGATION.md` §3 (ND1) and §6. In summary:
- **HON:** the combined total omits a face debt line that production counts as debt (quoted). HON's 7 SOLVED rows rest on it.
- **UNH:** the combined total excludes "other financing obligations" whose treatment is unresolved (note quoted).
- **MRK:** a rounding hypothesis.
- **Order dependence:** the S0b-5 producer is order-dependent under split ingestion. Statuses on #24's data: one run 22/198/27, combined first 33/175/39, components first 22/175/50.

## 2. Provenance facts that constrain the contract

- **FACT and DERIVED shapes.** The repository requires a FACT's `source_id` to resolve to an existing `SourceDocument`, and requires a DERIVED observation's `source_id` to be `None`. Neither check establishes:
  - that the document is an SEC filing;
  - that it is visible at the evaluation time;
  - that an input belongs to the derived observation's company or date;
  - that a derivation's inputs have valid roles.
- **Instants.** They carry no unit and no typed accession. Their only filing link is `source_id`.
- **Retrieval status.** The producer cannot tell a 404, a failed retrieval or an unrequested concept apart.

## 3. Proposed contract (exact)

### 3.0 Supported derivation scope, and everything else

- **In scope (the SEC component path):** a DERIVED NET_DEBT with any input whose `metric_id` is one of S0b-5's component ids. That is:
  - `LONG_TERM_DEBT_NONCURRENT`, `LONG_TERM_DEBT`, `DEBT_CURRENT`, `SHORT_TERM_BORROWINGS`, `LONG_TERM_DEBT_CURRENT` and `DEBT_TOTAL_LONGTERM_AND_SHORTTERM`;
  - `CASH_AND_EQUIVALENTS` and `CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS`.

  It must satisfy the whole contract below. A candidate that uses component ids but fails the contract is **excluded**. It is never treated as out of scope.
- **Out of scope:** a FACT NET_DEBT (for example, filer-disclosed) or a DERIVED NET_DEBT with no component-id input.
  - **Treatment: unchanged from today.** It is not validated, not guarded and not refused.
  - It still takes part in the engine's existing value-conflict rule with every surviving candidate (B10–B12).
  - Extending validation or the guard to such producers would be a separate decision.
- **Explicit `net_debt_override`:** unchanged. It bypasses resolution, so C1 and N1b do not apply.

### 3.1 N1′: R1 used only with a same-filing consistency check (producer)

- **When R1 counts.** R1 counts as complete for filing document D and date E only if another representation is complete from **eligible** evidence (§3.3) of D at E, and agrees exactly. The derivation's basis is then that other representation.
- **What the agreement is.** The same filer's two figures being consistent. It is not independent corroboration.
- **R1 alone** yields no NET_DEBT.
- **Absence is never evidence:** a missing response, failed retrieval, malformed fact or unstored component can only prevent a derivation.
- **Coverage cost:** TRV-like standalone face-line totals get no NET_DEBT.

### 3.2 P0: the producer's evidence set (proposed repair; implementation pending)

- **Evidence set.** For (D, E): the current responses, plus stored **eligible** component observations of D at E recorded no later than this run's `recorded_at`.
- **Same id.** If a NET_DEBT with the same id exists and the evidence set would not reproduce it, nothing is written and a typed skip is recorded.
- **Consumption** is governed by C1.

### 3.3 C1: consumer validation (reverse DCF)

**Mode.** The evaluation's point-in-time mode M at T. The reverse DCF uses RESEARCH_AS_OF; a replay uses OPERATIONAL_REPLAY_AS_OF. Every observation **and every document** is read under M.

**Eligible component evidence** for company X and date E is an observation that:
- has category **FACT**;
- has `company_id` X and `effective_at` E;
- has a finite numeric `reported_value`;
- has a non-null `source_id` that resolves to a `SourceDocument` with `source_type` `SEC_XBRL_FILING`, and that document is **visible under M at T**.

Equal missing references never bind observations together. Nothing else is eligible: DERIVED observations, unbound facts, other document types, other companies or dates, and non-finite values. **Ineligible observations never supply agreement and never become filing-bound.** When ineligible evidence is present in the same filing's set, it is noted.

**An in-scope candidate c at E is consumable only if all of these hold:**
1. Every input exists and is eligible component evidence for c's company and E.
2. All inputs share one filing document D.
3. Every input is visible under M at T.
4. The debt inputs are **exactly** R1's, R2's or R3's member set, and there is **exactly one** cash input and no other input.
5. If the basis is R1, N1′'s consistency check holds in S. S is the eligible component evidence of D at E.
6. In S:
   - each component has a single value (N2 is needed to see cross-run duplicates);
   - all complete representations agree;
   - the cross-check holds;
   - c's cash input is the priority cash concept present;
   - c's value is finite and equals its debt sum minus that cash.

**Exclusion and outcome:**
- Each exclusion applies to that evaluation only and is reported with its typed reason.
- **Stored observations and historical evaluations are never changed.**
- If no candidate survives, the result is INSUFFICIENT_EVIDENCE (`NET_DEBT_NOT_REVALIDATED`).

**Binding: a separate pending choice.** C1 binds a component to its filing through the verified `SourceDocument` reference. Whether that suffices, or a typed accession field is required (a schema change), remains the owner's decision. The corrections above do not depend on it.

### 3.4 N1b: guard and precedence

**Inputs:**
- the surviving candidates (in-scope ones that passed C1, plus out-of-scope ones);
- the **eligible** FACT combined totals at E, from any filing visible under M at T. All are compared; there is no revision resolution. Ineligible combined totals are noted and not used.

**Every condition is evaluated:**
1. **`NET_DEBT_VALUE_CONFLICT`:** the surviving candidates have more than one value. This is the engine's existing rule.
2. **`CASH_VALUE_CONFLICT`:** a filing reporting an eligible combined total at E also reports eligible cash under the **same** concept as an in-scope candidate's cash input, with a different value. A different cash concept is noted and not compared.
3. **`UNRECONCILED_COMBINED_DEBT_TOTAL`:** an eligible combined total differs from an in-scope candidate's debt sum. Debt totals only: missing cash does not matter.

**Precedence:**

| Conditions present | Outcome |
|---|---|
| 1 or 2, with or without 3 | **CONFLICTING_EVIDENCE.** Every present reason is reported; the guard is recorded as additional uncertainty and **never erases a conflict** |
| 3 only | INSUFFICIENT_EVIDENCE (`UNRECONCILED_COMBINED_DEBT_TOTAL`) |
| None, with one surviving value | Resolved |
| No surviving candidate | INSUFFICIENT_EVIDENCE (C1) |

The guard applies only to in-scope candidates, because they are the only ones with a debt sum. Out-of-scope candidates are unchanged (§3.0).

**What it is and is not.**
- The guard is an eligibility guard. It never claims that a combined total and a candidate's debt are the same quantity.
- Equality establishes only that two reported debt totals are numerically equal at one date. It does not establish:
  - the same scope;
  - the same unit, since instants carry none;
  - the same cash basis;
  - independence, since a later filing may repeat an earlier figure.
- No currency conversion, lease policy, rounding tolerance or preferred claim is introduced.

## 4. Alternatives (measured; §6)

| Alternative | One run / combined first / components first | Assessment |
|---|---|---|
| A0: status quo | 22/198/27 / 33/175/39 / 22/175/50 | Order-dependent |
| N1′ in the producer only | 19/206/22 / 19/206/22 / 19/183/45 | Stale derivations survive split ingestion |
| N1′ + C1 | 19/206/22 in all three | UNH's 2021 cross-filing difference stops blocking |
| N1′ + C1 + N1b (FULL) | 19/220/8 in all three | Conservative; UNH unusable on every row, and WMT's net debt unusable |

## 5. Acceptance cases (proposed; all run in `contract_simulation_r3.json` and pass)

**Precedence (A) and binding/role (B) cases.** The control is the engine's own net-debt resolution today, using the call `evaluate()` makes.

| Case | Engine today | Revision 2 FULL | Revision 3 FULL |
|---|---|---|---|
| A1 Owner case: R2 600 (K), R2 700 (Q), cash 200 each; Q2 combined 850, no cash | VALUE_CONFLICT | **INSUFFICIENT (defect)** | **CONFLICT** [value, guard] |
| A2 A1 + Q2 cash 250 | VALUE_CONFLICT | CONFLICT | CONFLICT [value, cash, guard] |
| A3 K 600; Q2 combined 850 + cash 250 | 600 | CONFLICT | CONFLICT [cash, guard] |
| A4 K 600 (debt 800), Q 700 (debt 900); Q2 combined 800 | VALUE_CONFLICT | **INSUFFICIENT (defect)** | **CONFLICT** [value, guard] |
| A5 K 600; Q2 combined 850 | 600 | INSUFFICIENT | INSUFFICIENT [guard] |
| A6 K 600, Q 700, no combined total | VALUE_CONFLICT | CONFLICT | CONFLICT [value] |
| A7 K 600; Q2 combined 800 + cash 250 | 600 | CONFLICT | CONFLICT [cash] |
| B1 Owner case: DERIVED components, `source_id` None → NET_DEBT 600 | 600 | **RESOLVED 600 (defect)** | excluded: `INPUT_NOT_FACT` |
| B2 FACT components on a non-SEC document | 600 | **RESOLVED 600** | excluded: not bound to a visible SEC filing |
| B3 Inputs from two filings | 600 | excluded | excluded: more than one filing |
| B4 Input of another company | 600 | excluded | excluded: company mismatch |
| B5 Input at another date | 600 | excluded | excluded: date mismatch |
| B6 Non-finite input under a finite NET_DEBT | 600 | excluded | excluded: not finite |
| B7 Two cash inputs | 600 | excluded | excluded: roles |
| B8 Extra debt input beyond R2 | 640 | excluded | excluded: roles |
| B9 DERIVED R2 parts beside an R1 basis | 600 | excluded | excluded: no consistent component representation (DERIVED parts are ineligible) |
| B10 Out of scope: FACT NET_DEBT 650, with a different combined total visible | 650 | INSUFFICIENT (implicit restriction) | 650, passed through |
| B11 Out of scope: DERIVED from non-component inputs | 500 | excluded (implicit restriction) | 500, passed through |
| B12 Out-of-scope FACT 650 and in-scope R2 600 | VALUE_CONFLICT | CONFLICT | CONFLICT [value] |

**Revision 2's cases C01–C17** keep their Revision 2 outcomes under Revision 3, and every RESEARCH_AS_OF state agrees with the engine control.

**C09 is retained as an explicit limitation.** A later inconsistent value (750) is not persisted by today's producer, so no consumer rule can see it. It stays a limitation until N2 is authorized and implemented.

Existing tests that pin standalone R1, such as `test_r1_a_combined_total_is_used_alone`, would need review under N1′ as part of any implementation authorization. None is changed here.

## 6. Measured effects (#24 DEVELOPMENT data; UNIMPLEMENTED Revision 3 model)

The three ingestion layouts were rerun under Revision 3, without assuming Revision 2's results.

**Controls:** CURRENT reproduces the real engine on all 247 rows in each layout.

| Policy | One run | Combined first | Components first |
|---|---|---|---|
| Real engine | 22/198/27 | 33/175/39 | 22/175/50 |
| N1′ only | 19/206/22 | 19/206/22 | 19/183/45 |
| N1′ + C1 | 19/206/22 | 19/206/22 | 19/206/22 |
| N1′ + C1 + N1b | 19/220/8 | 19/220/8 | 19/220/8 |

**Difference from Revision 2:** **no row differs, in any layout or policy.** The real-data stores contain neither of the defect shapes: no two surviving candidates disagree while a guard triggers, and no component lacks a filing binding.

**Attribution (one run):**
- **N1′:**
  - HON: 7 rows SOLVED → INSUFFICIENT;
  - UNH: 1 row SOLVED → INSUFFICIENT;
  - UNH: 3 rows CONFLICTING → SOLVED.
- **N1b:**
  - UNH: those 3 rows and 11 others → INSUFFICIENT;
  - WMT: net debt INSUFFICIENT on 14 rows; status unchanged because of revenue.

**Scope of the layout-independence claim.** Independence holds **for the tested evidence actually persisted** in these stores. All three layouts persist the same component observations; only the run order differs. It does not cover values a producer never persists (C09), retrievals that differ between runs, or evidence outside this sample.

## 7. Persisted data and records

- N1′, P0 and C1 add no record type.
- C1 adds an internal reason code.
- N2 adds observations of an existing type.
- A typed accession field, a completeness record or a store-level rule-version marker would each need schema authorization; none is proposed.
- Stored observations and historical evaluations are never modified.

## 8. Remaining uncertainties

- **Binding.** Binding through `source_id` assumes the producer's one-document-per-accession invariant (the pending binding choice).
- **C09** stays a limitation without N2.
- **Units** cannot be verified for instants.
- **Coverage cost.** N1b treats explained and unexplained differences alike, so UNH becomes unusable in this sample.
- **Out-of-scope producers** are unvalidated by design, as today.
- **Sample size.** One 13-issuer DEVELOPMENT sample.

## 9. Owner decisions remaining

1. **N1′:** R1 used only with a same-filing consistency check, accepting the coverage cost for standalone face-line totals.
2. **C1:** the input contract in §3.3, plus the separate binding choice: the verified `SourceDocument` reference, or a typed accession field (schema).
3. **N1b:** the guard with Revision 3's precedence (19/220/8), or no guard (19/206/22).
4. **P0 and N2:** confirm P0 as a repair of S0b-5's documented contract (its implementation pending), and decide whether N2 is authorized.
5. **Out-of-scope producers and overrides:** confirm they stay unchanged, as stated in §3.0.

Nothing is implemented. The debt definition, presentation and precision sources, financial-institution scope and revenue definitions remain separate decisions (investigation report §8).
