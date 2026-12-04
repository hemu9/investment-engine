# Pre-collection Campaign: Working Plan and Notes

**These notes grant no authority.** They record the plan, findings and progress of the offline pre-collection campaign (owner instruction, 2026-11-01), so the work can continue after context compaction.

- **Authorized:** offline preparation only: writers review and repair, an SEC transport tested without network, preregistration tooling with a *candidate* preregistration, a local reuse-input inventory (existence, sizes, hashes; **no parsing of real response bodies**), end-to-end synthetic integration, self-review, a runbook and a readiness report.
- **Not authorized:**
  - collection, or analysis of real issuer facts;
  - D7 (no User-Agent contact is invented) and D10;
  - an execution freeze;
  - accounting dispositions;
  - production, ENGINE_SPEC, schema or gate changes;
  - work beyond M1a → M2 → M1b;
  - prices, acceptance headers, semantic review or classification.

## Baseline (verified 2026-11-01)

- **Branch:** `codex/metadata-snapshot-slice-proposal`, head `7ab273e`. This equals PR #59, which is a draft and mergeable. Master is `c06c1c0`. The tree was clean.
- **Accepted, and frozen:** proposal Rev 3 + §9.1; `harness_r3.py`; `storage_r2.py` and `storage_driver_r2.py`; their checks and outputs; all reproductions; the saved diffs; the storage note.
- **Unreviewed claims:** `writers.py`, `writers_driver.py`, `writers_checks.py`, `output_writers.txt` (`7ab273e`). These are the current implementation and may be edited. `output_writers.txt` stays as the record of `7ab273e`.
- **Census source:** `diagnostics/q2_share_count_study/preregistration.json` (sha256 `43369aa7…`), field `issuers`, per protocol §2.1. The order is as stated in proposal and protocol §2.1.
- **s0b3 reuse manifest:** `fetch_manifest.json`, sha256 `e176e231…`, retrieved 2026-10-11T01:43–01:45Z with User-Agent `investment-engine-research contact@example.com`, which is the placeholder. **This is a fact to report, not to resolve.**
- **Census E:** the protocol says it is "recorded beside the selected E for comparison only", but no preregistration-metadata source fixes it. **Open question Q-CE.**

## Plan, with dependencies and acceptance criteria

| # | Work | Depends on | Acceptance |
|---|---|---|---|
| W | **Writers review.** Reproduce defects against `7ab273e` (loaded from git), then repair in place. Exercise stored-but-unsettled bodies and missing census-E metadata | — | A reproduction is recorded first; the review checks pass; `writers_checks.py` still reproduces `output_writers.txt` byte-for-byte, or the change is explained |
| T | **`transport.py`:** standard library; injectable opener, clock and sleeper; approved-endpoint allow-list; User-Agent validation (the placeholder is rejected; no contact invented); no redirects followed (a 3xx is a final status, as approved); retries and backoff left to the unchanged harness; a 30 s per-attempt timeout including slow reads; interrupted reads preserved as partials; scheduling that realizes the harness's pacing and backoff times; live opener construction unavailable (D7, D10) | — | `transport_checks.py`, mocked I/O only, with negative controls |
| P | **`prereg.py`:** builds and verifies the candidate preregistration and the reuse inventory (exists, size, sha256 only). Produces `candidate_preregistration.json`, `input_verification.json` and `.md` | T, W (code pins) | Deterministic; detects changes; no self-hash; marked "authorizes no run" |
| I | **`pipeline.py`** (prepare, run, render, verify; live refused; real-location guard) and **`integration_checks.py`:** a 13-case synthetic run in fresh processes covering every listed path | T, P, W | Hand-stated expectations; ledger and file inspection; negative controls |
| R | **Adversarial self-review:** trace raw bytes → report; reproduce and repair each defect; rerun the affected checks | I | No known in-scope blocker |
| D | **Docs:** `RUNBOOK.md`, `READINESS_REPORT.md`, an appendix to `PREPARATION_REPORT.md`, the PR description | all | One consolidated report |

## Policy dependencies to expose, not decide

- **Q-RA:** `Retry-After` is ignored; the approved backoff stays 2 s and 4 s. The header is recorded.
- **Q-RD:** redirects are not followed. A 3xx is a final `UNAVAILABLE`, per "any other HTTP status is final".
- **Q-CE:** the census E source.
- **Q-FP:** fresh pages named by a reused record but absent from s0b3 cannot be enumerated without parsing the record. They are decided at execution.
- **Q-UA:** the D7 contact. The s0b3 vintage was itself fetched with the placeholder User-Agent.
- **Q-TO:** the timeout is read as a 30 s total per attempt, covering connection and reading.
- **Q-AB:** the aggregate-byte threshold cannot be exercised at its approved scale (200 MB) without large synthetic data. It is tested at reduced scale, labelled as such.

