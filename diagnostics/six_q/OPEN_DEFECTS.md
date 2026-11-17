# Known defects in the six-question code (as of 2026-11-10; SQ-4 status added)

Most of these were found while checking results. None of the frozen rules has been changed: each defect is handled by withholding or labelling, or by a check run after the fact, and recorded where it was found. Fixing them in a future version (for example an SQ-4) would need the owner's approval or new frozen rules.

| # | Defect | Effect | Where found | Status |
|---|---|---|---|---|
| D1 | The Q4 debt/cash lookup uses the filing's report date. Companies with 52/53-week quarters date their XBRL balances differently: ACM's 10-Q is reported 2026-07-03, its facts end 2026-06-30 | Cash reads as "not tagged", so debt is labelled Unknown even though both are tagged. ACM has about $2.7B of debt and $1.0B of cash | Candidates debt check (`cand/debt_check.py`) | **Open.** Facts shown after the fact on the candidates page |
| D2 | Rule F6 blocks the zero-debt inference whenever the last fiscal year shows any interest expense | Debt-free companies that repaid a loan mid-year show as Unknown (TTAN) | Review 2, F1 | **Open.** Conflict recorded, not resolved |
| D3 | No check on share-count scale | A share count 1,000× too small in the SEC data (NTNX) gives absurd valuations | BS1-AM-2 | **Open.** Swept with `share_scale_check.py`; only NTNX affected, withheld |
| D4 | UW-1's "signed future revenue" (RPO) takes the latest tagged value with no age limit | Values from 2018 (FIX) and 2023 (UBER) appear as current | BK-1 results | **Open.** The candidates page hides RPO older than 400 days |
| D5 | Owner cash leaves out capitalised software | Material for TTAN (5× capex); for the 13 lopsided companies only INTU and TTD tag it (immaterial); for the other 11 it is not determined | Review 2, F3; SW-1 | **Open.** Sensitivity shown (SW-1) |
| D6 | Owner cash includes working-capital swings, such as customer prepayments | FIX's and IESC's results lean on prepayment builds | UW-2 checks; BS-1 | **Open.** The C1 check is shown wherever stress tests run |
| D7 | `completed_close` falls back to the prior day when Yahoo's daily bar has a null close late in the evening | Prices one day stale | BS1-AM-1 | **Handled for BS-1** by the closing print in the price file's metadata |
| D8 | The text reader's table-border regex backtracked exponentially | The GNRC run hung for 85 minutes | BS-1 | **Fixed.** Identical output on 85 stored documents |
| D10 | When any one TTM item's year-to-date figure isn't found in the latest 10-Q, SQ-3 falls back to the last fiscal year for all items. This is by design and flagged in the output ("ttm_basis: FY0 (YTD missing …)"), but the pages did not show it. Causes include D1's date mismatch and a different capex concept in the 10-Q | 19 of 126 companies use stale fiscal-year figures: ANET, CEG, FTNT, GEV, LITE, PWR, SNPS, TT, ACM, AMKR, BWXT, CMI, FCX, FLEX, HWM, JCI, LEU, MLM, WMB (`ttm_sweep.py`). **AECOM looked like a survivor only on FY2025 figures.** On its latest 12 months (independent-code recheck), owner cash is about $162M, not $623M, and its bear case is about −12.7%, not +2.8% | Independent-code recheck (`cand/recheck_survivors.py`) | **Open.** All three screening pages now name the affected companies and show each candidate's figures basis. AECOM is no longer presented as a survivor |
| D9 | The DD-1 sentence splitter broke decimals and dropped long tables | Lost ARR growth figures; zero AECOM results | DD1-AM-2 | **Fixed** in DD-1 |

## Scope of D1/D2: every "Unknown" debt label, checked against tagged facts (`cand/debt_check_all.json`)

There are 16 Unknown labels, 8 in SQ-3 at the close and 8 in BS-1.

| Tagged facts | Companies |
|---|---|
| Large debt clearly tagged | CAT (about $30.7B long-term plus $5.5B short-term), WMB ($28.1B), CRWV ($24.9B), CEG (about $19.1B long-term plus $5.2B short-term), JCI (about $9.2B), TT ($4.6B), ACM ($2.7B), WDC (about $1.1B) |
| Little or none | IESC ($35M), SNDK ($0) |
| No standard debt concept tagged, so the label stands on the tags alone | EME, HUBS, MDB, RMBS, SHOP, TTD |

