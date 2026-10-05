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

## 3. The trust-boundary corrections (F1–F11)

| # | Failure path in -003 | Correction in -004 |
|---|---|---|
| F1 | No acquisition implementation existed, so collection code written later would have touched targets | `acquisition/` (below): SEC EDGAR only, immutable raw captures, frozen interpretation, and each slot recorded and published before its body is fetched |
| F2 | `run_corpus_v2_case_engine` accepted caller-built `ValidatedExtraction`s matched only by identity | A case derives each extraction itself from the persisted SUCCEEDED attempt, as detailed below |
| F3 | Two callers could both see no success and both call the provider | A per-identity lease across threads (lock) and processes (`flock`), re-checked after acquisition. Across hosts, the ATTEMPT_STARTED record is pushed to the durable remote before the call; a rejected push stops the run without a call |
| F4 | A document that exhausted its retries could be re-sampled on every later run | At most 3 provider attempts per identity, in total; the first completed run is terminal and later runs replay it with 0 calls. Abandoned attempts count against the budget, and operator errors consume none (see below) |
| F5 | Records lived in a gitignored local directory | Hash-chained, write-once record streams in a clone of the owner-chosen remote. Starts are pushed before calls and outcomes before use; no force-push; primary processing reads only published records |
| F6 | `PriceAcquisitionRecord` was caller metadata, not tied to the prices in the engine | A price bundle derives every observation from a capture retrieved after the label lock and seals the engine's repository, as detailed below |
| F7 | The binding named `S`/`H`, but the runtime could execute changed code | A processing identity (below) is recorded in the freeze ledger at the freeze; `binding_for` verifies it before registering the primary binding |
| F8 | Any caller-supplied provider object that copied the frozen provider and model strings could start a primary extraction | Only `primary_extract_document` issues a primary attempt. It takes no provider: it builds the frozen `AnthropicMessagesProvider` itself, as detailed below |
| F9 | A primary case accepted caller-built documents, so arbitrary text could enter it | Only `run_primary_case` runs a primary case. It takes no document or text and derives every document from the published acquisition record chain, as detailed below |
| F10 | A primary price bundle accepted captures that existed only in a local store | A primary bundle requires a durable store, a published capture record and a published blob for every capture, as detailed below |
| F11 | The transport was excluded from the processing identity but frozen by nothing, so changed transport code could still make primary captures | A separate transport identity is recorded in the freeze ledger beside the processing identity, as detailed below |

**F2 in detail.** For each document the case:

1. recomputes the frozen identity from the exact content;
2. reads the identity's terminal record;
3. re-verifies the content hash, prompt hash, schema hash, model, parameters and served model;
4. under a primary binding, requires that the records are published and that the attempt was started by the verified frozen runtime;
5. derives the extraction by running `validate_extraction` on the recorded parsed output.

The case record references the terminal-record hash, the attempt-record hash and the request id. Engine runs cannot be hand-built, and extraction streams can be written only by the extraction module.

**F4 operator errors.** If a request was never sent, or the API key was rejected with HTTP 401/403, the attempt is closed as ATTEMPT_NOT_SENT, no budget is consumed and the run aborts. Backoff between attempts is 30 s, then 120 s, or the provider's retry-after when longer.

A request counts as never sent when its cause is a connect failure of the SDK's own HTTP library. The frozen SDK 1.11.0 uses `httpx2`. The detection previously imported only `httpx`, which is not installed, so a refused connection was misclassified as a sent TRANSPORT failure and consumed an attempt. It now recognizes `httpx2` and `httpx` connect errors. A regression drives the real SDK against a closed local port.

**F6 price bundle.** The bundle:

- derives every `PriceObservation` from a raw capture retrieved after the label lock, with `ingested_at` = the retrieval time, using the existing price rule;
- refuses any capture retrieved earlier;
- seals the engine's price repository;
- records the observation ids and hashes.

`measure_outcome` accepts only such a bundle, never an engine.

**F7 processing identity.** It is the manifest hash of every file under `src/investment_engine`, excluding caches, dotfiles, the freeze ledger and the separately identified transport. `binding_for` registers a primary binding only after verifying the running code against this identity, from a clean checkout. Primary artifacts refuse hand-built primary bindings, and run-level artifacts record the verified runtime. `H` does not hash Python code; the processing identity does.

**F8 primary extraction.** `primary_extract_document` requires a verified primary binding and a durable store, and uses the frozen prompt and extractor configuration. It obtains its provider only from the frozen constructor and refuses anything that is not exactly the frozen `AnthropicMessagesProvider` class. It takes no clock or sleep: it uses the real UTC clock and the frozen backoff, so a caller can neither re-date an attempt nor skip a backoff. The ATTEMPT_STARTED record carries:

- the verified runtime;
- a primary issuance: the binding, provider class, provider id, prompt id, model id and effort.

Primary records live in `extraction/<preregistration id>/<identity>`. `extract_document` still accepts any provider for DEVELOPMENT work and tests, but writes only `extraction/<identity>`, which a primary case never reads. A primary case accepts an extraction only if:

- the attempt was started in the binding's namespace;
- the start, attempt and terminal records are published;
- the issuance equals the frozen one;
- the runtime was verified against both frozen identities.

A fake provider that copies the provider and model strings therefore cannot produce a primary extraction.

**F9 primary documents.** `run_primary_case` takes a company and slot number, never a document. It obtains an `AcquiredCase` from `acquired_case_documents`, which, for the target and every baseline, requires:

