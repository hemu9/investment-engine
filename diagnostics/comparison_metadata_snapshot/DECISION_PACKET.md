# Metadata and Snapshot Slice: Decision Packet for a Bounded Real Run

**Status: FOR OWNER DECISION. AUTHORIZES NOTHING.** Written 2026-11-02 UTC on the draft PR #59 branch; revised 2026-11-03 after self-review rounds 7 to 11, and after the decisions taken under the owner's delegation (§0; `READINESS_REPORT.md` §9).
- **Scope:** M1a → M2 → M1b only, as preregistered.
- **Basis:** the candidate preregistration `candidate_preregistration_v8.json`, sha256 `bbc8d6e7232489e637b1e84d043e0b72ce22fd9dab5356b5d871088e66a13e77` (self-review round 11, `READINESS_REPORT.md` §9.13). It is **not** an execution freeze. It records the §0 decisions in its `owner_questions` field. Versions 7 (`9075202a…`) to 2 are kept; they differ in the pins of changed source files and in their version, supersedes, disclosure and question fields.
- **Detail:** `READINESS_REPORT.md` §8 and §9. **Procedure:** `RUNBOOK.md`.

Passing the synthetic checks establishes neither real-data coverage, nor methodological adequacy, nor permission to collect.

## 0. Decisions taken on 2026-11-03 under the owner's delegation

**Delegation:** the owner wrote "keep going ill let you make the approvals". The decisions below were taken by Claude under that delegation, not by the owner personally. Each is recorded in candidate version 6's `owner_questions` field, and the owner may revise any of them before D10.

| Id | Decision | Effect |
|---|---|---|
| **Q-TO** | **A**, the reading already implemented | No behaviour change. The code and reports now call it decided, not provisional |
| **Q-CB** | **Approved,** and implemented: a session stops cleanly after attempts on 3 different items in a row end in `timeout`, `connection` or HTTP 403 | `clocked.py`. The stop comes after the last outcome and any final state are recorded, so a 403 stays final. The ledger records `systemic_stop`, and the report and manifest name the stop and the items. Checked by AC11; NA17 reverts it |
| **§3 items** | **Acknowledged** as recommended: Q-CE accepted as unresolved for this run; Q-FP, Q-RA and Q-RD settled; Q-UA, N-1 to N-6 and U-1 acknowledged | Recorded only |
| **E-1** | Approved under the delegation, **but not made.** This environment's permission system refused the change to `transport.LIVE_EXECUTION_AVAILABLE` as a security weakening, so it was not attempted any other way | Live execution stays unavailable. **E-1 returns to the owner.** It has since been reduced to that one line (§2 E-1) |

**Not taken under the delegation:**
- **D7:** it must be a real person's name and monitored address. None is invented, and the owner's e-mail address is not used without the owner's explicit say-so.
- **D10:** it authorizes real collection, an outward-facing step that the 2026-11-02 instruction reserved for the owner. Without D7 and E-1, no freeze can exist for it to cite.

## 1. What a real run still needs, in order

| # | Step | Whose | State |
|---|---|---|---|
| 1 | **D7:** the SEC User-Agent contact | Owner | **Pending.** It must come from you; none is invented |
| 2 | **Q-TO:** timeout semantics (§2) | Owner, delegated | **Decided 2026-11-03: A** (§0) |
| 2b | **Q-CB:** an automatic stop on signs of a systemic failure (§2) | Owner, delegated | **Decided and implemented 2026-11-03** (§0) |
| 3 | **E-1:** set `transport.LIVE_EXECUTION_AVAILABLE = True` (one line) for the code to be frozen | Owner | **Pending.** Approved under the delegation, but the change was refused by this environment's permission system (§0). It is the only code change left, and nothing else needs to change with it (§2 E-1). §1.1 gives the command |
| 4 | After E-1: `prereg.py build` writes candidate version 9, with no other code change (round 11). Commit and push it with the E-1 change. Then build the execution freeze with the D7 contact and a plain-name run ID (`prereg.py freeze`), and commit it | Engineering, on instruction | **Not done.** No freeze exists. `freeze` now refuses until E-1 is made and every pinned file is committed, and refuses a contact with no e-mail address or at a reserved domain |
| 5 | **D10:** an authorization record naming the freeze's sha256 and run ID (§5) | Owner | **Pending** |
| 6 | Run per `RUNBOOK.md` §3 | Operator | Only after 1–5 |

