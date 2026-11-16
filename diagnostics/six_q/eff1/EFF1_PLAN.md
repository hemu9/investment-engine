# EFF-1: cheaper checks without lower quality (plan and acceptance tests, written before the code)

**Approval:** the owner approved all four parts on 2026-11-16 ("sure let's go ahead with all 4"). This is engineering only: no screen rule, gate, threshold, row rule or verdict changes. The sanity flags **warn**; they never withhold a company, which stays the owner's decision (D26). The SEC cap stays at 2,400, since the owner did not answer the cap question. `SHADOW_ONLY`.

## 1. Bulk SEC data (`bulk.py`)

**Source:** SEC's nightly archives `companyfacts.zip` and `submissions.zip`, two requests per refresh. They are streamed to `data/six_q/raw/sec/bulk/<date>/` and logged in the manifest like any fetch (source `sec`, so they count against the cap).

**Use.** A company's file is extracted **on demand** to `data/six_q/raw/sec/bulk/<date>/{companyfacts,submissions}/CIK##########.json`. Its manifest entry has:
- `source: sec-bulk`, which is not a request;
- the equivalent API `url`, so existing look-ups by URL find it;
- `fetched_at_utc` equal to the archive's fetch time;
- `via`, naming the archive and its hash.

Existing raw files are never overwritten.

**Where it is used:**
- UW-B's `reuse_or_get` and the weekly check's submissions refresh try a fresh archive (no older than 7 days, or 30 for submissions in the weekly check) before calling the API.
- `bulk.py extract` serves the WL-1 rebuild and studies.

**Acceptance tests:**
- **B1:** for at least 5 companies whose API files were fetched within 2 days of the archive, the extracted companyfacts hold the same facts, allowing for filings that landed in between (reported).
- **B2:** an extracted file loads through `s1.load_verified`, matching its hash.
- **B3:** no API request is made for a company served from a fresh archive (request count unchanged).
- **B4:** the archive's hash is checked before any member is extracted.

## 2. Sanity flags (`sanity.py`)

**Printed on every UW-B and WL-1 run** and stored in their records; pages are unchanged.

| Flag | Rule |
|---|---|
| `cash_above_market_value` | Tagged cash and short-term investments exceed market value |
| `net_cash_above_market_value` | Net cash exceeds market value |
| `possible_despac` | Any of: a former name with SPAC words (Acquisition, Merger, Capital Corp, Blank Check); an 8-K with item 2.01 after the latest 10-K; SIC 6770; merger filings (S-4, 425, DEFM14A) **within** a filing history shorter than 3 years. These are the D26 signals; the flag only warns. *Refined during build: (1) S1 failed on SharonAI, so merger filings with a short history were added, and a short history alone became its own flag, `short_filing_history`, since ordinary IPOs (TTAN) have short histories too; (2) the first WL-1 run flagged 15 companies, mostly established acquirers and SPAC mergers from years ago. So an 8-K item 2.01 now counts only with a short history, and a SPAC former name only if the rename came after the latest 10-K (D26 matters only until the first post-merger 10-K)* |
| `owner_cash_spike` | 12-month owner cash above 2× or below 0.5× its three-fiscal-year mean |
| `shares_mismatch` | Cover-page shares and latest diluted weighted shares differ by more than 25% |
| `annual_basis_kind` | When the basis is FY0: "current annual (no 10-Q since the 10-K)" or "fallback (a 10-Q after FY0 exists)" (D28's label; the rule is unchanged) |
| `stale_price` | Price date more than 5 days before the run date |

**Acceptance tests:**
- **S1:** SharonAI (SHAZ) and Agility (AGLT) raise `possible_despac`; UBER and ADBE do not.
- **S2:** SHAZ raises `cash_above_market_value`.
- **S3:** INTU's basis reads "current annual" and SNPS's reads "fallback".
- **S4:** every flag has a synthetic unit test.

`cpi_gaps(months, first, last)` checks the inflation series has no missing year, and the check runner fails if one does (the 2023 gap found in QD-1).

## 3. Privacy pre-commit hook

`tools/privacy_guard.py` is tracked in the repo but holds no holdings data; `.git/hooks/pre-commit` calls it, and stays local and untracked. It reads the latest `~/investment-engine-private/holdings_*.txt` and blocks a commit when the staged additions contain:
- any position's dollar value or share count in any common format;
- or a file under a private name (`holdings_*`, `watchlist.json`, `weekly_state.json`, `curiosity.json`, `results_dates.json`);
- or 15 or more different holdings tickers together with dollar amounts in one file, which looks like a portfolio dump.

Tickers alone never block, so research on held companies commits normally.

**Acceptance tests:**
- **P1:** a staged file containing a holding's value is blocked.
- **P2:** a staged file naming held tickers without values passes.
- **P3:** a copy of `watchlist.json` is blocked.
- **P4:** the hook is never bypassed (CLAUDE.md).

## 4. One-line check summaries (`checks.py`)

It runs every unit-test suite quietly, plus the privacy guard on the working tree, catalog link validity and CPI coverage. It prints one PASS/FAIL line per check, with detail only on failure, and exits non-zero on any failure.

**Acceptance test C1:** a deliberately broken test shows FAIL with its message, and the clean tree shows all PASS.