The SQ-3 Q4 labels are unchanged. These are facts for the reader.

## SQ-4 status (owner-approved fixes; `SQ4_RULES.md`, `SQ4_RESULTS.md`)

| # | Status |
|---|---|
| D1 | **Fixed in SQ-4** (date-aligned lookups) |
| D2 | **Fixed in SQ-4** (owner-approved rule change). TTAN now reads as zero debt |
| D3 | **Fixed in SQ-4** (owner-approved gate). NTNX is withheld at the screen |
| D4 | **Fixed in SQ-4** (owner-approved). Stale RPO is removed in `underwrite4` |
| D7 | **Fixed in SQ-4** (`price_for_run`) |
| D9 | **Fixed** (`textsplit.py`; DD-1 and GD-1 output byte-identical) |
| D10 | (a) The basis is shown on the pages. (b) **The bridge is in SQ-4** (owner-approved) and refuses mismatched concepts. 13 companies remain on fiscal-year figures, for the reasons in `SQ4_RESULTS.md` |
| **D11 (new)** | **SEC companyfacts can lag the submissions file:** the newest 10-Q (CEG, JCI, WMB) isn't in companyfacts yet, so those companies fall back to fiscal-year figures. **Open.** A fix would mean using the latest 10-Q present in companyfacts, which is a rule change needing the owner's approval |
| **D12 (new, CL-1)** | **Utilities' construction spending is missed.** AEP tags most of its capex as `PaymentsForConstructionInProcess`, which is not in the capex concepts, so its owner cash is overstated and it looks falsely green. **Open.** AEP is withheld on the CL-1 page; `cl1/construction_check.py` flags only AEP in the map. A fix (adding the concept to capex) would be a rule change needing the owner's approval |

## Found by review 3 (2026-11-11; `review/SQ_REVIEW_3*.md`)

| # | Defect | Status |
|---|---|---|
| D13 | The SQ-4 by-date fallback can pair a current year-to-date figure with a prior-year figure from a **different filing** whose line meant something else (FTNT capex) | **Open.** FTNT's owner cash is overstated by 3.6–6.6%; labels unchanged. A fix changes D1 and needs the owner's approval |
| D14 | The debt-like-balance scan in `sixq3.py` still needs exact dates, so after D1 a date-mismatched company with untagged debt could read "no debt evident" | **Open, latent:** no case today |
| D15 | Rule F6 takes `LongTermDebt` alone when it is tagged, even when `DebtCurrent` is tagged separately (ADBE, MU, NRG, PTC, QCOM) | **Open.** It changes ADBE's sign (net debt about $0.72B, not net cash). Rule conflict, not resolved; shown on the candidates page |
| D16 | The D2 zero-debt rule can be fooled by debt under a concept outside its list, such as `ConvertibleDebt` with zero interest paid | **Open, constructed case only.** Only TTAN passes D2 today, correctly |
| D17 | The D3 public-float fallback has no age limit and can wrongly withhold a company after a large price fall or with a very small float | **Open, constructed case only.** Only NTNX is gated today |

## Found while reading the AN-1 flagged filings (AN-2 Part R, 2026-11-11; `an2/AN2_R_RESULTS.md`)

These are post-hoc observations. No AN-1 rule is changed; a fix would be a rule change needing the owner's approval.

| # | Defect | Status |
|---|---|---|
| D18 | **B8 (heavy dilution) uses diluted weighted shares.** When a loss-making quarter a year ago is compared with a profitable quarter now, options, awards and convertibles enter the diluted count, so the flag can fire without many new shares. JFrog: diluted +10.4%, basic +5.5%. Penguin: diluted about +18%, basic about +6%. For dual-class companies (NuScale), Class B exchanges into Class A overstate the rise (+178% on Class A against about +54% combined) | **Open.** Three of the nine B8 flags among the 12 multi-flag companies are affected |
| D19 | **Numeric flags have no acquisition marker.** Three of the 12 multi-flag companies (Belden, Constellation, Dauch) were flagged because a large acquisition brought in receivables, inventory, debt and new shares. Their flags are true but explained by the deal | **Open.** A deal marker (for example, a business-combination fact in the period) would be a rule change |

## Found by review 4 (2026-11-12; `review/SQ_REVIEW_4.md`)

