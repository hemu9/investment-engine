# Live Metric Period-Semantics Review

Status: **DESIGN / CORRECTNESS REVIEW ONLY. No production code changed.**

Scope: the period-semantics defect exposed by the real MRK validation in
`docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`'s follow-up validation (commit
`dc3593e`, branch `expectations-gap/live-data-review`). Covers
`point_in_time/market_data.py`, `point_in_time/metrics.py`
(`MetricObservation`), `expectations/reverse_dcf.py`
(`ReverseDCFEngine`), and `change_discovery/discovery_engine.py`
(`ChangeDiscoveryEngine`). Also separately reviews SEC `ACCEPTANCE-DATETIME`
timezone handling per the task's explicit request.

---

## 0. Inspection of existing implementation

**`ReverseDCFEngine` (`expectations/reverse_dcf.py`)**: the model is

```text
revenue_t = base_revenue * (1 + revenue_growth) ** t   for t = 1..forecast_years
fcf_t     = revenue_t * fcf_margin
PV(FCF)   = sum_t fcf_t / (1 + discount_rate) ** t
terminal  = fcf_N * (1 + terminal_growth) / (discount_rate - terminal_growth)
equity    = PV(FCF) + PV(terminal) - net_debt
```

`base_revenue` is resolved from the caller-configurable `revenue_metric_id`
(default `"REVENUE"`) via `_resolve_latest_metric_fact()` — a single scalar,
with no unit/period metadata attached anywhere in the resolution path.

**`docs/PHASE_4_CHECKPOINT.md`** (the module's own design-of-record,
predating this session) already answers what `base_revenue` is supposed to
be, in two places:

- §1.2 input table: `base_revenue` | "**currency, most recent annual**" |
  Phase 1 `MetricObservationRepository` (FACT only)...
- §1.10 (limitations): "**Only annual periods are modeled** (`forecast_years`
  is a plain integer count of equal-length periods) — no quarterly/
  sub-annual granularity."

So this is not an open methodology question this review is inventing an
answer to — it is an already-documented contract that the live-data
producer and the MRK validation script both silently violated.

**`MetricObservation` (`point_in_time/metrics.py`)**: carries exactly one
temporal "what period" field, `effective_at: dt.datetime` — a single
instant. There is no field recording a period's `start`, its length, or
whether it is an instant-in-time fact (a balance-sheet item) or the
endpoint of some duration (a revenue figure). `effective_at` is
overloaded to mean both at once, depending on the metric.

**`point_in_time/market_data.py`**: `_period_effective_at(end)` derives
`effective_at` from the XBRL fact's `end` field **only**:

```python
def _period_effective_at(end_date_str: str) -> dt.datetime:
    year, month, day = (int(p) for p in end_date_str.split("-"))
    return dt.datetime(year, month, day, tzinfo=dt.timezone.utc)
```

`start` is read but used only cosmetically, to disambiguate
`observation_id` strings (`f"...{fact.get('start') or 'INSTANT'}-{end}"`);
it never affects `effective_at`, never affects which `metric_id` a fact is
stored under, and is discarded once the `MetricObservation` is constructed.
A now-dead helper, `_duration_key()` (defined at line 197, returns
`(fact.get("start"), fact["end"])`), is never called anywhere in the
module — a leftover from an earlier point in this module's construction
where period-pair keying was apparently intended and then not carried
through to the actual fact-processing loop.

---

## 1. Q1 — Does ReverseDCF require annual/LTM revenue?

**Yes, explicitly.** `docs/PHASE_4_CHECKPOINT.md` §1.2/§1.10 (quoted above)
already document `base_revenue` as "most recent annual" and state "only
annual periods are modeled." `discount_rate`, `forecast_years`,
`fixed_terminal_growth` are all implicitly annual quantities under this
same contract (an annual WACC, a count of years, an annual long-run growth
rate) — the whole model is a single-frequency annual DCF, not a
frequency-parameterized one. There is no quarterly-DCF mode to opt into;
supplying a quarterly `base_revenue` is not "using a different but valid
convention," it is feeding the model an input it was never designed to
accept.

