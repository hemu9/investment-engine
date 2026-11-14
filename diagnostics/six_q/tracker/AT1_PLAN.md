# AT-1: thesis tracker (first company: Adobe), frozen before any tracker data

**Status: frozen when first pushed.**

**Authority.** On 2026-11-14 the owner answered "sure" to building an Adobe tracker. The signals and conditions below are Claude's **defaults**, and the owner may change them. Any change is recorded as an amendment before the next run. `SHADOW_ONLY`. The tracker reports the state of the evidence. It never says buy or sell, and the decision stays the owner's.

**The thesis being tracked.** Adobe is priced to shrink (QR-1: implied owner-cash growth about −2% a year). The question is whether AI erodes its business faster than that, or not at all.

## Signals (each 10-Q/10-K, point in time)

Each signal is computed as of that filing's date, from companyfacts filed on or before it (`bt1.pit_cf`).

| # | Signal | Definition |
|---|---|---|
| S1 | Revenue growth | Latest fiscal quarter's revenue against the same quarter a year earlier |
| S2 | Contracted future revenue | Remaining performance obligations (RPO), latest against a year earlier. RPO stands in for recurring revenue, because Adobe's ARR is not tagged in XBRL |
| S3 | Owner cash per share | 12-month owner cash (VM-AM-1 rules) ÷ latest quarterly diluted shares, against the figure at the filing a year earlier |
| S4 | Gross margin | Latest quarter, in points, against the same quarter a year earlier |
| S5 | Share count | Latest quarterly diluted shares against a year earlier |
| S6 | Price cushion | Today's price against the highest price at which Adobe still passes every UW test, computed from current figures. That price is the lowest of three: the price at which the bear case returns 0; the price at which the bull case returns 15% (UW-1 upper-quartile growth for its size, 4% exit); and the price at which the bear case from the three-year mean owner cash returns 0 |

## Conditions (defaults)

| Status | Rule |
|---|---|
| **Thesis weakening** (any one) | S1 below +3% for two filings in a row; S2 below 0; S3 below 0 for two filings in a row; S4 at −3 points or worse |
| **Your sell-rule trigger** (owner's example, 2026-11-13) | S2 below 0 for two filings in a row, **or** S3 below 0 for two filings in a row |
| **Thesis strengthening** (all) | S1 ≥ 8%, S2 ≥ 8%, S3 above 0 |
| **No longer passes on price** | S6: the price is above the passing price |

## Running it

- `python3 -I -B diagnostics/six_q/tracker/track.py ADBE --out PAGE.html`
- It refreshes submissions and companyfacts (UW-B's `reuse_or_get`, at most 1 day old) and the price chart (same day). That is at most 2 SEC requests and 1 Yahoo request.
- It records `tracker/runs/ADBE_<date>.json`, append-only, and writes the page.
- History covers each 10-Q/10-K filing date in the last 3 years, with no extra requests.
- Running it on a schedule needs the owner's separate yes.
