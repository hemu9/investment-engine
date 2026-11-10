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
