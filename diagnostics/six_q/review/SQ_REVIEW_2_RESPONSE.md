# Author's response to review 2 (ServiceTitan only)

**The review.** `SQ_REVIEW_2_TTAN.md`, `review2_stage1.md` and `review2_stage2.md` are the reviewer's files, copied unedited.
- The reviewer was Fable 5.2, read-only and without network access.
- The owner narrowed the scope to TTAN mid-run: "let's finish the review of titan. the others dont finish".
- Before the scope change, the reviewer had dumped raw facts for ADBE, GDDY, FIX, IBM and INTU. It reports nothing about them.

**Verdict (reviewer's).** Fit to read as a first look, not fit to rely on for a buy decision. No CRITICAL findings, three MAJOR, nine MINOR.

## MAJOR findings: each checked by the author against the raw files

| Finding | Author check | Action |
|---|---|---|
| F1. Debt is shown as Unknown, but the filings show it is zero | **Confirmed.** `LongTermDebt` = 0 and `ShortTermBorrowings` = 0 at 2026-01-31 (10-K). The 10-K says "As of January 31, 2026, we did not have any outstanding indebtedness." | **Conflict recorded, not resolved.** SQ-3 rule F6 is frozen; the code follows it, and the rule and the evidence disagree. The page sentence "its filings report interest costs but no debt figure" was false and has been replaced: the page now quotes the 10-K and explains the rule. The stored Q4 label is unchanged |
| F2. The hurdle uses basic shares only | **Confirmed, with a correction to the reviewer.** The reviewer's 9.30M of excluded options and stock units, called "an upper bound", leaves out 7,143,762 performance-condition RSUs. All anti-dilutive securities at 2026-01-31 total 16.44M (17.2% of 95.86M). The year-10 need rises to about $1,121M–$1,198M, and each margin in the table by 9.7%–17.2% | Page discloses the range and that future dilution would add to it. It also restores "cash paid out along the way is ignored" |
| F3. Capitalised software is not deducted | **Confirmed.** `PaymentsToDevelopSoftware` over the TTM is $19.9M. With it deducted, owner cash is −$102.3M and cash before stock pay is 11.0% of revenue | The frozen SQ-3 rule is unchanged. The page now shows both figures |

The figures come from `ttan/ttan_review2_facts.py`, which reads only data already on disk and checks every quote verbatim against the 10-K. Its output is `ttan_review2_facts.json`.

## MINOR findings

- **F4 (slowing growth).** Confirmed: 31.3%, 25.7%, 24.5%, then 22.7% in the latest half-year. Now on the page.
- **F5 (IPO-distorted per-share figures).** Already caveated on the page; left as is.
- **F6 ("unexplained" share-change flag).** The cause is the conversion of 42.47M preferred shares at listing. The stored flag is unchanged; the page explains it.
- **Other minor points** are accepted as written in the reviewer's report. They do not change the page.

**Not done.** The reviewer could not see the 10-K/A and 10-Q/A filed 2026-09-08, which are not on disk. No request has been made for them.
