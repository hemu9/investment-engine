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

- **Q-CE:** Census E (disclosure only): no preregistration-metadata source fixes it. Protocol §2.1 says it is 'recorded beside the selected E for comparison only'. Accepted as unresolved for this run (see owner_questions): it is rendered UNRESOLVED and never substituted.
- **Q-UA:** D7: the SEC User-Agent contact. Not supplied; it must come from the owner (a real name and monitored address). The s0b3 vintage itself was retrieved with the placeholder User-Agent recorded in its manifest.
- **E-1:** Enabling live execution in code (transport.LIVE_EXECUTION_AVAILABLE). Approved on 2026-11-03 under the owner's delegation, but this environment's permission system refused the change as a security weakening, so it was not made. It returns to the owner.
- **D10:** Collection is not authorized. This candidate authorizes no run.

Build problems: none
