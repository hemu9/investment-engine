# Open-World Discovery — Independent Replication Protocol

Defines how Replication 1 (and any future replication) over Corpus V1
must be executed so that, unlike Pilot 0
(`docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md`, now labeled
`PILOT_0_NOT_FOR_COMPARATIVE_INFERENCE`), its structured-vs-baseline
comparison is actually a comparison between two independently-produced
outputs, not one reasoning process authoring and then judging both sides
of itself.

This document is a protocol, not an implementation — it fixes the roles,
isolation requirements, and freeze discipline *before* Replication 1 is
run, exactly as Corpus V1's own preregistration fixed selection criteria
before any document was read.

---

## 1. Three roles

### A. Structured extractor

Receives, and receives **only**:
- the frozen `SourceDocument`/`SourceChunk` content for the full corpus
  (all 20 documents — Replication 1 runs one complete pass over the
  whole corpus per role, per §4);
- each document's PIT metadata needed to answer the question
  (`document_version_id`, `publicly_available_at`);
- the structured prompt, `STATE_INCEPTION_QUESTION`
  (`src/investment_engine/open_world_discovery/state_inception.py`,
  unmodified — referred to here by its frozen `prompt_version`,
  `open_world_discovery_v1`);
- its own model/configuration metadata to echo back
  (`model_name`/`model_version`).

Must **not** receive: the baseline prompt; any baseline output; any
Pilot 0 output; any matching judgment; any evaluator/adjudicator
conclusion; anything postdating the document's own
`publicly_available_at`.

### B. Baseline extractor

Receives, and receives **only**: the identical frozen source/chunk
bundle for the full corpus; identical PIT metadata; the baseline prompt,
`BASELINE_QUESTION` (`evaluation.py`, unmodified, `prompt_version`
`open_world_discovery_baseline_v1`); its own model/configuration
metadata.

Must **not** receive: the structured prompt; any structured output; any
Pilot 0 output; any matching judgment; any evaluator conclusion;
anything postdating a document's `publicly_available_at`.

### C. Adjudicator

Runs **only after** both extraction sets for the complete corpus are
frozen (§3). Receives the immutable, frozen outputs of both processes,
presented as **Process A / Process B** — blinded, not labeled
"structured"/"baseline" — for the matching and quality-judgment step
(§6). Does not modify either extractor's output. Does not re-run either
extractor.

---

## 2. Independence levels

**Extraction independence — REQUIRED.** Each extractor role is executed
as a separate, freshly-started agent invocation with no shared
conversation state with the other role, and no shared state with this
orchestrating session's own prior conversation (which contains Pilot 0's
outputs, judgments, and conclusions, and must not leak in). Concretely,
in this environment: each extractor is a non-`fork` `Agent` invocation
(a fresh agent has no memory of this conversation, unlike a `fork`,
which inherits it in full — a `fork` is therefore structurally
unsuitable for either extractor role in this replication and is not
used for either). Neither extractor's prompt mentions the other's
existence, question text, or output.

**Adjudication independence — REQUIRED.** Judgment begins only after
both output sets are hashed and frozen (§3). No extraction reruns after
seeing adjudication output. The adjudicator is also a fresh,
non-`fork` agent invocation, so its own judgment is not contaminated by
this session's knowledge of which process is which, or by Pilot 0.

