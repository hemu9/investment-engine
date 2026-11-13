# Effect of BT1-AM-3 (preferreds and notes skipped when choosing a ticker)

Rule: `BT1_AMENDMENTS.md`. Changed companies: `bt1_am3_tickers.json`. Outputs before the change: commit 2910c31.

## BT-1 (`bt1_screen.json`, `bt1_output.json`)

- **38 screen rows changed (9 companies × dates).**
  - Sempra: SREA → SRE, included at all five dates, never green.
  - Arch Capital, Assurant: now on ACGL and AIZ. Both are financials, not checked.
  - NGL: on NGL. Still not evaluable (diluted shares).
  - EIDP, Qwest, CHS, TVA, Athene: now "no price history", because they have no listed common stock.
- **Scored rows:** 1,454 → 1,456. Sempra's late-starting SREA rows are replaced by SRE rows priced at T.
- **The reviewed result is unchanged: no group shows a consistent edge.**
  - Groups B (lopsided) and C (survivors) are identical on every cut. Those are the rows on the candidates page, so that page is unchanged.
  - Group A (green) and D (not screened out) move by at most 2.4 points on the comparison side:

| Cut (middle 5-year excess) | A green: before | A green: after | D not screened out: before | D not screened out: after |
|---|---|---|---|---|
| Pooled | −32.0% vs −32.1% | −32.0% vs −32.0% | −31.5% vs −32.1% | −31.5% vs −32.1% |
| Each company once | −27.7% vs −24.4% | −27.7% vs −22.0% | −33.9% vs −27.7% | −33.9% vs −27.7% |
| Without 2018 | −34.5% vs −33.0% | −34.5% vs −32.3% | −37.1% vs −33.8% | −37.1% vs −33.8% |
| Relative to each date | +0.5 vs −2.2 | 0.0 vs −1.6 | +2.8 vs −0.8 | +2.4 vs −0.7 |

## IN-1 (`in1_screen.json`, `in1_recent.json`, `in1_test.json`)

- **Part A (today's screen):** 9 companies changed.
  - Sempra is now SRE: market value $51.2B, "can't be priced on today's cash". It had been SREA at $12.1B.
  - NGL now reaches the screen; not evaluable (diluted shares).
  - The others are financials (not checked) or have no common stock (no price).
- **Part B (recent buying):** only NGL's displayed ticker changed (NGL-PC → NGL).
- **Part C (historical test):**
  - Middle 5-year result: −36.7% vs −32.0% → **−36.2% vs −31.3%**.
  - Averages: +1.9% vs −3.4% → **+2.4% vs −2.7%**.
  - n: 915 vs 1,306 → 915 vs 1,303.
  - Reading unchanged: no sign insider buying helped.

## EF-1 (`ef1_output.json`)

Coverage is unchanged. Look-through price ÷ spare cash:

| Fund | Before | After |
|---|---|---|
| IVV | 47.8× | 46.7× |
| RSP | 28.8× | 27.7× |
| VTV | 28.7× | 27.4× |
| PAVE | 204.6× | 44.0× |

Other funds are unchanged. The three claims hold. PAVE moved most because Sempra's note had been a large negative inside a smaller fund.

## AN-2 Part T

Rerun as version 2 with AN1-AM-2 as well (`an2/AN2_T_RESULTS.md`). The reading is unchanged.
