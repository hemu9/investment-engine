# Open-World Discovery — Corpus V1 Replication 1 Results

Runs the independence protocol in
`docs/OPEN_WORLD_DISCOVERY_INDEPENDENT_REPLICATION.md` over Corpus V1.
Unlike Pilot 0 (`docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md`,
`PILOT_0_NOT_FOR_COMPARATIVE_INFERENCE`), the structured and baseline
outputs here were produced by two separately-invoked, fresh agent
instances with no shared conversation state, no visibility into each
other's prompt or output, and a third, separately-invoked, blinded agent
performed matching and quality judgment before either process was
un-blinded. No production code was changed; no promotion/rejection
methodology is proposed.

---

## 1. Execution record

- **Corpus:** unchanged, `manifest_hash`
  `0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e`.
- **Structured extractor:** fresh `general-purpose` agent, given only the
  20 documents, PIT metadata, and `STATE_INCEPTION_QUESTION` (verbatim,
  `prompt_version` `open_world_discovery_v1`). No mention of a second
  process anywhere in its prompt.
- **Baseline extractor:** fresh `general-purpose` agent, given only the
  20 documents, identical PIT metadata, and `BASELINE_QUESTION` (verbatim,
  `prompt_version` `open_world_discovery_baseline_v1`). No mention of a
  second process anywhere in its prompt. Launched concurrently with the
  structured extractor, in a separate call — neither could see the
  other's output even in principle.
- **Scope verification (Stage 4 of the protocol):** both extractors'
  returned JSON keys were checked programmatically against the 20 real
  `document_version_id`s — exact match, no extra or missing keys, no
  malformed items, for both.
- **Git-state verification:** `git log`/`git status` checked against the
  pre-execution `HEAD` (`77bd265`) after every one of the three agent
  calls (two extractors, one adjudicator) — no commits, no working-tree
  changes, at every checkpoint.
- **Output freeze (Stage 3):**
  - `structured_output_hash` = `74445d1e4ee240faa03bdb247bac99a652d0393d30fbc9be9912bca0a033f9b1`
  - `baseline_output_hash` = `d6c121ec6e4b523c2c2ec2e0c806e72a72f4748473532cce75413df7c64a4345`
  (both `canonical_hash` over the frozen raw JSON, computed before
  adjudication began)
- **Adjudicator:** a third, separately-invoked, fresh `general-purpose`
  agent, given both frozen outputs labeled **Process A** / **Process B**
  (A = structured, B = baseline — an assignment the adjudicator was never
  told) plus the real source documents to verify claims against. It
  performed cross-process matching and all five quality-dimension
  judgments before this orchestrating session un-blinded which label was
  which. It caught and flagged two factual errors in Process B's own
  output on its own initiative (see §4).
- **Same model, both processes:** `claude-sonnet-5` for structured,
  baseline, and the adjudicator — per the protocol, model-family
  independence is explicitly out of scope for this replication.
- No prompt was edited, no case was re-run, and no company/document was
  substituted at any point after execution began.

## 2. Raw output totals

- **Structured raw:** 30 observations across 20 documents.
- **Baseline raw:** 89 observations across 20 documents.

(Contrast with Pilot 0's 34/81 — a real, expected consequence of
independent re-extraction, not an error: a second, genuinely separate
reading of the same text reasonably surfaces a different observation
count and, as §3 shows, real disagreement in coverage.)

## 3. Quality funnel (via the real, unmodified `compute_funnel_metrics`)

| Metric | STRUCTURED | BASELINE |
|---|---|---|
| Documents processed | 20 | 20 |
| Raw observations surfaced | 30 | 89 |
| Evidence-supported (`SUPPORTED_BY_SOURCE=TRUE`) | 30 | 87 |
| State-inception-valid (`ACTUALLY_NEW_OR_STATE_INCEPTION=TRUE`) | 30 | 48 |
| Unmodeled (`OUTSIDE_EXISTING_CLOSED_WORLD_REPRESENTATION=TRUE`) | 30 | 47 |
| Duplicate burden | 0 | 0 |
| Unsupported burden | 0 | 2 |
| Unresolved (`NOT_EVALUABLE`, any dimension) | 1 (economic relevance only) | 0 |

