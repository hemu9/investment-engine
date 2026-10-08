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

The price boundary (P1–P5) follows in section 4, the canonical record store in section 5, and the persisted canonical records (A1–A6) in section 6.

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

`run_primary_case` takes no processing time: it uses the actual time of its first execution, recorded before the case runs (section 6). `record_case_run` refuses a primary binding: a primary case exists only as its canonical CASE_RUN record.

**F10 durable price captures.** A primary price capture uses the frozen transport and is recorded into `prices/<preregistration id>/<first 32 hex digits of the label-lock hash>`. A primary bundle requires, for every capture:

- a durable store;
- a published capture record;
- a published blob;
- the frozen transport identity.

These checks are in addition to the existing post-lock and sealed-repository checks. A capture made after the lock but held only in a local store is refused. The price boundary below then removes every remaining caller choice.

**F11 transport identity.** It is the manifest hash of `acquisition/transport.py`. The FREEZE and GOVERNANCE ledger entries record it beside the processing identity. `binding_for` verifies the running transport against it, and the binding carries it. Under a primary binding, `capture` accepts no transport. It uses the frozen `HttpTransport` for the capture kind itself, with the frozen user agent, rate limit and clock. A caller-built instance is refused even if it is of the frozen class, for example one with another clock that would forge `retrieved_at`. Every primary capture records the frozen transport identity. A changed transport can still produce non-primary captures, but never a primary one.

## 4. The price boundary (P1–P5, owner-approved 2026-10-05)

The F10 review left the caller in control of several primary price inputs:

- which securities to capture;
- each security's ticker;
- the request window (`period1`, `period2`);
- which capture represents which security;
- the split-history status;
- how many times a security is captured.

For primary -004 results, none of them is a caller choice any more.

| # | Failure path | Correction |
|---|---|---|
| P1 | Caller-chosen securities and tickers | The securities are exactly the 10 frozen VALIDATION companies (`company_id == security_id`), in sorted order, then `SPY`. Each is captured under its frozen ticker, from the explicit mapping `PRICE_TICKERS`, in which every ticker equals its security id. `capture_price_series` takes no ticker for primary use. |
| P2 | A security could be captured repeatedly, with one capture chosen afterwards | Each security has exactly one PRICE_SERIES attempt, then exactly one SPLIT_HISTORY attempt, per label lock. Each attempt is recorded and published before its request. A second attempt is refused. A failed or interrupted attempt is kept as that security's explicit failure, never re-sampled. The label lock is the one canonical LABEL_LOCK of the label stream (section 6), never a caller's object, so a second lock cannot open a second price stream. |
| P3 | Caller-chosen (security, capture) pairs | `primary_price_bundle` takes no captures. It derives every capture from the binding's published price stream and re-verifies each record against the frozen plan: security, purpose, URL, order, publication and transport. Any record outside the plan, a second attempt, a missing member or an open attempt refuses the whole bundle. Every member's status, failures included, is recorded in the bundle. `bundle_from_captures` serves non-primary work only. |
| P4 | Caller-supplied `period1` and `period2` | One window for every security, derived from the frozen reporting window and the frozen NYSE calendar. It covers the session immediately preceding the earliest possible event session through S+5 after the latest possible one. The derivation and the resulting values are part of `H`. |
| P5 | Caller-supplied split-history status | Derived from the provider's own split events, captured after the label lock, as below. If that cannot be established, the security fails closed: its bars are available only from their ingestion. |

**P4 derivation.** An eligible announcement's envelope lies wholly in `[reporting_window_start, reporting_window_end)`. Its event session S is the first session closing at or after its `latest`, so S lies between:

- the first session closing at or after `reporting_window_start`;
- the first session closing at or after `reporting_window_end`.

An outcome reads the session before S through S+5. So:

- the window's **first session** is the session before the earliest possible S;
- its **last session** is S+5 after the latest possible S;
- `period1` is 00:00 America/New_York on the first session;
- `period2` is 00:00 America/New_York on the day after the last session.

For example, with T₄ = 2026-10-10 12:00Z the window would run from 2026-10-09 to 2027-07-14. The actual values follow from the declared T₄.

