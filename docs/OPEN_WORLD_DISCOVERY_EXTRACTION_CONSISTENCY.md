# Open-World Discovery — Extraction Consistency Diagnostic

An experiment, not a methodology change. Tests why the six Class-A
observations from `docs/OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md`
— each already supported, genuinely new, and within
`STATE_INCEPTION_QUESTION`'s own frozen scope — were nevertheless missed
in Replication 1, given that highly similar sibling observations were
captured in the same run. No prompt, schema, methodology, or corpus was
modified to run it.

---

## Part A — Frozen target panel

All six frozen before any rerun. Case IDs match
`OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md`'s own numbering.

| Target | Company | Document | Chunk(s) | Observation | Why frozen methodology already covered it | Replication 1 result |
|---|---|---|---|---|---|---|
| T1 (case 9) | AMGN | AMGN-Q4FY2025-EARNINGS_RELEASE | chunk-22 | Bemarituzumab regulatory-approval pursuit discontinued in first-line gastric cancer after Phase 3 results; related combination study stopped | Sibling AMG 193 discontinuation (same replication, different quarter) was captured | MISSED |
| T2 (case 10) | AMGN | AMGN-Q1FY2026-EARNINGS_RELEASE | chunk-14 | Phase 2 AMG 329 study in Sjögren's disease stopped for futility | Same AMG 193 sibling; same document | MISSED |
| T3 (case 11) | AMGN | AMGN-Q1FY2026-EARNINGS_RELEASE | chunk-15 (corrected — see note below) | Subcutaneous blinatumomab studies (adult/adolescent and pediatric B-ALL) paused enrollment | Same AMG 193 sibling; same document | MISSED |
| T4 (case 13) | HON | HON-Q4FY2025-EARNINGS_RELEASE | chunk-0 | Aerospace spin-off leadership team named; timeline moved to Q3 2026 | Sibling HONA ticker/date milestone (same replication, next quarter) was captured | MISSED |
| T5 (case 17) | DOW | DOW-Q4FY2025-EARNINGS_RELEASE | chunk-2 | "Transform to Outperform" named strategic program launched | No exact sibling; judged in scope by absence of any natural `ChangeFamily` fit and analogy to captured new-relationship items (e.g. Flexjet extension) | MISSED |
| T6 (case 19) | JNJ | JNJ-Q4FY2025-EARNINGS_RELEASE | chunk-0 | OTTAVA Robotic Surgical System submitted to FDA | Sibling TAVNEOS FDA regulatory-status events (same replication, different company) were captured | MISSED |

**Correction recorded, not silently fixed:** T3's evidence chunk was
initially mis-identified as `AMGN-Q1FY2026-EARNINGS_RELEASE-chunk-4`
(found via a substring search on "blinatumomab" that matched an
unrelated BLINCYTO sales-figure mention earlier in the document, not the
actual pipeline-pause text). Verified against the real chunk content
before Part F ran; the correct chunk is `chunk-15`. Caught before any
diagnostic run used the wrong chunk.

### Positive-control panel

One same-document, semantically comparable, already-captured sibling per
AMGN target (both targets share the same control, since it sits between
their two documents); the closest available same-document siblings for
HON, DOW, and JNJ (none semantically identical, since no exact analog
existed — disclosed rather than cherry-picked):

| Target(s) | Control | Document | Captured in Replication 1? |
|---|---|---|---|
| T1, T2, T3 | AMG 193 discontinuation ("comprehensive review of its oncology portfolio... terminating multiple associated clinical studies") | AMGN-Q1FY2026-EARNINGS_RELEASE | Yes — structured index 1 |
| T1 (secondary) | Rocatinlimab/Kyowa Kirin collaboration termination | AMGN-Q4FY2025-EARNINGS_RELEASE | Yes — structured index 2 |
| T4 | HONA ticker + June 29, 2026 separation date | HON-Q1FY2026-EARNINGS_RELEASE | Yes — structured index 2 |
| T5 | Dow InfraCo noncontrolling-interest sale ($2,943M) | DOW-Q4FY2025-EARNINGS_RELEASE | Yes — structured index 0 |
| T6 | TAVNEOS FDA withdrawal request/proposal | AMGN-Q4/Q1-EARNINGS_RELEASE | Yes — structured index in both quarters |

Controls were fixed before any rerun and not changed afterward.

---

## Part B — Mechanical audit (before spending any model calls)

Inspected `extract_state_inception_leads` (`state_inception.py`) and the
Replication 1 artifacts directly:

