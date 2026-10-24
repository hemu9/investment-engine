# S0 Decision Request — corrected handoff (2026-10-08)

**Status:** Decision request. Documentation only.
- It changes no methodology, temporal invariant, schema, adoption date or historical record.
- It authorizes nothing beyond what D1–D18 and U1–U9 already authorize. S1–S8 stay gated.
- Every recommendation below is an owner decision.
- **Later bounded decisions (pointer, incorporated 2026-10-24 UTC):** Q2, Q4 and Q5 have since been resolved for implied-vs-underwritten comparisons, to a bounded extent. See [§10](#q2-q4-and-q5--bounded-resolutions-for-comparisons-pointer-recorded-2026-10-24-utc) and [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc). The request below is preserved as written.

**Why it exists.** An owner review of the 2026-10-08 handoff found five recommendations that do not hold:
- the S0b-3 representation;
- the K12 threshold;
- the claim that setting K12 enables TTM;
- the K10 growth-only workaround;
- the v2.5 effective date.

This document re-verifies each against the code and canonical text, and supersedes the statements listed in §8.

**Reading done for it.**
- `docs/ENGINE_SPEC.md` in full. It is identical on `origin/master`, `3b4777f`.
- `AGENTS.md` and `CLAUDE.md`.
- `docs/IMPLEMENTATION_PLAN.md` §10, on `master` and on PR #14.
- `docs/METHODOLOGY_VERSIONS_DESIGN.md`.
- The quality-first RFC and audit (PR #13).
- The decision text of D1, U5, U6 and U8.

**Code inspected.**
- `point_in_time/temporal.py`, `point_in_time/metrics.py` and `point_in_time/market_data.py`;
- `expectations/reverse_dcf.py`, on `data/s0b-6-ttm-revenue-construction` at `d0e68ba` (all line references below are to that commit);
- `expectations/expectations_gap.py`;
- `point_in_time/identity.py`.

## 0. Decisions at a glance

| # | Decision | Recommendation | What it unblocks |
|---|---|---|---|
| Q1 | Restatement continuity (U8, PR #18) | **Option D** (preserve conflicts) now, plus an authorized read-only incidence measurement. Option C (§1.4) only if the measurement shows continuity is needed. | S0b-3 closes as "conflicts preserved", with no code. Option C would need a schema approval and its own slice. |
| Q2 | K12 share-proxy diagnostic | Define the diagnostic's rules (§2.2) **before** any threshold. Withdraw the cover-page-divergence proposal. | A later threshold proposal, then U6's suitability rule |
| Q3 | TTM consumption (PR #19) | Keep TTM valuation disabled. Treat enabling it as its own reviewed slice with the §3 checklist, never as a threshold change. | Nothing now. It records the full enablement path. |
| Q4 | K10 enterprise/equity basis | Approve the basis correction in §4: an unlevered margin, an enterprise rate, and a documented conversion. No growth-only workaround. | A correctly specified reverse DCF and any implied-vs-underwritten comparison (S2) |
| Q5 | K11 SBC comparability | Choose one consistent SBC treatment for both models. Define "material" only with justification (§5). | Implied-vs-underwritten comparability (S2) |
| Q6 | v2.5 effective date (PR #20) | Effective upon **completed canonical incorporation**, i.e. the merge of #20. Oct 8 stays the approval date. | Merging #20 with a consistent `methodology_versions` ledger |
| Q7 | Documentation reconciliation | Corrections in §7. `CLAUDE.md` and `AGENTS.md` are the owner's to edit. | Consistent governance documents after #14 and #20 merge |

**Next bounded authorized slice:** S0b-7, freshness disclosure (§9). Scope is unchanged, with no refusal threshold.

## 1. Restatement continuity (U8) — PR #18

### 1.1 Verified facts

- **The representation conflict.** Linking an original fact and its amendment through one `claim_id` makes `OPERATIONAL_REPLAY_AS_OF` raise `AmbiguousRevisionError` whenever both are recorded in one run, which is every first-time backfill. `RESEARCH_AS_OF` behaves correctly. This was demonstrated on current code.
- **Option A's reach is global.** Its tie-break would live in `_pick_unambiguous_winner` (`point_in_time/temporal.py:79`). That function serves every repository built on `resolve_current_per_key` or `resolve_current_state_per_key`:
  - documents, in memory and JSONL;
  - metrics;
  - prices;
  - research claims and validation;
  - universe snapshots;
  - corporate actions;
  - evidence lineage.

  "Amendments only" limits which metric lineages would be linked, not where the tie-break applies. It would also reverse the Phase 1 decision pinned by `tests/point_in_time/test_equal_timestamp_ambiguity.py` (`ReportedScenarioTests`, `test_operational_replay_raises_ambiguous_revision_*`), whose case is a document, not a metric.
- **The proposed evidence rule does not establish U8.** The SEC companyconcept API gives each fact `accn`, `form`, `fy`, `fp`, `filed`, `frame`, period, value and unit, for non-dimensional facts only. It carries no `decimals`, and only a current `entityName`.

| U8 requirement | What the rule used | Established? |
|---|---|---|
| Same issuer **and legal entity** | Equal CIK | **No.** A CIK identifies the filer. A filer can carry another entity's statements (the SAFX S-4), and nothing per fact identifies the legal entity. |
| Normalized concept | Equal us-gaap element name | Partly. A definition can change across taxonomy years, and that is not checked. |
| Period | Equal `start` / `end` | Yes |
| Unit | Equal unit key | Partly. Precision (`decimals`) is absent, so a rounding difference can look like a restatement. |
| Reporting dimensions | Non-dimensional by construction | Yes |
| **Accounting basis** | Nothing | **No.** An amendment form says something was amended, not that the basis was unchanged. |
| Source claim identity | Equal `fy` / `fp` | Weak. These are the filing's own focus fields, with known data-quality errors, and they identify a report, not a claim. |
| Defensible evidence of amendment | A `/A` form, filed later | Partly. It does not say which filing it amends, or whether it restates financial statements at all. |

### 1.2 Recommendation

**Option D.** Every claim stays independent, and conflicts remain visible as `CONFLICTING_EVIDENCE` / `VALUE_CONFLICT`. This is U8's own default: "preserve conflicting claims when their relationship cannot be established". No temporal invariant changes.

### 1.3 Incidence measurement (requires authorization)

A read-only measurement over a preregistered sample of development-universe filers, never VALIDATION or reserve evidence. For REVENUE, the diluted-share and debt-component concepts, count the `(concept, period, unit)` groups that carry more than one distinct value across filings. Split the counts by:
- an amendment of the same report;
- a later comparative column;
- a non-periodic source;
- whether the group touches a latest annual period, or a 10-Q's comparative year-end balance sheet used by `NET_DEBT`.

### 1.4 Option C supersession contract (only if Q1's measurement shows continuity is needed)

This is a **new persisted schema** (D17) and needs explicit approval. It leaves `temporal.py` unchanged.

```text
MetricClaimSupersession  (append-only; permanent id)
  supersession_id
  superseded_observation_id     existing FACT observation
  superseding_observation_id    existing FACT observation: same metric_id, company_id,
                                effective_at, period start, unit; category FACT
  evidence_document_ids         the documents establishing amendment or restatement
  u8_checks                     one typed result per U8 requirement, each ESTABLISHED
                                with an evidence reference; anything else -> the record
                                cannot be constructed
  rule_id, rule_version, methodology_version
  publicly_available_at         max(superseding observation, evidence documents)  -> RESEARCH_AS_OF
  ingested_at, recorded_at      when the engine recorded the assertion             -> OPERATIONAL_REPLAY_AS_OF
```

**Semantics:**
- Every observation keeps its own claim lineage, and `resolve_current_per_key` is unchanged.
- A supersession record is visible under mode M at time T iff `timestamp_for_mode(record, M) ≤ T`. This reuses the single existing rule.
- A metric query under mode M at T returns the visible claims, minus every claim superseded by a record that is visible under the **same** mode at T.
- For `OPERATIONAL_REPLAY_AS_OF`, the record's `recorded_at` must be at least the superseding observation's own.
- **Research view.** At a T before the amendment was public, the original is shown. There is no look-ahead.
- **Operational view.** It reflects when the engine itself recorded the supersession, so the two semantics stay distinct.
- **Backfill.** It produces no tie, because no lineage holds two versions.
- **Conflicts.** Two records superseding one observation differently, a chain disagreement or a cycle all leave every affected claim visible. The result is a preserved conflict, never latest-wins.
- **Derived values.** `NET_DEBT` or `REVENUE_TTM` built from a superseded input must be re-derived from the superseding input and superseded explicitly. A derived value is never left silently stale.
- **Retraction** needs its own append-only record type. That is an open design detail.
- **Scope.** The filter applies inside the metric repository's two query methods, so every consumer is consistent. `get(observation_id)` stays atemporal.

**Tests:**
- no look-ahead;
- the research and operational views diverge correctly;
- a batch backfill does not raise;
- conflicting supersessions stay preserved conflicts;
- derived values propagate;
- idempotency;
- the SAFX shape is refused.

### 1.5 Open questions

- Whether evidence beyond the companyconcept API may be used:
  - the full XBRL instance's `dei:AmendmentFlag` / `AmendmentDescription`;
  - `dei:DocumentFinStmtErrorCorrectionFlag`;
  - `RestatementAxis` facts.
- Which source establishes legal-entity identity.

## 2. K12 — the share-proxy diagnostic

### 2.1 Verified facts

- **What is ingested** (on the S0b stack, PR #15 onward): only weighted-average **diluted** shares, annual and quarterly (`us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`).
- **What is not ingested:**
  - the basic weighted average;
  - the period-end `us-gaap:CommonStockSharesOutstanding`;
  - dilutive-increment concepts.
- **The cover-page count** (`dei:EntityCommonStockSharesOutstanding`) left the diluted family in S0b-1, and on that stack it is no longer fetched. On `master` it is still, wrongly, a diluted-share concept: the defect S0b-1 fixes.
- **Splits are not represented.** `CorporateActionType` has no split type (`point_in_time/identity.py:78`), and §81.2's split-factor `corporate_actions` are unimplemented.
- **The comparison the RFC and §83.14 proposed is unsound:** a weighted-average diluted count against a later basic cover-page count. It mixes timing (a period average against a later instant) with dilution (diluted against basic). A divergence threshold on it would measure neither.

### 2.2 Rules to define before any threshold

| Rule | What must be defined |
|---|---|
| Share class | Which classes are counted, how they aggregate, and their economic equivalence (conversion ratios). An undefined multi-class case → `UNKNOWN`. |
| Splits | Splits, reverse splits and stock dividends are adjusted only with a recorded split factor, or compared within one split-consistent presentation. Otherwise → `UNKNOWN`. |
| Dates | Compare like dates: the averaging period against the period-end count at the same balance-sheet date. Time elapsed since the period end is disclosed separately. A later count is never treated as the period's count. |
| Dilution reconciliation | Basic weighted average against basic instant, for timing drift. The dilutive increment (diluted − basic weighted average) is its own item. Anti-dilution in loss periods (diluted = basic) is flagged. |
| Missing data | Any missing input → `UNKNOWN`, never `SUITABLE` |
| Point in time | Every input must be public by the evaluation time (`RESEARCH_AS_OF`) |

**A small difference must not establish suitability.** Effects can offset each other (buybacks against issuance; timing against dilution). The diagnostic can only show `UNSUITABLE` or `UNKNOWN`, unless every rule is positively satisfied. A threshold proposal comes after these rules are approved, and needs data (S0d) to test it.

## 3. TTM consumption — everything needed (PR #19)

Setting a K12 threshold is **necessary but not sufficient**. Verified on `d0e68ba`:

1. **Revenue resolution is FACT-only** (`reverse_dcf.py:567`, `:825`; documented at `:43`). A DERIVED `REVENUE_TTM` is invisible and comes back as missing input. The S0b-6 guard (`:813`) changes only the stated reason.
2. **The snapshot anchor is FACT-only** (`duration_latest`, `:839`). TTM revenue cannot set or join the anchor.
3. **Accepting DERIVED TTM revenue changes the documented category-trust boundary** ("revenue and diluted_shares resolve FACT observations only"). It needs explicit scoping to the TTM metric alone, in both resolution and the anchor. Annual `REVENUE` stays FACT-only.
4. **The quarterly share pairing is not enforced.** `diluted_shares_metric_id` is free configuration. The exact-date anchor catches a mismatched date, not a mismatched share basis on the same date. TTM requires `DILUTED_SHARES_OUTSTANDING_QUARTERLY` for the same quarter-end. Q4 has no TTM; the annual path applies.
5. **Same-date net debt** is resolved at the anchor (`:864`). It needs a complete debt representation in the 10-Q balance sheet (S0b-5), and 10-Q coverage is unmeasured.
6. **Label.** The stored `assumptions` record has the metric ids (`:1113`), but no explicit denominator-basis label. Whether that meets U6's "separately labelled" is an owner question. An explicit field would be a schema addition (D17).
7. **Suitability.** It needs the Q2 rules plus an owner threshold, applied before solving.
8. **The guard** must be replaced by the approved check, with tests:
   - a coherent TTM snapshot solves;
   - annual `REVENUE` stays FACT-only;
   - a mismatched pairing is refused;
   - the label is present;
   - each suitability outcome.

## 4. K10 — the enterprise/equity basis correction (prepared for approval; expectations methodology, §77)

### 4.1 Verified facts

- **The model** computes `equity = PV(revenue × fcf_margin) + PV(terminal) − net_debt` (`reverse_dcf.py:27`). That is enterprise-basis, coherent only for an unlevered margin and an enterprise-level rate.
- **Neither basis is defined anywhere.** Neither the docstring nor `ReverseDCFAssumptions` (`:253`) defines what basis `fixed_fcf_margin` or `discount_rate` is on.
- **Stored gaps record the numbers with no basis**, so every existing gap's basis is unknown.
- **D3's FCF is levered.** OCF − capex is post-interest under US GAAP.

### 4.2 Proposed correction

1. **Reverse DCF inputs.**
   - `fcf_margin` = free cash flow to the firm (unlevered) ÷ revenue.
   - `discount_rate` = an enterprise-level (WACC-type) rate.
   - Both are labelled assumptions with sensitivity.
   - The bridge from enterprise to equity value is net debt at the snapshot date. Other claims (preferred stock, minority interest) are an open item.
2. **Documented conversion.** A margin derived from filing data needs a conversion record:

   ```text
   FCFF = (OCF − capex) + interest paid × (1 − stated tax rate)
   ```

   It names its tax-rate choice. Without the record, the evaluation is refused or labelled basis-unknown (owner's choice).
   - *Amendment for comparisons (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-2 and AC-9, [accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) §20.1):* the only permitted conversion of filing data is C4 (accounting RFC §6.3). This formula is its special case with `Acq = I_r = SBC_c = 0`, not a general rule. A comparison whose basis cannot be shown is `NOT_COMPARABLE` (O-2); it is not labelled basis-unknown.
3. **No growth-only workaround.** Margins are compared only through that conversion. A growth-only comparison is **not** a substitute: the implied growth depends on the margin and rate inputs, so misspecified inputs bias it too.
   - *Amendment (incorporated 2026-10-24 UTC; approved 2026-10-22 as AC-8, accounting RFC §11, consequential edit 4):* the sentence "Margins are compared only through that conversion" is withdrawn. The rest of item 3 is consistent with the approved contract.
4. **Forward underwriting** stays equity-basis throughout, as P2 already specifies.
5. **Historical gaps** keep their stored values, read as basis-unknown. Nothing is rewritten.

**Open questions:**
- the tax rate: statutory, effective or cash;
- interest paid vs interest expense;
- IFRS interest classification;
- other claims in the bridge;
- whether basis labels are added to stored gaps (a schema addition).

## 5. K11 — SBC comparability (unresolved items)

Verified:
- **Reverse DCF:** it divides by the current weighted-average diluted count, with no future dilution and no SBC term.
- **SBC in the margin:** whether SBC is in the margin depends on how the caller derived it; OCF adds SBC back.
- **Data:** SBC is not ingested (S0d).
- **Forward model:** it charges SBC through dilution (D3).

Unresolved, for the owner:

1. **One treatment per comparison.** The two choices are:
   - (i) SBC as an operating cost in the margin, with no dilution modelled;
   - (ii) a pre-SBC margin plus explicit future dilution in the share count.

   Both models must use the same treatment, or carry a documented conversion, never both treatments.
2. **Gross or net dilution.** Gross SBC dilution, or net of buybacks.
3. **"Material" is undefined.** Candidates:
   - SBC ÷ revenue;
   - SBC ÷ FCF;
   - net annual change in the share count;
   - the per-share value difference between treatments (i) and (ii).

   None is chosen, and an unjustified percentage is not acceptable.
4. **Disclosure is not comparability.** Disclosing an SBC ratio does not make the models comparable. Restricting to growth does not remove the dilution difference either: growth implied by a no-dilution model understates the firm-level growth needed to justify the price once dilution is counted.

## 6. v2.5 effective date — PR #20

### 6.1 Verified facts

- **D1:** "Adopt methodology_v2.5 once the RFC incorporates the changes in this instruction."
- **U5:** canonicalization goes in a separate draft PR that is never merged automatically.
- **The RFC header** (PR #13): "Until it merges, `ENGINE_SPEC.md` still names `methodology_v2.4` as active."
- **PR #14:** "Until that PR merges, `v2.4` remains the recorded active version and no `methodology_versions` row exists for `v2.5`."
- **PR #20's bootstrap row** instead says `effective_at` = 2026-10-08, `DATE_ONLY`.
- **Precedent cannot settle it.** `v2.2` (2026-09-17) and `v2.4` (approved 2026-09-23, incorporated by `9af7049` the same day) were approved and incorporated on the same date. `v2.5` is the first divergence.
- **There is no approval-date field.** The schema has none; the approval date lives in the RFC and the §64 text.

### 6.2 Recommendation

- `effective_at` = the date of completed canonical incorporation (the merge of #20), `DATE_ONLY`.
- That value is set at merge time, by the owner's decision.
- 2026-10-08 is preserved as the approval date.
- `recorded_at` = the actual bootstrap insertion time, which is the existing mechanism.

Nothing is changed now, and no historical row is rewritten. A literal reading of D1 (the RFC incorporated the changes on Oct 8) is possible, so this is the owner's call.

## 7. Documentation reconciliation (identified, not performed)

| Where | Issue | Correction | When |
|---|---|---|---|
| PR #14, `IMPLEMENTATION_PLAN.md` line 5 | "Pending: `v2.5` … until that PR merges" | Active since the #20 merge date (Q6) | After #20 merges |
| PR #14 §10.4 | Lists S0c and S0d under "NEXT (authorized)", but the RFC authorizes only S0a, S0b and canonicalization | Move them to "planned, not yet authorized". Add S0b-7. Update S0b-3 to blocked/Option D and S0b-4/5/6 to PRs #16/#17/#19, with TTM construction only. | Before #14 merges |
| PR #20 §83.14 (K10–K12) and the RFC (PR #13) K10–K12 rows and open items | Threshold framing; growth-only workaround; "material" undefined; "the same divergence rule is proposed for U6" | Replace with the Q2/Q4/Q5 outcomes | After those decisions |
| PR #18 | Recommends Option A | Superseded by §1 | With Q1 |
| PR #19 | The guard comment (`reverse_dcf.py:807–812`) and PR text imply a K12 rule alone enables TTM | Point to the §3 checklist | Before #19 merges |
| `IMPLEMENTATION_PLAN.md` line 5 (`master`) | `v2.4` active | Correct until #20 merges | After #20 merges |
| `CLAUDE.md`, `AGENTS.md` (identical paragraph) | Calls §82.4's "in either direction" ambiguous and forbids reinterpreting it. D12 resolves it, and #20 canonicalizes it (§83.10). | Owner edits both files, e.g. "§82.4 as clarified by §83.10 (D12): downstream may consume upstream by id; upstream never depends on downstream, directly or indirectly; static import checks are not sufficient proof." | When #20 merges |
| Historical checkpoints (e.g. `METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md`'s three rows) | — | Preserve unchanged | — |

## 8. Superseded statements

| Statement | Where | Status |
|---|---|---|
| "Recommendation: A, applied to amendments only" | 2026-10-08 handoff; PR #18 §7 | Withdrawn (§1) |
| "Until you set [K12] … the TTM revenue … is built but not used" | Handoff; PR #19; RFC open items | Incomplete (§3) |
| "Above a disclosed divergence, return insufficient evidence"; "proposed for U6's 'materially unsuitable' test" | RFC K12; PR #20 §83.14 | Withdrawn (§2) |
| "Restrict implied-vs-underwritten comparison to revenue growth" | RFC K10; PR #20 §83.14 | Withdrawn (§4) |
| "Mark `NOT_COMPARABLE_SBC` when SBC is material" | RFC K11; PR #20 §83.14 | Incomplete (§5) |
| "I used 2026-10-08 … following earlier versions" | Handoff; PR #20 | The conflict is real (§6) |

## 9. Next bounded authorized slice: S0b-7, freshness disclosure

- **Authority:** D13 item 3 (staleness and conflict detection); `docs/QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md` §7.2 (PR #13).
- **Scope (unchanged).** Disclose:
  - (a) the price's age at the evaluation time;
  - (b) the latest interim period-end, public at that time, that the snapshot does not use.
- **What it is not.** It is metadata only:
  - no refusal and no threshold;
  - no change to `gap_status` or the solve;
  - `SHADOW_ONLY`;
  - computed under `RESEARCH_AS_OF(as_of)`, consistent with the reverse DCF.
- **What already exists.** `fundamentals_effective_at`, `market_price_effective_at` and `valuation_date_gap_days` are on `ExpectationsGap`. (a) can be derived from `as_of_time` and `market_price_effective_at`.
- **Pre-implementation check** (not a scope change). (b) needs one additive, optional field on `ExpectationsGap`, or must stay as unstructured text. Confirm whether an additive optional metadata field on an existing record is acceptable under D13/D17.

## 10. Resolution record

### Q1 — restatement continuity (U8): resolved by the owner, 2026-10-10

For the current S0 scope, the owner adopted **Option D**:
- conflicting claims are preserved;
- no production change is made;
- automated restatement continuity is deferred.

The S0b-3 work item is closed with this explicit disposition. Continuity is **not** implemented, and U8 is **not** fully satisfied. U8's continuity rule remains approved but unapplied, because no relationship meeting U8 has been established.

**Reopening condition:** a concrete continuity need, supported by adequate U8 evidence and a reviewed representation proposal. Any new schema or temporal invariant still requires separate authorization, and Option C (§1.4) remains unapproved.

**Evidence.** The resolution rests on the read-only incidence measurement authorized in §1.3: `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md`, including its §13 correction. In 13 DEVELOPMENT issuers, 67 of 1,050 multi-filing groups carry differing values. The restricted sources established no U8 relationship, which does not establish that no genuine revision occurred. Zero same-concept snapshot refusals were observed, but alongside 198 of 247 issuer-dates already insufficient for unrelated reasons and a post-hoc latent exposure in 8 of 190 anchored evaluations.

**PR #18** is closed unmerged as superseded by this resolution; its history is preserved.

§0–§9 above are preserved as the dated request. Q2–Q6 and the remaining Q7 items stay pending.

### Q2, Q4 and Q5 — bounded resolutions for comparisons (pointer, recorded 2026-10-24 UTC)

Recorded at the owner's request to incorporate decisions already made. It records no new decision, and the Q1 entry above is unchanged.
- **Q4 (K10) and Q5 (K11):** resolved only to the extent of the accounting contract approved in part on 2026-10-22, with R-6 approved the same day ([accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) §20 and §21). Their integration work is not complete, and AC-7 and R-2 to R-5 stay undecided. §4.2 item 3's sentence on margins is withdrawn (AC-8). §5 items 2 and 3 (gross or net dilution, and "material") received no separate decision; under AC-6, every comparison deducts `SBC_c`, whatever its size.
- **Q2 (K12):** resolved for comparisons only, by the share-denominator decision of 2026-10-23 ([share-denominator RFC §9](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#9-owner-decision-2026-10-23-utc-bounded-documentation-only)): a verified count at the snapshot date, with refusal and no fallback to the weighted-average proxy. Q2 remains open for standalone valuation and P2's per-share return, and the §2.2 rules stay pending for those uses.
- **The current comparison contract,** including the narrow valuation-time contract NC-E approved on 2026-10-23 ([valuation-time RFC §10](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md#10-owner-decision-2026-10-23-utc-bounded-documentation-only)), is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).
- **Unchanged:** Q3 and Q6 stay open, as do the remaining Q7 items. TTM valuation stays disabled.
