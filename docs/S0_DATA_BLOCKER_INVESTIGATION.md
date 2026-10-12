# S0 Data-Blocker Investigation: Net Debt and Revenue (DEVELOPMENT sample)

**Status:** diagnostic investigation and proposal only (owner authorization of 2026-10-12 UTC). **Revision 5** (2026-10-12 UTC) measures decision 6 and corrects two RFC ambiguities. Revision 4's numeric repair passed the owner's review, which closes that finding without approving anything. Earlier text is preserved: Revision 1 at `4bd526d`, Revision 2 at `9d006a0`, Revision 3 at `ff40a99`, Revision 4 at `8778d64`. §10–§13 list every change, and all earlier evidence outputs are unchanged. Nothing here changes any of the following:
- production code, production tests or schemas;
- methodology or `ENGINE_SPEC.md`;
- historical records, legacy stores, #24's raw files, or any earlier diagnostic output.

All outputs remain `SHADOW_ONLY`, and this investigation does not pass the S0 gate. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. TTM comparison and valuation stay disabled; S0c, S0d and S1–S8 stay gated.

**Scope.** The 13 DEVELOPMENT issuers and 19 evaluation dates of #24 and the stage-2 comparison, with RESEARCH_AS_OF throughout. Production code is `master` `f17c3fc`, unchanged; Python is 3.14.5.

**Artifacts** (all in `diagnostics/s0_net_debt_blockers/`):

| File | Content |
|---|---|
| `baseline.py` → `baseline_inventory.json` | Part A: baseline reproduction and the independent condition of every input on every row |
| `fetch.py` → `fetch_manifest.json` | Part B: committed and pushed before any retrieval; every request with URL, retrieval time, status, bytes and SHA-256 |
| `evidence.py` → `filing_evidence.json` | Part C: 74 filing quotes, each re-verified against its hash-checked page; cause assignment; coverage reach; one **unimplemented** counterfactual |
| `contract_simulation_r5.py` → `contract_simulation_r5.json` | Part G (appended in Revision 5): decision 6. It compares EXCLUDE with COMPARISON_ONLY, covering:<br>• synthetic cases D1–D12, with engine controls<br>• all three layouts, with an engine control on every row<br>• UNH's three rows<br>• layout dependence, traced to stored derivations |
| `contract_simulation_r4.py` → `contract_simulation_r4.json` | Part F (appended in Revision 4; preserved): the final resolution is the engine's own `_resolve_group`. It covers:<br>• invalid-value controls V01–V22<br>• all earlier cases<br>• an override control<br>• the three layouts, with an engine control on every real row |
| `contract_simulation_r3.py` → `contract_simulation_r3.json` | Part E (appended in Revision 3; preserved): the corrected reference model. It covers:<br>• both defects, before and after<br>• precedence and binding cases, with the engine's own net-debt resolution as control<br>• Revision 2's cases re-run<br>• the three layouts re-measured |
| `contract_simulation.py` → `contract_simulation.json` | Part D (appended in Revision 2; preserved unchanged): an **unimplemented** reference model of RFC Revision 2, covering three ingestion layouts of the real data, 17 synthetic cases, and the evidence basis of every assigned row |

Reproduce (each output must match byte for byte):

```
PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/baseline.py
PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/evidence.py
PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation.py
PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation_r3.py
PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation_r4.py
PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation_r5.py
```

The retrieved pages live in the git-ignored `data/s0_net_debt_blockers/raw/`. A reviewer without them can re-fetch with `fetch.py`. Any page that changed since retrieval fails the SHA-256 check rather than producing a different result.

## 1. Baseline reproduced

| Check | Result |
|---|---|
| Snapshot anchors | **247** (equal to the stage-2 comparison) |
| Reverse-DCF statuses | **22 CONFLICTING_EVIDENCE / 198 INSUFFICIENT_EVIDENCE / 27 SOLVED** (equal) |
| Per-issuer primary-blocker counts | Equal to `stage2_comparison.json` |
| Replication fidelity | **247/247** |

The replication fidelity check works as follows:
- this diagnostic resolves revenue, diluted shares and net debt independently, with the engine's own functions and snapshot rule;
- it then picks the primary blocker the way the engine does (first conflict, otherwise the first failure in the order revenue, net debt, shares);
- on every row, that pick reproduces the engine's recorded note exactly.

**The displayed refusal is not a complete inventory.** On 12 rows another blocker sits behind the displayed one:

