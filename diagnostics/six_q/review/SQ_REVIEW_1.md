# SQ review 1: independent adversarial review of SQ-1 and SQ-2 (record)

**Provenance**
- **Request:** on 2026-11-10 the owner asked to "fix all the weak spots and then do an indepdeent review".
- **Reviewer:** a fresh Claude agent on a **different model** from the author (reviewer: Fable 5.1, `claude-fable-5-1`; author: Opus 5.5). It ran read-only, with the brief summarized below. It is still an Anthropic model, so its agreement is **not** independent corroboration in the sense of CLAUDE.md.
- **Interruption:** the first run stopped on an API usage limit (HTTP 429). It was resumed with SendMessage after the reset. The reviewer reports that it had finished Stage 1 and begun Stage 2 before the interruption. Its scratch files were lost, so it did not "restart" Stage 1 and wrote `stage1.md` as a labelled reconstruction.
- **Blindness:** **the claim that its Stage 1 findings preceded its reading of the author's notes cannot be verified from disk.** The reviewer says so itself. It also reports two leaks before Stage 1: commit subject lines, and a README phrase mentioning "defects found after the run".
- **Author's spot-checks.** The author confirmed four claims against the raw data before recording:
  - **F1:** AMZN's annual diluted count as first reported is 510m (2020), 515m (2021), then 10,189m (2022), the 20-for-1 split. SQ-2's Q2 gives a diluted-share growth rate of 84.2% and `DILUTING`.
  - **F2:** LRCX's owner cash used is 22,962 (through-cycle) against 6,768 (TTM, upkeep basis), giving Q1 `PLAUSIBLE`.
  - **F6:** DASH carries `ConvertibleLongTermNotesPayable` of 2,728 at 2026-09-30 but is flagged "no debt evident".
  - **F4:** MCD's FY0 uses `Depreciation` (1,600) while its 10-Q year-to-date uses `DepreciationAndAmortization` (1,698 for nine months).
- **Dispositions:** none here. The author's responses are in `SQ_REVIEW_1_RESPONSE.md`, and the owner decides.
- **Files:** the reviewer's scratch notes are copied unchanged as `stage1.md` (the reconstruction) and `stage2.md`. Its scripts were lost in the interruption.
- **Status:** `SHADOW_ONLY` research record.

## Reviewer brief (summary)

- Inherit every rule in `CLAUDE.md`. The repository is read-only. Write only to a scratch directory. No git state changes, no SEC, Yahoo, BLS or FRED requests, no subagents. Label everything FACT, CALCULATION, INFERENCE or JUDGMENT.
- **Stage 1** (blind to outputs, results, reading notes and commit messages):
  - check the code against the rules;
  - assess rule-design soundness;
  - recompute 8 companies independently from the raw files, without the author's modules. The 8 are NET, GOOGL, MU, MA, MCD and DPZ, plus 2 chosen at random.
  - Save the notes before Stage 2.
- **Stage 2:**
  - compare with the outputs;
  - test robustness to hurdles of 8% and 12% and exit yields of 4% and 6%;
  - check the process claims (exclusions never requested; freezes);
  - compare with the author's reading notes, and review the labels for a beginner.

## Reviewer's report (unedited)

## 0. Your resume instruction, and why I did not follow it

You asked me to restart Stage 1 from the beginning because no notes existed. I could not do that honestly, and the premise was only partly right.

- **What had actually happened:** before the interruption I had finished Stage 1 and saved `stage1.md`, then moved into Stage 2 and read every output, results file, reading note and commit message.
- **What was lost:** the scratchpad was emptied by the interruption. `stage1.md` and my four scripts (`recompute.py`, `scan.py`, `robust.py`, `splitadj.py`) and their logs are gone.
- **Why no restart:** I am no longer blind, so a second "Stage 1" would be a pretence.
- **What I did instead:** I rewrote `stage1.md` from retained context, headed as a reconstruction, and added `stage2.md`.
- **Consequence:** the claim that my Stage 1 findings preceded my reading of the author's notes rests on my account only. Nothing on disk proves it. If you need verifiable blindness, start a fresh reviewer.

