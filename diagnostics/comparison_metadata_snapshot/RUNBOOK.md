# Metadata and Snapshot Slice: Operator Runbook

**Revision of 2026-11-02 (current), amended 2026-11-03.** The runbook of 2026-11-01 (dec43ae) is kept verbatim at the end as the dated record; its commands no longer run as written.

**Amendments of 2026-11-03 (self-review rounds 7 to 11, `reproduce_selfreview7.py`, `reproduce_selfreview9.py`, `reproduce_selfreview10.py` and `reproduce_selfreview11.py`; marked below):**
- the candidate is now `candidate_preregistration_v8.json` (round 11). It records the owner questions decided on 2026-11-03 under the owner's delegation (`DECISION_PACKET.md` §0). Versions 7 to 2 are kept, but their pins of changed source files no longer match;
- E-1 is now a one-line change for the owner: `LIVE_EXECUTION_AVAILABLE = True` in `transport.py`, then `prereg.py build`. The module texts and checks follow the flag's state. (Round 11) the candidate version follows the flag, so the build writes version 9 with no other code change (`DECISION_PACKET.md` §1.1);
- (round 11) every session and render compares the cached bytecode of each loaded repository source module with its source, and refuses a difference (`CACHED_BYTECODE_MISMATCH`, §4);
- (round 11) `prereg.py freeze` refuses until E-1 is made and every pinned file is committed as it is. It also refuses a User-Agent with no e-mail address, or with one at a reserved domain (§3);
- (Q-CB, decided 2026-11-03) a live session now stops itself cleanly after attempts on 3 different items in a row end in `timeout`, `connection` or HTTP 403 (§3). E-1 was approved under the same delegation, but the environment's permission system refused the change, so live execution remains unavailable;
- (round 10) the check suites never send anything, whatever the live-execution flag says. Checks that reach the real live I/O stop at a sentinel before the network block could be lifted, and a test candidate or location is never combined with the real live I/O;
- (round 9) a real candidate or freeze is refused unless the process was started with `python3 -I`, and a live run is refused when the TLS trust store is set through `SSL_CERT_FILE` or `SSL_CERT_DIR` or holds no CA certificate. The §3 pre-flight for the trust store is now also enforced;
- `--t0` is refused in live mode: a live session always continues the recorded timeline;
- run IDs and session IDs must be plain names (letters, digits, `.`, `_`, `-`; starting with a letter or digit). An authorization ID must be one printable line;
- a freeze or authorization record with a duplicated JSON key is refused;
- a file named like a standard-library module in the repository's import directories is refused, and loaded modules count whatever their file type;
- SIGHUP (the terminal closed, or a remote session dropped) stops cleanly, like Ctrl-C;
- §3 adds local pre-flight checks, a one-request first session and bounded later sessions. A systemic failure (no network, name resolution, the TLS trust store, a rejected User-Agent) would otherwise turn every remaining attempt into a counted failure (`DECISION_PACKET.md` Q-CB).

**Status: NO RUN IS AUTHORIZED.**
- **Pending:** D7 (the SEC User-Agent contact), the E-1 change (one line, the owner's), an execution freeze and D10. See `DECISION_PACKET.md`. (Amended 2026-11-03: Q-TO was decided under the owner's delegation, `DECISION_PACKET.md` §0.)
- **Live execution is unavailable in code:** `transport.LIVE_EXECUTION_AVAILABLE = False`. With a valid freeze and authorization record, `run --live` exits 4 before anything is written.
- **What this runbook does:** describes the offline commands available now, and the commands *proposed* for a later run.
- **What it grants:** no authority. Engineering completion is not methodological adequacy, and neither is permission to execute.

**Three documents, kept distinct:**
- **Candidate** (`candidate_preregistration_v8.json`, then version 9 after E-1; amended 2026-11-03): reviewed inputs and pins. It is never executable.
- **Execution freeze:** the candidate embedded unchanged, plus the run ID and the D7 contact. It authorizes nothing.
- **Authorization record:** the owner's D10, naming the freeze's sha256 (`DECISION_PACKET.md` §5).

**Every command imports `netblock`.** No command can open a network connection, except a live session after the enabled opener exists.

## 1. Commands available now (offline)

All commands run from the repository root.

