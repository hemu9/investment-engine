# Corpus V2 Preregistration -004

**Id:** `CORPUS-V2-PREREGISTRATION-004` · **Supersedes:** `CORPUS-V2-PREREGISTRATION-003` · **Draw:** `CORPUS-V2-DRAW-004` · **Methodology:** `methodology_v2.4`

**Status:** prepared, **not frozen**. `T₄` (`preregistered_at` = `reporting_window_start`) is not yet declared. Until it is:

- `content_hash_004()` and `binding_for()` refuse;
- no study can run under -004;
- -003 issues no primary binding either.

No Corpus V2 target-period document, price or outcome has been collected.

The machine-checkable record is `src/investment_engine/evaluation/corpus_v2/preregistration_004.py`. If this text and the code disagree, the code at the freeze commit `S` is what is frozen; report the disagreement.

## 1. Why -004 exists

An independent code review found trust-boundary gaps in -003's *implementation*. Fixing them changes primary processing after -003's freeze, so -003 is superseded. Its record, content hash `09064d44…a1d565` and ledger entries are preserved unchanged.

**Unchanged from -003:**

- company selection: the universe, the 17 exclusions, `SIMPLE_RANDOM_HASH_V1`, the seed and sizes 10/8 — `CORPUS-V2-DRAW-004` reproduces the same companies, in the same order;
- the raw-change screen;
- the metric scope and canonical forms;
- the prompt and response schema;
- the labels;
- the analysis plan;
- the 270-day window length.

## 2. Owner decisions (2026-10-03, the repository owner hemu9, by explicit answers in session)

| Choice | Frozen value |
|---|---|
| Primary labeller | `hemu9`, under the -003 blinding commitment |
| Extraction model | `claude-opus-5-5` |
| Extraction effort | `high`, with `max_tokens` 16,000 (see below) |
| Durable record destination | a new private GitHub repo `hemu9/investment-engine-corpus-v2-records`, branch `study-records`, created at the freeze |

**Rule corrections approved after the DEVELOPMENT acquisition evidence:**

1. **Bare `EX-99`.** HON furnished 4 of its last 6 earnings releases as a bare `EX-99`. Under the frozen rule they had no permitted copy, so HON lost one of its two DEVELOPMENT targets and two of four baselines. The rule is now: EX-99.1 if present; otherwise the lowest-numbered Exhibit 99, with a bare `EX-99` counting as the lowest.
2. **Eastern-midnight lower bound.** A date-only Item 2.02 date was bounded below at 00:00 UTC+14, which is the previous US trading day, so 20 of 20 DEVELOPMENT outcomes were EVENT_SESSION_AMBIGUOUS. The rule is now: for an issuer whose business address is in one of the 50 states or DC, the lower bound starts at 00:00 America/New_York. That is a valid bound, because every such time zone is at or west of Eastern. Other issuers keep the widest interval. With this rule, 17 of 20 DEVELOPMENT outcomes are measurable; the 3 after-close releases stay genuinely ambiguous.
3. **SEC-only acquisition.** Issuer IR copies are never captured, so the body is always the permitted SEC exhibit read at its EDGAR acceptance.
4. **Effort.** The owner first chose `max`. The live DEVELOPMENT run then showed `max` using 8,465 to over 16,000 output tokens, truncating 2 of 4 responses at the frozen 16,000-token limit. The owner then chose `high` (at most 4,596 tokens over 32 documents).

## 3. The trust-boundary corrections (F1–F7)

| # | Failure path in -003 | Correction in -004 |
|---|---|---|
| F1 | No acquisition implementation existed, so collection code written later would have touched targets | `acquisition/` (below): SEC EDGAR only, immutable raw captures, frozen interpretation, and each slot recorded and published before its body is fetched |
| F2 | `run_corpus_v2_case_engine` accepted caller-built `ValidatedExtraction`s matched only by identity | A case derives each extraction itself from the persisted SUCCEEDED attempt, as detailed below |
| F3 | Two callers could both see no success and both call the provider | A per-identity lease across threads (lock) and processes (`flock`), re-checked after acquisition. Across hosts, the ATTEMPT_STARTED record is pushed to the durable remote before the call; a rejected push stops the run without a call |
| F4 | A document that exhausted its retries could be re-sampled on every later run | At most 3 provider attempts per identity, in total; the first completed run is terminal and later runs replay it with 0 calls. Abandoned attempts count against the budget, and operator errors consume none (see below) |
| F5 | Records lived in a gitignored local directory | Hash-chained, write-once record streams in a clone of the owner-chosen remote. Starts are pushed before calls and outcomes before use; no force-push; primary processing reads only published records |
| F6 | `PriceAcquisitionRecord` was caller metadata, not tied to the prices in the engine | A price bundle derives every observation from a capture retrieved after the label lock and seals the engine's repository, as detailed below |
| F7 | The binding named `S`/`H`, but the runtime could execute changed code | A processing identity (below) is recorded in the freeze ledger at the freeze; `binding_for` verifies it before registering the primary binding |