## 1. Scope compliance

- **Read:** `CLAUDE.md`; everything in `diagnostics/six_q/`; raw SEC, Yahoo and BLS files through my own parser; `git log`, `git show --stat` and `git diff` (read-only).
- **Ran:** `python3 -I` on both test files (10 and 8 pass) and on `sixq.py` and `sixq2.py`. All four output files were sha256-identical before and after; their modification times changed.
- **Wrote:** only in `/private/tmp/claude-501/-Users-sam-investment-engine/4a448710-1a53-4134-9431-674396efbc25/scratchpad/sq-review/`. It now holds only `stage1.md` (reconstruction) and `stage2.md`.
- **Network, subagents, repository writes:** none. No web access.
- **`git status --short` at the end:** `?? .claude/` only; HEAD is 57c36dd.
- **Stage 1 leaks:** the harness showed five commit subject lines (including "104 of 144 companies checked"), and `README.md` says the SQ-2 reading contains "defects found after the run".
- **Random tickers:** `random.seed(20261109)`, `random.sample` over the 104 priced tickers other than the six named, giving DDOG and AMZN.

## 2. Findings, most severe first

**F1. CRITICAL / RULE+DATA: share counts "as first reported" are not split-adjusted, so Q2 `DILUTING` is often an artefact.**
- FACT: the output gives diluted-share growth of 30–116% a year for AMZN 84%, ANET 74%, APH 33%, AVGO 63%, CMG 116%, CPRT 32%, CSGP 61%, CTAS 30%, DECK 39%, FTNT 35%, ISRG 25%, KLAC 53%, LRCX 54%, NFLX 57%, NOW 39%, NVDA 76%, ORLY 63%, PANW 51%, TTD 59%.
- FACT: raw facts show the cause. AMZN's diluted count is 510m for FY2020 and 10,827m for FY2025. KLAC tags a split ratio of 10. NOW, NFLX and ORLY restate prior years at 5x, 10x and 15x in their latest 10-K.
- INFERENCE: about 19 of the 32 SQ-2 `DILUTING` verdicts are split artefacts. A further roughly eight (DASH, DUOL, FROG, PLTR and similar) rest on an IPO-year base.
- CALCULATION: using each year's latest-filed 10-K value, six verdicts flip: AMZN, CPRT, FTNT, ISRG and TTD become `GROWING`, and CSGP becomes `SHRINKING`. FTNT would then pass SQ-2.
- This correction is a lower bound. A 10-K carries only three years, so FY−5 stays unadjusted for the other 13; I could not quantify them.
- The author's sentence "Dilution is common. 35 companies grew their diluted share count by more than 2% a year" is therefore substantially false. The author did not find this.

**F2. CRITICAL / RULE: the same split problem corrupts SQ-2's through-cycle owner cash.**
- FACT: LRCX's owner cash used is $22,962m against $6,768m trailing on the upkeep basis. That gives Q1 `PLAUSIBLE` (88.5%) and Q6 `BEATS_HURDLE` (22.8%).
- CALCULATION: with partial split adjustment it is at most $8,339m, giving `DEMANDING` (18.9%) and `INDEX_LIKE` (8.4%). The true figure is lower still.
- CALCULATION: NVDA falls from $92,516m to at most $47,429m, moving `RARE` to `VERY_RARE`.
- LRCX is kept off the pass list only by its equally spurious `DILUTING` verdict; the two errors cancel. The author did not find this.

