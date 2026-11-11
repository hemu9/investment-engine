# Review 2: ServiceTitan (TTAN) underwriting

Reviewer: Claude (Fable 5.2), read-only, 2026-11-11 UTC. Scope narrowed mid-run to TTAN only. Another Anthropic model wrote the work, so agreement here is not independent corroboration in the sense of CLAUDE.md.

## Verdict

**The page is fit to read as a first look, and not fit to rely on for a buy decision.**

- The arithmetic is right. Every stored number matched my blind recomputation from the raw SEC data, and the code reproduces the stored output exactly.
- The page's main message holds: ServiceTitan has negative spare cash after stock pay, so the price cannot be tested on today's cash, and it needs years of fast growth plus lower stock pay.
- Three things on the page are wrong or tilted in the company's favour (F1–F3). None changes the main message. Together they make the price look somewhat less demanding, and the balance sheet less clear, than the filings show.
- Nothing on the page reads as a buy or sell call.

No CRITICAL findings. Three MAJOR, nine MINOR.

## Findings

Figures are USD millions unless stated.

### MAJOR

**F1. Debt is shown as "Unknown", but the filings show it is zero.**
- **Where:** `sixq3.py:329-361` (rule F6, followed correctly); `ttan_page.py:32-33` and `:84`; `TTAN_RESULTS.md` Q4 row.
- **Page statements affected:** "Debt: Unknown"; "debt can't be determined from its filings"; "its filings report interest costs but no debt figure".
- **Evidence:**
  - The 10-K tags `LongTermDebt` = 0 and `ShortTermBorrowings` = 0 at 2026-01-31, and says "As of January 31, 2026, we did not have any outstanding indebtedness."
  - The 10-Q at 2026-07-31 tags no debt line, and its tagged liabilities add up exactly to total liabilities (147.487 current, 50.993 noncurrent), leaving no room for borrowings.
  - FY2026 `RepaymentsOfDebt` is 107.0; half-year interest paid is 0.
- **Recomputation:** net cash is about 479.5. Under the SQ-3 table that is "Cash cushion, no cash generation", not "Unknown".
- **Why it happens:** the rule blocks the zero-debt inference when the last fiscal year has any interest expense (7.2, on a loan repaid during that year). The code follows the rule; the rule and the evidence disagree. Reported, not resolved.
- **Effect:** the page's own inference ("little or no debt") points the right way, but the sentence that the filings give no debt figure is false.

**F2. The "$1.02B needed" figure rests on a share count that leaves out stock awards and assumes no further dilution.**
- **Where:** `sixq3.py:217-237` (market value); `ttan_illustration.py:23-25`; `ttan_page.py:54`, `:70-75`.
- **Page statements affected:** "Market value $7.88B"; "a buyer needs ServiceTitan to make about $1.02B a year of spare cash in ten years"; the 43% / 30% / 11% column.
- **Evidence:**
  - The company is loss-making, so "diluted" shares equal basic shares (95.86m). The 10-K lists 9.30m options and stock units left out of that count, about 10%.
  - Post-listing, weighted shares grew 4.6% in a year (91.69m to 95.86m), with stock pay at 21% of revenue.
  - SQ1_RULES.md §F states this limit. The TTAN page does not.
- **Recomputation:**
  - Counting all 9.30m (an upper bound): market value about 8,646; needed spare cash about 1,121; needed share of revenue 47% / 33% / 12%.
  - If the share count also grew 2–3% a year for ten years, a per-share 10% return needs about 1,246–1,374 instead of 1,022 (13–14% of revenue in the fast-growth row).
- **Effect:** the hurdle is understated. The direction of the conclusion is unchanged.
- The page also drops "ignoring interim cash", which the record states.

**F3. Spare cash is overstated for this company because capitalised software is not deducted, and the page does not say so.**
- **Where:** `sixq3.py:30-32`, `:82-91` (frozen rule: "Capitalized software is still excluded"); `ttan_page.py:58`, `:65`.
- **Page statements affected:** "−$82M over the last 12 months"; "Before stock pay the business produces cash, about 13% of revenue".
- **Evidence:** `PaymentsToDevelopSoftware` is 19.9 over the last 12 months, five times the 4.0 of equipment capex that is deducted.
- **Recomputation:** with it deducted, spare cash is −102.3 (−9.6% of revenue, 24% worse), and cash before stock pay is 11.0% of revenue.
- **Effect:** code conforms to the rule. For ServiceTitan the omitted item is the larger part of its investment spending. The conclusion is unchanged.

