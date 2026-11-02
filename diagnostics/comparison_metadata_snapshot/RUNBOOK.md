# Metadata and Snapshot Slice: Operator Runbook

**Status: NO RUN IS AUTHORIZED.**
- **Pending:** D7 (the SEC User-Agent contact) and D10 (collection).
- **Live execution is unavailable in code:** `transport.LIVE_EXECUTION_AVAILABLE = False`, and `build_live_opener` refuses.
- **What this runbook does:** describes the offline commands available now, and the commands *proposed* for a later run. That later run would need its own explicit authorization, and the code changes listed in §3, made and reviewed under it.
- **What it grants:** no authority.

**Engineering completion is not methodological adequacy, and neither is permission to execute.**

## 1. Commands available now (offline; every command imports `netblock`, so no network connection is possible)

All commands run from the repository root.

| Purpose | Command |
|---|---|
| Re-derive the candidate preregistration and reuse inventory, and report any change | `python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify` |
| Print the candidate's sha256 (to cite in a later approval record; the candidate never hashes itself) | `python3 -I diagnostics/comparison_metadata_snapshot/prereg.py hash` |
| Check the reuse inputs against the candidate (hashes only; writes nothing) | `python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py prepare --root /tmp/unused --prereg diagnostics/comparison_metadata_snapshot/candidate_preregistration.json` |
| Same check, through the pipeline | `python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py verify-prereg` |
| Transport, mocked I/O | `python3 -I diagnostics/comparison_metadata_snapshot/transport_checks.py` |
| End-to-end synthetic runs | `python3 -I diagnostics/comparison_metadata_snapshot/integration_checks.py` |
| Generated invariants | `python3 -I diagnostics/comparison_metadata_snapshot/invariant_checks.py` |
| Writers | `writers_checks.py`, `writers_review_checks.py`, `selfreview_checks.py` (same directory) |
| Preregistration tooling | `prereg_checks.py` (same directory) |
| Earlier, frozen suites | `checks.py`, `checks_r2.py`, `checks_r3.py`, `storage_checks.py`, `storage_checks_r2.py` and the `reproduce_*.py` scripts |

**A synthetic run, for rehearsal only.** Use a temporary root; the pipeline refuses the repository's run locations.

```text
python3 -I -c "import sys; sys.path.insert(0,'diagnostics/comparison_metadata_snapshot'); import netblock, synthetic_campaign as S; S.build('/tmp/rehearsal')"
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run    --root /tmp/rehearsal --prereg /tmp/rehearsal/synthetic_prereg.json --session S1 --synthetic /tmp/rehearsal/script.json
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py render --root /tmp/rehearsal --prereg /tmp/rehearsal/synthetic_prereg.json
```

## 2. Refusals and what to do

**Every refusal writes nothing. Do not work around one:**
- do not edit or delete ledger lines, raw files or partial files;
- do not start a new run, or choose a new session ID, to bypass a refusal;
- starting a new run never resets recorded consumption.

| Refusal (exit 3 unless noted) | Meaning | Operator action |
|---|---|---|
| `LIVE_EXECUTION_UNAVAILABLE` (exit 4) | D7 or D10 is not in place | Stop. Nothing to do until authorized |
| `SYNTHETIC_MODE_REQUIRES_A_SYNTHETIC_PREREGISTRATION` | A real preregistration was given to the synthetic mode | Stop |
| `REAL_RUN_LOCATION` | A synthetic command targeted the repository's run locations | Use a temporary root |
| `SESSION_ID_REUSED <id>` | That session ID was already used in this run, closed or interrupted | Choose a new, unused ID. Reuse never erases an unknown |
| `INCOMPATIBLE_RUN: <field>` | Identity, authorization, configuration, T, cases or pins differ from the run's binding | Stop and report. No migration is approved |
| `LEDGER_DEFECT`, `SESSION_DEFECT`, `STORE_DEFECT` | Malformed, truncated, altered or duplicate records, or a missing or altered body | Stop and report. Preserve every byte |
| `ORPHAN_STORE` | Raw files exist without a ledger | Stop and report |
| `REUSE_INPUT_CHANGED <url>` | A reuse input's verification differs from what an earlier session recorded | Stop and report. No fresh substitution |
| `TIMELINE_REGRESSION` | `--t0` is earlier than the ledger's last recorded time | Omit `--t0`; it defaults to the recorded timeline |

**After any crash:**
- **The interrupted attempt and the unclosed session stay unknown.** Every later session under the same authorization sends no request: its items are `STOPPED: ACCOUNTING_UNKNOWN`.
- **Completed work is still recovered and rendered,** and the report marks the run `INCOMPLETE_RUN` and each affected case `RUN INCOMPLETE FOR THIS CASE`.
- **Resolving the unknowns needs an owner accounting disposition.** None exists, and none is implemented.

## 3. Proposed commands for a later authorized run (NOT executable now)

**Prerequisites,** each an owner decision or a reviewed change made under that authorization:
1. **D7:** a declared SEC User-Agent contact. `transport.validate_user_agent` rejects the placeholder.
2. **D10:** a collection authorization naming the frozen preregistration by its sha256, which `prereg.py hash` prints.
3. **The candidate's unresolved items** must be answered, or explicitly accepted as unresolved: Q-CE, Q-FP, Q-RA, Q-RD, Q-TO and R-TO (`READINESS_REPORT.md` §5).
4. **The execution freeze** must be created from the reviewed candidate. That would add `run_id`, `authorization` and the D7 contact, which the candidate deliberately lacks, and it is then frozen.
5. **A reviewed change, made under D10,** that:
   - enables `LIVE_EXECUTION_AVAILABLE`, with an authorization verifier in `build_live_opener` (`NoRedirect`, an empty `ProxyHandler`, the D7 User-Agent);
   - wires the live clock and sleeper (`time.monotonic`, `time.sleep`) into `pipeline.py run --live`;
   - permits the approved run locations of proposal §4 (`data/comparison_metadata_snapshot/raw/<run_id>/` and `diagnostics/comparison_metadata_snapshot/`), which the pipeline refuses today;
   - gives the writers a real-run label in place of the synthetic one.

**Then, proposed:**

```text
python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify                       # must print UNCHANGED
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py prepare --root . --prereg <frozen preregistration>
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run --root . --prereg <frozen preregistration> --session S1 --live
#   resume after a clean stop with a NEW session ID; --t0 is taken from the ledger:
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run --root . --prereg <frozen preregistration> --session S2 --live
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py render --root . --prereg <frozen preregistration>
```

**Inputs:**
- the frozen preregistration;
- the s0b3 fetch manifest (sha256 `e176e231…`) and its local raw files, for R1 reuse, with the 84 entries listed in `input_verification.md`;
- the approved D6 configuration;
- T = 2026-10-01T00:00:00Z;
- the 13-issuer census, in its fixed order.

**Stop points:**
- **Any refusal.**
- **Any `INCOMPLETE_RUN`** with unknown consumption.
- **The end of M1b.** Nothing beyond M1a → M2 → M1b is implemented or authorized.