| Purpose | Command |
|---|---|
| Re-derive the candidate and the reuse inventory, and report any change | `python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify` |
| Print the candidate's sha256 | `python3 -I diagnostics/comparison_metadata_snapshot/prereg.py hash` |
| Check the candidate at the point of use: pins, loaded modules, runtime, configuration, re-derivation and reuse states. Writes nothing | `python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py prepare --root <any temporary directory> --prereg diagnostics/comparison_metadata_snapshot/candidate_preregistration_v7.json` |
| Integrated acceptance: 200 MB, timing, crashes, refusals, publication, live path with doubles, operator stops | `python3 -I diagnostics/comparison_metadata_snapshot/acceptance_checks.py` |
| Earlier suites, revised for the new interface | `transport_checks.py`, `integration_checks.py`, `invariant_checks.py`, `selfreview_checks.py`, `writers_checks.py`, `writers_review_checks.py`, `prereg_checks.py` (same directory) |
| Reproductions of this campaign's defects | `reproduce_timing.py`, `reproduce_controls.py`, `reproduce_selfreview4.py`, `reproduce_selfreview5.py`, `reproduce_selfreview6.py`, and (2026-11-03) `reproduce_selfreview7.py`, `reproduce_selfreview9.py` and `reproduce_selfreview10.py` |
| What the suites would do once live execution is enabled (2026-11-03): E-1 simulated in a scratch worktree, with the network block kept in place. It lists the checks the E-1 change must revise | `python3 -I diagnostics/comparison_metadata_snapshot/e1_simulation_checks.py` |
| Frozen suites and reproductions | `checks.py`, `checks_r2.py`, `checks_r3.py`, `storage_checks.py`, `storage_checks_r2.py`, `reproduce_r1.py`, `reproduce_r2.py`, `reproduce_storage_r1.py`, `reproduce_writers_r1.py`. `reproduce_selfreview.py` to `reproduce_selfreview3.py` run only at dec43ae, because they import that era's pipeline |

**Today `prepare` on the candidate must print** `"refusals_at_this_point": []` and `"reuse_states": {"NO_SUCH_CONCEPT": 6, "REUSED_BODY": 78}`. Anything else means a pinned file, the runtime or an input has changed.

## 2. A synthetic rehearsal, through the same entry points

**Use a temporary root.** Synthetic documents are refused at the repository's run locations.

```text
python3 -I -c "import sys; sys.path.insert(0,'diagnostics/comparison_metadata_snapshot'); import netblock, synthetic_chain as S; print(S.build('/tmp/rehearsal'))"
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run    --root /tmp/rehearsal --prereg /tmp/rehearsal/synthetic_freeze.json --authorization-record /tmp/rehearsal/synthetic_authorization.json --session S1 --synthetic /tmp/rehearsal/script.json
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py render --root /tmp/rehearsal --prereg /tmp/rehearsal/synthetic_freeze.json
```

**The build produces a chain.** `synthetic_chain.build` writes a synthetic candidate, a freeze and a SYNTHETIC TEST authorization record. **None is an owner decision.**

**Rehearsal options:**
- `build(..., timing={"sleep_overshoot": 1.0, "store_delay": 0.5, "ledger_delay": {"attempt_start": 1.5}}, config={...})` adds timing doubles and synthetic limits.
- `--stop-after N` stops a session cleanly after N requests.
- `--t0 X` (synthetic only) starts the session's fake clock at X, which may not be earlier than the ledger's last record.

## 3. Proposed commands for a later authorized run (NOT executable now)

**Prerequisites:** `DECISION_PACKET.md` §1, steps 1–5. The freeze is written to `diagnostics/comparison_metadata_snapshot/preregistration.json` by:

```text
python3 -I diagnostics/comparison_metadata_snapshot/prereg.py freeze --run-id <RUN_ID> --user-agent-file <file holding the D7 string> --out diagnostics/comparison_metadata_snapshot/preregistration.json
```

The freeze command refuses unless the candidate re-derives byte-for-byte, and refuses the placeholder User-Agent. It is create-only, and it prints the freeze's sha256 for D10. **The run ID must be a plain name** (amended 2026-11-03): letters, digits, `.`, `_` and `-`, starting with a letter or digit, at most 100 characters. It names the raw-file directory.