Structured is small and clean: every one of its 30 items is supported,
genuinely new, and outside the closed-world representation — 100%
precision on this corpus by the adjudicator's independent judgment.
Baseline is large and mixed: 87/89 supported (2 factual errors — see §4),
48/89 (54%) genuinely new, and the remaining ~46% is real but ordinary
metric movement (comp sales, EPS, dividend/buyback amounts, guidance
figures) that the broader question's own framing was always expected to
surface.

## 4. Two factual errors the adjudicator caught (disclosed, not hidden)

- **AMGN-Q4FY2025, baseline item 4:** misstates the VESALIUS-CV trial's
  composite endpoint as "cardiovascular death" when the source text says
  "coronary heart disease death" — a real, if narrow, factual
  misstatement. Judged `SUPPORTED_BY_SOURCE=FALSE`.
- **UNH-Q4FY2025, baseline item 4:** bundles governance-change details
  (the Public Responsibility Committee, Lead Independent Director) into
  the Q4 FY2025 summary when those details only actually appear in the
  subsequent Q1 FY2026 release, not in the Q4 source text. Judged
  `SUPPORTED_BY_SOURCE=FALSE`.

Both were caught by the adjudicator re-checking claims against the real
source text, exactly as the protocol intended, and neither was corrected
or removed — they remain in the frozen output, counted as unsupported in
§3's funnel.

## 5. Cross-process matching

Computed as A-item/B-item pair records (a "row-level" tally — one row
per compared pair, not per surfaced item; see raw counts below for
item-level uniqueness):

- **26 pair-level MATCH, 66 DISTINCT, 1 UNCERTAIN.**
- **26 of 30 structured items (87%) matched at least one baseline item.**
- **25 of 89 baseline items (28%) matched at least one structured item.**
- **Structured-only: 4 items** — unlike Pilot 0's forced 0, genuine
  independence produced real one-sided coverage in both directions.
- **Baseline-only: 64 items.**

### 5.1 The 4 structured-only items (all judged genuinely valid)

| Document | Claim | Supported | New/unmodeled | Econ. relevant |
|---|---|---|---|---|
| UNH-Q4FY2025 | UNH's Q4 2025 strategic review resulted in business exits/dispositions including remaining South American operations | TRUE | TRUE/TRUE | TRUE |
| UNH-Q1FY2026 | UNH created a new Public Responsibility Committee, Lead Independent Director, and added a new independent director | TRUE | TRUE/TRUE | TRUE |
| HON-Q4FY2025 | Honeywell completed the Solstice Advanced Materials spin-off (Oct 30, 2025; Nasdaq: SOLS) | TRUE | TRUE/TRUE | TRUE |
| TRV-Q1FY2026 | Travelers' risk disclosures newly and specifically name "the war with Iran" as a cyber-risk-relevant geopolitical factor | TRUE | TRUE/TRUE | `NOT_EVALUABLE` |

All 4 are real, source-supported, genuinely new-state observations the
baseline's broader question simply did not happen to surface in its own
independent pass — a small but clean structured-only edge.

### 5.2 The 64 baseline-only items, broken down

| | count |
|---|---|
| Total baseline-only | 64 |
| — supported | 63 |
| — judged genuinely new/unmodeled (`ACTUALLY_NEW=TRUE`) | 23 |
| — economically relevant | 64 |
| — unsupported (factual error, §4's UNH item) | 1 |

**23 of 64 baseline-only items (36%) are judged genuinely new and outside
the existing closed-world representation** — real developments the
structured pass's own output did not include at all. They cluster
around a recognizable pattern distinct from Pilot 0's own (spin-offs/
divestitures/regulatory submissions): **one-time financial-statement
events and clinical/trial-status updates** —
- Discrete impairment/restructuring charges: Dow's $690M goodwill
  impairment + $303M Latin America asset impairment; Honeywell's Q4
  one-time charges (Flexjet settlement, goodwill impairment, held-for-
  sale impairment) and Q1 debt-extinguishment loss.
- Clinical trial status changes on already-approved/known programs:
  Amgen's VESALIUS-CV Repatha readout, bemarituzumab program
  discontinuation, AMG 329 futility stop, and multiple blinatumomab
  studies pausing enrollment.
- Segment/accounting realignments and one-time capital actions: UNH's
  Optum Financial segment realignment and new buyback arrangement,
  Walmart's new buybook/debt raise, Travelers' asbestos reserve addition
  and technology-investment disclosure, JNJ's OTTAVA FDA submission and
  Enterprise Business Review announcement.

