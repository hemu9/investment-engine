# Open-World Discovery — Recall-Failure Analysis (Replication 1)

Documentation/analysis only. No code, prompt, schema, methodology,
corpus, or Replication 1 result was modified to produce this document.
Uses only the frozen Replication 1 artifacts
(`docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md`,
`structured_output_hash 74445d1e...`, `baseline_output_hash d6c121ec...`)
and the real, already-imported `SourceDocument`/`SourceChunk` corpus.

**Central question:** why did structured V1 miss each of the 23
baseline-only observations independently judged genuinely new and
outside the closed-world representation?

---

## 1. Method

For each of the 23: the exact source document and a real backing
`SourceChunk` were located (by direct text search against
`data/corpus_v1/chunks.jsonl`, the actual imported chunk set — not
re-chunked, not re-imported). The original Replication 1 adjudicator
judgment is reproduced unedited. A failure class (A–F, as defined by the
requesting task) is assigned from inspecting the source text directly,
cross-referenced against two things that were **not** examined during
Replication 1 itself: (1) the frozen `STATE_INCEPTION_QUESTION` text's
own exact wording, and (2) whether the *same* structured extractor, in
this *same* Replication 1 run, captured a directly comparable fact
elsewhere — real sibling evidence of what the frozen methodology
demonstrably can and does capture when it works, used to distinguish a
genuine methodology gap from an extraction inconsistency.

## 2. All 23 cases, individually

Legend: **J** = original Replication 1 adjudicator judgment (unaltered).
**Class** = this analysis's classification.

### 2.1 UNH-Q4FY2025-EARNINGS_RELEASE (3 cases)

**Case 1.** Chunk `UNH-Q4FY2025-EARNINGS_RELEASE-chunk-3`. Claim: "a
fourth-quarter charge of $2.8 billion pretax... combining final
cyberattack-related costs, net portfolio divestiture losses, and broader
restructuring... which reduced reported operating income to $0.4 billion."
J: supported/new/outside-CW/econ-relevant all TRUE.
**Class: C (CLOSED_WORLD_COVERAGE_FAILURE).** This is a quantified P&L
special-item disclosure — a dollar magnitude with clear direction
(earnings reduced). It is the textbook shape of a `ChangeCandidate`
(`current_state`/`prior_state`/`magnitude`/`direction`), not an
inception. The "final cyberattack-related costs" phrasing itself
confirms this is the *tail* of an already-known, multi-quarter-tracked
situation, not something newly existent.

**Case 2.** Chunk `UNH-Q4FY2025-EARNINGS_RELEASE-chunk-6`. Claim: "a
$623 million loss-contract reserve tied to third-party contractual
relationships within the Optum portfolio... structurally unprofitable...
could not exit for 2026." J: TRUE across the board.
**Class: C.** A quantified reserve/accrual — same shape as Case 1.

**Case 3.** Same chunk. Claim: "2026 revenue guidance of more than
$439.0 billion reflects a roughly 2% year-over-year decline, described as
planned enterprise-wide right-sizing." J: TRUE across the board.
**Class: D (NOT_ACTUALLY_OPEN_WORLD).** This is a guidance figure.
`GUIDANCE` is an explicit, already-defined `ChangeFamily` member
(`change_discovery/enums.py`) — guidance-figure changes are the single
most canonical "already monitored" category this engine's own vocabulary
names. No structured item anywhere in Replication 1's 30-item output is
a guidance figure. On reflection this looks like the adjudicator judging
"outside existing closed-world representation" more permissively than
the engine's own existing vocabulary actually supports.

### 2.2 UNH-Q1FY2026-EARNINGS_RELEASE (2 cases)

