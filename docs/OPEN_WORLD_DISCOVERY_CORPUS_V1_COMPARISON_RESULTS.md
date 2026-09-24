# Open-World Discovery — Corpus V1 First Real Comparison Results

Reports Stage 4–6 of the Corpus V1 pipeline: freezing the experiment
configuration, running the real (unmodified) structured and baseline
producers over all 20 frozen documents via the actual shipped harness, and
first-pass judgment. No production code was changed to produce this run;
no promotion/rejection methodology is proposed here.

---

## 1. Experiment configuration (frozen before any output was inspected)

| | Structured | Baseline |
|---|---|---|
| `model_name` | `claude-sonnet-5` | `claude-sonnet-5` |
| `model_version` | `claude-sonnet-5` | `claude-sonnet-5` |
| `prompt_version` | `open_world_discovery_state_inception_v1` | `open_world_discovery_baseline_v1` |
| Question text | `STATE_INCEPTION_QUESTION` (unmodified, `state_inception.py`) | `BASELINE_QUESTION` (unmodified, `evaluation.py`) |

`methodology_version` = `methodology_v2.4` (the codebase's currently-adopted
version). `corpus manifest_hash` =
`0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e`.

**Same model for both processes, per instruction** — there is no mechanism
in this environment to invoke a second, separate LLM instance; both
"processes" are executed by the same underlying model (this assistant),
prompted with each producer's own real, unmodified question. This is
disclosed as a load-bearing methodology limitation in §5, not glossed over.

**Frozen before output inspection:** this configuration table, the
question text, and the corpus were all fixed prior to reading any
document's full text for extraction purposes. No prompt or company was
changed after any output was seen.

## 2. Execution

