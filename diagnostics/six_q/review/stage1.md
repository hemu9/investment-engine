# Stage 1 notes — RECONSTRUCTION (written 2026-11-10 after the scratchpad was wiped)

STATUS: The original stage1.md was written before Stage 2 began, then lost when the session was interrupted and the
scratchpad emptied (with recompute.py, scan.py, robust.py, splitadj.py and their logs). This file is rewritten from the
reviewer's retained conversation context. At the time of THIS rewrite the reviewer had already read all outputs, results,
reading notes and commit messages, so this copy is NOT blind evidence; the ordering claim (Stage 1 findings preceded
Stage 2 reading) rests on the reviewer's account only and cannot be verified from disk.

Seen in Stage 1: CLAUDE.md, SQ1_RULES.md, SQ1_AMENDMENTS.md, SQ2_RULES.md, README.md, sixq.py, sixq2.py, sixq_fetch.py,
both test files, base_rate_extract.py, universe.json, base_rates_sales_growth.json, manifest_sixq.json, raw files.
Not seen in Stage 1: the two output JSONs, two RESULTS files, two READING files, commit bodies/diffs.
Leaks: five commit subject lines in the harness git-status block; README's phrase "defects found after the run".
Random tickers: random.seed(20261109); random.sample over 104 priced tickers minus the six named -> DDOG, AMZN.

## Conformance (code vs rules)
C-1 sixq2.py:48 cyclical test skipped only if BOTH series < 3 years; rule says EITHER.
C-2 sixq2.py:89-96 interest test checks only the first concept with a value; rule says all four. No verdict changes in data.
C-3 sixq.py:370-374 DIL from 10-Q quarter even when flows fall back to FY0; FY0 fallback when quarter missing is not in rule.
C-4 "GROWING (turned positive)" excluded from passes; rule ambiguous.
C-5 sixq.py:440 "GROWING (turned positive)" possible while FY0 annual OC/share still <= 0.
C-6 sixq2.py:183,222 annual DIL < 100,000 treated as missing; not in rule.
C-7 sixq2.py:185-186 years lacking DEP silently use strict capex in the per-share history.
C-8 B-3 "first concept with a value per period" lets the concept change between FY0 and YTD and across years (MA revenue,
    ~38 companies DEP Depreciation vs D&A; ANET/FTNT/MAR capex; BKNG SBC; SPGI OCF). Rule defect, code conforms.
C-9 YTD windows 170-190/260-280 miss 12-week-quarter filers (DPZ 168/252 days) -> stays FY0.
C-10 A-2 ignores 10-K/A, 10-KT. C-11 no excluded ticker/CIK in any of 362 manifest URLs. C-12 first request 04:57:57Z.
C-13 dead FRED parser. C-14 BLS latest-12 spans 13 calendar months (AM-2). C-15 CFLT labelled "no SEC filer".

## Rule design
Q1: sales-growth base rates vs owner-cash growth; peak-year trap (MU). Q2: first-reported DIL not split-adjusted ->
spurious DILUTING (AMZN, ANET, APH, AVGO, CMG, CPRT, CSGP, CTAS, DECK, FTNT, ISRG, KLAC, LRCX, NFLX, NOW, NVDA, ORLY,
PANW, TTD) plus IPO-year bases; single-point FY0 vs FY-5. Q3: corrupted by mixed revenue concepts (MA). Q4: heavy
investors AT_RISK (AMZN), MCD/DPZ STRETCHED; no coverage/maturity. SQ2-1: growth capex uncharged while growth assumed;
Depreciation-first is the most generous DEP. SQ2-2: margin-range test flags improving companies; revenue test fires on
divestitures (DHR, VRSK) and concept change (MA); through-cycle per-share mean not split-adjusted (LRCX, NVDA).
SQ2-3: zero-coupon converts evade interest test (DASH $2,728m); ConvertibleLongTermNotesPayable missing (AKAM, DDOG,
RBRK, ZS); de-facto debt-free left UNKNOWN (DECK, HUBS, S, SHOP, TTD, MDB, OKTA); ULTA STB ignored.

## Recomputation (own parser; USD m)
NET  TTM rev 2,733 OCF 682 capex 322 SBC 565 DEP 203 DIL 357.1m cash+sec 5,129 debt 4,442 OC -206/-87 MV 104,906 NOT_SOLVABLE
GOOGL rev 471,098 OCF 179,551 capex 159,804 SBC 30,409 DEP 27,995 DIL 12,368m cash+sec 265,098 debt 126,118 OC -10,662/121,147 MV 3,563,839 g* upkeep 9.0%
MU   FY0 rev 133,188 OCF 89,675 capex 30,712 SBC 1,333 DEP 9,420 DIL 1,143m cash+sec 43,434 debt 2,792 OC 57,630/78,922 cycle 17,613 MV 837,990 g* 0.6% / 14.7%
MA   rev 36,288 OCF 16,861 capex 779 SBC 637 DEP 1,231 DIL 876m cash 10,147 debt 23,938 OC 15,445 cycle 11,310 MV 574,490 g* 11.8% / 15.5%
MCD  rev 27,782 OCF 10,951 capex 3,460 SBC 182 DEP 1,675 DIL tagged 708.3, cover 705.78m cash 1,193 debt 39,820 OC 7,309/9,094 MV 198,636 g* 8.1% / 5.5%
DPZ  FY0 rev 4,940 OCF 792 capex 121 SBC 45 DEP 89 DIL 33.1m cash 229 debt none(SQ1)/4,886(SQ2) OC 627/659 MV 11,066 g* 2.9% / 2.3%
DDOG rev 4,278 OCF 1,268 capex 41 SBC 860 DEP 75 DIL 375.0m cash+sec 5,234 debt none tagged (converts 987) OC 367 MV 67,360 g* 31.3%
AMZN rev 797,455 OCF 168,300 capex 215,192 SBC 19,873 DEP 53,958 DIL 10,929m cash+sec 114,226 debt 181,267 OC -66,765/94,469 MV 2,917,278 g* upkeep 9.6%
