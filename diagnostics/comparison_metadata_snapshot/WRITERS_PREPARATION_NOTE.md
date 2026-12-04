# Manifest, Facts and Report Writers: Preparation Note

**Status:** written before implementation (owner authorization 2026-11-01). Research only and synthetic only.
- **Builds on:** `harness_r3.py` and `storage_r2.py`, both unchanged.
- **Not authorized:** network access, SEC requests, real issuer data, a preregistration freeze, an accounting disposition, or any artifact at the real run locations. D7 and D10 remain pending.

## Inputs (all frozen, read-only)

1. **The run's durable ledger** (`ledger.jsonl`) and raw directory, written by `storage_r2`. These are read with `storage_r2.read_ledger`, `session_defects`, `verify_bodies` and `find_orphans`, all of which only read.
2. **The binding** recorded on ledger line 0: run id, authorization, configuration, T, cases, and code and input pins.
   - **Code pins:** the writers render with `harness_r3.py` and its helpers, so the binding's harness and helper pins must equal the current files. Otherwise rendering is refused (`BINDING_CODE_MISMATCH`).
3. **The reuse input**, for a run that reused anything: the frozen reuse manifest path, its hash and its entries. It is re-verified with `harness_r3.verify_reuse` (read only). Its hash must equal the binding's `input_pins.reuse_manifest_sha256`.
   - A run that recorded reuse without a matching reuse input is refused (`REUSE_INPUT_MISSING` or `REUSE_INPUT_MISMATCH`). Reused bodies are not in the raw store, so nothing would be rendered from them.

**Refusals.** A ledger defect, a session defect, a missing or altered body, or a code-pin mismatch refuses rendering with the reasons stated, and **nothing is written**. A gap is exposed, never manufactured.

## How results are derived, without execution

The study results are re-derived from the frozen inputs by `RenderRun`, a subclass of `harness_r3.Run`. Its decision rules are unchanged: it overrides only **acquisition** and **unrecorded planning**.
- **Acquisition:** an item with a reuse result, a recorded final state, or a stored but unsettled body follows `harness_r3`'s own non-dispatching branches. Any other item is **never requested**. It gets its recorded stop (the last `not_attempted` reason, such as `LIMIT: …` or `STOPPED: ACCOUNTING_UNKNOWN`), `INTERRUPTED_ATTEMPT` if it has a start without an end, or `UNFINISHED: NOT_REACHED`.
- **Planning:** a page plan recorded in the ledger is used as recorded. A plan the run never recorded is marked `PLAN_NOT_RECORDED`, and its pages are `UNFINISHED: NOT_REACHED`.
- **Its transport refuses to be called.** It works on an in-memory copy of the ledger, so the source ledger and raw files are never written, and no unknown is resolved.

**For a completed run,** this reproduces the run's own results. **For an incomplete run,** it reports the results that the recorded evidence supports, and the report is marked `INCOMPLETE_RUN` with its reasons.

## Field provenance

| Artifact | Field | Source |
|---|---|---|
| `manifest.json` | Run identity, authorization, configuration, pins | Binding (ledger line 0) |
| | Ledger sha256 and line count | Ledger bytes |
| | Sessions: start and stop times, closed or not | `session_start` and `session_stop` records |
| | Known totals, unknown bytes and sessions, whether requests are permitted | `harness_r3.accounting` over the ledger |
| | Per item: kind, step, planned position or cap, final or recorded state, route | Recorded plans and states; `RenderRun` |
| | Per attempt: session, attempt number, start and end times, outcome, bytes, sha256, raw name | Attempt records. Times are labelled **"simulated retrieval clock; not public availability"** |
| | Origin `fresh`, `reused` or `none`; for reuse, the exact frozen manifest entry | Ledger `reused` records and the reuse input |
| | Orphans (`PARTIAL_BODY`, `UNREFERENCED_RAW`) with sha256 and size | `find_orphans`. Retained as observations, never used |
| `facts.jsonl` | One line per parsed revenue row | `RenderRun`'s raw rows |
| | Source binding: case, CIK, concept, URL, unit, array index, response sha256, raw name or reuse entry, delivering attempt | Ledger and reuse records |
| | Every reported field exactly as decoded. A JSON number is written as `{"json_number": "<exact text>"}`, a NaN or Infinity as `{"json_constant": "<name>"}`; nothing passes through floating point | The response body |
| | Both passes' primary class, duration status, kind, availability, basis and every reason | `RenderRun`'s pass-1 and pass-2 rows |
| `report.md` | Per case, in the binding's case order: both passes, the final selection (established E, provisional candidate, or gap), `FILED_ONLY` support and the cross-check note, blockers, the submissions record, notion (a) metadata enumeration, U_s determination with members, unresolved membership and unidentified listings, K(E, T), validation (`NOT_ASSESSED`), and unfinished, capped and limited items. Run-level: accounting and unknowns, orphans, and run completeness | `RenderRun` results, accounting and orphans |

