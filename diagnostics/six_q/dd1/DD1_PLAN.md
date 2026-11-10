# DD-1: Adobe (ADBE) and GoDaddy (GDDY), their real risk and their backing (frozen before any new data)

**Status: frozen when first pushed**, before any document listed below is downloaded. **It is not blind:**
- the SQ-3, UW-1 and UW-2 results for both companies have been seen;
- both 10-Ks (FY2025) are already on disk from UW-1.

**Authority.** On 2026-11-10 the owner pasted back the UW-2 page's "What's still missing" section, which ends: "Suggested next step: look closely at Adobe and GoDaddy on the first two, and have the newer work independently checked before acting." The rules are Claude's, revisable by the owner (Phase 0 §11). An independent review (review 2) of SQ-3, UW-1, UW-2 and TTAN runs separately.

**What this is not:**
- `SHADOW_ONLY`.
- Not a buy or sell call.
- Not a `VALIDATED_ASYMMETRY` classification. No validation state is assigned to either company.

## New data

Every request goes through `sixq_fetch._get` (SEC cap 400, manifest):

| Data | Requests |
|---|---|
| Each company's three 2026 10-Qs (ADBE for the quarters ended 2026-02-27, 05-29 and 08-28; GDDY for 2026-03-31, 06-30 and 09-30), primary documents named in the submissions files on disk | 6 |
| SEC's insider-transactions data-set page, to read the exact links | 1 |
| The four most recent quarterly Form 3/4/5 data sets listed there | up to 4 |

## Part A: the real risk (what the business is doing now)

**Source.** The 10-Q and 10-K text (SOURCE, company).
1. **Extraction (mechanical).** Every sentence containing one of the keywords below is extracted, with its document and character position:
   - **ADBE:** "ARR", "annualized recurring revenue", "subscription revenue", "Creative Cloud", "Document Cloud", "Firefly", "generative AI", "seats", "pricing".
   - **GDDY:** "customers", "ARPU", "average revenue per user", "bookings", "retention", "renewal", "pricing", "Airo".
2. **Recording.** From those sentences only, Claude records the company's own operating metrics for each period reported:
   - customers or ARR;
   - revenue per customer or pricing;
   - bookings;
   - retention.

   Each value is stored with its exact quote.
3. **Provenance check (deterministic).** Every quote must appear verbatim in the normalised document text, and every recorded number must appear in its quote. Any record that fails is dropped and listed as dropped.
4. **Reading.** For each metric, the trend across the reported periods is shown next to UW-2's S1 break-even shrink rate (ADBE 9.4% a year, GDDY 10.7% a year, at live prices). This is a comparison only, with no new pass or fail line.

**Limit.** Filings show what has happened so far, not what AI will do next. Metrics a company stops reporting, or redefines, are reported as such.

## Part B: backing (who is putting real money in)

| Evidence | Source | Group (shared origin) |
|---|---|---|
| Open-market purchases and sales by insiders (transaction codes P and S, non-derivative), with dates, shares and value, over the data sets' period | Form 3/4/5 data sets | Management |
| Company buybacks, TTM | UW-1, already stored | Management |
| Signed future revenue (RPO) and customer prepayments, and their change | UW-1 and UW-2 checks, already stored | Customers |

**Rules:**
- Evidence that shares an origin is shown as one group: insider buying and company buybacks are both management, and are not counted twice.
- Generic institutional or passive ownership is not used as backing.
- Activist (13D) and large-holder research is not done; the record says so.
- The period each data set covers is stated. A gap (for example, the latest quarter not yet published) is reported, not filled.

## Output

- `dd1.py` (fetch and extract), `dd1_extract.json`, `dd1_metrics.json` (Claude's recorded values with quotes) and `dd1_check.py` (the provenance check).
- An owner page.
- Prices and the S1 rates are UW-2's at the time the page is built. If UW-2 has been rerun at the close, the close-based numbers are used and labelled.