**F3. MAJOR / RULE: the cyclical test misclassifies most of what it flags.**
- FACT: 24 companies are flagged. Seventeen are flagged only because margins moved 20 points, mostly upward (PLTR, UBER, DUOL, SHOP, GWRE and others).
- FACT: DHR and VRSK are flagged because of divestitures. MA is flagged by a pure artefact (F4).
- Effect: RDDT, OKTA, MDB and INTA become `NOT_SOLVABLE`. UBER and DUOL move from `PLAUSIBLE` to `RARE`. MA moves from `DEMANDING` to `RARE`. DHR moves to `PLAUSIBLE`.
- The author found all of this. I found it independently in Stage 1.

**F4. MAJOR / RULE: taking the first concept with a value in each period mixes concepts.**
- FACT: MA's FY2020 and FY2021 10-Ks tag gross revenue (23,616 and 29,845) under the first-listed revenue concept and net revenue (15,301 and 18,884) under `Revenues`. From FY2022 only `Revenues` exists. This produces a spurious 25.5% "fall" and a spurious 33.8% margin.
- FACT: about 38 companies take FY0 depreciation from `Depreciation` and the 10-Q year-to-date figure from a depreciation-and-amortization concept. MCD is one: FY0 1,600 against nine months of 1,698.
- FACT: the same mixing occurs for capex at ANET, FTNT and MAR, for SBC at BKNG, and for operating cash flow at SPGI.
- The author found the MA case and its reach into Q2 and Q3. The author did not report the depreciation and core-flow mixing.

**F5. MAJOR / RULE: the upkeep basis drives the headline changes and the META pass.**
- FACT: owner cash moves from −$10.7bn to $121.1bn for GOOGL, from −$66.8bn to $94.5bn for AMZN, and from $1.7bn to $82.5bn for META.
- JUDGMENT: the model assumes growth while not charging the spending that creates it. Putting `Depreciation` first in the list picks the smallest upkeep figure, which is the most generous choice.
- The author flags this clearly.

**F6. MAJOR / RULE: the debt-free inference is wrong where convertibles pay no coupon.**
- FACT: DASH has `ConvertibleLongTermNotesPayable` of $2,728m at 2026-09-30 and is flagged "no debt evident", with net cash shown as $5,982m. The verdict stays `STRONG` but the flag is false.
- FACT: that concept is not in the list, so AKAM ($7.6bn), DDOG ($987m), RBRK ($1,133m) and ZS ($1,696m) stay `UNKNOWN`.
- FACT: ULTA's $340m of short-term borrowings is ignored. Five `UNKNOWN`s are "cash not tagged" (CPRT, DHR, GDDY, NVR, SBUX).
- The author's statement that the remaining 18 "report interest expense but tag no debt concept" is wrong for those five. The author did not find the DASH error.

**F7. MAJOR / RULE: Q4 labels solvent heavy investors as distressed.**
- FACT: AMZN is `AT_RISK` in SQ-1 with $168bn of operating cash flow. MCD and DPZ are `STRETCHED`.
- JUDGMENT: net debt against three times owner cash ignores interest cover and maturities.

**F8. MAJOR / PRESENTATION: Q1 compares owner-cash growth with sales-growth base rates but presents the result as a frequency.**
- FACT: the limit is stated in rule F, but the reading note says "owner-cash growth that at least a quarter of companies their size achieved". The base rates do not measure that.

**F9. MINOR / CODE: conformance gaps, none changing a verdict in this data.**
- `sixq2.py:48` skips the cyclical test only when both series are short; the rule says either.
- `sixq2.py:89-96` checks only the first interest concept with a value; the rule says all four.
- `sixq.py:370-374` takes shares from the 10-Q even when the flows fall back to FY0.
- `sixq2.py:183-186` and `:222` treat share counts under 100,000 as missing and silently use full capex in years without depreciation. Neither is in the rule.
- "GROWING (turned positive)" is excluded from passes without the rule saying so (BKNG is affected).

**F10. MINOR / RULE: the year-to-date windows miss 12-week-quarter filers.** FACT: DPZ's quarters run 84, 168 and 252 days, so it stays on FY0 with a flag.

