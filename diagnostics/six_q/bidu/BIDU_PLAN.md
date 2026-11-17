# BIDU-1: underwriting Baidu (BIDU) (frozen before any new data)

**Status: frozen when first pushed**, before any BIDU-1 request and before any Baidu figure is computed.

**Authority.** On 2026-11-17 the owner wrote "let's underweite baidu" and asked how the current price looks. The rules are Claude's (Phase 0 §11), following CK-1 (Check Point, the precedent for a 20-F filer). `SHADOW_ONLY`. This is not a buy or sell call, and not a validation classification.

**What was looked at before freezing:** only the structure of Baidu's submissions and companyfacts members in the 2026-11-16 bulk archives, read in memory: forms, concept names and units. No Baidu figure was computed.
- Latest annual report: 20-F for FY2025 (year to 2025-12-31), accession 0001193125-26-109289, filed 2026-03-17.
- Facts: us-gaap, mostly in **CNY**, with a USD convenience translation for each 20-F's latest year only.
- No XBRL quarterly reports: results come by 6-K.
- No recent share counts in us-gaap: the diluted and basic share concepts end in 2010. Per-share figures sit in Baidu's own tags, which companyfacts leaves out.

## Why UW-B can't run unchanged

UW-B refuses 20-F filers (UWB_RULES 1). Baidu also needs three departures CK-1 did not: a currency, a share count from text, and an ADS ratio. Writing converted figures into a copy of companyfacts would make made-up records look like SEC data, so this is a **manual computation** (as NVDA and CB-1). It reuses the framework's own functions and constants unchanged:
- `sixq.solve_r`, `solve_g`, `pv`, `base_rates`, `size_class`, `distribution`, `percentile_growth`;
- UW-1 `SCEN`;
- UW-2's S1 and S2 definitions;
- the FX-2 D6 prepayment test;
- UW-B's `price_requires` arithmetic and `verdict` wording.

## Departures, for Baidu only

**D-A. Accounting gate.** The 10-K requirement is replaced by: the latest annual report is a 20-F whose accession has a us-gaap revenue fact. Baidu reports under US GAAP (stated in the 20-F, checked in the text and quoted on the page).

**D-B. Currency.** Every CNY figure is converted at **one rate**: the convenience rate tagged in the FY2025 20-F (`ForeignCurrencyExchangeRateTranslation1` from accession 0001193125-26-109289). The rate is cross-checked against that 20-F's own CNY ÷ USD revenue pair, which must agree within 0.1%.
- Every year is converted at the same rate (constant currency), so changes over time are the company's, not the currency's.
- **Context, not verdict:** the yuan's moves since 2025-12-31 are not modelled. The page shows how the price levels shift if the yuan is 10% weaker or stronger. Owner cash scales one for one, so the levels do too.

**D-C. Basis.** FY2025, the year to 2025-12-31. That basis is stated wherever its numbers appear. With no XBRL quarterlies, this is what the framework can use, and by the run date it is 10½ months old.
- The latest quarterly results release (a 6-K exhibit) is **context only**, as in CK-1: SOURCE company.
- It feeds no number in the verdict. Sentences are picked by UW-B's `release_sentences` rule and checked word for word.

**D-D. Shares and market value.** Market value = ADS close × ordinary shares ÷ the ADS ratio.
- The ratio is quoted from the 20-F text.
- **Share count:** the diluted weighted-average ordinary shares (or the ADS equivalent) for the latest quarter in the latest results release, quoted verbatim.
- If the release states none, the count is the 20-F cover page's ordinary shares outstanding (all classes), quoted verbatim.
- Both counts are shown when both exist. If they differ by more than 5%, the page says so and gives the verdict on both.

**D-E. Insiders.** Foreign private issuers do not file Forms 3/4/5, so the insider line says "not applicable" instead of "none".

## Steps

1. **FY2025 figures (CNY → USD at D-B):**
   - revenue;
   - operating cash flow;
   - capex: purchases of property and equipment, plus capitalised software where tagged (FX-2 D5);
   - stock pay;
   - depreciation and amortisation;
   - gross profit and operating income.

   All from the FY2025 20-F accession. **Strict owner cash** = OCF − capex − stock pay. **Upkeep owner cash** is shown for context.
2. **History FY2021–FY2025** at the same rate: revenue, owner cash and margins, each year's fact from the 20-F that first reported that year's full year. S2 uses the mean of FY2023–FY2025 strict owner cash.
3. **Size class** from FY2025 revenue in USD, deflated with the stored CPI file, as SQ-1 C-3.
4. **Scenarios** bear / base / bull: UW-1 `SCEN` with `solve_r` on strict owner cash and market value.
   - **Lopsided:** bear > 0 and bull ≥ 15%.
   - **Stress:** S1 break-even change; S2 bear return from the three-year mean; D6 bear return without the year's change in `ContractWithCustomerLiabilityCurrent` (if tagged).
   - **Survives stress:** UW-B's definition.