**Case 4.** Chunk `UNH-Q1FY2026-EARNINGS_RELEASE-chunk-2`. Claim: "an
arrangement to repurchase at least $2 billion of its common stock...
by the end of the second quarter of 2026." J: TRUE across the board.
**Class: D.** `CAPITAL_ALLOCATION` is an explicit existing `ChangeFamily`.
No structured item in the entire 30-item Replication 1 output is a
buyback authorization — a consistent, not incidental, exclusion pattern
(reinforced by Cases 6 and 21 below, three separate buyback
announcements across three companies, none captured by structured).

**Case 5.** Chunk `UNH-Q1FY2026-EARNINGS_RELEASE-chunk-11`. Claim:
"Effective January 1, 2026, the company realigned Optum Financial...
from the Optum Health segment into the Optum Insight segment, with
prior-period segment financials recast." J: TRUE across the board.
**Class: B (MISSING_DISCOVERY_CLASS), moderate confidence.** This is a
reporting/organizational reclassification — not a metric value itself
(no natural `metric_id` for "which segment a sub-business is reported
under"), not obviously a *new* state (the sub-business already existed),
and not squarely a discrete lifecycle transition either. It sits
genuinely between the existing categories. No sibling elsewhere in this
replication resembles it, so this is presented with real uncertainty
rather than confidence.

### 2.3 WMT (2 cases)

**Case 6.** WMT-Q4FY2026, chunk `WMT-Q4FY2026-EARNINGS_RELEASE-chunk-0`.
"$30 billion share repurchase authorization... replacing the remaining
capacity under its prior authorization." J: TRUE across the board.
**Class: D.** Same reasoning as Case 4 — `CAPITAL_ALLOCATION` vocabulary
already exists; no structured buyback item anywhere in this replication.

**Case 7.** WMT-Q1FY2027, chunk `WMT-Q1FY2027-EARNINGS_RELEASE-chunk-1`.
"$4.25 billion in new long-term debt... for general corporate purposes."
J: TRUE across the board.
**Class: C.** `FINANCING` is an explicit existing `ChangeFamily`; a debt
issuance amount is a quantified balance-sheet event.

### 2.4 AMGN (5 cases)

**Case 8.** AMGN-Q4FY2025, chunk `AMGN-Q4FY2025-EARNINGS_RELEASE-chunk-15`.
"Phase 3 cardiovascular outcomes trial (VESALIUS-CV) of Repatha... 25%
relative reduction in a composite of cardiovascular death, heart attack,
or ischemic stroke." J: TRUE/TRUE/TRUE/TRUE.
**Class: UNKNOWN, explicitly not forced.** A positive trial readout is
neither a clean lifecycle transition (the trial's operational status
didn't change) nor a natural `ChangeCandidate` metric (there is no
repeatable prior/current baseline for a one-off trial result). It could
plausibly be read as "a market condition/mechanism... newly real"
under `STATE_INCEPTION_QUESTION`'s own literal wording (a
newly-established efficacy relationship), but this reading is not
strongly supported by any sibling evidence elsewhere in the run. Left
unresolved rather than assigned a confident class.

**Case 9.** Same document, chunk `AMGN-Q4FY2025-EARNINGS_RELEASE-chunk-22`.
"discontinued pursuit of regulatory approval for bemarituzumab in
first-line gastric cancer following results from... Phase 3 studies...
stopped the related... combination study." J: TRUE/TRUE/TRUE/TRUE.
**Class: A (EXTRACTION_FAILURE).** Direct sibling evidence: in the
*same replication's* AMGN-Q1FY2026 output, the structured extractor
*did* capture "Amgen discontinued further development of AMG 193...
terminating multiple associated clinical studies" — the identical kind
of fact (a drug-development program discontinued after trial results),
for the same company, one quarter apart. **Was this already authorized
by `STATE_INCEPTION` before Replication 1?** Yes — the AMG 193 case
proves the frozen question's own scope already reaches "a program that
existed is discontinued" when the extractor notices it.
`METHODOLOGY SUFFICIENT / EXTRACTION FAILED`.