- **No explicit maximum output count** — the function iterates over
  every item the semantic_fn returns; nothing truncates a list.
- **No chunk omission** — Replication 1 offered every real chunk for
  every document to both extractors; none of the six targets' evidence
  chunks were withheld.
- **Malformed-response dropping exists** (`continue` on a non-dict item
  or blank `claimed_state`) but is irrelevant here — every actual
  Replication 1 response was well-formed JSON; nothing was silently
  dropped by this path.
- **No evidence-reference-validation rejection** — Replication 1's raw
  items never populated `chunk_id`, so grounding fell back to
  document-level `content_hash` throughout; `ProvenanceError` was never
  reachable.
- **Source-length/read-truncation, checked directly:** all three
  documents exceeding 2,000 lines (AMGN-Q4: 3,811; AMGN-Q1: 2,405; HON-Q4:
  3,603) were checked for where their target content actually sits.
  Every target's text falls within the first 2,000 lines (49%, 52%/20%,
  19% through their respective documents) — well inside a plain,
  un-continued `Read` call's default window. **Read truncation does not
  explain any of the six misses.**
- **No duplicate/replay-suppression interference** — the diagnostic
  never persisted repeated extractions through the real repository (which
  would collide on `input_hash`-derived ids for identical
  document/config); each repetition's raw text was collected and
  compared directly instead.

**No concrete implementation bug fully explains any of the six targets.**
Per the task's own instruction, this justifies proceeding to reruns
rather than a code fix.

---

## Part C — Repeated full-document extraction (10 fresh isolated reps per document)

Each of the 5 unique documents containing one or more targets was run
through 10 separate, freshly-invoked `general-purpose` agents (no
`fork` — each has zero memory of this conversation, of each other, of
Replication 1, or of the target panel). Each received only: the real
document file path and the exact, unmodified `STATE_INCEPTION_QUESTION`
text. No agent was told what to look for. Git state was checked after
every batch — no unauthorized commits, no working-tree changes, at any
point (the same check that caught the Pilot 0 incident).

**Disclosed environmental event:** a session-level rate limit was hit
mid-batch (all 10 HON-Q4 repetitions failed with no output at all; most
DOW-Q4 repetitions failed a secondary status check but had already
delivered real content before the limit hit, so that data was kept).
HON-Q4's 10 repetitions were fully redone from scratch after the limit
cleared — a **technical rerun**, not a semantic retry: the original 10
produced zero usable output, so nothing inconvenient was discarded.

### Per-target results

| Target | Document | Hit rate (full document) |
|---|---|---|
| T1 (bemarituzumab) | AMGN-Q4 | **1/10 = 10%** |
| T2 (AMG 329) | AMGN-Q1 | **0/10 = 0%** |
| T3 (blinatumomab pause) | AMGN-Q1 | **2/10 = 20%** |
| T4 (HON leadership) | HON-Q4 | **9/10 = 90%** |
| T5 (Transform to Outperform) | DOW-Q4 | **3/10 = 30%** |
| T6 (OTTAVA) | JNJ-Q4 | **10/10 = 100%** |

Not collapsed into one number, per instruction — each target's rate is
reported separately.

### Positive-control results

| Control | Hit rate |
|---|---|
| AMG 193 discontinuation (AMGN-Q1, all 10 reps) | 10/10 = 100% |
| Rocatinlimab termination (AMGN-Q4, all 10 reps) | 10/10 = 100% |
| Dow InfraCo stake sale (DOW-Q4, all 10 reps) | 10/10 = 100% |

Controls were essentially always recovered — confirming these are not
generically "hard" facts for the extractor; the six targets are
specifically, differentially harder to recover than their same-document
siblings.

### Qualitative finding independent of the hit-rate numbers

One AMGN-Q4 repetition's own reasoning explicitly stated it *considered
and excluded* bemarituzumab's discontinuation as "not meeting the bar,"
alongside several other real candidates. This is direct evidence that at
least some of T1's misses reflect an active, if inconsistent,
in-the-moment judgment call — not pure inattention.

---

## Part D — Target recovery adjudication

Recovery was judged directly by this orchestrating session against each
target's own frozen definition (§Part A) — a substantive-match
standard, not exact wording (e.g., "AMG 329...met pre-defined criteria
for futility and was stopped" counts as FOUND regardless of exact
phrasing). No `UNCERTAIN` cases arose: for these six targets, an
extraction either named the specific fact or it did not — there was no
partial/ambiguous middle case requiring a separate blinded pass, unlike
Replication 1's cross-process matching (which does need blinding to
guard against a comparative bias between two named processes; this
experiment has only one process being checked against itself, so that
specific bias does not apply). This simplification from the full
protocol is disclosed here rather than silently taken.

