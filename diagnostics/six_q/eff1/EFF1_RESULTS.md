# EFF-1 results: cheaper checks, same quality

**Plan:** `EFF1_PLAN.md`, written before the code; refinements during the build are marked in it. `SHADOW_ONLY`. No screen rule, gate, threshold, row rule or verdict changed.

| Part | Built | Acceptance |
|---|---|---|
| 1. Bulk SEC data | `bulk.py`: `companyfacts.zip` (1.43 GB) and `submissions.zip` (1.58 GB), 20,588 companies, for **2 requests**. On-demand extraction is logged as `sec-bulk` (not a request). UW-B uses an archive up to 7 days old before the API. The weekly check reads archive members in memory, so the tracked manifest never shows them (D30) | **B1:** 8 companies fetched by API the same day hold identical fact sets (Adobe 28,972 of 28,972). **B2:** files load through the hash check. **B3:** an unseen company is served with 0 requests. **B4:** the archive hash is checked before extraction |
| 2. Sanity flags | `sanity.py`, on every UW-B run (stored and printed as `CHECK` lines) and every WL-1 pool run. Warnings only | **S1–S4** pass. The WL-1 pool's de-SPAC flag fires only on SharonAI after the rule was narrowed (see below). Candidates, near misses and eligibility are unchanged (ADBE, GDDY; IBM 11.7%, EQT 18.0%; 75 eligible) |
| 3. Privacy guard | `tools/privacy_guard.py` (tracked, no holdings data) and a local `.git/hooks/pre-commit` | **P1:** a value is blocked. **P2:** tickers alone pass. **P3:** a private file name is blocked |
| 4. Check runner | `checks.py`: 12 test suites, the privacy guard, catalog links, inflation coverage and 25 sampled raw-file hashes, one line each | **C1:** a deliberately broken test shows FAIL with its message; the clean tree shows ALL PASS |

## What the new checks caught on their first runs

1. **The privacy guard blocked its own source file.** I had used the owner's real position value as a docstring example. It was replaced with a made-up number before any commit; nothing was published.
2. **The check runner found a broken catalog link.** Intel's page was stored under the key `INTC` instead of its run file, so the catalog never showed it. Repaired (D31).
3. **The first de-SPAC rule was too noisy.** It flagged 15 pool companies:
   - ten were ordinary acquisitions (an 8-K item 2.01);
   - four were SPAC mergers from 2008–2022 that have filed annual reports since.

   It now counts an 8-K item 2.01 only with a filing history under 3 years, and a SPAC former name only if the rename came after the latest 10-K. Of the pool, only SharonAI is flagged, and the earlier check confirmed Agility is flagged too.

## Cost from now on

| Task | Cost |
|---|---|
| Quarterly re-scan | 2 SEC requests for all companies' facts and filings, instead of about 2 per company |
| A UW-B run within a week of an archive | Requests only for the 10-K text, the results release and the price |
| Weekly check | About 5 SEC and about 13 Yahoo requests, as before |
| SEC cap | 2,315 of 2,400 used; unchanged at the owner's choice |

`checks.py` takes about 10 seconds.
