# Metadata and Snapshot Slice: Pre-Collection Readiness Report

**Status: ENGINEERING CHECKPOINT FOR OWNER REVIEW. AUTHORIZES NOTHING.** Written 2026-11-01 UTC on the draft PR #59 branch.

> **Superseded in part on 2026-11-02 and 2026-11-03:** see the addenda in §8 and §9, and `DECISION_PACKET.md`. §1–§7 are kept as written on 2026-11-01, and §8 as written on 2026-11-02.

This report keeps three things apart. They must not be read as one another:

| Question | Answer |
|---|---|
| **Engineering completion:** is the offline path built, integrated and tested? | **Yes, offline.** Within the limits stated in §4 |
| **Methodological adequacy:** are the methodology, evidence standards and selection rules right? | **Not assessed.** The campaign implemented the recorded decisions (D1–D6, D8, D9, §9.1) without choosing or changing any of them. Owner questions remain open (§5) |
| **Permission to execute:** may a run happen? | **No.** D7 and D10 are pending. Live execution is unavailable in code. The candidate preregistration is not an execution freeze |

## 1. Branch, final commit and scope

- **Branch:** `codex/metadata-snapshot-slice-proposal`. Draft PR #59, not merged.
- **Campaign commits:** `f196e97` … `cb322cc`, on top of the writers commit `7ab273e`. The final commit is the one that adds this report (see the PR).
- **Scope:** the offline path for M1a → M2 → M1b only:
  - writer review and repairs;
  - an SEC transport tested with mocked I/O;
  - preregistration tooling and a candidate;
  - a hash-only reuse-input inventory;
  - synthetic end-to-end integration;
  - an adversarial self-review;
  - an operator runbook.
- **Outside the scope:** collection, real issuer-fact analysis, production code, ENGINE_SPEC and gates. None was touched.
- **Preservation:** every frozen or reviewed script, fixture, output, reproduction and saved diff is byte-identical. The final regression sweep reran all of them.

## 2. What works end to end (offline)

**`pipeline.py`** is one operator entry point, running in fresh processes with the network blocked:
- **The chain:** preregistration → `prepare` (hash-only reuse check) → `run` (sessions; durable `storage_r2` ledger and raw store; harness_r3 scheduling; `SecTransport` over a real urllib opener with a scripted handler) → `render` (manifest, facts, report and completion marker).
- **The 13-case synthetic campaign:**
  - **Delivery:** fresh, reused and mixed delivery, including a bodyless 404 reuse and refused reuse.
  - **Selection and identity:** late conflicts; unresolved availability and membership; a foreign submissions CIK; a concept CIK mismatch.
  - **Transport behaviour:** 3xx, 429, 403, 503 with Retry-After, timeouts, interrupted bodies and Content-Length mismatches.
  - **Limits:** retry exhaustion, the 35-request case limit, caps, and malformed listings.
- **Restart and recovery:**
  - clean stops at several intervals give results equal to an uninterrupted run;
  - a death at any of 12 sampled points leaves recorded bytes as an unchanged prefix;
  - after such a death, a new session dispatches nothing, every affected case is flagged `RUN INCOMPLETE FOR THIS CASE`, and no fact row appears that the completed run lacks.
- **Budgets:** every D6 threshold is exercised:
  - aggregate requests (400), case bytes (15 MB) and elapsed time (7200 s) at full scale;
  - aggregate bytes at reduced scale (Q-AB);
  - per-case requests (35), caps (20 and 6), attempts (3), backoff (2 s, 4 s) and pacing (0.2 s).
- **Refusals,** each writing nothing:
  - session-ID reuse;
  - authorization or binding mismatch;
  - ledger, session and store defects;
  - orphan stores;
  - changed reuse inputs;
  - timeline regression;
  - real locations in synthetic mode;
  - live mode.
- **Preregistration:**
  - `prereg.py build` derives the candidate from recorded metadata and file hashes only;
  - `verify` reports any change in code pins, configuration, documents or reuse inputs;
  - `hash` prints the candidate's sha256 for citation. The candidate never contains its own hash.

## 3. Defects found and repaired (each reproduced before repair)

| Id | Defect | Reproduction (recorded output) | Repair |
|---|---|---|---|
| W-1, W-2 | Completed attempts were labelled `INTERRUPTED_ATTEMPT`: (W-1) when their retry was stopped by a `LIMIT`; (W-2) when retries remained after a clean stop | `reproduce_writers_r1.py` against `7ab273e`: 3 of 3 reproduced | `049637c`: state taken from records |
| W-3 | A stored-but-unsettled body was reported as parsed, without disclosing that the run never recorded it | same | `049637c`: `settled_at_render` per item; `SETTLED_AT_RENDER:n` in completeness |
| R1 | A reuse input changed between sessions; the next session dispatched, and the run then could not be rendered | `reproduce_selfreview.py` against `0e23884`: 4 of 4 | `a9739ac`: `REUSE_INPUT_CHANGED` refusal before anything is written |
| R2 | A session could start before the ledger's last recorded time | same | `a9739ac`: `--t0` defaults to the ledger; an earlier value is refused as `TIMELINE_REGRESSION` |
| R3 | The artifacts recorded the run-time writers pin, not the renderer actually used | same | `a9739ac`: `rendered_by` in the manifest and marker |
| R4 | The completion marker of an incomplete run did not say so | same | `a9739ac`: run completeness and `permits_requests` in the marker |
| SR-5 | An interrupted run showed an established E with an unqualified selection line | `reproduce_selfreview2.py` against `a9739ac` | `fe2630c`: per-case unfinished-work flag |
| SR-6 | A recovery session's `STOPPED: ACCOUNTING_UNKNOWN` hid an earlier governing `LIMIT` | `reproduce_selfreview3.py` against `fe2630c`, item 1 | `42bb33b`: the first recorded `LIMIT` governs |
| SR-7 | Items stopped by unknown accounting were not counted as unfinished work | same, item 2 | `42bb33b`: stopped items count as unfinished |

**Non-product defects also found and corrected:**
- **Fake clock:** rounding hung the scheduler.
- **Scripted server:** its script position did not continue across processes.
- **Check design:** two expectations were misframed (T14, R3), and two generated-test inputs were out of range.

**Changed prior results,** explained:
- **`writers_checks.py` still passes.** Only its printed digest line differs from `output_writers.txt` (`7ab273e`), because the manifest, report and marker now carry `census_E`, `rendered_by`, `case_work` and the completeness wording. `output_writers.txt` is kept as the record of `7ab273e`.
- **Integration control NI5** now trips more checks, because a clock reset is refused.

## 4. Tests and negative controls, and their limits

| Suite | Expectations | Negative controls (each caught on its intended check) |
|---|---|---|
| `writers_review_checks.py` | 9 | 3 |
| `transport_checks.py` | 23 | 7 (allow-list off, redirects followed, partials dropped, placeholder User-Agent accepted, schedule not realized, Retry-After obeyed, partial bytes uncounted) |
| `integration_checks.py` | 36 | 5 (synthetic guard off, fresh fallback, render via the durable ledger, default authorization, clock reset) |
| `selfreview_checks.py` | 7 | 5 (one per repair SR-1 to SR-5) |
| `invariant_checks.py` | 21 | 2 (SR-6 and SR-7 reverted) |
| `prereg_checks.py` | 15 | 3 (a body parsed, another vintage substituted, outputs overwritten) |
| Frozen earlier suites and reproductions | unchanged | unchanged; reran identical |

