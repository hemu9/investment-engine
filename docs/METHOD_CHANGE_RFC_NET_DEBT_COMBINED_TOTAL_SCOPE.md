# METHOD CHANGE RFC — Net Debt: Scope of the Combined-Total Representation (R1)

**Status:** PROPOSED, Revision 1 (2026-10-12 UTC). This is a design and evidence proposal only, and **N1 and N1b are unapproved.** It changes no production code, test, schema, `ENGINE_SPEC.md`, historical record or legacy store. Implementation requires the owner's explicit approval (§9). All outputs remain `SHADOW_ONLY`, and the S0 gate is not passed.

**Evidence:** `docs/S0_DATA_BLOCKER_INVESTIGATION.md` §3 (ND1) and `diagnostics/s0_net_debt_blockers/filing_evidence.json`. Quotes are re-verified against SHA-256-checked filing pages. The DEVELOPMENT sample is that of #24: 13 issuers × 19 dates, RESEARCH_AS_OF.

## Decision table

| # | Proposal | Type |
|---|---|---|
| N1 | A combined total (`DEBT_TOTAL_LONGTERM_AND_SHORTTERM`) is a **standalone** complete representation only when the same accession reports no other captured debt component for that balance-sheet date | Normalization rule (changes approved S0b-5 R1, D13 item 5) |
| N1b | When N1 refuses a combined total as standalone, the derived figure is kept as a **conflict-only claim**. A disagreeing claim at the snapshot anchor blocks the reverse DCF; the claim is never used as a value | Methodology (reverse-DCF conflict rule) and a new metric id; no new record type |

The owner may approve N1 alone (simulated as P-D, §6) or N1 with N1b (the recommended variant).

## 1. Problem: the current rule

S0b-5 (`point_in_time/market_data.py`, `_DEBT_REPRESENTATIONS`) accepts three complete representations of total debt for one accession and date:
- **R1:** `DebtLongtermAndShorttermCombinedAmount`;
- **R2:** noncurrent + `DebtCurrent`;
- **R3:** noncurrent + current maturities + short-term borrowings.

R1 alone suffices. When several representations are complete, they must agree exactly, or no NET_DEBT is derived.

R1's premise is the element's taxonomy meaning. As printed in the filings, the definition reads: "Represents the aggregate of total long-term debt, including current maturities and short-term debt."

## 2. Evidence: filers use the element for narrower or rounded figures

**HON (FILING_QUOTED).**
- The FY2025 and FY2024 10-K debt schedules label the tagged figures 28,687 and 26,826 as "Total Long-term debt and current related maturities".
- The face balance sheets separately show "Commercial paper and other short-term borrowings" of 5,893 and 4,273.
- **Today 7 HON rows are SOLVED with NET_DEBT from R1**, which omits those borrowings. At 2025-12-31 that is 16,200, against 22,093 on the face lines.

**UNH (FILING_QUOTED).**
- **FY2025.** The debt note's "Total short-term borrowings and long-term debt $ 77,681" is the tagged total. The note continues: "long-term debt obligations also included $708 million … of other financing obligations". The face lines sum to 78,389.
- **FY2021.** The tagged total is 44,632, with "$1.4 billion" of other financing obligations. The face sums to 46,003.
- **Effects:**
  - 1 row is SOLVED from the narrower figure;
  - 3 rows are CONFLICTING across filings;
  - 4 rows are refused within a filing.

**MRK (figures quoted; rounding is a hypothesis).**
- The tagged 49,300 and 37,100 are "Debt, carrying amount" on a narrative page.
- The face sums are 49,339 and 37,111.
- **Effect:** 19 rows are refused within a filing.

**TRV (FILING_QUOTED).** The face "Debt" line itself carries the combined tag (9,267). This is a correct standalone use.

So, in this sample:
- **HON, UNH and MRK:** their combined totals were checked against the face balance sheet, and **none matches the face's debt lines**.
- **WMT:** its combined total (38,166) equals long-term debt including current maturities, without short-term borrowings. This is arithmetic on captured facts; WMT's balance sheet was not retrieved.
- **TRV:** uses the combined total as the face line.

The companyconcept data cannot tell these cases apart, because it carries no presentation.

## 3. Proposed rule