## 2. Q2 — Was the MRK 49.3% implied-growth result economically invalid?

**Yes.** The validation script fed MRK's real Q1 FY2026 `REVENUE` fact
($16,286,000,000 — one quarter) as `base_revenue`, when the documented
contract requires the most recent **annual** figure. MRK's real, actually
reported FY2025 annual revenue (10-K, accession `0000310158-26-000212`'s
sibling annual filing, filed 2026-02-24) is $65,011,000,000 — roughly 4x
the quarterly figure that was actually used.

Because the solver searches for whatever `revenue_growth` makes the
model's projected equity match the real $148.78 market price, an
artificially small `base_revenue` forces the solver to compensate with an
artificially large growth rate to reach the same target equity value. The
reported 49.3% "implied revenue growth" is a real, deterministic, honestly
-computed output of the model **given the input it was handed** — the
solver and `ReverseDCFEngine` did nothing wrong — but the input itself was
wrong, so the result does not represent anything about MRK's actual
market-implied growth expectation. **This number must be treated as
invalid and withdrawn; it is not evidence about MRK.** No change to
`ReverseDCFEngine` is implicated — this is entirely an ingestion-layer
error (wrong period of revenue supplied), exactly the class of bug
`docs/PHASE_4_CHECKPOINT.md` already anticipated when it wrote "currency-
unit consistency ... is entirely the caller's responsibility" — period
consistency turns out to need the identical warning and today has no
guard at all.

## 3. Q3 — What XBRL period information is currently discarded?