**Order, and what the freeze command refuses (amended 2026-11-03, round 11):**
1. E-1 is made (`DECISION_PACKET.md` §1.1).
2. `prereg.py build` writes candidate version 9, and the suites run.
3. The E-1 change and version 9 are committed and pushed.
4. Only then does `freeze` run; the freeze file is committed afterwards.

`freeze` refuses, writing nothing:
- `LIVE_EXECUTION_UNAVAILABLE_IN_CODE`: E-1 has not been made.
- `PINNED_FILE_NOT_COMMITTED <path>`: a pinned file, the candidate or its input verification is changed against HEAD (staged or not), untracked or ignored. `GIT_STATE_UNKNOWN`: git could not report.
- `USER_AGENT_NO_EMAIL_ADDRESS`, `USER_AGENT_RESERVED_DOMAIN <domain>`: the D7 string has no e-mail address, or has one at a domain reserved for documentation or testing.

On success it prints the sha256, the run ID and the commit. The D10 record cites the sha256 and run ID, and the commit should be the reviewed PR head.

**Before the first live session (amended 2026-11-03; local checks only, no request is sent):**
- the TLS trust store loads: `python3 -I -c "import ssl; print(ssl.create_default_context().cert_store_stats())"` must show `x509_ca` greater than 0, and the environment variables `SSL_CERT_FILE` and `SSL_CERT_DIR` must be unset (round 9: `prepare` and `run` on a live freeze now refuse otherwise);
- the machine must not sleep during a session, because sleep counts toward elapsed time: prefix each `run` command with `caffeinate -i`;
- the machine runs on mains power, because power loss is outside the storage guarantees (process deaths only);
- the repository's volume has at least 1 GB free (`df -h .`). The run may store up to 200 MB of fresh bodies plus partial bodies, the ledger and the artifacts, and a full disk mid-session would end the process inside an attempt, leaving its consumption unknown.

**First live session: one request; then bounded sessions** (amended 2026-11-03). Each attempt counts against the limits whatever its outcome, and a non-200 status other than 429 or 5xx is final for its item (proposal §5.2).
- **S1:** run with `--stop-after 1`, then list what the attempts recorded:

  ```text
  python3 -I -c "import json; [print(r['session'], r['outcome'], r['bytes'], r['url']) for r in (json.loads(l) for l in open('diagnostics/comparison_metadata_snapshot/ledger.jsonl')) if r['type'] == 'attempt_end']"
  ```

  Continue only if S1's attempt shows `ok`, or `404` for a companyconcept URL (a recorded `NO_SUCH_CONCEPT`).
- **Later sessions:** add `--stop-after 50` and list the attempts again between sessions. Stop and report on any `403`, or on `timeout` or `connection` outcomes for two different items in a row.
- **Automatic stop (Q-CB, 2026-11-03):** when attempts on 3 different items in a row end in `timeout`, `connection` or `403`, the session stops itself cleanly. It prints `"status": "STOPPED_CLEANLY"` and `"systemic_stop": [the items]`, and the ledger records `systemic_stop`. Stop and report. Start another session only after the cause (network, name resolution, TLS trust or a rejected User-Agent) is understood and fixed. The failed items keep their recorded outcomes, and a 403 stays final.

**Then, from the repository root, which is the only approved live run location (D8):**

```text
python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify          # must print UNCHANGED
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py prepare --root . --prereg diagnostics/comparison_metadata_snapshot/preregistration.json --authorization-record <D10 record>
#   must print "refusals_at_this_point": [] and "reuse_states": {"NO_SUCH_CONCEPT": 6, "REUSED_BODY": 78}; otherwise stop and report
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run --root . --prereg diagnostics/comparison_metadata_snapshot/preregistration.json --authorization-record <D10 record> --session S1 --live
#   to stop cleanly: press Ctrl-C ONCE (or send SIGTERM). The attempt in flight completes and is recorded, then the
#   session stops ("status": "STOPPED_CLEANLY", "operator_stop": "SIGINT"). A SECOND Ctrl-C aborts inside the attempt:
#   its consumption becomes unknown and the run can never send again.
#   (amended 2026-11-03) closing the terminal, or a dropped remote session (SIGHUP), also stops cleanly; the final
#   summary may then not be printed. The ledger records the stop; `prepare` shows the run's state.
#   resume with a NEW session ID (a plain name); t0 continues from the ledger (--t0 is refused in live mode):
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run --root . --prereg diagnostics/comparison_metadata_snapshot/preregistration.json --authorization-record <D10 record> --session S2 --live
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py render --root . --prereg diagnostics/comparison_metadata_snapshot/preregistration.json
#   rendering closes the run: no further session is accepted
```

