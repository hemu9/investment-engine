# METHOD CHANGE RFC — Q2 Share Denominator for Implied-vs-Underwritten Comparisons

**Status: PROPOSED — UNAPPROVED.** Revision 1, 2026-10-23 UTC. This is a documentation proposal only.

**What it is.** A decision-ready proposal for one part of Q2: the share-claim measure of the **approved implied-vs-underwritten comparison**. It evaluates, and recommends, the owner's proposed direction:

> For the approved implied-versus-underwritten comparison, use a verified common-share count at the snapshot date, on the correct entity, class and split basis. If that count or the necessary coherence cannot be established, refuse the comparison. Do not silently fall back to the weighted-average proxy.

**What it is not.** It is not an approved U6 amendment, and it approves nothing.

**What it changes:** nothing. No authority document, code, schema, data, stored record or frozen research artifact is edited. Every "would amend" below is a proposal; the text it names stays in force until a separate owner decision.

**What it does not cover:**
- the standalone reverse DCF (`ExpectationsGap`);
- U6's "materially unsuitable" test for standalone valuations;
- P2's per-share return (O-3/O-4);
- TTM (Q3).

These keep their current text and status (§3).

**Base:** `master` at `5c9bac045f4e152bcc83596cef82d8ead0394d46`. All line references are to that commit.