**Case 10.** AMGN-Q1FY2026, chunk `AMGN-Q1FY2026-EARNINGS_RELEASE-chunk-14`.
"Phase 2 study of AMG 329 in Sjögren's disease was stopped after meeting
pre-defined criteria for futility." J: TRUE/TRUE/TRUE/FALSE (economic
relevance judged FALSE by the adjudicator — an early-stage single
program).
**Class: A.** Same sibling evidence as Case 9 (AMG 193, in this exact
document). `METHODOLOGY SUFFICIENT / EXTRACTION FAILED`.

**Case 11.** Same document, chunk `AMGN-Q1FY2026-EARNINGS_RELEASE-chunk-4`.
"Multiple subcutaneous blinatumomab studies paused enrollment, and a
Phase 2... study... stopped enrollment, with the company... determining
next steps." J: TRUE/TRUE/TRUE/`NOT_EVALUABLE` (adjudicator left economic
relevance unresolved).
**Class: A.** Same sibling (AMG 193, same document) — a trial pausing
enrollment is the same kind of discrete lifecycle event as AMG 193's
discontinuation, just less advanced along it.
`METHODOLOGY SUFFICIENT / EXTRACTION FAILED`.

### 2.5 HON (4 cases)

**Case 12.** HON-Q4FY2025, chunk `HON-Q4FY2025-EARNINGS_RELEASE-chunk-1`.
"one-time charges... a $373 million net impact from the Flexjet-related
litigation settlement, a $288 million goodwill impairment, and a $220
million impairment of assets held for sale... contributing to a 35%
decline in operating income." J: TRUE across the board.
**Class: C.** This specific claim is the *aggregate financial-impact*
disclosure (dollar amounts, EPS effect) — distinct from the underlying
Flexjet settlement and PSS/WWS held-for-sale *events themselves*, which
structured's own output *did* separately capture and match against this
baseline item's sibling claims. The dollar-impact summary itself is a
quantified P&L item, `BALANCE_SHEET`/`OTHER`-representable.

**Case 13.** Same document, chunk `HON-Q4FY2025-EARNINGS_RELEASE-chunk-0`.
"leadership team named... spin-off... now expected in the third quarter
of 2026" (new CEO/chair/CFO for the pending Aerospace separation,
timeline moved up). J: TRUE across the board.
**Class: A.** Sibling evidence: in this same replication's HON-Q1FY2026
output, structured *did* capture "The Honeywell Aerospace spin-off was
assigned the Nasdaq ticker 'HONA'... expected completion date of June
29, 2026" — the same kind of fact (a firming-up, concrete milestone
detail about the same ongoing separation) for the same company, one
quarter later. Naming new executives for a not-yet-independent entity is
also, on its own terms, a newly-existent professional relationship under
`STATE_INCEPTION_QUESTION`'s literal wording.
`METHODOLOGY SUFFICIENT / EXTRACTION FAILED`.

**Case 14.** HON-Q1FY2026, chunk `HON-Q1FY2026-EARNINGS_RELEASE-chunk-1`.
"the Middle East conflict caused a transitory revenue impact... aftermarket
sales down 10% due to delays." J: TRUE across the board.
**Class: D.** This is causal commentary explaining an already-moving,
already-metric-shaped quantity (segment aftermarket sales) — the
economically real fact is the sales decline itself (representable,
`DEMAND`/`OTHER`), and the geopolitical attribution is color on top of
it, not a separate new state.

**Case 15.** Same document, chunk `HON-Q1FY2026-EARNINGS_RELEASE-chunk-10`.
"a $239 million loss on debt extinguishment and a $263 million impairment
of assets held for sale." J: TRUE across the board.
**Class: C.** Quantified financial-statement charges, same shape as
Cases 1/2/12.

### 2.6 DOW (3 cases)

**Case 16.** DOW-Q4FY2025, chunk `DOW-Q4FY2025-EARNINGS_RELEASE-chunk-11`.
"$690 million goodwill impairment charge... and a $303 million asset
impairment charge." J: TRUE across the board.
**Class: C.** Same shape as the other impairments (Cases 1, 2, 12, 15).

