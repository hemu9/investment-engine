# Review 3, Part 2: SQ-4 (commit f39d21b)

Independent review, 2026-11-11. Frozen copy `review3/tree_sq4/`. My rerun is in `review3/sq4_run/`; scripts are `review3/scripts/sq4_driver.py` and `sq4_counter.py`. Nothing in `tree_sq4/` was written.

## Verdict

| Question | Answer |
|---|---|
| 1. Does `sixq4.py` implement exactly `SQ4_RULES.md`? | **Mostly.** Three departures: D2 is stricter than the rule, D7 is looser, and the change report leaves out fields the rules promise (M2, m1, m2) |
| 2. Can the D1 fallback or the D10b bridge pick a wrong fact? | **Yes, and it did once.** Fortinet's capex pairs a 2026 figure with a 2025 figure from a different filing whose line meant something else (M1). The D10b bridge held up in every case I tried |
| 3. Are D2 and D3 safe against false positives? | **On today's 127 companies, yes. In general, no.** Counterexamples run against the code for both (m3, m4) |
| 4. Does the change list match my rerun? | **Yes, byte for byte:** `sq4_output.json`, `SQ4_CHANGES.md` and `sq4_uw.json`. The 6 tests pass |
| 5. Do the conclusions follow? | **Yes for all three**, with one caveat on "12 lopsided" (M4) |

**Fit to update the owner pages from SQ-4?** Not yet. No CRITICAL finding, and the survivors are unchanged. Fix or label M1 and M3 first, and decide M4.

## Findings

### CRITICAL

None. 12 lopsided, survivors ADBE and GDDY, and ACM as rare growth with heavy debt all reproduce.

### MAJOR

**M1. The D1 by-date fallback built Fortinet's capex from two periods that do not match.**
- Where: `sixq4.py:93-105` (`_ytd_by_date`, taken from TF-1), reached from `sixq4.py:116`.
- Evidence, from companyfacts. In 2025 Fortinet tagged the same capex figure under two concepts: nine months $322.0M under both `PaymentsToAcquireProductiveAssets` and `PaymentsToAcquirePropertyPlantAndEquipment`. In its latest 10-Q (filed 2026-10-30) they differ: $212.8M under the property concept, with $322.0M as its prior year, and $95.8M under the productive-assets concept, with **no prior-year figure in that filing**.
- What the code did: the exact lookup and the same-filing lookup both returned nothing. The by-date fallback then took $95.8M from the 2026 filing and $322.0M from the **2025** filing. Capex for the 12 months = 364.8 + 95.8 − 322.0 = **$138.6M**.
- Recomputation: on the pair the latest filing itself gives, 364.8 + 212.8 − 322.0 = $255.6M. If the two 2026 lines are both capex, $351.4M. Owner cash is $3,127M or $3,031M, not $3,244M (3.6% to 6.6% lower).
- Effect: Fortinet's labels do not change on either figure (Q1 common growth; Q6 11.4% or 10.9% against the 10% line; bear −5.4% or −5.8%, not −5.0%). It is not lopsided either way. But `SQ4_RESULTS.md` reports it as newly "not screened out on every price test" on a number built this way.
- The same figure appears in `tf1/TF1_RESULTS.md` (Part 1 scope; added there as an addendum).
- General form: when the latest filing gives no prior-year comparative for a concept, the fallback fetches one from last year's filing. A missing comparative is often the sign that the line was redefined. The synthetic case in `sq4_counter.py` §3 reproduces it.

**M2. The change report omits market value and generous-basis owner cash, which the rules say it lists.**
- Where: `sq4_rerun.py:39-43` and `:62`; `SQ4_RULES.md`, "The rerun": "reports SQ-3 against SQ-4 for status, basis, every Q label, owner cash and market value, and lists each change".
- Evidence from my field-by-field comparison of all 127:

  | Company | Not in `SQ4_CHANGES.md` |
  |---|---|
  | LITE | market value $43.7B → $59.6B (+36%); shares 74.6M → 101.7M |
  | ACM | market value $9.42B → $9.08B; shares 133.3M → 128.6M |
  | FTNT | market value $94.5B → $91.8B |
  | FLEX, BWXT | market value −1.1%, +0.1% |
  | FIX (a lopsided candidate) | generous-basis owner cash $2,907.2M → $2,891.7M; 12-month D&A $62.4M → $77.9M (a D&A bridge) |
  | CARR | 12-month D&A $1,274M → $1,282M |

- No label changes as a result. "7 with any change" is true only for the fields the script compares. FIX and CARR do not appear at all.