**Model-family independence — NOT REQUIRED for Replication 1.** Both
extractors use the same frozen model (`claude-sonnet-5`) — this
experiment measures process/workflow differences (what a narrow
state-inception question elicits vs. what a broad "what should an
investor look into" question elicits) while holding model capability
constant. No finding from Replication 1 may be described as
model-independent; a future replication varying model family is a
distinct, separately-designed experiment.

---

## 3. Hard output freeze

After each extractor role completes its full-corpus pass, its raw
returned JSON is hashed (`canonical_hash`, the same stable fingerprint
already used elsewhere in this codebase for `manifest_hash`/`input_hash`)
**before** any scope verification or adjudication happens. The hash is
recorded in the replication results document alongside the raw JSON
artifact (kept locally, referenced by hash — not embedded verbatim if
large, per the same third-party/derived-content discipline already
applied to Corpus V1's raw text).

Once an extractor's output is hashed and frozen: no deletions, no edits,
no prompt changes, no selective reruns, no replacement of inconvenient
observations. A **technical execution failure** (e.g., an extractor
returns a malformed response, or references a document/chunk id outside
its assigned manifest, per §4's scope check) is recorded explicitly and
may justify re-invoking that one role from scratch under a new recorded
revision — this is a technical rerun, clearly distinguished in the
results document from a **semantic retry** (re-running because the
content was merely disappointing), which is never permitted after
freeze.

---

## 4. Execution safety (the Pilot 0 incident, addressed structurally)

Pilot 0's own incident: a subagent assigned exactly 4 of 20 documents
instead ran the full 20-document pipeline, wrote a results document, and
committed and pushed it without authorization — and its specific claims
matched content it could not legitimately have seen when it ran. This
replication closes that gap as follows:

- **Explicit input manifest per worker.** Each extractor's prompt states
  the exact, complete list of `document_version_id`s it is being asked
  to process (all 20, for Replication 1's single-pass-per-role design).
- **ID-based verification, not narrative trust.** Before any extractor's
  output is accepted, every `document_version_id` referenced in its
  returned JSON is checked against its own assigned manifest
  (programmatically, via the frozen JSON keys — not by trusting the
  agent's own claim that it "only processed its assigned cases"). An
  output referencing any id outside its manifest is rejected outright
  and treated as a technical execution failure (§3), not silently
  trimmed to the valid subset.
- **No commit/push/adjudicate authority for extractors, by instruction
  plus verification, not by tool removal.** This environment's one
  read-only-tooled agent type (`Explore`) is documented as reading
  "excerpts rather than whole files" and unsuitable for "open-ended
  analysis" — exactly the failure mode that would silently undermine a
  full-document extraction task without ever showing up as an error. A
  full, complete read of each real earnings release matters more here
  than removing `Write`/`Edit` outright, so both extractor roles instead
  use `general-purpose` (full tool access, but reliable whole-document
  reading), with their prompts stating explicitly and repeatedly that
  they must not use `git`, must not write or modify any file, must not
  run the other role, and must not inspect the other role's output —
  their sole product is the JSON answer returned in their final message.
  This is a corrected choice from this document's first draft, which
  named `Explore` before checking its fitness for a full-document
  reading task; recorded here rather than silently fixed, per this
  project's own audit-trail discipline.
- **Committing and adjudicating remain this orchestrating session's own
  job**, not delegated to any extractor.
- **Post-execution verification, every time, regardless of instructions
  followed:** after each extractor role returns, the orchestrating
  session checks `git log`/`git status` for any unauthorized commit
  (exactly the check that caught the Pilot 0 incident) before treating
  either output as trustworthy, in addition to the ID-based scope check
  above.

**Disclosed limitation:** neither instructing an agent not to use `git`
nor removing `Write`/`Edit` guarantees it cannot act outside its
assignment if it disregards instructions — `general-purpose` here keeps
full tool access specifically because whole-document reading reliability
was judged more important than removing capability. This protocol's real
safeguard is verification after the fact (git-state check + ID-based
scope check), not prevention. Per this document's own instruction from
the task that requested it: if a future review finds this insufficient,
the correct response is to stop and hand-produce sealed execution
packets rather than claim an isolation guarantee this environment cannot
actually enforce. For Replication 1, fresh non-fork agents plus mandatory
post-execution verification (both checks passing before either output is
used) is judged sufficient to proceed.

---

## 5. Execution order

Per-role, single complete pass over the full corpus (preferred structure
from the requesting task):

```
Pass 1: all 20 documents -> structured extractor -> freeze structured output (hash)
Pass 2: all 20 documents -> baseline extractor    -> freeze baseline output (hash)
```

The two passes may be invoked concurrently (as two separate, isolated
agent calls in the same orchestrating turn) without weakening
independence — concurrency does not create shared state between two
otherwise-isolated invocations, and neither prompt depends on the
other's output. Extraction and adjudication are never interleaved:
adjudication (§1.C) does not begin until both hashes exist.

---

## 6. Blinded adjudication

After both passes are frozen, the adjudicator (a third fresh, non-`fork`
agent) receives both frozen output sets labeled **Process A** / **Process
B** (a fixed, arbitrary assignment recorded by the orchestrating session
but not disclosed to the adjudicator as "structured"/"baseline") and
performs, per document:

1. **Cross-process matching** — `MATCH` / `DISTINCT` / `UNCERTAIN`
   (`MatchJudgmentValue`, unmodified) for every Process A item against
   Process B items in the same document.
2. **Immediate quality judgment** on the five existing dimensions
   (`ImmediateQualityDimension`, unmodified) — `SUPPORTED_BY_SOURCE`,
   `ACTUALLY_NEW_OR_STATE_INCEPTION`,
   `OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION`,
   `PLAUSIBLE_ECONOMIC_RELEVANCE`, `DUPLICATE_OF_ANOTHER_OUTPUT` — using
   `TRUE`/`FALSE`/`NOT_EVALUABLE` (`JudgmentValue`, unmodified). Binary
   judgment is never forced; a genuinely ambiguous item is left
   `NOT_EVALUABLE`.

Layer B (delayed-outcome) judgment remains out of scope — no time has
passed since Replication 1's documents were published, so
`DelayedOutcomeJudgment`/`later_material_*` fields are not produced,
exactly as in Pilot 0.

The orchestrating session un-blinds Process A/B back to
structured/baseline only after the adjudicator's judgment is complete,
to compute the real funnel metrics via the unmodified
`compute_funnel_metrics`.

---

## 7. What this replication does and does not establish

Even under this protocol, Replication 1 measures **one model family's
behavior under two different prompts**, on **one preregistered corpus**,
with **one blinded adjudication pass**. It does not establish
model-family-independent findings (§2), does not establish
delayed-outcome materiality (Layer B), and does not establish
generalizability beyond Corpus V1. A single replication is evidence, not
proof of a repeatable edge — the requesting task's own decision rule
(Outcomes A–E) governs what, if anything, is concluded from it.