**Case 17.** Same document, chunk `DOW-Q4FY2025-EARNINGS_RELEASE-chunk-2`.
"launched a new 'Transform to Outperform' initiative targeting at least
$2 billion in additional near-term earnings," building on "well over
half of a targeted $6.5 billion" already achieved. J: TRUE across the
board.
**Class: A, moderate confidence.** A *newly named strategic program* is,
on its face, a newly-existent mechanism — closer in kind to Flexjet's
newly-extended relationship (which structured *did* capture, matched)
than to ordinary guidance. No exact sibling exists elsewhere in this
run, so confidence here is lower than Cases 9–11/13, but the absence of
any natural `ChangeFamily` fit for "a company launched a named internal
transformation program" (none of `DEMAND`/`CAPACITY`/etc. describe this;
`MANAGEMENT`/`OTHER` are the closest, generic catch-alls) argues against
C, and there is no evidence the frozen question excludes it by design.

**Case 18.** DOW-Q1FY2026, chunk `DOW-Q1FY2026-EARNINGS_RELEASE-chunk-0`.
"volumes were negatively affected by the Middle East conflict and by the
shutdown of a higher-cost upstream propylene oxide unit." J: TRUE across
the board.
**Class: D.** Same reasoning as Case 14 — causal commentary on an
already-metric-shaped quantity (segment volumes).

### 2.7 JNJ (2 cases)

**Case 19.** JNJ-Q4FY2025, chunk `JNJ-Q4FY2025-EARNINGS_RELEASE-chunk-0`.
"submitted its OTTAVA Robotic Surgical System to the FDA." J: TRUE
across the board.
**Class: A.** Sibling evidence: structured's own AMGN output (both
quarters) captured FDA regulatory-status events (the TAVNEOS withdrawal
request and the subsequent formal withdrawal proposal) — a first-time
FDA submission is the same *kind* of fact (a company's product entering
a new formal regulatory process/relationship with the FDA), just earlier
in the process than a withdrawal action.
`METHODOLOGY SUFFICIENT / EXTRACTION FAILED`.

**Case 20.** JNJ-Q1FY2026, chunk `JNJ-Q1FY2026-EARNINGS_RELEASE-chunk-0`.
"announced a planned Enterprise Business Review scheduled for December
8, 2026." J: TRUE across the board.
**Class: D.** This is an investor-relations calendar announcement — a
heads-up about a *future disclosure event*, not itself a substantive
economic state change. No sibling anywhere in the run treats a scheduled
future investor event as in-scope.

### 2.8 TRV (3 cases)

**Case 21.** TRV-Q4FY2025, chunk `TRV-Q4FY2025-EARNINGS_RELEASE-chunk-0`.
"Board of Directors authorized an additional $5.0 billion of share
repurchases." J: TRUE across the board.
**Class: D.** Same reasoning as Cases 4/6 — a third buyback
authorization, none of the three captured by structured anywhere in this
run; `CAPITAL_ALLOCATION` already exists.

**Case 22.** Same document, chunk `TRV-Q4FY2025-EARNINGS_RELEASE-chunk-9`.
"full-year addition to asbestos reserves of $277 million within run-off
operations." J: TRUE across the board.
**Class: C.** A quantified reserve addition, `BALANCE_SHEET`-shaped.

**Case 23.** Same document, chunk `TRV-Q4FY2025-EARNINGS_RELEASE-chunk-2`.
"invested more than $1.5 billion in AI and other technology initiatives
during the year." J: TRUE across the board.
**Class: D.** `AI_PRODUCTIVITY` is an explicit, already-named
`ChangeFamily` in the current schema — this is about as direct a
name-match to an existing monitored category as this corpus produced.

## 3. Summary table