The remaining 41 baseline-only items (64 - 23) are ordinary metric
movement (comp sales, EPS, margin, guidance figures) — real, economically
relevant, but not genuinely new states, and correctly excluded by the
structured question's narrower framing.

## 6. What "more valid observations" does and does not mean here

Per the task's own instruction, more raw output is not treated as better
recall without the judgments to back it. Concretely: baseline surfaced
59 more raw items than structured (89 vs 30), but only 23 of those are
independently judged to describe something genuinely new that structured
missed — the other 36 baseline-only items are either ordinary metric
movement (35) or a factual error (1). Structured's 4-item unique
contribution is smaller in absolute count but has zero noise (0
unsupported, 0 ordinary-metric contamination) in this run.

## 7. Interpretation

**Strongest concrete failure mode observed:** the structured question
systematically misses two recognizable categories that a broader
"what should an investor investigate" framing catches — (a) discrete,
one-time financial-statement events (impairment charges, debt-
extinguishment losses, segment realignments) and (b) clinical/R&D
trial-status changes on already-known drug programs (a trial pausing,
stopping for futility, or reporting a readout). Both categories arguably
*do* fit "a state or mechanism that appears newly existent" in spirit,
but the structured extractor's actual output did not reach them in this
run.

**Which outcome (A–E) best fits:** primarily **Outcome B** — baseline
surfaces a meaningful, non-trivial set of valid state-inception
observations (23 items, clustering in an identifiable pattern) that
structured systematically missed, on a genuinely independent replication.
This is not absolute, though: structured's own 4-item unique catch and
its markedly higher precision (100% vs. 54% "genuinely new" rate, plus
baseline's 2 factual errors) mean this is not a clean, one-sided
"baseline is simply better" result either — it is **Outcome B with an
Outcome-C-shaped precision caveat**, not Outcome A (the two processes are
clearly not surfacing "essentially the same" information — 87%/28% match
rates and a 41-vs-4 noise/unique-catch asymmetry are real differences)
and not Outcome D (structured's unique contribution, while real and
clean, is smaller and less systematic-looking than baseline's).

**What this replication does NOT establish:**
- It does not establish that this specific recall gap (impairments/
  trial-status changes) is a *stable, repeatable* property of the
  structured prompt — it is one replication on one corpus. A second
  preregistered corpus, or at minimum a second independent replication on
  Corpus V1, is needed before treating this as a confirmed edge/gap
  rather than one observation.
- It does not establish delayed-outcome materiality (Layer B) — no time
  has passed since these documents' publication; `later_material_*`
  fields are correctly `None`.
- It does not establish model-family-independent findings (§2 of the
  protocol) — both extractors used the same model.
- It does not by itself justify redesigning the structured prompt,
  building promotion/rejection methodology, or expanding scope — none of
  which this task asked for or this document proposes.

**Recommended next action, per the task's own decision rule:**
investigate the ONE demonstrated failure mode — specifically, whether
one-time financial-statement events and trial-status changes are a
structurally excluded category under `STATE_INCEPTION_QUESTION`'s actual
wording, or whether this particular extraction pass simply didn't reach
them. This is an investigation, not a prompt edit — no change is proposed
here.

## 8. Boundaries confirmed

- **Prompts unchanged:** `STATE_INCEPTION_QUESTION`/`BASELINE_QUESTION`
  used verbatim by both extractors; neither edited before, during, or
  after execution.
- **Corpus unchanged:** all 20 documents, same `manifest_hash`, no
  resampling, no substitution.
- **No outcome-conditioned selection:** nothing about corpus membership
  changed at any point in this task.
- **No promotion/rejection work:** no lifecycle field, no decision
  record.
- **No Attention/Causal/portfolio integration:** none added.
- **No extractor saw the other's output before freeze:** verified
  structurally (separate fresh agent invocations, neither prompt
  mentions the other) and by the scope/git-state checks in §1.
- **No adjudication occurred before both passes were frozen:** the
  adjudicator was invoked only after both hashes (§1) were computed.

## 9. Non-goals of this document

No promotion/rejection methodology is proposed. No structured or
baseline prompt was modified. No second corpus was selected — that is
the natural next step this document's §7 flags, not something performed
here. No feature was implemented based on this result.
