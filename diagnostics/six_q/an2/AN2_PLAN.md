# AN-2: follow-through on the anomaly scan: read the filings, test the flags, and set up a quarterly re-scan (frozen before any AN-2 data or result)

**Status: frozen when first pushed.**

**Authority.**
- After AN-1 I suggested four next steps:
  1. read the filings for the 12 multi-flag companies;
  2. test whether the flags predicted anything (point in time);
  3. set up a quarterly re-scan with a dated record;
  4. an independent review.
- On 2026-11-11 the owner replied "let's do all the suggested". That approves Part T below, which is evaluation methodology.
- Review 4 (IN-1, EF-1, AN-1) runs separately.

`SHADOW_ONLY`. These are research leads, not buy or sell calls, and no validation state is assigned.

## Part R: read the filings of the 12 companies with three or more AN-1 flags

**Companies:** APLD, BDC, CEG, CRWV, Dauch (CIK on disk), Glucotrack, Gold.com, FROG, SMR, NVDA, POWL and PENG.

**Data**, about 13 SEC requests (cap 2,400; 1,832 used):
- each company's latest 10-Q (or 10-K if newer) primary document, named in its submissions file on disk;
- for Gold.com, also its 8-K with item 4.01 (the auditor change).

**Extraction:** keyword sentences via `textsplit.py`. Keywords:
- inventory, receivable, contract liabilit, deferred revenue, remaining performance obligation;
- acquisition, business combination;
- notes, convertible, credit agreement, term loan, shares issued, at-the-market;
- impairment, going concern, material weakness;
- customer concentration, purchase obligation, supply;
- disagreement and reportable event (for the auditor change).

**Recording.** For each company, Claude assigns **one category** with exact quotes as evidence:
- **explained** (by a deal);
- **demand signal**;
- **financing-heavy growth**;
- **earnings-quality question**;
- **distress**;
- **governance**.

A deterministic check verifies every quote verbatim. A category without a supporting quote is recorded as "unresolved".

## Part T: did the AN-1 numeric flags predict anything? (point in time, the BT-1 machinery)

**Flags:** AN-1's numeric flags B1–B9, with the frozen cut-offs.
- Computed at each BT-1 date T from `bt1.pit_cf(companyfacts, T)`: facts filed on or before T.
- "Current" means the period used ends no more than 225 days before T, mirroring AN1-AM-1 (2026-03-31 against 2026-11-11).
- **Event flags A1–A6 are not tested:** the submissions files on disk don't reach back for many filers. The results say so.
- **Implementation:** reimplemented in `an2/flags_pit.py` with the same definitions. Before any outcome is computed, it must reproduce `an1_output.json`'s numeric flags on current data (T = 2026-11-11, no filter). Differences are listed.

**Companies:** BT-1 universe companies priced within 7 days after T (BT1-AM-1), excluding SIC 6000–6999 (as AN-1).

**Groups at each T:**

| Group | Definition |
|---|---|
| W | Any "warning" flag: B1 inventory, B2 receivables, B5 cash collapse, B7 profit not backed by cash |
| A | Any flag B1–B9 |
| Bk | Each flag on its own, reported only where pooled n is 30 or more |
| N | No flag at all (the comparison group for every row) |

**Outcome:** BT-1's 5-year (and 3-year) excess total return against `^SP500TR`, with the BT-1 robustness cuts (each company once, without 2018, relative to each date's median). No significance is claimed.

## Part Q: quarterly re-scan with a dated record

- **Saved now:** `an1/an1_am1.py`, the AN1-AM-1 post-processing script that produced `an1_output.json`, for reproducibility.
- **New command:** `an1/rescan.py` does three things:
  1. refreshes the submissions and companyfacts files for every company in `an1_output.json`, under its own SEC cap of 1,000 requests per run;
  2. reruns AN-1 with AM-1 applied;
  3. writes an append-only `an1/snapshots/flags_<date>.json`, plus `changes_<date>.md` listing flags new, gone and continuing since the previous snapshot.
- The first snapshot is today's `an1_output.json`, saved as `flags_2026-11-11.json`.
- **Running it automatically** (an unattended scheduled job) is offered to the owner, not set up without a separate yes. It would fetch about 1,700 SEC files and push results without anyone present.
