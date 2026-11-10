# Ameresco (AMRC): valuation plan, frozen before any Ameresco data is downloaded

**Authority.** On 2026-11-10 the owner wrote: "let's add the company, do the valuation of this and then give me the link to a easy to read summary". Ameresco is an **owner-added** ticker outside the brief's universe.
- `universe.json` is unchanged; the addition is recorded in `universe_additions.json`.
- The rules are Claude's, revisable by the owner (Phase 0 §11). They are frozen here before the data is fetched.
- The universe-wide SQ-3 has **not** been approved and is not built here.

**Data.** Three requests to the SEC and one to Yahoo, all through `sixq_fetch._get`, so caps, manifest and exclusions apply:
- SEC submissions for CIK 1488139;
- SEC companyfacts for CIK 1488139;
- the Q3 2026 earnings-release exhibit, to read the company's own non-GAAP cash measures (labelled SOURCE (company, non-GAAP)): https://www.sec.gov/Archives/edgar/data/0001488139/000162828026072159/amrc_20260930x8-kxexx991.htm
- the last Yahoo close.

## Method

The SQ-2 rules, frozen at `961ff44`, are computed by `sixq2.compute2` unchanged. SQ-2 is known to be defective (`review/SQ_REVIEW_1.md`), so these guards are applied by hand and their results recorded:

| Guard | What is checked | What happens if it fails |
|---|---|---|
| G1, splits | Annual diluted shares change by more than 50% between consecutive years | The change is explained from tagged split ratios or the filings. If unexplained, Q2 and any through-cycle figure are not used |
| G2, concept switches | The concept used for revenue, OCF, capex, SBC and depreciation, per period (FY0, YTD, history) | Any switch is flagged, and a material one is recomputed with a single concept |
| G3, debt completeness | Every debt-like balance in the latest balance sheet (concepts naming debt, notes, borrowings, loans, financing, including non-recourse and federal ESPC liabilities) | Debt is shown both as the rule takes it and as all debt-like balances |
| G4, both cash bases | Q1 and Q6 on strict owner cash (OCF − capex − SBC) and on upkeep owner cash (OCF − min(capex, depreciation) − SBC) | "Not screened out" requires both to clear |
| G5, cyclical | SQ-2's cyclical flag | Checked by hand for a genuine revenue fall followed by recovery, not a margin rise or a divestiture |
| G6, business model | Whether the filings say a financing classification materially affects GAAP operating cash flow | The company's own adjusted cash-flow figure is shown as a labelled alternative. GAAP-based verdicts stay primary |

## Labels in the owner-facing summary

These follow review fix 6:
- "sales-growth base rate" instead of `PLAUSIBLE`;
- "return if growth is upper-quartile" instead of `BEATS_HURDLE`;
- leverage wording instead of `STRETCHED` or `AT_RISK`;
- "not screened out" instead of "passes".

## Outputs and status

**Outputs:** `amrc_output.json`, `AMRC_VALUATION.md` (the record) and a private summary page for the owner.

**Status:** `SHADOW_ONLY`. Not a recommendation and not a trading signal. Any decision is the owner's.

---

## Amendments after the freeze (post-data; the plan above is unchanged)

**AMRC-AM-1 (data gap).** SEC companyfacts holds **no facts** from Ameresco's FY2025 10-K (accession 0001628280-26-013574, filed 2026-03-03). Every other 10-K and 10-Q since 2025 is present.
- **Why:** the submissions index shows that 10-K was filed **without XBRL** (`isXBRL` 0, `isInlineXBRL` 0), alone among Ameresco's 10-K and 10-Q filings since 2025. So no machine-readable FY2025 figures exist, and the route first considered here (reading inline XBRL from the document) is impossible. No extra request was made.
- **Effect:** SQ-2's accounting gate stops ("no USD us-gaap revenue fact in the latest 10-K"), and B-2's TTM (FY0 + YTD − YTD) cannot be formed.
- **Replacement:** nine months to 2026-09-30 and to 2025-09-30, both from the Q3 2026 10-Q (one accession, on the same basis after the 2026 recasts), plus annual FY2020–FY2024 from the 10-Ks that carry XBRL.
- **Data seen when made:** the accession list, the gate failure and the XBRL flags. No AMRC value had been computed.

**AMRC-AM-2 (compute2 not used for values).** Beyond the gate, SQ-2's first-concept rules would misread Ameresco.
- **Capex:** they would take PaymentsToAcquirePropertyPlantAndEquipment (2.1 of 337.0 in 9M2026). The energy-asset purchases are tagged PaymentsToAcquireOtherProductiveAssets (334.9).
- **Depreciation:** they would take `Depreciation` (1.5 of 91.0). The full charge is in DepreciationDepletionAndAmortization.
- **Replacement:** `amrc_manual.py` computes capex = PaymentsToAcquireOtherProductiveAssets + PaymentsToAcquirePropertyPlantAndEquipment; depreciation = DepreciationDepletionAndAmortization; debt = every debt-like balance (G3); SBC = ShareBasedCompensation. Each value carries its concept, and the output is `amrc_manual.json`.
- **Data seen when made:** the Q3 2026 10-Q's facts.
