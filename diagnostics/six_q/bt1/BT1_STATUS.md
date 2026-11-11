# BT-1 status (2026-11-11, 00:08 Pacific): data collected, screen not yet run

- **Plan:** `BT1_PLAN.md` (007bdaa). Code: `bt1.py` and `test_bt1.py` (2 tests pass). Universe: `bt1_universe.json`, with a $5B threshold and 680 companies.
- **§6.1 check** (`bt1_check.json`): passed, 71 of 72 identical. The one difference, CEG, is explained by D11.
- **Downloads:**

  | Data | Status |
  |---|---|
  | Revenue frames | 19 fetched; 1 returned 404 (SalesRevenueNet CY2020; the concept was retired) |
  | CPI 2016–2022 | 1 BLS request |
  | Submissions and companyfacts | 598 each, all HTTP 200 (82 more were already on disk) |
  | Yahoo charts | 523 HTTP 200, 1 HTTP 404 |

  SEC count is 1,734 of 2,400; Yahoo 872 of 1,300.
- **Not yet done:**
  - `bt1.py screen`, then `bt1.py outcomes`;
  - writing `BT1_RESULTS.md`;
  - the independent review (E-7), which comes before results are presented to the owner as a finding.
- **Unknowns:** 157 universe companies have no current ticker, so they will be counted as unknown.