**Every session and every render re-verifies at the point of use,** whatever an earlier `verify` or `prepare` said:
- the freeze, and the authorization record naming it and the run;
- every code pin and every loaded repository module, whatever its file type; and (2026-11-03) that no file in the repository's import directories carries a standard-library module's name;
- (round 11) that the cached bytecode of each loaded repository source module was compiled from that source;
- the input pins and the runtime (CPython 3.14.5, darwin);
- the approved D6 configuration and T, and the candidate's re-derivation from its recorded sources;
- the User-Agent and the run location;
- that no artifact has been published.

**What gets written, and where (D8):**
- **Raw files:** `data/comparison_metadata_snapshot/raw/<run_id>/` (git-ignored).
- **Run artifacts:** `diagnostics/comparison_metadata_snapshot/`: `ledger.jsonl`, `manifest.json`, `facts.jsonl`, `report.md` and `artifacts.complete.json`. They are committed by a person after review; the tool commits nothing.

**Stop points:**
- any refusal;
- `prepare` showing anything other than the expected states;
- any `INCOMPLETE_RUN` with unknown consumption;
- a session stopped by the systemic-failure stop (`systemic_stop`, Q-CB);
- the end of M1b. Nothing beyond M1a → M2 → M1b is implemented or authorized.

**Exit codes:** 0 done (including a clean stop), 2 usage, 3 refused, 4 live execution unavailable. A process killed inside an attempt exits non-zero, and its consumption stays unknown.

**One process at a time.** No lock prevents two concurrent sessions on one run, and concurrent writers are not supported.

## 4. Refusals and what to do

**Every refusal writes nothing. Do not work around one:**
- do not edit or delete ledger lines, raw files, partial files or artifacts;
- do not choose a new session ID, run ID or authorization to bypass a refusal;
- nothing resets recorded consumption.