| # | Defect | Status |
|---|---|---|
| D20 | `bt1.tickers()` takes the first SEC ticker per company, which can be a note or preferred share (Sempra → SREA). It affects BT-1, IN-1 and EF-1 | **Open.** Effect measured as small: EF-1 RSP 28.8× → 27.3× without Sempra; IN-1 Part C unchanged in direction. A fix is a rule change |
| D21 | AN-1's `quarter_rev` (and `latest_instant`) take the first concept with any data, even years-old data. 17 B1–B4 flags rest on an old revenue quarter, 12 of them false; ADP's cash collapse is missed | **Open.** Marked on the page. "Corrected" sensitivity is in AN-2 Part T. A fix (AN1-AM-2) needs the owner's yes |
| D22 | AN1-AM-1, the date filter on number flags, was made after the output was seen and hides 38 flags, some of them recent and real | **Open: owner decision.** All 38 are listed on the page |

### Status after the owner's decisions of 2026-11-12

| # | Status |
|---|---|
| D20 | **Fixed by BT1-AM-3** (owner-approved). Preferreds and notes are skipped. Known gap: PartnerRe's PREJF, a preferred with a plain name, which affects IN-1 Part C only |
| D21 | **Fixed by AN1-AM-2** (owner-approved, revenue and balance-sheet lookups). 12 false flags removed; ADP B5 and Exxon B2 added |
| D22 | **Resolved: the owner approved keeping AN1-AM-1.** The hidden flags stay listed on the page |

## Found while building VM-1 (2026-11-13)

| # | Defect | Status |
|---|---|---|
| D23 | **BT-1's screen deflates revenue the wrong way.** `bt1.run_one` passes CPI(T) ÷ CPI(2015) (about 1.07) as the deflator, and `sixq3` multiplies revenue by it. So BT-1's size classes used revenue about 15% too high in 2015 dollars, where it should have been about 7% lower. `bt1.universe()` divides correctly | **Open.** It may move some BT-1 companies into a larger, slower-growing size class, which changes Q1 and Q6 and the scenarios. A fix and rerun of BT-1 needs the owner's yes. VM-1 uses the correct direction |

## Found in EX-1 (2026-11-13)

| # | Defect | Status |
|---|---|---|
| D24 | **A stock split after the latest filing halves (or multiplies) market value.** The screen takes shares from the latest cover page and the price from Yahoo. Yahoo's price is post-split; the cover count is not. IES Holdings split 2-for-1 on 2026-08-21/24, and SQ-4 and UW-B used its 2026-07-27 count of 20.2M against a post-split price. That gave a market value of $3.5B; the true figure is about $7.0B. The D3 share-scale check passed (ratio 1.01) because it compares against the same filing | **Open.** IES results in BS-1, CL-1 and UW-B on or after 2026-08-24 are affected. EX-1 recomputes IES with the 13D's count (UWB-AM-3). A general fix, adjusting cover counts for split events in the price data after the cover date, is a rule change needing the owner's yes |

### Status after FX-1 and FX-2 (2026-11-13)

| # | Status |
|---|---|
| D5, D6, D13, D14, D15, D16, D17 | **Fixed in the framework** (FX-2, `fx1/FX2_RESULTS.md`). Earlier outputs not rerun |
| D23 | **Fixed in code** (`bt1.run_one`). BT-1 not rerun, at the owner's request |
| D24 | **Fixed in the framework** (FX-1: clean splits after the share-count date restate the price per pre-split share). SQ-4 rerun (only IESC changed); cloud map republished; blind-spots note added |

| D25 | **VM-1's year-by-year revenue merge can mix a partial-line tag with full revenue** (Conagra: `Revenues` about $1.6B in 2012–2016 against about $8–9.5B under the later concept), producing impossible margins | **Open.** QR-1 guards against it (QR1-AM-2). VM-1 and the UW-B type view are unchanged; a fix is the owner's decision |

## Found in AR-1 (2026-11-14)

| # | Defect | Status |
|---|---|---|
| D26 | **A company that listed by merging with a SPAC can be evaluated on the shell's figures.** After a de-SPAC, the filer's CIK keeps the SPAC's 10-K and companyfacts history (trust income, no operating business) until the first post-merger 10-K. UW-B's refusals (§1) check only that the latest annual report is a 10-K, so it could price the operating company on the shell's numbers. Seen with Agility Robotics (former Churchill Capital Corp XI) | **Open.** AR-1 avoids it (path B). A guard (refuse when `formerNames` shows a name change after the latest 10-K, or an 8-K item 2.01 follows it) is a refusal rule and needs the owner's yes |

## Found in WL-1 (2026-11-15)

