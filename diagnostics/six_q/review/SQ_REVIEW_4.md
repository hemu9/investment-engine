# Review 4: IN-1, EF-1 and AN-1 (commit `31e4333`)

Reviewer: an independent agent on the same model family as the author, so this is a second pair of eyes and not a blind outside audit. All work was done on the frozen copy. Stage notes: `review4/stage1.md` (blind, 2026-11-12T07:13:18Z) and `review4/stage2.md`. Scripts are in `review4/work/`.

Paths below are relative to `tree/diagnostics/six_q/`.

## Verdicts

| Part | Fit for a beginner to rely on as research leads? |
|---|---|
| **IN-1 Part B** (insider buying since 1 July) | **Yes, as a list of facts.** It reproduces exactly. It stops at filings made by 30 September 2026. |
| **IN-1 Part C** (did insider buying pay off) | **Yes for "no sign that insider buying helped". No for "did slightly worse".** The numbers reproduce exactly, but the gap is inside the noise and flips sign when averages are used instead of middle values. |
| **IN-1 Part A** (broad screen) | **Mostly; not recomputed by me.** One company (Sempra) is priced on the wrong security. |
| **EF-1** (fund look-through) | **Yes, as description.** All three claims hold on my recomputation. The 29× and 48× figures cover 52–71% of each fund and depend on the strict spare-cash measure. |
| **AN-1** (anomaly scan) | **Not as published.** Event flags A1–A6 and number flags B5–B9 are sound mechanical leads. Flags B1–B4 are not reliable: 12 of 87 are false, including four of Nvidia's five, and five more show wrong figures. |

## Findings

### CRITICAL

**C1. AN-1 uses years-old revenue for 54 companies, which creates false flags, Nvidia's among them.** `an1/an1.py:45-55`

- `quarter_rev` takes the first revenue concept in its list that has any quarter with a year-ago match. It never checks that the quarter is recent.
- Nvidia's facts under that first concept stop at the quarter ended 2020-01-26 ($3.1B, +40.8% on the year). Its current revenue is tagged under `Revenues`: $96.2B for the quarter ended 2026-07-26, +105.9%.
- So the output compares July 2026 inventory and receivables with January 2020 revenue.

| Nvidia flag | In `an1_output.json` | With the current quarter | Raised? |
|---|---|---|---|
| B1 inventory | +111% vs revenue +41% | +111.0% vs +105.9% (5 points) | No |
| B2 receivables | +127% vs revenue +41% | +126.8% vs +105.9% (21 points) | No |
| B3 prepayments | +29% of annual revenue | +0.9% | No |
| B4 signed future revenue | $1.9B → $3.2B, passes the 10% size test | $3.2B is 0.8% of annual revenue | No |
| B7 profit vs cash | 18.3% of assets | 18.3% | Yes |

- Across the run, 12 companies carry 17 B1–B4 flags built on a revenue quarter that ended before 2026-03-31.
- **12 of the 17 are false:** Nvidia B1–B4; Belden B1 and B2; Teradyne B1 and B2; Lumentum B1; Textron B1; Ball B1; Targa B2. That is 6 of 27 B1 flags and 4 of 18 B2 flags.
- **The other 5 still qualify but show wrong figures:** Corpay B3 "195% of annual revenue" (really 83%), Comfort Systems B3 "80%" (really 14%), and the size tests behind Akamai, Alphabet and Lockheed B4.
- The page's "three or more flags" list has 12 names. Nvidia and Belden should not be on it.
- The stale-data amendment does not catch this, because it tests the balance-sheet date stored in the flag and the revenue date is not stored (`an1/AN1_AMENDMENTS.md`).
- Recomputation: `review4/work/an1_all.py`, output `review4/work/an1_all.out`.

### MAJOR

**M1. IN-1's "slightly worse" reads noise as a result.** `in1/IN1_RESULTS.md:21`, `in1/in1_page.py:125`

