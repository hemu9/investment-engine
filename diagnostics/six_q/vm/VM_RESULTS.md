# VM-1 results: valuation methods by company type, point-in-time test

**Plan:** `VM_PLAN.md`, frozen at 603e752 before any VM data. **Amendment:** VM-AM-1. `SHADOW_ONLY`. No existing label changed. No significance is claimed beyond the stated ranges.

## Short answer

**No type-specific method was shown to rank companies' five-year results better than today's method. Today's method itself was not shown to be informative.**
- Today's method: ρ +0.05 (-0.04 to +0.13), on 932 non-financial company-dates.

**What the type methods add is coverage.** They give an estimate for most:
- banks, insurers and utilities, which today's method mostly can't price;
- cyclicals with negative 12-month owner cash.

**Leans, none established:**
- Banks' VM-B has the highest correlation, ρ +0.32, but its range includes zero.
- Mid-cycle normalisation for cyclicals and the acquisition deduction lean **worse** than today's method.

## Data and checks

- **Company-dates scored:** 2007. That is BT-1's universe at the five dates, priced within 7 days after the date, financials and REITs included.
- **Unpriced** (mostly companies that no longer trade): 137, 132, 121, 99, 78 by date.
- **Owner-cash check against `bt1_screen.json`:** 817 of 960 agree within 1%. The rest are mostly BT-1's fiscal-year fallbacks.
- **Implementation notes:**
  - Annual series merge concepts year by year, in list priority.
  - The size class is deflated to 2015 dollars by division. `bt1.run_one` multiplies instead; that is the new defect D23.

## Results by type

The "paired" column is the type method's ρ minus today's method's ρ, on rows where both exist.

| Type | Company-dates | Today's method has an estimate | Type method has an estimate | Paired against today's method | Type method alone |
|---|---|---|---|---|---|
| BANK | 63 | 25% | 98% | 16: — (—), **too few to judge** | 62: ρ +0.31 (-0.06 to +0.63), **not shown to be informative** |
| COMMODITY | 72 | 15% | 53% | 11: — (—), **too few to judge** | 38: ρ +0.12 (-0.29 to +0.50), **not shown to be informative** |
| CONTRACTED_INFRA | 1 | 0% | 100% | 0: — (—), **too few to judge** | 1: ρ — (—), **too few to judge** |
| CYCLICAL | 503 | 52% | 81% | 224: -0.09 (-0.25 to +0.11), **not distinguishable** | 407: ρ -0.09 (-0.22 to +0.05), **not shown to be informative** |
| DEFAULT | 920 | 65% | 77% | 494: -0.04 (-0.13 to +0.05), **not distinguishable** | 706: ρ +0.00 (-0.11 to +0.12), **not shown to be informative** |
| FAST_GROWER | 51 | 84% | 100% | 43: +0.01 (-0.31 to +0.30), **not distinguishable** | 51: ρ -0.06 (-0.39 to +0.30), **not shown to be informative** |
| INSURER | 167 | 25% | 95% | 41: +0.01 (-0.31 to +0.36), **not distinguishable** | 158: ρ +0.18 (-0.09 to +0.41), **not shown to be informative** |
| OTHER_FINANCIAL | 55 | 60% | 0% | 0: — (—), **too few to judge** | 0: ρ — (—), **too few to judge** |
| PRE_REVENUE | 7 | 14% | 0% | 0: — (—), **too few to judge** | 0: ρ — (—), **too few to judge** |
| REIT | 19 | 47% | 100% | 9: — (—), **too few to judge** | 19: ρ — (—), **too few to judge** |
| UTILITY | 149 | 11% | 79% | 10: — (—), **too few to judge** | 118: ρ +0.10 (-0.20 to +0.39), **not shown to be informative** |

**Other comparisons:**
- **Industry growth (G1) against size-class growth (G0), non-financial:** difference +0.00 (-0.03 to +0.04), not distinguishable.
- **Acquirer-flagged rows (VM-A applied):** difference -0.40 (-0.86 to +0.08), not distinguishable, n 45.

## Phase-by-phase

| Phase | Result |
|---|---|
| 1. Types, cyclical and acquirer adjustments, smoothing | Built and tested. Not shown better; cyclical and acquirer lean worse |
| 2. Fast grower (VM-F) | Built. n 43 paired: no difference |
| 3. Industry benchmarks | Built (2-digit SIC, ≥ 5 companies). Growth: no difference. Margins: used by VM-F |
| 4. Banks, insurers, REITs | Built. They give estimates where there were none. Banks +0.32 and insurers +0.18, not established. REITs: too few (19) |
| 5. Commodity producers, contract-backed infrastructure | Built. Commodity not shown informative (n 38). Infrastructure: 1 company-date, too few. Reserve-based value is not implemented: reserves are not reliably tagged |

## What this means

1. **More method is not more accuracy here.** Over 5-year horizons and at 2017–2021 starting points, none of these valuation estimates reliably ranked later returns. That includes today's method. It matches BT-1 ("no consistent edge").
2. **The type methods are still useful for description.** They give a number, and a reason, for companies the current screen calls "can't be priced" or skips: banks, insurers, utilities, fast growers. Those numbers are reasonable framings, not tested predictors.
3. **Two adjustments should not be adopted on this evidence:**
   - mid-cycle averaging for cyclicals;
   - the acquisition deduction.

   Both leaned worse. Adopting either would need the owner's decision.

## Limits

- **Small samples per type, and five overlapping 5-year windows.**
- **Survivorship:** companies that stopped trading are invisible.
- **Current SIC codes,** not those at each date.
- **Estimates are 10-year, outcomes 5-year.** The test is about ranking only.
- **Not independently reviewed.**
