# Review 3: the passes after Review 2, and the candidates page (commit b13285c)

Independent review, 2026-11-11. Frozen copy `review3/tree/`. Stage 1 (blind) is `review3/stage1.md`; Stage 2 is `review3/stage2.md`; my scripts are in `review3/scripts/`.

## Verdict

| Use | Fit? |
|---|---|
| Deciding what to research further | **Yes, with the corrections below.** The two survivors' numbers reproduce exactly from raw data, and the AECOM correction is right |
| Deciding what to buy | **No.** The page says so itself, and that is correct. The stress tests are generic arithmetic on equity cash flow, and the company-specific risks are not modelled |

**No CRITICAL finding.** Adobe and GoDaddy are the only two companies that pass both stress tests on current figures, under the rule as written. Nothing I found changes that.

Four MAJOR findings are wrong or incomplete statements the owner was shown. Two concern the survivors' cards.

## Findings

### CRITICAL

None.

### MAJOR

**M1. Adobe is labelled "Net cash"; it has net debt of about $0.7B.**
- Where: `sixq3.py:329-331` (rule F6 takes `LongTermDebt` alone when it is tagged); shown at `cand/cand_page.py:307`.
- Evidence: at 2026-08-28 Adobe tags `LongTermDebt` $4,766M **and** `DebtCurrent` $1,597M. A year-end check shows the first is the non-current part: 2025-11-28 was $6,210M with `DebtCurrent` zero; 2026-02-27 was $5,379M plus $849M current. The 10-Q gives the senior notes' fair value as $6.03B.
- Recomputation: cash 4,359 + short-term investments 1,280 − debt 6,363 = **−$724M**. Stored: +$873M.
- Effect: the SQ-3 label would be "Manageable debt" (interest cover 35×). Adobe stays a survivor. The size is under 1% of market value, but the page states the wrong sign for one of two survivors.
- Scope: I swept all 126 companies. Four others have the same tagging pattern (MU, NRG, PTC, QCOM); none changes label. Not in `OPEN_DEFECTS.md`.

**M2. The page says GoDaddy had "no spare cash" in 2020, 2021 and 2022. It had $507M, $570M and $656M.**
- Where: `cand/cand_page.py:349`. It prints "no spare cash" whenever the multiple is empty. For GoDaddy the multiple is empty because the diluted share count is not tagged for those years (`vh1_output.json`: `owner_cash_per_share: null`).
- Recomputation (OCF − capex − SBC, 10-K values): 2020 $506.6M; 2021 $570.3M; 2022 $655.6M.
- `VH1_RESULTS.md` words it correctly ("earlier years: no per-share history"). Only the page is wrong.
- Effect: none on the survivor result. It misstates a survivor's history, and makes the "past range 9×–27×" rest on three years without saying so in the table.

**M3. The "13 lopsided" list is incomplete on current figures. GE Vernova qualifies under the page's own rule, and Cummins sits on the line.**
- Where: `cand/cand_page.py:200` ("Across everything screened so far, 13 companies…"); `tf1/TF1_RESULTS.md` ("Net effect on the candidates list. None"); `OPEN_DEFECTS.md` D10.
- Evidence: 17 of the 19 stale-figure companies are still on fiscal-year figures after TF-1. The author's own `ttm_sweep.json` shows 12-month owner cash of $16,858M for GEV (stored $3,453M) and $3,369M for CMI (stored $2,293M). Stale figures were corrected for AECOM, where the correction removed a company, and not checked for companies it might add.
- Recomputation with the stored market values and the repository's `solve_r`:

  | Company | 12-month owner cash | Q1 (strict) | Bear | Bull | Lopsided by rule? | S2 |
  |---|---|---|---|---|---|---|
  | GEV | $16,858M (OCF 19,216 − capex 2,101 − SBC 257, SBC at fiscal 2025) | common growth | +4.9% | +22.7% | yes | not computable (under three years of history) |
  | CMI | $3,369M (SBC at fiscal 2025) | common growth | +0.01% | +18.2% | on the line | −7.9% |

- Neither is a survivor, so the survivor list stands. GEV's cash is dominated by customer deposits: contract liabilities rose $19.5B in nine months, more than its operating cash flow. It would sit beside Comfort Systems, not beside Adobe.
- The other 15 are not lopsided on my 12-month figures (`scripts/stale17.py`). Those figures are best-effort: where the 10-Q uses a different concept I bridged it, which the frozen rules do not allow.

**M4. The SQ-4 proposal's expected effect for D1 is wrong for four named companies.**
- Where: `proposals/SQ4_DEFECT_FIXES.md`, D1 row: "CEG, TT, JCI and WMB: cash is read".
- Evidence: in companyfacts on disk, the latest 10-Q of CEG (filed 2026-11-09), JCI (2026-07-29) and WMB (2026-11-02) has **no facts at all**. A ±14-day date match cannot read what is not there. TT's latest 10-Q does have facts, but it tags cash only as `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations`, which neither cash concept in rule F6 covers.
- This is a factual error in the proposal only. I make no judgment on approval.

### MINOR