---

## Part E — Context / salience variables (descriptive only)

| Target | Position in doc | Doc length (lines) | Other leads in same rep (typical) | Wording |
|---|---|---|---|---|
| T1 | 49% through | 3,811 | 2–3 | Explicit, named subsection ("Bemarituzumab") |
| T2 | 52% through | 2,405 | 4–5 | Terse, final sentence of a subsection before the next drug name begins |
| T3 (corrected chunk) | ~55% through | 2,405 | 4–5 | Explicit, own subsection ("Blinatumomab" / "BLINCYTO / blinatumomab") |
| T4 | 19% through | 3,603 | 5–8 | Explicit, prominent, paired with a named executive |
| T5 | 6% through | 3,423 | 2–5 | Explicit, CEO-quoted, prominent |
| T6 | 4% through | 635 (short doc) | 3–4 | Explicit, in a "notable announcements" list |

No consistent position effect: T5/T6 sit very early and recover well;
T1/T2/T3 sit mid-document and recover poorly, but T4 also sits early
(19%) yet recovers well despite competing with 5–8 other leads per rep —
more than T1/T2/T3 typically compete with. **Document length correlates
loosely with lower recovery** (the three weakest targets are all in the
two longest or most drug-dense documents), consistent with, but not
proof of, context competition — six data points cannot establish
causality, and none is claimed here.

---

## Part F — Chunk-window diagnostic (targets ≤20% full-document hit rate)

T1 (10%), T2 (0%), and T3 (20%) qualified. T4/T6 (well above threshold)
and T5 (30%, above threshold) did not. Same prompt, same model, same
document-family framing ("this is an excerpt"), no target hint — input
restricted to the target chunk plus its immediately adjacent chunk(s)
(T2 and T3's evidence chunks are adjacent within the same document, so
one combined 4-chunk window served both; T1 used its own 3-chunk
window). 5 fresh isolated repetitions per window.

| Target | Full-document rate | Chunk-window rate | Change |
|---|---|---|---|
| T1 | 10% | **40% (2/5)** | +30pp |
| T2 | 0% | **20% (1/5)** | +20pp |
| T3 | 20% | **60% (3/5)** | +40pp |

All three improved meaningfully when document-level competition was
removed — consistent with context/salience competition being a real,
contributing mechanism. **None reached high recovery** (all remained
≤60%, well short of saturation) even in complete isolation — one
chunk-window repetition explicitly noted "zero observations would also
be defensible" for T1, and the T2/T3 window's own repetitions frequently
stayed fixated on TAVNEOS-related content even with only 4 short
paragraphs to consider. This pattern does not cleanly match either of
the protocol's own two textbook cases (near-zero-to-saturated, or
remains-near-zero) — it sits in between, which is itself informative:
competition is real but not sufficient on its own to explain the misses.

---

## Part G — Per-target classification

| Target | Classification | Evidence |
|---|---|---|
| T1 | **MIXED** | Meaningful +30pp chunk-window lift (salience competition contributes), but a repetition's own stated ambivalence ("zero would also be defensible") shows genuine, non-competition-driven interpretive borderline-ness persists even in isolation. |
| T2 | **MIXED**, leaning toward systematic interpretation | Weakest recovery of all six even fully isolated (20%) — the lowest ceiling of any target tested, suggesting a Sjögren's-disease futility stop for an early-stage antibody sits closer to this extractor's own boundary of "economically distinct enough to flag," independent of competition. |
| T3 | **CONTEXT_SALIENCE_COMPETITION** | Largest absolute lift (+40pp) and highest chunk-window ceiling (60%) of the three tested — the best fit for competition being the dominant mechanism. |
| T4 | **STOCHASTIC_VARIANCE** | 90% full-document recovery — the original Replication 1 miss was a low-probability draw from an otherwise highly reliable extraction. |
| T5 | **STOCHASTIC_VARIANCE** | 30% recovery — a real, recurring, moderate propensity; did not qualify for further isolation testing, consistent with not being severely suppressed by competition. |
| T6 | **STOCHASTIC_VARIANCE** | 100% full-document recovery — the original miss essentially could not recur under these unchanged conditions; the cleanest fluke of the six. |