**N1 (exact).** For one accession A and balance-sheet date E, `R1_COMBINED_TOTAL` is complete if and only if one of these holds:
- **(a)** another representation is complete for (A, E) and the two agree exactly. This is unchanged, and the formula records the agreement.
- **(b)** A reports **none** of `LONG_TERM_DEBT_NONCURRENT`, `LONG_TERM_DEBT`, `DEBT_CURRENT`, `SHORT_TERM_BORROWINGS` or `LONG_TERM_DEBT_CURRENT` for E.

Otherwise R1 is not a complete representation for (A, E):
- If no other representation is complete, no NET_DEBT is derived.
- The skip reason names the co-reported components, for example: "combined total not accepted standalone beside LONG_TERM_DEBT, SHORT_TERM_BORROWINGS".

**Unchanged:**
- every component, including the combined total, stays stored as its own FACT;
- an R1 that disagrees with another complete representation in the same filing still blocks, as a recorded conflict;
- cash priority, the cross-check, inconsistent-duplicate handling, availability (`publicly_available_at` = latest input), idempotent replay and RESEARCH_AS_OF semantics.

No tolerance is introduced.

**N1b (exact; optional, recommended).**
- **Producer.** When (b) fails and R1 is refused as standalone, the producer writes a DERIVED observation with metric id `NET_DEBT_COMBINED_TOTAL_UNCORROBORATED` for (A, E). Its value is combined total − cash, under the same cash priority. Its derivation inputs and formula name the refusal. It is never written when cash is missing.
- **Reverse DCF.** When resolving net debt at the snapshot anchor, every visible `NET_DEBT_COMBINED_TOTAL_UNCORROBORATED` observation at the anchor is read (RESEARCH_AS_OF):
  - If NET_DEBT resolves and any such observation differs from it, the input is a VALUE_CONFLICT (CONFLICTING_EVIDENCE). The evidence cites both.
  - If NET_DEBT does not resolve, the uncorroborated figure is never used as a value, and the outcome is unchanged (INSUFFICIENT_EVIDENCE).
- Change Discovery does not read either metric.

**Why N1b.** N1 alone removes UNH's three cross-filing conflicts (§6). The note explains them as a scope difference. However, a rule cannot know that for an arbitrary filer, and preserved disagreement is a standing requirement. N1b keeps the conflict visible without ever using the narrower figure as net debt.

## 4. Alternatives

| Alternative | Effect | Assessment |
|---|---|---|
| A0: status quo | 8 SOLVED rows keep net debt the filings show to be understated (HON 7, UNH 1) | Not recommended |
| N1 alone (P-D) | Removes the 8 understated results. The 3 UNH cross-filing conflicts become SOLVED from the 10-Q's face figure | Smaller. The owner must explicitly accept that the conflicts disappear |
| A1: remove R1 entirely, as a representation and as a conflict source | MRK (19) and UNH (4) would then derive from R2 (expected, not simulated). The MRK rounding and UNH scope differences stop blocking. TRV loses its face total | Not recommended without a separate decision: it stops treating these differences as disagreements |
| A2: a rounding tolerance for R1 against other representations | Would resolve MRK | Invents a tolerance, which S0b-5 forbids. Needs a `decimals`-aware source |
| A3: accept R1 by the filer's label text | — | Infers semantics from labels; fragile. Not proposed |

## 5. Proposed acceptance cases (all are proposed outcomes)

1. **HON-like.** R1 + `LONG_TERM_DEBT` + `SHORT_TERM_BORROWINGS` + cash in one accession, with no other complete representation:
   - no NET_DEBT;
   - the skip reason names the co-reported components;
   - under N1b, one `NET_DEBT_COMBINED_TOTAL_UNCORROBORATED` observation.