### MINOR

**F4. Slowing growth is not shown.** `ttan_page.py:59-64`. "The trend is improving fast" lists three favourable items. Revenue growth was 31.3%, 25.6%, 24.5%, then 22.7% in the latest half-year. At 22.7% the third table row becomes 12.4% instead of 10.7%.

**F5. Misleading per-share figures are printed.** `uw1_page.py:80`, `:117`; `ttan_page.py:29-31`. The table shows spare cash per share going from −$8.51 to −$0.99, and "share count +44.8% a year". Most of both is the December 2024 listing, not the business. The page adds a caveat but keeps the numbers. The comparable post-listing figure (shares +4.6% in a year) is not shown.

**F6. "Unexplained share change +119%" has an explanation in the data.** `sixq3.py:260-262`. The flag is mechanically correct (42.1m to 92.4m, no split). The raw facts show the cause: 42.47m preferred shares converted at the listing. The stored flag still says "unexplained"; only the page explains it.

**F7. "The same pattern as Cloudflare" is partly supported and unsourced.** `ttan_page.py:65`. The SQ-1 record gives Cloudflare 13.2% cash before stock pay, 20.7% stock pay and −7.5% spare cash, against 12.85%, 20.6% and −7.7% here. Underneath they differ: Cloudflare's operating cash is 24.9% of revenue with 11.8% capex and $4.4bn of convertible debt. The comparison is not in `ttan_output.json` or TTAN_RESULTS.md.

**F8. The page has numbers that are not in the output file.** `ttan_page.py:1`, `:84`. The docstring says every number comes from `ttan_output.json`. Cash of 479.5, six-month interest of $0.4M and "no interest paid" are typed in. All three match the raw data (479.538, 0.371, 0).

**F9. Rounding is inconsistent.** `ttan_page.py:40`, `:63`, `:75`. 24.5% is shown as "24%" in two places and "about 25%" in the note. "Revenue grew 24% last year, to $1.06B over the last 12 months" joins the fiscal-year growth (to $961M) to the 12-month figure.

**F10. Scenario growth is compounded, where the rule says "+ 2.5%".** `uw1.py:198-200` against UW1_RULES.md. 8.48% and 12.47% instead of 8.33% and 12.23%. The first two table rows would be 43.1% and 30.3% instead of 42.5% and 29.6%.

**F11. Amended filings exist and are not mentioned.** A 10-K/A and a 10-Q/A were filed on 2026-09-08. The work uses the original 10-K. I could not see what the amendments changed.

**F12. Smaller presentation gaps.**
- RPO is shown with no year-earlier figure, and the page does not say one is missing. The 10-K text gives 492.4 at 2026-01-31 (+7.1% in six months). The company's own risk section says RPO is "not as applicable to us".
- "It isn't lopsided in your favour" (`ttan_page.py:66`): the test could not be computed, which differs from being failed.
- "Very few companies keep growing about 25% a year for ten years" is supported (3.0% of ten-year observations in its size class) but the figure is not given.
- The six-question labels (UW-1 section 7) are not on the page; Q3 "Variable margins" appears nowhere.
- No TTAN fetch script is committed, so the four requests cannot be re-run from the record. The manifest entries and hashes are consistent.

## Stage 1 against stored numbers