**No target was classified `IMPLEMENTATION_BUG`, `OUTPUT_CAPACITY_OR_
TRUNCATION`, `POSITION_SENSITIVITY`, or `SYSTEMATIC_EXTRACTION_FAILURE`
outright** (Part B ruled out the first two structurally; Part E found no
clean position effect; no target failed to recover even once in
isolation, which a pure systematic-failure classification would
predict). `UNKNOWN` was not needed — every target had at least a
partial, evidenced explanation.

Failure classification counts (six targets):

| Classification | Count |
|---|---:|
| STOCHASTIC_VARIANCE | 3 |
| CONTEXT_SALIENCE_COMPETITION | 1 |
| MIXED | 2 |
| OUTPUT_CAPACITY_OR_TRUNCATION | 0 |
| POSITION_SENSITIVITY | 0 |
| SYSTEMATIC_EXTRACTION_FAILURE | 0 |
| IMPLEMENTATION_BUG | 0 |
| UNKNOWN | 0 |

---

## Part H — Redundancy / precision-tradeoff analysis (offline, using the frozen repetitions)

Computed exactly from the observed 10-repetition samples (not
extrapolated beyond them) — for each target, the probability that at
least one of *k* independently-drawn repetitions recovers it, using the
actual count of successes/failures observed:

| Target | 1-pass | 2-pass union | 3-pass union |
|---|---:|---:|---:|
| T1 (bemarituzumab) | 10% | 20% | 30% |
| T2 (AMG 329) | 0% (0/10 observed) | 0%* | 0%* |
| T3 (blinatumomab) | 20% | 38% | 53% |
| T4 (HON leadership) | 90% | 100% | 100% |
| T5 (Transform to Outperform) | 30% | 53% | 71% |
| T6 (OTTAVA) | 100% | 100% | 100% |

\*Zero successes were observed in 10 draws for T2; this sample gives no
evidence that additional passes would recover it, though it cannot rule
out a very low nonzero true rate either — reported as observed, not
extrapolated.

**Precision side:** across all 10 repetitions per document, the
non-target items each repetition proposed were highly consistent with
each other (e.g., HON-Q4's ten repetitions independently re-derived
essentially the same core set — Flexjet settlement, PSS/WWS held-for-sale,
leadership team, Resideo termination, asbestos-liability extinguishment,
the environmental-liability methodology change — with only occasional
extras). A 2–3-pass union would therefore recover a modestly larger, but
still bounded, set of genuinely distinct facts, dominated by duplicate
re-derivation rather than an explosion of new (and potentially noisy)
material — the redundancy tested here does not resemble "asking a looser
question," which is the mechanism that actually damaged the baseline's
precision in Replication 1.

**Answer to the stated question:** for five of six targets, modest
redundancy (2–3 independent passes with a union rule) would recover
meaningfully more of the demonstrated misses without importing the kind
of raw-volume/noise growth that eroded the baseline's precision in
Replication 1. It would not help at all for T2 based on this sample —
that target's ceiling appears bounded by something other than
sampling variance.

---

## Decision

### OUTCOME E — MIXED

Different mechanisms dominate different misses: three of six targets
(T4, T5, T6) are best explained by stochastic variance in an otherwise
reliable extraction; one (T3) is best explained by document-level
context/salience competition; two (T1, T2) show a genuine mix, with T2
specifically showing the weakest ceiling of any target even fully
isolated. No single mechanism explains all six misses, and none of the
ruled-out mechanisms (implementation bug, truncation, position
sensitivity, pure systematic failure) explains any of them.

**Recommended next action:** redundancy is the highest-value mechanism
to pursue next, since it is the one that would help the largest number
and the highest-value share of the demonstrated misses (meaningfully for
four of six targets, saturating two already-strong ones, and even
partially helping the weakest, T1) without the raw-volume/noise growth
that damaged baseline precision in Replication 1. The next controlled
experiment should test whether a small, disciplined multi-pass/consensus
extraction protocol (e.g., 2–3 independent passes with a union or
majority rule) recovers enough of this demonstrated gap to justify its
added cost — **not implemented here.** T2's specifically weaker,
more borderline-looking profile is flagged as a secondary finding worth
separate attention (it may reflect a genuine boundary case for what
counts as "economically distinct" under the frozen question, rather than
an extraction-reliability problem at all) but does not by itself
justify a new discovery class, a methodology RFC, or any prompt change.

---

## Scope confirmation

No production code, structured prompt, baseline prompt,
`OpenWorldDiscoveryLead`, `ChangeCandidate`, methodology, corpus, or
Replication 1 result was modified to produce this document or run this
experiment. The one correction made (T3's evidence chunk) was caught and
recorded before it affected any diagnostic run, not after.
