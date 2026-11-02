# Metadata and Snapshot Slice: Offline Demo

**Status: SYNTHETIC DEMO. AUTHORIZES NOTHING.**

A small local web page for showing the offline work on PR #59. It drives the committed tooling: the operator pipeline, the durable ledger and store, the SEC transport (scripted responses only) and the research-only writers. It runs on the invented cases SYN01–SYN13 and shows the rendered artifacts as written.

## What it does not do

- **No real issuer data, collection or network:**
  - the server and every pipeline process import `netblock`;
  - the server binds to 127.0.0.1;
  - the page loads nothing remote.
- **Nothing is written to the repository or the real run locations.** Each scenario runs in a fresh temporary directory, which is deleted afterwards.
- **No methodology:** the page adds no scoring, ranking, labels or interpretation. Case cards quote the report's own "Final selection" line, and shading marks only the report's own run-incomplete flag.
- **No change to pinned code:** `prereg.py verify` stays `UNCHANGED`.

## Run it

From the repository root:

```text
python3 -I diagnostics/comparison_metadata_snapshot/demo/server.py            # then open http://127.0.0.1:8765/
python3 -I diagnostics/comparison_metadata_snapshot/demo/server.py --port 9000
```

**Deep links for presenting:**
- `#full_run`, `#stop_resume`, `#crash_recover` and `#refusals` open the Synthetic scenarios tab and run that scenario;
- `#candidate` opens the Candidate preregistration tab.

**A self-contained file,** for sharing or offline presenting, with every scenario precomputed (create-only):

```text
python3 -I diagnostics/comparison_metadata_snapshot/demo/server.py --export /path/to/slice-demo.html
```

## Tabs

- **Overview:** the three separate questions (engineering completion, methodological adequacy, permission to execute) and the pipeline flow.
- **Synthetic scenarios.** Each scenario takes a few seconds.
  - **One complete synthetic run:** prepare, run and render for 13 invented cases, with the per-case items and report sections.
  - **Clean stops and restarts:** stops every 40 requests and resumes in new processes; each case's report section is compared with an uninterrupted run.
  - **Crash and fail-closed recovery:** an injected process death. The new session sends nothing, and affected cases are flagged. Unflagged cases equal the uninterrupted run.
  - **Refusals:** live mode, session-ID reuse, an authorization mismatch, a timeline regression, a real preregistration in synthetic mode, and the real run locations. The ledger is byte-identical afterwards.
- **Candidate preregistration:** the committed candidate (sha256 `874db812…`, authorizes no run): the census, the hash-only verification of the reuse inputs, the open owner questions, D6, and the pins. This tab reads metadata only.

## Checks

`demo_checks.py` (recorded in `output_demo_checks.txt`): 17 expectations.
- **What it checks:**
  - every scenario's on-page checks hold;
  - the case order and verbatim rendering;
  - the refusal exit codes;
  - the candidate view;
  - no remote loads;
  - the create-only static export;
  - the repository and the candidate are untouched;
  - the temporary roots are removed.
- **Not tested:** browser rendering. It was checked by headless-Chrome screenshots during development only.