**Each suite ran once on the final code; its recorded output is the evidence.** Repetition adds nothing.

**Limits:**
- **Transport:** urllib runs for real above the socket layer only. TLS, DNS, proxies, real servers, real timing and real response shapes are not exercised.
- **Durability:** one local filesystem. Process kills only: no power loss, OS crash or concurrent writer.
- **Scale:** aggregate bytes are tested at 2.5 MB, not 200 MB (Q-AB).
- **Coverage:** the invariants sample fixed seeds and positions and prove nothing beyond them. All data is invented; no real CIK or fact was used.
- **Body parsing:** "No body parsed" is shown by instrumenting `json.loads` against the reuse-body hashes during the build. It is not a proof against every possible reader.

## 5. Remaining blockers and owner decisions

**Blockers to any run** (owner decisions; none was made here):
- **D7:** the SEC User-Agent contact. `validate_user_agent` refuses the placeholder.
- **D10:** collection authorization, naming a frozen preregistration by sha256.
- **The execution freeze itself:** the candidate lacks `run_id`, `authorization` and the D7 contact by design.
- **A reviewed change made under D10:**
  - enabling live execution (`LIVE_EXECUTION_AVAILABLE`, `build_live_opener`);
  - wiring the live clock and sleeper;
  - permitting the approved run locations;
  - giving the writers a real-run label.

**Open questions recorded in the candidate.** Each leaves its dependent behaviour as stated:

| Id | Question | Current behaviour |
|---|---|---|
| Q-CE | Which recorded artifact and field supply census E (disclosure only)? | `UNRESOLVED`; rendered as not recorded |
| Q-FP | Archive pages named by a reused submissions record but absent from s0b3 | Fetched fresh at execution under R1. They cannot be enumerated beforehand without parsing, which was not done |
| Q-RA | Should Retry-After be obeyed? | Recorded, not obeyed; approved backoff only |
| Q-RD | Should redirects be followed? | Not followed; 3xx is a final `UNAVAILABLE` |
| Q-TO | Is the 30 s timeout per attempt in total? | Read as total per attempt. **R-TO:** an overrun on a session's last request is under-counted in elapsed time; its true elapsed time is recorded |
| Q-UA | D7. Also: the s0b3 vintage was itself fetched with the placeholder User-Agent | Disclosed only |
| Q-AB | Aggregate bytes tested only at reduced scale | Disclosed |

**Also unresolved and unimplemented:**
- **An accounting disposition for unknown consumption.** After any crash, the run stays fail-closed (`STOPPED: ACCOUNTING_UNKNOWN`), and nothing clears it.
- **The earlier writer observations 1–5** (`PREPARATION_REPORT.md`). Observation 2 (census E) is now Q-CE. Observation 4 (render-time settlement) is now exercised and disclosed (W-3).

**Data facts for the owner,** from hash and size checks only, with no body interpreted:
- **Coverage:** 84 intended reuse entries: 78 `VERIFIED` and 6 `VERIFIED_NO_BODY` (recorded 404s).
- **Archive pages:** s0b3 holds archive pages for only 4 issuers (JPM 42, SMG, UNH and WMT 1 each). The other 9 have none, so their pages would all be fresh (Q-FP).

## 6. Candidate preregistration and runbook

- **`candidate_preregistration.json`:**
  - sha256 `874db81249fcc094590bb5bec79be78a528a7f00e1142131b877971a50d24bbb` (from `prereg.py hash`);
  - "CANDIDATE FOR OWNER REVIEW. NOT AN EXECUTION FREEZE. AUTHORIZES NO RUN.", with `authorizes_run: false`.
- **What its pins cover:**
  - **Code (10 files):** harness_r3, storage_r2, transport, writers, pipeline, prereg, netblock, workflow_r3, `market_data.py` and `period_identity.py`.
  - **Inputs:** the Q2 preregistration (census and CIKs), the s0b3 fetch manifest, the proposal and the protocol.
  - **Configuration:** D6, T, SN-C/A1/VR-0/R1 and the census order.
  - **Not pinned:** the reuse body bytes themselves. They are pinned through the manifest's per-entry sha256, which `input_verification.json` checks.
  - **No circular pin:** the candidate excludes its own hash, and the inventory is a separate file.
- **`input_verification.{json,md}`:** the per-entry hash and size results, which agree with `harness_r3.verify_reuse`.
- **`RUNBOOK.md`:** the offline commands, a refusal table with operator actions, crash handling, and the prerequisites and proposed commands for a later run.

## 7. Commands and inputs for a later authorized run (not executable now)

**Only after D7, D10, the execution freeze and the reviewed live-enabling change (§5):**

```text
python3 -I diagnostics/comparison_metadata_snapshot/prereg.py verify          # must print UNCHANGED
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py prepare --root . --prereg <frozen preregistration>
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run     --root . --prereg <frozen preregistration> --session S1 --live
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py run     --root . --prereg <frozen preregistration> --session S2 --live   # resume: new ID; t0 from the ledger
python3 -I diagnostics/comparison_metadata_snapshot/pipeline.py render  --root . --prereg <frozen preregistration>
```

**Inputs:**
- the frozen preregistration (cited by sha256 in D10);
- `diagnostics/s0b3_restatement_incidence/fetch_manifest.json` (sha256 `e176e231…`) and its 84 entries' local files;
- `diagnostics/q2_share_count_study/preregistration.json` (sha256 `43369aa7…`);
- D6 as approved;
- T = 2026-10-01T00:00:00Z;
- census order AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH, WMT.

**Today `--live` exits 4 (`LIVE_EXECUTION_UNAVAILABLE`).**

**Stop points:**
- any refusal;
- any `INCOMPLETE_RUN` with unknown consumption;
- the end of M1b.

## 8. Addendum of 2026-11-02: execution-controls campaign

**Appended. §1–§7 above are kept as written on 2026-11-01; §8.4 lists what in them no longer holds.** This addendum authorizes nothing. The decisions still needed are in `DECISION_PACKET.md`.

| Question | Answer |
|---|---|
| **Engineering completion:** is the M1a → M2 → M1b tool built, integrated and tested for collection? | **Yes, synthetically.** The remaining code change is the E-1 flag, which awaits approval |
| **Methodological adequacy** | **Not assessed.** No methodology, decision or authority document was changed |
| **Permission to execute** | **No.** D7, Q-TO, E-1, a freeze and D10 are pending. `LIVE_EXECUTION_AVAILABLE = False` |

### 8.1 Branch, commits and scope

**Branch and commits:**
- **Branch:** `codex/metadata-snapshot-slice-proposal`, draft PR #59, not merged.
- **Starting point:** reviewed checkpoint `dec43ae`; master `c06c1c0`. Both demo branches and the untracked `.claude/` were left untouched.
- **Commits:**
  - `0a5d0e9`: the timing reproduction;
  - `cf82ffb`: the timing repair and execution controls;
  - `d68b526`: the acceptance checks;
  - `7dc85a6`: LC-1, and the enabled opener branch behind the flag;
  - `fd5abfc`: SR-N1;
  - `0829dc6`: SR-S1;
  - `70b408e`: the EC reproductions;
  - and the commit that adds this addendum.

**Scope:** research-only code, tests, preregistration tooling, execution controls, the runbook and the readiness documents for M1a → M2 → M1b.