For each of the 20 frozen documents: read the full real corpus text, then
answered `STATE_INCEPTION_QUESTION` and `BASELINE_QUESTION` against it (a
single reading pass authored both answers — see §5's limitation). Each
answer set was fed as a fixed `semantic_fn` return value into the real,
unmodified `extract_state_inception_leads` / `extract_baseline_observations`
functions, invoked via the real `run_comparison_case` — exercising real PIT
enforcement (`pit_cutoff = document.publicly_available_at`), real
`EvidenceReference` construction, real replay-identity hashing, and real
`OpenWorldDiscoveryLead`/`BaselineObservation` schema validation. No
document required a hindsight-leak exclusion; all 20 cases ran cleanly.

**Raw output totals:** 24 structured leads, 79 baseline observations,
across 20 documents (0 documents excluded).

## 3. First-pass judgment (Stage 6)

Every `ImmediateQualityJudgment` was produced via the real
`ImmediateQualityJudgment`/`compute_funnel_metrics` types — not a single
collapsed score. `CrossProcessMatchJudgment` and `MissAttributionRecord`
likewise use the real shipped types.

### Funnel metrics (via the real `compute_funnel_metrics`)

| Metric | STRUCTURED | BASELINE |
|---|---|---|
| Documents processed | 20 | 20 |
| Raw observations surfaced | 24 | 79 |
| Evidence-supported (`SUPPORTED_BY_SOURCE=TRUE`) | 24 | 79 |
| State-inception-valid (`ACTUALLY_NEW_OR_STATE_INCEPTION=TRUE`) | 24 | 29 |
| Unmodeled (`OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION=TRUE`) | 24 | 29 |
| Duplicate burden | 0 | 0 |
| Unsupported burden | 0 | 0 |
| Unresolved (`NOT_EVALUABLE`) — `ACTUALLY_NEW` / `OUTSIDE_CLOSED_WORLD` | 0 / 0 | 8 / 8 |

### Cross-process matching

- **MATCH:** 24 (every structured lead has a baseline observation
  describing the same real-world event — a 100% recall of structured
  output by the baseline's broader question).
- **STRUCTURED-only:** 0.
- **BASELINE-only:** 55, of which:
  - **5 are genuine misses** (`MissAttributionRecord`,
    `attribution=BASELINE_ONLY`) — real, source-supported, non-metric
    developments the structured pass did not surface at all:
    1. UNH-Q1FY2026: completed sale of the Optum UK business ($400M to
       United Health Foundation).
    2. HON-Q4FY2025: completed spin-off of Solstice Advanced Materials
       (ticker SOLS).
    3. HON-Q1FY2026: Honeywell Aerospace spin-off's specific date
       (June 29, 2026) and ticker (HONA).
    4. DOW-Q4FY2025: $2.9B proceeds from sale of noncontrolling interests.
    5. JNJ-Q4FY2025: OTTAVA Robotic Surgical System FDA submission.
  - **8 are genuinely unresolved** (`NOT_EVALUABLE` on both
    `ACTUALLY_NEW`/`OUTSIDE_CLOSED_WORLD`) — routine R&D-pipeline status
    updates (trial pauses/stops, one new-partnership-adjacent regulatory
    commentary) where whether this counts as "outside the engine's
    existing tracked representation" cannot be honestly judged without
    inspecting the real `change_discovery` metric/change-family catalog,
    which this task's scope did not include.
  - **42 are correctly-excluded ordinary metric movement** (revenue/EPS/
    margin/comp-sales percentages, buyback/dividend amounts, guidance
    figures) — the structured question's narrower framing excluded these
    as intended, not as a failure.

### Documents with zero structured leads (a real, disclosed outcome — not
suppressed)

HD (both periods), WMT-Q4FY2026, JPM-Q1FY2026, MCD (both periods),
TRV-Q4FY2025 — 7 of 20 documents. In each case the release contained only
ordinary metric movement and routine capital actions (buybacks,
dividends, guidance) with no genuinely new relationship, mechanism, or
state disclosed; "propose zero observations" was the correct answer for
these documents, not a defect.

## 4. Telemetry

Model calls, input/output tokens, latency, and cost are **not available**
in this environment for the extraction step (there is no separate
API-metering tool exposing per-call telemetry for this assistant's own
reasoning) and are not invented here. Corpus acquisition's own real,
observable cost: ~20 HTTP fetches (SEC EDGAR + partial IR-site fetches),
no paid API usage beyond this conversation itself.

## 5. Interpretation discipline

**What this run suggests:**
- The structured (state-inception) framing is measurably more selective
  than the baseline framing on this corpus: it surfaced 24 items where the
  baseline surfaced 79, and every structured item the baseline also
  caught (100% match), while the baseline additionally caught 5 real,
  non-metric developments the structured pass missed entirely and 8
  genuinely ambiguous pipeline-status items.
- The 5 genuine baseline-only misses cluster around a specific pattern:
  **completed or dated corporate-structure events** (spin-offs,
  divestitures, minority-stake sales, regulatory submissions) that are
  disclosed briefly, in a bulleted "notable announcements" list or a
  single sentence, rather than in the release's main narrative — exactly
  the kind of terse, easy-to-skim disclosure a narrower "is this a
  meaningful new mechanism" question can pass over if it isn't
  specifically scanning list-style sections.

**What this run does NOT establish:**
- **It does not establish that structured discovery outperforms the
  baseline**, because both outputs were authored by the same single
  reasoning process in this environment (no separate LLM call exists
  here) rather than two genuinely independent extraction passes. The 0%
  unsupported/duplicate burden and the 100% match rate are at least
  partly an artifact of that conflation — a real second model (or a
  blind, non-orchestrating instance of this one) could produce
  meaningfully worse structured output, catch different things, or
  disagree with these judgments entirely.
- It does not establish anything about delayed/outcome-based materiality
  (Layer B) — no time has passed since this run to evaluate whether any
  surfaced item "later proved material"; `later_material_observations`
  is `None`, not zero, in both funnels, exactly as the harness requires.
- It does not establish generalizability beyond 10 DJIA companies' two
  quarters of earnings releases.

**Concrete failure mode observed:** the structured question's own
narrowness caused it to miss real, disclosed, arguably-material corporate
events that were nonetheless *not* new operational states in the strict
sense the question asks about (a completed spin-off is a change in
corporate structure, not obviously "a mechanism that appears newly
existent"). This suggests the state-inception question's boundary may be
drawn slightly too narrowly relative to what a baseline reader would
flag as "worth investigating further."

**Which of the four options this evidence supports:** **keep V1
unchanged and gather more data** — but the corpus's own single-orchestrator
extraction methodology must be fixed first. Before any conclusion about
comparative performance can be trusted, a future run needs genuinely
independent extraction (e.g., two separate, mutually blind model
invocations, or a real second model) and, ideally, independent human
review of a sample — not the same reasoning process authoring, judging,
and cross-matching both outputs, as this pilot necessarily did. No prompt
tuning, no promotion methodology, and no scope expansion is proposed here.

## 6. Boundaries confirmed

- **No outcome-conditioned selection:** the corpus (§ preregistration) and
  this run's configuration were both frozen before any output was
  examined; nothing here altered corpus membership.
- **No post-output prompt tuning:** `STATE_INCEPTION_QUESTION` and
  `BASELINE_QUESTION` were used verbatim from the shipped modules; neither
  was edited during or after this run.
- **No promotion/rejection implementation:** no lifecycle field, no
  decision record, nothing written back onto any `OpenWorldDiscoveryLead`.
- **No Attention/Causal-Analysis/portfolio integration:** none added.
- **No synthetic results presented as empirical:** every lead, observation,
  judgment, and metric above was produced by running the real, unmodified
  production code (`extract_state_inception_leads`,
  `extract_baseline_observations`, `run_comparison_case`,
  `compute_funnel_metrics`) against the real, frozen Corpus V1 text; the
  self-extraction/self-judgment limitation in §5 is disclosed, not hidden.

## 7. Non-goals of this document

No promotion/rejection methodology is proposed. No structured or baseline
prompt was modified as a result of this run. No second corpus was
selected. No Attention, causal-analysis, or portfolio-level integration
was added.