**M3. D1 leaves the zero-debt inference reading exact dates, which opens a false "no debt evident" result that SQ-3 did not have.**
- Where: `sixq3.py:354-356` (the debt-like scan needs `f["end"] == bs_end`), not wrapped by `sixq4.py:138-144`.
- Mechanism: for a company whose report date differs from its XBRL date, SQ-3 could not read cash, so the label was "Unknown". SQ-4 now reads cash. If none of the listed debt concepts is tagged, the scan for other debt-like balances still finds nothing, because the dates differ. With no interest tag, the result is debt = 0.
- Demonstration on real data, altered in memory: AECOM with its listed debt concepts and interest concepts removed, leaving `DebtAndCapitalLeaseObligations` of $2,745M tagged at 2026-06-30. SQ-3 gives "Unknown: cash not tagged". SQ-4 gives **"Net cash, no debt evident"** with $1,013M (`sq4_counter.py` §7).
- Effect today: none. AECOM is the only company with a date mismatch, and its debt is read. This is a latent path.
- The rule names only `instant`, `quarter_value` and `ytd_one`, so the code matches the rule. The gap is in the rule. Reported, not resolved.

**M4. "Lopsided on price, 12" is correct under the rules, but 14 companies are still on fiscal-year figures, and one of them would qualify on its latest 12 months.**
- Where: `SQ4_RESULTS.md` lines 24-37 and its conclusion, "The fixes do not change the shortlist".
- GE Vernova stays on fiscal 2025 because only its SBC lacks a year-to-date figure. Operating cash flow and capex are tagged: 12-month owner cash is about $16.9B against $3.5B stored. With the stored market value: Q1 common growth, bear +4.9%, bull +22.7%, which meets the lopsided rule. S2 cannot be computed (under three years of history), so it is not a survivor. Cummins on the same basis is at bear +0.01%, bull +18.2%, S2 −7.9%.
- These are my figures, with SBC held at the fiscal-year value. The SQ-4 rules do not allow that, so this is not an SQ-4 error. It is a limit on what "the shortlist is unchanged" establishes. Same point as Part 1, M3.

### MINOR

| # | Where | Finding |
|---|---|---|
| m1 | `sixq4.py:168-171`; rule D2(i) | The rule says the most recent debt fact is 0 "with no later positive debt fact". The code refuses if **any** debt fact since the last 10-K date is positive. A company with debt at year-end and none at the latest quarter is refused by the code and allowed by the rule (`sq4_counter.py` §5). Stricter, so safer, but not "exactly" |
| m2 | `sixq4.py:239-243`; rule D7 | The rule uses the closing print only "if the daily bar has no close". The code uses it whenever its time is at or after 16:00 on the run date. `price_for_run` is not called by the rerun and has no test |
| m3 | `sixq4.py:167-180` | **D2 false positive (constructed).** $500M under `ConvertibleDebt`, which is outside the list; `LongTermDebtCurrent` tagged 0; year-to-date interest paid 0, as with zero-coupon convertibles. Result: zero debt. D2 does not check whether SQ-3's own debt-like scan was empty. On today's data only TTAN passes D2, and its scan was empty, so TTAN is sound. The other 11 "Unknown" labels were refused |
| m4 | `sixq4.py:158-162` | **D3 false positives on the public-float fallback (constructed).** A share price down 91% since the float date gives 0.09 and is withheld. A company whose float is 8% of its shares gives 12.5 and is withheld. The float has no age limit; 19 companies use it, all dated 2025. Nearest today: TTD 0.23, VICR 7.55, DELL 5.56. No false positive today; NTNX (0.0011) is the only company gated. The gate also passes any error under 10× |
| m5 | `sixq4.py:53-63` | `instant4` accepts any same-filing balance within 14 days. A balance tagged at a subsequent-event date and not at the balance-sheet date is taken as the balance (constructed: `ShortTermBorrowings` dated 9 days after quarter-end, `sq4_counter.py` §2). No instance today |
| m6 | `SQ4_RESULTS.md` line 24; `OPEN_DEFECTS.md` D10 | "13 companies stay on fiscal-year figures". The file then names 14, and my rerun has 14: AMKR, ANET, CEG, CMI, FCX, GEV, HWM, JCI, LEU, MLM, PWR, SNPS, TT, WMB |
| m7 | `sq4_rerun.py:101`; `sixq4.py:227-235` | `underwrite4` runs outside `patched()`, so UW-1's 12-month buybacks and dividends still use the exact-date lookup. No effect on the 12 lopsided |
| m8 | `sixq4.py:97` | The rule says the period starts "the day after the fiscal-year end". The code accepts the day after any annual period of that concept. Same result in practice |
| m9 | `test_sixq4.py` | No test for D7, for the by-date fallback, or for a D2 or D3 refusal |
| m10 | `sq4_output.json` | Adobe is still "Net cash" (+$873M). With its separately tagged current debt it is about −$724M (Part 1, M1). SQ-4 does not address this |