**Nothing was done outside that scope:**
- no network access, collection or parsing of real issuer bodies;
- no freeze, D7 or D10;
- no change to `harness_r3.py`, `storage_r2.py`, any frozen artifact, the proposal, the protocol, ENGINE_SPEC or any gate;
- `synthetic_campaign.py` stays byte-identical to dec43ae.

### 8.2 What now works end to end, synthetically and through the operator entry point

**The chain:** candidate → `prereg.py freeze` (an execution freeze) → an authorization record naming it → `pipeline.py prepare` / `run` (`--synthetic` or `--live`) / `render`.

**At the point of use, every session and every render refuses before writing or dispatching if any of these fails:**
- the freeze is consistent, and the authorization record names this freeze and run;
- every code pin holds, and every loaded repository module is pinned (37 for the operator path);
- input pins and the runtime (CPython 3.14.5, darwin) match;
- the approved D6 configuration and T hold, and a real candidate still re-derives from its recorded sources;
- the User-Agent is valid and the run location approved;
- no artifact has been published.

An earlier `prereg.py verify` or `pipeline.py prepare` cannot mask a later change.

**Timing:** the run timeline is actual time from the injected clock.
- **Measured:** waits, oversleeping, slow reads, processing and storage are all measured. Nothing is capped.
- **Spacing:** backoff runs from the recorded end of the previous attempt, and spacing from the latest observed dispatch, carried across sessions.
- **Rechecks:**
  - Limits are rechecked at the actual time after every wait.
  - The transport rechecks the time limit immediately before it dispatches, so a threshold crossed while attempt_start is being written withdraws the attempt: nothing is sent.
- **Records:** scheduled and observed dispatch times are recorded separately, and each session records its clock.

**Live wiring, with test doubles only:**
- the freeze's D7 User-Agent;
- a clock that continues during system sleep;
- the network block lifted only after the enabled opener exists;
- a research-run label in the report;
- the repository root as the only live run location.

With the real I/O, the verified run exits 4.

**Operator stops:** the first SIGINT or SIGTERM completes the attempt in flight, records it, and stops the session cleanly. A fresh session resumes to the uninterrupted result. A second signal aborts, fail closed.

**Publication:** rendering binds the marker to the run ID, authorization, freeze, authorization record, reuse manifest, source ledger and every module that rendered it, and then closes the run. An interrupted publication is completed by re-rendering. A set whose ledger has since changed reports as stale.

**The 13-case synthetic workflow** runs through these same entry points. It covers:
- fresh, reused and mixed delivery;
- every approved limit, including the **200 MB aggregate threshold at full scale** (generated bodies, checked on the raw files);
- delayed clocks and the timing counterexamples;
- clean stops and fresh-process resumes;
- crash boundaries, including a death inside a request;
- refusal without mutation;
- changed input and code pins, including a real source change in a copied tree;
- interrupted publication;
- provenance, unresolved selection and membership, conflicts and stopped work in the reports.

### 8.3 Defects reproduced and repaired; changed prior results

| Id | Defect | Reproduction (recorded output) | Repair |
|---|---|---|---|
| T-1 | A 40.05 s slow read was accounted as 30 s. A retry was dispatched at 40.05 s under a 35 s threshold, recorded at 32 s | `reproduce_timing.py` against dec43ae | `cf82ffb`: clock-driven timeline; recheck after waits; no cap |
| T-2 | A wait oversleeping by 1 s was recorded on time. A request was dispatched at 1.2 s under a 0.5 s threshold, recorded at 0.2 s | same | same |
| T-3 (R-TO) | An overrun on a session's last request was under-counted (40.05 s accounted as 30 s) | same | same |
| EC-1 | A preregistration's pins were not checked at use | `reproduce_controls.py` against dec43ae | `cf82ffb`: point-of-use verification in every session and render |
| EC-2 | 26 of the 34 repository modules loaded by the entry point were unpinned | same | `cf82ffb`: module-closure pins; any unpinned loaded module refused |
| EC-4 | Render accepted another run's preregistration, and the marker named none | same | `cf82ffb`: render binds the freeze to the run; the marker binds run, freeze, authorization and inputs |
| EC-5 | A session could append after publication while the set still read `COMPLETE` | same | `cf82ffb`: `ARTIFACTS_PUBLISHED` refusal; `STALE` status |
| EC-6 | A User-Agent refusal raised after the binding was written left a ledger | same | `cf82ffb`: every check and the I/O construction come before the first write |
| LC-1 | The prepared live clock (`time.monotonic`, which is `mach_absolute_time` on darwin) stops during system sleep | `reproduce_selfreview4.py` against `cf82ffb` (configuration evidence; no sleep simulated) | `7dc85a6`: `CLOCK_MONOTONIC` on darwin, `CLOCK_BOOTTIME` on Linux, refused elsewhere |
| SR-N1 | An enabled live run could never connect. `NetworkBlocked` inside the first attempt left it without an end, so the run was permanently stopped | `reproduce_selfreview5.py` (network blocked, nothing sent) | `fd5abfc`: block lifted only after the enabled opener is built |
| SR-S1 | An operator's Ctrl-C inside a request left unknown consumption, so the run was permanently stopped | `reproduce_selfreview6.py` against `fd5abfc` (worktree) | `0829dc6`: the first signal stops cleanly |

**Found by the final sweep and repaired before commit:** the SR-N1 change to `netblock` failed at import in processes whose own offline block had already replaced `socket.socket` with a function. That covered `writers_checks.py` and `writers_review_checks.py`. `netblock` now reads the attribute with `getattr`. The candidate was rebuilt, and every suite was rerun on the final bytes.

**EC-3 (no candidate/freeze/authorization distinction in code):** the dec43ae `run` took an `authorization` string from the preregistration, with an operator override flag. That is a design gap rather than a reproducible fault. `cf82ffb` closes it.

**Changed prior results** (the earlier `output_*.txt` files are kept as their dated records; new runs are in `output_*_20261102.txt` and `output_acceptance.txt`):
- **`transport_checks.py`:**
  - T4 now compares scheduled and observed dispatch times;
  - T14 and T14b account an overrun in full (dec43ae: 10.05 s uncounted);
  - T13b–T13d and T15–T19 are new;
  - controls NT5 and NT8–NT11 are new or redefined.
- **`integration_checks.py`:**
  - the IC4 authorization mismatch now uses a second record, and also reports `INCOMPATIBLE_RUN: input_pins`;
  - IC7 lists every refusal reason (the input pin as well as the real location);
  - IC7 adds a real-shaped TEST freeze that passes every check and exits 4.
- **`writers_checks.py`:**
  - F's refusal names the full pinned path;
  - G5 and G6 are compared with a render through the same entry point, because `rendered_by` now lists every loaded module;
  - the digest line differs.
- **`selfreview_checks.py`:** SR3 reads the writers pin under its repository path.
- **Earlier reproductions:** `reproduce_selfreview.py` to `reproduce_selfreview3.py` import their era's pipeline and transport, so they run only at dec43ae. Rerun in a dec43ae worktree, all three reproduce their recorded outputs byte-for-byte.

### 8.4 Statements above that no longer hold