2. **TRV-like.** R1 + cash, with no other debt component: NET_DEBT from R1, exactly as today. The existing test `test_r1_a_combined_total_is_used_alone` stays unchanged.
3. **Agreement.** R1 + complete R2 that agree: NET_DEBT as today, and the formula records the agreement.
4. **MRK-like.** R1 + complete R2 that disagree: no NET_DEBT, with the "conflicting debt representations" skip, unchanged. N1b writes nothing, because the case is already a within-filing conflict.
5. **UNH FY2021-like.**
   - The 10-K has R1 + `LONG_TERM_DEBT_CURRENT` + `LONG_TERM_DEBT_NONCURRENT`; a later 10-Q has complete R2 for the same date.
   - **N1:** only the 10-Q's NET_DEBT exists.
   - **N1b:** while both are visible, the reverse DCF is CONFLICTING_EVIDENCE and cites both.
   - **N1b, earlier date:** before the 10-Q is public, the outcome is INSUFFICIENT_EVIDENCE, and the uncorroborated figure is never used.
6. **Never a substitute.** An uncorroborated figure at the anchor with no NET_DEBT at the anchor yields INSUFFICIENT_EVIDENCE. No older or other-dated NET_DEBT is substituted.
7. **Point in time.** The uncorroborated observation's `publicly_available_at` is the latest of its inputs. A RESEARCH_AS_OF read before that instant does not see it, so it cannot create a conflict early. OPERATIONAL_REPLAY_AS_OF follows `recorded_at`.
8. **Replay.** Re-ingesting identical facts writes nothing new. Observations recorded under the old rule are never rewritten or deleted (append-only).
9. **Regression.** Every existing test in `test_market_data_net_debt.py`, and the period-identity case-6 test, passes unchanged.

## 6. Effects measured (UNIMPLEMENTED counterfactual; diagnostic only)

`filing_evidence.json` → `UNIMPLEMENTED_COUNTERFACTUAL_P_D` simulates N1 alone:
- it hides the NET_DEBT observations N1 would not derive (HON 4, UNH 24);
- it reruns the unchanged engine;
- a control run reproduces the baseline on all 247 rows.

| | Baseline | N1 alone (simulated) | N1 + N1b (expected, not simulated) |
|---|---|---|---|
| CONFLICTING_EVIDENCE | 22 | 19 | 22 |
| INSUFFICIENT_EVIDENCE | 198 | 206 | 206 |
| SOLVED | 27 | 22 | 19 |

**Changed rows under N1 alone:**
- HON: 7 rows SOLVED → INSUFFICIENT;
- UNH 2022-04-01: SOLVED → INSUFFICIENT;
- UNH 2022-07-01, 2022-10-01 and 2023-01-01: CONFLICTING → SOLVED.

Under N1b those three UNH rows are expected to remain CONFLICTING. **No row becomes newly usable under N1 + N1b.** The slice removes results the filings show to be understated; it does not unblock anything.

## 7. Persisted data and historical records

- **No new record type.** N1b adds one metric id for DERIVED observations of the existing `MetricObservation` type.
- **Existing stores.** NET_DEBT observations recorded under today's rule (in-memory repositories only) stay as recorded. Superseding them is **not** proposed, and would need its own decision.
- **Records not edited.**
  - #24's measurement recorded HON as NOT_BLOCKED (§11.7). That record is not edited; the investigation report notes the finding.
  - The stage-2 status record ("no valuation became usable") is unaffected.

## 8. Remaining uncertainties

- **Sample.** Four filers in one 13-issuer DEVELOPMENT sample. Other filers may use the combined tag as a correct face total beside footnote components. N1 would then refuse a correct figure: a coverage cost, never a wrong value.
- **N1's structural signal.** "Another component in the same filing" is structural, not semantic. It cannot show *which* figure is complete.
- **MRK** stays refused under N1 and N1b. Its rounding reading is a hypothesis.
- **Lease scope** (`DebtCurrent` includes lease obligations; the `LongTermDebt*` concepts exclude them) is outside this RFC.

## 9. Authorization needed

- **N1:** owner approval of a change to the approved S0b-5 normalization rule. This is ordinary implementation thereafter: producer, skip reason and the acceptance tests in §5.
- **N1b:** approval of the new metric id and the reverse-DCF conflict rule.
- **Not requested:**
  - debt-definition changes (commercial paper, finance leases);
  - new representations (ND3);
  - a precision source;
  - cash or financial-institution scope;
  - revenue definitions;
  - any supersession of recorded observations;
  - any `ENGINE_SPEC.md` change.

Each needs its own decision (`docs/S0_DATA_BLOCKER_INVESTIGATION.md` §8).