| Refusal (exit 3 unless noted) | Meaning | Operator action |
|---|---|---|
| `LIVE_EXECUTION_UNAVAILABLE…` (exit 4) | Every check passed, but live I/O is not enabled | Stop. Nothing to do until E-1 and D10 |
| `LIVE_CLOCK_UNAVAILABLE…` (exit 4) | The platform has no monotonic clock that continues during sleep | Stop. Use the pinned platform |
| `CANDIDATE_IS_NOT_AN_EXECUTION_FREEZE`, `NOT_AN_EXECUTION_FREEZE`, `FREEZE_INCONSISTENT: …` | The wrong document, or an edited freeze | Stop. Use the reviewed freeze named in D10 |
| `PREREGISTRATION_UNREADABLE DUPLICATE_KEY […]`, `AUTHORIZATION_RECORD_UNREADABLE DUPLICATE_KEY […]` (2026-11-03) | A key appears twice in one JSON object, so what a reader sees first need not be what runs | Stop and report. Do not edit a reviewed document; the owner corrects the authorization record |
| `RUN_ID_NOT_A_PLAIN_NAME` (2026-11-03) | The freeze's run ID is not a plain name; it would name a directory outside the raw store | Stop. Needs a new freeze |
| `AUTHORIZATION_ID_MALFORMED` (2026-11-03) | The authorization ID contains a line break or another control character, or exceeds 200 characters | Stop and report to the owner |
| `AUTHORIZATION_RECORD_MISSING`, `…_MALFORMED`, `…_NAMES_ANOTHER_FREEZE`, `…_NAMES_ANOTHER_RUN`, `…_SYNTHETIC_FLAG_DIFFERS`, `AUTHORIZATION_ID_MISSING` | The D10 record does not match this freeze and run | Stop and report |
| `CODE_PIN_MISMATCH <file>`, `CODE_PIN_MISSING_FILE <file>`, `UNPINNED_MODULE_LOADED <file>` | Source differs from the freeze | Stop and report. Never run modified code under an existing freeze |
| `CACHED_BYTECODE_MISMATCH <file>` (2026-11-03, round 11) | The source matches its pin, but the interpreter would run cached bytecode compiled from other source | Stop and report. After review, deleting the `__pycache__` directory that holds it makes the interpreter recompile from the pinned source |
| `STDLIB_NAME_SHADOWED <file>` (2026-11-03) | A file or package in the repository's import directories has a standard-library module's name; a later import would load it instead of the standard library | Stop and report. Do not delete it to proceed without review |
| `ISOLATED_MODE_REQUIRED (python3 -I)` (2026-11-03, round 9) | A real candidate or freeze was checked in a process not started with `python3 -I` | Rerun the command exactly as written, with `-I` |
| `TEST_HOOKS_WITH_REAL_LIVE_IO` (2026-11-03, round 10) | A test-substituted candidate deriver or run location was combined with the real live I/O. Only a test can cause this | Stop and report |
| `TLS_TRUST_SET_BY_ENVIRONMENT <variable>`, `TLS_TRUST_STORE_EMPTY` (2026-11-03, round 9) | The TLS trust store is set through the environment, or holds no CA certificate, so certificate checks would not use the reviewed store or would fail on every attempt | Unset the variable, or repair the platform's trust store; stop and report if unsure |
| `INPUT_PIN_MISMATCH <file>`, `INPUT_PIN_MISSING_FILE <file>`, `RUNTIME_MISMATCH …` | An input, or the interpreter or platform, differs from the freeze | Stop and report |
| `CONFIGURATION_NOT_APPROVED_D6`, `T_DIFFERS`, `CANDIDATE_NOT_REDERIVED: <field>` | The frozen candidate no longer matches the approved configuration or its recorded sources | Stop and report |
| `USER_AGENT_MISSING`, `USER_AGENT_PLACEHOLDER`, `USER_AGENT_MALFORMED` | The freeze's D7 string is unusable | Stop. Needs a new freeze |
| `RUN_LOCATION_NOT_APPROVED…`, `REAL_RUN_LOCATION` | A live run outside the repository root, or a synthetic run inside the real locations | Use the approved root, or a temporary root for rehearsal |
| `ARTIFACTS_PUBLISHED [...]` | Artifacts, a marker or partial artifacts exist: the run is closed or its publication was interrupted | Do not run again. Re-run `render` to complete an interrupted publication |
| `PREREGISTRATION_IS_NOT_THIS_RUNS` (render) | The freeze is not the one the run was bound to | Use the run's freeze |
| `SESSION_ID_REUSED <id>` | That session ID was already used in this run | Choose a new, unused ID |
| `INCOMPATIBLE_RUN: <field>` | The authorization, configuration, cases, pins or inputs differ from the run's binding | Stop and report |
| `LEDGER_DEFECT`, `SESSION_DEFECT`, `STORE_DEFECT`, `ORPHAN_STORE` | Malformed, altered or missing records or bodies | Stop and report. Preserve every byte |
| `REUSE_INPUT_CHANGED <url>` | A reuse body's verification differs from what an earlier session recorded | Stop and report. No fresh substitution |
| `TIMELINE_REGRESSION` | `--t0` is earlier than the ledger's last record (synthetic runs only, since 2026-11-03) | Omit `--t0` |
| `TEST_OPTION_ONLY_IN_SYNTHETIC_MODE …` (exit 2) | `--storage-fault`, `--writer-fault` or (2026-11-03) `--t0` was used outside a synthetic run | Remove the option |
| `SESSION_ID_NOT_A_PLAIN_NAME` (exit 2; 2026-11-03) | The session ID is not a plain name | Choose a plain, unused ID |

## 5. After a crash

**What stays unknown:** a process death inside an attempt (including a second Ctrl-C) leaves that attempt without an end and the session unclosed. Their bytes and elapsed time stay unknown.

**What happens next:**
- Every later session under the same authorization sends nothing. Its items are `STOPPED: ACCOUNTING_UNKNOWN`.
- Completed work is still recovered and rendered. The report marks the run `INCOMPLETE_RUN`, each affected case `RUN INCOMPLETE FOR THIS CASE`, and new requests as not permitted.

**Recovery:** no accounting disposition exists, and none is implemented. Stop and report.

---

## Runbook of 2026-11-01 (dec43ae): superseded, kept verbatim as the dated record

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
