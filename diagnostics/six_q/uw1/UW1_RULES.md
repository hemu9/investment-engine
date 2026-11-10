# UW-1: deeper underwriting of the 20 "green price-needs" AI-set companies (frozen before new data)

**Status: frozen when first pushed**, before any of the 20 companies' 10-K documents is downloaded. **It is not blind:** the companies' SQ-3 results were seen, and the selection comes from them.

**Authority.** On 2026-11-10 the owner wrote: "let's do a more comprehensive underwriting of the green 'price needs' stocks and give me another link". The rules are Claude's, revisable by the owner (Phase 0 §11). `SHADOW_ONLY`. Not a recommendation, and not a `VALIDATED_ASYMMETRY` classification.

**Selection (fixed).** Every company whose SQ-3 live-price run (`sixq3_intraday_output.json`) labelled Q1 "Price needs common growth" on **both** the strict and the generous basis. That is the green pill in both "Price needs" columns of the owner's page. Twenty companies:

ADBE, ADSK, DUOL, EME, FIX, GDDY, HPE, HUBB, HUBS, IBM, INTU, NVT, POWL, PTC, QCOM, RDDT, STRL, TTD, UBER, VRT.

META, ORCL and CRWV were green on the generous basis only, and are not included.

**New data.** Each company's latest 10-K primary document: 20 SEC requests through `sixq_fetch._get` (SEC cap 400; 320 used). The price is the SQ-3 close (`sixq3_output.json`) if that run has completed by the time UW-1 runs, otherwise the SQ-3 live price. Each row shows which was used.

## Per company

| Section | Content |
|---|---|
| 1. What it does | The first substantive paragraph of 10-K Item 1 ("Business"), extracted mechanically as SOURCE (company). It is shortened only by cutting at a sentence end |
| 2. AI in its own words | The number of times the 10-K text says "artificial intelligence" or "AI" as a word. The first such sentence in the business section and the first in Item 1A (risk factors), quoted. SOURCE (company) |
| 3. Track record | From XBRL, as last reported, one concept per item (SQ-3 rules), over up to the last 6 fiscal years plus TTM: revenue, gross margin, operating margin, strict owner cash, and owner cash per split-adjusted diluted share. Also the revenue CAGR, the owner-cash-per-share CAGR (where both ends are positive) and the split-adjusted share-count CAGR |
| 4. Backing visible in filings (partial) | Remaining performance obligations (latest and a year earlier, where tagged). TTM share repurchases (`PaymentsForRepurchaseOfCommonStock`) and dividends (`PaymentsOfDividends`, `PaymentsOfDividendsCommonStock`) as a share of market value. These are filing-based signals only. The engine's relationship-level validation evidence (independent customers, partners and investors with real commitments, de-duplicated) is **not** researched |
| 5. Debt and survival | From SQ-3: net cash or debt, and interest cover |
| 6. Scenarios | Ten-year IRR from today's market value, using the SQ-3 owner cash used (strict basis; the through-cycle mean for cyclicals). The same parameters for every company (table below) |
| 7. Six questions | The SQ-3 labels. Q3's mechanism and Q5 remain the owner's |
| 8. What to check next | One question chosen by the company's AI-set group, so the same wording applies to every company in a group. The group-specific question is the author's (INFERENCE) |

**Scenario parameters.** Growth applies to owner cash for 10 years, and the exit yield to year-11 owner cash.

| Scenario | Owner-cash growth | Exit yield |
|---|---|---|
| Bear | −3% a year | 7% |
| Base | The size class's median real 10-year sales growth + 2.5% | 5% |
| Bull | The size class's upper-quartile real 10-year sales growth + 2.5% | 4% |

**The asymmetry read (price side only).** "Downside" is the bear return and "upside" the bull return. A company is listed as **"lopsided in your favour on price"** if both hold:
- its bear return is above 0%;
- its bull return is at least 15%.

These thresholds are judgment, fixed here.

## Known limits, stated before any result

- One set of scenario numbers for every company ignores each company's own prospects. That is deliberate (no tuning) and also a limitation.
- The 10-K text extraction can pick the wrong paragraph. Where it fails, the field says so, and no description is invented.
- The AI word count measures emphasis, not exposure.
- SBC is charged at expense.
- The base rates measure sales growth, not owner-cash growth.
- Prices are from Yahoo (D14).
