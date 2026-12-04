# Durable Research Storage and Recovery: Preparation Note

**Status:** written before implementation (owner authorization 2026-11-01: offline durable storage and recovery tests, building on `harness_r3.py`). Synthetic only.
- **Not authorized:** network access, collection, real issuer data, a real preregistration, or the actual run-artifact paths. D7 and D10 remain pending.
- **Unchanged:** `harness_r3.py` and every earlier revision. Selection, membership, availability and budget rules are not changed. Storage plugs in through the harness's existing ledger (`append`, iteration) and raw-store (`put`, `files`) interfaces.

## Layout (mirrored inside a temporary test root only)

- **Ledger:** `<root>/diagnostics/comparison_metadata_snapshot/ledger.jsonl`, append-only JSON lines.
- **Raw files:** `<root>/data/comparison_metadata_snapshot/raw/<run_id>/<sha256-prefix>_<name>`.
- **In-progress and partial bodies:** `<root>/data/comparison_metadata_snapshot/raw/<run_id>/partial/`.

**`<run_id>` is the run, not the session.** Every session of one run reads the same raw directory; sessions are identified inside the ledger. Proposal §4 and §5.5 use "run id" without fixing this, so it is recorded as a convention, not a resolution.

**Each ledger line** is canonical JSON (sorted keys, compact) with three added fields:
- `_seq`, its position;
- `_prev`, the sha256 of the previous line's bytes, or 64 zeros for the first line;
- `_h`, the sha256 of the line's own canonical content.