**Evidence used:** only completed, committed research:
- the Q2 brief: [`Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md`](Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md);
- the Stage 1 report: [`STAGE1_REPORT.md`](../diagnostics/q2_share_count_study/STAGE1_REPORT.md);
- the corrected outputs: [`corrected/`](../diagnostics/q2_share_count_study/corrected/);
- the owner-accepted pilot observations D-1 to D-5: [`OWNER_DISPOSITION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/OWNER_DISPOSITION.md).

No source was collected, no model was invoked, and no research queue was created. Every number is either read from committed artifacts or synthetic, and both kinds are reproduced by the script in Appendix A.

**Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, Q2 is unresolved, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

**Primary-source disclosure.** FASB ASC and SEC staff guidance were not read in this session. No rule here is presented as established by an accounting standard.

## 1. Problem

**What an approved comparison needs.** The approved comparison (accounting RFC §20, §21) converts the market price on date d into a market-implied enterprise value:

```text
EV = P_d · S + NET_DEBT_E
```

It then solves the parameter held free under R-6. S must measure the claims of the priced common security.

**What S is today.** IS-13 says that "both sides use the same adopted U6 denominator proxy" ([accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) line 173). That proxy is the fiscal-period weighted-average diluted count (quality-first RFC P2, lines 194–198). §10.4 resolves the share element only when "the Q2 rules have been approved" and "the diagnostic positively satisfies every rule" (line 675).

**Why that leaves the share element blocked:**
- no Q2 rule is approved;
- the owner approved analytical principles only (brief §8.1);
- the brief's own analysis showed that no rule depending on data or on an undecided criterion can reach `PASS` (brief §6).

The share element of every comparison is therefore unresolved. Real comparisons are already blocked by other prerequisites as well (§21.3).

**The decision.** Should the comparison keep the weighted-average proxy and seek a suitability criterion for it? Or should it use a verified count at the snapshot date and refuse whenever that count cannot be established?

## 2. Two bounded alternatives and the recommendation

### 2.1 Alternative A: retain the U6 proxy and require an explicit suitability criterion

**What it keeps.** IS-13 and §10.4 stay as approved. The share element is resolved when the weighted-average proxy passes a Q2 diagnostic.

**What it would need:**
- approval of rules equivalent to the brief's S-1 to S-8;
- an **accuracy criterion at E** (brief D-2: how far the proxy may differ from the count at E);
- a scale method (D-5);
- a change criterion for (E, d] (D-4);
- an evidentiary standard for "no event" (D-8);
- the reference count at E itself (brief S-2) and the components that reconcile the proxy to it: the basic weighted average and the dilutive increment (§4.3 of the brief).

**For:**
- one denominator everywhere: the standalone reverse DCF, P2's per-share return and the comparison;
- no amendment of IS-13, U6 or P2.

**Against:**
- **It needs a tolerance.** Some accuracy criterion must say how much proxy error is acceptable. No value can be derived from the evidence without choosing it for coverage, which the owner has excluded (brief §6).
- **Its data needs include B's.** Judging the proxy against the count at E requires that count. A's data needs are therefore a superset of B's (§2.3).
- **The proxy's error is a known error for comparisons.** IS-11 requires that no potentially dilutive instrument is outstanding at E. Under IS-11:
  - the claims at E are the common shares outstanding at E;
  - the proxy's historical-dilution component (instruments that existed during the averaging period but not at E) is pure error relative to those claims;
  - so is its timing drift.

  Appendix A, S4, shows 15.3000% under the proxy against 15.0000% on the claims at E.
- **The reconciliation needs concept semantics that remain unresolved.** The owner accepted that JNJ's increment concept carries a displayed gross row, without adopting any general concept interpretation (D-5). A's reconciliation would rely on increment concepts whose meaning the evidence leaves qualified.

### 2.2 Alternative B: a verified count at the snapshot date, with explicit refusal conditions

**The rule.** For comparisons only, the share-claim measure is a **verified count of common shares outstanding at the snapshot date E**, `S_E^v`, under the contract in §3.

**Refusal without fallback:**
- if the count, its coherence with E, or its split basis through d cannot be established, the comparison is `NOT_COMPARABLE` (O-2), with each unmet condition named;
- the weighted-average proxy is **never** used in a comparison, labelled or not;
- there is no fallback path.

**For:**
- **No accuracy tolerance.** The comparison no longer depends on how close the proxy is to the claims.
- **Coherence at E.** The count and `NET_DEBT` refer to the same instant E. Under IS-11 the count is all equity claims at E.
- **Fewer concepts.** It depends on one concept, not on the reconciliation's increment concepts.
- **Coverage at least as high as A's.** Under the same treatment of (E, d], B's requirements are a strict subset of A's (§2.3).

**Against:**
- **Two share bases.** Comparisons and standalone valuations then use different share bases, which must be labelled (§3.2).
- **Problems it does not fix.** A count at E does not fix stale financing, dilution or splits after E. The contract must refuse those cases explicitly (§3.1, §3.4; Appendix A, S5 and S6).
- **Coverage is zero today.** Coverage stays zero until data acquisition, authorized records and two criteria exist (§7).

### 2.3 Why B's coverage cannot be lower than A's

Under A, the share element reaches `PASS` only if each of the following holds:
- a reference count at E passes (brief S-2);
- class (S-1) passes;
- scale (S-3) passes;
- split basis (S-5) passes;
- (E, d] events (S-7) pass;
- IS-11 (S-8) passes;
- **in addition**, the accuracy criterion (S-6) passes.

B requires the same evidence about the count, class, scale, split basis, (E, d] and IS-11, **without** the accuracy criterion. Where both alternatives treat (E, d] events the same way, every case that passes A also passes B.

**The exception.** A could accept a known event in (E, d] under an approved change criterion (D-4), while B as proposed refuses every known event. That difference is a policy choice, not an evidential one (§3.4).

### 2.4 Recommendation: Alternative B

**What the completed evidence supports.** These are descriptive findings about the DEVELOPMENT set of 13 issuers. The set was not randomly selected and supports no frequency estimate:
- **The proxy is not the count at E.** In all 8 cases where both exist, the proxy differs from the count. The relative difference runs from −0.100% (HD, within reported precision) to +4.644% (TRV). In 3 of the 8 (AMGN, HD, SMG), the components offset (Appendix A.2). Equality would not show precision (brief §8.1, item 4).
- **The count at E is often not available as an admissible fact.** The non-dimensional `us-gaap:CommonStockSharesOutstanding` at E is present in 8 of the 13 original 10-Ks. It is absent in 4 (DOW, JNJ, MCD, MRK) and dimensional only in 1 (WMT). No visible 10-Q comparative supplied a missing one, and no visible claim conflicted with an available one at the study's cutoffs (Appendix A.2).
- **Tagged share values can be unscaled.** In MCD, the displayed millions are tagged as unscaled values (D-1). Any count needs scale verification, and the presentation must not be assumed from the tag or the tag from the presentation.
- **The count at E may exist only on a dimension,** and a coarser count may exist under another concept and axis (WMT, D-3 and D-4). Admitting either would need dimensional or concept rules that are not approved.
- **Retroactive share-count changes appear as competing claims.** WMT's ×3 restated value coexists with a tagged split-ratio fact of 3 (Stage 1 §4; cause not assigned). The split basis must be established, not inferred.

**What remains a policy judgment.** The evidence cannot settle these:
- whether to refuse rather than accept a measured proxy error. B refuses; A would need a tolerance;
- how strictly to treat events in (E, d] (§3.4);
- the evidentiary criterion for "no event" (QD-6);
- the scale-verification method (QD-5);
- whether undeclared precision disqualifies a count (QD-4);
- whether a comparison-only scope is acceptable while the standalone question remains open (§3.2).

**No tolerance is proposed or derived.** The observed range of −0.100% to +4.644% is descriptive and plays no part in any rule.

## 3. Proposed contract

### 3.1 The share element of a comparison: IS-12C and IS-13C

**Proposed scope.** For comparison outcomes (O-1/O-2) **only**, two conditions would change:
- **IS-12** would be read as **IS-12C**;
- **IS-13** would be replaced by **IS-13C**.

IS-12 and IS-13 as approved continue to govern P2's per-share return (O-3/O-4) unchanged (§3.2).

**Statuses.** These use the approved condition vocabulary only (accounting RFC line 236): each sub-condition is `PASS`, `FAIL` or `UNKNOWN`, and only `PASS` satisfies it.

**Combination rule.** IS-13C is:
- `FAIL` if any sub-condition is `FAIL`;
- otherwise `UNKNOWN` if any is `UNKNOWN`;
- otherwise `PASS`.

O-2 names every sub-condition that is not `PASS`. The approved IS-18a–IS-18f set the precedent for naming sub-conditions individually.

**Record detail.** Conflict detail is kept in the reason record, and no new status is introduced.

**IS-12C. Class.** There is a single class of common stock, established by an authorized, source-grounded record.
- IS-12's clause on split consistency "across the averaging period and the snapshot" does not apply to comparisons, because no averaging period enters them.
- Split consistency is governed by IS-13Ce instead.

**IS-13C. The verified snapshot-date count `S_E^v`.**

| Sub-condition | Requirement | `PASS` | `FAIL` | `UNKNOWN` |
|---|---|---|---|---|
| **IS-13Ca** Admissible count at E | At least one claim on the admissible path (§4, P-1): `us-gaap:CommonStockSharesOutstanding`; no dimension of any kind; reported by the filer; context instant **exactly E**, the instant of the snapshot's `NET_DEBT` and the period end of its revenue; in a 10-K, 10-K/A, 10-Q or 10-Q/A; publicly available by T | Such a claim exists | — | None exists. A count at another date, a dimensional fact, another concept or a derived count is **never** substituted. If the comparison's reverse-DCF snapshot cannot establish E (an existing snapshot refusal), this is `UNKNOWN`, and that refusal is recorded beside it |
| **IS-13Cb** Unit and precision | Every admissible claim declares the unit `shares` and a `decimals` value (or `INF`) | All declared | A unit other than a share count is declared | `decimals` is absent (QD-4) |
| **IS-13Cc** Agreement | All admissible claims visible under `RESEARCH_AS_OF(T)` are numerically equal on exact comparison ("100" equals "100.0"). Declared precisions are recorded and never resolved | One numeric value | — | Values differ (conflict detail kept). There is never a latest-filed-wins rule (Option D, U8) |
| **IS-13Cd** Scale | The count's scale is verified by the approved method (QD-5) | Verified | A scale contradiction is established | No approved method, or its inputs are absent |
| **IS-13Ce** Split basis through d | The count and the **unadjusted** price on date d are on one split basis. **Both** are needed: (i) the presentation basis of the count is established (as of E, or retroactively adjusted by the presenting filing, stated); and (ii) no split, reverse split or stock dividend took effect after that presentation basis and on or before d, established under the approved evidentiary criterion (QD-6) | (i) and (ii) hold | A known basis-changing event took effect between the presentation basis and d. **No rescaling:** a split factor is diagnostic only (brief §8.1, item 6) | Anything else, including conflicting evidence and a search with no approved criterion |
| **IS-13Cf** No intervening change in claims | No event changing the share count (issuance, including award settlement, option exercise and conversion; buyback; other) **and** no new potentially dilutive instrument (award grant, option, warrant, convertible) took effect in (E, d], established under the approved criterion (QD-6) | Established | A known event of either kind. **No roll-forward and no assessment of its size** | Anything else, including an event effective by d whose evidence became public after T |

**What `S_E^v` is.** When IS-13C is `PASS`:
- its value is the agreed numeric value;
- its precision is the declared `decimals`, recorded with the result;
- no tolerance is applied to it.

**How the comparison uses it.** The comparison's reverse-DCF evaluation uses `S_E^v` as S, with:
- the branch's fixed parameters (R-6);
- the snapshot's revenue and `NET_DEBT` at E;
- the unadjusted price on date d.

**Relationship to the approved conditions:**
- **IS-11 (unchanged, at E):** this is what makes the basic count the complete measure of existing claims. With IS-11 `PASS`, no potentially dilutive instrument is outstanding at E, so `S_E^v` counts every equity claim at E (C2, "existing claims only"). If IS-11 is not `PASS`, the comparison is already O-2.
- **IS-15 (unchanged):** governs availability (§3.5).

### 3.2 What stays as it is: standalone valuation, P2's per-share return, U6

**The standalone reverse DCF** keeps the U6/P2 weighted-average proxy and its existing refusals. The standalone meaning of U6's "materially unsuitable", and the standalone treatment of missing evidence (brief D-3), **remain open**. This RFC does not resolve them.

**P2's per-share return (O-3/O-4) and its initial share basis.** P2's starting state (quality-first RFC lines 194–198) gives the per-share return its initial share count. It also relies on IS-12 and IS-13 as approved (accounting RFC line 202). All of that is unchanged:
- the per-share return still needs Q2's proxy rules;
- it therefore stays blocked on its share element.

**Is comparison-only adoption coherent?** Yes, under three facts, and at one stated cost.
- **The comparison runs its own evaluation.** It already makes its own reverse-DCF evaluation: R-6 requires the reverse DCF to use the branch's fixed parameters (accounting RFC §21.1). It is therefore a separate evaluation from the standalone `ExpectationsGap`.
- **The two outputs are independent by approved rule.** The comparison and the per-share return are "never combined into one figure" (accounting RFC line 260).
- **Shares enter only the market side of an R-6 comparison.** The branch supplies R_0, N, g, m and g_T, which are enterprise-level parameters. The share-claim measure enters only through P_d · S.

  C1 still requires both sides to *declare* the same share-claim measure. Under this proposal, both declare `S_E^v` for the comparison.

**The cost of comparison-only adoption:**
- **Two implied values.** For the same issuer and snapshot, the standalone gap (on the proxy) and the comparison (on `S_E^v`) can give different implied values. They must be **separately labelled and never merged or substituted** for each other.
- **Two share bases within one branch.** The comparison uses `S_E^v`, while the branch's per-share return uses the proxy. That is labelled too.
- **A possible later alignment.** Aligning P2's per-share return with `S_E^v` is a possible future proposal. It is not made here.

### 3.3 The exact contract, by attribute

| Attribute | Rule |
|---|---|
| **Entity** | The filer's consolidated entity: a non-dimensional fact reported by the filer (IS-13Ca). Dimensional facts, including the legal-entity, class and equity-component axes, are not admissible (§4) |
| **Class** | A single class of common stock, by authorized record (IS-12C). A multiclass issuer is outside the comparison scope |
| **Date** | Exactly E, the snapshot instant shared with `NET_DEBT` and the revenue period end. A count at any other date is never used: not the cover-page date, not d, not a later quarter-end |
| **Units** | A declared share count (IS-13Cb). The `scale` attribute, presentation units and declared unit are never inferred from one another (D-1); scale needs the approved verification (IS-13Cd) |
| **Precision** | The declared `decimals` value is recorded with the result. No tolerance and no precision threshold apply. Undeclared precision is `UNKNOWN` if QD-4 is approved as recommended |
| **Split basis** | Established presentation basis, plus approved evidence of no basis-changing event through d (IS-13Ce). No rescaling |
| **Conflicting evidence** | Differing admissible values → `UNKNOWN` with conflict detail (IS-13Cc). Conflicting split or event evidence → `UNKNOWN`. A conflict is never resolved by recency, precision or source rank |
| **Missing evidence** | `UNKNOWN`, never `PASS`. A search log is not evidence of absence (brief §8.1, item 5) |
| **Events in (E, d]** | A known share-count change, or a new potentially dilutive instrument → `FAIL`. Otherwise `PASS` only under the approved criterion (IS-13Cf) |
| **Potentially dilutive instruments** | Outstanding at E: IS-11, unchanged (O-2 if not `PASS`). New in (E, d]: IS-13Cf |
| **Point in time** | §3.5 |

### 3.4 What a count at the snapshot date does not solve

| Limitation | Why it remains | How the contract handles it |
|---|---|---|
| **Stale share count** | The price on date d reflects claims at d, but `S_E^v` reflects claims at E (Appendix A, S6: 15.0000% on `S_E^v` against 14.6000% on the claims at d) | IS-13Cf refuses on any known change. Without an approved criterion, `UNKNOWN`. No roll-forward |
| **Stale financing** | `NET_DEBT` is also at E. Financing in (E, d] that does not change the share count (borrowing, repayment, distributions, acquisitions paid in cash) changes the claims priced on date d | **Not solved by this RFC.** Share-count changes are refused through IS-13Cf. Other financing in (E, d] remains a known limitation of the snapshot approach and a `NET_DEBT`/bridge question (QD-7). The comparison must not be described as free of such bias |
| **Dilution** | Instruments granted after E create claims at d that are absent from `S_E^v` | IS-13Cf refuses on known new instruments. Instruments at E are excluded by IS-11 |
| **Split consistency** | A count at E can be on a different basis from the unadjusted price on date d (Appendix A, S5: 10.0000% on `S_E^v` against 15.0000%) | IS-13Ce. A known event → `FAIL`. Otherwise `UNKNOWN` until the criterion exists. A recorded factor is diagnostic only |
| **Scale and tagging** | A tagged count can be mis-scaled (D-1) | IS-13Cd |
| **Precision** | Declared precision limits what equality shows | Recorded, not thresholded |

**IS-13Cf is deliberately strict.** It refuses every known event, however small. Accepting small events would need a change criterion, which is a tolerance. That is the brief's D-4, which remains undecided, and this RFC does not propose one.

### 3.5 The two point-in-time semantics

**`RESEARCH_AS_OF(T)` governs every comparison input** (IS-15, unchanged):
- **Visibility:** a count, a class record, split evidence or event evidence is used only if its conservative `publicly_available_at` (the latest plausible bound) is ≤ T.
- **Dates:** the price date d must satisfy d ≤ T.
- **Restatements:** a restated count public by T coexists with the original as a competing claim (Option D) and gives IS-13Cc `UNKNOWN`.
- **Late evidence:** evidence that became public after T is never used, even if it concerns an event before d. An event effective on or before d but disclosed after T is unknowable at T, so IS-13Ce or IS-13Cf is `UNKNOWN`, never `PASS`.
- **Backfill:** evidence backfilled after T but public before T is admissible.

**`OPERATIONAL_REPLAY_AS_OF(T)` reproduces what was recorded:**
- it reproduces the share-element classification the system recorded by T, ranked by `recorded_at`;
- backfill never changes a replayed classification, and stored outcomes are append-only;
- the comparison's inputs are still *selected* under `RESEARCH_AS_OF`, as IS-15 requires. Replay reproduces the recorded selection; it does not re-select.

**The two modes are never mixed** within one classification.

## 4. Source admissibility

**The accepted observations authorize nothing beyond documentation.** The owner accepted the MCD, WMT and JNJ observations (D-1 to D-5) as narrow, cited documentation only. They do **not** authorize general rescaling, dimensional aggregation, concept substitution or normalization. They illustrate why the paths below are excluded or need their own proposals.

| Path | Description | Status under this RFC |
|---|---|---|
| **P-1** | Non-dimensional `us-gaap:CommonStockSharesOutstanding` at instant E, reported by the filer, in a 10-K, 10-K/A, 10-Q or 10-Q/A, public by T, with a declared unit and `decimals` | **The only admissible path** (IS-13Ca). **Acquiring it needs separate authorization.** Production does not ingest this concept (`market_data.py:263` ingests only the weighted-average diluted concept). The companyconcept API also carries no `decimals` ([`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §1.1), so P-1 through that API cannot pass IS-13Cb if QD-4 is approved as recommended. The study's XBRL instances did carry `decimals` |
| **P-2** | Dimensional facts on any axis, for example WMT's count on `StatementEquityComponentsAxis=CommonStockMember` (D-3) | **Not admissible.** Needs a proposal resolving member semantics from the taxonomy and a no-aggregation rule |
| **P-3** | Concept substitution: `us-gaap:SharesOutstanding` on a class axis (WMT narrative, D-4); `dei:EntityCommonStockSharesOutstanding` (the cover page, at another date); `CommonStockSharesIssued` minus `TreasuryStockCommonShares` (tagged in DOW, JNJ, MCD and MRK, Appendix A.2) | **Not admissible.** Each needs its own proposal. The cover-page count is also at another date (S0b-1) |
| **P-4** | Rescaling: correcting a tag's scale, inferring scale from presentation units, applying a split factor | **Not admissible** (brief §8.1, item 6; D-1) |
| **P-5** | A count derived from EPS | **Not admissible.** It shares its origin with the weighted average and bounds only that average (brief §4.4) |
| **P-6** | Counts read from narrative text or by a model, including the pilot readings | **Not admissible.** The pilot readings are accepted only as documentation (D-1 to D-5) |
| **P-7** | Rolling a count forward to d from repurchase, issuance or award disclosures | **Not admissible.** A roll-forward changes U6, P2 and IS-13 (brief §1.2) |
| **P-8** | Authorized, source-grounded manual records: class (IS-12C), awards (IS-11), split and event evidence (IS-13Ce, IS-13Cf) | **Required for `PASS`, not authorized here.** Such records need authorization, as the approved RFC already states (accounting RFC §4) |

