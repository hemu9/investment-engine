# BABA-1: underwriting Alibaba (BABA) (frozen before any new data)

**Status: frozen when first pushed**, before any BABA-1 request and before any Alibaba figure is computed.

**Authority.** On 2026-11-17 the owner wrote "let's underwrite alibaba". The rules are Claude's (Phase 0 §11), following BIDU-1 (`bidu/BIDU_PLAN.md`), the precedent for a 20-F filer reporting in RMB. `SHADOW_ONLY`. This is not a buy or sell call, and not a validation classification.

**What was looked at before freezing:** only the structure of Alibaba's submissions and companyfacts members in the 2026-11-16 bulk archives, read in memory: forms, concept names, units and filing sizes. No Alibaba figure was computed.
- **Latest annual report:** 20-F for FY2026 (year to **2026-03-31**), accession 0001193125-26-231755, filed 2026-05-20.
- **Units:** us-gaap facts mostly in **CNY**; that 20-F also has a USD revenue fact (convenience translation).
- **Tagged:**
  - revenue (`Revenues`);
  - operating cash flow;
  - stock pay (`AllocatedShareBasedCompensationExpense`);
  - D&A;
  - diluted weighted-average shares;
  - `dei:EntityListingDepositoryReceiptRatio` and `dei:EntityCommonStockSharesOutstanding`.
- **Not tagged in us-gaap:** purchases of property and equipment (only `PaymentsToAcquireIntangibleAssets` is tagged), customer contract liabilities, and a convenience exchange rate.

## Method

The method is BIDU-1's: a manual computation with the framework's own functions and constants:
- `sixq.solve_r`, `solve_g`, `pv` and the base rates;
- UW-1 `SCEN`;
- UW-2 S1 and S2;
- UW-B's `price_requires` arithmetic and verdict wording.

### Departures, for Alibaba only

**A-A. Accounting gate.** As BIDU-1 D-A: the latest annual report is a 20-F with a us-gaap revenue fact. US GAAP use is quoted from the 20-F text.

**A-B. Currency.** One rate for every year: the US$ convenience rate stated in the FY2026 20-F text (quoted). It is cross-checked against that 20-F's CNY ÷ USD revenue pair, within 0.1%. The yuan's later moves are not modelled; the page shows price levels with a yuan 10% weaker and 10% stronger.

**A-C. Basis.** FY2026, the year to 2026-03-31.
- **Every figure for FY2024–FY2026 comes from the FY2026 20-F:** XBRL facts from its accession, and capex from its cash-flow statement. That keeps one document as the source.
- **S2** uses the mean of FY2024–FY2026.
- **The latest quarterly results release** (6-K exhibit) is context only, quoted word for word.

**A-D. Capex.** Capex is the sum, for each year, of the investing-activity lines in the 20-F's consolidated cash-flow statement whose label begins:
- "Purchase of property and equipment", or
- "Purchase of and deposits for land use rights", or
- "Purchase of land use rights" (wording as printed; each line quoted with its three year values).

This matches the framework's capex: property, plant and equipment plus other productive assets. Purchases of intangible assets are shown as context and not counted, because the framework counts only capitalised software among intangibles (FX-2 D5).

**Stops:**
- no line matches;
- a matched line's values can't be read for all three years.

**A-E. Shares and market value.** Market value = ADS close × ordinary shares ÷ the ADS ratio.
- **Ratio:** from `dei:EntityListingDepositoryReceiptRatio`, cross-checked with the 20-F text.
- **Shares:** the diluted weighted-average ordinary shares for the latest quarter in the latest results release, quoted verbatim. The fallback is the FY2026 tagged diluted count.
- **If the two differ by more than 5%,** the verdict is given on both.

**A-F. Net cash** (from the start this time, after BIDU-AM-2). Lines are taken from the latest release's balance sheet, both columns, each quoted:
- **Cash:** the lines labelled cash and cash equivalents, short-term investments and restricted cash (any wording beginning with those words).
- **Debt:** every liability line whose label contains "borrowings", "notes" or "bonds" (not "notes receivable").
- **Context:** non-current asset lines whose label contains "investment", at book.