| # | Where | Finding |
|---|---|---|
| m1 | `cand_page.py:281` | "Hosting and data-centre costs account for a rising share of the increase". The points rise (14, 16, 22) but the totals are 10%, 16%, 24%, so the share falls: 140%, 100%, 92%. What rises is the growth of subscription costs itself: +24% in the latest quarter, against +14% subscription revenue |
| m2 | `cand_page.py:405` | "including Semrush" is attached to Adobe's 10.2% ARR target. The release never mentions Semrush. It is a fair inference from the 10-Q but is not marked as one |
| m3 | `cand_page.py:221` | "every figure checked word for word". `dd1_check.py:24` and `gd1_check.py:17` check that listed number strings sit inside the quote. They do not check the structured values the page prints. I checked all 26 records by hand and found no mismatch |
| m4 | `cand_page.py:130-131, 202` | AECOM's 12-month bear is given as −12.7%. That uses the year-old share count ($9.42B). On the latest count (128.6M, $9.08B) it is −12.3%. The card header also shows $9.4B |
| m5 | `cand_page.py:121` | AECOM's row in the side-by-side table still shows +2.8% and +2.4% with no marker in those cells |
| m6 | `cand_page.py:235` | "purchase between 2025-10-01 and 2026-09-30". The window is by filing date. Three rows are older trades: CDNS 2025-03-28, FTNT 2023-12-15, NVT 2025-08-13 |
| m7 | `bk1.py:141`, `bk1_gap.py:26`, `cand_page.py:166` | Only form type "4" is counted after the window. AECOM has a Form 3 after 2026-09-30, so "no newer insider filings" is loose. GoDaddy has five Forms 144 (notices of intended sales), not read |
| m8 | `bs1/BS1_RESULTS.md` | Still says AECOM "is the only company positive in both tests", with no pointer to the correction. `uw2/UW2_RESULTS.md` still shows live-price figures |
| m9 | `uw2/uw2_checks.py:48` | `dt.date.today()` makes C1 depend on the run date |
| m10 | `OPEN_DEFECTS.md` D5 | "immaterial for the 13 lopsided companies". SW-1 tested 2 of 13; for the other 11 `SW1_RESULTS.md` says it is "not determined". (GoDaddy tags $14M of capitalised software under another concept, which is small.) |
| m11 | `vh1/vh1.py:68` | The price is the close on the filing day. A 10-K filed after the close was not public at that price. GoDaddy 2026-02-25: 79.12 that day (8.8×), 86.20 next day (9.6×). This moves the bottom of GoDaddy's "past range" |
| m12 | `cand/recheck_survivors.py:1` | "Independent-code recheck" is the same author's second implementation. It is labelled post hoc, and its numbers match mine |
| m13 | `cand/debt_check.json` → page | IES Holdings: debt dated 2026-03 beside cash dated 2026-06 |
| m14 | `snapshots/candidates_2026-11-10.json` | "filings as fetched on 2026-11-10": several manifest entries are 2026-11-11 UTC (the insider files at 07:01Z). No filing dated after 2026-11-10 was used |

**Addendum, found during Part 2 (2026-11-11).**

| # | Where | Finding |
|---|---|---|
| m15 | `tf1/tf1.py:28-46`; `tf1/TF1_RESULTS.md` (FTNT row) | Fortinet's 12-month owner cash of $3,244M pairs a 2026 capex figure ($95.8M) with a 2025 figure from a different filing ($322.0M) under a concept whose meaning changed. On the pair its latest 10-Q gives, capex is $255.6M and owner cash $3,127M; bear −5.4%, not −5.0%. Still not lopsided. Detail in `REVIEW_3_SQ4.md`, M1 |

## Priority items

