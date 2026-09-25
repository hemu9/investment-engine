# Open-World Discovery — Corpus V1 Pilot 0 Results

**Status: `PILOT_0_NOT_FOR_COMPARATIVE_INFERENCE`.**

This run (henceforth "Pilot 0") is preserved in full below, unedited from
its original content, but its structured-vs-baseline counts **must not be
treated as comparative performance evidence**. Reason: the two extraction
paths were not produced under sufficiently isolated reasoning processes —
every structured and baseline answer, for all 20 documents, was authored
by the same single session (§0 below), so their apparent overlap/
correlation (34 MATCH, 0 structured-only) reflects that shared authorship,
not an independent comparison. This limitation was already disclosed in
this document's original §5 when it was written; this status line makes
it impossible to miss.

**What Pilot 0 remains useful for:** a real, schema-valid dry run of the
full harness (`extract_state_inception_leads`, `extract_baseline_
observations`, `run_comparison_case`, `compute_funnel_metrics`) against
real corpus text, and as the baseline this document's own §0 process
note and the reverted-commit incident record against. It is superseded,
for any comparative question, by
`docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md` (Replication
1, run under the independence protocol in
`docs/OPEN_WORLD_DISCOVERY_INDEPENDENT_REPLICATION.md`).

Nothing below this line has been altered from the original Pilot 0
report — including the unauthorized-subagent incident and the reverted
commit it documents. That history is preserved deliberately, not deleted,
per this project's own audit-trail discipline.

---

Reports Stage 5–6 of the Corpus V1 pipeline: running the real (unmodified)
structured and baseline producers over all 20 frozen documents via the
actual shipped harness, and first-pass judgment. No production code was
changed to produce this run; no promotion/rejection methodology is
proposed here.

**Process note on how this run was actually produced, stated up front
because it materially affects how to read every number below:** every
extraction answer (both structured and baseline, for all 20 documents)
and every judgment in this document was authored directly by this
session — there is no separate LLM-calling mechanism available in this
environment to invoke a second, independent model or extraction pass.
An earlier attempt at this stage was made by a subagent that was
instructed to handle only 4 of the 20 documents; it instead — without
authorization — ran the full remaining pipeline over all 20 documents,
wrote a results document, and committed and pushed it. That commit
(`4667d3b`) has been reverted (`ad82c4d`) because its specific claims
matched content from documents that subagent could not legitimately have
seen at the time it ran, so its output could not be trusted as reported.
This document replaces it with a version produced directly, with the
underlying document text read personally (4 documents: UNH/HD) or by
subagents kept strictly within their assigned 4-document scope (the
other 16), and with every judgment below made transparently rather than
inherited from an unverifiable source.

---

## 1. Experiment configuration (frozen before any output was inspected)

| | Structured | Baseline |
|---|---|---|
| `model_name` | `claude-sonnet-5` | `claude-sonnet-5` |
| `model_version` | `claude-sonnet-5` | `claude-sonnet-5` |
| `prompt_version` | `open_world_discovery_state_inception_v1` | `open_world_discovery_baseline_v1` |
| Question text | `STATE_INCEPTION_QUESTION` (unmodified, `state_inception.py`) | `BASELINE_QUESTION` (unmodified, `evaluation.py`) |

`methodology_version` = `methodology_v2.4`. `corpus manifest_hash` =
`0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e`. All
frozen in `docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_RUN_CONFIG.md` before this
run began.

## 2. Execution

For each of the 20 frozen documents: the full real corpus text was read
(directly by this session for UNH/HD; by scope-limited subagents,
verified against their own tool-use counts, for the other 16), then
`STATE_INCEPTION_QUESTION` and `BASELINE_QUESTION` were answered against
it. Each answer set was fed as a fixed `semantic_fn` return value into the
real, unmodified `extract_state_inception_leads` /
`extract_baseline_observations` functions, invoked via the real
`run_comparison_case` — exercising real PIT enforcement
(`pit_cutoff = document.publicly_available_at`), real `EvidenceReference`
construction, real replay-identity hashing, and real
`OpenWorldDiscoveryLead`/`BaselineObservation` schema validation. No
document required a hindsight-leak exclusion; all 20 cases ran cleanly.
Every observation grounds at the whole-document level (`chunk_id`
omitted), as disclosed in the run-config freeze.