| Failure class | Count | Share of 23 |
|---|---:|---:|
| A — Existing STATE_INCEPTION extraction failure | 6 | 26% |
| B — Missing discovery class | 1 | 4% |
| C — Closed-world coverage failure | 7 | 30% |
| D — Not actually open-world | 8 | 35% |
| E — Representation/evidence issue | 0 | 0% |
| F — Unknown | 1 | 4% |

**No case was classified E.** No miss in this run was attributable to
chunking, evidence anchoring, or another input-representation defect —
every claim was traceable to a real, cleanly-identifiable chunk in the
already-imported corpus.

## 4. The STATE_TRANSITION hypothesis

1. **How many of the 23 does it naturally explain?** 6–7 (Cases 9, 10,
   11, 13, 17, 19, and arguably 5) — roughly 26–30%, all drawn from the
   A/B classes above. It does not explain any of the 8 D cases or the 7
   C cases.
2. **Does it coherently explain both the financial-statement and
   clinical/trial misses? No.** The financial-statement misses (Cases 1,
   2, 7, 12, 15, 16, 22 — 7 of 23, the largest structurally-coherent
   group) are quantified magnitude/direction events that already fit
   `ChangeCandidate`'s existing shape more naturally than a categorical
   status flip. `STATE_TRANSITION` only coherently reaches the
   clinical/regulatory/organizational subset.
3. **Is it meaningfully distinct from `STATE_INCEPTION`? In principle,
   yes** (a transition presupposes a prior existing state; an inception
   does not). **In practice, weakly** — the sibling evidence in §2 (AMG
   193, the HONA ticker detail, the TAVNEOS regulatory-status sequence)
   shows the *existing*, unmodified `STATE_INCEPTION_QUESTION` already
   captures transition-shaped facts when the extractor behaves
   consistently. A new category's marginal value over "extract more
   consistently" is smaller than it first appears.
4. **Is it meaningfully distinct from `ChangeCandidate`? Yes, for the
   minority subset it actually explains** (discrete status changes with
   no natural numeric magnitude) **— but it substantially overlaps with
   `ChangeCandidate` for anything with a real dollar figure**, which is
   most of the corpus's actual misses (§3's C class).
5. **Can it be defined prospectively without saying merely "interesting
   event"?** Reasonably yes — "a discrete change in the status/
   configuration of an already-existing entity/program/relationship
   along a named lifecycle" is checkable against source text, not purely
   post-hoc.
6. **Would adding it likely destroy structured's precision advantage?**
   Not obviously, *if* scoped narrowly to exclude continuous metric
   deltas (per its own definition) — but real execution risk exists at
   the boundary (e.g., "growth decelerating" vs. "growth stopped" is a
   matter of degree, not obviously categorical vs. continuous in
   practice), and no evidence in this single run bounds that risk.
7. **Does it generalize beyond this corpus?** Plausible in principle
   (trial-status changes, spin-off milestones, and leadership
   appointments are common disclosure patterns generally), but this is
   one replication on one corpus — not established.

**Conclusion: reject `STATE_TRANSITION` as the operative explanation for
Replication 1's misses.** It is not "just" a post-hoc bucket — it names
a real, checkable, minority pattern — but it explains barely a quarter
of the 23 cases, does not unify the dominant financial-statement cluster
at all, and a meaningful share of the cases it *would* explain are
better attributed to plain extraction inconsistency (§2's sibling
evidence) than to a genuine methodology gap. Adopting it now would be
solving for a fraction of the problem while implying it solves all of
it.

## 5. `ChangeCandidate` representability

| | Count |
|---|---:|
| `REPRESENTABLE_AS_CHANGE_CANDIDATE` | 14 |
| `NOT_REPRESENTABLE_AS_CHANGE_CANDIDATE` | 8 |
| `UNKNOWN` | 1 |

Representable (14): Cases 1, 2, 3, 4, 6, 7, 12, 14, 15, 16, 18, 21, 22,
23 — every C- and D-classified case except Case 20 (an investor-day
announcement has no natural metric at all) and Case 5 (a segment
reclassification isn't itself a metric, though it affects how other
metrics are later computed).