**F11. MINOR / PRESENTATION: CFLT is labelled "no SEC filer".** The reading note does say this was not investigated.

**F12. PROCESS: the freeze claims hold as far as git shows.**
- FACT: `SQ1_RULES.md`, `universe.json` and the base rates have no diff since 3745455.
- FACT: `SQ2_RULES.md`, `sixq2.py`, `test_sixq2.py` and `sixq.py` have no diff since 961ff44.
- FACT: `sixq.py` changes between the freeze and the SQ-1 results are exactly AM-2 to AM-6. `sixq_fetch.py` changes are AM-1 and AM-2. A three-line test change is unlisted.
- FACT: the freeze commit is timed 04:57:48Z and the first request 04:57:57Z.
- FACT: no excluded ticker or CIK appears in any of the 362 manifest URLs. Request counts are 249 SEC, 110 Yahoo, 2 BLS and 1 failed FRED.

## 3. Recomputation against the outputs

Every value below matched the author's output to the reported precision; there are no material differences to explain. Figures are USD millions except shares, price and g\*.

| | NET | GOOGL | MU | MA | MCD | DPZ | DDOG | AMZN |
|---|---|---|---|---|---|---|---|---|
| Basis | TTM | TTM | FY0 | TTM | TTM | FY0 | TTM | TTM |
| Revenue | 2,733 | 471,098 | 133,188 | 36,288 | 27,782 | 4,940 | 4,278 | 797,455 |
| Operating cash flow | 682 | 179,551 | 89,675 | 16,861 | 10,951 | 792 | 1,268 | 168,300 |
| Capex | 322 | 159,804 | 30,712 | 779 | 3,460 | 121 | 41 | 215,192 |
| SBC | 565 | 30,409 | 1,333 | 637 | 182 | 45 | 860 | 19,873 |
| Depreciation | 203 | 27,995 | 9,420 | 1,231 | 1,675 | 89 | 75 | 53,958 |
| Diluted shares (m) | 357.1 | 12,368 | 1,143 | 876 | 705.78 (cover page) | 33.1 | 375.0 | 10,929 |
| Close, 2026-11-09 | 293.75 | 288.15 | 733.15 | 655.81 | 281.44 | 334.18 | 179.62 | 266.93 |
| Cash + short-term securities | 5,129 | 265,098 | 43,434 | 10,147 | 1,193 | 229 | 5,234 | 114,226 |
| Debt | 4,442 | 126,118 | 2,792 | 23,938 | 39,820 | 4,886 (SQ-2 only) | not recognised | 181,267 |
| Owner cash, strict | −206 | −10,662 | 57,630 | 15,445 | 7,309 | 627 | 367 | −66,765 |
| Owner cash, upkeep | −87 | 121,147 | 78,922 | 15,445 | 9,094 | 659 | 367 | 94,469 |
| Market value | 104,906 | 3,563,839 | 837,990 | 574,490 | 198,636 | 11,066 | 67,360 | 2,917,278 |
| g\* strict | n/a | n/a | 0.6% | 11.8% | 8.1% | 2.9% | 31.3% | n/a |
| g\* upkeep | n/a | 9.0% | −3.3% | 11.8% | 5.5% | 2.3% | 31.3% | 9.6% |

- MU's SQ-2 figure uses the through-cycle mean of $17,613m, giving g\* of 14.7%. MA's uses $11,310m, giving 15.5%. Both match the output.
- MCD is `NOT_EVALUABLE` in SQ-1; the figures shown are on the SQ-2 cover-page share count.
- The CPI deflator matched at 0.717847.

## 4. Robustness of the SQ-2 pass list

The base list is 15: ADBE, ADP, ADSK, BR, FDS, FIX, INTU, META, PAYX, PCTY, PTC, RMD, ROL, SYK, TYL. I applied the hurdle both as the discount rate in Q1 and as the Q6 threshold.