- The middle values are as reported: G1 −36.7% (n=915) against G0 −32.0% (n=1,306).
- **The averages point the other way:** G1 +1.9% against G0 −3.4%.
- The share beating the index is level: 35.1% against 36.0%.
- Resampling companies 2,000 times puts the gap in middle values at −6.0 points, with a 95% range of −16.4 to +4.5. Insider-bought companies come out ahead in 14% of draws.
- By date, G1 is ahead at 2020 (−31.9% against −43.9%), and G2 is ahead at 2020 and 2021.
- The supportable sentence is "no evidence that insider buying helped". "Did slightly worse … on every robustness cut" is true of the three cuts chosen, but those cuts share the same rows and are not three independent confirmations.
- Recomputation: `review4/work/in1_diag.py`, `review4/work/in1_diag2.py`.

**M2. Sempra is priced on a notes ticker, and the error flows into EF-1.** `bt1/bt1.py:135-140` (first ticker per company), used at `in1/in1.py:36-47`

- `in1_screen.json` gives Sempra the ticker SREA, a price of $18.58 and a "market value" of $12.1B (653.8M common shares × the note's price). `bt1/BT1_AMENDMENTS.md` already calls SREA a notes ticker.
- Its strict spare-cash yield is therefore −50.3%, the most extreme of any covered holding.
- In EF-1 it is the largest negative contributor in RSP and VTV and the second largest in IVV. Without it: RSP 27.3× (reported 28.8×), VTV 27.0× (28.7×), IVV 46.3× (47.8×).
- The EF-1 claims survive, but a stored market value is wrong. This is BT-1's earlier wrong-security fault, not yet fixed at its source.
- In Part C the same fault measures about 22 of 2,221 rows on a preferred share, note or bond (CHSCP 5 rows, TVE 5, ATH-PA 3, SREA 3, NGL-PC 2, CTA-PB, ACGLN, PREJF, AIZN). Dropping eight of those tickers moves the pooled figures to −36.3% against −31.7%, so Part C's answer does not depend on it.

**M3. The AN-1 amendment does more than it says, was made after the output was seen, and its script is not in the repository.** `an1/AN1_AMENDMENTS.md`

- It describes removing "companies acquired or delisted years ago". It also removes flags of live companies: Wix (cash collapse to 2025-12-31), AerCap, Andersons, Perrigo, Nike, Danaher, Baker Hughes and Level 3. Any company whose latest tagged balance is a December 2025 year-end loses its B1–B5 and B7–B9 flags.
- It says "no cut-off changed", but it adds a new date cut-off (2026-03-31) that decides which flags the owner sees.
- `tree/CLAUDE.md` puts filtering and suppression rules under change control. The amendment records no owner approval. I report this and do not resolve it.
- On reproducibility: applying the rule to `an1_output_v1.json` rebuilds `an1_output.json` **exactly**, but only after recomputing B7's date from raw data, because v1 stores none (`review4/work/an1_s4.py`).

### MINOR

**IN-1**
- **m1. "Every large company" overstates the sample.** `in1/in1_page.py:125,134`. The page says "about 680". The test measured 512 distinct companies, 402 to 466 per date; 564 of 2,785 memberships are unmeasured.
- **m2. "No ticker" is not only failures and takeovers.** `in1/IN1_RESULTS.md:6,23`. It includes companies still trading under a new SEC number: Exxon Mobil, BlackRock, Cigna, Dow, Johnson Controls, Accenture Holdings. Exxon (0.88% of IVV) is "no price" in Part A for this reason.
- **m3. The "each company once" cut lets a company sit in both groups.** `in1/in1.py:188-193`. 395 + 456 rows come from 512 companies.
- **m4. The 2021 date is missing six weeks of filings.** `in1/in1.py:128`. This is disclosed. Size: at the other dates 3 to 26 G1 companies qualify only through October–November filings; at 2021 it is 0 by construction.
- **m5. Jefferies' $643M "director" purchase is a corporate holder** (Sumitomo Mitsui), and a Form 4/A is counted alongside the Form 4. `in1/in1.py:83-86,90-92`.
- **m6.** The code keeps filings dated on T (`<=`); the plan says "before T". `in1/in1.py:170`.

**EF-1**
- **m7. "Linde plc" resolves to a dead Linde Inc record,** because both names normalise to "LINDE" and the later record overwrites the earlier. `ef1/ef1.py:85`. Linde is screened and included, but its weight (0.37% of IVV, 1.0% of QQQM, 0.9% of VTV) lands in "not evaluable".
- **m8. The "excluded" bucket holds 15 companies, not the 4 named.** `ef1/ef1.py:101`, `ef1/EF1_RESULTS.md:39`, `ef1/ef1_page.py:80`. RSP's 2.7% is 0.9% for the four and 1.9% for the eleven excluded financial firms.
- **m9. Name matching misses McDonald's, TJX, Lowe's, Williams, Marriott, PulteGroup and Charter.** `ef1/ef1.py:65-71`. Coverage is understated by about 1 point; the yields barely move (IVV 47.8× → 47.5×, RSP 28.8× → 28.4×).
- **m10. The plan's ticker matching was not built, and matches are not stored.** `ef1/EF1_PLAN.md:28-29`, `ef1/ef1.py:176`. CIBR, GRID, SKYY and SRVR carry tickers on nearly every holding. Elastic NV is missed (0.97% of CIBR). Only 15 matches per fund are kept, so the page's "the record lists the matches" is not true.
- **m11. "Broad funds are within 1–4% of their highs" leaves out two of the six broad funds.** `ef1/EF1_RESULTS.md:33`. QQQM is 11% below and IWM 8% below. The page words it correctly.
- **m12.** The page's headline 29× and 48× appear without their coverage (52% and 71%), which the plan requires next to each number. `ef1/EF1_PLAN.md:46`, `ef1/ef1_page.py:64-66`.

**AN-1**
- **m13. The same first-concept fault hides a cash flag.** `an1/an1.py:31-42,143`. ADP's cash plus short-term investments fell $7.9B → $3.3B (58%; 7.3% of assets), but the code reads a `ShortTermInvestments` series that ended in 2014. One missed B5.
- **m14. "Profits not backed by cash" is raised for loss-makers** (NuScale, Glucotrack) and for a one-off disposal gain (Vistance: 293% of assets). `an1/an1_page.py:16`. The formula is as planned; the label misleads.
- **m15. Most A5 "delisting" flags are completed takeovers or exchange moves** (Warner Bros. Discovery, Taylor Morrison, Select Medical, GM, Hilton, Kraft Heinz). `an1/an1_page.py:12`.
- **m16. B9 compares different debt concepts at the two dates for 9 of 37 flags,** and counts Kyndryl's $778M twice. `an1/an1.py:62-83`. All nine still pass like for like.
- **m17.** The page omits the screen label and distance from high that the plan promised. `an1/AN1_PLAN.md:49`.
- **m18.** "834 companies scanned" includes 119 with no filing since 2026-05-01. `an1/an1_page.py:84`.

**All three**
- **m19. The plans cite "Phase 0 §11" for Claude's authority to set rules, but that section is not in this tree.** `docs/COMPOUNDER_RESEARCH_PROGRAM_PHASE0_MAPPING.md` ends at §10 here. §11 exists at commit `26bf4a8`, which is not an ancestor of `31e4333`.

## What I confirmed

| Check | Result |
|---|---|
| IN-1 Part C pooled medians | G1 −36.69% (915), G0 −32.03% (1,306). All 2,221 rows equal the file's, with zero difference. |
| Point-in-time integrity | No trade or filing after T is used (`in1/in1.py:170`). Returns start the first trading day after T, within 7 days. |
| Role classification | Correct. The data's role strings are Director, Officer, TenPercentOwner, Other and combinations. 26 G0 rows have a 10%-owner-only buyer, correctly kept out. |
| Late-starting charts | Handled by the 7-day rule. 30 charts start after January 2017; none enters a row early. |
| Robustness cuts | Reproduce. G1 and G2 show the same −2.6% "relative to each date" figure by coincidence: both land on the same row. |
| IN-1 Part B | 77 companies, 22 with two or more officer or director buyers; every total matches my recount. The Trade Desk sentence is right ($148.1M at $23.49–$25.08, 2–4 March 2026). |
| EF-1 arithmetic | My replica reproduces all 16 funds' coverage, excluded weight and yield to four decimals. The weighted-average yield is the right formula. |
| EF-1 false matches | None found in the covered bucket across all 16 funds. |
| RSP and VTV about 29× vs IVV 48× | Holds: 28.8×, 28.7× and 47.8×; with my own matcher 28.4×, 28.7× and 47.5×. |
| Broad funds near their highs | IVV 3.7%, RSP 1.1%, VTV 1.4%, USMV 1.2% below. Holds for these four. |
| No fund concentrates the shortlist | Holds: the maximum is 6.3% (SKYY). |
| AN-1 event flags | My recount equals the file for all 834 companies. |
| AN-1 B6–B9 | My independent code raises the same 55, 11, 25 and 37 flags. |
| CoreWeave | B3, B4, B8 and B9 confirmed. B9 uses March debt because June is not tagged the same way. |
| Vistance B7 | Confirmed by formula: net income $8,193M, operating cash −$76M, assets $2,819M. |
| Excluded companies | None of the 15 appears in any IN-1 or AN-1 output. |

## Methodology observations (not findings)

- **IN-1 Part C measures a blunt signal.** Any purchase of any size in 12 months counts the same. Roughly a third to a half of large companies qualify each year, so G1 is not a rare event. The test says nothing about large or clustered purchases, smaller companies or shorter horizons.
- **Both groups trail the index by more than 30 points at the middle.** That is the larger fact in the table, and it applies to stock-picking generally, not to insiders.
- **The IN-1 plan reads the owner's message as approval of a new evaluation method** (`in1/IN1_PLAN.md:5`). `tree/CLAUDE.md` asks for explicit approval of evaluation methodology. The plan states its reading openly; whether it suffices is the owner's call.
- **EF-1's 48× for the S&P 500 depends on the strict measure.** Amazon, Alphabet, Meta and Oracle have negative or near-zero spare cash after their building programmes. Without those four, IVV is 36.6×. The results file says this; the page says it less directly.
- **The IVV and RSP gap is weighting, as the page says.** IVV's covered companies at equal weight come to 29.5×.
- **RSP's unmatched 31% is mostly companies with smaller sales,** which the universe (a sales threshold in 2017–2021) never held. Their prices could differ from the covered 52%.
- **EF-1 mixes dates:** holdings from 30 June to 31 August, company values at 10 November.
- **"Lopsided weight" is a floor.** Only 6% of IVV's covered weight and 11% of RSP's was ever underwritten.
- **AN-1 compares balance sheets at a fiscal year-end with revenue from the quarter before** for five flags (Qualcomm, Cisco, Jabil, Palo Alto, Zscaler), because year-end quarters are not tagged separately.
- **AN-1's B6 misses write-offs in fiscal years that ended before December 2025.**

## What I could not check, and departures from the brief

**Not checked**
- Raw data against its sources (no network). I did not verify file hashes against the manifest; the authors' code does.
- IN-1 Part A's screen (`compute4`): I used `in1_screen.json` as given.
- Whether each N-PORT is the fund's latest filing.
- The rendered pages: I read the page scripts, not the HTML.
- Whether Dauch (2.0×), Devon (1.8×) or Glucotrack (10×) under B8 are untagged splits; I did not read their filings.
- The BT-1 universe construction, which IN-1 inherits.
- The owner quotes cited as authority.

**Departures**
- **Stage 1 was not fully blind for EF-1.** Its inputs include IN-1 Part A's output and earlier passes' output files. I loaded them as inputs before saving `stage1.md` and recorded this there.
- **I ran four read-only git commands in `/Users/sam/investment-engine`** (`grep`, `log -1`, `merge-base --is-ancestor`, `show`, all with `--no-optional-locks`) to trace the "Phase 0 §11" reference. Nothing was changed.
- No file under `tree/` or the repository was modified. All Python ran as `python3 -I -B`.