| Item | Stage 1 (mine) | Stored | Match |
|---|---|---|---|
| TTM revenue | 1,064.730 | 1,064.73 | yes |
| TTM operating cash flow | 140.785 | 140.785 | yes |
| TTM capex | 4.006 | 4.006 | yes |
| TTM stock-based compensation | 219.208 | 219.208 | yes |
| TTM D&A | 82.653 | 82.653 | yes |
| Owner cash (strict = upkeep) | −82.429 | −82.429 | yes |
| FY2023 revenue / gross / operating margin / owner cash | 467.7 / 56.9% / −47.4% / −258.9 | same | yes |
| FY2024 | 614.3 / 61.3% / −29.8% / −170.5 | same | yes |
| FY2025 | 771.9 / 64.9% / −29.8% / −130.5 | same | yes |
| FY2026 | 961.0 / 70.1% / −17.6% / −91.7 | same | yes |
| Diluted shares | 95.863m | 95.8632m | yes |
| Price | 82.22 live, 15:41 New York | same | yes |
| Market value | 7,881.9 | 7,881.9 | yes |
| Cash | 479.5 | not stored (typed into the page) | yes |
| Debt | 0 on the evidence | "Unknown" | **no (F1)** |
| Interest expense, TTM / six months | 3.5 / 0.37 | not stored (0.4 on the page) | yes |
| RPO | 527.4 | 527.4 | yes |
| Latest FY revenue growth | 24.5% | 24.5% | yes |
| Base / bull growth | 8.48% / 12.48% (8.33% / 12.23% additive) | 8.48% / 12.47% | yes (F10) |
| Year-10 owner cash needed | 1,022.2 | 1,022.2 | yes |
| Needed share of year-10 revenue | 42.5% / 29.6% / 10.7% | 42.54% / 29.64% / 10.73% | yes |

## Checks that passed

- Code follows TTAN_PLAN.md: unchanged `compute3` and `underwrite`; live price because the fetch was before 16:30 New York.
- TTM windows are right for a 31 January year end (two 180-day half-years from the same 10-Q).
- One concept per item across FY0, year-to-date and history.
- No look-ahead: latest filing used is dated 2026-09-08.
- No split; the split adjustment does nothing here.
- Q2 "Negative" is correct under the rules (owner cash ≤ 0 is tested first).
- A mis-dated share fact in the FY2025 10-K is not read by any TTAN path.
- The illustration's arithmetic is correct and it is labelled post hoc in the code, output, results, commit message and page.
- Raw files match their manifest hashes.

## Methodology observations (not findings)

- **Zero-debt rule.** Blocking the inference on any prior-year interest will mark as "Unknown" every company that repaid its debt during the last fiscal year.
- **Loss-makers and share counts.** Using basic shares for market value understates every loss-making company with large stock awards, which is where it matters most.
- **Stock pay at expense.** For a company whose price depends on stock pay shrinking, a view of grants against expense would add information. Not in the data used.
- **The illustration holds revenue growth and margin independent.** Stock pay falling from 21% of revenue while growth stays at 24% for ten years is a joint assumption the table does not test.
- **Size class.** TTM revenue puts TTAN in the $700–1,250M class; fiscal-year revenue would put it in the class below (689.8 in 2015 dollars). The base and bull growth rates depend on that choice.
- **Point-in-time semantics.** The record does not say which of the two CLAUDE.md semantics applies. It is a "today" analysis, so the practical effect is nil.

## Not checked, and departures from the brief

**Not checked:**
- The 10-K/A and 10-Q/A of 2026-09-08 (not on disk).
- The 10-Q document for 2026-07-31 (not on disk). F1's July figure rests on XBRL liabilities arithmetic.
- GitHub push time of the plan freeze. The local commit is two seconds before the first TTAN request.
- The Base Rate Book extraction against the PDF.
- The published page; I checked the one the builder generates.
- `test_sixq3.py` was not run.
- Treasury-method dilution; F2 gives an upper bound.

**Departures:**
- Before the scope change I had dumped raw companyfacts for ADBE, GDDY, FIX, IBM and INTU with my own parser. No output file for them was opened and nothing about them is reported.
- I read the NET block of `sixq_output.json` (SQ-1) to test the Cloudflare sentence.
- I ran read-only `git log`, `git show`, `git diff --stat` and `git status`.
- I ran Python as `python3 -I -B`; the `-B` stops bytecode being written into the repository.
- No repository file was written, no network request made, no subagent used.
- The working tree now shows a modified `manifest_sixq.json` and new `sixq3_output.json` and `SIXQ3_RESULTS.md`, timed 13:30–13:31 local on 10 November. That is the close-price run by another process. TTAN was not re-priced at the close.