| Scenario | Passes | Added | Dropped |
|---|---|---|---|
| Hurdle 8% | 16 | MAR | none |
| Hurdle 12% | 13 | none | PTC, SYK |
| Exit yield 4% | 16 | MAR | none |
| Exit yield 6% | 13 | none | PTC, SYK |

- **Knife-edge on the parameters:** SYK (29.7% share, 11.3% return), PTC (30.6%, 11.1%) and MAR (24.5%, 9.9%, just outside).
- **Close to the cut-offs but blocked by Q2 or Q4:** DHR, ORLY, VRSK and WM.
- **Sensitive to the owner-cash basis:** META passes on the upkeep basis only. FIX, PAYX, PCTY, RMD and SYK change slightly between bases.
- **Stable:** twelve names pass in every parameter scenario.
- JUDGMENT: the list is far more sensitive to the data defects in F1 and F2 than to the hurdle or exit yield.

## 5. Agreement with the author's reading notes

- **Both found (mine in Stage 1):** the cyclical misfires on margin improvers, DHR, VRSK and MA; MU's peak-year pass; the upkeep basis being generous for GOOGL, AMZN and META; `UNKNOWN` debt being a tagging matter.
- **Author found, I did not add to:** the per-company detail on META, and MCO's 2022 downturn as a genuine cycle.
- **I found in Stage 1, author missed:** F1, F2 (predicted in Stage 1, quantified in Stage 2), F6, the depreciation and core-flow concept mixing in F4, F9 and F10.
- **I found in Stage 2:** the "cash not tagged" miscount and the falseness of the "dilution is common" sentence.
- **Disagreement:** the author's proposed fix, using a later 10-K's comparatives, will not cure splits for FY−4 and FY−5 because a 10-K carries only three years. It needs the split ratios.

## 6. Verdict and fix list (JUDGMENT)

Not fit for a beginner to act on as it stands. The arithmetic is exactly reproducible and the process discipline is real. But Q2 is wrong for roughly a quarter of the companies, the SQ-2 cyclical layer is wrong for most of what it flags, and two errors cancel to keep LRCX off the list. The 14 names that pass both versions are a reasonable research list of mature, steady companies, and nothing more than that.

Fixes for a third version, in priority order:
1. Split-adjust all per-share history using the tagged split ratios or restated comparatives. Refuse a verdict where year-on-year share change exceeds about 50% without an explained ratio.
2. Fix one concept per item per company across FY0, year-to-date and history, and flag any switch.
3. Replace the cyclical test with a revenue fall plus recovery. Drop the margin-range trigger and handle divestitures separately.
4. Add `ConvertibleLongTermNotesPayable` and stand-alone short-term borrowings to debt. Require the absence of every debt-like balance, not only of interest, before inferring zero debt. Add a restricted-cash concept.
5. Show strict and upkeep owner cash side by side, and require both for a "pass".
6. Rename the labels: `PLAUSIBLE` to something like "sales-growth base rate ≥ 25%", `BEATS_HURDLE` to "return if upper-quartile growth", `AT_RISK` and `STRETCHED` to leverage wording, "passes" to "not screened out".
7. Fix the conformance items in F9 and widen the year-to-date windows.

## 7. Not verified

- GitHub push times (04:57:50Z and 05:21:06Z); I checked local commit times only.
- Whether SQ-2 was run before its freeze. `sixq2.pyc` is dated 21:20:56, nine seconds before the freeze commit, which is consistent with the test run but does not prove it.
- The Base Rate Book extraction against the PDF, which is not in the repository.
- Why CFLT is absent from the SEC ticker file.
- The true split-adjusted Q2 for the 13 companies I could not correct, and LRCX's and NVDA's fully adjusted figures.
- The order of my Stage 1 notes relative to Stage 2, because the original notes and scripts were lost.
