# Open-World Discovery — Prospective Evaluation Design (Design + Harness)

**Status:** Design + minimal executable harness. Not promotion methodology — see explicit
non-goals (§17). No production `OpenWorldDiscoveryLead`/`state_inception.py` change (verified:
this task touches neither file).

**Question this answers:** *does the structured Open-World Discovery V1 process (§12,
`docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md`) surface useful unmodeled developments prospectively,
and does it outperform a strong, simple frontier-LLM baseline enough to justify its complexity?*
This document designs how to measure that; it does not answer it — no real evaluation result is
claimed here (§16).

## 0. A foundational fact, verified before designing anything else

**This repository contains zero real, ingested `SourceDocument`s today.** Checked directly, not
assumed: no JSONL/data file anywhere in the repository holds ingested source content
(`point_in_time/storage_jsonl.py` is a storage-interface-swap demonstration only, never
populated); every `SourceDocument`/`SourceChunk` that exists anywhere in this codebase is
constructed by a test fixture, in-memory, for the duration of one test process. This has two
direct consequences for this design:

1. **The harness itself must be fully real and fully executable** — a real, callable function
   over real `SourceDocumentRepository`/`SourceChunkRepository` instances, not a sketch.
2. **Any run of it in this task uses synthetic/test-constructed documents, not a real prospective
   corpus** — and must never be reported as if it were one (§16's own explicit "if not run" branch
   applies). Building the harness and running it once, correctly, over hand-built test documents
   demonstrates the harness works; it demonstrates nothing about whether Open-World Discovery is
   useful in the real world. Those two claims are kept structurally separate throughout.

## 1. Unit of evaluation

```text
one SourceDocument (by document_version_id, its own permanent identity)
+ a fixed, explicit set of offered SourceChunks (by chunk_id)
+ one PIT cutoff (research_as_of) both processes must respect
+ one methodology_version
+ one structured-process model/prompt configuration
+ one baseline-process model/prompt configuration
```