| Issuer | Rows | Displayed refusal | Hidden blocker(s) |
|---|---|---|---|
| AAPL | 4 | 53-week revenue base (`UNSUITABLE_BASIS`) | Diluted-shares 53-week base, and net debt MISSING |
| HD | 4 | 53-week revenue base (`UNSUITABLE_BASIS`) | Diluted-shares 53-week base, and net debt MISSING |
| DOW | 4 | Revenue INCOHERENT_SNAPSHOT | Net debt MISSING |

So net debt actually fails on all 19 dates for AAPL, HD and DOW, not 15. The 8 AAPL/HD 53-week refusals are **policy outcomes** (D5) and are preserved as such.

**Independent conditions, all 247 rows.**
- **Net debt is unresolved on 201 rows:**
  - AAPL, AMGN, DOW, HD, JNJ, JPM, MRK, SMG and TRV: 19 each;
  - HON: 12;
  - MCD: 11;
  - UNH: 7.
- **Net debt resolves on 46 rows:** HON 7, MCD 8, UNH 12 and WMT 19.
  - WMT stays CONFLICTING because of revenue.
  - **8 of the 46 rest on a combined-total figure that differs from the face balance-sheet debt lines** (§3, ND1):
    - **HON (7 rows, quoted):** the figure omits a face line that production's own R3 counts as debt.
    - **UNH (1 row):** the figure excludes "other financing obligations"; their nature and net-debt treatment are unresolved.
- **Revenue fails on 27 rows:**
  - WMT: value conflict on 19 rows;
  - DOW: timing on 4 rows;
  - AAPL and HD: 4 rows each, the 53-week policy.
- **Diluted shares fail only on those 8 policy rows.**

## 2. Evidence base and its limits

