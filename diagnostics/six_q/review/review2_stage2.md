# Review 2, Stage 2: ServiceTitan (TTAN)

Written 2026-11-11 (UTC), after `stage1.md` was saved. Scripts: `s2a.py` (imports `sixq`, `sixq3`, `uw1` read-only with `python3 -I -B`; writes nothing to the repository).

## 1. Stage 1 against the stored output

Every stored number matches my Stage 1 recomputation. Calling `compute3` and `underwrite` from my own script reproduces the stored `sq3` and `uw1` blocks exactly.

| Item | Mine | Stored |
|---|---|---|
| TTM revenue | 1,064.730 | 1,064.73 |
| TTM OCF / capex / SBC | 140.785 / 4.006 / 219.208 | same |
| TTM D&A | 82.653 | 82.653 |
| Owner cash, strict and upkeep | −82.429 | −82.429 |
| FY2023–FY2026 revenue, margins, owner cash | as Stage 1 table | same |
| Shares | 95.863m | 95.8632m |
| Price | 82.22 (live, 15:41 New York) | same |
| Market value | 7,881.9 | 7,881.9 |
| Size class | $700–1,250 Mn | same |
| Base / bull growth | 8.48% / 12.48% compounded (8.33% / 12.23% additive) | 8.48% / 12.47% |
| Year-10 owner cash needed | 1,022.2 | 1,022.2 |
| Needed share of revenue | 42.5% / 29.6% / 10.7% | 42.54% / 29.64% / 10.73% |
| RPO | 527.4 | 527.4 |
| Latest FY growth | 24.5% | 24.5% |

Differences: none beyond rounding. The scenario growth is compounded with inflation, where UW1_RULES.md writes "+ 2.5%".

## 2. Code against plan and rules

- **Price** (`ttan.py:24-26`): fetched 15:41:50 New York, before 16:30, so `intraday_price` is used. Conforms to the plan.
- **TTM windows** (`sixq3.py:71-79`): the 160–190-day window picks the 180-day half-years to 2026-07-31 and 2025-07-31 from the 10-Q filed 2026-09-08. Correct for a 31 January year end. Annual facts are 364–365 days.
- **Concepts:** one concept per item, same in FY0, YTD and history. Capex is PP&E only (4.0); capitalised software (`PaymentsToDevelopSoftware`, 19.9 TTM) is excluded, as the frozen rule says.
- **Look-ahead:** none. Latest filing used is dated 2026-09-08; run date 2026-11-10.
- **Q2 "Negative"** (`sixq3.py:292-293`): owner cash ≤ 0 is tested first, as in SQ-1 rule D. Correct under the rules. The plan's "too new to tell" was an expectation, not a rule.
- **"+119% unexplained share change"** (`sixq3.py:260-262`): mechanically correct (42.149m → 92.379m, no split tagged). The cause is identifiable in the raw data: the December 2024 listing and conversion of 42.47m preferred shares. The page explains this.
- **Q4 "Unknown"** (`sixq3.py:329-361`): conforms to rule F6. No debt concept is tagged in the 10-Q at 2026-07-31, and FY0 interest expense is positive (7.227), which blocks the zero-debt inference. See finding F1 for why the result is wrong on the evidence.
- **Mis-dated fact** (42,148,552 shares tagged for the quarter to 2024-10-31): not read by any path TTAN runs through.
- **IPO-era share counts:** used in `uw1.py:160-173` for per-share history and "share count +44.8% a year". The page prints both with a caveat.
- **Illustration** (`ttan_illustration.py:25-34`): arithmetic correct. Labelled post hoc in the docstring, the stored `status`, TTAN_RESULTS.md, the commit message and the page note.

## 3. Checks on the evidence

- **Debt at 2026-07-31.** Tagged liabilities in the 10-Q add up with no room for borrowings:
  - current: 56.110 + 52.300 + 17.407 + 12.056 + 9.614 = 147.487 = `LiabilitiesCurrent`;
  - noncurrent: 35.708 (operating leases) + 15.285 (other) = 50.993 = `Liabilities` − `LiabilitiesCurrent`.
  - The 10-K tags `LongTermDebt` = 0 and `ShortTermBorrowings` = 0 at 2026-01-31 and states "we did not have any outstanding indebtedness".
- **Shares.** Loss-making, so diluted = basic. The 10-K excludes 9.30m options and stock units (about 10% of the count). Post-listing weighted shares grew 4.6% (quarter to July 2026 against a year earlier).
- **Growth.** 31.3%, 25.6%, 24.5% over the three fiscal years; 22.7% in the latest half-year.
- **"Very few companies keep growing about 25% a year for ten years".** In the size class used, 3.0% of ten-year observations had real sales growth of 21.5% or more (24.5% nominal). Supported.
- **"The same pattern as Cloudflare".** SQ-1 output for NET (TTM to 2026-09-30): cash before stock pay 13.2% of revenue, SBC 20.7%, owner cash −7.5%. TTAN: 12.85%, 20.6%, −7.7%. Supported on those three ratios. Not the same underneath: Cloudflare's OCF is 24.9% of revenue against 13.2%, its capex 11.8% against 0.4%, and it carries $4.4bn of convertible debt.
- **Amendments.** A 10-K/A and a 10-Q/A were filed 2026-09-08. Neither document is on disk. Companyfacts carries one fact from the 10-K/A (`EntityPublicFloat`) and none from the 10-Q/A.
- **Freeze.** Plan commit 3e16d77 is timed 20:41:45Z; the first TTAN request is 20:41:47.7Z. The push time is not checkable locally. No TTAN fetch script is committed.

## 4. Page sentences

Generated to `ttan.html` in this folder. Each sentence was checked; results are in `REVIEW_2.md`.

## 5. Working-tree note

`git status` now shows `M diagnostics/six_q/manifest_sixq.json` and untracked `sixq3_output.json` and `SIXQ3_RESULTS.md`, all timed 13:30–13:31 local on 10 November. These are the close-price run by another process, not this review. The remote branch also has two commits (DD-1) beyond local HEAD.