| # | Defect | Status |
|---|---|---|
| D26 (update) | Second live case: SharonAI (SHAZ), formerly Roth CH Holdings. UW-B ran to completion on figures spanning shell quarters, and its tagged cash ($1.86B) and convertible notes ($1.01B) don't fit the share count | **Open.** Withheld by hand (WL1-AM-1). The D26 guard still awaits the owner's yes |
| D27 | When owner cash is not positive, UW-B's headline reads "No, not at this price" and the catalog says "Not lopsided". The page body correctly says "It can't be priced on today's cash" (Alphabet on strict owner cash, ServiceTitan, SharonAI). A lower price would not make these pass | **Open: owner decision** (a labelling rule) |
| D28 | WL-1's eligibility rule treats every `FY0` basis as stale. Seven companies whose latest filing *is* the annual report have current figures (CSCO, INTU, JBL, MU, PANW, QCOM, ZS). Only INTU's place changes: a near miss at 11.9% | **Open: owner decision.** Applied as written; INTU will move to a 12-month basis after its next 10-Q anyway |
| D29 | `catalog.py link` accepted any key and URL. A shell loop wrote "TICKER ID_date.json" keys with empty artifact ids, so 8 pages from 2026-11-13 had no link in the catalog | **Fixed:** 16 keys repaired; `link` refuses a missing run file or a malformed URL |
| D30 | The tracked manifest (`manifest_sixq.json`) logs every request by URL, so routine fetches for a private watchlist would reveal it. `weekly.py` logs privately and counts both logs against the caps, but the research scripts count only the tracked log, so they undercount the caps by the private requests (18 so far) | **Open, small.** Fix: have `sixq_fetch._count` add the private count |

## EFF-1 (2026-11-16)

| # | Defect | Status |
|---|---|---|
| D26 (update) | A de-SPAC can be evaluated on shell figures | **Warned on every run** by `sanity.possible_despac`: a SPAC former name renamed after the latest 10-K, or merger filings or an 8-K item 2.01 within a filing history under 3 years. Withholding still awaits the owner's yes |
| D28 (update) | The FY0 basis is ambiguous | The `annual_basis_kind` flag labels it "current annual" or "fallback". The WL-1 rule is unchanged (owner decision pending) |
| D30 (update) | Tracked-manifest privacy, and an undercounted cap | The weekly check reads bulk archives in memory (not logged). The research scripts' undercount of the cap is still open |
| D31 | Intel's catalog link was stored under `INTC` instead of its run file | **Fixed.** `checks.py` now verifies every catalog link |

## FX-3 (2026-11-16, owner-approved fixes)

| # | Status |
|---|---|
| D25 | **Fixed** in `vm.metrics`: the history stops at a revenue-concept break (QR1-AM-2's rule) |
| D26 | **Fixed:** UW-B stops and WL-1 withholds on `sanity.possible_despac`, until a 10-K follows the merger |
| D27 | **Fixed:** "Can't be priced on today's cash" when strict owner cash is not positive; two pages republished |
| D28 | **Fixed** (WL1-AM-4): an FY0 basis is stale only when a 10-Q followed it. INTU is a near miss |
| D30 | **Fixed:** `sixq_fetch._count` includes the private log |

## NOW underwriting (2026-11-17)

| # | Defect | Status |
|---|---|---|
| D32 | **Debt counts commercial paper twice** when it is tagged both as `ShortTermBorrowings` and as `CommercialPaper` (SQ-3's Q4 adds both). ServiceNow at 2026-09-30: the balance sheet shows "Short-term debt, net" $2,086M and "Long-term debt, net" $5,438M ($7,524M in total). The screen took $9,624M, adding the $2,100M commercial-paper face value again. Net debt is about **$2.9B**, not $5.0B. The verdict is unaffected (debt feeds only the Q4 label). | **Open: owner decision** (the debt rule changes the Q4 label). Proposed fix: when both are tagged at the same date and within 2% of each other, count them once. The NOW page carries a hand-added correction |
| D33 | `prenote.py`'s "every gate passes at or below" uses S2 only and leaves out the D6 prepayment gate, which UW-B's `survives_stress` includes. ServiceNow: S2 level $32.23, but with D6 every gate passes only at or below **$21.06**. For NVDA, D6 did not bind, so its note is unaffected | **Open, small.** Fix: take the minimum over the lopsided, S2 and D6 levels (makes the note match UW-B's own definition) |