**Captured data** (#24, 2026-10-11T01:43Z) covers only production's 12 concepts. "Absent from the captured concepts" never means "absent from the filing".

**New evidence** is today's retrieval (2026-10-12T05:42–05:48Z), kept in a separate cache. It consists of:
- the EDGAR-rendered statement pages (R*.htm) of 23 anchor filings;
- 18 companyconcept responses.

Each passage is attributed to its accession. In any evaluation, it is treated as available no earlier than that accession's #24 bound (23:59:59 UTC−05:00 on the filing date). Retrieval is not the original capture: SEC's state at retrieval could differ from the state at an evaluation date.

**Retrieval stages:**

| Stage | Requests | Notes |
|---|---|---|
| `filings` | 87 | All HTTP 200 |
| `supplement` | 1 | Deviation 1 |
| `concepts` | 18 | Selected by the pre-committed rule |
| `supplement_2` | 4 | Deviation 2 |
| `supplement_3` | 10 | Deviation 3 |

**Deviations** (each declared and pushed before it ran; no rule was changed):
1. UNH's FY2021 10-K files its balance sheet under MenuCategory "Uncategorized", so the BALANCE_SHEET rule missed it. That one page was fetched by name.
2. The DEBT_DETAILS rule did not reach the passages holding MRK's combined total, or the text of UNH's debt note. Four named pages were fetched.
3. HON's SOLVED rows rest on its FY2024/FY2025 10-Ks, which were not targets. The unchanged rules were applied to those two filings.

**Parser fix.** JPM's page has a footnote-marker column that shifted its cells. The parser was corrected after the `concepts` stage. The stage used only element names, which are unaffected.

**Limits:**
- **Filings quoted:** only the latest anchor's filing is quoted for most issuers; the exceptions are HON FY2023–FY2025 and UNH FY2021.
- **Evidence basis per row.** Each assigned row is labelled in `contract_simulation.json` (`evidence_basis_of_assigned_rows`):
  - FILING_QUOTED_AT_THIS_ANCHOR: a verified quote, from a filing visible at that row, in a column dated to the anchor;
  - CAPTURED_FACT_PATTERN_ONLY: everything else.
- **Pattern-only rows.** Most rows are pattern-only, for example AAPL 15 of 19, JNJ 16 of 19, WMT revenue 16 of 19. A matching pattern is **not** filing-text verification, and pattern-only rows are not characterised beyond their captured facts.
- **No decimals attribute:** companyconcept data carries none, so rounding cannot be shown from it.

## 3. Net-debt findings

Each finding is backed by quotes re-verified in `filing_evidence.json` (`quotes`). The full face liabilities section of every retrieved balance sheet is in `balance_sheet_liabilities_sections`, so any "no other debt line" statement can be checked.

### ND1: the combined-total tag (production's R1) differs from the face debt lines for these filers (HON, UNH, MRK; 34 rows)

Production's S0b-5 rule treats `DebtLongtermAndShorttermCombinedAmount` as a complete standalone representation. The element's definition, as printed in the filings, is: "Represents the aggregate of total long-term debt, including current maturities and short-term debt." The filers use it otherwise. The three cases have **different evidential standing** and are kept apart below. None of them settles which components an approved net-debt definition should include (leases, other financing obligations); they show only differences from the face-statement debt lines.

**HON (FILING_QUOTED).**
- **The tag.** The FY2025 10-K's debt schedule labels the tagged 28,687 as "Total Long-term debt and current related maturities".
- **The face.** The balance sheet separately shows:
  - "Commercial paper and other short-term borrowings": 5,893;
  - "Current maturities of long-term debt": 1,546;
  - "Long-term debt": 27,141.
- **FY2024** has the same structure: 26,826 against short-term borrowings of 4,273.
- **Effect.** All **7 HON SOLVED rows** take net debt from this figure, so the face line "Commercial paper and other short-term borrowings" is missing from it.
  - Production's own R3 counts that line (`SHORT_TERM_BORROWINGS`) as debt.
  - At 2025-12-31 the figure gives 16,200; all three face debt lines would give 22,093.
  - That face total is **not** claimed to be the correct net-debt basis: its long-term lines use lease-inclusive concepts, and the lease policy is undecided (ND2).
- These are SOLVED results on a figure that **omits a face debt line production itself counts as debt**. They are not refusals.
- §11.7 of the #24 measurement recorded HON as NOT_BLOCKED through this representation. That record is preserved unchanged; this is an observation about it.

**UNH (note text quoted; the significance of the difference is UNRESOLVED).**
- **FY2025.** The debt note's "Total short-term borrowings and long-term debt $ 77,681" is the tagged combined amount. The note continues: "long-term debt obligations also included $708 million and $724 million of other financing obligations". 77,681 + 708 = 78,389, the face total (6,069 + 72,320).
- **FY2021.** The note gives 44,632 and "$1.4 billion and $1.2 billion of other financing obligations". The face total is 3,620 + 42,383 = 46,003.
- **Effects:**
  - 1 SOLVED row (2022-04-01) uses 44,632, the narrower figure.
  - The 3 CONFLICTING rows at the 2021-12-31 anchor arise from this difference seen across filings. The 10-K's figure (R1) is 23,257, while the 10-Q's components (DebtCurrent 3,620, LongTermDebtNoncurrent 42,383) give 24,628.
  - **What the quotes establish:** the combined total excludes amounts the note calls "other financing obligations", and the face lines equal total plus those amounts (arithmetic).
  - **What they do not establish:**
    - what those obligations are;
    - whether a net-debt definition should include them;
    - whether the 2021 cross-filing difference has any other component.

    So this is **not** shown to be a restatement. Equally, the retrieved evidence does not show the two figures to be the same quantity, nor does it show them to be fully reconciled.
  - In the FY2022–FY2025 10-Ks the same pattern appears within one filing: 4 rows, NET_DEBT_ONLY_AT_OTHER_DATES. The cause is quoted for 2024–2025 (the FY2025 note's $724M and $708M); for FY2022–FY2023 it rests on the figures alone.

**MRK (figures quoted; the rounding reading is a HYPOTHESIS).**
- The tagged 49,300 is "Debt, carrying amount" on the financial-instruments narrative page.
- The face gives 2,589 + 46,750 = 49,339.
- For 2024 the tagged figure is 37,100, against 37,111 on the face.
- Both tagged figures are multiples of 100M and within rounding of the face sums, which suggests a rounded narrative figure ("$49.3 billion"). The sentence itself was not retrieved, and companyconcept data has no `decimals`.
- **Effect:** production's exact-agreement rule refuses all 19 MRK rows.

**Why AMGN, JNJ and MRK have net debt away from their anchors.** In each case the derivable dates come from **earlier filings with a different tag set**, not from a period mismatch:
- AMGN 2016–2017: its filings then also tagged `DebtCurrent`, completing R2.
- JNJ 2012–2021: the representations agreed then.
- MRK, through 2019-03-31: its filings then gave a single representation (R2). The combined-total tag first appears in the captured data at period end 2018-12-31, and every later anchor carries the R1/R2 disagreement.

### ND2: debt lines tagged with concepts production does not capture (AAPL, HD, DOW, HON, JPM; 88 rows)

FILING_QUOTED at the latest anchor (HON at FY2023).
- **AAPL:**
  - "Commercial paper" (`CommercialPaper`) 7,979;
  - "Term debt" current 12,350 and noncurrent 78,328.
- **HD:**
  - "Short-term debt" (`CommercialPaper`) 4,464;
  - "Current installments of long-term debt" (`LongTermDebtAndCapitalLeaseObligationsCurrent`) 4,967;
  - "Long-term debt, excluding current installments" (`LongTermDebtAndCapitalLeaseObligations`) 46,341.
- **DOW:**
  - "Notes payable" (`ShortTermBankLoansAndNotesPayable`) 90;
  - long-term debt due within one year 222 and long-term debt 17,849, both lease-inclusive concepts.
- **HON FY2023:** short-term borrowings 2,085, plus lease-inclusive current maturities 1,796 and long-term debt 16,562.
- **JPM:** "Long-term debt" (`LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities`) 435,206.

**Coverage reach** (a measurement on today's retrieval, not a rule): the uncaptured face-line concepts have a fact at the anchor, from an accession visible at the evaluation date, on **19 of 19** rows for AAPL, HD, DOW, HON and JPM. For these issuers, missing net debt **reflects limited source coverage plus mapping**, not missing disclosure.

Resolving it is not mechanical, though. The printed definitions differ in lease scope:
- `LongTermDebt`, `LongTermDebtCurrent` and `LongTermDebtNoncurrent` each "Excludes lease obligation".
- `LongTermDebtAndCapitalLeaseObligations` and its current counterpart include lease obligations.
- `DebtCurrent`, which production's R2 already uses, is "Amount of debt and lease obligation, classified as current".

Whether net debt includes finance leases, and how commercial paper enters a representation, are **debt-definition decisions**.

### ND3: no separate short-term borrowing line (AMGN, SMG, MCD; 49 rows)

FILING_QUOTED at the latest anchor; the full face liabilities sections are recorded.
- **AMGN:** the face presents only "Current portion of long-term debt" (4,599) and "Long-term debt" (50,005).
- **SMG:** only "Current portion of debt" (57.2) and "Long-term debt" (2,049.2). Its debt note shows "Total debt" 2,119.7, including "Finance lease obligations" 14.5, less issuance costs of 13.3. That equals the two face lines.
- **MCD:** one "Long-term debt" line (39,973). Its debt table gives:
  - "Total debt obligations" 39,973;
  - "Commercial Paper" 798 and "Current maturities of long term debt" 725 within it;
  - a "Reclassification of short-term obligations to long-term obligations" of 1,500.

Production has no representation without a short-term member, and it never assumes a missing member is zero. **Absence of a face line cannot be established from companyconcept facts**, so a fix needs a presentation source as well as a rule.

### ND4: JNJ, tag overlap and precision (19 rows)

**FILING_QUOTED figures and labels:**

| Source | Line | Figure |
|---|---|---|
| Face | "Loans and notes payable" (`ShortTermBorrowings`) | 8,495 |
| Face | "Long-term debt" | 39,438 |
| Debt note | "Long-term debt" | 41,438 |
| Debt note | "Less current portion" | 2,000 |
| Debt note | "Total long-term debt" | 39,438 |
| Narrative | "Short-term borrowings and the current portion of long-term debt" (`DebtCurrent`) | 8,500 |

**Effect on production's representations:**
- **R3** adds the 2,000 current portion to "Loans and notes payable". The face has no other current debt line, so that **appears to count the 2,000 twice**. This is inferred from the quoted labels and sums; no explicit sentence was retrieved.
- **R2** uses 8,500, a narrative figure 5M away from the face.

Production's refusal is correct fail-closed behaviour.

### ND5: cash concept, and financial institutions (TRV, JPM; 38 rows)

- **TRV:** "Debt" 9,267 is the face line, a complete R1. Its only cash line is "Cash (including restricted cash of $132 and $131)" (`Cash`) 842. Production's cash priority deliberately excludes restricted-inclusive cash.
- **JPM:** its cash lines are:
  - "Cash and due from banks" 21,742;
  - "Deposits with banks" 321,596.

  Its liabilities include deposits of 2,559,320.

Whether net debt, and the enterprise-basis reverse DCF (K10), apply to a bank or an insurer is a **model-applicability question**. It comes before any cash mapping.

## 4. Revenue findings (separate blockers)

**RV1: WMT, 19 rows (FILING_QUOTED).** "Net sales" (`RevenueFromContractWithCustomerExcludingAssessedTax`, 706,413) plus "Membership and other income" (6,750) equals "Total revenues" (`Revenues`, 713,163).
- The two concepts are **different face lines**, not two claims of one quantity.
- The REVENUE family maps both to one metric, which yields VALUE_CONFLICT.
- No equivalence is inferred and no preferred claim is chosen. The revenue definition is an owner decision.

**RV2: DOW, 4 rows (FILING_QUOTED).** The FY2022 10-K tags "Net sales" 56,902 as `RevenueFromContractWithCustomerIncludingAssessedTax`, outside production's two revenue concepts.
- FY2022 revenue enters the captured data only as a comparative in the FY2023 10-K (filed 2024-01-31).
- Until then the anchor (from diluted shares, 2022-12-31) has no revenue at its date.
- This is a **coverage limitation of the approved concept family**, not a timing defect. Adding a tax-inclusive concept is a revenue-definition decision.

## 5. What reflects limited source coverage, and what does not

**Coverage (with a definition decision attached):**
- ND2 (AAPL, HD, DOW, HON's 12 rows, JPM's debt);
- ND5's TRV cash;
- RV2 (DOW).

**Not coverage:**
- ND1: scope, and probably rounding;
- ND3: representation and presentation;
- ND4: overlap and precision;
- RV1: definition;
- JPM and TRV applicability.

**Bounded conclusion.** Within the retrieved passages, each examined difference is explained as follows:
- **different line items or scope:** HON and WMT revenue (quoted), and UNH (quoted in part, significance unresolved);
- **a figure overlapping the face lines:** JNJ (inferred from labels and sums);
- **a rounded narrative figure:** MRK (hypothesis).

None of the retrieved passages describes a restatement or an error correction, but this investigation did not search for one. Differences at anchors whose filings were not retrieved (CAPTURED_FACT_PATTERN_ONLY rows) are **not characterised**. Genuine same-quantity disagreement there is neither found nor excluded.

## 6. Ordinary defects versus proposed changes

**One ordinary implementation defect was found in Revision 2** (`contract_simulation.json`, synthetic cases C05–C07 and C09, and the real-data layouts). The S0b-5 docstring says the net-debt derivation "depends on what is recorded, never on which run happened to see each component first". Production does otherwise:
- it derives only from the current run's responses;
- it treats any existing NET_DEBT id as an identical replay without checking inputs or value;
- it does not persist an inconsistent duplicate.

The same evidence therefore yields 700, 600 or nothing depending on how ingestion was split. On #24's data, splitting ingestion changes statuses: 22/198/27 in one run, 33/175/39 with the combined total first, and 22/175/50 with components first. The defect is recorded, not fixed. Its proposed repair (P0) and the consumer rule that makes consumption order-independent (C1) are in RFC Revision 2.

**The approved R1 rule is applied as written, but its premise fails for these filers** (ND1). The engine reports SOLVED on HON figures that omit a face debt line (7 rows), and on one UNH figure of unresolved scope. Changing that rule is a **normalization-rule change**. It is proposed in `docs/METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md`, with the exact rule, alternatives, acceptance cases and the authorization still needed. Everything else is a definition, source or scope decision (§8).

## 7. Unimplemented counterfactuals

### 7.1 Revision 1: RFC candidate P-D (N1 alone; preserved as recorded)

**UNIMPLEMENTED. Simulated in the diagnostic only.**

**Rule simulated:** a combined total is a standalone representation only when the same filing reports no other captured debt component for that date.

**Method:** the simulation hides exactly the NET_DEBT observations that P-D would not derive (HON 4, UNH 24), then reruns the unchanged engine. A control run with nothing hidden reproduces the baseline on all 247 rows.

| | Baseline | P-D |
|---|---|---|
| CONFLICTING_EVIDENCE | 22 | 19 |
| INSUFFICIENT_EVIDENCE | 198 | 206 |
| SOLVED | 27 | 22 |

**Row changes:**
- HON: 7 rows SOLVED → INSUFFICIENT (net debt missing);
- UNH 2022-04-01: SOLVED → INSUFFICIENT;
- UNH 2022-07-01, 2022-10-01 and 2023-01-01: CONFLICTING → SOLVED.

**P-D removes a cross-filing conflict.** Revision 1 expected 22/206/19 for "N1 + N1b". That figure was **an expectation only, never measured**, and Revision 2 withdraws N1 (it relied on captured absence).

### 7.2 Revision 2: the revised contract, measured (part D; UNIMPLEMENTED reference model)

**Controls:** part C's N1-only counterfactual reproduces exactly, and the CURRENT policy reproduces the real engine on all 247 rows in each layout.

| Policy | One run | Combined first | Components first |
|---|---|---|---|
| Real engine (today) | 22/198/27 | 33/175/39 | 22/175/50 |
| N1′ only (equals fresh-store reconstruction in a one-run store) | 19/206/22 | 19/206/22 | 19/183/45 |
| N1′ + C1 (consumer validation) | 19/206/22 | 19/206/22 | 19/206/22 |
| N1′ + C1 + N1b guard | **19/220/8** | **19/220/8** | **19/220/8** |

Statuses are CONFLICTING / INSUFFICIENT / SOLVED.

**What the measurements show:**
- **Fresh-store reconstruction alone is not enough.** In the components-first layout, R2 derivations made before the combined total arrived survive (45 SOLVED).
- **Consumer validation (C1)** makes the outcome independent of ingestion layout, **for the evidence these stores actually persist**. All three layouts persist the same component observations. Values a producer never persists (C09) are outside the claim.
- **The N1b guard** turns UNH's 3 cross-filing conflicts and its 11 rows resolved through 10-Q face lines into INSUFFICIENT, because a disagreeing 10-K combined total is visible at the anchor. It also turns WMT's net debt INSUFFICIENT on 14 rows; WMT's status is unchanged because of revenue.
- **What remains SOLVED:** MCD's 8 rows.

The 17 synthetic cases, covering both point-in-time modes, all behave as the RFC states. One is a limitation that needs N2: a cross-run inconsistent duplicate (C09) stays invisible to any consumer rule.

### 7.3 Revision 3: two corrections to the reference model, measured (part E; UNIMPLEMENTED)

**Defect 1: precedence.**
- **What went wrong.** Revision 2 applied the guard before checking surviving values. Two valid R2 derivations, 600 and 700 (cash 200 each), plus a third filing's combined total of 850 without cash, returned INSUFFICIENT. The engine itself reports VALUE_CONFLICT.
- **Correction.** Revision 3 evaluates every condition. A net-debt value conflict or a same-concept cash conflict yields CONFLICTING_EVIDENCE, and the guard is reported alongside it.
- **Cases.** The owner case is A1. Coexistence cases cover:
  - value + cash + guard (A2);
  - cash + guard (A3);
  - value + guard, with one candidate reconciled (A4);
  - guard only (A5);
  - value only (A6);
  - cash only (A7).

**Defect 2: binding and roles.**
- **What went wrong.** Revision 2 resolved 600 from DERIVED components with `source_id=None`, and from FACT components on a non-SEC document.
- **Correction.** Revision 3 requires FACT inputs, a verified, visible SEC filing document, the right company and date, finite values, exact representation roles with one cash input, and one filing. The surrounding evidence is restricted to the same eligibility.
- **Cases:** B1–B9.

**Other producers.**
- A FACT NET_DEBT, or a DERIVED NET_DEBT with no component inputs, now passes through unchanged, as today (B10, B11). It still takes part in value conflicts (B12).
- Revision 2 had restricted these implicitly.

**Re-measured.**
- The three layouts were rerun without assuming Revision 2's figures. Every policy gives the same counts as Revision 2, and **no row differs**, because neither defect shape occurs in the real stores.
- **Controls.** CURRENT reproduces the real engine on all 247 rows per layout. Every synthetic RESEARCH_AS_OF state agrees with the engine's own net-debt resolution; operational states have no engine path.
- Revision 2's 17 cases keep their outcomes.

### 7.4 Revision 4: final resolution is the engine's own (part F; UNIMPLEMENTED)

**The mismatch.** The owner reproduced it: the real engine refuses a visible FACT NET_DEBT of NaN as NON_NUMERIC, while Revision 3's CURRENT and FULL models reported it as RESOLVED. Revision 3 also:
- reported RESOLVED for +inf, −inf, None, strings, bool and tuples;
- crashed on a mapping value;
- resolved two NaN claims that the engine treats as a VALUE_CONFLICT.

**The correction:**
- Surviving candidates go to the engine's own `_resolve_group` in the repository's read order, so conflict precedence, numeric validation and representative selection are the engine's. They are not re-modelled.
- Out-of-scope producers stay exempt from C1 and N1b and keep every existing engine check.
- A candidate whose value fails the engine's numeric check is never removed by C1. It is retained, with its C1 finding recorded, so no invalid claim is discarded while another value is substituted.
- Reads keep the shared point-in-time revision resolver; no new preference among independent claims is introduced.
- Explicit overrides keep their validation: a non-finite override is rejected.

**Controls** (every mismatch fails the run; none occurred):
- CURRENT equals the engine in reason and resolved value on V01–V22, on all earlier synthetic RESEARCH_AS_OF states, and on all 741 real rows.
- FULL equals the engine whenever every candidate is out of scope.

**Real data.** The counts and attribution are identical to Revision 3 in every layout: CURRENT 22/198/27, N1′ + C1 19/206/22, and the full contract 19/220/8 in one run. The real stores hold no non-numeric NET_DEBT.

**One owner-visible consequence remains** (RFC §9 decision 6). C1 can exclude a candidate that has a finite value but fails the contract. That removes a disagreement the engine reports today: V21, and UNH's 3 rows under N1′ + C1 without the guard.

### 7.5 Revision 5: decision 6 measured (part G; UNIMPLEMENTED)

Two treatments of a candidate that C1 excludes while its value is finite (RFC §3.5):
- **EXCLUDE (Revision 4):** the candidate is removed from the evaluation.
- **COMPARISON_ONLY:** the candidate stays a comparison-only claim:
  - the engine's own comparison runs over every visible candidate, so a disagreement is reported as CONFLICTING_EVIDENCE;
  - the value comes only from permitted candidates, through the engine's `_resolve_group`;
  - an excluded claim never supplies the value, establishes agreement, or becomes the representative;
  - excluded claims alone give INSUFFICIENT_EVIDENCE.

**Synthetic cases D1–D12** cover the owner's six outcomes, V21, invalid values, guard plus conflict, and both temporal boundaries. All are as stated, and CURRENT matches the engine on every RESEARCH_AS_OF state.

**Real data (CONFLICTING / INSUFFICIENT / SOLVED).** CURRENT matches the engine on all 741 rows.

| Policy and treatment | One run | Combined first | Components first |
|---|---|---|---|
| N1′ + C1 + N1b, EXCLUDE | 19/220/8 | 19/220/8 | 19/220/8 |
| N1′ + C1 + N1b, COMPARISON_ONLY | 22/217/8 | 33/206/8 | 22/217/8 |
| N1′ + C1, EXCLUDE | 19/206/22 | 19/206/22 | 19/206/22 |
| N1′ + C1, COMPARISON_ONLY | 22/206/19 | 33/206/8 | 22/206/19 |

**What the measurements show:**
- **UNH's three rows** are CONFLICTING under COMPARISON_ONLY in every layout. Under EXCLUDE they are SOLVED without the guard and INSUFFICIENT with it.
- **COMPARISON_ONLY is not layout-independent.** Its outcome depends on which derivations the producer previously stored:
  - **Combined first:** stored R1-only derivations (UNH's 10-K totals for 2022–2025, WMT's 10-Q totals) become claims that conflict. That gives 11 UNH rows CONFLICTING instead of SOLVED (no guard) or INSUFFICIENT (guard), and 14 WMT rows whose status is unchanged.
  - **Components first:** stale R2 derivations change only the INSUFFICIENT reason.
- **With the guard,** the SOLVED rows (MCD's 8) are identical in every layout; only the refusal type differs.
- **This is persisted history, not C09.** C09 is a value that is never persisted.

**Recommendation (RFC §10).** COMPARISON_ONLY together with the guard:
- no disagreement is removed;
- the usable set is independent of ingestion history in this sample;
- the refusal type depends on stored derivations.

COMPARISON_ONLY without the guard is not recommended. EXCLUDE with the guard is the alternative if you prefer a refusal type that is independent of history.

## 8. Decisions needed (none is taken here)

1. **ND1:** the six decisions in RFC Revision 5 §9:
   - N1′, R1 used only with a same-filing consistency check;
   - C1's input contract, with the binding choice kept separate (the verified document reference, or a typed accession field);
   - the N1b guard with Revision 3's precedence, or no guard;
   - P0 as a repair (implementation pending), and whether N2 is authorized;
   - confirming that out-of-scope producers and overrides stay unchanged;
   - decision 6: EXCLUDE or COMPARISON_ONLY. The recommendation is COMPARISON_ONLY with the guard (§7.5).

   This is the recommended next slice. It unblocks nothing; it removes results that rest on R1-only figures and stale derivations.
2. **Debt definition (ND2):**
   - whether commercial paper enters a representation, and as which member;
   - whether net debt includes finance-lease obligations, given that R2's `DebtCurrent` already includes them by definition.
3. **Representations without a short-term line (ND3):** whether to authorize a presentation-level source (statement or linkbase data) that can establish that the face has no other debt line. Without one, no rule can accept AMGN, SMG or MCD safely.
4. **Precision (ND4, MRK):** whether to authorize a `decimals`-aware source, or keep exact agreement.
5. **Financial institutions (ND5):** whether net debt and the reverse DCF apply to banks and insurers at all (K10/Q4).
6. **Revenue (RV1, RV2):** which line is "revenue" when a filer presents net sales and total revenues, and whether tax-inclusive revenue concepts join the family.
7. **Reporting:** whether the engine should record every failing input, not only the displayed one. This changes what a human sees, so it needs authorization.

## 9. Unresolved questions

- **UNH's "other financing obligations":** what they are, and whether they belong in net debt. The face includes them.
- **MRK's rounding:** the narrative sentence was not retrieved.
- **JNJ:** no explicit statement was retrieved that "Loans and notes payable" includes the current portion.
- **MCD:** no explicit statement was retrieved that the long-term line includes all commercial paper and current maturities.
- **Earlier anchors:** these are assigned by captured-fact pattern only.
- **Resolved rows:** whether the net debt on currently resolved rows (MCD, UNH via R2, WMT via R3) has a consistent lease scope across filers.

## 10. Revision 2 changes (owner review, 2026-10-12 UTC)

Revision 1's text is at `4bd526d`. Its evidence outputs (`baseline_inventory.json`, `fetch_manifest.json`, `filing_evidence.json`) are unchanged. Part D is appended.

1. **"Understated" is replaced.** The report now describes demonstrated differences from the face-statement debt lines, without claiming that an approved definition settles every component.
2. **HON and UNH are separated.**
   - HON's evidence is quoted.
   - UNH's note is quoted, but the significance of its "other financing obligations" is unresolved.
3. **The blanket statements are bounded.** "No finding is a genuine disagreement … No restatement is asserted" is replaced by a conclusion bounded by the retrieved passages (§5).
4. **Every assigned row carries its evidence basis** (quoted at this anchor, or captured-fact pattern only).
5. **One ordinary implementation defect is recorded:** S0b-5's order dependence (§6). Revision 1 said none was found.
6. **Revision 1's expected 22/206/19 is labelled as never measured.** The revised contract's measured results are added (§7.2).

## 11. Revision 3 changes (owner review of Revision 2, 2026-10-12 UTC)

Revision 2's text is at `9d006a0`. Its script and output (`contract_simulation.py` / `.json`) are unchanged. Part E is appended.

1. **Guard precedence corrected.** A net-debt value conflict, or a same-concept cash conflict, is never downgraded by the guard (§7.3; RFC §3.4).
2. **Supported derivation scope and eligibility defined.**
   - Inputs must be FACT observations bound to a verified, visible SEC filing document, with the right company and date, finite values and exact roles.
   - Ineligible observations cannot supply agreement.
   - This is kept separate from the pending choice between the document reference and a typed accession field.
3. **Other producers and overrides** are stated as unchanged, not implicitly restricted.
4. **Layout independence** is claimed only for the tested evidence that is persisted. C09 is kept as an explicit limitation until N2.
5. **Same-filing agreement** is described as a consistency check, not independent corroboration.
6. **Real-data counts were re-measured, not assumed.** They are identical to Revision 2's (19/220/8 for the full contract in every layout).

## 12. Revision 4 changes (owner review of Revision 3, 2026-10-12 UTC)

Revision 3's text is at `ff40a99`. Its script and output (`contract_simulation_r3.py` / `.json`) are unchanged. Part F is appended.

1. **Final resolution uses the engine's own `_resolve_group`.** This corrects the NaN mismatch, and the other invalid-value and representative cases, for both CURRENT and FULL.
2. **Out-of-scope producers keep every existing engine check.** They remain exempt from C1 and N1b.
3. **C1 never removes an invalid-valued candidate.** The engine's checks decide, so nothing is substituted.
4. **Reads keep the shared point-in-time revision resolver.** No new preference among independent claims; explicit overrides keep their validation.
5. **Engine controls now compare refusal reasons and resolved values.** They cover synthetic and real rows, and any mismatch fails the diagnostic.
6. **Real-data counts re-measured:** unchanged.
7. **New decision 6:** whether C1 exclusion of a finite-valued candidate may remove a disagreement.

## 13. Revision 5 changes (owner review of Revision 4, 2026-10-12 UTC)

Revision 4's text is at `8778d64`. Its script and output are unchanged. Part G is appended.

1. **Decision 6 is measured.** COMPARISON_ONLY is defined and compared with EXCLUDE across all three layouts, with engine controls (§7.5).
2. **The RFC's precedence table** now distinguishes VALUE_CONFLICT from NON_NUMERIC explicitly.
3. **The RFC's "there is no revision resolution" is removed.** Reads keep the shared point-in-time revision resolver, with no added preference among independent claims.
4. **A recommendation is stated** (RFC §10). No implementation is requested or authorized.
