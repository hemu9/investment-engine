# QV-1 amendments (dated; QV1_PLAN.md is not edited)

## QV1-AM-1 (2026-11-16, before any QV-1 data or result): which framework version Part B uses

BT-1's stored rows (`bt1_screen.json`) were computed before two fixes:
- D23 (BT-1's size classes used the deflator the wrong way round; fixed in `bt1.run_one`, and BT-1 was not rerun at the owner's request);
- FX-2 (D5, D6, D13–D17 in `sixq4`).

Those rows also lack the size class and revenue that G1–G3 need. The plan's "inputs unchanged" is therefore read as follows:
- the **data** inputs are unchanged: point-in-time companyfacts (filed ≤ T), BT-1's tickers, prices and outcome rows;
- G1–G3 are **computed** on today's fixed framework, as §1 already requires for the strength score (`bt1.run_one`'s steps, fixed deflator, `compute4` with FX-2).

**G4 stays as the plan states:** BT-1's stored survivors. Check 3 compares it with BT-1's reported survivor list.

**Robustness:** "G4-fixed" (lopsided and S2 > 0 under today's framework) is reported beside it, labelled, and is never used as a criterion.

**Why:** this choice was made from the code's history, before any QV-1 number existed. It changes no criterion.

## QV1-AM-2 (2026-11-16, before any result): inflation data for 2007–2015

M3 and Part A's outcome are in real terms. The stored CPI starts in 2015, so one BLS request fetches CUSR0000SA0 for 2006–2015, in the same form as BT-1's.