**No row is invented** for an unavailable, refused, unparseable or missing response, and duplicate rows are all kept. The report states no eligibility, classification, `PASS`/`FAIL` or absence.

## Ordering and determinism

- **Fixed order:** cases follow the binding's order. Items within a case follow plan order: submissions record, step-1 pages, step-1 caps, concepts in their pinned order, step-2 pages, step-2 caps, then descriptors outside the plan. Facts follow case, concept, sorted unit, then array index.
- **Canonical output:** JSON uses sorted keys and fixed separators, and every artifact ends with one newline.
- **Deterministic:** the same frozen inputs give byte-identical artifacts.

## Writing, and behaviour after an interrupted write

1. **Compare first.** The three contents and a completion marker are built in memory. Before writing anything, every existing artifact or marker at the output location is compared:
   - an identical file is verified and reused;
   - **a differing one refuses the write** (`ARTIFACT_DIFFERS`), and nothing is written.
2. **Write each missing artifact safely:** to `<name>.partial.<n>`, created exclusively with the first free `n`, then `fsync`ed and hard-linked to its final name (a link never replaces). The partial name is then removed.
3. **Write the marker last:** `artifacts.complete.json`, holding the sha256 of each artifact and of the source ledger, by the same protocol.

**An artifact set is complete only if** the marker exists and every hash in it matches. After an interruption:
- the set has no valid marker and is **incomplete**;
- a later write reuses the identical finished artifacts and completes the rest;
- leftover partial files are never reused, deleted or presented, and are reported as residue.

## Acceptance cases (hand-stated expectations; independent reads of the files)

- **A, a completed multi-case run in fixed order.** Its cases cover:
  - a baseline;
  - a late conflict (`SELECTION_UNRESOLVED`, `LATE_EVIDENCE_CHANGE`);
  - conflicting listings and unresolved availability (unresolved U_s membership);
  - `FILED_ONLY` support with an unusable submissions record;
  - a failed (`UNAVAILABLE`) concept and an unparseable concept;
  - retries, with unavailable and unparseable pages;
  - caps;
  - exact numeric text and duplicate rows;
  - verified reuse with a recorded bodyless 404;
  - a refused reuse.
- **B, the same run resumed cleanly** over several sessions. Its artifacts must equal A's except for the session-scoped fields: session IDs, the ledger digest, and the run-record section.
- **C, a request-limit run:** `LIMIT` states, and work left unfinished.
- **D, interrupted runs:** a partial body, and an unreferenced body. The artifacts must show the interrupted attempt and unclosed session as unknown, that no request is permitted, the orphans with their hashes as unusable observations, and `INCOMPLETE_RUN`.
- **E, exact provenance:** each value's text equals its literal text in the fixture body bytes, including `100.10`, `12345678901234567890`, `1E3` and `NaN`. Duplicate rows are both present. Each row's response sha256 equals the fixture body's hash, and its delivering attempt matches the ledger.
- **F, refusals:** a missing reuse input and a code-pin mismatch each write nothing.
- **G, output safety:**
  - an interrupted output (a process killed before the marker, and during a partial write) is not presented as complete, and a rerun completes it while reporting the residue;
  - an existing differing artifact is refused, with nothing written;
  - identical outputs are reused;
  - the source ledger and raw files are unchanged by every render;
  - repeated rendering is byte-identical.
- **Negative controls:**
  - the report omits unresolved membership or unknown accounting;
  - numeric text converted through float;
  - duplicate rows dropped;
  - row provenance dropped;
  - a differing artifact replaced;
  - the marker written first;
  - rendering through the durable ledger, which changes the source.

## Limits

These writers render frozen synthetic runs. They are **not** a preregistration, transport or collection. They have not been checked on real response shapes or real issuer data. The output protocol has the same fault-injection limits as the storage component: a process kill on one local filesystem, not power-loss proof.