1. **Survivors.** True as stated. Every input and result reproduces from raw data to the last digit.
2. **AECOM.** Correct. The cause is as claimed (`sixq3.py:182,196`: the lookup needs the fact's end date to equal the report date). Owner cash $161.6M; bear −12.3% to −12.7% depending on share count. Its debt label "Unknown" has the same cause.
3. **Insider claims.** All four correct, from the data sets and from the 11 gap XML files.
4. **GD-1 and DD-1.** All 26 quotes are verbatim; the figures and the ex-Semrush arithmetic are right (see m1–m3).
5. **VH-1.** Multiples reproduce (see M2, m11).

## Stage 1 against the stored numbers

| Item | Mine | Stored | Note |
|---|---|---|---|
| ADBE TTM revenue / OCF / capex / SBC ($M) | 25,970 / 10,806 / 214 / 2,071 | same | |
| ADBE TTM owner cash | 8,521.0 | 8,521.0 | |
| ADBE fiscal 2023 / 2024 / 2025 owner cash | 5,224 / 6,040 / 7,910 | same | |
| ADBE diluted shares; market value | 395.5M; $93,615M | 395.5M; $93,614.8M | cover page 389.2M |
| ADBE bear / from 3-year mean / break-even | +7.37% / +3.23% / −9.27% | same | |
| GDDY TTM revenue / OCF / capex / SBC | 5,180.6 / 1,772.3 / 28.5 / 289.6 | same | |
| GDDY TTM owner cash | 1,454.2 | 1,454.2 | |
| GDDY fiscal 2023 / 2024 / 2025 owner cash | 709.3 / 961.2 / 1,257.7 | same | |
| GDDY diluted shares; market value | 125.696M; $14,220M | same | cover page 121.3M |
| GDDY bear / from 3-year mean / break-even | +9.17% / +3.31% / −10.69% | same | |
| ACM TTM revenue / OCF / capex / SBC | 15,393.5 / 365.4 / 161.9 / 41.9 | 16,139.6 / 821.6 / 136.7 / 61.4 | stored is fiscal 2025 (D10) |
| ACM TTM owner cash | 161.6 | 623.5; recheck 161.6 | |
| ACM fiscal 2023 / 2024 / 2025 owner cash | 544.5 / 646.4 / 623.5 | same | |
| ACM diluted shares; market value | 128.564M; $9,080M | 133.311M; $9,416M | stored count is a year old |
| ACM bear / from 3-year mean / break-even | −12.3% / +2.9% / +9.6% | page: −12.7% recheck; stored +2.8% / +2.4% / −5.5% | |
| TTD purchases | $148.10M, 6.0M sh, $23.49–25.08, 2–4 Mar 2026, CEO | same | |
| UBER purchases | $16.91M; CEO $10.005M on 2026-09-10 | same | |
| ADBE purchases | $1.945M, one director, 2026-06-25 | same | |
| GDDY purchases | none; none in the 4 later Forms 4 | same | |

VH-1, recomputed:

| | Today | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| ADBE (also 2020: 50.6×, 2021: 41.4×, 2022: 27.2×) | 11.0× | 52.4× | 30.4× | 16.4× |
| GDDY | 9.8× | 24.4× | 26.7× | 8.8× (9.6× next day) |

All equal the stored values.

## Methodology observations (not findings)

- **GoDaddy pays almost no cash tax.** $16M paid in 2025 on $1,020M of pre-tax income; $2.43B of federal loss carry-forwards remain. Charging 21% of pre-tax income instead: 12-month owner cash about $1,256M (bear +6.9%, not +9.2%) and three-year mean about $838M (S2 +1.3%, not +3.3%). GoDaddy still passes, with a thin margin: S2 turns negative below a mean of $760M. The C2 check shows operating cash at 1.83× net income for 2025; `UW2_RESULTS.md` comments on Intuit's 1.94× and not on this.
- **Adobe's own target implies further slowing.** 10.2% growth on $25.20B is $27.77B. Less the same $480M, that is about 8.3% ex-Semrush, against 10.5% and 9.2% in the last two quarters. It also implies about $0.27B of new ARR in the fourth quarter, against $0.46B a year earlier. Same assumption as the page's arithmetic; my calculation, not the company's statement.
- **Market value ignores debt.** GoDaddy's net debt is $2.65B, 19% of its market value. The cash flows are after interest, so this is a consistent equity view, but the bear case assumes that debt can always be refinanced.
- **Both survivors bought back more than they earned.** Adobe $9.3B against $8.5B owner cash; GoDaddy $1.52B against $1.45B.
- **S2 margins.** Adobe's S2 turns negative below a three-year mean of $5.0B (actual $6.4B); GoDaddy's below $0.76B (actual $0.98B).
- **VH-1 basis.** "Today" uses 12-month cash and the latest quarter's share count; the past uses fiscal-year cash and that year's average count. With steady buybacks the past multiples are overstated by a few percent.
- **Freeze timing.** Plan commits precede the first fetch in every pass I checked, by 2 to 200 seconds. Result commits follow within 40 seconds to 3 minutes. For passes with no new data (UW-2, SW-1, TF-1 screen) "before computing" cannot be verified from the record.
- **"Screened" means 126 companies** (AI set, blind spots, ServiceTitan), not the brief's wider universe.

## What I could not check, and departures from the brief

- Whether the SEC and Yahoo files match the real sources (no network). I treated them as given.
- Push times on GitHub; only local commit times.
- The 85-document textify comparison in full: I reran 14 survivor documents and a 300,000-string random test. Generac's 10-K was never compared by anyone, because the old pattern does not finish.
- Passes outside the two survivors and AECOM were checked for logic and spot values, not recomputed company by company.
- Phase 0 §11 (the delegation the plans cite) was not read.
- `docs/ENGINE_SPEC.md` and `IMPLEMENTATION_PLAN.md` were not read in full; nothing was implemented.
- **Departures:** (1) I ran read-only `git log` on `/Users/sam/investment-engine` to get commit times, since `tree/` has no git data. (2) I imported the repository's `sixq`, `dd1`, `gd1` and `textify` modules read-only for Stage 2 checks; no file in `tree/` was written. (3) `scripts/stale17.py` bridges 10-K and 10-Q concepts, which the frozen SQ-3 rules do not permit; its results are my sensitivity, not a rerun of the rules.

## Conflict reported, not resolved

Rule F6 as frozen ("First group that yields a value: LongTermDebt") and Adobe's tagging disagree about what total debt is (M1). The code follows the rule. I have not proposed a rule.