## Progress log

- 2026-11-01: baseline verified, plan written.
- **W done** (reproduction `228255e`, then the repair):
  - **Repairs in `writers.py`:**
    - the state of an unfinished item now comes from its recorded attempts and stops: `INTERRUPTED_ATTEMPT`, then the recorded stop, then `RETRIES_REMAINING`, then `NOT_REACHED`;
    - render-time settlement is disclosed in the manifest, report and completeness;
    - census E is rendered from the binding;
    - the manifest's run section carries every binding field.
  - **Checks:** `writers_review_checks.py` (9 expectations, 3 controls).
  - **`writers_checks.py`** still holds. Only the manifest and marker digests change, because the manifest gains a per-case `census_E` field. `output_writers.txt` is kept as the `7ab273e` record.
- **T done:**
  - **New files:** `netblock.py` (method-level block; keeps ssl importable), `transport.py`, `transport_fakes.py` (a scripted handler inside a real urllib opener; exact fake clock), and `transport_checks.py` (23 expectations, 7 controls).
  - **`writers.py`** carries each item's `transport_observation` records in the manifest and reports timeout overruns.
  - **Findings:**
    - **R-TO:** only an overrun on a session's last request leaves elapsed under-counted. The next attempt's latency otherwise absorbs the lag.
    - **Q-RA:** `Retry-After` is recorded, not obeyed.
    - **Q-RD:** a 3xx is final, never followed.
  - **A defect in my own fake clock**, which rounded each advance and hung the scheduling loop, was fixed before any result was recorded.
- **P, I tooling:**
  - **`prereg.py`** (build, verify, hash). A dry run on the real inventory: 84 entries, 78 `VERIFIED` and 6 `VERIFIED_NO_BODY`; the harness verifier agrees; 9 issuers have no s0b3 archive pages (Q-FP). **The candidate is built at the end of the campaign, after the code is final.**
  - **`pipeline.py`:** `prepare`, `run`, `render`, `verify-prereg`. Live mode refuses; synthetic mode requires a synthetic preregistration; the real run location is refused.
  - **`synthetic_campaign.py`:** the 13-case main run plus the budget runs. A smoke test gave the expected finals.
  - **Next:** `integration_checks.py`, then self-review.
- **I done:**
  - **Files:** `integration_checks.py` (36 expectations, 5 controls) and `pipeline_mutants.py`. The main run is 13 synthetic cases.
  - **Coverage:**
    - a single session, five resumed sessions, a deterministic rerun and a persistence crash;
    - session-ID reuse and authorization mismatch, both refused;
    - an output crash;
    - the approved thresholds for aggregate requests (400), case bytes (15 MB) and elapsed time (7200 s); aggregate bytes at reduced scale;
    - the guards: live, non-synthetic and real location.
  - **Two findings handled:**
    - transport partial names used the ledger position; they now use URL and attempt, which is stable;
    - recorded stops repeat in every later session; this is session history, collapsed only for the equivalence comparison.
  - **Next:** R, the adversarial self-review.
- **R, first pass:** reproduction `0e9d110`, then repairs SR-1 to SR-4.
  - **SR-1:** a reuse input that changed since an earlier session is refused (`REUSE_INPUT_CHANGED`) before anything is written.
  - **SR-2:** `t0` defaults to the ledger's last recorded time, and an earlier `t0` is refused (`TIMELINE_REGRESSION`).
  - **SR-3:** the manifest and marker record `rendered_by`.
  - **SR-4:** the marker carries run completeness and request permission. The report now defines what `COMPLETE_RUN` means.
  - **Checks:** `selfreview_checks.py` (6 expectations, 4 controls).
  - **Changed recorded results:** the `writers_checks` digests (manifest, report and marker: `rendered_by` plus the completeness wording); integration NI5 now catches more failures (its `t0` reset is refused); the self-review reproduction prints a stable comparison instead of the live `writers.py` hash.
  - **Second-pass candidates recorded, not changed:**
    - the writers' "synthetic" labels are fixed text; a real-run label needs D10;
    - the live pipeline branch beyond refusal is documented, not implemented.
