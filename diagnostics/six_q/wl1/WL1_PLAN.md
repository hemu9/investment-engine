# WL-1: the watchlist rule and the operating schedule (frozen before any computation)

**Status:** frozen 2026-11-15, before any WL-1 number was computed. `SHADOW_ONLY`: the watchlist decides what gets the owner's attention. It is not a buy, sell or short list.

**Approval:** the owner approved this on 2026-11-15 ("okay lets do it"), on the terms proposed in the session:
- the schedule in `RUNBOOK.md`;
- the four-row watchlist rule;
- a holdings threshold of 3% with a 15-name limit;
- a 30% near-miss cutoff;
- no curiosity slot;
- a valuation pass on the large holdings.

This is a new surfacing rule: it changes what information the owner sees and in what order. The owner's explicit approval is the authorization (CLAUDE.md, Change control).

## Privacy

The owner's holdings live only in `~/investment-engine-private/` (outside the repo, owner-only permissions). The following never go into the repo, a commit message, a published page or an external request:
- the holdings themselves;
- position sizes;
- which watchlist names came from holdings (row 1).

The watchlist itself is written to the private folder. The repo holds the rule, the code, the pool-wide near-miss table and the candidate list, none of which reveal holdings.

## The rule

Fill up to **15** slots in row order. Within a row, order as stated, and stop at 15.

| Row | Who | Order within the row |
|---|---|---|
| 1 | Owner holdings worth **≥ 3%** of the holdings file's total value, with share classes of one company (same SEC CIK) combined, **for which the framework returns a verdict** | Largest weight first |
| 2 | **Candidates:** latest verdict on the fixed framework (FX-1 and FX-2) is lopsided on price **and** survives stress | Alphabetical (all need no price fall) |
| 3 | **Near misses:** price fall needed (defined below) is **> 0 and ≤ 30%** | Smallest fall first; ties alphabetical |
| 4 | Curiosity slot | Not used (owner, 2026-11-15) |

### What "returns a verdict" means (row 1)

A UW-B run that completes gives a verdict, whether lopsided, not lopsided, or "can't be priced on today's cash". For a holding the framework can't price, the trigger is its 12-month owner cash turning positive in a new filing.

These holdings get no row-1 slot. They stay on the weekly holdings check, labelled "outside the framework":
- UW-B stops for an excluded company;
- UW-B stops for a 20-F or 40-F filer with no per-company plan;
- UW-B stops for path B with no manual record;
- the holding is not an SEC filer.

**Path B in WL-1:** a holding that needs path B is recorded as needing a manual record. The manual record (as in CB-1 or AR-1) is a separate step, done one company at a time on the owner's say-so. This keeps WL-1's cost bounded.

### Price fall needed (rows 2 and 3)

The gates are the fixed framework's own, unchanged:
- **lopsided:** bear 10-year return > 0 and bull ≥ 15% (UW-1);
- **survives stress:** UW-1 bear > 0 and the S2 bear return on the three-year mean > 0 (UW-2), plus the FX-2 D6 ex-prepayment bear return > 0 where prepayments apply (UWB-AM-5).

Each gate is a return solved from market value with `s1.solve_r`. Each gate therefore passes exactly when market value is below a threshold, the present value at the gate's hurdle (`s1.pv`):

| Gate | Threshold market value |
|---|---|
| bear | `pv(oc, −3%, r=0, 7%)` |
| bull | `pv(oc, g_bull, r=15%, 4%)` |
| S2 | `pv(mean3, −3%, r=0, 7%)` |
| D6 | `pv(oc_ex_prepayments, −3%, r=0, 7%)` |

**Price fall needed** = max(0, 1 − min(thresholds) ÷ market value), holding the latest filed figures fixed.

It is **undefined** (and the name is ineligible for rows 2 and 3) when:
- owner cash is not positive;
- the three-year mean is missing or not positive;
- the figures are on the fiscal-year fallback (basis `FY0`, stale);
- the screen withholds the company (share-scale gate, D12 utilities);
- the company is excluded.

### Pool for rows 2 and 3

Every company the screens have priced:
- the SQ-4 set (`sq4_output.json`: the SQ-3 close set, BS-1 and TTAN);
- every ticker with a UW-B run record.

Deduplicated by ticker. Each is recomputed on the fixed framework (`sixq4.compute4`, `underwrite4`, `uw2.stress` and the D6 rule) from **stored files only**:
- the latest stored submissions and companyfacts;
- the latest stored price chart, using its last completed close, with its date recorded per name.

**No new requests.** Where the 10-K text is not on disk, a blank text is used. The text feeds only the description fields, never the gates. Acceptance test A2 proves it.

**Exception:** GDDY, the one row-2 candidate whose verdict predates FX-2 and that UW-B can run, gets a fresh UW-B run. CHKP's candidate verdict comes from a per-company plan (CK-1, 20-F). It stands as it is, labelled "predates FX-2, fiscal-2025 figures, thin".

## Acceptance tests (before any result is used)

- **A1:** at a price fall of 0, the closed-form gate flags reproduce `underwrite4` plus `uw2.stress` plus D6 for every pool company. 100% match required.
- **A2:** for pool companies whose 10-K is on disk, the gate inputs are identical with the real text and with a blank text.
- **A3:** at the computed price fall, each gate's solved return sits at its hurdle within 0.0001 (bear 0, bull 0.15, S2 0, D6 0).
- **A4:** no network request is made during the pool computation (request counts before and after are equal).

## Valuation pass (row 1)

Run UW-B on each holding of 3% or more that has no verdict on the fixed framework. Before running, check the filing type, then use UW-B, or record "needs path B / per-company plan". Publish each completed page and link it in the catalog. The run records and commits name the company only, never that it is a holding.

## Weekly check (`weekly.py`)

Deterministic. It prints one screen.

| Item | Covers | Cost |
|---|---|---|
| New filings | All holdings and all watchlist names | SEC daily form index, one file per business day |
| Prices | Watchlist names only | Yahoo, one request each |
| Holdings prices | All holdings | Monthly only |

**Results dates:** estimated from the same quarter's Item 2.02 8-K a year earlier, in stored submissions, labelled "estimated". Submissions are refreshed when older than 30 days.

**ACTION lines** fire only for:
- a new 10-Q, 10-K, 20-F or 8-K for a watchlist name or holding;
- an estimated results date in the next 7 days;
- a pre-written trigger met (a price level, or owner cash turning positive).

There are no price-move alerts: none was approved. Running it is manual; nothing is scheduled.

## Not changed

No screen rule, scenario, gate, threshold or base rate is changed. Rows and the cutoff are surfacing rules only.