## Questions 4 and 5 in numbers

| Item | `tree_sq4` | My rerun |
|---|---|---|
| Companies rerun / changed | 127 / 7 | 127 / 7 (same seven) |
| `sq4_output.json`, `SQ4_CHANGES.md`, `sq4_uw.json` | | identical files |
| Green on both bases, underwritten | 40 | 40 |
| Lopsided | 12 | 12: ADBE, EQT, EXE, FIX, GDDY, IBM, IESC, INTU, SANM, SNDK, TTD, UBER |
| Survivors | ADBE, GDDY | ADBE (+7.37%, +3.23%), GDDY (+9.17%, +3.31%) |
| ACM | rare growth, heavy debt | owner cash $161.6M; Q1 rare on both bases; debt $2,717M, cash $1,013M, cover 3.1× |
| BWXT, FTNT bear | −7.2%, −5.0% | −7.24%, −4.99% (FTNT on the M1 capex) |
| D4 removals | FIX, UBER named | 9 in all: also AGX, GNRC, HUBB, NTAP, NVT, QCOM, WDC |
| D10b refusals | MLM, ANET, TT, CMI | also NTAP and COHR (D&A), which stay on 12-month figures |
| D9 | "byte-identical" | `dd1_extract.json` reproduced exactly with `textsplit.py` |

The Part 1 proposal error (CEG, TT, JCI, WMB "cash is read") is confirmed here: all four are still "Unknown: cash not tagged". `SQ4_RESULTS.md` explains three of them correctly as D11.

## Methodology observations (not findings)

- **The bridge's 2% test held.** It refused MLM ($150M against $807M) and the D&A pairs at NTAP and COHR. Because it derives the fiscal-year end from the bridged period's start, it also refuses a quarter-length period by accident, which is helpful.
- **A quarter window can stand in for a year-to-date window** in SQ-3's own lookup, when the year-to-date prior is missing. SQ-4 inherits this. I logged every lookup in my rerun: no company mixes window lengths today.
- **AECOM's nine-month SBC ($26.5M) is below its six-month SBC ($30.8M)** in the source data. Owner cash of $161.6M depends on it. Using the six-month run-rate would lower owner cash by a few million dollars; the conclusion does not move.
- **D11** (three companies' latest 10-Q missing from companyfacts) is correctly diagnosed. I confirmed there are no facts at all from those filings.
- **Commit order** matches the claims: rules 23:41:34, code and tests 23:43:30, rerun 23:45:19 (local time). BWXT's 10-K was fetched at 23:44:29.

## Conflict reported, not resolved

`SQ4_RULES.md` cites the owner's "let's do 1-3 inclusive" as approval of F-1 to F-3 in the SQ-4 proposal. `bt1/BT1_PLAN.md` line 6 cites **the same sentence** as approval of `BACKTEST_PROPOSAL.md`, adopting E-1 to E-7. In `tree_sq4/` the manifest then gains 1,216 SEC, 524 Yahoo and 1 BLS request for BT-1. The backtest proposal is evaluation methodology under change control and was marked unapproved at b13285c. Your brief confirms the SQ-4 approvals and says nothing about BT-1. I cannot tell from the record which proposal the sentence referred to, or whether it covered both. BT-1 was outside this brief and I did not review it.

## What I could not check, and departures from the brief

- The owner's approval messages themselves; I relied on your brief for SQ-4.
- Fortinet's 10-Q is not on disk, so I could not read what the $95.8M line is called. M1 rests on the tagged facts alone.
- Whether the BWXT 10-K matches the SEC's copy (no network).
- `bt1/` was not reviewed.
- **Departures:** (1) to keep `tree_sq4/` untouched, I ran `sq4_rerun.py` through a driver that points its output folder at `review3/sq4_run/`, with symbolic links to the three input files. (2) I also ran the `underwrite` mode, which you did not list, to check question 5; it made no network request. (3) I ran `test_sixq4.py` in place with `-B`; it writes nothing. (4) Read-only `git log` on `/Users/sam/investment-engine` for commit times.