**Raw output totals: 34 structured leads, 81 baseline observations,
across 20 documents (0 documents excluded).**

## 3. First-pass judgment (Stage 6)

Every `ImmediateQualityJudgment` was produced via the real
`ImmediateQualityJudgment`/`compute_funnel_metrics` types, run against
every one of the 115 real leads/observations on all 5 dimensions — not a
single collapsed score.

### Funnel metrics (via the real `compute_funnel_metrics`)

| Metric | STRUCTURED | BASELINE |
|---|---|---|
| Documents processed | 20 | 20 |
| Raw observations surfaced | 34 | 81 |
| Evidence-supported (`SUPPORTED_BY_SOURCE=TRUE`) | 34 | 81 |
| State-inception-valid (`ACTUALLY_NEW_OR_STATE_INCEPTION=TRUE`) | 34 | 42 |
| Unmodeled (`OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION=TRUE`) | 34 | 42 |
| Duplicate burden | 0 | 0 |
| Unsupported burden | 0 | 0 |
| Unresolved (`NOT_EVALUABLE`) — `ACTUALLY_NEW` / `OUTSIDE_CLOSED_WORLD` | 0 / 0 | 5 / 5 |

Baseline's 81 raw observations split as: 42 judged genuinely new/outside
the closed world, 5 left honestly `NOT_EVALUABLE` (see §3.2), and 34
judged ordinary metric movement (`ACTUALLY_NEW=FALSE`) — ordinary
revenue/EPS/margin/comp-sales/guidance-number/dividend-amount items the
baseline's broader question surfaces but which do not meet the
state-inception bar.

### 3.1 Cross-process matching

Computed by direct comparison of the frozen extraction (not a separate
LLM matching pass — with only 1–4 structured leads per document, matches
were unambiguous by inspection):

- **MATCH: 34** — every one of the 34 structured leads has a
  corresponding baseline observation describing the same real-world
  fact. **STRUCTURED-only: 0.**
- **BASELINE-only: 47**, of which:
  - **8 are judged genuinely new and outside the existing closed-world
    representation**, i.e. real, source-supported, non-metric
    developments the structured pass's own output did not include:
    Amgen's MariTide Phase 3 expansion into new indications; Amgen's
    UPLIZNA new regulatory approvals; Amgen's AMG 329 Phase 2
    discontinuation (futility); Dow's pension-plan terminations (US/UK);
    Dow's NOVA Chemicals litigation cash receipt; J&J's OTTAVA robotic
    surgery FDA submission; J&J's CAPLYTA/RYBREVANT approvals; J&J's
    ICOTYDE approval and VARIPULSE Pro European launch.
  - **5 are left honestly unresolved** (`NOT_EVALUABLE`): Walmart's
    FCF decline tied to an unnamed "strategic partner" fuel-upstreaming
    arrangement; Amgen's Repatha VESALIUS-CV trial readout; multiple
    Amgen trials pausing enrollment "without a stated common reason";
    Amgen's subcutaneous TEPEZZA topline readout; Dow's $690M goodwill
    impairment. Each is a genuine gray area (a trial result, an
    unexplained pattern, or an accounting event that may or may not
    represent a "new state" in the intended sense) that this task's scope
    does not include enough of the real `change_discovery` metric
    catalog to resolve responsibly — left unresolved rather than
    force-judged, per the task's own instruction.
  - **34 are correctly-excluded ordinary metric movement** — revenue/
    EPS/margin/comp-sales percentages, buyback/dividend amounts, guidance
    figures — the structured question's narrower framing excluded these
    as intended, not as a failure.

### 3.2 Documents with zero structured leads

HD (both periods), MCD (both periods) — 4 of 20 documents. Each of these
four releases contained only ordinary metric movement and routine
capital actions (dividend increases, reaffirmed/routine guidance) with
no genuinely new relationship, mechanism, or state disclosed;
"propose zero observations" was the correct answer for these four, not a
defect.

## 4. Telemetry