**Why this order:**
- The freeze pins every loaded source file. The E-1 change and the D7 contact must therefore be in place before the freeze is built.
- D10 must cite the final reviewed freeze. Any later code or input change makes every session refuse at the point of use.

### 1.1 What you would type (added 2026-11-03, round 11)

**These are your actions. Nothing below has been run.** In Claude Code, the `!` prefix runs a command yourself, in this session.

1. **E-1**, from the repository root:

   ```text
   ! sed -i '' 's/^LIVE_EXECUTION_AVAILABLE = False$/LIVE_EXECUTION_AVAILABLE = True/' diagnostics/comparison_metadata_snapshot/transport.py
   ```

   `git diff` should then show exactly that one line changed.
2. **D7:** put your contact in a file outside the repository, as a name and a monitored e-mail address:

   ```text
   ! printf '%s\n' '<your name> <your monitored address>' > ~/d7_user_agent.txt
   ```

   The string is stored in the freeze, which is committed with the run artifacts.
3. **Then instruct Claude:** for example, "build version 9 and freeze with run ID `<RUN_ID>` and `~/d7_user_agent.txt`". Engineering then runs `prereg.py build` (version 9), the suites, a commit and push, and `prereg.py freeze`. It commits the freeze and reports its sha256, run ID and commit.
4. **D10:** your record per §5, naming that sha256 and run ID.

## 2. Decisions needed, with recommendations