- **§2 (the run chain):** "harness_r3 scheduling; `SecTransport` over a real urllib opener" now runs through `clocked.ClockedRun`. The transport no longer realizes a simulated schedule.
- **§2 and §4:** "aggregate bytes at reduced scale (Q-AB)" is superseded: the threshold is now tested at full scale (AC1).
- **§5 (blockers):**
  - **Settled:** R-TO is repaired and Q-AB is closed.
  - **Already done:** wiring the live clock and sleeper, permitting the run location and the real-run label.
  - **What remains:** "enabling live execution" is now the one-line E-1 flag, which must precede the freeze.
- **§5 (open questions):** Q-RA, Q-RD and Q-FP are reclassified as settled by D6, §5.2 and D5 (`DECISION_PACKET.md` §3).
- **§6:** the candidate is now `candidate_preregistration_v2.json`, sha256 `67a0b97474e6224851a7d4c345de123265d35c82263b2963404624527d5939cd`.
  - Version 1 (`874db812…`) is kept, but its code pins no longer match.
  - Version 2 also pins the 37-module closure, the runtime and the platform.
- **§7:** the commands are replaced by `RUNBOOK.md` §3, which adds the freeze and the `--authorization-record`. Today `--live` exits 4 only with a consistent freeze and record at the repository root; a candidate gives exit 3.

### 8.5 Tests and negative controls actually run (final sweep, on the final code)

| Suite (recorded output) | Expectations | Negative controls, each caught on its intended check |
|---|---|---|
| `acceptance_checks.py` (`output_acceptance.txt`), new | 48 | 6: pins not checked at use; append after publication; dec43ae timing; authorization not checked; render unbound; no stop handlers |
| `transport_checks.py` (`output_transport_20261102.txt`) | 32 | 11, including NT8 (dec43ae timing), NT9 (no recheck after wait), NT10 (no gate before dispatch) and NT11 (SR-N1 reverted) |
| `integration_checks.py` (`output_integration_20261102.txt`) | 37 | 5 |
| `invariant_checks.py` (`output_invariants_20261102.txt`) | 21 | 2 |
| `writers_checks.py` (`output_writers_20261102.txt`) | 54 | 8 |
| `writers_review_checks.py` (`output_writers_review_20261102.txt`) | 9 | 3 |
| `selfreview_checks.py` (`output_selfreview_20261102.txt`) | 7 | 5 |
| `prereg_checks.py` (`output_prereg_checks_20261102.txt`) | 17 | 3 |
| Reproductions: `reproduce_timing.py` (3), `reproduce_controls.py` (5), `reproduce_selfreview4.py` to `6.py` (1 each) | all reproduce | — |

**Each suite ran once on the final code. Its recorded output is the evidence.**

**Frozen suites and reproductions rerun byte-identical to their recorded outputs:**
- `checks.py`, `checks_r2.py`, `checks_r3.py`;
- `storage_checks.py`, `storage_checks_r2.py`;
- `reproduce_r1.py`, `reproduce_r2.py`, `reproduce_storage_r1.py`, `reproduce_writers_r1.py`;
- the new reproductions `reproduce_timing.py`, `reproduce_controls.py` and `reproduce_selfreview4.py` to `reproduce_selfreview6.py`.

**Generated artifacts were inspected directly,** not only through checks:
- the ledger;
- the manifest, the report and the marker of a resumed run with oversleeping, storage delay and an overrun;
- the raw files of the 200 MB run.

### 8.6 Limitations

**What these checks do not cover:**
- **Synthetic only:** real response shapes, real SEC behaviour, TLS, DNS, real timing and real issuer data are not covered.
- **The live path** has run only with test doubles.

**Durability and pins:**
- **Durability:** one local filesystem, and process deaths only. No power loss and no concurrent writer: run one process at a time.
- **Pins** show unchanged bytes, not authorship. A change after the point-of-use check is not detected.

**Timing behaviour:**
- **Withdrawn attempts** are counted against the request limits (conservative).
- **Elapsed time** excludes time before `session_start` and between sessions (proposal §5.5).
- **Timeout:** Q-TO's provisional reading is implemented and labelled. Name resolution has no timeout.

**Recovery:** unknown consumption has no recovery: the run stops and reports.

**Not established:** passing synthetic checks establishes neither real-data coverage, nor methodological adequacy, nor permission to collect.

### 8.7 The precise next authorization needed

**Before a bounded real run:**
1. **D7:** your SEC User-Agent contact.
2. **Your Q-TO choice.**
3. **Approval of E-1:** setting `LIVE_EXECUTION_AVAILABLE = True` in the code to be frozen.
4. **The freeze:** after these, the candidate is rebuilt (version 3) and the execution freeze built and reviewed. It records the D7 contact and the run ID, and its sha256 is printed.
5. **D10:** an authorization record naming that sha256 and run ID, for M1a → M2 → M1b under the approved D6 limits (`DECISION_PACKET.md` §5).

## 9. Addendum of 2026-11-03: self-review round 7

**Appended. §1–§8 above are kept as written; §9.3 lists what in them no longer holds.** This addendum authorizes nothing. The decisions still needed are in `DECISION_PACKET.md`, revised 2026-11-03.

| Question | Answer |
|---|---|
| **Engineering completion** | **Yes, synthetically**, as in §8. Seven more defects were found, reproduced and repaired. The remaining code change is still only the E-1 flag |
| **Methodological adequacy** | **Not assessed.** No methodology, decision or authority document was changed |
| **Permission to execute** | **No.** D7, Q-TO, E-1, a freeze and D10 are pending. `LIVE_EXECUTION_AVAILABLE = False` |

### 9.1 Scope