5. **Price levels**, as `prenote.py`:
   - the close at which the verdict becomes lopsided: bear > 0 and bull ≥ 15%, holding owner cash;
   - the close at which every gate passes: the three-year mean also clears the bear case;
   - each at the D-B rate, and at a yuan 10% weaker and 10% stronger.
6. **Net cash at 2025-12-31** (tagged CNY facts, converted):
   - cash and equivalents, plus restricted cash where tagged, plus short-term investments;
   - minus short-term loans, long-term loans, notes payable and convertible notes, current and non-current, where tagged.

   Long-term investments and long-term time deposits are listed separately as context. As in every UW-B page, the verdict does not credit cash or investments: it compares owner cash with market value.
7. **What the price requires:** UW-B's arithmetic.
8. **Page:** in the UW-B style and wording, with the departures above stated in a "Read with care" list. **Not covered:**
   - China-specific risks: the VIE structure, regulation and US listing rules;
   - the value of its investment portfolio;
   - consolidated subsidiaries' minority holders (iQIYI);
   - competition.

## Data

Requests go through `sixq_fetch._get` (SEC cap 3,000 with 2,315 used; Yahoo cap 1,300):

| Data | Requests |
|---|---|
| Submissions and companyfacts, extracted from the 2026-11-16 bulk archives (`bulk.extract`) | 0 |
| FY2025 20-F primary document | 1 SEC |
| `index.json` of recent 6-Ks, newest first, until one has an exhibit that is clearly a quarterly results release; at most 5 indexes, plus the release itself | up to 6 SEC |
| One Yahoo daily chart for BIDU since 2019 | 1 Yahoo |

The price uses SQ-4's `price_for_run`: the latest completed close, or the closing print once 16:00 New York has passed.

## Stops

No page is published, and the reason is reported, if:
- the D-B rate is missing or fails its cross-check;
- the ADS ratio or a share count can't be quoted verbatim;
- any FY2025 owner-cash input is missing.

## Output

- `bidu/bidu.py`, writing `bidu/bidu_output.json`;
- `bidu/BIDU_RESULTS.md`;
- the page, linked in the catalog.

## Amendment BIDU-AM-1 (2026-11-17, before any request)

**Problem.** The frozen release rule ("newest first, at most 5 indexes") can't reach a results release. Baidu filed 33 6-Ks between 2026-05-18 and 2026-11-04.
- 23 of them are 1.2–1.7 MB filings from September to November, which look like Hong Kong exchange filings.
- The rest are small notices under 50 KB.

This was seen in the stored submissions list (filing dates and sizes only), not in any figure.

**Amended rule.**
- **Candidates:** 2026 6-Ks between 300 KB and 500 KB. That is 2026-08-27, 2026-08-18 and 2026-05-18 in the stored list.
- **Selection:** newest first, fetch the index, then the exhibit chosen by UW-B's `choose_exhibit`. Accept the first whose text has "Quarter" and "Results" within its first 400 characters.
- **Limit:** at most 3 candidates (6 SEC requests).

**Context, 1 SEC request.** The primary document of the 2026-10-27 6-K (27 KB), to see whether it announces the next results date.

The SEC request ceiling becomes 1 + 6 + 1 = 8.

## Amendment BIDU-AM-2 (2026-11-17, AFTER the first run: post hoc, labelled)

**What was seen.** Step 6's tag-based net cash found $5.2B of debt at 2025-12-31.
- The company's own balance sheet (the release's 2025-12-31 column) shows RMB 89.5B ($12.8B) of short-term loans, long-term loans, notes payable and convertible senior notes.
- The tags overlap (`LongTermDebt`, `SeniorLongTermNotes`, `LoansPayableToBankCurrent`, `ShortTermBorrowings` ...), and none of them is cleanly "notes payable".
- Cash and short-term investments agree exactly with the tags (RMB 24,606M and 90,661M).

**Change.** Net cash is taken from the balance-sheet lines printed in the latest release, both columns (2025-12-31 and 2026-06-30), each line checked word for word:
- **cash:** cash and equivalents, restricted cash, short-term investments;
- **debt:** short-term loans, long-term loans and their current portion, notes payable and its current portion, convertible senior notes and their current portion;
- **context:** long-term time deposits and held-to-maturity investments, and long-term investments.

The tag sum is kept in the output, marked unreliable.

**Effect on the verdict: none.** FY2025 owner cash is negative, so the framework cannot price Baidu, and net cash feeds no gate.

**Also added as context (release, verbatim):** operating cash flow and capex for the two quarters of 2026.
