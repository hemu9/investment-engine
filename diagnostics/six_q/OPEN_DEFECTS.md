# Known defects in the six-question code (as of 2026-11-10)

Most of these were found while checking results. None of the frozen rules has been changed: each defect is handled by withholding or labelling, or by a check run after the fact, and recorded where it was found. Fixing them in a future version (for example an SQ-4) would need the owner's approval or new frozen rules.

| # | Defect | Effect | Where found | Status |
|---|---|---|---|---|
| D1 | The Q4 debt/cash lookup uses the filing's report date. Companies with 52/53-week quarters date their XBRL balances differently: ACM's 10-Q is reported 2026-07-03, its facts end 2026-06-30 | Cash reads as "not tagged", so debt is labelled Unknown even though both are tagged. ACM has about $2.7B of debt and $1.0B of cash | Candidates debt check (`cand/debt_check.py`) | **Open.** Facts shown after the fact on the candidates page |
| D2 | Rule F6 blocks the zero-debt inference whenever the last fiscal year shows any interest expense | Debt-free companies that repaid a loan mid-year show as Unknown (TTAN) | Review 2, F1 | **Open.** Conflict recorded, not resolved |
| D3 | No check on share-count scale | A share count 1,000× too small in the SEC data (NTNX) gives absurd valuations | BS1-AM-2 | **Open.** Swept with `share_scale_check.py`; only NTNX affected, withheld |
| D4 | UW-1's "signed future revenue" (RPO) takes the latest tagged value with no age limit | Values from 2018 (FIX) and 2023 (UBER) appear as current | BK-1 results | **Open.** The candidates page hides RPO older than 400 days |
| D5 | Owner cash leaves out capitalised software | Material for TTAN (5× capex); immaterial for the 13 lopsided companies | Review 2, F3; SW-1 | **Open.** Sensitivity shown (SW-1) |
| D6 | Owner cash includes working-capital swings, such as customer prepayments | FIX's and IESC's results lean on prepayment builds | UW-2 checks; BS-1 | **Open.** The C1 check is shown wherever stress tests run |
| D7 | `completed_close` falls back to the prior day when Yahoo's daily bar has a null close late in the evening | Prices one day stale | BS1-AM-1 | **Handled for BS-1** by the closing print in the price file's metadata |
| D8 | The text reader's table-border regex backtracked exponentially | The GNRC run hung for 85 minutes | BS-1 | **Fixed.** Identical output on 85 stored documents |
| D9 | The DD-1 sentence splitter broke decimals and dropped long tables | Lost ARR growth figures; zero AECOM results | DD1-AM-2 | **Fixed** in DD-1 |

## Scope of D1/D2: every "Unknown" debt label, checked against tagged facts (`cand/debt_check_all.json`)

There are 16 Unknown labels, 8 in SQ-3 at the close and 8 in BS-1.

| Tagged facts | Companies |
|---|---|
| Large debt clearly tagged | CAT (about $30.7B long-term plus $5.5B short-term), WMB ($28.1B), CRWV ($24.9B), CEG (about $19.1B long-term plus $5.2B short-term), JCI (about $9.2B), TT ($4.6B), ACM ($2.7B), WDC (about $1.1B) |
| Little or none | IESC ($35M), SNDK ($0) |
| No standard debt concept tagged, so the label stands on the tags alone | EME, HUBS, MDB, RMBS, SHOP, TTD |

The SQ-3 Q4 labels are unchanged. These are facts for the reader.
