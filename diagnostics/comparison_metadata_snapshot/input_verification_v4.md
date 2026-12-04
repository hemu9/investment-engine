# Reuse-input verification (preparation only)

**Hash and size checks only. No response body was parsed or interpreted. This report authorizes no run.**

- s0b3 manifest `diagnostics/s0b3_restatement_incidence/fetch_manifest.json`: sha256 `e176e231d8b9cbe33ac56f60c2b14696706e4c54f84e754f2edb6c9d1332b672`, matches: True
- Retrieved 2026-10-11T01:43:28+00:00 to 2026-10-11T01:45:11+00:00 (retrieval time, not public availability)
- Recorded User-Agent: `investment-engine-research contact@example.com` (see Q-UA)
- Status counts: {'VERIFIED': 78, 'VERIFIED_NO_BODY': 6}
- Disagreements between this check and harness_r3.verify_reuse: none

| Case | Submissions record | Archive pages | Revenue concepts |
|---|---|---|---|
| AAPL | VERIFIED x1 | none recorded | VERIFIED x2 |
| AMGN | VERIFIED x1 | none recorded | VERIFIED x2 |
| DOW | VERIFIED x1 | none recorded | VERIFIED x1, VERIFIED_NO_BODY x1 |
| HD | VERIFIED x1 | none recorded | VERIFIED x2 |
| HON | VERIFIED x1 | none recorded | VERIFIED x2 |
| JNJ | VERIFIED x1 | none recorded | VERIFIED x2 |
| JPM | VERIFIED x1 | VERIFIED x42 | VERIFIED x1, VERIFIED_NO_BODY x1 |
| MCD | VERIFIED x1 | none recorded | VERIFIED x1, VERIFIED_NO_BODY x1 |
| MRK | VERIFIED x1 | none recorded | VERIFIED x1, VERIFIED_NO_BODY x1 |
| SMG | VERIFIED x1 | VERIFIED x1 | VERIFIED x2 |
| TRV | VERIFIED x1 | none recorded | VERIFIED x1, VERIFIED_NO_BODY x1 |
| UNH | VERIFIED x1 | VERIFIED x1 | VERIFIED x1, VERIFIED_NO_BODY x1 |
| WMT | VERIFIED x1 | VERIFIED x1 | VERIFIED x2 |

## Unresolved

- **Q-CE:** Census E (disclosure only): no preregistration-metadata source fixes it. Protocol §2.1 says it is 'recorded beside the selected E for comparison only'. Which recorded artifact and field is it?
- **Q-FP:** Archive pages named by a reused submissions record but absent from the s0b3 set are fetched fresh (R1). They cannot be enumerated without parsing the record, so they are decided at execution.
- **Q-UA:** D7: the SEC User-Agent contact. Not supplied. The s0b3 vintage itself was retrieved with the placeholder User-Agent recorded in its manifest.
- **Q-RA:** Retry-After: recorded, not obeyed; the approved backoff is 2 s then 4 s.
- **Q-RD:** Redirects: not followed; a 3xx is a final UNAVAILABLE ('any other HTTP status is final').
- **Q-TO:** Timeout semantics: provisionally 30 s per blocking socket operation and 30 s total per attempt, checked before each body read; a read in progress is not interrupted, and a body that completes after 30 s is treated as a timeout and retried. Accounting is separate and settled: the time actually consumed is accounted in full whatever the timeout does (R-TO repaired 2026-11-02).
- **D10:** Collection is not authorized. This candidate authorizes no run.

Build problems: none
