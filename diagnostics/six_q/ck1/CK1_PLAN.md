# CK-1: underwriting Check Point Software (CHKP) (frozen before any new data)

**Status: frozen when first pushed**, before any CK-1 request.

**Authority.** On 2026-11-11 the owner wrote: "can we underwrite CHECK POINT SOFTWRE TECH and give me a link." The rules are Claude's (Phase 0 §11). `SHADOW_ONLY`. This is not a buy or sell call, and not a validation classification.

## Accounting status: an owner-requested single-company exception

- CHKP (CIK 1015922) files **Form 20-F**, not a 10-K. Its XBRL facts are **us-gaap, in USD**: 376 us-gaap concepts in the companyfacts file already on disk (fetched 2026-11-10).
- SQ-1 and SQ-2 marked it "NOT_CHECKED" because of the **form**. The owner's exclusion is for **non-US accounting**, and CHKP reports under US GAAP.
- **For CHKP only,** the accounting gate's 10-K requirement is replaced by: the latest annual report is a 20-F whose accession contains a us-gaap USD revenue fact.
- Nothing changes for any other company or in `SQ4_RULES.md`.

## Basis

- 20-F filers file no XBRL 10-Qs, so the screen runs on **FY2025 (year to 2025-12-31, 20-F filed 2026-03-31)**. That basis is stated wherever its numbers appear.
- The latest quarterly earnings release (a 6-K exhibit, not XBRL) is extracted as **context only**: SOURCE company, provenance-checked. It does not feed the screen's numbers.

## Data

Requests go through `sixq_fetch._get` (SEC cap 2,400 with 1,734 used; Yahoo cap 1,300 with 872 used):

| Data | Requests |
|---|---|
| FY2025 20-F primary document, stored under UW-1's text path `filings/uw1/CHKP_10k.htm` | 1 SEC |
| `index.json` of the most recent 6-K, plus its press-release exhibit if one is clearly the earnings release. If the most recent 6-K is not an earnings release, the next most recent one is tried, at most twice | up to 4 SEC |
| One Yahoo daily chart since 2019 | 1 Yahoo |

The price uses SQ-4's `price_for_run` on the run date: the latest completed close, or the closing print once 16:00 New York has passed. Submissions and companyfacts are reused from disk.

## Steps (existing code, unchanged except the gate exception)

1. SQ-4's `compute4`.
2. UW-1's `underwrite4`, on the 20-F text. Text extraction uses UW-1's rules. If a section, such as "Item 1. Business", is not found in a 20-F, the field says so.
3. UW-2's S1, S2, C1 and C2.
4. VH-1's price ÷ spare cash at each annual-report filing date since 2019, against today.
5. **Insider trades,** from BK-1's data sets already on disk (2025q4–2026q3; no new requests), plus a count of Forms 4 after the window.
6. **Quarterly release extraction:** revenue, growth, cash flow, remaining performance obligations or deferred revenue, buybacks, and guidance. Keyword sentences go through `textsplit.py`. Claude records them with quotes, and a deterministic check verifies every quote verbatim.

## Page

A single-company page in the style of the earlier ones:
- what the price needs;
- the stress tests;
- valuation against its own history;
- insider and buyback evidence;
- the quarterly context;
- caveats.

It includes the BT-1 caveat: in the point-in-time test (draft, unreviewed), the screen's groups showed no consistent edge.