**The first line** is a `run_binding` record: run id, authorization, the full configuration, T, the cases, the code pins (`harness_r3.py`, `storage.py` and the harness's helper pins) and the input pins (fixture modules and scenario).

## Write ordering

| Step | Operation | Durable before the next step |
|---|---|---|
| 1 | **Attempt start:** append the `attempt_start` line, then `fsync` the ledger | Yes, before the simulated request can occur |
| 2 | **Request:** the simulated request happens | — |
| 3 | **Partial body:** write the body to `partial/L<ledger length>_<name>.part`, created exclusively, in two halves, with `fsync` after each, then `fsync` the directory | Yes |
| 4 | **Promotion:** hard-link the partial to its final content-addressed name, then `fsync` the directory | Yes. `link` never replaces an existing name. An existing identical file is accepted; an existing different file is refused |
| 5 | **Residue:** unlink the partial name, then `fsync` the directory | Yes |
| 6 | **Attempt completion:** append the `attempt_end` line (bytes, sha256, raw name), then `fsync` | Yes |
| 7 | **Parsed state:** append the `item_state` line, then `fsync` | Yes |
| 8 | **Clean stop:** append the `session_stop` line, then `fsync` | Yes |

**Nothing is ever rewritten or truncated.** The ledger is opened only with `O_APPEND`, and raw files are only created.

## Recovery on reopening (a fresh process)

1. **No ledger:**
   - an empty or absent raw directory starts a new run, beginning with its binding;
   - a non-empty raw directory is refused (`ORPHAN_STORE`).
2. **Ledger bytes are read without modification.** Any of these refuses resumption, with **no byte written anywhere**:
   - a malformed line (`MALFORMED_RECORD`);
   - an unterminated final line (`TRUNCATED_TAIL`);
   - a line whose own hash fails (`ALTERED_RECORD`);
   - a broken chain or sequence (`CHAIN_BROKEN`);
   - a missing binding.
3. **The binding must equal the requested run** in identity, authorization, configuration, T, cases and code and input pins. Otherwise `INCOMPATIBLE_RUN`, with the differing fields, and resumption is refused without writing.
4. **Every body referenced by an `attempt_end`** must exist and match its recorded sha256. Otherwise `MISSING_BODY` or `ALTERED_BODY`, and resumption is refused without writing.
5. **Orphans are reported, preserved, never used and never refused:**
   - raw files no `attempt_end` references (`UNREFERENCED_RAW`);
   - files under `partial/` (`PARTIAL_BODY`), with their sha256 and size.

   The harness reads bodies only through `attempt_end` records, so an orphan can never become evidence.
6. **Known accounting is reconstructed from the ledger** by the harness's own `accounting`. An attempt with no `attempt_end`, or a session with no `session_stop`, stays unknown. No zero bytes are inferred and no stop time is invented. Requests are permitted only if nothing is unknown.
7. **When resumption is allowed,** a new session runs the unchanged `harness_r3` rules:
   - frozen plans, attempt counts, limits and the latest previous dispatch time come from the ledger;
   - if any consumption is unknown, the harness sends no request (`STOPPED: ACCOUNTING_UNKNOWN`);
   - a stored but unsettled body is settled from the verified raw store without a request.

## Acceptance cases, stated before implementation

**Fixture:** corrected S14 (one case, 28 archive pages, 29 requests in an uninterrupted run). Requests run in this order: the recent block, page 1, page 2. "Attempt #3" is therefore page 2's first attempt.

**Preserved in every case:** the bytes of all prior ledger lines, as a prefix, and every existing raw and partial file.

| Case | Injected failure (process killed with `os._exit`) | Recoverable on reopening | Remains unknown | Further request permitted? | Bytes that must remain unchanged |
|---|---|---|---|---|---|
| 1a | Before the 3rd `attempt_start` is written | Two completed attempts and their verified bodies; their parsed states; the step-1 plan | Session 1's elapsed time | **No** | Session 1's ledger prefix; both raw files |
| 1b | After the 3rd `attempt_start` is written | As 1a, and the 3rd attempt counted | Session 1's elapsed time; the 3rd attempt's bytes | **No** | As 1a |
| 2 | During the 3rd body write, after the first half | As 1b | As 1b | **No** | As 1a, and the partial file, which equals the first half of the fixture body. It is never parsed; page 2 stays `STOPPED` |
| 3 | After promoting the 3rd body, before `attempt_end` | As 1b | As 1b | **No** | As 1a, and the unreferenced raw file, which equals the full fixture body. It is never used; page 2 stays `STOPPED` |
| 4 | After the 3rd `attempt_end`, before its `item_state` | As 1a, and the 3rd body, verified and settled from the store (page 2 `PARSED`) without a request | Session 1's elapsed time | **No** | As 1a, and the 3rd raw file |
| 5 | Before session 1's `session_stop`, after all 29 requests | Every item. The substantive results equal the uninterrupted run | Session 1's elapsed time | **No** (none is needed for these results) | All of session 1's bytes, as a prefix |
| 6a | One referenced body deleted | — | — | **Refused** (`MISSING_BODY`) | Everything |
| 6b | One referenced body altered | — | — | **Refused** (`ALTERED_BODY`) | Everything |
| 6c | A malformed line appended | — | — | **Refused** (`MALFORMED_RECORD`) | Everything, including the malformed bytes |
| 6d | The last line truncated | — | — | **Refused** (`TRUNCATED_TAIL`) | Everything, including the truncated bytes |
| 6e | A historical line's value edited | — | — | **Refused** (`ALTERED_RECORD`, `CHAIN_BROKEN`) | Everything |
| 6f, 6g, 6h | Resumed with a different request limit, authorization or code pin | — | — | **Refused** (`INCOMPATIBLE_RUN`: config, authorization or pins) | Everything |
| 6i | Raw files present but no ledger | — | — | **Refused** (`ORPHAN_STORE`) | Everything |

**Clean restarts:**
- **CR1:** S14 in fresh processes, each stopping cleanly after 10 requests, each resumed at the previous `session_stop` time read from the ledger file. The request URLs, dispatch times, page plans and caps, total requests (29) and substantive results must equal the uninterrupted durable run. The run must also match the fixture's own S14 expectations: E 2025-12-31, step 2 on pages 21–26, `CAP` on pages 27–28, 29 requests.
- **CR2:** the same with a 20-request per-case limit, bound into the run, and stops every 7 requests. The request sequence and states must equal the uninterrupted run under the same limit: 20 requests, then `LIMIT`.

**Where the assertions come from:** an independent reader in the checks, which parses and chain-verifies the ledger bytes itself; direct file hashes; and the fixture bodies and expectations, not only the adapter's own report.

**Negative controls** (applied in the child process; each must fail its intended check):
- infer zero bytes for an interrupted attempt;
- invent a stop time for an unclosed session;
- promote a partial body into evidence;
- "repair" a malformed ledger tail;
- skip body verification;
- skip the binding check;
- promote by replacing, so that an existing file is overwritten.

## Limits of fault injection

`os._exit` kills the process after the system calls it has made have returned. It does **not** simulate:
- an operating-system crash or power loss that loses data already reported as `fsync`ed;
- reordered or torn writes inside the storage stack;
- filesystem-specific `link` or `fsync` semantics. On macOS, `fsync` does not request `F_FULLFSYNC`;
- network filesystems, or concurrent writers.

The checks demonstrate the ordering and the recovery rules on one local filesystem. They are not proof against every filesystem or power-loss failure.