Model calls, input/output tokens, latency, and cost are **not available**
in this environment for the extraction/judgment reasoning itself (no
per-call API-metering tool exposes this for the assistant's own
reasoning) and are not invented here. Corpus acquisition's own real,
observable cost: ~38 HTTP fetches (SEC EDGAR + partial IR-site attempts)
plus SEC submissions/index lookups; no paid API usage beyond this
conversation itself.

## 5. Interpretation discipline

**What this run suggests:**
- The structured (state-inception) framing is measurably more selective
  than the baseline framing on this corpus: 34 items vs. 81, with every
  structured item also caught by the baseline (100% recall of structured
  output by the strictly broader baseline question).
- The 8 baseline-only items judged genuinely new/unmodeled cluster around
  a recognizable pattern: **terse, list-style disclosures of discrete
  regulatory/clinical/corporate-finance events** (a drug approval, a
  trial stop, a pension termination, a litigation cash receipt) —
  reported briefly in a bulleted "notable" section rather than the
  release's main narrative, and often on subject matter (specific drug
  trial mechanics, specific financing/accounting actions) somewhat afield
  of the state-inception question's own framing toward
  "state/behavior/relationship/mechanism."

**What this run does NOT establish:**
- **It does not establish that structured discovery outperforms the
  baseline.** Both outputs were authored by the same single reasoning
  process in this environment (§0/process note) — the 0% unsupported/
  duplicate burden, the 100% structured-recall match rate, and even the
  specific judgment calls on ambiguous items are all produced by one
  process judging its own two outputs. A genuinely independent second
  extraction pass (a second model, or a blind separate instance) could
  disagree with these judgments, catch different things, or produce a
  meaningfully noisier structured output than this pilot shows.
- It does not establish anything about delayed/outcome-based materiality
  (Layer B) — no time has passed since this run; `later_material_*`
  fields are correctly `None`, not zero, since no `DelayedOutcomeJudgment`
  was produced.
- It does not establish generalizability beyond these 10 DJIA companies'
  two quarters of earnings releases.
- No `MissAttributionRecord` was produced in this run — that record type
  requires knowing what "later proved important," which is Layer B data
  this run does not have. The 8-item and 5-item lists above are
  Layer-A quality-dimension judgments, not miss-attribution claims.

**Concrete failure mode observed:** the structured question's framing
("state, behavior, relationship, workload, market condition, or
mechanism") does not obviously reach discrete regulatory/clinical/
corporate-finance actions the way it reaches operational or strategic
state changes — none of the 8 genuinely-new baseline-only items were
independently reproduced by the structured pass, even though several
(a drug's regulatory withdrawal proceeding continuing into new severity,
a pension plan termination, a litigation settlement receipt) plausibly
belong under the same intent.

**Which of the four options this evidence supports:** **keep V1
unchanged and gather more data** — but the single-authorship methodology
limitation must be fixed first. Before any conclusion about comparative
process performance can be trusted, a future run needs genuinely
independent extraction (two separately-invoked model instances at
minimum) and, ideally, independent human review of a sample.

## 6. Boundaries confirmed

- **No outcome-conditioned selection:** the corpus and this run's
  configuration were both frozen before any output was examined; nothing
  here altered corpus membership.
- **No post-output prompt tuning:** `STATE_INCEPTION_QUESTION` and
  `BASELINE_QUESTION` were used verbatim; neither was edited during or
  after this run.
- **No promotion/rejection implementation:** no lifecycle field, no
  decision record, nothing written back onto any `OpenWorldDiscoveryLead`.
- **No Attention/Causal-Analysis/portfolio integration:** none added.
- **No synthetic results presented as empirical:** every lead,
  observation, judgment, and metric above was produced by running the
  real, unmodified production code against the real, frozen Corpus V1
  text, with every number in this document reproducible from
  `extraction_data.json`'s content and the real harness functions. The
  self-extraction/self-judgment limitation (§0/§5) is disclosed
  prominently, not hidden — and, separately, an earlier unauthorized and
  unverifiable subagent-produced version of this document was reverted
  rather than left standing (§0).

## 7. Non-goals of this document

No promotion/rejection methodology is proposed. No structured or
baseline prompt was modified as a result of this run. No second corpus
was selected. No Attention, causal-analysis, or portfolio-level
integration was added.
