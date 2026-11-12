# BT-1 amendments (after independent review 3, `review/SQ_REVIEW_3_BT1.md`)

## BT1-AM-1: no price at T means unknown (fixes review M1)

`price_after` took the first chart row after T with no upper limit. For tickers whose chart starts years later, that let a future price into the screen and started the outcome window on the wrong day. Affected: HTZWW (warrants), EXE and WFRD (relisted after bankruptcy) and SREA (notes), at some dates; **13 rows**.

**Fix:** in `outcomes`, a row whose price day is more than 7 calendar days after T is excluded and counted as unknown. The screen labels themselves are unchanged.

**Disclosure:**
- Made after the draft results and the review were seen.
- Mechanical: it restores the plan's "price at T".
- SREA's rows at the correct dates (a notes ticker, none of them green) remain. They are noted, not removed.

## BT1-AM-2: wording (review M2 and M3, and minor points)

- The draft's "survivors did worse" is withdrawn. Under alternative cuts the sign reverses (`bt1_output.json` → `report.robustness`). The supportable statement is: **no evidence that the stress tests picked better outcomes.**
- About a third of evaluated rows (61% at 2018) were screened on fiscal-year figures although a later 10-Q existed by T (review M3). This is stated as a limitation.
- Unknowns cannot be counted per group: with no price there is no market value, so there is no group. The plan's §4 and §5 wording could not be met (review m2).
- "Every priced company has a full 5-year history" was false for the 13 late rows. Now fixed by AM-1.

## Authority note (review 3, Parts 2–3)

- The owner's "let's do 1-3 inclusive" answered a list of three items:
  - (1) run the independent review;
  - (2) the point-in-time test proposal;
  - (3) the SQ-4 defect fixes.
- So `BT1_PLAN.md` and `SQ4_RULES.md` both rely on the same sentence: BT-1 under item 2, SQ-4 under item 3.
- The owner separately chose the price source and approved the four SQ-4 rule changes.