| Id | Question | Recommendation | Consequences |
|---|---|---|---|
| **D7** | Which contact string goes in the SEC User-Agent? | Yours to supply: a real name and monitored e-mail address. The placeholder is refused | It is stored in the freeze, which is committed with the run artifacts. Choose a contact suitable for being recorded there. `freeze` refuses a string with no e-mail address, or with one at a domain reserved for documentation or testing, such as `example.com`, `.test` or `.invalid` (round 11). That check is structural only |
| **Q-TO** (decided: A, §0) | What does the approved 30 s timeout mean? | **A, the implemented reading:** 30 s per blocking socket operation, plus 30 s total per attempt checked before each body read. A body that completes after 30 s counts as a timeout and is retried, within the approved 3 attempts | **A** bounds each attempt to about 30 s plus one blocking read. A slow but complete response is kept as a counted partial, never evidence. **B (urllib's native per-operation timeout only):** fewer retries, but a trickling response can run indefinitely. **C (a hard total deadline that aborts the socket):** not built; it needs a timer thread. **In all three, the time actually consumed is accounted in full** (settled 2026-11-02, R-TO repaired). Name resolution has no timeout in any of them; its time is still accounted |
| **Q-CB** (decided and implemented, §0) | Should a session stop itself on signs of a systemic failure: no network, name resolution or TLS trust, or a rejected User-Agent? | **Yes, as an execution control built with the E-1 change:** stop the session cleanly after attempts on 3 different items in a row end in `timeout`, `connection` or HTTP 403 | Without it, each remaining attempt becomes a counted failure. A retried item uses up to 3 attempts, and a 403 is final for its item under §5.2, so one run could exhaust its limits and finalize items without data. The stop changes no per-item rule, limit, retry or backoff. The failed items keep their recorded outcomes, and unattempted work resumes in a later session. **If not approved:** the runbook's one-request first session and checked sessions of at most 50 requests bound the loss to the requests of one session |
| **E-1** | May the frozen code have live execution enabled? | Approve, as part of reviewing the freeze | **The change is one line:** `transport.LIVE_EXECUTION_AVAILABLE = True`, followed by `prereg.py build`. From version 8 the candidate version follows the flag, so the build writes version 9 with no other code change (round 11). The module texts hold in either state, and the checks follow the flag's committed state (2026-11-03).<br><br>**Measured:** `e1_simulation_checks.py` on `63f45ba` (`output_e1_simulation_r13.txt`; earlier `2e809a2`, `output_e1_simulation_r12.txt`) turned the flag on in a scratch worktree.<br>- Every suite held, except T13d, and only because the simulation's marker restores nothing.<br>- No check needs revising.<br>- No test path lifts the network block.<br>- Nothing is written at a real run location.<br>- `prereg.py build` wrote version 9 beside version 8, with no other change.<br>- `freeze` refused only the test contact and the uncommitted files, never the flag.<br><br>**What still holds:**<br>- A run still needs every point-of-use check and a D10 record naming the freeze.<br>- The network block is lifted only after the enabled opener is built (SR-N1).<br>- A test candidate or location is never combined with the real live I/O (SR10-1) |
| **D10** | Authorize the bounded run of the frozen slice? | Your decision. Cite the freeze sha256 and run ID; scope M1a → M2 → M1b; the approved D6 limits | §5 gives the record format. Real issuer bodies, including the reused s0b3 responses, are parsed only by an authorized run |

## 3. Confirm or acknowledge: behaviour already settled or disclosed

**No new approval is needed for these.** The recommendation is to acknowledge each as recorded.

Candidate version 6 records these acknowledgements, taken under the owner's delegation (§0), in its `owner_questions` field. Only Q-CE, D7, E-1 and D10 remain in its `unresolved` field.

| Id | Behaviour | Basis |
|---|---|---|
| **Q-CE** | Census E is rendered as `UNRESOLVED in the binding`. It is disclosure only and never substituted | No recorded artifact fixes it. **Recommendation:** accept it as unresolved for this run. Naming a field instead would mean a code change and a new candidate |
| **Q-RA** | `Retry-After` is recorded, not obeyed. The backoff stays at 2 s, then 4 s | **Settled by D6** (proposal §5.2 retry rule). Obeying it would change the approved retry methodology |
| **Q-RD** | A 3xx is a final `UNAVAILABLE` and is never followed | **Settled by §5.2** ("any other HTTP status is final") and the endpoint allow-list |
| **Q-FP** | Pages named by a reused record but absent from s0b3 are fetched fresh and labelled. For 9 issuers that means all their pages | **Settled by D5 (R1).** They cannot be listed beforehand without parsing real bodies |
| **Q-UA** | The s0b3 vintage was itself retrieved with the placeholder User-Agent | Disclosure only |
| **N-1** | A changed s0b3 manifest refuses the whole run before any request. That pre-empts §5.4 rule 1's per-item `MANIFEST_HASH_MISMATCH` | Follows the 2026-11-02 instruction to refuse mismatched inputs. A defect in a single body is still `REUSE_REFUSED` under D5, and `prepare` shows it |
| **N-2** | An attempt withdrawn immediately before dispatch, because the elapsed threshold was crossed while it was being recorded, is counted against the request limits | Conservative. Disclosed in the report |
| **N-3** | Elapsed time runs per session from `session_start` to `session_stop`, measured on a clock that continues during system sleep. Preparation before the start, and gaps between sessions, are not counted | Proposal §5.5 ("elapsed time from each session's start and stop") |
| **N-4** | Rendering publishes the run's artifacts once, and closes the run | Execution control: artifacts always describe the final ledger |
| **U-1** | Unknown consumption (a process death inside an attempt) has no recovery disposition. The run stops and reports | Proposal §5.5. Stop-and-report is accepted. An operator's first Ctrl-C or SIGTERM now stops cleanly instead (SR-S1), and so does SIGHUP, a closed terminal or dropped remote session (SR7-6, 2026-11-03) |
| **N-5** | Pacing (0.2 s) runs from the observed start of the previous attempt, and backoff from the recorded end of the item's previous attempt, on the run's clock. An attempt starts when its connection opens (name resolution, connection and TLS set-up included), so arrivals at the server can differ from these intervals by set-up time | Proposal §5.2 ("at most 5 requests per second") read as attempts started per second; requests are sequential, so the next cannot start before the previous has ended. Disclosed (2026-11-03) |
| **N-6** | A live session always continues the recorded timeline: `--t0` is refused in live mode | Execution control (SR7-1, 2026-11-03): a later t0 would put the timeline ahead of actual time, so the carried backoff and spacing would hold on the ledger but not in fact |

## 4. Disclosed limitations (no approval invented)

**Coverage:**
- **Synthetic only.** Real response shapes, real SEC behaviour, TLS, DNS and real timing have never been exercised. The live path has run only with test doubles.
- **Durability:** one local filesystem, and process deaths only. No power loss, OS crash, `F_FULLFSYNC` or concurrent writer. **Run one process at a time.**
- **Pins** show unchanged bytes, not authorship. A file changed after the point-of-use check, or during a session, is not detected.
- **Bytecode cache:** the interpreter may run a module's cached bytecode, which it validates by the source's modification time and size, not its content. Since round 11 (SR11-1, 2026-11-03), the point of use compares the cached bytecode of every loaded repository source module with its source, and refuses a difference (`CACHED_BYTECODE_MISMATCH`). A cache replaced after that check is not detected; deliberate tampering is outside what pins establish.
- **Standard-library names** in the repository's import directories are refused at the point of use (SR7-5). Modules imported only after that check are otherwise not re-verified.
- **The process environment:** a real candidate or freeze is checked and run only in a process started with `python3 -I` (SR9-1). A live run refuses a TLS trust store set through the environment or holding no CA certificate (SR9-2). Start-up files in the interpreter's site-packages still run under `-I`, and are not pinned.

**Operating constraints:**
- **Runtime:** a real run must use CPython 3.14.5 on darwin, the pinned runtime. The pin is implementation, version and platform only: the interpreter build, standard-library bytes and OpenSSL version are not pinned (2026-11-03).
- **Live clock:** `clock_gettime(CLOCK_MONOTONIC)` on darwin, which keeps counting during sleep (LC-1 repaired). On an unsupported platform, live execution is refused.
- **Re-rendering:** a real run can be re-rendered only with the frozen code. Fixing a writer later means a new freeze and authorization.
- **What the slice cannot establish:** proposal §7 applies unchanged. That includes:
  - no validated snapshot;
  - no publication after T;
  - no K coverage;
  - no eligibility, classification or PASS/FAIL.

## 5. Authorization record format (for D10)

**The file the operator passes as `--authorization-record`:**

```json
{
  "artifact": "collection_authorization",
  "decision": "D10",
  "authorization_id": "<your identifier for this decision>",
  "run_id": "<the run ID in the freeze>",
  "execution_freeze_sha256": "<sha256 of the freeze file>",
  "synthetic": false,
  "scope": "M1a -> M2 -> M1b of the comparison metadata/snapshot slice, as frozen",
  "decided_by": "<you>",
  "decided_at": "<UTC time>"
}
```

**What `pipeline.py` checks, and what it doesn't:**
- **It checks:**
  - that `artifact` and `decision` are as shown, and that `execution_freeze_sha256`, `run_id` and `synthetic` agree with the freeze;
  - that `authorization_id` is present and is one printable line of at most 200 characters, because it is written into the report (2026-11-03);
  - that no key appears twice (2026-11-03);
  - that the same record is used for every session of the run, through its sha256 in the run binding.
- **It does not establish who wrote the record.** That rests on your decision being recorded where you choose, and on review.
