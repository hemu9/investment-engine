# Metadata and Snapshot Slice: Pre-Collection Readiness Report

**Status: ENGINEERING CHECKPOINT FOR OWNER REVIEW. AUTHORIZES NOTHING.** Written 2026-11-01 UTC on the draft PR #59 branch.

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