**F2 in detail.** For each document the case:

1. recomputes the frozen identity from the exact content;
2. reads the identity's terminal record;
3. re-verifies the content hash, prompt hash, schema hash, model, parameters and served model;
4. under a primary binding, requires that the records are published and that the attempt was started by the verified frozen runtime;
5. derives the extraction by running `validate_extraction` on the recorded parsed output.

The case record references the terminal-record hash, the attempt-record hash and the request id. Engine runs cannot be hand-built, and extraction streams can be written only by the extraction module.

**F4 operator errors.** If a request was never sent, or the API key was rejected with HTTP 401/403, the attempt is closed as ATTEMPT_NOT_SENT, no budget is consumed and the run aborts. Backoff between attempts is 30 s, then 120 s, or the provider's retry-after when longer.

**F6 price bundle.** The bundle:

- derives every `PriceObservation` from a raw capture retrieved after the label lock, with `ingested_at` = the retrieval time, using the existing price rule;
- refuses any capture retrieved earlier;
- seals the engine's price repository;
- records the observation ids and hashes.

`measure_outcome` accepts only such a bundle, never an engine.

**F7 processing identity.** It is the manifest hash of every file under `src/investment_engine`, excluding caches, the freeze ledger and the separately identified transport. `binding_for` registers a primary binding only after verifying the running code against this identity, from a clean checkout. Primary artifacts refuse hand-built primary bindings, and run-level artifacts record the verified runtime. `H` does not hash Python code; the processing identity does.

## 4. The acquisition boundary (F1)

**It may fetch only:**

- the issuer's submissions index (and older pages reaching the 400-day lookback);
- the filing index page of each original Item 2.02 8-K;
- that 8-K's own primary document, for the Item 2.02 paragraph;
- after selection, the chosen exhibit bodies.

It never fetches a price, an outcome or an IR page, never selects by body content, and never derives a metric.

**Frozen interpretation:**

- **Candidate filings:** form exactly `8-K`, item `2.02`, and a filing date in [window start − 400 days, window end + 4 days].
- **EDGAR "Accepted" time:** America/New_York, DST-aware; nonexistent or ambiguous local times are refused.
- **Q1:** the issuer's frozen CIK must be among the index page's filers.
- **Readable documents:** official formats only (`.htm`, `.html`, `.txt`); PDF copies are never read.
- **Item 2.02 date:** the first "On/dated <date>" in the Item 2.02 section.
- **Text:** a deterministic HTML-to-text conversion (`CORPUS-V2-HTML-TEXT-1`).

**Ordering:**

- slots are recorded only over announcements settled 2 days before the latest submissions capture, and only once every settled candidate is interpreted;
- baselines are selected by the frozen rule;
- a body is fetched only after its authorizing SLOT or BASELINE_SELECTION record is published;
- every capture records its URL, retrieval time, HTTP status, sha256 and transport manifest hash;
- every announcement re-derives from its own captures.

## 5. DEVELOPMENT acceptance (excluded companies only)

**Acquisition**, live SEC EDGAR, the 10 Corpus V1 companies, window 2026-01-01 to 2026-06-01:

- all 61 Item 2.02 8-Ks were interpreted and re-derive from their captures, and all 61 Item 2.02 dates parsed;
- the 20 slots are exactly the Corpus V1 releases, all with a knowable body and 4 baselines;
- 17 of 20 outcome sessions are measurable.

**Extraction**, the frozen -004 extractor:

- 32 documents, all first-attempt SUCCEEDED (A1);
- 5 of 5 known answers pass (A2);
- the MCD Q1 FY2026 case built from acquisition records gives a COMPARABLE 5.7 → 3.8, HIGH evidence, SCREENED_IN (A3);
- the rerun made 0 provider calls (A4).

The summary is frozen by hash: `development_acceptance_004.json`.

## 6. Freeze procedure (not yet performed)

1. Create the private records repo, and initialize branch `study-records` with `init_records_repository`.
2. Declare `T₄` in `preregistration_004.py`. Freeze commit `S`, push, open the PR, and capture the server-side timestamps (each ≤ `T₄`).
3. Merge to master. On master, verify `H` and the processing identity.
4. In a ledger-only PR, append the -004 FREEZE entry (`S`, `H`, processing identity, timestamps), the GOVERNANCE entry, and the -003 SUPERSEDED entry.
5. Collection runs only from a clean checkout of the frozen commit, after `binding_for()` succeeds.