**No normalization of any kind** is admissible under this RFC.

## 5. Every authority change required

**Changes this RFC would make, each needing approval:**

| # | Text | Where | Current status | Proposed change |
|---|---|---|---|---|
| AM-1 | IS-13 | Accounting RFC line 173 | Approved (AC-2) | For **comparisons (O-1/O-2) only**, replace IS-13 with IS-13C (§3.1). IS-13 stays, unchanged, for P2's per-share return |
| AM-2 | §10.4 | Accounting RFC line 675 | Approved by reference in IS-13 | Keep for the per-share return. For comparisons, the share element is resolved only by IS-11, IS-12C and IS-13C |
| AM-3 | IS-12 | Accounting RFC line 172 | Approved | For comparisons only, read as IS-12C (single class). Its averaging-period split clause does not apply to comparisons, which IS-13Ce covers instead. Unchanged for the per-share return |
| AM-4 | "Which outcome each condition governs" | Accounting RFC lines 200–202 | Approved | Comparison: IS-1 to IS-11, IS-12C, IS-13C and IS-14 to IS-16. Per-share return: IS-1 to IS-18, unchanged |
| AM-5 | P2 "Share denominator" | Quality-first RFC lines 194–198 | Approved; v2.5 inactive | Add one cross-reference sentence: "An implied-vs-underwritten comparison does not use this proxy; its share-claim measure is the verified snapshot-date count under the comparison's IS-13C." The proxy's role in standalone valuation and in the per-share return is unchanged |

