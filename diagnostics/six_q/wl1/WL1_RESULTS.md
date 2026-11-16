# WL-1 results: watchlist rows 2 and 3, the weekly check, and the valuation pass

**Plan:** `WL1_PLAN.md`, frozen at 47e7369 before any computation. **Code:** `wl1.py` (pool), `weekly.py` (build and check), `test_wl1.py`. `SHADOW_ONLY`: the watchlist allocates the owner's attention. It is not a buy, sell or short list.

**Privacy:** row 1 (holdings) and the assembled watchlist are in `~/investment-engine-private/`, not here. The weekly check's requests are logged privately for the same reason (see the note on the tracked manifest under D30).

## Pool computation (stored files only)

| Item | Result |
|---|---|
| Pool | 137 companies: the SQ-4 set plus every UW-B run |
| Eligible | 75 |
| Request counts | Unchanged: SEC 2,000, Yahoo 1,031 (A4) |
| Prices | Last stored completed close per name: 80 from 2026-11-10, 28 from 11-09, 23 from 11-13, 5 from 11-12. Each name's date is in `wl1_pool.json` |

**Ineligible, by reason:**
- owner cash not positive: 21;
- fiscal-year basis (`FY0`): 24 (see D28);
- three-year mean missing or not positive: 9;
- owner cash excluding prepayments not positive: 6;
- screen status (share-scale gate): 1;
- withheld: 1 (WL1-AM-1).

**Acceptance tests, all passed:**

| Test | Result |
|---|---|
| A1 | The closed-form gates reproduce the framework's flags for every pool company |
| A2 | Gate inputs are identical with a blank 10-K text (48 companies checked) |
| A3 | The binding gate sits at its hurdle at the computed threshold |
| A4 | No requests were made |

### Row 2: candidates (lopsided and survive stress on the fixed framework)

| Company | Price (date) | Bear / base / bull | S2 | Rise before it stops passing (binding gate) |
|---|---|---|---|---|
| Adobe (ADBE) | $243.08 (11-13) | +7.0% / +19.4% / +26.0% | +2.9% | +24.4% (S2) |
| GoDaddy (GDDY) | $114.12 (11-13) | +9.0% / +23.2% / +30.4% | +3.2% | +27.3% (S2). Fresh UW-B run on 2026-11-15 |
| Check Point (CHKP) | — | — | — | Not in the pool (20-F). The CK-1 verdict stands as it is, labelled: thin, fiscal-2025 figures, predates FX-2 |

### Row 3: near misses (price fall needed > 0 and ≤ 30%)

| Company | Price (date) | Bear / base / bull | S2 | Fall needed (binding gate) |
|---|---|---|---|---|
| IBM | $244.53 (11-10) | +0.2% / +10.3% / +16.2% | −1.6% | **11.7%** (S2) |
| EQT | $52.00 (11-10) | +0.8% / +13.8% / +20.5% | −2.5% | **18.0%** (S2) |

**Just outside the cutoff** (shown, not included):

| Company | Fall needed |
|---|---|
| Expand Energy (EXE) | 30.2% |
| QCOM (FY0 basis, already ineligible) | 30.5% |
| Capri (CPRI) | 32.6% |

In every row-2 and row-3 case, **the binding gate is S2**: the bad case starting from the three-year average owner cash. EQT and EXE are gas producers, whose three-year average includes low-price years.

## Post-hoc items (labelled; owner decisions)

- **WL1-AM-1: SharonAI (SHAZ) withheld.**
  - It is a de-SPAC (formerly Roth CH Holdings), and its 12-month figures to 2026-06-30 span shell quarters.
  - At 2026-06-30 it tags $1.86B of cash and $1.01B of convertible notes, which don't fit an $0.42B market value on 18.8M shares. That makes the share count suspect.
  - The UW-B run is kept but marked superseded in the catalog, and no page is published. It needs a manual record (path B, as AR-1).
  - This is the second live case of D26.
- **D28 (new): the FY0 rule is ambiguous.** Its effect is one name: INTU. See OPEN_DEFECTS.
- **Weekly forms.** The plan lists 10-Q, 10-K, 20-F and 8-K (plus amendments). Foreign filers report quarterly results on 6-K, so their results don't trigger an ACTION line. Adding 6-K is an owner decision.

## Valuation pass

UW-B was run on the large holdings without a fixed-framework verdict; which companies those are is in the private folder.
- Each completed run has a page linked in the catalog.
- One run was withheld (WL1-AM-1).
- One company needs a 20-F per-company plan and one needs a manual record (path B: missing fiscal-year capex). Both are listed as outside the framework until the owner decides.

Requests: 26 SEC and 10 Yahoo.

## Weekly check

The first run covered filings from 2026-11-09 to 11-13. 11-11 was a federal holiday, so there was no index.
- Two watchlist ACTION lines: both 10-Qs dated 11-09, already reflected in that day's UW-B runs (figures to 09-30).
- 13 holdings with filings, listed as FILED.
- Excluded companies are skipped, not tracked.

Requests: 6 SEC (daily indexes) and 12 Yahoo, all logged privately.

## Fixed along the way

**D29:** the catalog's page links. A zsh loop passed "TICKER ID" as one argument, so `page_links.json` stored keys with an empty artifact id. That affected eight 2026-11-13 pages (CGNX, ISRG, JBL, ROK, SERV, TER, TSLA, ZBRA) and today's runs. All 16 are repaired, and `catalog.py link` now refuses a missing run file or a malformed URL.

## Tests

`wl1/test_wl1.py` (3 tests), `uwb/test_uwb.py`, `test_sixq4.py` and `fx1/test_fx2.py` all pass.