**P5 split history.** `price_observations_from_historical_bars` may backdate a bar to its session close only if the security had zero stock splits from before its earliest bar through `ingested_at`, the price capture's retrieval. Each security's SPLIT_HISTORY capture is the provider's `events=split` chart for its frozen ticker, requested from `period1` to an open end, so it covers through the provider's latest session. The status is True only if all of these hold:

- the evidence was retrieved at or after the price capture;
- it is one well-formed result for the same ticker;
- its bars start no later than the price series' first bar;
- its bars reach the last session closed before the price capture;
- it lists no split.

Anything else is False, with its reason recorded:

- an HTTP failure;
- a transport failure;
- malformed bytes;
- another symbol;
- stale or late-starting bars;
- a listed split;
- a capture beyond the frozen calendar.

The provider lists every split in a requested range under `events.splits` and omits the key otherwise. This was checked on 2026-10-05 on WMT, an excluded DEVELOPMENT company: its 3:1 split of 2024-02-26 is reported, and a range without a split has none. No price of any eligible company or of SPY was requested, and the exposure attestation records this check.

**Calendar and methodology.** A primary bundle uses the frozen NYSE calendar and `methodology_v2.4`. A primary outcome uses the bundle's own calendar and refuses any other.

**Validation.** Disabling any one of these guards makes its adversarial test fail. Twelve mutations were run, and each was caught:

- once per security;
- no caller ticker or window;
- one label lock;
- completeness;
- frozen URL;
- no second attempt;
- listed split;
- evidence coverage;
- evidence symbol;
- publication;
- frozen calendar;
- frozen transport.

## 5. One canonical record store (owner-approved 2026-10-05)

The study has one durable record history: the frozen owner choice, `https://github.com/hemu9/investment-engine-corpus-v2-records.git` on branch `study-records`.

Before this change, "durable" only meant "has some git publisher". Every per-study rule could therefore restart in another remote or branch, including copies of the real records:

- each extraction's attempt budget (F4);
- one acquisition history (F9);
- one label lock, and one capture per security (P2).

Now `records.require_primary_record_destination`, called through `binding.require_primary_store`, refuses a store unless all of these hold:

- **the frozen code:** the store is exactly the frozen `RecordStore` class, and its publisher exactly the frozen `GitPublisher` class, so the destination is read from Git by frozen code and never reported by a caller's object;
- **one clone:** the store and its publisher work on the same clone, so every record written is the one published;
- **fetch:** every effective fetch URL of its publisher's remote is the frozen repository;
- **push:** every effective push URL is the frozen repository. Git itself expands `insteadOf`, `pushInsteadOf` and `pushurl`, so a rewritten or redirected destination is seen as it really is;
- **refspec:** its remote-tracking refspec is Git's default, so the "published" view is the remote's own branch;
- **branch:** its publisher branch is `study-records`.

Credentials are stripped before comparison and never shown in a refusal. For a network URL, a trailing `/` and one trailing `.git` are ignored. Scheme, host, port, owner and repository name must match exactly. An SSH remote is therefore refused, because an SSH host alias can point anywhere: use HTTPS with a credential helper.

A merely local store, or a publisher whose destination cannot be established, is refused (fail closed).

**Where it is enforced.** Every primary entry point checks it before any read or write:

- every acquisition step, and the primary `capture` itself;
- `acquired_case_documents` and `canonical_study`;
- `primary_extract_document`, `derive_validated_extraction`, `read_terminal_extraction` and `declare_attempt_abandoned`;
- `run_primary_case` and `read_primary_case_run`, and the primary case engine for its extraction store;
- `register_second_labeller`, `record_primary_label`, `lock_primary_labels` and `canonical_labels`;
- every price capture, `acquire_primary_prices`, `declare_price_attempt_interrupted` and `primary_price_bundle`;
- `measure_primary_outcomes` and `read_primary_outcomes`;
- `compute_primary_results`.

Any number of clones and hosts of the one repository work normally and coordinate through it.

**Validation.** `test_primary_destination.py` runs against the real frozen destination (configuration only) and against a local stand-in for it. It shows:

- the frozen repository and branch are accepted, with or without `.git`, a trailing slash, or credentials;
- a second clone works and sees the first clone's records;
- another repository, owner, host or scheme is refused, as are SSH, another port, another branch, another push URL, `insteadOf`/`pushInsteadOf` rewriting, a second fetch or push URL, and a remapped refspec;
- a stand-in publisher or store that only claims the frozen destination is refused, and so is a store paired with another clone's publisher; neither can take a provider call;
- copied identical records in another remote are refused;
- extraction cannot restart its budget elsewhere: 3 attempts are used in the canonical repository, the other remote makes 0 calls, and the canonical repository still replays its terminal;
- price acquisition cannot obtain a second capture through another remote, branch or push URL, and nothing is ever pushed to the other remote;
- acquisition and case processing cannot mix in records from another remote.

Disabling any one part of the guard makes its test fail; all 16 mutations were caught.

## 6. Persisted canonical records (A1–A6, owner-approved 2026-10-05)

The frozen records repository is the study's single source of truth. Every primary step reads its inputs from it and appends its result to it:

`canonical acquisition → canonical extraction → CASE_RUN → labels and LABEL_LOCK → canonical prices → OUTCOME → deterministic analysis → PRIMARY_RESULTS`

No primary step takes a case, label, lock, outcome, company list, window, calendar, time or runtime from its caller. Each namespace is written only by its owning module, through the record store's capability check. The non-primary APIs keep their caller-held objects, and every one of those refuses a primary binding.

| | Namespace and records | Rule |
|---|---|---|
| A1 | `cases/<id>/<company>/slot-<n>`: CASE_STARTED, then one CASE_RUN | `run_primary_case(binding, store, company, slot)` reads the slot's issued acquisition chain. It publishes CASE_STARTED with the frozen processing time before executing, and a rerun after an interruption reuses that time. The CASE_RUN records what the case was built from and produced (listed below). Once it exists, every call replays it, so there is no alternative case for a slot. A slot recorded UNAVAILABLE is refused a case. |
| A2 | `labels/<id>`: an optional SECOND_LABELLER, then the label records, then one LABEL_LOCK | `record_primary_label` stamps each label when it is recorded. It checks the label against the ledger rebuilt from the stream, and requires the canonical case and candidate it names. `lock_primary_labels` records the one lock, only after the study close and once every evaluable slot has its CASE_RUN. The lock commits to the persisted label-set hash and count, and nothing follows it. `canonical_labels` rebuilds the ledger and lock from the stream; prices take their lock only from it. |
| A3 | `outcomes/<id>/<company>/slot-<n>`: one OUTCOME per SCREENED_IN candidate | `measure_primary_outcomes(binding, store, company, slot)` builds each outcome from the canonical records alone (listed below). Each candidate has one outcome history. |
| A4–A5 | — | `compute_primary_results(binding, store)` derives every input and proves the history complete (listed below), refusing rather than analysing a subset. |
| A6 | `results/<id>`: one PRIMARY_RESULTS | Records the inputs' record hashes and every frozen metric (listed below). Any later computation, on any clone, must reproduce it exactly, or it is refused. |

**What a CASE_RUN holds:**

- the SLOT and BASELINE_SELECTION hashes;
- every document's capture hashes;
- the extraction terminal and attempt provenance;
- candidate summaries, with each full candidate's hash;
- the screenings and Benchmark A;
- the verified runtime.

**What an OUTCOME is built from:**

- the CASE_RUN;
- its exact SLOT record, re-derived from the acquisition stream;
- the candidate and screening from the CASE_RUN;
- the canonical LABEL_LOCK;
- the canonical price bundle.

**What the analysis derives, and from where:**

- companies, from the frozen draw;
- the window, from the frozen record;
- the calendar, the frozen NYSE one;
- slots and unavailabilities, from the acquisition streams, with each company's slot state re-derived at its final submissions view;
- cases, labels, the lock and outcomes, from their records;
- the runtime, the one verified now;
- the time, now.

**What the analysis proves before computing:**

- exactly the frozen companies;
- one CASE_RUN per evaluable slot, and none for any other;
- each case's announcement, cutoff, target, documents and extractions re-derived from the canonical records;
- every label naming a canonical case and candidate;
- exactly one lock, at or after the study close;
- one OUTCOME per SCREENED_IN candidate, each recomputed and matching.