**Unchanged by this RFC, with the consequence noted:**

| Text | Where | Consequence |
|---|---|---|
| U6 | Quality-first RFC line 60 | No change. U6 permits the proxy for TTM snapshots and refuses on material unsuitability. It does not require comparisons to use it; IS-13 did. The standalone "materially unsuitable" test stays undefined, so Q2 stays open for standalone use |
| K12 | Quality-first RFC line 465 | A proposal that was never accepted. Superseded for comparisons by this RFC if approved; unchanged for standalone use |
| S0 §2.2 Q2 rules | [`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) lines 147–158 | Still pending for standalone use and the per-share return. For comparisons, IS-13C makes the proxy-suitability rules unnecessary. Their "missing data → never suitable" and point-in-time principles carry into IS-13C |
| Brief §8.1 principles | Q2 brief lines 606–619 | All preserved. **D-6** (reconcile timing drift and historical dilution in both scopes) still governs the proxy wherever it is used. Under B the comparison uses no proxy, so D-6 does not bear on its denominator (QD-9) |
| C2 "Denominator: existing claims only" | Accounting RFC line 221 | Consistent: under IS-11, `S_E^v` is the existing claims at E |
| AC-9 outcome rules | Accounting RFC §5.1, §21.3 | Unchanged. IS-13C's sub-conditions are named under the accounting reasons |
| Identifiability pass-through | ENGINE_SPEC §81.6 | Unchanged |
| ENGINE_SPEC §81.2 split factors | ENGINE_SPEC line 3663 | Still unimplemented (`CorporateActionType`, `identity.py:78`). IS-13Ce needs evidence, not factors, so the gap blocks no rule but leaves split evidence to manual records (P-8) |
| Standalone reverse DCF code | `reverse_dcf.py` (`:386` metric id, `:503` formula) | Unchanged. It keeps the proxy |
| `IMPLEMENTATION_PLAN.md`, `ENGINE_SPEC.md`, the quality-first RFC, `S0_DECISION_REQUEST.md` | — | Not edited. Incorporating any approved change is separate work |

## 6. Acceptance cases

### 6.1 Hypothetical expected outcomes (synthetic; checked in Appendix A.3)

Each row states the inputs that differ from H1. In every row, the other comparison conditions, R-1 and R-6 are assumed satisfied.

| # | Case | Inputs | IS-13C | Share element |
|---|---|---|---|---|
| H1 | Verified stable count | One admissible count at E, declared shares and `decimals`, scale verified, presentation basis established, approved no-event evidence through d, IS-11 and IS-12C `PASS` | `PASS` | Satisfied |
| H2 | Missing count | No admissible count at E (only a cover-page count at a later date, or none) | `UNKNOWN` (Ca) | O-2. The proxy is not used and the other-date count is not substituted |
| H3 | Competing counts | Two admissible claims at E differ (for example an original and a later restated comparative, both public by T) | `UNKNOWN` (Cc, conflict detail) | O-2. No latest-filed-wins |
| H4 | Split | A 2-for-1 split effective in (E, d], with a factor recorded | `FAIL` (Ce) | O-2. No rescaling |
| H5 | Intervening buyback | A known buyback in (E, d] | `FAIL` (Cf) | O-2. No roll-forward and no size assessment |
| H6 | Intervening issuance | A known issuance in (E, d] | `FAIL` (Cf) | O-2 |
| H7 | Unresolved class | No class record | `PASS` | O-2 (IS-12C `UNKNOWN`) |
| H8 | Unresolved awards | No award record at E | `PASS` | O-2 (IS-11 `UNKNOWN`) |
| H9 | Scale contradiction | The approved method establishes a contradiction | `FAIL` (Cd) | O-2 |
| H10 | Undeclared precision | The count's `decimals` is not declared | `UNKNOWN` (Cb) | O-2, under QD-4 as recommended |
| H11 | Simultaneous | H4 and H7 together | `FAIL` (Ce) | O-2, naming both |
| H12 | Current state | The count exists, but no scale method, no (E, d] criterion, and no class or award records | `UNKNOWN` (Cd, Ce, Cf) | O-2, naming all five |

**Two variants, not separately scripted:**
- **H4b:** the count is presented retroactively on the post-split basis, and approved no-event evidence covers the period from the presentation basis to d. IS-13Ce is `PASS`.
- **H13:** an event took effect on or before d but was disclosed after T. IS-13Cf is `UNKNOWN`, never `PASS`.

### 6.2 Observed study results (descriptive; not expected outcomes)

This applies the proposed contract to what the completed study observed. It is not a result of any run.

| Observed | Source | What the contract would record from this evidence |
|---|---|---|
| MCD: no non-dimensional count at E. Issued and common treasury counts are tagged. The weighted averages are tagged unscaled (D-1) | Stage 1 §3, §5; D-1 | IS-13Ca `UNKNOWN`. The issued − treasury derivation is not admissible (P-3) |
| WMT: the count at E exists only on the equity-component axis (D-3). The narrative 8.0 billion is tagged on a class axis under another concept (D-4) | Stage 1 §3; D-3, D-4 | IS-13Ca `UNKNOWN`. P-2 and P-3 are not admissible |
| JNJ: no non-dimensional count at E. The increment concept carries the gross row (D-5) | Stage 1 §3; D-5 | IS-13Ca `UNKNOWN`. D-5 bears on Alternative A's reconciliation, not on B's count |
| DOW, MRK: no non-dimensional count at E | Stage 1 §3 | IS-13Ca `UNKNOWN` |
| AAPL, AMGN, HD, HON, JPM, SMG, TRV, UNH: a non-dimensional count at E, `decimals` declared, no competing value at the study's cutoffs | Appendix A.2 | IS-13Ca to IS-13Cc could be `PASS` on instance-document evidence. IS-13Cd to IS-13Cf, IS-11 and IS-12C stay `UNKNOWN`: no approved method, criterion or records exist |

**The consequence:** on the completed evidence, **none of the 13** would satisfy the share element. That matches the current state (H12) and the already-blocked status of real comparisons.

## 7. Coverage cost

**Now:** zero comparisons under either alternative. Real comparisons are already blocked by IS-1 to IS-8, IS-10 to IS-12, IS-16 and R-1 (accounting RFC §21.3).

**The structural ceiling in the DEVELOPMENT set.** Descriptive, not an estimate for any population:
- **5 of 13** have no admissible count at E, so B refuses them regardless of any later record or criterion.
- **8 of 13** have a candidate count on P-1 via instance documents.
- **IS-11 would likely exclude many of these issuers.** The diluted-minus-basic difference was non-zero in 12 of the 13 (Appendix A.2). That is consistent with dilutive instruments existing during the averaging period, but it does not establish IS-11's status at E, which was not measured.

**After approval:** coverage stays zero until all of the following exist:
1. P-1 data acquisition with declared precision;
2. a scale method (QD-5) and its extraction rules;
3. an evidentiary criterion for (E, d] (QD-6);
4. authorized records for class, awards and events (P-8).

**Relative cost.** Under the same treatment of (E, d], B's coverage is never below A's (§2.3).

## 8. Owner decision

### 8.1 Methodology decisions requested now

| # | Decision | Recommendation |
|---|---|---|
| **QD-1** | Direction: Alternative B for comparisons; Alternative A rejected for comparison scope | Approve |
| **QD-2** | The contract: IS-12C and IS-13C (IS-13Ca to IS-13Cf), the combination rule, no fallback to the proxy, and amendments AM-1 to AM-4 | Approve |
| **QD-3** | Comparison-only scope: AM-5's cross-reference; the standalone reverse DCF, U6 and P2's per-share return (with its initial share basis) unchanged; the two implied values labelled and never merged | Approve |
| **QD-4** | Precision: an undeclared `decimals` makes IS-13Cb `UNKNOWN` | Approve. Conflicts and scale checks depend on precision. The consequence: P-1 needs an acquisition path that carries `decimals` |
| **QD-5** | Scale method: the presentation-consistency check, `SV-A` (below) | Approve in principle, with its extraction rules as a separate proposal. Until then, IS-13Cd is `UNKNOWN`. Reject `SV-B` |
| **QD-6** | Evidentiary criterion for "no event" through d (IS-13Ce, IS-13Cf) | **Leave unapproved** (as brief D-8). Known events still `FAIL`. The cost: no comparison can pass until a criterion is approved separately |
| **QD-7** | Financing in (E, d] that does not change the share count | Record as a stated limitation. No refusal rule here; a separate `NET_DEBT`/bridge proposal if wanted |
| **QD-8** | Source admissibility (§4): P-1 only; P-2 to P-7 excluded pending their own proposals; P-8 required but not authorized | Approve |
| **QD-9** | D-6 continues to govern the proxy wherever it is used, and does not bear on the comparison's denominator under B | Confirm |

**The two scale methods in QD-5:**
- **`SV-A`, presentation consistency.** The count's inline `scale` attribute agrees with the stated presentation unit of the statement in which it is displayed, and displayed value × 10^scale equals the tagged value.
  - It is deterministic and has no tolerance.
  - It verifies consistency of declaration, not truth.
  - It needs inline documents and presentation-unit extraction.
  - MCD's weighted averages illustrate the kind of contradiction it would detect (D-1).
- **`SV-B`, a magnitude bound** against other share quantities in the same filing. Its bound would be a judgment, which this RFC does not propose.

### 8.2 Separate, later, each needing its own authorization

- **Data acquisition:** P-1 with declared precision, from instance documents or an equivalent; the inline documents for `SV-A`; event and split evidence.
- **Authorized manual records (P-8):** class, awards at E, and events in (E, d].
- **Criteria:** the QD-6 criterion and the `SV-A` extraction rules.
- **Schema (D17):** persisted IS-13C sub-condition statuses and the `S_E^v` record.
- **Implementation and activation.**
- **Incorporation** of approved amendments into the quality-first RFC, `S0_DECISION_REQUEST.md` and `ENGINE_SPEC.md`.
- **Any standalone Q2 policy** (U6 "materially unsuitable", brief D-3), any proposal on the per-share return's share basis, and any proposal for P-2 to P-7.

### 8.3 The smallest coherent implementation slice after approval (not begun)

**What it would be.** A pure, deterministic IS-13C evaluator:
- **Input:** an in-memory typed record of candidate count claims (concept, dimensions, instant, unit, `decimals`, value token, accession, availability), plus optional authorized class, award and event records.
- **Output:** IS-12C and IS-13Ca–IS-13Cf statuses, and the O-2 reasons.
- **Tests:** synthetic cases covering §6.1.

**What it would not include:**
- no ingestion, persistence or schema change;
- no wiring into `ExpectationsGap` or into any comparison;
- shadow use only.

**How it would behave.** It would return `UNKNOWN` for every real issuer until the §8.2 items exist.

**What it needs first:** approval of QD-1 to QD-3, plus a separate implementation authorization.

### 8.4 What approving this RFC would mean, and would not

**It would mean:** comparisons stop depending on the weighted-average proxy. They have a defined share element that refuses rather than approximates.

**It would not authorize:**
- any change to the standalone reverse DCF, U6's standalone test, P2's per-share return or TTM;
- any tolerance, threshold, normalization, rescaling, roll-forward, dimensional aggregation or concept substitution;
- any data acquisition, record, schema, implementation, activation or merge;
- resolution of any of the 153 Stage 1 review items or of PILOT-POST-1;
- a `SUITABLE` determination, or any investment conclusion.

**Q2 would remain open for standalone valuation and for P2's per-share return.**

## Appendix A: Verification

### A.0 Script

**Run from the repository root:** `python3 -I <script>`.
- It reads only committed files: `diagnostics/q2_share_count_study/corrected/arm_a_measurements.json`.
- A.1 uses the brief's synthetic engine formula and parameters (brief Appendix A: g = g_T = 0, N = 5, r = 10%, R_0 = 1,000).
- A.3 asserts the §6.1 table.

```python
# Appendix A of the Q2 share-denominator RFC. Synthetic arithmetic plus counts read from committed study artifacts.
import json
from decimal import Decimal
from pathlib import Path

# A.1 Synthetic: the brief's engine formula (reverse_dcf.py:503) with g = g_T = 0, N = 5, r = 10%, R0 = 1,000.
def px(R, g, m, r, gT, N, nd, sh):
    pv = f = 0.0
    for t in range(1, N + 1):
        f = R * (1 + g) ** t * m
        pv += f / (1 + r) ** t
    return (pv + f * (1 + gT) / (r - gT) / (1 + r) ** N - nd) / sh

def m_star(P, S, ND):
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if px(1000.0, 0, mid, 0.10, 0, 5, ND, S) < P else (lo, mid)
    return mid

rows = [  # name, P at d, WA proxy, S_E, ND at E, true claims at d (S, ND)
    ("S1 stable",                                 10.0, 100.0,       100.0, 500.0, (100.0, 500.0)),
    ("S2 buyback 20 @10 in last month before E",  10.0, 100 - 20/12, 80.0,  700.0, (80.0, 700.0)),
    ("S3 issuance 20 @10 in last month before E", 10.0, 100 + 20/12, 120.0, 300.0, (120.0, 300.0)),
    ("S4 options 3 expire unexercised before E",  10.0, 103.0,       100.0, 500.0, (100.0, 500.0)),
    ("S5 2:1 split after E, before d",             5.0, 100.0,       100.0, 500.0, (200.0, 500.0)),
    ("S6 buyback 20 @8 after E, before d",        10.0, 100.0,       100.0, 500.0, (80.0, 660.0)),
]
print("A.1 implied margin m*: proxy | verified count at E | true claims at d")
for name, P, wa, se, nd, (st, ndt) in rows:
    print(f"{name:44s} {m_star(P, wa, nd):.4%} | {m_star(P, se, nd):.4%} | {m_star(P, st, ndt):.4%}")

# A.2 Counts from committed Stage 1 corrected outputs (no collection).
d = json.loads(Path("diagnostics/q2_share_count_study/corrected/arm_a_measurements.json").read_text())
status = {c: v["V1"]["Q-4"]["status"] for c, v in d.items()}
print("\nA.2 S_E (us-gaap:CommonStockSharesOutstanding at E, entity-level) in the 13 originals:")
for s in sorted(set(status.values())):
    print(f"  {s}: {sum(1 for x in status.values() if x == s)} {sorted(c for c, x in status.items() if x == s)}")
v2_extra = [c for c, v in d.items() if status[c] != "AVAILABLE"
            and any(v["V2"][cut].get("Q-4", {}).get("distinct_numeric_values") for cut in v["V2"])]
v2_conf = [c for c, v in d.items() if any(v["V2"][cut].get("Q-4", {}).get("conflict") for cut in v["V2"])]
print(f"  cases without V1 S_E that gain one in V2 at d1/d2: {v2_extra}; cases with a V2 S_E conflict: {v2_conf}")
m3 = {c: v["M-1..M-3"]["M-3_total_proxy_error"] for c, v in d.items() if v["M-1..M-3"].get("M-3_total_proxy_error")}
rel = {c: Decimal(x["relative_to_S_E"]) for c, x in m3.items()}
print(f"  M-3 total proxy error relative to S_E computed for {len(rel)} cases: "
      f"min {min(rel.values()):+.3%} ({min(rel, key=rel.get)}), max {max(rel.values()):+.3%} ({max(rel, key=rel.get)})")
print(f"  within reported precision: {sorted(c for c, x in m3.items() if x['within_reported_precision'])}")
print(f"  offsetting components: {sorted(c for c, v in d.items() if v['M-1..M-3'].get('offsetting'))}")
m2 = {c: v["M-1..M-3"]["M-2_historical_dilution"] for c, v in d.items() if v["M-1..M-3"].get("M-2_historical_dilution")}
nz = sorted(c for c, x in m2.items() if Decimal(x["difference"]) != 0)
print(f"  M-2 diluted minus basic computed for {len(m2)} cases; non-zero in {len(nz)}: {nz}")
derivable = sorted(c for c, v in d.items() if status[c] != "AVAILABLE"
                   and v["V1"]["Q-4 issued"]["status"] == "AVAILABLE"
                   and v["V1"]["Q-4 treasury (common)"]["status"] == "AVAILABLE")
print(f"  cases without S_E where issued and common treasury counts are both tagged: {derivable}")

# A.3 Hypothetical acceptance cases (§6.1): IS-13C combination rule and the comparison share element.
SUBS = ("IS-13Ca", "IS-13Cb", "IS-13Cc", "IS-13Cd", "IS-13Ce", "IS-13Cf")

def is13c(sub):                      # FAIL if any FAIL; else UNKNOWN if any UNKNOWN; else PASS
    vals = [sub[k] for k in SUBS]
    return "FAIL" if "FAIL" in vals else "UNKNOWN" if "UNKNOWN" in vals else "PASS"

def share_element(sub, is11, is12c):  # the share element is satisfied only if IS-11, IS-12C and IS-13C all PASS
    named = {k: v for k, v in [*sub.items(), ("IS-11", is11), ("IS-12C", is12c)] if v != "PASS"}
    return ("SATISFIED" if not named else "O-2"), named

P, U, F = "PASS", "UNKNOWN", "FAIL"
ok = dict(zip(SUBS, [P] * 6))
cases = [
    ("H1 verified stable count",                         ok,                                  P, P, ("SATISFIED", {})),
    ("H2 no admissible count at E",                      {**ok, "IS-13Ca": U},                P, P, ("O-2", {"IS-13Ca": U})),
    ("H3 two admissible counts differ",                  {**ok, "IS-13Cc": U},                P, P, ("O-2", {"IS-13Cc": U})),
    ("H4 2:1 split in (E, d], factor recorded",          {**ok, "IS-13Ce": F},                P, P, ("O-2", {"IS-13Ce": F})),
    ("H5 buyback in (E, d] known",                       {**ok, "IS-13Cf": F},                P, P, ("O-2", {"IS-13Cf": F})),
    ("H6 issuance in (E, d] known",                      {**ok, "IS-13Cf": F},                P, P, ("O-2", {"IS-13Cf": F})),
    ("H7 class record missing",                          ok,                                  P, U, ("O-2", {"IS-12C": U})),
    ("H8 award record missing",                          ok,                                  U, P, ("O-2", {"IS-11": U})),
    ("H9 scale contradiction established",               {**ok, "IS-13Cd": F},                P, P, ("O-2", {"IS-13Cd": F})),
    ("H10 precision not declared",                       {**ok, "IS-13Cb": U},                P, P, ("O-2", {"IS-13Cb": U})),
    ("H11 split known and class missing together",       {**ok, "IS-13Ce": F},                P, U, ("O-2", {"IS-13Ce": F, "IS-12C": U})),
    ("H12 no criterion for (E, d] yet (current state)",  {**ok, "IS-13Cd": U, "IS-13Ce": U, "IS-13Cf": U}, U, U,
     ("O-2", {"IS-13Cd": U, "IS-13Ce": U, "IS-13Cf": U, "IS-11": U, "IS-12C": U})),
]
print("\nA.3 acceptance cases: IS-13C | share element")
for name, sub, is11, is12c, expected in cases:
    got = share_element(sub, is11, is12c)
    assert got == expected, (name, got, expected)
    print(f"{name:50s} {is13c(sub):7s} | {got[0]:9s} {sorted(got[1].items())}")
print("all acceptance-case expectations hold")
```

### A.1–A.3 Output

```text
A.1 implied margin m*: proxy | verified count at E | true claims at d
S1 stable                                    15.0000% | 15.0000% | 15.0000%
S2 buyback 20 @10 in last month before E     16.8333% | 15.0000% | 15.0000%
S3 issuance 20 @10 in last month before E    13.1667% | 15.0000% | 15.0000%
S4 options 3 expire unexercised before E     15.3000% | 15.0000% | 15.0000%
S5 2:1 split after E, before d               10.0000% | 10.0000% | 15.0000%
S6 buyback 20 @8 after E, before d           15.0000% | 15.0000% | 14.6000%

A.2 S_E (us-gaap:CommonStockSharesOutstanding at E, entity-level) in the 13 originals:
  AVAILABLE: 8 ['AAPL', 'AMGN', 'HD', 'HON', 'JPM', 'SMG', 'TRV', 'UNH']
  DIMENSIONAL_ONLY: 1 ['WMT']
  ELEMENT_ABSENT: 4 ['DOW', 'JNJ', 'MCD', 'MRK']
  cases without V1 S_E that gain one in V2 at d1/d2: []; cases with a V2 S_E conflict: []
  M-3 total proxy error relative to S_E computed for 8 cases: min -0.100% (HD), max +4.644% (TRV)
  within reported precision: ['HD']
  offsetting components: ['AMGN', 'HD', 'SMG']
  M-2 diluted minus basic computed for 13 cases; non-zero in 12: ['AAPL', 'AMGN', 'HD', 'HON', 'JNJ', 'JPM', 'MCD', 'MRK', 'SMG', 'TRV', 'UNH', 'WMT']
  cases without S_E where issued and common treasury counts are both tagged: ['DOW', 'JNJ', 'MCD', 'MRK']

A.3 acceptance cases: IS-13C | share element
H1 verified stable count                           PASS    | SATISFIED []
H2 no admissible count at E                        UNKNOWN | O-2       [('IS-13Ca', 'UNKNOWN')]
H3 two admissible counts differ                    UNKNOWN | O-2       [('IS-13Cc', 'UNKNOWN')]
H4 2:1 split in (E, d], factor recorded            FAIL    | O-2       [('IS-13Ce', 'FAIL')]
H5 buyback in (E, d] known                         FAIL    | O-2       [('IS-13Cf', 'FAIL')]
H6 issuance in (E, d] known                        FAIL    | O-2       [('IS-13Cf', 'FAIL')]
H7 class record missing                            PASS    | O-2       [('IS-12C', 'UNKNOWN')]
H8 award record missing                            PASS    | O-2       [('IS-11', 'UNKNOWN')]
H9 scale contradiction established                 FAIL    | O-2       [('IS-13Cd', 'FAIL')]
H10 precision not declared                         UNKNOWN | O-2       [('IS-13Cb', 'UNKNOWN')]
H11 split known and class missing together         FAIL    | O-2       [('IS-12C', 'UNKNOWN'), ('IS-13Ce', 'FAIL')]
H12 no criterion for (E, d] yet (current state)    UNKNOWN | O-2       [('IS-11', 'UNKNOWN'), ('IS-12C', 'UNKNOWN'), ('IS-13Cd', 'UNKNOWN'), ('IS-13Ce', 'UNKNOWN'), ('IS-13Cf', 'UNKNOWN')]
all acceptance-case expectations hold
```

### What A.1 shows (synthetic)

| Case | What happens | Covered by |
|---|---|---|
| **S2–S4: errors inside the averaging period** | A late buyback, a late issuance, or options that expire before E make the proxy wrong: 16.8333%, 13.1667% and 15.3000% against 15.0000%. The verified count at E removes the error | Under IS-11, the count at E is all claims at E |
| **S5: a split after E** | The count at E does **not** remove the error: 10.0000% against 15.0000% | IS-13Ce |
| **S6: a buyback after E at a price other than the price on date d** | The count at E does **not** remove the error: 15.0000% against 14.6000% | IS-13Cf |

## Appendix B: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | §2.4, §6.2, Appendix A.2 (committed study artifacts); the accepted observations D-1 to D-5; Appendix A.1 (synthetic) |
| Proposed change | §3 to §5 |
| Alternative explanations | §2.1 (Alternative A). Other options considered and not proposed: a count at d (needs a roll-forward, P-7); the cover-page count (another date, P-3); pricing at E instead of d (changes the price convention, outside this RFC); dimensional or derived counts (P-2, P-3) |
| Historical cases affected | None. No stored `ExpectationsGap` or comparison exists (`internal_base_case` is always `None`, `reverse_dcf.py:2139`), and nothing is rewritten |
| Expected benefit | Comparisons whose share element does not depend on an untested proxy tolerance; refusal instead of approximation. No measured real-data benefit |
| Potential failure mode | Coverage (§7); two labelled implied values (§3.2); financing in (E, d] not addressed (§3.4, QD-7); IS-13Cf's strictness; the scale method verifies declarations, not truth |
| Simple baseline comparison | Alternative A and the current state (§1, §2.3) |
| Validation results | Appendix A reproduces every number and asserts the acceptance table |
| Hidden-test result | Not run. No VALIDATION or reserve evidence was read |
| Decision | Pending (§8) |