- **R, second pass:**
  - **SR-5 (`fe2630c`):** a case with unfinished work is flagged beside its selection.
  - **Invariant checks:**
    - **Built:** `invariant_checks.py` covers INV-A (restart schedules), INV-B (delivery mixes) and INV-C (a crash sweep). 21 expectations, 2 controls.
    - **They found:**
      - **SR-6:** a recorded `LIMIT` must govern over a later recovery-session `STOPPED`;
      - **SR-7:** stopped items must count as unfinished. Reproduction: `reproduce_selfreview3.py`.
      - **A fixture defect, not a product one:** the scripted server's per-process script position. It is now continued from the ledger's attempt count.
    - **Test-design errors corrected:** store-fault positions beyond the body count, and mixes picking never-requested URLs.
    - **NINV1:** it needed a dedicated assertion, because the SR-5 flag masks a lost `LIMIT` in the generic invariant.
  - **Next:** `prereg_checks.py`, the docs, then the final candidate build.
- **Finish:**
  - `63ad732`: the runbook;
  - `cb322cc`: the candidate preregistration (sha256 `874db812…`) and the input verification. It was built after the proposal's status note, because the proposal is a pinned input;
  - `READINESS_REPORT.md`, plus appended notes in `PREPARATION_REPORT.md`.
- **Campaign complete:** ready for consolidated owner review. No run is authorized.

## Execution-controls campaign (2026-11-02)

**Instruction:** complete the remaining engineering and readiness work for M1a → M2 → M1b as one campaign. The scope:
- reproduce and repair the timing defects;
- complete the execution controls without enabling collection;
- run integrated acceptance;
- consolidate the remaining decisions.

**Not authorized:**
- network access, real issuer analysis, a freeze, D7 or D10;
- methodology or authority-document changes;
- subagents.

**Progress log:**
- **Baseline:** PR #59 head dec43ae; master c06c1c0. Both demo branches and `.claude/` were preserved.
- **0a5d0e9:** the three timing defects reproduced against dec43ae.
- **cf82ffb:**
  - the `clocked.py` timing repair;
  - `pins.py`, and pipeline revision 2 with the freeze and authorization record and point-of-use verification;
  - writers binding and publication closure;
  - the version-2 candidate tooling;
  - `synthetic_chain.py`. `synthetic_campaign.py` is restored to its dec43ae bytes, so that the earlier reproductions still build their inputs.
- **d68b526:** `acceptance_checks.py`.
- **7dc85a6:** LC-1 (the live clock) and the enabled branch of `build_live_opener` behind the unchanged flag.
- **fd5abfc:** SR-N1 (the network block in a live run).
- **0829dc6:** SR-S1 (operator stops).
- **70b408e:** the EC reproductions against dec43ae.
- **Finally:** the candidate version 2 build (`67a0b974…`), the full sweep with dated outputs, the runbook, the readiness addendum and the decision packet.

**Test-design corrections made along the way:**
- IC4 wrote its second authorization record after taking its snapshot;
- AC4 expected 13 flagged cases, but SYN02 is delivered entirely by reuse;
- AC6 compared its snapshot after a re-render;
- AC8 ran its live-restored check in a root without the pinned inputs;
- T13b expected an installed empty ProxyHandler, but urllib installs none and drops its environment default.

None of these was a product defect.

**A regression found by the final sweep.** The SR-N1 change made `netblock` read `socket.socket.connect` at import. The older writer suites replace `socket.socket` with a plain function before importing it, so they crashed. The repair reads it with `getattr`, and the candidate was rebuilt (`67a0b974…`). Every suite was then rerun on the final bytes.

## Self-review round 7 (2026-11-03)

**Instruction:** the owner asked to continue working on the same campaign. The scope, boundaries and prohibitions of 2026-11-02 apply unchanged: no network, no collection, no real issuer parsing, no freeze, D7 or D10, no subagents.

