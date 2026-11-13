# KV-1: Klaviyo (KVYO) underwriting (frozen before any Klaviyo data)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner wrote: "let's underwrite kvyo. is this assymetric. give me a link". The rules are Claude's (Phase 0 §11, 26bf4a8) and reuse the approved SQ-4, UW-1 and UW-2 machinery unchanged. `SHADOW_ONLY`. This is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification.

**"Asymmetric" here means:**
- UW-1's **lopsided on price**: the bear return is above 0 and the bull return is 15% or more;
- plus UW-2's **stress survival**: the S2 bear return from the three-year mean owner cash is above 0, and the UW-1 bear return is above 0.

Validation evidence (customer and investor commitments) is not researched beyond UW-1's backing block.

**Company.** Klaviyo, Inc., CIK 1835830, KVYO (SEC `company_tickers.json`). Not on the excluded list. Files 10-Ks.

## Data

Through `sixq_fetch._get`.

**SEC** (cap 2,400; 1,849 used). At most 5 requests:
1. submissions;
2. companyfacts;
3. the latest 10-K primary document, saved as `sec/filings/uw1/KVYO_10k.htm`;
4. the latest Item 2.02 8-K's `index.json`;
5. its exhibit 99.1, if exactly one is clear.

**Yahoo** (cap 1,300; 998 used). One daily chart since 2023-09-01, with events.

**Price.** SQ-4 `price_for_run` on the run date: the latest completed close, or the closing print once 16:00 New York has passed.

**Insiders.** From the Form 3/4/5 data sets already on disk (2025Q4–2026Q3), as CK-1. No new data.

## Steps

### Path A (expected)

If `compute4` returns "included", run what CK-1 and BX-1 ran:
- `underwrite4` (UW-1 scenarios with D4);
- UW-2 `stress` (S1, S2) and `uw2_checks` (C1, C2);
- the D15 current-debt check;
- price ÷ owner cash at each 10-K filing date since listing;
- an independent-code recheck of the 12-month figures (`recheck_survivors.ttm`).

### Path B

If `compute4` does not include Klaviyo, follow CB-1's path B (a verbatim-checked manual record with the same formulas).

### Both paths

- **What the price requires** (as in CB-1): owner cash needed in year 10 for a 10% yearly return at 20×, as a share of year-10 revenue under three cases:
  - UW-1 base growth;
  - UW-1 bull growth;
  - the latest fiscal year's growth kept up.
- **Release extraction.** Keyword sentences on revenue, growth, guidance, outlook, customers, net revenue retention, free cash flow, stock-based compensation, repurchase and AI. Claude records quotes, and a deterministic verbatim check follows (`kv1_check.py`).

## Output

- `KV1_RESULTS.md` and an owner page (link).
- The BT-1 caveat (no consistent edge) is restated.
- An independent review is offered, not run automatically.