1. a durable store;
2. the published SLOT, or BASELINE_SELECTION, that authorizes the body, each re-derived under the company's frozen acquisition plan;
3. the ANNOUNCEMENT, re-derived from its own captures with the company's frozen issuer CIK, matching company, accession and permitted copy;
4. the published BODY_CAPTURE and raw CAPTURE records, and the published blob;
5. the exact body hash;
6. the frozen transport identity;
7. a capture retrieved after its authorization;
8. text re-derived from the body under the frozen converter.

The slot is re-derived from the submissions view and the announcements recorded before it. The baseline selection is re-run over the announcements recorded before it.

Every primary acquisition step also runs only under the company's frozen plan (`acquisition_plans()`): the frozen issuer CIK, reporting window, lookback, settle delay, slot count and baseline count. A caller's plan that differs in any field is refused before anything is fetched or recorded. Without this, a caller's plan could have recorded primary slots outside the preregistered window, or from another issuer's filings under a frozen company id. The re-derivation was checked on the real DEVELOPMENT records: all 20 slots and all 100 target and baseline announcements re-derive exactly, and shifted windows and wrong CIKs are refused.

The case engine refuses a primary binding unless it is given that issued `AcquiredCase`, with the identical document objects and cutoff. Synthetic text, or a capture hash that matches no published capture, is refused.

`run_primary_case` takes no processing time: it uses the actual time, as the protocol requires. `record_case_run` records a primary run only under its acquired case's slot and announcement.

**F10 durable price captures.** `capture_price_series` under a primary binding uses the frozen transport and records into `prices/<preregistration id>/<first 32 hex digits of the label-lock hash>`. `bundle_from_captures` under a primary binding requires, for every capture:

- a durable store;
- a published capture record;
- a published blob;
- the frozen transport identity.

These checks are in addition to the existing post-lock and sealed-repository checks. A capture made after the lock but held only in a local store is refused.

**F11 transport identity.** It is the manifest hash of `acquisition/transport.py`. The FREEZE and GOVERNANCE ledger entries record it beside the processing identity. `binding_for` verifies the running transport against it, and the binding carries it. Under a primary binding, `capture` accepts no transport. It uses the frozen `HttpTransport` for the capture kind itself, with the frozen user agent, rate limit and clock. A caller-built instance is refused even if it is of the frozen class, for example one with another clock that would forge `retrieved_at`. Every primary capture records the frozen transport identity. A changed transport can still produce non-primary captures, but never a primary one.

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
- every capture records its URL, retrieval time, HTTP status, sha256 and transport manifest hash; a primary capture must be made by the frozen `HttpTransport`, with the frozen transport identity (F11);
- every announcement re-derives from its own captures;
- every acquisition record lives in its binding's namespace, `acquisition/<preregistration id>/<company>`, and records that binding.

## 5. DEVELOPMENT acceptance (excluded companies only)

**Acquisition**, live SEC EDGAR, the 10 Corpus V1 companies, window 2026-01-01 to 2026-06-01:

- all 61 Item 2.02 8-Ks were interpreted and re-derive from their captures, and all 61 Item 2.02 dates parsed;
- the 20 slots are exactly the Corpus V1 releases, all with a knowable body and 4 baselines;
- 17 of 20 outcome sessions are measurable.

**Extraction**, the frozen -004 extractor:

- 32 documents, all first-attempt SUCCEEDED (A1): 32 recorded attempts, an estimated $3.05, at most 4,596 output tokens;
- 5 of 5 known answers pass (A2);
- the MCD Q1 FY2026 case built from acquisition records gives a COMPARABLE 5.7 → 3.8, HIGH evidence, SCREENED_IN (A3);
- the rerun made 0 provider calls (A4).

**Re-run after F8–F11** (2026-10-05):

- **Acquisition:** repeated live into a fresh store, through the binding-scoped records. The summary is identical to the first run: 61 of 61 re-derived, 20 of 20 slots, the same 3 ambiguous sessions.
- **Extraction:** a replay from the recorded terminals. It made 0 provider calls, and A1–A4 still hold.

The summary reports each identity's whole recorded attempt history, not only the current run's.

The summary is frozen by hash: `development_acceptance_004.json`.

## 6. Freeze procedure (not yet performed)

1. Create the private records repo, and initialize branch `study-records` with `init_records_repository`.
2. Declare `T₄` in `preregistration_004.py`. Freeze commit `S`, push, open the PR, and capture the server-side timestamps (each ≤ `T₄`).
3. Merge to master. On master, verify `H`, the processing identity and the transport identity.
4. In a ledger-only PR, append:
   - the -004 FREEZE entry: `S`, `H`, the processing identity, the transport identity and the timestamps;
   - the GOVERNANCE entry, recording the same `H` and both identities;
   - the -003 SUPERSEDED entry.

   `binding_for` refuses a FREEZE entry missing either identity, and a GOVERNANCE entry that differs from it.
5. Collection runs only from a clean checkout of the frozen commit, after `binding_for()` succeeds. It goes only through the primary entry points:
   - `capture_metadata` and `capture_bodies`, with no caller transport;
   - `primary_extract_document`, for the text of each document that `acquired_case_documents` issues;
   - `run_primary_case`, which derives every extraction from the binding's primary namespace and makes no provider call;
   - `capture_price_series` and `bundle_from_captures`, after the label lock.

   Text that is not an acquired document's text can still be extracted in the primary namespace, but no primary case ever reads it.