Per fact, the real XBRL response carries `start`, `end`, `val`, `accn`,
`fy` (fiscal year), `fp` (fiscal period: `FY`/`Q1`/`Q2`/`Q3`/`Q4`), `form`
(`10-K`/`10-Q`), `filed` (date only), and sometimes `frame` (a
standardized calendar-quarter/year label, e.g. `CY2026Q2`, present only
when the fact matches SEC's own standardized framing).

`metric_observations_from_xbrl_facts()` currently keeps only `val`,
`accn`, and `end` (`start` only for the observation_id string, never
semantically). **`fy`, `fp`, `form`, and `frame` are all discarded
entirely** — none of them ever reach the stored `MetricObservation`, and
none of them are consulted when computing `effective_at`.

This matters concretely: a real check against MRK's own two most recent
10-Qs shows `fp` is *not* by itself sufficient to distinguish quarter-only
from YTD — MRK's Q2 filing (accession `0000310158-26-000212`) tags **both**
its quarter-only fact (`start=2026-04-01`, `end=2026-06-30`, `val=$16.607B`)
**and** its YTD fact (`start=2026-01-01`, `end=2026-06-30`, `val=$32.893B`)
with `fp="Q2"`. The one field that *does* reliably distinguish them in
this real data is `frame`: the quarter-only fact carries `frame="CY2026Q2"`;
the YTD fact carries no `frame` at all. `(start, end)` duration length
distinguishes both robustly and requires no reliance on filer-populated
metadata at all (see Q4).

## 4. Q4 — Minimum correct representation

Every XBRL fact `metric_observations_from_xbrl_facts()` processes falls
into exactly one of these, determinable **directly from `start`/`end`
already present on the fact, with no new data fetch**:

| Kind | Signature | Example (MRK) |
|---|---|---|
| `INSTANT` | no `start`; single `end` | NET_DEBT's components (debt, cash) |
| `DURATION_QUARTER` | `end - start` ≈ 89–92 days | Q2-only revenue, $16.607B |
| `DURATION_YTD_HALF` | `end - start` ≈ 180–183 days | H1 YTD revenue, $32.893B |
| `DURATION_YTD_THREE_QUARTER` | `end - start` ≈ 271–275 days | 9-month YTD revenue |
| `DURATION_ANNUAL` | `end - start` ≈ 364–366 days | FY2025 revenue, $65.011B |
| `DURATION_OTHER`/unclassifiable | any other span (stub periods from a mid-year IPO, spin-off, fiscal-year change, etc.) | — |

`INSTANT` facts (`NET_DEBT`'s three components) are **not** subject to
today's collision — each `end` date has exactly one legitimate
interpretation (the balance-sheet date itself), so no change is needed for
them.

`DURATION_*` facts are the entire problem: `REVENUE` and
`DILUTED_SHARES_OUTSTANDING` are both duration facts, and a filer's own
10-Q routinely reports **two** durations (quarter-only and YTD) ending on
the identical date. Any consumer keying purely on `effective_at` (both
`ReverseDCFEngine._resolve_latest_metric_fact` and
`ChangeDiscoveryEngine.evaluate`'s `periods` dict) cannot tell these apart
today.

`DURATION_OTHER` must remain unclassified/skipped — per the task's
"UNKNOWN/conflict rather than guessing" requirement, a span that doesn't
cleanly match one of the four buckets above (with, say, a ±5 day
tolerance) must never be forced into the nearest bucket; it is recorded as
skipped, an honest non-answer.

## 5. Q5 — Ingestion/normalization layer, or does `MetricObservation` need additive period semantics?

**This can be — and should be — solved entirely in the ingestion/
normalization layer, with no schema change and no change to either
consuming engine.** Reasoning:

- `metric_id` is already an opaque, caller-configurable string everywhere
  it is used. `ReverseDCFAssumptions.revenue_metric_id` (default
  `"REVENUE"`) and `ChangeDiscoveryEngine.evaluate(metric_id=...)` both
  already let a caller point at whichever series they mean — this
  indirection was already built, just unused for this purpose.
- The fix is: **the XBRL producer must route facts of different period
  kinds to different `metric_id`s**, rather than collapsing them onto one
  `metric_id="REVENUE"` distinguished only by `effective_at`. E.g. reserve
  `"REVENUE"` for `DURATION_ANNUAL` facts only (matching
  `ReverseDCFAssumptions`'s existing default exactly — zero config change
  needed downstream), and introduce a second series (e.g.
  `"REVENUE_QUARTERLY"`) for `DURATION_QUARTER` facts, for
  `ChangeDiscoveryEngine` callers who want quarter-over-quarter
  comparisons. `DURATION_YTD_*` facts are the ones that are neither — they
  are skipped (not stored under either series) rather than guessed into
  one.
- This requires zero change to `MetricObservation`, zero change to
  `ReverseDCFEngine`, and zero change to `ChangeDiscoveryEngine` — both
  already resolve "the latest observation for a given `metric_id`"
  correctly once each `metric_id` refers to a single, internally
  consistent period kind.

**Caveat, not a blocker:** encoding period-kind into a `metric_id` naming
convention (`"REVENUE"` vs `"REVENUE_QUARTERLY"`) is an implicit, string-
level convention rather than an explicit, typed schema property — a future
producer or consumer has to *know* the convention exists rather than being
able to read it off the record. An additive, optional field on
`MetricObservation` (e.g. a `period_kind: Optional[PeriodKind] = None`,
defaulted `None` for every existing observation, so no existing record or
test is invalidated) would make this self-documenting and let a consumer
assert "give me only DURATION_ANNUAL facts" directly rather than by
metric_id-string convention. This review recommends treating that as a
**separate, optional follow-up enhancement** — not required to fix the two
concrete bugs in front of us, and a real (if small) schema-evolution
decision that deserves its own explicit sign-off rather than being bundled
into a bug fix.

## 6. Q6 — Correct deterministic way to supply an annual revenue base

**Prefer the most recently reported, directly-tagged `DURATION_ANNUAL`
fact — no derivation, no TTM, no new methodology.** For MRK today, that is
the real FY2025 10-K figure, $65,011,000,000 (filed 2026-02-24) — a FACT,
sourced from one filing, zero new logic beyond the period-kind
classification in Q4/Q5. This is the smallest correct fix and is what
`docs/PHASE_4_CHECKPOINT.md`'s own "most recent annual" language already
calls for.

**Do not** blindly multiply the latest quarter by four (the task's own
explicit prohibition) — this would fabricate a number no filing ever
asserted, is not a "deterministic transform" over evidence in
`CLAUDE.md`'s sense (it does not reproduce any real reported quantity, it
extrapolates one), and would silently understate/overstate seasonal
businesses.

**If freshness matters enough to justify a TTM** (MRK's FY2025 figure is
already ~7 months stale relative to the most recent quarter as of this
review): a real, reproducible, disclosed TTM construction exists and does
not require inventing new evidence —

```text
TTM_revenue = FY_annual_revenue
              - prior_year_YTD_same_period_revenue
              + current_year_YTD_same_period_revenue
```

For MRK: `65,011M − 31,335M (H1 2025 YTD) + 32,893M (H1 2026 YTD) = 66,569M`.
Every one of the three inputs is a real, already-available FACT (the same
kind of duration fact this review already classifies in Q4); the formula
is fixed and disclosed. This would be produced as a **`DERIVED`**
`MetricObservation` — exactly the same pattern this session already
established for `NET_DEBT` (`dc3593e`) — with `derivation.formula`
literally recording the formula above and `input_observation_ids`
referencing the three real FACT inputs.

This review does **not** recommend building TTM now: it is a genuine
methodology decision (it changes what "the most recent annual revenue"
operationally means, from "the last filed fiscal year" to "a rolling
window") and per `CLAUDE.md`'s change-control rule ("do not alter
investment methodology simply to make implementation easier... propose the
modification and rationale first") it should be proposed and approved on
its own, separately from the minimal bug fix in Q5/Q6's first paragraph.

## 7. Q7 — Can closed-world Change Discovery still compare like-for-like periods?

Yes, via the same Q5 fix, with no engine change. Two distinct risks were
present, of different severity:

1. **Same-`effective_at` collision** (the concretely observed MRK bug):
   `ChangeDiscoveryEngine.evaluate()` groups facts into a `periods` dict
   keyed by `effective_at` (`discovery_engine.py`, "Gather FACT-only
   history"). A quarter-only and YTD fact sharing an `end` date land in
   the same bucket, disagree in value, and `_values_conflict()` correctly
   returns `ComparabilityStatus.CONFLICTING_EVIDENCE` — this **fails
   safe**, not silently wrong, but it means Change Discovery is currently
   unable to ever evaluate a metric/company/period combination this
   arises for, which is a real (if conservative) capability loss.
2. **Cross-period-kind comparison** (a broader, not-yet-observed risk):
   even where two facts do *not* collide on `effective_at` (e.g. a
   `DURATION_ANNUAL` fact from one filing and a `DURATION_QUARTER` fact
   from another, ending on different dates), nothing today stops
   `ChangeDiscoveryEngine` from treating them as adjacent, comparable
   "periods" — there is no period-kind field to check compatibility
   against, only `_group_definition`'s metric-*definition* consistency
   check (a different concept: it checks the metric's reporting
   definition, e.g. units/scope, never its period length). Comparing a
   full year against a single quarter would silently produce a nonsense
   magnitude (a huge apparent "decline" or "surge" that is purely a
   period-length artifact) — this has not yet been observed only because
   no real Change Discovery run against live XBRL data has occurred yet
   (per `docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`'s own root-cause
   finding).

The Q5 fix (routing `DURATION_ANNUAL` and `DURATION_QUARTER` facts to
separate `metric_id`s at ingestion time) closes **both**: a caller
evaluating `metric_id="REVENUE_QUARTERLY"` only ever sees quarter-only
facts, and a caller evaluating `metric_id="REVENUE"` only ever sees annual
facts — `ChangeDiscoveryEngine`'s existing period-bucketing logic then
naturally only ever compares periods of the same kind, without needing to
know that "kind" is a concept at all.

## 8. Q8 — Migration / backward-compatibility consequences

- **`ReverseDCFEngine`, `ChangeDiscoveryEngine`, `MetricObservation`:**
  unaffected — no schema or engine code changes are proposed as required.
- **Existing `tests/expectations/*.py`, `tests/change_discovery/*.py`:**
  unaffected. Every existing fixture hand-builds a single, internally
  consistent revenue series (one observation per real-world period, never
  two different-length durations sharing an `end`), so none of them
  exercise the collision this review addresses, and none assume anything
  about `metric_id` naming beyond the existing configurable default.
- **`tests/point_in_time/test_market_data.py` (this session's own new
  tests, `18913b1`/`dc3593e`, not yet merged to `master`):** **will** need
  updating once the Q5 fix is implemented. Its own `REAL_REVENUES_RESPONSE`
  fixture (a real, trimmed AAPL response) contains one `DURATION_ANNUAL`-
  shaped fact (`2015-09-27`→`2016-09-24`, ~363 days) and one
  `DURATION_QUARTER`-shaped fact (`2016-09-25`→`2016-12-31`, ~97 days).
  `test_real_revenue_response_produces_valid_metric_observations` currently
  asserts both land under `metric_id="REVENUE"` (`len(revenue_obs) == 2`)
  — under the Q5 fix, they would route to two different `metric_id`s, so
  this and the PIT/provenance test built on the same fixture need their
  assertions updated (not their intent).
- **`tests/point_in_time/test_market_data_integration.py`'s** synthetic
  `"LIVECO"` fixtures use a single annual-shaped REVENUE fact per company
  already (their `start`/`end` already span a full year) — no change
  needed there, but worth confirming explicitly during implementation.
- **The real MRK validation numbers already reported** (this task's own
  prior turn): the `49.3%` implied-growth figure must be treated as
  withdrawn/invalid per Q2. No artifact needs correcting since nothing was
  merged or persisted — it exists only in this conversation's prior
  report.
- **No existing stored/persisted data exists anywhere** for any live
  company (confirmed originally in `EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`;
  nothing has changed that): there is no historical data to migrate or
  re-key.

## 9. SEC `ACCEPTANCE-DATETIME` timezone — separate review

**Conclusion: no bug. Leave the fixed `-05:00` offset unchanged.**

`fetch_filing_accepted_at()` currently applies a fixed `dt.timezone(dt.timedelta(hours=-5))`
to every parsed `<ACCEPTANCE-DATETIME>` value, year-round, regardless of
whether the calendar date falls in Daylight Saving Time. A naive read of
this looks like a bug for any acceptance during roughly mid-March to
early November (when real Eastern local clock time is EDT, `-04:00`).

Independent verification (SEC's own EDGAR Public Dissemination Technical
Specification, corroborated across multiple searches) shows SEC
**explicitly and consistently documents this specific header field as
"EST"** — a fixed label, not the DST-aware "Eastern Time." This is a
distinct convention from SEC's newer, separate data products (e.g. the
EDGAR filing Atom/RSS feed's `updated` element, which independent sources
show *does* carry a real DST-aware offset, e.g. `-04:00` for an August
date) — those are a different field on a different endpoint, not the raw
`<ACCEPTANCE-DATETIME>` header this codebase parses. The raw header field
this code actually reads has its own, older, historically fixed-EST
convention, independent of the newer feed's convention.

I was unable to extract verbatim text from the underlying SEC PDF
specification directly (binary/compressed PDF stream, no local PDF text
extractor available in this environment), so this rests on corroborated
secondary confirmation of SEC's own spec language rather than a directly
quoted primary source in this document — flagged for transparency, not as
a reason to doubt the conclusion, which was consistent and specific (not
a generic "Eastern Time" claim) across independent searches.

Given this, the fixed `-05:00` offset is **correct for the field this
code actually parses**, and changing it to a DST-aware conversion would
introduce a real bug (shifting every acceptance timestamp that happens to
fall in EDT months by a genuine, incorrect hour) rather than fix one. No
change proposed.

---

## 10. Summary answers

1. **Yes** — `docs/PHASE_4_CHECKPOINT.md` already documents `base_revenue`
   as "most recent annual"; "only annual periods are modeled."
2. **Yes, the MRK 49.3% result is economically invalid** and must be
   withdrawn — a real quarterly figure ($16.286B) was fed where an annual
   figure (~$65.011B) was required; `ReverseDCFEngine` computed an honest
   answer to the wrong question.
3. **Discarded:** `fy`, `fp`, `form`, `frame` — none reach the stored
   `MetricObservation`; `start` is stored only cosmetically (inside the
   `observation_id` string), never used to compute `effective_at` or
   choose a `metric_id`.
4. **Minimum representation:** `INSTANT` / `DURATION_QUARTER` /
   `DURATION_YTD_HALF` / `DURATION_YTD_THREE_QUARTER` / `DURATION_ANNUAL` /
   `DURATION_OTHER` (unclassifiable, always skipped) — fully derivable
   from each fact's own already-present `start`/`end`.
5. **Ingestion/normalization layer, not `MetricObservation` itself** — the
   minimal fix routes different period kinds to different, already-
   configurable `metric_id`s. An additive `period_kind` field on
   `MetricObservation` is a reasonable future enhancement for
   self-documentation, not required to fix either concrete bug, and
   deserves separate sign-off as its own small schema decision.
6. **Prefer the most recently reported `DURATION_ANNUAL` FACT directly**
   (MRK: FY2025, $65.011B) — no derivation needed for the minimal fix. A
   disclosed, reproducible TTM roll-forward formula exists
   (`FY − prior-year YTD + current-year YTD`) if freshness is later judged
   to matter enough to justify it as `DERIVED`, but that is a distinct
   methodology decision requiring its own approval, not bundled here.
   Never multiply a quarter by four.
7. **Unaffected by the fix, in fact fixed by it**: the same period-kind
   routing gives `ChangeDiscoveryEngine` clean, single-period-kind series
   to compare, closing both the observed same-`effective_at` collision and
   the broader (not yet observed) cross-period-kind comparison risk — with
   no change to `discovery_engine.py` itself.
8. **Migration impact:** none for `ReverseDCFEngine`/`ChangeDiscoveryEngine`/
   `MetricObservation`/existing hand-built test fixtures. This session's
   own new `tests/point_in_time/test_market_data.py` (real AAPL fixture,
   not yet merged to master) will need its REVENUE assertions updated once
   implemented, since its fixture spans exactly one annual and one
   quarterly fact today assumed to collapse onto one `metric_id`. The
   prior MRK validation's `49.3%` figure is withdrawn, not migrated (never
   persisted).
9. **SEC timestamp conclusion: no bug.** The fixed `-05:00` offset
   correctly matches SEC's own documented "EST" (not DST-aware) convention
   for the specific `<ACCEPTANCE-DATETIME>` header field this code parses.
   Left unchanged.

No schema change, no `ReverseDCFEngine` change, and no `ChangeDiscoveryEngine`
change is required. The smallest correct implementation slice is entirely
inside `point_in_time/market_data.py`: classify each duration fact's
period kind from `(start, end)`, route `DURATION_ANNUAL` facts to
`"REVENUE"` (matching `ReverseDCFAssumptions`'s existing default exactly)
and `DURATION_QUARTER` facts to a new `"REVENUE_QUARTERLY"` series, skip
`DURATION_OTHER`/YTD spans rather than guess, and update the two affected
existing tests in `tests/point_in_time/test_market_data.py` accordingly.

STOP before implementation, per instruction.