Represented as `EvaluationCase` (§S below). Deliberately references `document_version_id` only
— never a logical `source_id` — for the identical reason Phase 1 already established
(`point_in_time/documents.py`: "a chunk's parent document never changes out from under it, no
matter how many later corrections are filed under the same logical source_id"). Mixing two
versions of the same logical document across the two processes would defeat the entire
comparison; anchoring to `document_version_id` makes that structurally impossible, not merely a
convention to remember.

`publicly_available_at`/`ingested_at`/`recorded_at` are **not duplicated onto the case** — they
already exist, permanently, on the real `SourceDocument`/`SourceChunk` objects
`document_version_id`/`offered_chunk_ids` reference. Storing them a second time would be exactly
the "avoid duplicate evaluation storage if this information can be derived" the task asks for.

## 2. Freezing inputs / reproducibility

Every field the task's own list names is preserved, either directly on `EvaluationCase` or
derivable from it without ambiguity:

```text
source/document identity     -> document_version_id (permanent, immutable)
document version              -> the same field (this repo's "version" IS the document identity)
offered chunk IDs             -> offered_chunk_ids (explicit, frozen tuple)
publicly_available_at/
ingested_at/recorded_at       -> read from the real SourceDocument/SourceChunk objects at
                                  run_comparison_case() time, never copied
methodology_version            -> EvaluationCase.methodology_version
structured prompt_version/
model config                  -> EvaluationCase.structured_model_name/model_version/prompt_version
baseline prompt_version/
model config                  -> EvaluationCase.baseline_model_name/model_version/prompt_version
```

`EvaluationCase` is a frozen dataclass; re-running `run_comparison_case()` with the identical case
and identical (deterministic) semantic functions is required to be reproducible byte-for-byte —
exercised directly by a test.

## 3. No hindsight contamination — enforced structurally, not by convention

`run_comparison_case()` (§H) does not accept a bare `SourceDocument` object from the caller; it
resolves `document_version_id`/`offered_chunk_ids` itself against the supplied repositories and
**rejects the case outright** (raises, eager and loud — mirroring `causal_analyst.py`'s own
"these are explicitly chosen inputs, so a violation is a caller bug" discipline) if
`document.publicly_available_at` or any offered chunk's `publicly_available_at` is after
`case.pit_cutoff`. Both processes are then handed the exact same, already-validated
`SourceDocument`/`SourceChunk` objects — there is structurally no path for one process to see
something the other does not, and no path for either to see anything not yet public as of the
frozen cutoff. Stock price action, earnings outcomes, subsequent press coverage, later adoption
confirmation, analyst commentary, and later disclosures are excluded exactly because none of them
can be represented as a `SourceDocument`/`SourceChunk` whose own `publicly_available_at` precedes
the cutoff unless they genuinely were public by then — the same mechanism Phase 1's whole PIT
architecture already relies on everywhere else, reused unmodified.

A later evaluation phase (Layer B, §7) is temporally and structurally separate: it consumes
`DelayedOutcomeJudgment` records recorded at a genuinely later `evaluated_at`, and nothing in this
harness lets a Layer B judgment feed back into a Layer A one (§7's own "do not let Layer B
rewrite Layer A" — enforced by giving them entirely separate, immutable record types with no
shared mutable state).

## 4. Corpus for this task

**Zero real documents are available (§0).** No fabricated corpus is presented as real. The
harness is built and exercised with hand-constructed, clearly test-labeled documents only
to prove the mechanics work (§H's own tests) — never cited as evidence about discovery quality.
When a real corpus becomes available (real `EARNINGS_RELEASE`/`TRANSCRIPT` documents actually
ingested), the exact same `EvaluationCase`/`run_comparison_case()` machinery applies with zero
changes; only the documents fed in differ. This document does not invent a corpus-selection rule
beyond "already-ingested `EARNINGS_RELEASE`/`TRANSCRIPT` documents only, at least one full case
per document" (matching V1's own scope, `docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md` §12) — a finer
sampling rule is unnecessary methodology to invent against a corpus of size zero.

## 5. Structured output capture

`run_comparison_case()` calls the existing, **unmodified** `extract_state_inception_leads` (no
correctness bug was found in this task, so no change is made) and retains its returned
`OpenWorldDiscoveryLead` tuple directly on `ComparisonRun.structured_leads` (§H). No separate
"structured output" schema is created — `case_id`, `lead_id`
(`open_world_discovery_lead_id`), `claimed_state`, `supporting_evidence`, `input_hash`, and
`model_name`/`model_version`/`prompt_version`/`methodology_version` are all already real fields on
the real, unmodified `OpenWorldDiscoveryLead` object; nothing about them is copied into a second,
parallel representation.

## 6. Baseline output representation

A new, evaluation-only type, `BaselineObservation` (§S) — never `OpenWorldDiscoveryLead`, so a
benchmark artifact can never be mistaken for a production discovery record. Produced by
`extract_baseline_observations`, which mirrors `extract_state_inception_leads`'s own
stage-separation discipline exactly (typed input -> untrusted LLM call -> deterministic
validation -> typed output; same never-trust-an-LLM-supplied-chunk-id rule; same
malformed-item-dropped/malformed-top-level-raises contract) but asks the generic question named
in the task rather than the narrow state-inception one, and every `BaselineObservation` is
required to carry a real, deterministically-harness-constructed `EvidenceReference` — the
baseline is never allowed an "unfairness" advantage of skipping evidence-grounding that the
structured process is required to meet. No baseline field for expected return, portfolio
action, or any recommendation of any kind exists.

## 7. Judgment rubric — human evaluation is not truth, and is never faked

Two genuinely separate record types (§S), never one:

**Layer A — immediate quality**, evaluable at source time, per `(process, observation_id)`:

```text
SUPPORTED_BY_SOURCE                            covers "obvious hallucination?" (its inverse)
ACTUALLY_NEW_OR_STATE_INCEPTION                covers "trivial/known metric movement?" (its inverse)
OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION
PLAUSIBLE_ECONOMIC_RELEVANCE
DUPLICATE_OF_ANOTHER_OUTPUT                    covers "redundant within same output set?"
```

Each takes `TRUE`/`FALSE`/`NOT_EVALUABLE` (§S's `JudgmentValue`) — never collapsed into one score,
and `NOT_EVALUABLE` is a genuine, preserved outcome (mirroring §3.3's own "UNKNOWN is legitimate
output" principle), not silently coerced to `FALSE`.

**Layer B — delayed outcome**, evaluable only after real, later time has passed:

```text
LATER_PROVED_MATERIAL
```

Also `TRUE`/`FALSE`/`NOT_EVALUABLE` — `NOT_EVALUABLE` is the correct value whenever insufficient
time has passed to know, and is expected to be the common case for a genuinely prospective run
evaluated soon after it happens.

**Why no universal score:** collapsing five-plus independent, methodologically distinct
questions into one number would (a) hide exactly the funnel-stage information §9/§11 need to
answer "where do we fail," (b) violate `docs/ENGINE_SPEC.md` §82.6's anti-Goodhart extension
(a discovery/attention-adjacent process "must never become... an edge metric"), and (c) implicitly
assert a weighting between dimensions (how much does economic relevance matter versus novelty?)
that is exactly the kind of uncontrolled methodology decision this project's own governance
process — not an evaluation harness — is supposed to make explicitly, later, with real data in
hand.

## 8. Two evaluation layers, kept from contaminating each other

Enforced structurally, not just by instruction: `ImmediateQualityJudgment` and
`DelayedOutcomeJudgment` are two separate, immutable record types with no field of one ever
written from the other, and `compute_funnel_metrics` (§S) accepts them as two separate,
optional-in-time argument sequences — a caller computing Layer A funnel metrics the day of a run
literally cannot pass Layer B data that does not exist yet, and a later Layer B pass never
requires or permits re-touching an already-recorded Layer A judgment (append-only, matching this
codebase's universal convention). "A bad process can get lucky. A good lead can fail to
monetize" is exactly what keeping these separate preserves the ability to see.

## 9. Funnel reporting, not one score

`FunnelMetrics` (§S) reports named counts with explicit, documented denominators — never a single
"edge score":

```text
documents_processed                    denominator: count of distinct document_version_ids
                                        across the given cases
raw_observations_surfaced              denominator: all observations from the given process,
                                        including ones with no judgment recorded yet
evidence_supported_observations        numerator: SUPPORTED_BY_SOURCE = TRUE;
                                        denominator: raw_observations_surfaced (NOT only judged
                                        ones -- an un-judged observation still counts in the
                                        denominator, just not the numerator)
state_inception_valid_observations     numerator: ACTUALLY_NEW_OR_STATE_INCEPTION = TRUE
unmodeled_observations                 numerator: OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION = TRUE
duplicate_burden                       numerator: DUPLICATE_OF_ANOTHER_OUTPUT = TRUE
unsupported_burden                     numerator: SUPPORTED_BY_SOURCE = FALSE
unresolved_judgment_count              numerator: NOT_EVALUABLE, PER DIMENSION -- reported
                                        separately per dimension, never merged into one number.
                                        Explicitly retained in raw_observations_surfaced's own
                                        denominator ("unresolved cases remain in denominators
                                        where methodology requires").
later_material_observations            numerator: LATER_PROVED_MATERIAL = TRUE (Layer B only,
                                        omitted entirely -- not zero -- when no Layer B data was
                                        supplied, so "no data yet" is never confused with "zero")
```

Computed once per `(process, dimension)` pair and reported as a structured breakdown, not folded
together — a reader can always see the exact numerator and the exact denominator for every rate
in the report.

## 10. Matching structured and baseline outputs — evaluation-time only

`CrossProcessMatchJudgment` (§S): `MATCH`/`DISTINCT`/`UNCERTAIN` (§S's `MatchJudgmentValue`),
referencing a structured `lead_id` and/or a baseline `observation_id` (either may be `None`, to
represent "this side has no counterpart"). Whether an LLM assists in proposing a match, that
proposal is itself just another `CrossProcessMatchJudgment` — a JUDGMENT-category evaluation
artifact (`docs/data_model.md` §1), never written back onto `OpenWorldDiscoveryLead` or
`BaselineObservation`, and never treated as production truth. **No semantic-identity field is
added to `OpenWorldDiscoveryLead`** — matching lives entirely in this evaluation-only module.

## 11. Miss attribution — the central question

`MissAttributionRecord` (§S), one per named later-important development, taking exactly the
eight values the task specifies (`SOURCE_NOT_PRESENT`/`SOURCE_PRESENT_NOT_SURFACED`/
`SURFACED_BUT_UNSUPPORTED`/`SURFACED_AND_VALID`/`BASELINE_ONLY`/`STRUCTURED_ONLY`/`BOTH`/
`UNKNOWN`). This is deliberately the record type this whole design most exists to support: the
funnel metrics (§9) answer "how much," miss attribution answers "where did we fail, specifically,
for this one development" — the more important question, per the task's own framing.

## 12. Meta Muse

Not usable in this task (§0 — no real source data of any kind exists locally, Muse-related or
otherwise) and not fetched here (out of scope: "if Muse source data is not present locally, do
not fetch it in this task"). The harness places no Muse-specific logic anywhere — `EvaluationCase`
and every judgment enum are completely generic; a future run over a real Muse-era transcript
bundle uses the identical machinery a run over any other industry's documents would, which is the
actual point of designing it this way (`docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md`'s own
instruction: "successful if it can also handle an entirely different future development").

## 13. Exact replay

Reuses the corrected extraction identity exactly as fixed
(`docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md` §8's Round 3 correction) — `input_hash` over
`document_version_id`/offered chunk ids/model/prompt/methodology config, excluding `run_id`/
`recorded_at`. The baseline extractor computes its own `input_hash` the identical way, over its
own configuration, so replaying an evaluation case is exactly as idempotent for the baseline as
for the structured process, for the identical reason. Evidence identity is never treated as
extraction identity in either process; the same evidence may support multiple observations in
either process; 0/1/N outputs are valid for both.

## 14. No promotion methodology

Nothing in this design or its harness produces, reads, or reasons about `PROMOTED_TO_RESEARCH`/
`REJECTED`/any production validation state — no such state exists on `OpenWorldDiscoveryLead`
today (`docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md` §7), and this evaluation harness does not
reintroduce one, even as an evaluation-only concept. A judgment that a lead "looks promising"
(`PLAUSIBLE_ECONOMIC_RELEVANCE = TRUE`, say) is evaluation data for a future methodology
decision, never itself a production or evaluation-side promotion action.

## S. Schema summary (implemented in `evaluation.py`, §16)

```text
EvaluationProcess           STRUCTURED | BASELINE
JudgmentValue                TRUE | FALSE | NOT_EVALUABLE
MatchJudgmentValue            MATCH | DISTINCT | UNCERTAIN
ImmediateQualityDimension     the five §7 Layer A dimensions
MissAttribution                the eight §11 values

EvaluationCase                 §1/§2 -- the frozen evaluation unit
BaselineObservation             §6 -- evaluation-only, never OpenWorldDiscoveryLead
ComparisonRun                   case + structured_leads + baseline_observations

ImmediateQualityJudgment        §7 Layer A
DelayedOutcomeJudgment           §7 Layer B
CrossProcessMatchJudgment        §10
MissAttributionRecord            §11

FunnelMetrics                    §9
```

## 15. Implementation

`src/investment_engine/open_world_discovery/evaluation.py` (one module, per the task's own
suggested location) — `run_comparison_case`, `extract_baseline_observations`, and
`compute_funnel_metrics` as the three real functions; every other name above is a small, frozen
dataclass or enum. No repository/persistence class is added for judgments — they are plain,
caller-held, immutable records (a durable store, if ever wanted, is a future addition when a real
caller needs one, matching this codebase's own repeated "no infrastructure before a real need"
discipline); no generic experimentation framework, no benchmark registry, no scheduling.

## 16. First real run

**Not performed — no real corpus exists (§0).** The harness itself is executed, repeatedly, by
its own focused tests (`tests/open_world_discovery/test_evaluation.py`) using hand-built,
explicitly-synthetic `SourceDocument`/`SourceChunk` fixtures. Those test runs prove the harness's
mechanics (PIT enforcement, replay determinism, funnel-metric correctness, judgment-layer
separation) and are reported as exactly that in this task's final report — never as findings
about Open-World Discovery's real-world usefulness.

## 17. Explicit non-goals

`PROMOTED_TO_RESEARCH`/`REJECTED`/any promotion or validation methodology; Attention routing;
causal-propagation infrastructure; production cross-source semantic deduplication; any new field
on `OpenWorldDiscoveryLead`; a universal edge/novelty/quality score; a general experimentation
framework; a benchmark registry; portfolio logic of any kind; fabricated or synthetic-as-real
evaluation results.

## 18. Unresolved questions (not decided here)

1. What counts as "sufficient later time" for a Layer B judgment to stop being `NOT_EVALUABLE` —
   deliberately left as a human call per judgment, not a fixed window.
2. Whether `CrossProcessMatchJudgment` should eventually be assisted by a real LLM call (versus
   purely manual, as this task's own tests exercise) — either is representable by the existing
   schema; which is used in practice is an operational decision, not a design one.
3. Whether a durable store for judgment records is ever needed — deferred until a real caller
   needs to persist and re-query them across process runs.