Not representable (8): Cases 5, 9, 10, 11, 13, 17, 19, 20 — the A/B
cases plus Case 20. Each would require inventing a proxy metric (e.g.
"active trial count," "pending FDA submission count," "transformation
program count") purely to force a categorical fact into a
magnitude/direction shape it doesn't naturally have.

Unknown (1): Case 8 (the VESALIUS-CV readout) — a one-off trial result
has no natural repeatable prior/current baseline to compare against,
but calling it definitively unrepresentable felt like forcing an answer
this analysis doesn't have strong grounds for.

**14 of 23 (61%) are representable today, using only existing
`ChangeFamily` vocabulary and no invented fields** — the dominant
finding of this analysis. Most of the 23 "genuinely new" observations
are not actually evidence of an open-world discovery gap at all; they
are evidence that Change Discovery's own metric coverage for these ten
companies does not yet exist in this codebase (a real, but different,
gap from what Replication 1 set out to test).

## 6. Recurring mechanisms (analytical clustering, not a proposed enum)

| Cluster | Cases | Count |
|---|---|---:|
| Impairment / write-down / reserve addition | 1, 2, 12, 15, 16, 22 | 6 |
| Capital-return authorization (buybacks) | 4, 6, 21 | 3 |
| Financing (new debt) | 7 | 1 |
| Guidance figure | 3 | 1 |
| Clinical-program status change (discontinuation/pause/futility) | 9, 10, 11 | 3 |
| Clinical trial data readout | 8 | 1 |
| Regulatory submission/status | 19 | 1 |
| New named strategic program | 17 | 1 |
| Leadership appointment / milestone firming (ongoing separation) | 13 | 1 |
| Segment/reporting reclassification | 5 | 1 |
| Causal commentary on an already-tracked metric | 14, 18 | 2 |
| Scheduled future investor event | 20 | 1 |
| AI/technology spend disclosure | 23 | 1 |

The two largest clusters — impairments/reserves (6) and the three
buyback authorizations (3, plus the debt raise and guidance figure making
5 total "capital/financial-statement" items) — together account for 11
of 23 (48%), and both map cleanly to existing `ChangeFamily` vocabulary
(§5). The clinical-program cluster (4 cases across discontinuation/
pause/readout) is the largest non-financial cluster and the one most
consistently tied to genuine extraction inconsistency (§2's sibling
evidence) rather than a structural gap.

## 7. The four structured-only observations: why did baseline miss them?

Analyzed to avoid one-sided treatment — this run's asymmetry runs both
directions, even if unevenly.

1. **UNH-Q4: strategic review resulted in business exits, including
   remaining South American operations.** Baseline's own Q4 UNH output
   folds the same underlying facts into its (matched) "$2.8B charge"
   item rather than listing the divestiture separately. Most likely
   explanation: **granularity/stochastic variation** — a different,
   equally defensible choice about how finely to split one narrative
   passage into discrete observations, not a detection failure.
2. **UNH-Q1: new Public Responsibility Committee, Lead Independent
   Director, new independent director.** Baseline's Q1 UNH output has no
   governance-structure item at all, despite covering the same document
   thoroughly (Alegeus, Optum UK, buyback, segment realignment).
   Most likely explanation: **baseline's implicit "most important"
   filter deprioritized a comparatively low-dollar governance detail**
   relative to the M&A/divestiture/capital items it did choose to
   report — a real framing effect, not evidence baseline structurally
   cannot detect governance changes.
3. **HON-Q4: Solstice Advanced Materials spin-off completion.** Baseline's
   Q4 HON output covers the *pending* Aerospace separation and its
   *acceleration* but omits the *already-completed* (Oct 30, 2025)
   Solstice spin-off. Most likely explanation: **baseline's forward-
   looking framing ("investigate further") plausibly deprioritizes an
   already-settled historical fact relative to still-unfolding ones** —
   a real, structurally interesting asymmetry that favors structured for
   backward-looking completed transitions specifically.
4. **TRV-Q1: "war with Iran" newly named as a specific geopolitical risk
   factor.** This requires noticing a single new phrase inside a long,
   largely-boilerplate forward-looking-statements section — exactly the
   kind of text a broader, faster reading is most likely to skim past.
   Most likely explanation: **the narrower structured framing drove more
   deliberate, sentence-level scrutiny of low-salience text**, a genuine
   detection advantage for this specific case, not an adjudication
   artifact.

None of the four look like an adjudication or matching error on
inspection — they represent three different, real mechanisms (framing/
salience effects, granularity choice) rather than one dominant cause.

## 8. Precision tradeoff

Replication 1: structured 30/30 (100%) genuinely new; baseline 48/89
(54%) genuinely new. Given §5's finding that 14 of 23 baseline-only
"genuinely new" misses are financial-statement items with the *same
underlying shape* as ordinary metric movement (a dollar magnitude with
direction) — just larger or rarer than routine quarterly figures —
**broadening structured's actual scope to reach all 23 misses would very
likely blur the boundary against the 41 ordinary metric-movement items
baseline correctly does *not* count as genuinely new.** The difference
between "a $690M impairment is worth flagging" and "a 3% EPS decline is
worth flagging" is a matter of materiality threshold, not of kind — and
materiality thresholds are exactly the kind of boundary precision
degrades fastest around.

Narrowly targeting only the clinical/organizational categorical-
transition residual (§4's 6–7 cases) does not structurally overlap with
continuous metric deltas and looks safer on paper, but the boundary
between "a categorical status change" and "a metric trend crossing a
threshold" is not always clean in practice (§4, point 6), and this run
provides no evidence bounding that risk. Consistent with the requesting
task's own framing: **false negatives on a handful of clinical/
organizational edge cases plausibly cost less than materially eroding
the 100% precision structured currently demonstrates on this corpus.**

## 9. Final conclusion

### OUTCOME 4 — MIXED

Several distinct, individually-coherent mechanisms explain the 23
misses, and no single mechanism dominates: 8 (35%) are not genuinely
open-world at all (D — the adjudicator's own judgment was more permissive
than the engine's existing `ChangeFamily` vocabulary supports); 7 (30%)
belong in Change Discovery's closed-world coverage, which simply does
not yet track these companies' financial-statement metrics (C); 6 (26%)
are plain extraction inconsistency against the *already-sufficient*
frozen methodology, proven by direct within-run sibling evidence (A);
only 1 (4%) is a genuinely novel, hard-to-classify pattern (B), and 1
(4%) is left honestly unresolved (F). `STATE_TRANSITION` was evaluated
and rejected as a unifying explanation (§4) — it would explain the A/B
cluster only, not the dominant C/D clusters, and adopting it now would
overstate what it actually fixes.

**Recommended next action:** investigate the extraction-consistency
question the A cluster demonstrates (6 cases, with direct within-run
sibling evidence: AMG 193 vs. bemarituzumab/AMG 329/blinatumomab; the
HONA-ticker milestone vs. the Solstice leadership announcement; TAVNEOS's
regulatory-status sequence vs. the OTTAVA submission) — why did the same
extractor, given materially similar facts, capture some and miss others
within the same run? This is the highest-value, best-evidenced,
narrowest cluster to pursue next, per the task's own instruction not to
create a catch-all type or jump straight to a new taxonomy. No new
discovery class, methodology RFC, or prompt change is proposed here.

## 10. Scope confirmation

No production code, structured prompt, baseline prompt,
`OpenWorldDiscoveryLead`, `ChangeCandidate`, corpus content, or
Replication 1 result was modified to produce this document. All 23
original adjudicator judgments are reproduced exactly as frozen; none
were altered.