**What was done:** a further adversarial review of the final code of 2026-11-02 (`1733e07`). Seven defects were found and reproduced against `1733e07` in a temporary worktree (`reproduce_selfreview7.py`, `output_reproduce_selfreview7.txt`). Each was then repaired, given a regression check in `acceptance_checks.py` (AC9 SIGHUP, AC10a–f), and covered by a negative control that reverts it (NA7–NA13):
- **SR7-1:** a live `--t0` above the recorded timeline let a retry skip the 2 s backoff in actual time, while the ledger showed it kept;
- **SR7-2:** a run ID containing `../` put the raw store outside the run root;
- **SR7-3:** duplicate JSON keys in a freeze or an authorization record were accepted, last value wins;
- **SR7-4:** loaded modules that were not `.py` files, or were reached through a symbolic link leading out of the repository, escaped the loaded-module rule;
- **SR7-5:** a repository file named like a standard-library module (`stringprep.py`) passed the point-of-use check and was then imported by the first live request's host-name encoding;
- **SR7-6:** SIGHUP ended the process inside a request, leaving unknown consumption;
- **SR7-7:** line breaks in a session ID or authorization ID added headings to `report.md`.

**Candidate version 3** (`20759943…`) supersedes version 2, which is kept. Only the pins of `pipeline.py`, `pins.py` and `prereg.py` changed, plus the version, supersedes and disclosure fields.

**Test-design corrections made along the way:**
- AC10c and AC10f first shared a root between cases, so under a negative control a later case was refused for an unrelated reason. Each case now has its own root.
- AC10f first compared its "nothing written" snapshot after the test had written its own second authorization file.

None of these was a product defect.

## Rounds 8 and 9 (2026-11-03)

**Round 8, docs only (`baf6a54`, `b32fcc7`).** A systemic failure would let a live run spend its authorized budget with no data. The runbook now has a pre-flight, a one-request first session and bounded sessions. Q-CB is raised for the owner and not implemented. The runtime pin's scope is disclosed.

**Round 9 (reproduction, then repair).**
- **SR9-1:** a real document is now refused outside `python3 -I`.
- **SR9-2:** a live run is now refused when its TLS trust store is set through the environment or empty.

**Candidate version 4** (`0e1fe744…`) supersedes version 3, which is kept. **Test-design correction:** AC10g first ran the real candidate through the unpinned `pipeline_mutants.py`; the control is now applied by an inline driver.

## Round 10 (2026-11-03)

**SR10-1:** IC7, AC8's final check and AC10h's default-store case reached the real live I/O. With E-1, IC7 would have run a real collection at the repository root under a TEST authorization record.

**Reproduction:** in a temporary worktree only, with E-1 simulated and a raising `netblock.lift` sentinel, so nothing could be sent.

**Repair:**
- **Product guard:** a test-substituted candidate deriver or run location is never combined with the real live I/O.
- **Sentinels in the checks:** `netblock.lift` and `storage_r2.open_run` raise, so the checks can neither send nor write.
- **IC7b:** checks that IC7 stops at the sentinel when E-1 is simulated.

**Candidate version 5** (`101654d2…`). E-1's change set now explicitly includes the module texts and the revision of IC7.

## Decisions under the owner's delegation (2026-11-03)

**The instruction:** "keep going ill let you make the approvals".

**Decided by Claude and recorded as such:**
- **Q-TO:** A.
- **Q-CB:** approved and implemented, with AC11 and NA17.
- **The §3 items:** acknowledged.

**Not done:**
- **E-1:** approved, but the permission system refused the flag change as a security weakening, so it was not attempted any other way.
- **D7:** the contact must come from the owner.
- **D10:** reserved for the owner, and nothing exists yet for it to cite.

**Candidate version 6** (`b5b93937…`) records the decisions.

**E-1 reduced to one line (2026-11-03).**
- The module texts hold in either state of the flag, and the checks follow its committed state; the flag itself is unchanged.
- **Candidate version 7:** `9075202a…`.
- **The E-1 simulation on `2e809a2`:** no check needs revising.

## Self-review round 11 (appended 2026-11-03)

- **Cached bytecode:** the point of use now compares the cached bytecode of each loaded repository source module with its source (SR11-1). Until now, an edit of the same size, made and undone within one second, could leave other code running while the pins matched.
- **The freeze command** now refuses:
  - code without live execution (SR11-2);
  - pinned files that are not committed (SR11-3);
  - a contact with no e-mail address, or at a reserved domain (SR11-4).
- **E-1 needs no other code change:** the candidate version follows the flag (8 now, 9 after E-1).
- **Candidate:** `candidate_preregistration_v8.json` (`bbc8d6e7…`).

`READINESS_REPORT.md` §9.13 is the account.

**E-1 simulated on `63f45ba` (appended 2026-11-03).** No check needs revising. `prereg.py build` wrote version 9 with no other change. `freeze` refused only the test contact and the uncommitted files, never the flag (`output_e1_simulation_r13.txt`).