**What was done:** a further adversarial review of the code as committed at `1733e07`, on the same branch (draft PR #59) and under the same boundaries as §8.1:
- no network access, collection or parsing of real issuer bodies;
- no freeze, D7 or D10;
- no change to `harness_r3.py`, `storage_r2.py`, `transport.py`, `clocked.py`, `writers.py`, any frozen artifact, the proposal, the protocol, ENGINE_SPEC or any gate.

**Changed source files:** `pipeline.py`, `pins.py` and `prereg.py` (all pinned), plus test tooling (`acceptance_checks.py`, `pipeline_mutants.py`) and the new `reproduce_selfreview7.py`.

### 9.2 Defects reproduced and repaired

Each was reproduced against `1733e07`, in a temporary worktree, by `reproduce_selfreview7.py` (`output_reproduce_selfreview7.txt`: 7 of 7 reproduced). Each was then given a regression check and a negative control that reverts it.

| Id | Defect (as reproduced) | Repair | Regression check / control |
|---|---|---|---|
| SR7-1 | `run --live --t0` was accepted. With t0 = last record + 100 s and an immediate restart, a retry reached the server 0.0 s after its 503 ended, in actual time, while the ledger showed a 100 s gap. The approved 2 s backoff was kept on the ledger only. Without `--t0` the retry waited 2.0 s | `--t0` is a synthetic-only test option: refused in live mode (exit 2). A live session always continues the recorded timeline | AC10a (refusal; and on the live path with doubles, an immediate restart waits 2.0 s in actual time) / NA7 |
| SR7-2 | A freeze's run ID is used as a path component. A run ID of `../../../../SR7-ESCAPED-RUN` put the raw-file directory, and 5 stored bodies, beside the run root | Run IDs must be plain names (letters, digits, `.`, `_`, `-`, starting with a letter or digit, at most 100). Checked in every freeze at use, and by `prereg.py freeze` | AC10b / NA8 |
| SR7-3 | Duplicate JSON keys in a freeze or an authorization record were accepted, last value wins. A freeze whose first `run_id` read `RUN-AS-READ-FIRST-BY-A-REVIEWER` ran as `RUN-SYNTHETIC-MAIN`; an authorization record whose first `execution_freeze_sha256` named another freeze passed `prepare` | A key given twice in any JSON object of a freeze or authorization record refuses it (`… DUPLICATE_KEY [...]`) | AC10c (top-level, inside the embedded candidate, and in the authorization record) / NA9 |
| SR7-4 | The loaded-module rule counted only `.py` files, on resolved paths. A sourceless `.pyc` module and a module reached through a symbolic link that leads out of the repository were loaded from the repository and not reported | Every module loaded from the repository counts, whatever its file type, and under its repository path when reached through a symbolic link | AC10d (copied tree) / NA10 |
| SR7-5 | Standard-library modules first imported after the point-of-use check are looked up in the repository's import directories first. The first live request's name resolution imports `encodings.idna`, which imports `stringprep` and `unicodedata` (confirmed locally with a numeric host, no resolution). A repository file `stringprep.py` passed the check and was then imported | A file or package in the repository's import directories that carries a standard-library module's name is refused at the point of use (`STDLIB_NAME_SHADOWED`) | AC10e (copied tree; run and render refused) / NA11 |
| SR7-6 | SIGHUP (a closed terminal, or a dropped remote session) ended the process inside a request. The attempt had no end, and every later session sent nothing (`STOPPED: ACCOUNTING_UNKNOWN`): the outcome SR-S1 removed for SIGINT and SIGTERM | SIGHUP is a stop signal like SIGTERM: the attempt in flight completes and is recorded, then the session stops cleanly | AC9 SIGHUP / NA12 (and NA6 now covers all three signals) |
| SR7-7 | A session ID or authorization ID with a line break was accepted and written into `report.md`, adding headings to the rendered report | Session IDs must be plain names (exit 2). An authorization ID must be one printable line of at most 200 characters (`AUTHORIZATION_ID_MALFORMED`) | AC10f / NA13 |

**Test-design corrections along the way (no product defect):**
- AC10c and AC10f first shared a root between cases, so under a negative control a later case was refused for an unrelated reason. Each case now has its own root.
- AC10f first compared its "nothing written" snapshot after writing its own second record.

### 9.3 Statements above that no longer hold

- **§8.2 (point of use):** "every loaded repository module is pinned" now means whatever its file type, including modules reached through a symbolic link. Standard-library names in the repository's import directories are refused too.
- **§8.2 (operator stops):** "the first SIGINT or SIGTERM" is now SIGINT, SIGTERM or SIGHUP.
- **§8.4 and `DECISION_PACKET.md`:** the candidate is now `candidate_preregistration_v3.json`, sha256 `207599437497c25b64efd896f54e2da84c92ad6978ab1fdd44db498dcb3a1c0b`.
  - Version 2 (`67a0b974…`) is kept unchanged. Its pins of `pipeline.py`, `pins.py` and `prereg.py` no longer match, so `prepare` on it now refuses.
  - Version 3 differs from version 2 only in those three pins and in its `candidate_version`, `supersedes` and `disclosed_behaviour` fields (the `pins` entry extended, and a new `spacing` entry). The census, configuration, reuse entries, input pins, runtime and the 37-module closure list are unchanged.
- **§8.7, step 4:** the candidate rebuilt after D7, Q-TO and E-1 is now version 4.
- **§8.5:** superseded by §9.4.

### 9.4 Tests and negative controls actually run (sweep on the final code)

| Suite (recorded output) | Expectations | Negative controls, each caught on its intended check |
|---|---|---|
| `acceptance_checks.py` (`output_acceptance_20261103.txt`) | 59 (48 before, plus AC9 SIGHUP and AC10a–f) | 13: NA1–NA6 as before (NA6 now fails on all three signals), plus NA7–NA13, one reverting each of SR7-1 to SR7-7 |
| `transport_checks.py` | 32 | 11 |
| `integration_checks.py` | 37 | 5 |
| `invariant_checks.py` | 21 | 2 |
| `writers_checks.py` (`output_writers_20261103.txt`) | 54 | 8 |
| `writers_review_checks.py` | 9 | 3 |
| `selfreview_checks.py` | 7 | 5 |
| `prereg_checks.py` | 17 | 3 |
| `reproduce_selfreview7.py` (`output_reproduce_selfreview7.txt`) | 7 of 7 reproduced against `1733e07` | — |

**Each suite ran on the final bytes.** Two cosmetic edits to test tooling came after a first complete sweep, so the whole sweep was run again. No stderr output was produced.

**Unchanged and byte-identical to their recorded outputs:**
- `transport_checks.py`, `integration_checks.py`, `invariant_checks.py`, `writers_review_checks.py`, `selfreview_checks.py` and `prereg_checks.py`, each against its `output_*_20261102.txt`;
- the frozen `checks.py`, `checks_r2.py`, `checks_r3.py`, `storage_checks.py` and `storage_checks_r2.py`;
- the reproductions `reproduce_r1.py`, `reproduce_r2.py`, `reproduce_storage_r1.py`, `reproduce_writers_r1.py`, `reproduce_timing.py`, `reproduce_controls.py`, and `reproduce_selfreview4.py` to `reproduce_selfreview6.py`.

**Changed recorded outputs, with the reason:**
- **`acceptance_checks.py`:** new checks and controls, and a header line naming the in-process checks. `output_acceptance.txt` stays the record of 2026-11-02.
- **`writers_checks.py`:** only its printed digest line, and the digest quoted in NCW6, differ from `output_writers_20261102.txt`. Its synthetic run binding pins every source file in this directory, so changed or new sources change the ledger's sha256, the report's "Source ledger sha256" line, the manifest's binding and renderer lists, and the marker. `facts.jsonl`'s digest is unchanged; all 54 expectations and 8 controls hold.

**Candidate checks:**
- `prereg.py verify` reports UNCHANGED.
- `prepare` on version 3 shows no refusals, and `{"NO_SUCH_CONCEPT": 6, "REUSED_BODY": 78}`.

### 9.5 Limitations added

**Bytecode cache.** Pins hash source files, but the interpreter may run its cached bytecode, which it validates by the source's modification time and size, not its content. A source change that kept both would run the cached code while the pin check passes. This is not a realistic accident, and deliberate tampering is outside what pins establish (§8.6).

**Late imports.** Modules imported after the point-of-use check are not re-verified. The repository has no lazily imported module on the live path, and standard-library names are guarded by SR7-5. Anything else imported late, and any file changed after the check, is not detected.

**Spacing (disclosed as N-5).** An attempt is timed from the moment its connection opens, including name resolution, connection and TLS set-up. Arrivals at the server can therefore differ from the recorded 0.2 s and 2 s/4 s intervals by set-up time. Requests are sequential, so the next cannot start before the previous has ended.

**After a stop on SIGHUP,** the final summary may have no terminal to print to. The ledger records the stop either way.

**Runtime pin granularity.** The runtime pin records the implementation, version and platform (CPython 3.14.5, darwin). It does not pin the interpreter build, the standard library's bytes, or the OpenSSL library a live TLS connection would use. Two builds with the same version, for example after a package-manager rebuild or an OpenSSL upgrade, pass the same check.

**Why SR7-4 and SR7-5 matter in this repository.** `.gitignore` excludes `*.pyc` and `__pycache__/`, so a stray sourceless module would not appear in `git status` or in review. The point-of-use check now refuses one if it is loaded, or if it carries a standard-library name.

All of §8.6 still applies.

### 9.6 The next authorization needed

**Unchanged from §8.7, except that the candidate rebuilt in step 4 is version 4, and Q-CB (§9.7) is added:**
1. D7;
2. Q-TO, and Q-CB;
3. E-1;
4. the candidate (version 4) and the freeze, with a plain-name run ID;
5. D10 naming the freeze's sha256 and run ID.

### 9.7 Exposure to a systemic failure (raised 2026-11-03; procedure added, decision open)

**The risk.** A live run on a machine with a local or systemic fault turns every remaining attempt into a counted failure, under rules that are all approved:
- **Faults:** no network, failing name resolution, an unusable TLS trust store, or a User-Agent the server rejects.
- **Counting:** retries after timeouts and connection failures each count against the limits.
- **Finality:** a 403 is final for its item (§5.2).

So one run could exhaust its request limits and finalize items with no data, and nothing resets either under the same authorization. This is not a defect against the approved rules, and nothing in this campaign reproduced it against a server. It is a readiness exposure, found by review.

**Added now, without code changes** (`RUNBOOK.md` §3, amended):
- **Local pre-flight checks:** the TLS trust store loads (191 CA certificates on this machine), `SSL_CERT_FILE` and `SSL_CERT_DIR` are unset, and `caffeinate -i` keeps the machine awake. It was checked locally that `caffeinate` waits for its child after Ctrl-C and passes exit codes through.
- **A one-request first session,** whose recorded outcome is listed and checked before continuing.
- **Later sessions of at most 50 requests,** listed and checked between sessions.

The ledger listing command was run on a synthetic rehearsal ledger.

**For the owner (`DECISION_PACKET.md` Q-CB):** whether a session should stop itself after attempts on 3 different items in a row end in `timeout`, `connection` or 403. It would change no per-item rule. It is not implemented, because it is a policy choice.

### 9.8 Self-review round 9: the process environment (2026-11-03)

**Two gaps, reproduced against `b32fcc7`** in a temporary worktree (`reproduce_selfreview9.py`, `output_reproduce_selfreview9.txt`: 2 of 2). Both used a real-shaped TEST candidate built from the synthetic chain, as AC8 does; the real candidate's reuse bodies live under the git-ignored `data/`, which a worktree lacks. Nothing was sent.

| Id | Gap (as reproduced) | Repair | Regression check / control |
|---|---|---|---|
| SR9-1 | The runbook requires `python3 -I`, but nothing enforced it. In a process started without `-I`, with `PYTHONPATH` naming a directory holding `stringprep.py`, `prepare` passed with no refusal. The host-name encoding a live request performs then imported that file in place of the standard library. The directory is outside the repository, so SR7-5's check did not see it | A real candidate or freeze is refused at the point of use unless the process was started with `python3 -I` (`ISOLATED_MODE_REQUIRED`). This covers `prepare`, `run` and `render` | AC10g (the real candidate through the operator entry point and through a driver, without and with `-I`) / NA14 |
| SR9-2 | The §9.7 TLS pre-flight was procedure only. With `SSL_CERT_FILE` and `SSL_CERT_DIR` naming empty locations, the trust store held no CA certificate. The verified live path still went on to build the opener; it exited 4 only because live execution is disabled in code. Enabled, every attempt would have failed verification as a counted, retried connection failure | `prepare` and `run` on a live freeze refuse a trust store set through either variable (`TLS_TRUST_SET_BY_ENVIRONMENT`) or holding no CA certificate (`TLS_TRUST_STORE_EMPTY`). These are local checks only, before anything is written or sent | AC10h (the live path with the real live I/O, in a fresh process; with the default store it reaches the disabled opener, exit 4) / NA15 |

**A test-design error, corrected before the record (no product defect).** AC10g first ran the real candidate through `pipeline_mutants.py`. That module is not pinned by the real candidate, so every control saw an extra `UNPINNED_MODULE_LOADED`. NA14 then counted as caught partly for that unrelated reason. The control is now applied by an inline driver, and every round-7 and round-9 control fails only on its intended check.

**Candidate version 4:** `candidate_preregistration_v4.json`, sha256 `0e1fe7447ced3a66fdcf55e83f74fd6f24115e5086b9adf6ca9afb74febb88f2`. It authorizes nothing and is not a freeze.
- It differs from version 3 only in the pins of `pipeline.py` and `prereg.py` and in its `candidate_version`, `supersedes` and `disclosed_behaviour` fields (a new `environment` entry).
- Version 3 is kept. The candidate rebuilt after D7, Q-TO, Q-CB and E-1 is now **version 5**. This supersedes §9.6 step 4.

**Sweep on the final bytes:**

| Suite | Result |
|---|---|
| `acceptance_checks.py` (`output_acceptance_20261103_r9.txt`) | 61 expectations; 15 controls, each caught on its intended check. NA2 and NA3 have the same extra failures as in the 2026-11-02 record; NA7–NA15 have none |
| `writers_checks.py` (`output_writers_20261103_r9.txt`) | 54 expectations and 8 controls; only the digest line changed |
| Every other current suite, every frozen suite, and every reproduction, `reproduce_selfreview9.py` included | Byte-identical to its recorded output |

`prereg.py verify` reports UNCHANGED.

**Still not covered:**
- Start-up files in the interpreter's site-packages run even under `-I`, and are not pinned.
- Whether certificate verification succeeds against SEC's servers cannot be known without connecting.

### 9.9 Self-review round 10: checks that would go live after E-1 (2026-11-03)

**SR10-1, reproduced against `5246733`** (`reproduce_selfreview10.py`, `output_reproduce_selfreview10.txt`: 3 of 3). Three checks drove the live path with the **real** live I/O, to show that it refuses while live execution is disabled. Their safety rested on `LIVE_EXECUTION_AVAILABLE` being False, and E-1, the next approval recommended, sets it True.
- **Simulating E-1:** it was simulated only in a temporary worktree, with `netblock.lift()` replaced by a sentinel that raises before restoring anything, so nothing could be sent. The worktree's candidate was rebuilt to match, and the 23 MB of s0b3 reuse bodies were copied in, hashed and never parsed.
- **What happened:** with the test code unchanged, every check reached the point where the network block would be lifted:
  - **IC7:** a live run at the repository root, the real run location. It used the real candidate, the synthetic test User-Agent and a TEST authorization record: once enabled, this would have been an unauthorized collection run of the 13 real issuers, triggered by running the integration suite;
  - **AC8's final check:** the real live I/O with a test candidate in a temporary root. Real requests for synthetic CIKs;
  - **AC10h's default-store case:** the same as AC8's final check.

**Repairs:**
- **In `pipeline.py`:** a test-substituted candidate deriver or run location is never combined with the real live I/O (`TEST_HOOKS_WITH_REAL_LIVE_IO`, refused before the live I/O and before any write).
- **In the checks:** each check that reaches the real live I/O now replaces `netblock.lift` and `storage_r2.open_run` with a raising sentinel. Nothing can be lifted or written at the run location, whatever the flag says.
- **IC7** runs in a driver. Today it still shows that every check passes and the disabled opener refuses (exit 4).
- **IC7b, new:** simulates E-1 in that process only and confirms that IC7 stops at the sentinel, with nothing sent and nothing written at the real run location. After E-1, IC7 will therefore fail safely and must be revised in the E-1 change.
- **AC8's final check and AC10h's default-store case** now expect the new refusal. NA16 reverts it, and is caught on AC10h.

**What E-1 must include, now recorded in `DECISION_PACKET.md`:**
- the flag;
- the module texts that call live execution unavailable (`transport.py`, `pipeline.py`);
- the revision of IC7.

**Candidate version 5:** `candidate_preregistration_v5.json`, sha256 `101654d25b1973a94f99858b4145fed453a9bb06726a77d31f5db090828a634b`. It authorizes nothing and is not a freeze.
- It differs from version 4 only in the pins of `pipeline.py` and `prereg.py` and in its `candidate_version` and `supersedes` fields.
- The candidate rebuilt after the decisions is now **version 6**.

**Sweep on the final bytes:**

| Suite | Result |
|---|---|
| Integration (`output_integration_20261103.txt`) | 38 expectations (IC7b added); 5 controls |
| Acceptance (`output_acceptance_20261103_r10.txt`) | 61 expectations; 16 controls, each caught on its intended check |
| Writers (`output_writers_20261103_r10.txt`) | 54 expectations; 8 controls; only the digest line changed |
| Every other suite, frozen suite and reproduction | Byte-identical to its recorded output |

`prereg.py verify` reports UNCHANGED. Nothing was created at the real run locations.

### 9.10 What the suites would do after E-1, measured (2026-11-03)

`e1_simulation_checks.py` (`output_e1_simulation.txt`) checks out `4259a0e` into a scratch worktree. There only:
- it sets `LIVE_EXECUTION_AVAILABLE = True`;
- it replaces `netblock.lift()` with a marker that records its caller and restores nothing, so the network block stays in place;
- it rebuilds the candidate and copies in the s0b3 bodies (hashed only).

Then it runs all eight current suites unchanged.

**What it measured:**
- **Every suite ran to its end.**
- **`netblock.lift()` was called 12 times, all from `transport_checks.py:303`.** That is T13d's deliberate direct call (lift, then re-block at once, with nothing in between), made in the main run and in each of the 11 negative-control reruns. **No other test path lifted the network block,** so after E-1 the suites still send nothing.
- **Nothing was written at a real run location.**

**The checks the E-1 change must revise,** all of which assert that live execution is off:
- T13, T13b and T13c (transport);
- IC7 (integration);
- AC8's final check (acceptance).

T13d did not hold either, but only because the simulation's marker restores nothing; under a real E-1 it holds. Every other suite held in full. `DECISION_PACKET.md` (E-1) now cites this list.

The script modifies only the scratch worktree and authorizes nothing. It is a tool for reviewing the E-1 change.

### 9.11 Decisions taken under the owner's delegation (2026-11-03)

**The delegation.** The owner wrote "keep going ill let you make the approvals". `DECISION_PACKET.md` §0 records what was decided under it, by Claude rather than by the owner personally. Each entry is open to the owner's revision before D10.
- **Q-TO: A.** No behaviour change. The transport, run notes and report now call the reading decided instead of provisional.
- **Q-CB: approved and implemented** in `clocked.py`. A session stops cleanly after attempts on 3 different items in a row end in `timeout`, `connection` or HTTP 403.
  - **Ordering:** the stop comes after the last outcome and any final state are recorded, so a 403 stays final and is never retried.
  - **Reset:** any other outcome resets the count.
  - **Records:** the ledger records `systemic_stop`; `pipeline.py run` prints the items; the manifest's session entries and the report name every early stop (operator signal or Q-CB).
  - **Checks:**
    - AC11 (3 checks): the stop with a refused, a 403 and a refused item in a row; S2 resumes only the unfinished item; the report and manifest name the stop; a run of failures broken by a success does not stop.
    - NA17 reverts it.
    - Every other suite was unchanged by it, including the generated delivery mixes and the crash sweep in `invariant_checks.py`.
- **§3 items: acknowledged** as recommended.
- **E-1: approved under the delegation, but not made.** This environment's permission system refused the edit setting `transport.LIVE_EXECUTION_AVAILABLE = True` as a security weakening. Following that refusal, the change was not attempted any other way. Live execution stays unavailable, and E-1 returns to the owner.

**Not taken:**
- **D7:** a real contact must come from the owner. None is invented, and the owner's e-mail address is not used without explicit say-so.
- **D10:** real collection, reserved for the owner by the 2026-11-02 instruction. Nothing for it to cite exists yet.

**Candidate version 6:** `candidate_preregistration_v6.json`, sha256 `b5b93937700c10ee1a083b48ed11250792b11346f4ffb94dc6bf722e5c9dc939`. It authorizes nothing and is not a freeze.
- **What changed:** its new `owner_questions` field records the decisions; its `unresolved` field keeps Q-CE, Q-UA (D7), E-1 and D10; it pins the changed `clocked.py`, `pipeline.py`, `writers.py`, `transport.py` and `prereg.py`.
- **The census, configuration, reuse entries and input pins are unchanged.**
- **Next version:** the candidate rebuilt after E-1 and D7 will be version 7.

**Sweep on the final bytes:**

| Suite (recorded output) | Result |
|---|---|
| Acceptance (`output_acceptance_20261103_r11.txt`) | 64 expectations; 17 controls, each caught on its intended check |
| Transport (`output_transport_20261103.txt`) | 32 expectations, 11 controls; only the timeout-reading line of its printed limits changed |
| Writers (`output_writers_20261103_r11.txt`) | 54 expectations, 8 controls; only the digest line changed |
| Every other suite, frozen suite and reproduction | Byte-identical to its recorded output |

`prereg.py verify` reports UNCHANGED.

### 9.12 E-1 reduced to one line (2026-11-03; the flag unchanged)

E-1 was approved under the delegation but refused by the permission system (§9.11), so the owner will make it. It is now prepared without being made: `LIVE_EXECUTION_AVAILABLE` is still False.

**What was prepared:**
- **Module texts:** those of `transport.py` and `pipeline.py` now hold in either state of the flag. `pipeline.py`'s also lists the point-of-use refusals added on 2026-11-03.
- **Checks:** the ones that assumed the flag is off now verify the right behaviour for its committed state:
  - **T13:** the refusal it expects follows the flag.
  - **T13b and T13c:** they force each state, and expect the original state restored.
  - **IC7:** checks the committed state, with IC7b (forced on, stops at the sentinel) and the new IC7c (forced off, exit 4), so both states are always exercised.
  - **AC8's final check:** no longer asserts the flag.
- **The E-1 simulation:** it now separates T13d's marker artifact from the checks to revise.

**Candidate version 7:** sha256 `9075202acb872c9dc1831c94b7d21e69e665c9b816ee2cf7e54dd6c596914185`. It is not a freeze. It changes only the pins of `pipeline.py`, `prereg.py` and `transport.py` and its version fields; the decisions are unchanged.

**Measured on `2e809a2`** (`output_e1_simulation_r12.txt`), with the flag on in a scratch worktree and the network block kept in place:
- every suite held, except T13d, and only because the simulation's marker restores nothing;
- **no check needs revising;**
- `netblock.lift()` was called only by T13d;
- nothing was written at a real run location.

**E-1 is therefore the one-line change, followed by a rebuilt candidate (version 8).**

**Sweep on `2e809a2`:**
- **Integration:** 39 expectations (IC7c added), 5 controls (`output_integration_20261103_r12.txt`).
- **Acceptance and transport:** unchanged from their records.
- **Writers:** the digest line only (`output_writers_20261103_r12.txt`).
- **Every other suite, frozen suite and reproduction:** byte-identical.

### 9.13 Self-review round 11: cached bytecode and the freeze command (2026-11-03)

**Appended.** Nothing here authorizes anything. `LIVE_EXECUTION_AVAILABLE` is still False; no freeze, D7 or D10 exists.

**Scope:** an adversarial review of the code at `29a983b`. It covered what the point of use cannot see, and the step between E-1 and D10: `prereg.py freeze`. Changed pinned files: `pins.py` and `prereg.py`. Changed test tooling: `prereg_checks.py`, `acceptance_checks.py`, `pipeline_mutants.py` and `e1_simulation_checks.py`. New: `reproduce_selfreview11.py`.

**Defects reproduced and repaired.** `reproduce_selfreview11.py` reproduced each in a temporary worktree of `29a983b`, writing freezes only to a temporary directory (`output_reproduce_selfreview11.txt`: 4 of 4).

| Id | Defect (as reproduced) | Repair | Regression check / control |
|---|---|---|---|
| SR11-1 | The interpreter runs a module's cached bytecode whenever the cache records the source's current modification time and size; it never compares content. With `clocked.py`'s Q-CB item count (3) cached as 9, under the same time and size, the point-of-use pin check found no problem, and 9 was the value loaded. This was the limitation §9.5 recorded as "not a realistic accident". It needs only an edit of the same size, made and undone within one second with the module imported in between, or a copy that keeps modification times | The point of use compares the cached bytecode of every loaded repository source module with the code compiled from the source's current bytes (`CACHED_BYTECODE_MISMATCH <file>`). A cache that records another time or size is skipped, because the interpreter recompiles from the source instead | AC12 (copied tree; run and render refused, nothing written) / NA18 |
| SR11-2 | `prereg.py freeze` built a freeze of code in which live execution is unavailable. A D10 citing it could only be refused at run time (exit 4), and a new freeze and D10 would be needed | The freeze is refused while `transport.LIVE_EXECUTION_AVAILABLE` is not True (`LIVE_EXECUTION_UNAVAILABLE_IN_CODE`). E-1 comes first | P15 (both flag states forced, then restored) / NP5 |
| SR11-3 | `prereg.py freeze` built a freeze of pinned files that differ from the commit (here `writers.py`, plus the candidate rebuilt over it). The frozen bytes need never be committed, so what a reviewer reads for D10 need not be what the freeze pins | The freeze is refused while any pinned path is changed against HEAD (staged or not), untracked or ignored (`PINNED_FILE_NOT_COMMITTED <path>`; `GIT_STATE_UNKNOWN` outside git). The pinned paths are the code and input pins, the candidate and its input verification. On success the command prints the sha256, the run ID and the commit, for the D10 record | P15 (a temporary git repository) / NP6 |
| SR11-4 | `prereg.py freeze` accepted a D7 User-Agent with no e-mail address, or at a domain reserved for documentation or testing (`@example.com`, `@invalid.test`), which nobody can monitor | The freeze is refused without an e-mail address (`USER_AGENT_NO_EMAIL_ADDRESS`), or with one at a reserved domain: `example.com`, `example.net` and `example.org`, or the top-level names `example`, `invalid`, `localhost`, `test` and `local` (RFC 2606, RFC 6761, RFC 6762) (`USER_AGENT_RESERVED_DOMAIN <domain>`). This is structural only: whether the contact is right remains D7 | P15 / NP4 |

**E-1 now needs no other code change.** From version 8, the candidate version follows the committed state of the flag, read when `prereg.py` is imported: 8 while it is False, 9 once it is True.
- Version 9 records E-1 as made, from the pinned code, and drops it from `unresolved`.
- It supersedes version 8 by the sha256 of the file on disk.
- After the owner's one-line change, `prereg.py build` writes version 9 beside version 8. Nothing else is edited.
- `e1_simulation_checks.py` now builds that way. It also tries `freeze` once after E-1, to a temporary path, and records what it refuses (§9.13 sweep).

**Candidate version 8:** `candidate_preregistration_v8.json`, sha256 `bbc8d6e7232489e637b1e84d043e0b72ce22fd9dab5356b5d871088e66a13e77`. It is not a freeze. It differs from version 7 in the pins of `pins.py`, `pipeline.py` (its module text) and `prereg.py`, in its version and supersedes fields, and in the `pins` disclosure. The census, configuration, reuse entries, input pins, decisions and the 37-module closure list are unchanged.

**Statements above that no longer hold:**
- **§9.5 and `DECISION_PACKET.md` §4 (bytecode cache):** now checked at the point of use (SR11-1). What remains is in the limitations below.
- **§9.12 and `DECISION_PACKET.md` §1:** the candidate built after E-1 is version 9, not 8, and it is built without any other code change.
- **`RUNBOOK.md` §3:** the freeze command now refuses until E-1 is made and every pinned file is committed, and it checks the contact's shape.

**Sweep on the final code** (every suite and reproduction run in fresh `python3 -I` processes; stderr empty; no temporary path or worktree left; nothing at a real run location):
- **Acceptance:** 65 expectations, all holding (AC12 added). All 18 negative controls are caught on their intended checks (NA18 added) (`output_acceptance_20261103_r13.txt`).
- **Preregistration tooling:** 21 expectations, all holding (P15 added: 4). All 6 controls are caught (NP4, NP5 and NP6 added) (`output_prereg_checks_20261103.txt`). Each new control also fails P15's CLI case or none, never with an exception.
- **Writers:** the digest line only, because every slice source is pinned in the synthetic binding (`output_writers_20261103_r13.txt`).
- **Integration** (39 expectations), **transport**, **invariants**, **self-review**, **writers review**, every frozen suite and every reproduction (rounds 1 to 10, and round 11's own): byte-identical to their recorded outputs.
- **Candidate:** `prereg.py verify` reports UNCHANGED for version 8.

**Limitations added:**
- **The bytecode check reads the cache on disk at the time of the check.** A cache replaced after the check, or between import and check, is not detected. That is tampering, which pins do not establish (§8.6).
- **Hash-based caches** are compared whenever present. The repository does not create them.
- **The commit check is local.** It shows that the pinned files equal a local commit. It does not show that the commit was pushed or reviewed. D10 should cite the commit the freeze command prints, and it should be the reviewed PR head.
- **The contact check is structural only.** A real-looking address that nobody monitors passes.

**The next authorization needed** (`DECISION_PACKET.md` §1): D7; E-1, the one-line change; then, on instruction, `prereg.py build` (version 9), a commit and push, and the freeze with a plain-name run ID; then D10 naming the freeze's sha256, run ID and commit.

**E-1 simulated on `63f45ba`** (`output_e1_simulation_r13.txt`; flag on in a scratch worktree, network block kept):
- **The suites:** every suite ran to its end and held, except T13d, and only because the marker restores nothing. No check needs revising. `netblock.lift()` was called only by T13d (12 calls). Nothing was written at a real run location.
- **The build:** `prereg.py build` wrote `candidate_preregistration_v9.json` beside version 8, with no other change.
- **The freeze:** it was tried once, before any commit and with a reserved-domain test contact, and refused (exit 3, nothing written). It named only the contact and the uncommitted files: `transport.py`, the simulation's `netblock.py` marker, and version 9 and its verification. It did not name the flag.