The verdict does not credit cash or investments.

**A-G. Insiders.** Not applicable: foreign private issuers don't file Forms 3/4/5.

**A-H. Prepayments (D6).** Not tagged, so not applied, and this is stated on the page.

## Steps

1. FY2024–26 revenue, OCF, capex (A-D), stock pay, D&A, gross profit and operating income (where tagged), converted at A-B. **Strict owner cash** = OCF − capex − stock pay. Upkeep owner cash is shown for context.
2. Size class from FY2026 revenue (USD, deflated), as SQ-1 C-3.
3. Scenarios bear / base / bull, the lopsided test, S1 and S2, survives-stress, and price levels, all as in BIDU-1.
4. Net cash (A-F), and what the price requires.
5. The page in the BIDU-1 / UW-B style, with every departure in "Read with care". **Not covered:**
   - China-specific risks: VIE, regulation, US listing rules;
   - the value of the investment portfolio, including Ant Group;
   - competition.

## Data

Requests go through `sixq_fetch._get` (SEC cap 3,000 with 2,322 used; Yahoo cap 1,300):

| Data | Requests |
|---|---|
| Submissions and companyfacts, from the 2026-11-16 bulk archives (`bulk.extract`) | 0 |
| FY2026 20-F primary document | 1 SEC |
| **Results release:** 6-Ks filed since 2026-08-01 of 300 KB to 1 MB, newest first. For each, fetch the index, then the exhibit chosen by UW-B's `choose_exhibit`. Accept the first whose first 400 characters contain "Quarter" and "Results". At most 4 candidates | up to 8 SEC |
| **Results date (context):** the primary documents of the 6-Ks of 2026-11-06 and 2026-11-10 | 2 SEC |
| One Yahoo daily chart for BABA since 2019 | 1 Yahoo |

The SEC ceiling is 11.

## Stops

No page is published if:
- the rate cross-check fails;
- the ADS ratio or a share count can't be confirmed;
- any FY2026 owner-cash input is missing;
- no capex line matches A-D.

## Output

`baba/baba_fetch.py`, `baba/baba.py`, `baba/baba_output.json`, `baba/baba_page.py`, `baba/BABA_RESULTS.md`, and the page, linked in the catalog.

## Amendment BABA-AM-1 (2026-11-17, AFTER the data was fetched and read, BEFORE any owner-cash computation: post hoc, labelled)

**1. Capex line wording (A-D).** The plan's expected labels match no line in the consolidated cash-flow statement, which would stop the run.
- The statement's capex line is **"Acquisitions of: Land use rights, property and equipment"** (FY2024–26: RMB 32,087M / 85,972M / 126,063M).
- The only line matching the planned wording is in the non-GAAP free-cash-flow reconciliation: "Purchase of property and equipment (excluding land use rights and construction in progress relating to office campuses)". That is narrower: it excludes office-campus land and building.

**Change:** capex = the statement line above, quoted, which keeps A-D's stated intent (property, plant and equipment plus land use rights, from the cash-flow statement). The reconciliation line and Alibaba's own free cash flow are shown as context.

**2. Shares (A-E).** The June-quarter diluted count (19,324M) predates the **placing of 710,000,000 new shares on 26 August 2026**, shown in the Hong Kong "Next Day Disclosure Return" exhibit already fetched (6-K of 2026-08-26).
- **Change:** the verdict and market value are given on both counts: the plan's count, and the plan's count plus 710,000,000.
- **Primary:** the second, because those shares exist now.

**3. Context, display only.** The current asset line "Equity securities and other investments" falls in neither A-F group (not cash by the rule, and not non-current). It is shown on its own line and counted in no total.

No figure of owner cash, scenario or verdict had been computed when this amendment was written. The values seen were the capex line, Alibaba's own free cash flow (from the same reconciliation table), and the release's headline cash-flow sentences.