**What PRIMARY_RESULTS records:**

- the label-set hash and completeness;
- every frozen headline metric: overall, per company, and for COMPLETE companies only;
- Benchmark B;
- the exposed-label count;
- second-labeller agreement, when a second labeller is registered;
- the runtime and the computation time.

**Integrity on read.** Every CASE_RUN read re-derives each persisted screening from its candidate summary by the frozen screen, and the Benchmark A sets from those screenings. Every OUTCOME read checks its case, slot and candidate links. The analysis then recomputes every OUTCOME. The engine itself is not re-run at analysis time (the owner's choice); a CASE_RUN is trusted as written through its owning module, by the verified frozen runtime, to the canonical repository.

**Final slot state.** A company's slots count only once its latest submissions view is settled past the window end. The frozen slot rule, re-applied at that view, must give exactly the recorded slots. A slot that was never recorded can therefore never pass as a PARTIAL company.

**Validation.** `test_primary_study.py` runs one invented study through the whole chain once, snapshots each stage, and forks it for each attack. It shows:

- the study reaches its one result;
- a fresh second clone reconstructs the same result with no LLM call, no request and no new record;
- every caller-built primary object is refused: a CASE_RUN, an outcome, results, canonical labels, and the legacy case run, outcome and results;
- an omitted, extra or duplicate case is refused, and so is a CASE_RUN naming another slot's announcement or cutoff;
- a fabricated or modified screening, and a fabricated Benchmark A, are refused;
- a caller-built label ledger or lock, a post-lock label, a label for a non-canonical case or candidate, and a lock that does not commit to the label set are refused;
- a fabricated, omitted or duplicate outcome is refused;
- an outcome with another slot's timing, SLOT or CASE_RUN, or another case's candidate, is refused;
- a caller-selected company subset, window or calendar is impossible, and a frozen company without records is never silently left out;
- copied canonical-looking records in another remote are refused by every A1–A6 entry point, with no request, no LLM call and no record written;
- a divergent second PRIMARY_RESULTS is refused.

## 7. The acquisition boundary (F1)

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

## 8. DEVELOPMENT acceptance (excluded companies only)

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

## 9. Freeze procedure (not yet performed)

1. Create the private records repo, and initialize branch `study-records` with `init_records_repository`, using exactly `https://github.com/hemu9/investment-engine-corpus-v2-records.git`. Use a credential helper for authentication, not SSH. A global Git `insteadOf` rule that rewrites GitHub HTTPS URLs to SSH must not apply to the records clone: Git reports the rewritten URL, which is refused. Every collection clone, on any host, is a clone of that repository and branch.
2. Declare `T₄` in `preregistration_004.py`. Freeze commit `S`, push, open the PR, and capture the server-side timestamps (each ≤ `T₄`).
3. Merge to master. On master, verify `H`, the processing identity and the transport identity.
4. In a ledger-only PR, append:
   - the -004 FREEZE entry: `S`, `H`, the processing identity, the transport identity and the timestamps;
   - the GOVERNANCE entry, recording the same `H` and both identities;
   - the -003 SUPERSEDED entry.

   `binding_for` refuses a FREEZE entry missing either identity, and a GOVERNANCE entry that differs from it.
5. The study runs only from a clean checkout of the frozen commit, after `binding_for()` succeeds, on a clone of the frozen records repository. It goes only through the primary entry points, in this order:
   1. `capture_metadata`, `record_slots`, `record_baseline_selection` and `capture_bodies`, with no caller transport. The last metadata capture and slot recording run after the window closes, so that the slot state is final.
   2. `primary_extract_document`, for the text of each document that `acquired_case_documents` issues.
   3. `run_primary_case`, once per evaluable slot. It writes the CASE_RUN and makes no provider call.
   4. `record_primary_label`, for every label, then `lock_primary_labels`, after the study close.
   5. `acquire_primary_prices`.
   6. `measure_primary_outcomes`, for every case.
   7. `compute_primary_results`, which writes PRIMARY_RESULTS.

   Text that is not an acquired document's text can still be extracted in the primary namespace, but no primary case ever reads it.
