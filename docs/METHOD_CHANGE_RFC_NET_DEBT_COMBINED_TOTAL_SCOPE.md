# METHOD CHANGE RFC — Net Debt: Combined-Total Representation (R1), Consumer Validation and Guard

**Status:** PROPOSED, **Revision 2** (2026-10-12 UTC). A design and evidence proposal only; **nothing in it is approved.** It changes no production code, test, schema, `ENGINE_SPEC.md`, historical record or legacy store. Outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.

**Revision history.**
- **Revision 1** (`4bd526d`, PR #31) is preserved in git history. Its evidence outputs (`baseline_inventory.json`, `filing_evidence.json`) are unchanged.
- **Revision 2** responds to the owner's review of Revision 1 (2026-10-12):
  1. **N1 is withdrawn.** It made eligibility depend on "no other captured debt component", that is, on captured absence. The decision table and §3 also stated it inconsistently: "captured" in one place, "reports none" in the other. It is replaced by **N1′**, which never depends on absence (§3.1).
  2. **A producer-only rule does not stop older records being used.** The owner reproduced this on current production: combined 900 and cash 200 give NET_DEBT 700; later components revealing 800 are refused, but 700 stays visible. Revision 2 adds a **consumer validation policy, C1** (§3.3), and measures fresh-store reconstruction separately from consumer validation (§6).
  3. **N1b is redefined.** It is now a conservative eligibility guard that never treats differently scoped figures as conflicting claims (§3.4).
  4. **Evidence conclusions are tightened** in `docs/S0_DATA_BLOCKER_INVESTIGATION.md` (Revision 2).
  5. Revision 1's expected 22/206/19 was an expectation only. **Measured results are in §6**, from the appended diagnostic `diagnostics/s0_net_debt_blockers/contract_simulation.py` → `contract_simulation.json`.

## Decision table (Revision 2)

| # | Proposal | Type | Needed for |
|---|---|---|---|
| N1′ | R1 is never a sole basis. It counts as complete only when another representation for the same filing document and date is complete and agrees exactly | Normalization rule (changes approved S0b-5 R1) | Removing the HON/UNH R1-only results |
| P0 | The producer derives from its evidence set: the current responses **plus** already-stored components bound to the same filing document and date. A stored NET_DEBT with the same id that would not be re-derived is never treated as a replay | Repair of a defect against S0b-5's documented contract (§2.2); owner to confirm that reading | Producer consistency; not needed for the measured consumer outcomes |
| N2 | Persist each distinct value of a debt or cash instant (variant-distinct ids, as D2 does for covered facts), so a cross-run inconsistent duplicate is visible | Producer change and persisted data in existing types | Detecting case C09 |
| C1 | Consumer validation: at evaluation time, each NET_DEBT candidate is re-validated against the components visible under the evaluation's point-in-time mode. Candidates that fail are excluded from that evaluation only | Methodology (reverse-DCF consumption rule); one new internal reason code | Existing stores, partial ingestion, later evidence |
| N1b | Unreconciled combined-total guard: a visible combined total that differs from the candidate's debt sum makes net debt INSUFFICIENT_EVIDENCE (never CONFLICTING). A same-concept cash difference in that filing is a conflict | Methodology (eligibility guard) | Keeping unreconciled totals visible |

## 1. Problem

The approved S0b-5 producer treats `DebtLongtermAndShorttermCombinedAmount` (R1) as a complete standalone representation of total debt. The printed taxonomy definition reads: "the aggregate of total long-term debt, including current maturities and short-term debt". The investigation found that filers use the element for figures other than their balance-sheet debt lines:
- **HON:** quoted (a label).
- **UNH:** quoted (a note sentence).
- **MRK:** figures quoted; rounding is a hypothesis.
- **WMT:** captured facts only; its balance sheet was not retrieved.

## 2. What current production does (reproduced; `contract_simulation.json`)

### 2.1 Facts about provenance that constrain any rule

- **Accession binding.** A debt or cash instant `MetricObservation` is bound to its filing only by `source_id`, a reference to that filing's `SourceDocument`.
  - The document has no typed accession field.
  - Instants carry no unit, no source chunk and no period-identity record.
- **Retrieval status.** The producer receives `concept_responses` and cannot tell a 404, a failed retrieval, a malformed response or a concept that was never requested apart. All of them yield no facts.
- **Derivation scope.** The derivation reads components only from the current responses. A component stored by an earlier run is reused only when the same fact is in the current response.
- **Same id.** A NET_DEBT id (filing, date) that already exists is skipped as an "idempotent replay" without checking inputs or value.
- **Inconsistent duplicates.** An inconsistent duplicate is detected only within one run. Its second value is not stored, and the mark is not persisted.

### 2.2 Order dependence: a defect against S0b-5's documented contract

The S0b-5 docstring says the derivation "depends on what is recorded, never on which run happened to see each component first". The synthetic cases contradict it. For one filing and date, with combined 900, noncurrent 700, `DebtCurrent` 100 and cash 200:

| Ingestion | Visible NET_DEBT today | Case |
|---|---|---|
| One run, all components | none (recorded conflict) | C04 |
| Run 1 combined + cash; run 2 the full set | **700** (owner's case) | C05 |
| Run 1 combined + cash; run 2 components + cash only | **700**; the R2 derivation is skipped silently under the existing id | C06 |
| Run 1 components + cash; run 2 combined + cash only | **600**; the R1 derivation is skipped silently | C07 |
| Run 2 repeats noncurrent as 750 | **600** stays visible; 750 is never stored | C09 |

**On #24's real data, the same dependence changes statuses:**

| Layout | CONFLICTING / INSUFFICIENT / SOLVED |
|---|---|
| One run | 22 / 198 / 27 |
| Combined total ingested first | 33 / 175 / 39 |
| Components ingested first | 22 / 175 / 50 (MRK's 19 rows SOLVED) |

These are implementation defects relative to the documented contract, recorded here and not fixed. **Any rule applied only in the producer inherits them.**

## 3. Proposed contract (exact)

**Definitions** (all typed fields; no id or formula text is parsed):
- **Filing document of an observation:** its `source_id` reference.
- **Debt components:** `LONG_TERM_DEBT_NONCURRENT`, `LONG_TERM_DEBT`, `DEBT_CURRENT`, `SHORT_TERM_BORROWINGS`, `LONG_TERM_DEBT_CURRENT` and `DEBT_TOTAL_LONGTERM_AND_SHORTTERM`.
- **Cash:** `CASH_AND_EQUIVALENTS`, `CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS`, in production's priority order.
- **Representations:** R1, R2 and R3, as in S0b-5.
- **A derivation's basis:** the set of `metric_id`s of its debt inputs, through `derivation.input_observation_ids`.
- **Debt sum:** the sum of its debt inputs.

### 3.1 N1′: R1 corroboration-only (producer)

For filing document D and date E:
- **When R1 counts.** R1 counts as complete only if another representation is complete for (D, E) and agrees exactly. Even then the derivation's basis is that other representation. R1 is never the sole basis.
- **R1 alone.** If R1 is the only complete representation, no NET_DEBT is derived, with the skip reason "combined total uncorroborated".
- **Absence is never evidence.** A missing response, failed retrieval, malformed fact, missing filing timestamp or unstored component can only prevent a derivation, never enable one. No eligibility condition anywhere depends on a component being absent.
- **Unchanged:** components and the combined total stay stored as FACTs; the agreement requirement among complete representations, the cross-check, cash priority, availability and RESEARCH_AS_OF semantics; no tolerance.
- **Coverage cost.** A filer whose only representation is a correct face-line combined total (TRV's "Debt" line) gets no NET_DEBT. That is a refusal, never a wrong value.

**Withdrawn alternative.** Allowing a standalone R1 when a filing "reports no other component" needs filing-level completeness evidence: an enumeration of the accession's instance document and a persisted record of what was checked. That means a **new source and a new persisted record type (schema authorization)**. It is not proposed.

### 3.2 P0: the producer's evidence set (repair; owner to confirm it is a repair)

- **Evidence set.** For (D, E), the derivation evaluates the union of:
  - the components in the current responses;
  - every stored component observation whose `source_id` is D, whose `effective_at` is E, and whose `recorded_at` is no later than this run's `recorded_at`.
- **Same id.** If a NET_DEBT for (D, E) already exists and the evidence set would not reproduce it (different basis or value, or now refused), nothing is written. A typed skip records the difference, and consumption is governed by C1.

P0 makes producer records consistent. It does **not** make consumption safe, because earlier observations stay visible (§6). C1 does.

### 3.3 C1: consumer validation (reverse DCF; methodology)

**Applies at:** the snapshot anchor E of each evaluation, under the evaluation's point-in-time mode M. The reverse DCF uses RESEARCH_AS_OF(T); a replay uses OPERATIONAL_REPLAY_AS_OF(T). Every read below uses M.

A DERIVED NET_DEBT candidate c at E is consumable only if **all** of the following hold:
1. Every input of c is visible under M at T.
2. All its inputs share one filing document D.
3. Its basis is R2 or R3. Or its basis is R1 and N1′'s corroboration holds in S, where S is the set of component observations with `source_id` D and date E visible under M at T.
4. In S:
   - every component has a single value (needs N2 to detect a cross-run duplicate);
   - every complete representation agrees exactly;
   - the cross-check `LONG_TERM_DEBT == LONG_TERM_DEBT_NONCURRENT + LONG_TERM_DEBT_CURRENT` holds where all three are present;
   - c's cash input is the highest-priority cash concept present in S;
   - c's value equals its debt sum minus that cash.

**Other candidates.** A FACT NET_DEBT candidate has no derivation to re-validate. It is subject only to N1b.

**Exclusion is per evaluation.**
- Excluded candidates and their reasons are recorded in the gap's evidence and notes.
- **Nothing stored is changed**: no observation is superseded, rewritten or deleted.
- Historical `ExpectationsGap` records are never re-evaluated in place.
- The engine's existing group rule then applies to the remaining candidates. Disagreeing values from different filings remain a VALUE_CONFLICT.
- If nothing remains at E, the result is INSUFFICIENT_EVIDENCE with a new internal reason, `NET_DEBT_NOT_REVALIDATED`. `GapStatus` is unchanged.

**Fresh-store-only operation versus C1.**
- **Fresh-store-only** would mean applying N1′ (and P0) in the producer and rebuilding every store before use.
- It is **not sufficient**: within a fresh store, a derivation made before a later component arrives stays visible (§6, the components-first layout).
- It would also need a persisted store-level rule-version marker, plus an operational gate refusing unrebuilt stores. That is new persisted metadata, so a schema authorization, and it is not proposed.
- C1 needs neither.

### 3.4 N1b: unreconciled combined-total guard (consumer; an eligibility guard)

**What it is.** N1b does **not** claim that a combined total and a candidate's debt measure the same quantity. It says only that a visible total-debt claim at E is not reconciled with the debt basis about to be used, so the net-debt value is not established.

**Candidates.** Every FACT observation of `DEBT_TOTAL_LONGTERM_AND_SHORTTERM` for the company at E that is visible under M at T, from any filing document.
- There is no revision resolution among them: all visible ones are compared, with no latest-wins and no continuity, consistent with Q1's Option D.

**Comparison.**
- The combined total's reported value is compared with each surviving C1 candidate's **debt sum**. Cash is not part of this comparison.
- A FACT NET_DEBT candidate has no debt sum, so any visible combined total leaves it unreconciled.

**Outcomes:**

| Evidence at E | Outcome |
|---|---|
| No combined total visible | No effect |
| Every combined total equals the debt sum | No effect. Recorded as numerical equality only |
| A combined total differs from the debt sum | INSUFFICIENT_EVIDENCE, reason `UNRECONCILED_COMBINED_DEBT_TOTAL`; both cited |
| A filing that reports a combined total at E also reports cash at E under the **same** cash concept as the candidate, with a different value | CONFLICTING_EVIDENCE (`CASH_VALUE_CONFLICT`): same concept, date and company, so a preserved conflict under Option D. Conflict takes precedence, as in the engine today |
| That filing reports cash only under a **different** cash concept | Not compared (no equivalence inferred); noted |
| A combined total visible, but no cash in its filing | The debt comparison applies; cash is not needed |

**What equality establishes.** Numerical equality of two reported debt totals at one date. It does **not** establish:
- the same scope (components or lease treatment);
- the same unit (instants carry none; C15);
- the same cash basis;
- independence (a 10-Q comparative may repeat the 10-K figure).

Equality never upgrades a candidate.

**What remains unknown.**
- **Scope:** known-different-scope evidence, such as UNH's note text, is not machine-readable, so the guard treats it exactly like an unexplained difference. A typed scope annotation would need its own schema decision.
- **Units:** no unit comparison or conversion is possible without unit binding for instants.

**Not introduced:** currency conversion, lease policy, rounding tolerance, or an automatic preferred claim.

## 4. Alternatives (measured where possible; §6)

| Alternative | Result | Assessment |
|---|---|---|
| A0: status quo | 22/198/27 in one run, and **order-dependent** (33/175/39 or 22/175/50) | Not acceptable as is |
| N1′ in the producer only (fresh-store reconstruction) | One run 19/206/22; components-first **19/183/45** | Insufficient: stale derivations survive split ingestion |
| N1′ + C1 | **19/206/22 in every layout** | Removes the R1-only results. UNH's 2021 cross-filing difference becomes SOLVED, so an unreconciled total stops blocking |
| N1′ + C1 + N1b (FULL) | **19/220/8 in every layout** | Recommended conservative contract. UNH's net debt becomes INSUFFICIENT on all 19 rows (a difference the evidence explains but no rule can read), as does WMT's (status unchanged by revenue) |
| Withdrawn N1 (absence-based) | Not re-measured | Requires completeness evidence; see §3.1 |
| R1 removed entirely | Not measured | Ends R1's role as a guard; MRK/UNH differences would stop blocking |

## 5. Acceptance cases (proposed; each run as a synthetic case in `contract_simulation.json`, all as stated)

| Case | Setup | Today | FULL |
|---|---|---|---|
| C01 | R2 only | 600 | 600 |
| C02 | R1 alone | 700 | none (`R1_UNCORROBORATED`) |
| C03 | R1 = R2 (800) | 600 | 600; equality noted only |
| C04 | R1 900 ≠ R2 800, one run | none | none |
| C05 | Owner's case | 700 | none |
| C06 | Partial ingestion, combined first | 700 | none |
| C07 | Partial ingestion, components first, RESEARCH(2026-10-01) | 600 | none |
| C07 | OPERATIONAL(2026-09-01T12:00), before the combined total was recorded | 600 | **600** |
| C07 | OPERATIONAL(2026-10-01) | 600 | none |
| C07 | RESEARCH(2026-04-01): the combined total was recorded late, but is public at the 10-K bound (backfill) | 600 | none |
| C08 | Identical replay | 600; nothing written | 600 |
| C09 | Later inconsistent component (750) | 600 | **600: a limitation; N2 needed** |
| C10 | 10-Q combined 850 + cash: RESEARCH(04-01), before 10-Q availability | 600 | 600 |
| C10 | As above, RESEARCH(06-01) | conflict {600, 650} | INSUFFICIENT (unreconciled) |
| C11 | 10-Q combined 800 + cash 200 | 600 | 600 (equality noted only) |
| C12 | 10-Q combined 850, no cash | **600** (the total is invisible today) | INSUFFICIENT |
| C13 | 10-Q combined 800 + cash 250 | conflict {550, 600} | CONFLICTING (`CASH_VALUE_CONFLICT`) |
| C14 | 10-K combined 800 (agrees) + 10-Q combined 850 | conflict | INSUFFICIENT |
| C15 | 10-Q combined 800 tagged EUR | 600 | 600: unit unverifiable, a limitation |
| C16 | 10-Q combined 850 + cash under the other cash concept | conflict | INSUFFICIENT; cash not compared |
| C17 | Equal combined total in the 10-K and repeated in the 10-Q | 600 | 600 |

The existing tests in `test_market_data_net_debt.py` would need review under N1′: `test_r1_a_combined_total_is_used_alone` pins a standalone R1. Identifying those test changes is part of any implementation authorization; none is changed here.

## 6. Measured effects (#24 DEVELOPMENT data; UNIMPLEMENTED reference model)

**Controls:**
- CURRENT reproduces the real engine on all 247 rows in each of the three layouts.
- Part C's N1-only counterfactual reproduces exactly (19/206/22).

| Policy | One run | Combined first | Components first | Layout-independent |
|---|---|---|---|---|
| Real engine (today) | 22/198/27 | 33/175/39 | 22/175/50 | No |
| N1′ (consumer exclusion of uncorroborated R1; equals a fresh N1′ producer in one run) | 19/206/22 | 19/206/22 | 19/183/45 | No |
| N1′ + C1 | 19/206/22 | 19/206/22 | 19/206/22 | **Yes** |
| N1′ + C1 + N1b (FULL) | 19/220/8 | 19/220/8 | 19/220/8 | **Yes** |

Statuses are CONFLICTING / INSUFFICIENT / SOLVED.

**Attribution (one run):**
- **N1′:**
  - HON: 7 rows SOLVED → INSUFFICIENT (net debt missing);
  - UNH 2022-04-01: SOLVED → INSUFFICIENT;
  - UNH: 3 rows CONFLICTING → SOLVED.
- **N1b, on top of N1′ + C1:**
  - UNH: those 3 rows and 11 rows resolved through 10-Q face lines → INSUFFICIENT (a 10-K combined total at the anchor differs);
  - WMT: net debt INSUFFICIENT on 14 rows, with status unchanged (revenue conflict).
- **What is left SOLVED:** MCD's 8 rows.

**Which mechanism matters where:**
- In split layouts, C1's re-validation (`REPRESENTATIONS_DISAGREE`) is what removes the stale MRK and UNH derivations.
- In one-run stores, C1 adds nothing beyond N1′.

## 7. Persisted data and records

- **N1′, P0 and C1** add no record type.
- **C1** adds one internal reason code.
- **N2** adds observations of an existing type (variant-distinct instant ids).
- **Rejected options:** a typed accession field or a completeness record would each need schema authorization; neither is proposed.
- **Existing stores and evaluations:** stored observations and evaluations are never modified.
- **#24's §11.7 record** that HON was NOT_BLOCKED is preserved, with the context noted in the investigation report.

## 8. Remaining uncertainties

- **Filing-document identity.** Binding by `source_id` assumes the producer's invariant of one `SourceDocument` per accession. A typed accession field would make that explicit (a schema decision).
- **Cross-run inconsistent duplicates** stay invisible without N2 (C09).
- **Units** cannot be verified for instants (C15).
- **Coverage cost.** N1b treats explained and unexplained differences alike, so in this sample UNH's net debt becomes unusable.
- **Sample size.** One 13-issuer DEVELOPMENT sample.

## 9. Owner decisions (the smallest remaining set)

1. **N1′:** approve corroboration-only R1, accepting that a standalone face-line combined total (TRV-like) yields no NET_DEBT.
2. **C1:** approve consumer validation, and confirm that the filing-document reference (`source_id`) is an acceptable binding. Or require a typed accession binding, which needs schema authorization.
3. **N1b:** choose between:
   - **(a)** the guard, with the same-concept cash conflict (19/220/8); or
   - **(b)** no guard (19/206/22), under which UNH's 2021 difference stops blocking.
4. **P0 and N2:** confirm that P0 repairs a defect against S0b-5's documented contract, and decide whether N2 (persisting inconsistent instant duplicates) is authorized.

Nothing is implemented under this RFC. The debt definition (commercial paper, leases), presentation and precision sources, financial-institution scope and the revenue definitions remain the separate decisions listed in the investigation report.
