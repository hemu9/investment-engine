# METHOD CHANGE RFC — Q2 Share Denominator for Implied-vs-Underwritten Comparisons

**Current status (2026-10-23 UTC): DESIGN APPROVED IN PART, for comparisons only, by the owner (§9). Criteria unresolved. Implementation unauthorized.**
- **Approved, as bounded comparison methodology:** QD-1 to QD-5 and QD-8 to QD-10. QD-5 approves a direction for scale verification only. QD-10 carries the owner's limits (§9.2).
- **Unresolved:**
  - QD-6, the absence-of-event standard;
  - QD-7, the non-share-financing policy;
  - the extraction rules for scale verification.

  Without the QD-6 standard and those rules, **no real comparison can pass** IS-13Cd, IS-13Ce or IS-13Cf.
- **Not authorized:**
  - data acquisition;
  - creating the manual records (P-8);
  - schemas, implementation and activation;
  - incorporating the amendments (AM-1 to AM-5) into adopted authority documents or the implementation plan.
- **Q2 remains unresolved** for standalone valuation and P2's per-share return.
- **Gates:** all unchanged.
- **Merge status:** this design record was merged into `master` as `ec2803d` (PR #43) on 2026-10-23. See §10 below and [`IMPLEMENTATION_PLAN.md` §10.13](IMPLEMENTATION_PLAN.md#1013-q2-share-denominator-for-implied-vs-underwritten-comparisons-owner-approval-2026-10-23-bounded-design-record-merged-2026-10-23-utc).
- **Incorporation (2026-10-24 UTC, at the owner's request; no new decision):** AM-1 to AM-4 are marked in place in the [accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) (IS-12, IS-13, "Which outcome each condition governs" and §10.4), and AM-5 in the [quality-first RFC](METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md) (P2, "Share denominator"). The combined current contract is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc). The "Not authorized" bullet above describes the position before that request. Data acquisition, the P-8 records, schemas, implementation and activation remain unauthorized, and QD-6, QD-7 and the scale-extraction rules remain unresolved.
- **QD-5 extraction design (clarification, 2026-10-25 UTC):** the scale-extraction rules are no longer undecided as design.
  - **Decided:** SD-11 (2026-10-24) narrows `SV-A` to markup-level declaration consistency, and SD-1 to SD-12 (2026-10-25) decide the design ([QD-5 RFC §15.1](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#151-decision-recorded-owner-2026-10-24), [§17](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#17-owner-decision-record-sd-1-to-sd-12-2026-10-25-utc)).
  - **Incorporated:** into [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc) on 2026-10-25 UTC, at the owner's request ([`IMPLEMENTATION_PLAN.md` §10.16](IMPLEMENTATION_PLAN.md#1016-qd-5-scale-extraction-sv-a-extraction-rules-owner-design-decision-2026-10-25-utc-bounded-design-and-research-record-merged-2026-10-25-utc)).
  - **Not changed:** this is design only. No real count's scale is established, and no comparison passes. Data acquisition, the P-8 records, schemas, implementation and activation remain unauthorized, and QD-6 and QD-7 remain unresolved.
  - **Dated history:** the "Unresolved" bullet above and the statements in §8.2 and §9 describe their own dates.

**Status at proposal (Revision 3, preserved):** **PROPOSED — UNAPPROVED.** Revision 3, 2026-10-23 UTC. This is a documentation proposal only. Everything below, through §8 and the appendices, is preserved as proposed, apart from the §9.3 qualification marked in place.

**What it is.** A proposal for one part of Q2: the share-claim measure of the **approved implied-vs-underwritten comparison**. The direction under consideration is the owner's:

> For the approved implied-versus-underwritten comparison, use a verified common-share count at the snapshot date, on the correct entity, class and split basis. If that count or the necessary coherence cannot be established, refuse the comparison. Do not silently fall back to the weighted-average proxy.

**What it is not.** It is not an approved U6 amendment, and it does not approve the direction's operational rules. It approves nothing.

**What it changes:** nothing. No authority document, code, schema, data, stored record or frozen research artifact is edited. Every "would amend" below is a proposal; the text it names stays in force until a separate owner decision.

**What it does not cover:**
- the standalone reverse DCF (`ExpectationsGap`), including its snapshot rule;
- U6's "materially unsuitable" test for standalone valuations;
- P2's per-share return (O-3/O-4);
- TTM (Q3).

**Revision history:**
- **Revision 1** (`81e00de`, draft PR #43) is preserved in git.
- **Revision 2** (`c26bc02`) corrects Revision 1 after the owner's review. Its corrections are listed in §0.
- **Revision 3** (this text) makes three bounded corrections after a further owner review. They are listed in §0.1.
- **Numerical examples:** those of Revision 1 (Appendix A.1 to A.3, §6.1 H1–H12) and Revision 2 (A.4) are unchanged. Their output is reproduced byte for byte as the first part of the Revision 3 output.

**Base:** `master` at `5c9bac045f4e152bcc83596cef82d8ead0394d46`. All line references are to that commit.

**Evidence used:** only completed, committed research:
- the Q2 brief: [`Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md`](Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md);
- the Stage 1 report: [`STAGE1_REPORT.md`](../diagnostics/q2_share_count_study/STAGE1_REPORT.md);
- the corrected outputs: [`corrected/`](../diagnostics/q2_share_count_study/corrected/);
- the owner-accepted pilot observations D-1 to D-5: [`OWNER_DISPOSITION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/OWNER_DISPOSITION.md).

No source was collected, no model was invoked, and no research queue was created. Every number is either read from committed artifacts or synthetic, and both kinds are reproduced by the script in Appendix A.

**Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, Q2 is unresolved, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

**Primary-source disclosure.** FASB ASC and SEC staff guidance were not read in this session. No rule here is presented as established by an accounting standard.

## 0. Revision 2 corrections

| # | Revision 1 | Correction |
|---|---|---|
| R2-1 | An event disclosed after T made a classification at T `UNKNOWN` (§3.5, H13) | **Withdrawn.** A disclosure after T is invisible at T and cannot affect a classification at T. Classification uses only eligible evidence. Where that evidence cannot meet an approved absence-of-event standard, the result is `UNKNOWN` for that reason. A later research evaluation with a later cutoff may classify differently; it does not rewrite the earlier one (§3.5) |
| R2-2 | IS-13Ce examined only events "after the presentation basis and on or before d" | **Defective.** When a later filing presents the count at E on a basis later than d, that interval is empty or reversed, and the rule passed vacuously. Compatibility is now required in both temporal directions, without rescaling (§3.1; counterexample in A.4) |
| R2-3 | The ordering of E, d and T was implicit | **Stated:** E ≤ d ≤ T (§3.0) |
| R2-4 | `OPERATIONAL_REPLAY_AS_OF` was described as reproducing a recorded classification | **Corrected.** Retrieving an immutable stored evaluation is distinct from `OPERATIONAL_REPLAY_AS_OF`, which selects records by recorded-time visibility and system supersession. The comparison stays research-only under IS-15 (§3.5) |
| R2-5 | P-1 required declared precision for admission, while IS-13Cb treated absent precision as a failure to establish the count. Values, precision declarations and the entity were not validated explicitly | **Reconciled.** The candidate set is defined first, then each candidate is validated, so invalid evidence is never filtered away silently. Counts must be finite and strictly positive, precision declarations must be valid, and the context entity must be bound to the issuer (§3.1) |
| R2-6 | "The declared `decimals`" implied one value | **Corrected.** Every precision declaration is kept with its provenance. None is selected, and the result does not depend on document order (§3.1) |
| R2-7 | EV = P·S + `NET_DEBT` omitted C6's adjustment lines | **Corrected.** The general approved relationship is shown with explicit signs. The simpler formula is labelled as the zero-adjustment special case, which the unchanged A.1 examples assume (§1) |
| R2-8 | E was implicitly established by the standalone snapshot rule, which needs the weighted-average proxy | **Corrected.** A comparison snapshot anchored without the proxy is proposed (SN-C, §3.0). The unchanged standalone rule is stated separately |
| R2-9 | IS-11 was described as making the count "every equity claim" | **Corrected.** That conclusion needs IS-11 together with IS-12C, IS-5, IS-9, IS-10 and C5/C6 (§3.1) |
| R2-10 | "B's coverage cannot be lower than A's" | **Made conditional.** It holds only if both alternatives use the same admissibility, validation, scale, class, split and event policies, which this RFC does not establish (§2.3) |
| R2-11 | Choosing a proxy-accuracy criterion was linked to choosing for coverage | **Withdrawn.** A criterion is an owner policy choice that the study does not determine (§2.1) |
| R2-12 | Alternative A's reconciliation was tied to increment-concept semantics | **Corrected.** Diluted minus basic is computable from the two weighted-average facts without interpreting a separately tagged increment concept (§2.1) |
| R2-13 | "5 of 13 have no admissible count" | **Limited** to the collected evidence at the study's cutoffs. Later admissible evidence could change it. The prediction about IS-11 exclusions is **withdrawn** (§2.4, §7) |
| R2-14 | A.3 was described as checking the acceptance table | **Relabelled.** A.3 checks only the aggregation of supplied statuses. A new A.4 adds illustrative checks of the evidence and temporal predicates, which are not a proof (Appendix A) |
| R2-15 | Borrowing and repayment were said to change the claims priced on date d | **Corrected.** Borrowing whose proceeds are held as cash, or repayment from cash, leaves `NET_DEBT` unchanged by itself. The cash movement matters. Non-share financing remains an explicit unresolved owner tradeoff (§3.4, QD-7) |

### 0.1 Revision 3 corrections

| # | Revision 2 | Correction |
|---|---|---|
| R3-1 | SN-C chose "the latest annual revenue period … that passes the existing approved revenue rules". That could skip a newer refused period and select an older usable one, contrary to the approved no-fallback behaviour | **Select, then validate.** E is the latest period end of the snapshot revenue metric visible at T, chosen before any check. The existing refusals then apply at that E, and none of them moves E backwards (§3.0; A.5) |
| R3-2 | The IS-13Cf text refused "every event changing the share count", while the A.4 sketch excluded `SPLIT`. A split in (E, d] with the count presented on the post-split basis passed both Ce and Cf with no stated rule | **One proposed contract (QD-10):** pure basis changes are handled by Ce only, and changes in economic claims by Cf. A basis event with other consideration, such as cash in lieu, is both. This is a proposed methodology choice, not an implementation detail. The consequence for a compatible retroactive presentation is stated in §3.1, with combined Ce/Cf examples in A.5 |
| R3-3 | A.4's `count_conditions` keyed defects by accession only, so two defective facts in one filing overwrote each other, and the reported defect depended on input order | **Per-candidate records.** Every candidate keeps its own diagnostic identity (accession, context id, fact id) and all of its reasons. The complete report is order-independent, and repeated facts within one filing remain one filing, not corroboration (§3.1; A.5). A.4 is preserved unchanged; A.5 supersedes this part of its sketch. This is diagnostic bookkeeping, not a schema |

## 1. Problem

**The approved bridge.** In the approved comparison (accounting RFC §20, §21), C6 states:

```text
equity value = EV − NET_DEBT_E + Σ_j a_j
```

- **Each a_j is a separately evidenced adjustment line with a sign.** It is positive if it increases the value available to the common shares, and negative if it decreases it, for example a quantified ineligible cash portion (accounting RFC §7.2, item 5).
- **An adjustment line never edits `NET_DEBT`.**

**The market-implied relationship.** The price on date d sets the market equity value at `P_d · S`, which gives:

```text
EV = P_d · S + NET_DEBT_E − Σ_j a_j
```

The comparison then solves the parameter held free under R-6.

**The zero-adjustment special case.** When there are no adjustment lines, `EV = P_d · S + NET_DEBT_E`. The Appendix A.1 examples assume that case; A.4 adds one with an adjustment.

**What S is today.** IS-13 says that "both sides use the same adopted U6 denominator proxy" ([accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) line 173). That proxy is the fiscal-period weighted-average diluted count (quality-first RFC P2, lines 194–198). §10.4 resolves the share element only when "the Q2 rules have been approved" and "the diagnostic positively satisfies every rule" (line 675).

**Why the share element is blocked:**
- no Q2 rule is approved;
- the owner approved analytical principles only (brief §8.1);
- the brief's analysis showed that rules depending on data or on undecided criteria cannot reach `PASS` (brief §6).

The share element of every comparison is therefore unresolved. Real comparisons are already blocked by other prerequisites as well (accounting RFC §21.3).

**The decision.** Should the comparison keep the weighted-average proxy and seek a suitability criterion for it? Or should it use a verified count at the snapshot date and refuse whenever that count cannot be established?

## 2. Two bounded alternatives

### 2.1 Alternative A: retain the U6 proxy and require an explicit suitability criterion

**What it keeps.** IS-13 and §10.4 stay as approved. The share element is resolved when the weighted-average proxy passes a Q2 diagnostic.

**What it would need:**
- approval of rules equivalent to the brief's S-1 to S-8;
- an **accuracy criterion at E** (brief D-2);
- a scale method (D-5);
- a change criterion for (E, d] (D-4);
- an evidentiary standard for "no event" (D-8);
- the reference count at E (brief S-2);
- the reconciliation components (brief §4.3).

**Computing the reconciliation does not require concept semantics.** Historical dilution is diluted minus basic, which is computable from the two weighted-average facts alone. That arithmetic does **not** require interpreting any separately tagged increment concept. Only a variant of A that relies on a tagged increment concept would inherit the qualification the owner attached to JNJ's increment tag (D-5).

**For:**
- one denominator everywhere: the standalone reverse DCF, P2's per-share return and the comparison;
- no amendment of IS-13, U6 or P2.

**Against:**
- **It needs an accuracy criterion.** The criterion is an owner policy choice. The completed study describes observed differences; it does not determine a criterion, and this RFC proposes none.
- **It needs a reference count at E.** Judging the proxy against the count at E (brief S-2, S-6) requires that count, so A carries B's data needs for the reference count.
- **The proxy's error is a known error for the claims at E.** Where IS-11, IS-12C and the bridge conditions hold (§3.1), the claims valued are the common shares outstanding at E. The proxy's timing drift and historical dilution are then error relative to those claims. Appendix A, S2–S4, shows 16.8333%, 13.1667% and 15.3000% under the proxy against 15.0000%.

### 2.2 Alternative B: a verified count at the snapshot date, with explicit refusal conditions

**The rule.** For comparisons only, the share-claim measure is a **verified count of common shares outstanding at the snapshot date E**, `S_E^v`, under the contract in §3.

**Refusal without fallback:**
- if the count, the comparison snapshot, or the count's split-basis compatibility with the price cannot be established, the comparison is `NOT_COMPARABLE` (O-2), with each unmet condition named;
- the weighted-average proxy is **never** used in a comparison, labelled or not, and it is not needed to establish E (SN-C, §3.0).

**For:**
- no accuracy criterion is needed;
- the count, revenue and `NET_DEBT` refer to the same instant E;
- it depends on one share concept.

**Against:**
- **Two share bases.** Comparisons and standalone valuations then use different share bases, which must be labelled (§3.2).
- **Problems it does not fix.** A count at E does not fix stale financing, dilution or splits after E. The contract must refuse those cases or state them as limitations (§3.4; Appendix A, S5 and S6).
- **Coverage is zero today.** It stays zero until data acquisition, authorized records and two criteria exist (§7).

### 2.3 The coverage relationship is conditional

**If** A and B adopted identical policies for each of the following:
- reference-count admissibility and validation (entity binding, values, precision);
- scale;
- class;
- split basis;
- events in (E, d];

**then** B's requirements would be A's minus the accuracy criterion, and every case passing A would pass B.

**This RFC does not establish that the policies are identical.**
- **S-1 to S-8 are unapproved** and differ in detail from §3. For example, the brief's S-7b would admit a known event under a change criterion, while IS-13Cf refuses every visible change in economic claims (QD-10).
- **The relationship is a conditional statement,** not a finding.

### 2.4 Recommendation: Alternative B, as the direction under consideration

**What the completed evidence supports.** These are descriptive findings about the DEVELOPMENT set of 13 issuers. The set was not randomly selected, and the findings hold for the collected evidence at the study's cutoffs d₁ and d₂.
- **The proxy is not the count at E.** In all 8 cases with both figures, the proxy differs from the count, by −0.100% (HD, within reported precision) to +4.644% (TRV). In 3 of the 8 (AMGN, HD, SMG), the components offset (Appendix A.2). Equality would not show precision (brief §8.1, item 4).
- **An entity-level count at E was available in 8 of the 13 original 10-Ks.** It was absent in 4 (DOW, JNJ, MCD, MRK) and dimensional only in 1 (WMT). No in-scope 10-Q visible at d₁ or d₂ supplied one, and no visible claim conflicted with an available one (Appendix A.2). Later admissible evidence, such as a later filing reporting the count at E as a comparative, could change this.
- **Tagged share values can be unscaled** (MCD, D-1), so scale needs verification.
- **The count at E may exist only on a dimension,** and a coarser count may exist under another concept and axis (WMT, D-3 and D-4).
- **Retroactive share-count changes appear as competing claims** (WMT's ×3 with a tagged split-ratio fact of 3; Stage 1 §4; cause not assigned). This is why IS-13Ce requires compatibility in both directions.

**What remains a policy judgment:**
- refusing rather than accepting proxy error under a criterion;
- the strictness of IS-13Cf;
- the absence-of-event standard (QD-6);
- the scale method (QD-5);
- the precision rule (QD-4);
- the non-share financing tradeoff (QD-7);
- comparison-only scope (§3.2).

**No tolerance is proposed or derived.** The observed range is descriptive and enters no rule.

## 3. Proposed contract (comparisons only)

### 3.0 Ordering and the comparison snapshot

**Ordering.** A comparison is defined only when **E ≤ d ≤ T**, where:
- E is the snapshot instant;
- d is the date of the unadjusted price;
- T is the research cutoff.

`d = E` is permitted. A price date after T, or a snapshot after d, is outside the comparison.

**SN-C, the proposed comparison snapshot (Revision 3).** E is selected first and validated second.

**1. Select.** E is the latest period end among the observations of the snapshot revenue metric that are visible under `RESEARCH_AS_OF(T)`. This is the annual `REVENUE` metric that the standalone rule uses, not a quarterly or TTM metric.
- The selection is made **before** any check.
- Observations whose identity is unresolved, whose values conflict, or whose base is unsuitable still count toward the selection.

**2. Validate at that E**, using the existing approved refusals unchanged:

| At E | Existing refusal | Status |
|---|---|---|
| Revenue identity missing, or a group mixing governed and non-governed members | `MISSING_PERIOD_IDENTITY` (`reverse_dcf.py:169-171`) | `INSUFFICIENT_EVIDENCE` |
| Differing revenue values | `VALUE_CONFLICT` (`:172`) | `CONFLICTING_EVIDENCE` |
| Equal values with differing verified identities | `REPORTED_IDENTITY_CONFLICT` (`:172-175`) | `CONFLICTING_EVIDENCE` |
| A base outside the approved policy, including a 370-day base | `UNSUITABLE_BASIS` (`:179-182`), "with no older anchor substituted" | `INSUFFICIENT_EVIDENCE` |
| No `NET_DEBT` at E | `INCOHERENT_SNAPSHOT` (`:152-156`), with "NO fallback to an older 'complete' period" | `INSUFFICIENT_EVIDENCE` |

**3. Use.** If validation passes:
- `NET_DEBT` is resolved at E (IS-9);
- `S_E^v` is the count at E (§3.1);
- R_0 is that revenue (R-6);
- **the weighted-average proxy is neither needed nor consulted.**

**No fallback.** None of the refusals moves E backwards. Removing the proxy from comparison anchoring introduces no fallback to an older period. If validation fails:
- every IS-13C sub-condition is `UNKNOWN`, with the reason `SNAPSHOT_NOT_ESTABLISHED` and the existing refusal named;
- the existing accounting reasons, such as IS-9, record their own failures.

**The only difference from the standalone rule** is that diluted-share period ends take no part in selecting E.

**The standalone snapshot is unchanged.** The standalone reverse DCF keeps its approved S0b-2 rule: the anchor is "the latest reported period-end among the repository-resolved DURATION inputs (revenue, diluted shares)", and every input must exist at that anchor (`reverse_dcf.py:123-126`). A missing proxy is therefore `INCOHERENT_SNAPSHOT` for a standalone valuation, but does not block a comparison (A.4).

### 3.1 The share element: IS-12C and IS-13C

**Proposed scope.** For comparison outcomes (O-1/O-2) **only**, IS-12 would be read as **IS-12C**, and IS-13 would be replaced by **IS-13C**. IS-12 and IS-13 as approved continue to govern P2's per-share return (O-3/O-4) unchanged (§3.2).

**Statuses.** These use the approved condition vocabulary only (accounting RFC line 236): `PASS`, `FAIL` or `UNKNOWN`, and only `PASS` satisfies a condition.

**Combination rule.** IS-13C is:
- `FAIL` if any sub-condition is `FAIL`;
- otherwise `UNKNOWN` if any is `UNKNOWN`;
- otherwise `PASS`.

O-2 names every sub-condition that is not `PASS`, with its reasons. No new status is introduced.

**IS-12C. Class.** There is a single class of common stock, established by an authorized, source-grounded record.
- IS-12's averaging-period split clause does not apply to comparisons.
- IS-13Ce governs split compatibility instead.

**The candidate set, defined before any validation.** `K(E, T)` is every fact visible under `RESEARCH_AS_OF(T)` that:
- is tagged `us-gaap:CommonStockSharesOutstanding`;
- has context instant E;
- has no dimension of any kind;
- appears in a 10-K, 10-K/A, 10-Q or 10-Q/A for which the issuer is a registrant.

Nothing outside K is a candidate. A count at another date, a dimensional fact, another concept or a derived count is never substituted. Nothing inside K is dropped silently.

**Validation of each candidate.** Every candidate keeps its own record:
- **its diagnostic identity:** accession, context id, and fact id or document location;
- **all of its reasons.**

Records are never keyed by accession alone. Two facts in one filing, defective or not, stay as two records, and one candidate can carry several reasons. The complete report does not depend on input order. Repeated facts within one filing are recorded individually but count as one filing. They are not corroboration (A.5). This is diagnostic bookkeeping, not a schema.

| Check | Valid when | Defect reason |
|---|---|---|
| **Entity binding** | The context's entity identifier, under the SEC CIK scheme, equals the issuer's CIK, **and** the priced security is mapped to that issuer. A dimensionless fact in a filing for which the issuer is a registrant is **not**, by itself, that binding (combined filings carry several registrants) | `ENTITY_NOT_BOUND`: recorded and kept visible; not counted as the issuer's claim. `SECURITY_MAPPING_UNESTABLISHED` if the priced security is not mapped to the issuer |
| **Value** | A finite, strictly positive decimal number; not nil | `VALUE_NOT_FINITE_POSITIVE` (zero, negative, NaN or infinite) or `VALUE_MALFORMED` (non-numeric, or nil) |
| **Unit** | A pure share count (`xbrli:shares`) | `UNIT_NOT_SHARES` |
| **Precision** | A `decimals` attribute whose value is an integer or `INF` | `PRECISION_MISSING` if absent; `PRECISION_MALFORMED` for any other form, including a `precision` attribute alone |

**IS-13C sub-conditions:**

| Sub-condition | `PASS` | `FAIL` | `UNKNOWN` |
|---|---|---|---|
| **IS-13Ca** Bound candidate | At least one candidate passes entity binding | — | No candidate, only unbound candidates, or an unestablished security mapping; each reason recorded |
| **IS-13Cb** Valid evidence | Every bound candidate passes the value, unit and precision checks | — | Any bound candidate has a defect. Every defect stays visible, and other valid candidates do not override it. Defective evidence is not an established wrong count, so it is never `FAIL` |
| **IS-13Cc** Agreement | IS-13Cb is `PASS`, and every valid bound candidate has one numeric value on exact comparison ("100" equals "100.0") | — | Values differ. The conflict detail is kept, and no latest-filed-wins rule applies (Option D, U8) |
| **IS-13Cd** Scale | Verified by the approved method (QD-5) | A scale contradiction is established | No approved method, or its inputs are absent |
| **IS-13Ce** Split basis | (i) The presentation basis date b of every agreeing candidate is established from its presenting filing, **and** (ii) no basis-changing event (split, reverse split, stock dividend, including one with other consideration such as cash in lieu) took effect in **(min(b, d), max(b, d)]**. That holds trivially when b = d, and otherwise is established from eligible evidence under an approved absence-of-event standard (QD-6) | A basis-changing event that took effect in that interval is visible at T, **in either direction**: b < d (a count on an older basis than the price) or b > d (a count presented retroactively on a basis later than the price). **No rescaling** (brief §8.1, item 6) | b is not established; candidates have incompatible bases; or the eligible evidence does not meet an approved absence standard (reason: `ABSENCE_STANDARD_NOT_MET`) |
| **IS-13Cf** No intervening change in economic claims | No event changing the holders' economic claims took effect in (E, d], established from eligible evidence under an approved absence-of-event standard (QD-6). Such events are: issuance, including award settlement, option exercise and conversion; a buyback; any other change in shares outstanding that is not a **pure basis change**; a basis event with other consideration, such as cash in lieu; and any new potentially dilutive instrument. A pure basis change is governed by IS-13Ce only (QD-10) | Such an event, effective in (E, d], is visible at T. **No roll-forward and no assessment of its size** | The eligible evidence does not meet an approved absence standard (`ABSENCE_STANDARD_NOT_MET`). This is never because of evidence that became public after T, which is invisible at T |

**Pure basis changes and claims changes (QD-10, proposed).**
- **What a pure basis change is:** a split, reverse split or stock dividend of the single class (IS-12C) that changes every holder's shares by the same factor, with no cash or other consideration. It changes the unit in which claims are counted, not the claims themselves.
- **Where each kind is handled:** pure basis changes are handled only by IS-13Ce, which tests basis compatibility. Changes in economic claims are handled only by IS-13Cf. An event that is both, for example a reverse split with cash paid in lieu of fractional shares, is tested by both.
- **The consequence.** Suppose a split took effect in (E, d], and the presenting filing shows the count at E on the post-split basis (b ≥ the split date), with no basis-changing event in (min(b, d), max(b, d)]. Then:
  - the count is already on the price's basis, so IS-13Ce can `PASS`;
  - IS-13Cf does not refuse, because the split changed no claim.

  The filer's own presentation supplies the basis. The engine rescales nothing, and nothing is rolled forward. The same split with the count presented as of E (b = E) still fails IS-13Ce. A.5 shows both cases, and their combinations with buybacks and cash in lieu.
- **The alternative, not proposed:** refusing every share-count change in IS-13Cf, splits included. It would also refuse the compatible retroactive presentation, although that count measures the claims priced on date d. The cost is coverage. *(Qualified at the owner decision, §9.3.)* It offers no gain in correctness **only if** the event's classification as a pure basis change and the count's basis compatibility are correctly established from eligible evidence, because IS-13Ce then already refuses incompatible bases. This is a conditional design argument, not a general empirical finding.
- **Restrictions that stay:** no rescaling and no roll-forward, under both alternatives.

**The presentation basis date b.** This is the latest date whose basis-changing events the presented count reflects:
- **b = E** for a count presented as of E;
- **b > E** when the presenting filing retroactively adjusts the count for a later event. Such a b may also be later than d.

**What `S_E^v` is.** When IS-13C is `PASS`:
- its value is the agreed numeric value;
- its precision is the **set** of declarations of the agreeing candidates, each with its candidate's diagnostic identity. None is selected, and the set does not depend on document order;
- equal values with different declarations are recorded as `DIFFERING_PRECISION_DECLARATIONS`, a note that is not resolved;
- no tolerance is applied.

**How the comparison uses it.** Its reverse-DCF evaluation uses `S_E^v` as S, with:
- the branch's fixed parameters (R-6);
- revenue and `NET_DEBT` at E (SN-C);
- the C6 adjustment lines;
- the unadjusted price on date d. The existing price-basis rule, which refuses split-adjusted or unknown-basis prices, is unchanged.

**What makes `S_E^v` the common-equity claim being valued.** IS-11 alone does not. All of the following are needed together:
- **IS-11:** no potentially dilutive instruments outstanding at E;
- **IS-12C:** a single class;
- **IS-5:** no debt-like claim outside `NET_DEBT`'s debt representation;
- **the scope exclusions** of preferred stock, non-controlling interests and similar claims (accounting RFC §7.1: "outside the initial scope (IS-5, IS-11)");
- **IS-9 and IS-10:** `NET_DEBT` solved, and cash eligibility established;
- **C5 and C6:** no claim counted twice or omitted, with evidenced adjustment lines.

If any of these is not `PASS`, the comparison is already O-2 under the approved rules.

### 3.2 What stays as it is: standalone valuation, P2's per-share return, U6

**The standalone reverse DCF** keeps the U6/P2 weighted-average proxy, its snapshot rule (§3.0) and its existing refusals. The standalone meaning of U6's "materially unsuitable", and the standalone treatment of missing evidence (brief D-3), **remain open**.

**P2's per-share return (O-3/O-4) and its initial share basis.** P2's starting state and share denominator (quality-first RFC lines 183–198) and IS-12/IS-13 as approved (accounting RFC line 202) are unchanged. The per-share return still needs Q2's proxy rules.

**Is comparison-only adoption coherent?** Yes, for three reasons:
- **The comparison runs its own evaluation.** It already makes its own reverse-DCF evaluation with the branch's fixed parameters (R-6, accounting RFC §21.1).
- **The two outputs are independent by approved rule.** The comparison and the per-share return are "never combined into one figure" (line 260).
- **Shares enter only the market side of an R-6 comparison.** The branch's parameters are enterprise-level, and shares enter through `P_d · S`. C1's declared share-claim measure would be `S_E^v` for the comparison.

**The cost of comparison-only adoption:**
- **Two implied values.** For one issuer and snapshot, the standalone gap and the comparison can give different implied values. They must be separately labelled and never merged or substituted for each other.
- **Two share bases within one branch,** also labelled.
- **Possible later alignments.** Aligning P2's per-share return, or the standalone snapshot, with this contract would be a separate proposal.

### 3.3 The contract, by attribute

| Attribute | Rule |
|---|---|
| **Entity** | Context entity identifier equals the issuer's CIK, and the priced security is mapped to the issuer. Non-dimensional only |
| **Class** | A single class, by authorized record (IS-12C) |
| **Date** | Exactly E under SN-C. Never another date |
| **Ordering** | E ≤ d ≤ T |
| **Value** | Finite and strictly positive |
| **Units** | `xbrli:shares`. Scale is verified separately (IS-13Cd); the scale attribute, presentation units and declared unit are never inferred from one another (D-1) |
| **Precision** | Every declaration is kept with its provenance. A missing or malformed declaration is a visible `UNKNOWN` reason. No threshold applies |
| **Split basis** | Compatibility in both directions between b and d, without rescaling (IS-13Ce). Pure basis changes are handled only here (QD-10) |
| **Malformed evidence** | Recorded and blocking: IS-13Cb `UNKNOWN`. Never filtered silently |
| **Missing evidence** | `UNKNOWN`, with a reason |
| **Contradictory evidence** | Differing values → IS-13Cc `UNKNOWN`. Conflicting split or event evidence → `UNKNOWN`. A conflict is never resolved by recency, precision, document order or source rank |
| **Events in (E, d]** | A visible change in economic claims → `FAIL` (IS-13Cf). Otherwise `PASS` only under an approved absence standard applied to eligible evidence |
| **Snapshot** | Select the latest revenue period end at T, then validate it with the existing refusals. No fallback (SN-C) |
| **Diagnostic records** | One per candidate, with identity and all reasons. Order-independent (§3.1) |
| **Potentially dilutive instruments** | At E: IS-11 (unchanged). New in (E, d]: IS-13Cf |
| **Bridge** | C6 adjustment lines with explicit signs (§1) |
| **Point in time** | `RESEARCH_AS_OF(T)` only (§3.5) |

### 3.4 What a count at the snapshot date does not solve

| Limitation | Why it remains | Handling |
|---|---|---|
| **Stale share count** | The price on date d reflects claims at d; `S_E^v` reflects claims at E (A.1, S6: 15.0000% against 14.6000%) | IS-13Cf refuses on any visible change in economic claims (QD-10). Without an approved absence standard, `UNKNOWN`. No roll-forward |
| **Non-share financing in (E, d]** | `NET_DEBT` is at E. Borrowing whose proceeds are held as cash, or repayment from cash, changes debt and cash by equal amounts and **leaves `NET_DEBT` unchanged by itself**. What changes the claims priced at d is cash leaving the entity, or claims changing without an offsetting cash balance. Examples: distributions, acquisitions or other uses of cash (including debt-funded ones), and non-cash claims | **Unresolved owner tradeoff (QD-7).** This RFC adds no rule. The comparison must not be described as free of this bias |
| **Dilution after E** | Instruments granted after E create claims at d that are absent from `S_E^v` | IS-13Cf |
| **Split basis** | A count can be on a different basis from the unadjusted price, in either direction (A.1, S5; A.4) | IS-13Ce |
| **Scale and tagging** | A tag can be mis-scaled (D-1) | IS-13Cd |
| **Precision** | Declared precision limits what equality shows | Recorded, not thresholded |

**IS-13Cf is deliberately strict.** Accepting small events would need a change criterion (brief D-4), which remains undecided.

### 3.5 Point-in-time semantics

**The comparison is research-only.** IS-15 requires every comparison input to be read under `RESEARCH_AS_OF(T)`. This RFC keeps that requirement and redefines neither mode ([`data_model.md`](data_model.md) §2.1).

**Under `RESEARCH_AS_OF(T)`:**
- **Visibility:** an item is visible only if its conservative public availability (the latest plausible bound) is ≤ T.
- **Ineligible evidence:** evidence that became public after T is ineligible. It cannot make a classification at T `PASS`, `FAIL` or `UNKNOWN`.
- **Absence standard:** the standard applies only to eligible evidence. Where that evidence cannot meet an approved standard, the result is `UNKNOWN` for that reason.
- **Backfill:** evidence public before T but recorded by this system after T is eligible, whenever the evaluation is run (A.4).
- **Restatements:** a restated count public by T is a competing claim (IS-13Cc).

**A later cutoff is a separate evaluation.** A research evaluation with a later cutoff T′ can see disclosures made in (T, T′] and may classify differently. That is a separate evaluation, stored append-only. It does not rewrite or invalidate the classification at T.

**Retrieval is not replay.** Retrieving an immutable stored comparison returns exactly what was stored. `OPERATIONAL_REPLAY_AS_OF(T)` is a different query: it selects records by `recorded_at` ≤ T and system supersession. It would exclude evidence backfilled after T, and could therefore give a different classification from the research evaluation (A.4).

**No replay-mode comparison is proposed.** Using `OPERATIONAL_REPLAY_AS_OF` for comparisons would need a separate, explicit proposal.

## 4. Source admissibility

**The accepted observations authorize nothing beyond documentation.** The owner accepted the MCD, WMT and JNJ observations (D-1 to D-5) as narrow, cited documentation only. They do **not** authorize general rescaling, dimensional aggregation, concept substitution or normalization.

| Path | Description | Status |
|---|---|---|
| **P-1** | The §3.1 candidate path: non-dimensional `us-gaap:CommonStockSharesOutstanding` at instant E, in a 10-K, 10-K/A, 10-Q or 10-Q/A for which the issuer is a registrant, public by T. Validation (entity, value, unit, precision) follows admission | **The only candidate path.** **Acquiring it needs separate authorization.** Production does not ingest the concept (`market_data.py:263`). The companyconcept API carries no `decimals` ([`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §1.1), so its candidates would carry `PRECISION_MISSING` (IS-13Cb `UNKNOWN`, visible). The study's XBRL instances carried `decimals` and the context entity |
| **P-2** | Dimensional facts on any axis (for example WMT, D-3) | **Not admissible** without a proposal resolving member semantics and a no-aggregation rule |
| **P-3** | Concept substitution: `us-gaap:SharesOutstanding` on a class axis (D-4); `dei:EntityCommonStockSharesOutstanding` (another date); issued minus treasury (tagged in DOW, JNJ, MCD and MRK, A.2) | **Not admissible**; each needs its own proposal |
| **P-4** | Rescaling: correcting a tag's scale, inferring scale from presentation, applying a split factor | **Not admissible** (brief §8.1, item 6; D-1) |
| **P-5** | A count derived from EPS | **Not admissible** (brief §4.4) |
| **P-6** | Counts read from narrative text or by a model, including the pilot readings | **Not admissible** |
| **P-7** | Roll-forward to d | **Not admissible** (brief §1.2) |
| **P-8** | Authorized, source-grounded manual records: class, awards at E, presentation basis b, split and event evidence, and the security mapping | **Required for `PASS`; not authorized here** (accounting RFC §4) |

## 5. Every authority change required

**Changes this RFC would make, each needing approval:**

| # | Text | Where | Current status | Proposed change |
|---|---|---|---|---|
| AM-1 | IS-13 | Accounting RFC line 173 | Approved (AC-2) | For **comparisons only**, replace with IS-13C (§3.1). Unchanged for the per-share return |
| AM-2 | §10.4 | Accounting RFC line 675 | Approved by reference in IS-13 | Kept for the per-share return. For comparisons, the share element is resolved only by SN-C, IS-11, IS-12C and IS-13C |
| AM-3 | IS-12 | Accounting RFC line 172 | Approved | For comparisons only, read as IS-12C. Unchanged for the per-share return |
| AM-4 | "Which outcome each condition governs" | Accounting RFC lines 200–202 | Approved | Comparison: IS-1 to IS-11, IS-12C, IS-13C and IS-14 to IS-16, with the comparison snapshot SN-C and the ordering E ≤ d ≤ T. Per-share return: IS-1 to IS-18, unchanged |
| AM-5 | P2 "Starting state" and "Share denominator" | Quality-first RFC lines 183–198 | Approved; v2.5 inactive | Add two cross-reference sentences: "An implied-vs-underwritten comparison anchors its snapshot without the weighted-average proxy (SN-C)" and "its share-claim measure is the verified snapshot-date count under the comparison's IS-13C". The standalone snapshot rule and the proxy's role in standalone valuation and in the per-share return are unchanged |

**Unchanged by this RFC, with the consequence noted:**

| Text | Where | Consequence |
|---|---|---|
| U6 | Quality-first RFC line 60 | Unchanged. The standalone "materially unsuitable" test stays undefined, so Q2 stays open for standalone use |
| Standalone S0b-2 snapshot rule | `reverse_dcf.py:123-126`; quality-first D13 | Unchanged |
| K12 (never accepted) | Quality-first RFC line 465 | Superseded for comparisons if this RFC is approved; unchanged otherwise |
| S0 §2.2 Q2 rules | [`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) lines 147–158 | Pending for standalone use and the per-share return. Their "missing data → never suitable" and point-in-time principles carry into IS-13C |
| Brief §8.1 principles | Q2 brief lines 606–619 | Preserved. D-6 governs the proxy wherever it is used, and does not bear on the comparison's denominator under B (QD-9) |
| C2, C5, C6 | Accounting RFC lines 221–232 | Unchanged. §1 shows C6's signs explicitly |
| IS-5, IS-9, IS-10, IS-11, IS-15 | Accounting RFC §4 | Unchanged. §3.1 relies on them |
| AC-9 outcome rules; identifiability pass-through | Accounting RFC §5.1, §21.3; ENGINE_SPEC §81.6 | Unchanged |
| ENGINE_SPEC §81.2 split factors | ENGINE_SPEC line 3663; `identity.py:78` | Still unimplemented. IS-13Ce needs evidence (P-8), not factors |
| `data_model.md` §2.1 point-in-time modes | — | Not redefined |
| `IMPLEMENTATION_PLAN.md`, `ENGINE_SPEC.md`, the quality-first RFC, `S0_DECISION_REQUEST.md` | — | Not edited |

## 6. Acceptance cases

### 6.1 Hypothetical expected outcomes (synthetic)

**What A.3 checks.** A.3 checks only that the combination rule aggregates **supplied** sub-condition statuses as tabled. It does not verify that raw evidence earns those statuses.

**What A.4 checks.** A.4 illustrates, on synthetic evidence, the predicates that would assign the statuses. It is not a proof that the rules are complete or correct.

**Rows H1 to H12** are unchanged from Revision 1. In each row, the other comparison conditions, R-1 and R-6 are assumed satisfied.

| # | Case | Inputs | IS-13C | Share element |
|---|---|---|---|---|
| H1 | Verified stable count | One bound, valid count at E; scale verified; b established; compatibility and no-event established under an approved standard; IS-11 and IS-12C `PASS` | `PASS` | Satisfied |
| H2 | Missing count | No bound candidate at E | `UNKNOWN` (Ca) | O-2. The proxy is not used and no other-date count is substituted |
| H3 | Competing counts | Two valid bound counts at E differ | `UNKNOWN` (Cc) | O-2. No latest-filed-wins |
| H4 | Split, count older than price | A 2-for-1 split effective in (E, d]; the count presented as of E (b = E) | `FAIL` (Ce) | O-2. No rescaling |
| H5 | Intervening buyback | Visible at T, effective in (E, d] | `FAIL` (Cf) | O-2 |
| H6 | Intervening issuance | Visible at T, effective in (E, d] | `FAIL` (Cf) | O-2 |
| H7 | Unresolved class | No class record | `PASS` | O-2 (IS-12C `UNKNOWN`) |
| H8 | Unresolved awards | No award record at E | `PASS` | O-2 (IS-11 `UNKNOWN`) |
| H9 | Scale contradiction | The approved method establishes one | `FAIL` (Cd) | O-2 |
| H10 | Missing precision | A bound candidate has no `decimals` | `UNKNOWN` (Cb, `PRECISION_MISSING` visible) | O-2 |
| H11 | Simultaneous | H4 and H7 together | `FAIL` (Ce) | O-2, naming both |
| H12 | Current state | No scale method, no absence standard, no class or award records | `UNKNOWN` (Cd, Ce, Cf) | O-2, naming all five |

**Further cases, illustrated in A.4.** Statuses are on synthetic evidence. Where a "standard met" appears, it assumes an approved absence standard, and no such standard exists.
- **Count newer than price:** a later filing, public by T, presents the count at E on the post-split basis of a split that took effect after d (E < d < split ≤ b). Revision 1's rule passes vacuously. Revision 2 gives `FAIL` (Ce).
- **Late-public event:** an event effective in (E, d] but public after T is invisible at T. The result is `PASS` if eligible evidence meets a standard, and `UNKNOWN` (`ABSENCE_STANDARD_NOT_MET`) otherwise. A later cutoff gives `FAIL` as a separate evaluation.
- **Late-recorded backfill:** public before T, recorded after T. Visible under `RESEARCH_AS_OF(T)`, so `FAIL`. Shown not visible under `OPERATIONAL_REPLAY_AS_OF(T)`, for illustration only.
- **Invalid counts:** zero, negative, NaN, infinite or non-numeric values give IS-13Cb `UNKNOWN`, with the defect visible.
- **Entity mismatch:** an unbound candidate is recorded. IS-13Ca is `UNKNOWN` if it is the only candidate.
- **Equal values, different precision declarations:** both are kept with provenance, the result is identical in both orders, and Cc is `PASS`.
- **No proxy:** the comparison snapshot and count are established; the unchanged standalone rule is incoherent.
- **A C6 adjustment of −50:** the implied EV rises from 1,500 to 1,550, and the implied margin from 15.0000% to 15.5000%.

**Revision 3 cases, illustrated in A.5:**
- **Snapshot anchor:** a newer period that is refused stays the anchor, and the snapshot is refused with the existing reason:
  - a 370-day base beside an older usable year → `UNSUITABLE_BASIS`;
  - an unresolved identity → `MISSING_PERIOD_IDENTITY`;
  - conflicting values → `VALUE_CONFLICT`;
  - equal values with differing identities → `REPORTED_IDENTITY_CONFLICT`;
  - missing `NET_DEBT` at the latest anchor → `INCOHERENT_SNAPSHOT`.

  In every case E stays at the newer period end. Revision 2's wording would have fallen back to the older year.
- **Ce and Cf combined,** with an approved standard assumed:

  | Case | Ce | Cf | Combined |
  |---|---|---|---|
  | A split in (E, d], count presented post-split, b ≥ d | `PASS` | `PASS` | `PASS` |
  | The same split, count as of E | `FAIL` | `PASS` | `FAIL` |
  | A reverse split with cash in lieu, count post-split | `PASS` | `FAIL` | `FAIL` |
  | A split plus a buyback | `PASS` | `FAIL` | `FAIL` |
  | Without an approved standard | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` |

  The non-proposed literal alternative would give `FAIL` for the first case.
- **Defect records:**
  - a zero value and a missing precision on two facts in one filing are both kept, in either order;
  - three defects on one candidate are all kept;
  - repeated facts in one filing give identical reports in all six orders, and count as one filing.

### 6.2 Observed study results (descriptive; not expected outcomes)

This applies the proposed contract to what the completed study observed, at its cutoffs. It is not a result of any run.

| Observed | Source | What the contract would record from this evidence |
|---|---|---|
| MCD, DOW, JNJ, MRK: no entity-level count at E in the collected filings | Stage 1 §3; A.2 | IS-13Ca `UNKNOWN`. Issued minus treasury is not a candidate (P-3) |
| WMT: the count at E is only dimensional (D-3); the narrative count is on a class axis under another concept (D-4) | D-3, D-4 | IS-13Ca `UNKNOWN` (P-2, P-3) |
| AAPL, AMGN, HD, HON, JPM, SMG, TRV, UNH: an entity-level count at E (non-dimensional, context entity matching the CIK under the study's rule), `decimals` declared, no competing value | A.2; `study.py` entity rule | IS-13Ca to IS-13Cc could be `PASS` on instance evidence, if the security mapping is established. IS-13Cd to IS-13Cf, IS-11 and IS-12C stay `UNKNOWN` |

**On the collected evidence, none of the 13 would satisfy the share element.** That matches H12 and the already-blocked status of real comparisons.

## 7. Coverage cost

**Now:** zero comparisons under either alternative. Real comparisons are already blocked by IS-1 to IS-8, IS-10 to IS-12, IS-16 and R-1 (accounting RFC §21.3).

**In the DEVELOPMENT set, at the study's cutoffs:**
- 5 of 13 had no candidate count at E in the collected evidence;
- 8 of 13 had one.

This is descriptive, not an estimate for any population. Later admissible evidence could change it.

**After approval:** coverage stays zero until all of the following exist:
1. P-1 acquisition with declared precision;
2. the QD-5 scale method and its extraction rules;
3. the QD-6 absence standard;
4. the P-8 records.

**Relative cost:** see the conditional statement in §2.3.

## 8. Owner decision

### 8.1 Methodology decisions requested

| # | Decision | Recommendation |
|---|---|---|
| **QD-1** | Direction: Alternative B for comparisons, as the direction to adopt. Alternative A rejected for comparison scope | Approve the direction |
| **QD-2** | The contract: ordering E ≤ d ≤ T; SN-C as select-then-validate, with the existing refusals and no fallback to an older period; the K(E, T) candidate set; per-candidate validation records; IS-12C; IS-13Ca–IS-13Cf, including bidirectional split compatibility; the combination rule; no fallback to the proxy; AM-1 to AM-4 | Approve |
| **QD-3** | Comparison-only scope: AM-5. The standalone snapshot and proxy, U6, and P2's per-share return are unchanged. The two implied values are labelled and never merged | Approve |
| **QD-4** | Precision: missing or malformed `decimals` makes IS-13Cb `UNKNOWN`, with the reason visible. Differing declarations on equal values are kept, not resolved | Approve. Consequence: P-1 needs an acquisition path that carries `decimals` |
| **QD-5** | Scale method: presentation consistency, `SV-A` | Approve in principle, with extraction rules as a separate proposal. Until then, IS-13Cd is `UNKNOWN`. Reject `SV-B` |
| **QD-6** | The absence-of-event standard for IS-13Ce and IS-13Cf, applied to eligible evidence only | **Leave unapproved.** Visible events still `FAIL`, and everything else is `UNKNOWN` (`ABSENCE_STANDARD_NOT_MET`). No comparison can pass until a standard is approved separately |
| **QD-7** | Non-share financing in (E, d], where cash leaves the entity or claims change without an offsetting cash balance | **An unresolved owner tradeoff; no recommendation.** The options are below |
| **QD-8** | Source admissibility (§4): P-1 is the only candidate path; P-2 to P-7 are excluded pending their own proposals; P-8 is required but not authorized | Approve |
| **QD-9** | D-6 governs the proxy wherever it is used, and does not bear on the comparison's denominator | Confirm |
| **QD-10** | Splits across Ce and Cf: pure basis changes are handled only by IS-13Ce, changes in economic claims only by IS-13Cf, and mixed events by both. The alternative is refusing every share-count change, splits included, in IS-13Cf | Approve the separation. Consequence: a count that the filer presents retroactively on the price's basis can pass without rescaling. The literal alternative refuses it, at a cost in coverage, and *(qualified, §9.3)* with no gain in correctness only if classification and basis compatibility are correctly established. No rescaling and no roll-forward under either |

**The two scale methods in QD-5:**
- **`SV-A`, presentation consistency.** The count's inline `scale` attribute agrees with the stated presentation unit of the statement in which it is displayed, and displayed value × 10^scale equals the tagged value. It is deterministic, has no tolerance, and verifies declarations, not truth.
  - *(Pointer, 2026-10-25 UTC: SD-11 (2026-10-24) later narrowed this definition to markup-level declaration consistency. "Displayed" is read as source-text eligible under the extraction policy, never visible, legible or historically available ([QD-5 RFC §15.1](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#151-decision-recorded-owner-2026-10-24), [§15.2](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#152-c-sv-as-narrowed-the-current-proposed-claim); design decided in [§17](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md#17-owner-decision-record-sd-1-to-sd-12-2026-10-25-utc)). The definition above is preserved as proposed.)*
- **`SV-B`, a magnitude bound** against other share quantities in the same filing. Its bound would be a judgment, which this RFC does not propose.

**The QD-7 options:**

| Option | What it does | Cost |
|---|---|---|
| (a) | Leave it as a stated limitation | Keeps coverage, but the comparison can carry bias from such events |
| (b) | Add a refusal for visible events of defined kinds | Needs event definitions and the QD-6 standard, and reduces coverage further |
| (c) | Roll `NET_DEBT` forward | Not admissible without its own proposal |

### 8.2 Separate, later, each needing its own authorization

- **Data acquisition:** P-1 with declared precision and context entity; the inline documents for `SV-A`; split and event evidence.
- **P-8 records:** class, awards at E, presentation basis, events, and the security mapping.
- **Criteria:** the QD-6 standard and the `SV-A` extraction rules.
- **Schema (D17).**
- **Implementation and activation.**
- **Incorporation** of approved amendments into the quality-first RFC, `S0_DECISION_REQUEST.md` and `ENGINE_SPEC.md`.
- **Any standalone Q2 policy,** any per-share-return or standalone-snapshot alignment, and any proposal for P-2 to P-7 or for a replay-mode comparison.

### 8.3 The smallest coherent implementation slice after approval (not begun)

**What it would be.** A pure, deterministic evaluator of SN-C (select, then validate), IS-12C and IS-13Ca–IS-13Cf:
- **Input:** in-memory typed records of candidate facts, each with its diagnostic identity; events with their kind (pure basis change or claims change), effective, public and recorded dates; presentation bases; and optional authorized records.
- **Output:** the statuses and reasons.
- **Tests:** synthetic tests covering §6.1 and the A.4 and A.5 cases.

**What it would not include:**
- no ingestion, persistence or schema;
- no wiring into `ExpectationsGap` or into any comparison;
- shadow use only.

**How it would behave.** It would return `UNKNOWN` for every real issuer until the §8.2 items exist.

**What it needs first:** approval of QD-1 to QD-3, plus a separate implementation authorization.

### 8.4 What approving this RFC would mean, and would not

**It would mean:** comparisons stop depending on the weighted-average proxy, even to anchor their snapshot. They gain a defined share element that refuses rather than approximates.

**It would not authorize:**
- any change to the standalone reverse DCF or its snapshot, U6's standalone test, P2's per-share return or TTM;
- any tolerance, threshold, normalization, rescaling, roll-forward, dimensional aggregation or concept substitution;
- any data acquisition, record, schema, implementation, activation or merge;
- resolution of any of the 153 Stage 1 review items or of PILOT-POST-1;
- a `SUITABLE` determination, or any investment conclusion.

**Q2 would remain open for standalone valuation and for P2's per-share return.**

## Appendix A: Verification

### A.0 Script

**Run from the repository root:** `python3 -I <script>`.
- It reads only committed files: `diagnostics/q2_share_count_study/corrected/arm_a_measurements.json`.
- **A.1 to A.3** are unchanged from Revision 1, and their output is reproduced unchanged.
  - A.1 uses the brief's synthetic engine formula (g = g_T = 0, N = 5, r = 10%, R_0 = 1,000) in the zero-adjustment special case.
  - A.3 checks aggregation of supplied statuses only.
- **A.4**, added in Revision 2, illustrates the evidence and temporal predicates on synthetic data. It is preserved unchanged.
- **A.5**, added in Revision 3, adds the snapshot-anchor, combined Ce/Cf and per-candidate defect-record checks. It supersedes A.4's sketch for those three points; A.4's printed results remain correct for its own cases.
- **A.4 and A.5 are diagnostic sketches.** They are not production implementation, not a schema, and not a proof of completeness or correctness.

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

# A.4 Illustrative evidence and temporal predicates (Revision 2). Synthetic data only. This is a diagnostic
# sketch of the proposed rules, not production code and not a proof that the rules are complete or correct.
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

CONCEPT = "us-gaap:CommonStockSharesOutstanding"
ISSUER = "0000000001"

@dataclass(frozen=True)
class Fact:                 # one candidate claim; dates are ISO strings, compared lexically
    accession: str
    registrants: tuple      # CIKs of the filing's registrants
    context_cik: str        # the context's entity identifier (SEC CIK scheme)
    concept: str
    instant: str
    dims: tuple
    unit: str
    value: str
    decimals: object        # None = absent
    public_at: str          # conservative latest public-availability bound
    recorded_at: str

@dataclass(frozen=True)
class Event:
    kind: str               # "SPLIT" (basis-changing) or "BUYBACK"/"ISSUANCE"/"GRANT" (claims-changing)
    effective: str
    public_at: str
    recorded_at: str

def research_visible(items, T):         # RESEARCH_AS_OF(T): public availability only
    return [x for x in items if x.public_at <= T]

def replay_visible(items, T):           # OPERATIONAL_REPLAY_AS_OF(T): recorded time only (not used by the comparison)
    return [x for x in items if x.recorded_at <= T]

def candidate_set(facts, E, T):         # step 1: every eligible fact of the concept at E, before any validation
    return [f for f in research_visible(facts, T)
            if f.concept == CONCEPT and f.instant == E and not f.dims and ISSUER in f.registrants]

def validation_reasons(f):              # step 2: every defect is recorded; nothing is silently dropped
    r = []
    if f.context_cik != ISSUER:
        r.append("ENTITY_NOT_BOUND")
    if f.unit != "shares":
        r.append("UNIT_NOT_SHARES")
    try:
        v = Decimal(f.value)
        if not v.is_finite() or v <= 0:
            r.append("VALUE_NOT_FINITE_POSITIVE")
    except InvalidOperation:
        r.append("VALUE_MALFORMED")
    if f.decimals is None:
        r.append("PRECISION_MISSING")
    elif not (f.decimals == "INF" or re.fullmatch(r"-?[0-9]+", str(f.decimals))):
        r.append("PRECISION_MALFORMED")
    return r

def count_conditions(facts, E, T):
    checked = [(f, validation_reasons(f)) for f in candidate_set(facts, E, T)]
    unbound = sorted(f.accession for f, r in checked if "ENTITY_NOT_BOUND" in r)
    bound = [(f, r) for f, r in checked if "ENTITY_NOT_BOUND" not in r]
    defects = {f.accession: r for f, r in bound if r}
    valid = [f for f, r in bound if not r]
    ca = "PASS" if bound else "UNKNOWN"
    cb = "PASS" if bound and not defects else "UNKNOWN"
    cc = "PASS" if cb == "PASS" and len({Decimal(f.value) for f in valid}) == 1 else "UNKNOWN"
    return {"IS-13Ca": ca, "IS-13Cb": cb, "IS-13Cc": cc, "defects": defects, "unbound_recorded": unbound,
            "precision_declarations": sorted((str(f.decimals), f.accession) for f in valid)}

def basis_compatible(b, d, events, T, standard_met):     # Revision 2 IS-13Ce, part (ii)
    lo, hi = sorted((b, d))
    known = [e for e in research_visible(events, T) if e.kind == "SPLIT" and lo < e.effective <= hi]
    if known:
        return "FAIL"
    if lo == hi:
        return "PASS"
    return "PASS" if standard_met else "UNKNOWN"

def basis_rule_revision1(b, d, events, T, standard_met):  # Revision 1 wording: only (b, d] was examined
    if b >= d:
        return "PASS"                                     # empty interval passes vacuously: the defect
    known = [e for e in research_visible(events, T) if e.kind == "SPLIT" and b < e.effective <= d]
    return "FAIL" if known else ("PASS" if standard_met else "UNKNOWN")

def no_intervening_change(E, d, events, T, standard_met, visible=research_visible):  # IS-13Cf
    known = [e for e in visible(events, T) if e.kind != "SPLIT" and E < e.effective <= d]
    return "FAIL" if known else ("PASS" if standard_met else "UNKNOWN")

def ordering_ok(E, d, T):
    return E <= d <= T

def comparison_anchor(revenue_ends, net_debt_instants, T):   # proposed comparison snapshot: no proxy involved
    visible = [e for e, pub in revenue_ends if pub <= T]
    if not visible:
        return None
    E = max(visible)
    return E if any(i == E and pub <= T for i, pub in net_debt_instants) else None

def standalone_anchor(revenue_ends, share_ends, T):          # unchanged standalone rule, simplified: proxy required at E
    ends = [e for e, pub in revenue_ends + share_ends if pub <= T]
    if not ends:
        return None, "INSUFFICIENT"
    E = max(ends)
    has_shares = any(e == E and pub <= T for e, pub in share_ends)
    return E, ("COHERENT" if has_shares else "INCOHERENT_SNAPSHOT")

def implied_ev(P, S, net_debt, adjustments):   # C6: equity = EV - NET_DEBT + sum(a), so EV = P*S + NET_DEBT - sum(a)
    return P * S + net_debt - sum(adjustments)

E, d, T = "2025-12-31", "2026-02-15", "2026-04-15"
good = Fact("acc-10K", (ISSUER,), ISSUER, CONCEPT, E, (), "shares", "100000000", "-6", "2026-02-10", "2026-02-10")
checks = []

def check(name, got, expected):
    assert got == expected, (name, got, expected)
    checks.append(name)
    print(f"{name:66s} {got}")

print("\nA.4 illustrative predicate checks")
check("ordering E <= d <= T", ordering_ok(E, d, T), True)
check("ordering rejects d after T", ordering_ok(E, "2026-05-01", T), False)
check("valid count: Ca, Cb, Cc", tuple(count_conditions([good], E, T)[k] for k in ("IS-13Ca", "IS-13Cb", "IS-13Cc")),
      ("PASS", "PASS", "PASS"))
for label, bad in [("zero", "0"), ("negative", "-5"), ("NaN", "NaN"), ("infinite", "Infinity"), ("non-numeric", "1e6x")]:
    f = Fact("acc-bad", (ISSUER,), ISSUER, CONCEPT, E, (), "shares", bad, "-6", "2026-02-10", "2026-02-10")
    res = count_conditions([good, f], E, T)
    check(f"invalid value ({label}) stays visible and blocks Cb", (res["IS-13Cb"], res["defects"]["acc-bad"]),
          ("UNKNOWN", ["VALUE_MALFORMED"] if label == "non-numeric" else ["VALUE_NOT_FINITE_POSITIVE"]))
sub = Fact("acc-combined", (ISSUER, "0000000002"), "0000000002", CONCEPT, E, (), "shares", "5000", "0", "2026-02-10", "2026-02-10")
res = count_conditions([sub], E, T)
check("entity mismatch: recorded, not bound, Ca UNKNOWN", (res["IS-13Ca"], res["unbound_recorded"]), ("UNKNOWN", ["acc-combined"]))
res = count_conditions([good, sub], E, T)
check("entity mismatch beside a bound count: recorded, Ca PASS", (res["IS-13Ca"], res["unbound_recorded"]), ("PASS", ["acc-combined"]))
nod = Fact("acc-nodec", (ISSUER,), ISSUER, CONCEPT, E, (), "shares", "100000000", None, "2026-02-10", "2026-02-10")
res = count_conditions([good, nod], E, T)
check("missing precision visible as a reason", (res["IS-13Cb"], res["defects"]), ("UNKNOWN", {"acc-nodec": ["PRECISION_MISSING"]}))
q10 = Fact("acc-10Q", (ISSUER,), ISSUER, CONCEPT, E, (), "shares", "100000000.0", "-3", "2026-04-30", "2026-04-30")
T2 = "2026-05-15"
a, b_ = count_conditions([good, q10], E, T2), count_conditions([q10, good], E, T2)
check("equal values, different precision: both kept, order 1", (a["IS-13Cc"], a["precision_declarations"]),
      ("PASS", [("-3", "acc-10Q"), ("-6", "acc-10K")]))
check("equal values, different precision: same result in order 2", b_ == a, True)
q10x = Fact("acc-10Qx", (ISSUER,), ISSUER, CONCEPT, E, (), "shares", "100400000", "-3", "2026-04-30", "2026-04-30")
check("differing values: Cc UNKNOWN (conflict)", count_conditions([good, q10x], E, T2)["IS-13Cc"], "UNKNOWN")
check("a later filing invisible at T does not enter the candidate set", count_conditions([good, q10x], E, T)["IS-13Cc"], "PASS")

split_after_d = Event("SPLIT", "2026-03-01", "2026-02-20", "2026-02-20")
b_post = "2026-03-01"           # a later filing, public by T, presents the count at E on the post-split basis
check("retroactive post-split count vs earlier unadjusted price: Revision 1 rule", basis_rule_revision1(b_post, d, [split_after_d], T, True), "PASS")
check("retroactive post-split count vs earlier unadjusted price: Revision 2 rule", basis_compatible(b_post, d, [split_after_d], T, True), "FAIL")
split_before_d = Event("SPLIT", "2026-01-20", "2026-01-05", "2026-01-05")
check("pre-split count at E vs post-split price at d", basis_compatible(E, d, [split_before_d], T, True), "FAIL")
check("count basis equals price date: compatible without any standard", basis_compatible(d, d, [], T, False), "PASS")
check("no visible event, no approved standard: UNKNOWN for that reason", basis_compatible(E, d, [], T, False), "UNKNOWN")

late_public = Event("BUYBACK", "2026-02-01", "2026-05-01", "2026-05-01")      # disclosed after T
check("late-public event: invisible at T; with an approved standard met", no_intervening_change(E, d, [late_public], T, True), "PASS")
check("late-public event: invisible at T; no approved standard", no_intervening_change(E, d, [late_public], T, False), "UNKNOWN")
check("late-public event: a later research cutoff sees it", no_intervening_change(E, d, [late_public], "2026-06-01", True), "FAIL")
backfill = Event("BUYBACK", "2026-02-01", "2026-03-01", "2026-09-01")         # public before T, recorded after T
check("late-recorded backfill: RESEARCH_AS_OF(T) sees it", no_intervening_change(E, d, [backfill], T, True), "FAIL")
check("late-recorded backfill: OPERATIONAL_REPLAY_AS_OF(T) would not (illustration only)",
      no_intervening_change(E, d, [backfill], T, True, visible=replay_visible), "PASS")

rev = [(E, "2026-02-10")]
nd = [(E, "2026-02-10")]
check("comparison snapshot with no weighted-average proxy: E established", comparison_anchor(rev, nd, T), E)
check("unchanged standalone rule with no proxy: incoherent", standalone_anchor(rev, [], T), (E, "INCOHERENT_SNAPSHOT"))
check("valid comparison count with no proxy anywhere", count_conditions([good], E, T)["IS-13Cc"], "PASS")

ev0, ev1 = implied_ev(10.0, 100.0, 500.0, []), implied_ev(10.0, 100.0, 500.0, [-50.0])
check("C6 zero-adjustment special case: EV", ev0, 1500.0)
check("C6 adjustment of -50 (lowers equity value): EV", ev1, 1550.0)
# m_star subtracts its third argument from EV, so the C6 case passes NET_DEBT - sum(a) = 500 - (-50) = 550.
check("implied margins (zero vs -50 adjustment)", (f"{m_star(10.0, 100.0, 500.0):.4%}", f"{m_star(10.0, 100.0, 500.0 - (-50.0)):.4%}"),
      ("15.0000%", "15.5000%"))
print(f"{len(checks)} illustrative checks hold")

# A.5 Revision 3 illustrative checks (synthetic). A.4 above is preserved unchanged; where A.5 defines a corrected
# predicate (anchor selection, split/claims separation, per-candidate defect records) it supersedes A.4's sketch.
# Diagnostic bookkeeping only: not production code, not a schema, not a proof.
from itertools import permutations

@dataclass(frozen=True)
class RevenueObs:          # one visible observation of the snapshot revenue metric (annual REVENUE, not quarterly)
    obs_id: str
    start: str
    end: str
    days: int              # verified base length; None when the identity is unresolved
    identity: str          # "VERIFIED", "MISSING" or a verified identity label
    value: str
    public_at: str

def comparison_snapshot_r3(revenue, net_debt_instants, T):
    """SN-C, Revision 3: select the latest anchor first, then validate it. Validation never moves E backwards."""
    visible = [o for o in revenue if o.public_at <= T]
    if not visible:
        return None, "MISSING"
    E = max(o.end for o in visible)                     # selection: the latest period end, before any validation
    group = [o for o in visible if o.end == E]
    if any(o.identity == "MISSING" for o in group):
        return E, "MISSING_PERIOD_IDENTITY"             # existing refusal -> INSUFFICIENT_EVIDENCE
    if len({Decimal(o.value) for o in group}) > 1:
        return E, "VALUE_CONFLICT"                      # existing refusal -> CONFLICTING_EVIDENCE
    if len({(o.start, o.identity) for o in group}) > 1:
        return E, "REPORTED_IDENTITY_CONFLICT"          # existing refusal -> CONFLICTING_EVIDENCE
    if group[0].days == 370:
        return E, "UNSUITABLE_BASIS"                    # existing refusal; no older anchor substituted
    if group[0].days not in (363, 364, 365, 366):
        return E, "UNSUITABLE_BASIS"
    if not any(i == E and pub <= T for i, pub in net_debt_instants):
        return E, "INCOHERENT_SNAPSHOT"                 # existing refusal -> INSUFFICIENT_EVIDENCE; no fallback
    return E, "ESTABLISHED"

def latest_that_passes_r2_text(revenue, net_debt_instants, T):   # the Revision 2 wording, shown as the hazard
    for E in sorted({o.end for o in revenue if o.public_at <= T}, reverse=True):
        older = [o for o in revenue if o.end <= E]
        e, status = comparison_snapshot_r3(older, net_debt_instants, T)
        if status == "ESTABLISHED":
            return e, status
    return None, "MISSING"

BASIS_KINDS = {"SPLIT", "REVERSE_SPLIT", "STOCK_DIVIDEND", "SPLIT_WITH_CASH_IN_LIEU"}
PURE_BASIS_KINDS = {"SPLIT", "REVERSE_SPLIT", "STOCK_DIVIDEND"}    # pro rata to every holder, shares only

def ce_r3(b, d, events, T, standard_met):           # IS-13Ce: basis compatibility only (unchanged rule, kinds named)
    lo, hi = sorted((b, d))
    known = [e for e in research_visible(events, T) if e.kind in BASIS_KINDS and lo < e.effective <= hi]
    return "FAIL" if known else ("PASS" if lo == hi or standard_met else "UNKNOWN")

def cf_r3(E, d, events, T, standard_met):           # IS-13Cf: changes in economic claims; pure basis changes excluded
    known = [e for e in research_visible(events, T) if e.kind not in PURE_BASIS_KINDS and E < e.effective <= d]
    return "FAIL" if known else ("PASS" if standard_met else "UNKNOWN")

def cf_literal_alternative(E, d, events, T, standard_met):   # the alternative not proposed: every share-count change
    known = [e for e in research_visible(events, T) if E < e.effective <= d]
    return "FAIL" if known else ("PASS" if standard_met else "UNKNOWN")

def ce_cf_combined(E, b, d, events, T, standard_met, cf=cf_r3):
    s = {"IS-13Ce": ce_r3(b, d, events, T, standard_met), "IS-13Cf": cf(E, d, events, T, standard_met)}
    return s, ("FAIL" if "FAIL" in s.values() else "UNKNOWN" if "UNKNOWN" in s.values() else "PASS")

@dataclass(frozen=True)
class CandidateFact:       # Fact plus a per-candidate diagnostic identity (accession, context id, fact id)
    accession: str
    context_id: str
    fact_id: str
    registrants: tuple
    context_cik: str
    concept: str
    instant: str
    dims: tuple
    unit: str
    value: str
    decimals: object
    public_at: str
    recorded_at: str

def count_conditions_r3(facts, E, T):
    """Every candidate keeps its own record with all its reasons; nothing is keyed by accession alone."""
    cands = [f for f in research_visible(facts, T)
             if f.concept == CONCEPT and f.instant == E and not f.dims and ISSUER in f.registrants]
    records = sorted((f.accession, f.context_id, f.fact_id, tuple(sorted(validation_reasons(f)))) for f in cands)
    bound = [(f, validation_reasons(f)) for f in cands if f.context_cik == ISSUER]
    valid = [f for f, r in bound if not r]
    ca = "PASS" if bound else "UNKNOWN"
    cb = "PASS" if bound and all(not r for _, r in bound) else "UNKNOWN"
    cc = "PASS" if cb == "PASS" and len({Decimal(f.value) for f in valid}) == 1 else "UNKNOWN"
    return {"IS-13Ca": ca, "IS-13Cb": cb, "IS-13Cc": cc, "records": records,
            "filings": sorted({f.accession for f in cands}),          # repeated facts in one filing: one filing
            "precision_declarations": sorted((str(f.decimals), f.accession, f.context_id, f.fact_id) for f in valid)}

print("\nA.5 Revision 3 illustrative checks")
def rev(obs_id, start, end, days, identity="VERIFIED", value="1000", public="2026-03-01"):
    return RevenueObs(obs_id, start, end, days, identity, value, public)
fy24 = rev("r24", "2024-01-01", "2024-12-31", 365, public="2025-02-20")
nd_both = [("2024-12-31", "2025-02-20"), ("2025-12-31", "2026-03-01")]
T3 = "2026-04-15"
cases_anchor = [
    ("newer 370-day period beside an older usable one", [fy24, rev("r25", "2024-12-27", "2025-12-31", 370)], nd_both,
     ("2025-12-31", "UNSUITABLE_BASIS")),
    ("newer period with unresolved identity", [fy24, rev("r25", "2025-01-01", "2025-12-31", None, identity="MISSING")], nd_both,
     ("2025-12-31", "MISSING_PERIOD_IDENTITY")),
    ("newer period with conflicting revenue values", [fy24, rev("r25a", "2025-01-01", "2025-12-31", 365),
     rev("r25b", "2025-01-01", "2025-12-31", 365, value="1010")], nd_both, ("2025-12-31", "VALUE_CONFLICT")),
    ("newer period, equal values, differing verified identities", [fy24, rev("r25a", "2025-01-01", "2025-12-31", 365),
     rev("r25b", "2025-01-02", "2025-12-31", 364, identity="VERIFIED-ALT")], nd_both, ("2025-12-31", "REPORTED_IDENTITY_CONFLICT")),
    ("missing NET_DEBT at the latest anchor (older NET_DEBT exists)", [fy24, rev("r25", "2025-01-01", "2025-12-31", 365)],
     [("2024-12-31", "2025-02-20")], ("2025-12-31", "INCOHERENT_SNAPSHOT")),
    ("latest anchor usable", [fy24, rev("r25", "2025-01-01", "2025-12-31", 365)], nd_both, ("2025-12-31", "ESTABLISHED")),
]
for name, revenue, ndi, expected in cases_anchor:
    check(f"SN-C r3: {name}", comparison_snapshot_r3(revenue, ndi, T3), expected)
check("Revision 2 wording would fall back to the older period (hazard)",
      latest_that_passes_r2_text(cases_anchor[0][1], nd_both, T3), ("2024-12-31", "ESTABLISHED"))

E3, d3 = "2025-12-31", "2026-02-15"
split_in = Event("SPLIT", "2026-01-20", "2026-01-10", "2026-01-10")
check("Revision 2 A.4 Cf code excluded SPLIT although its text did not (the reported case)", no_intervening_change(E3, d3, [split_in], T3, True), "PASS")
combined = [
    ("split in (E, d]; count presented post-split, b >= d", "2026-03-01", [split_in], True,
     ({"IS-13Ce": "PASS", "IS-13Cf": "PASS"}, "PASS")),
    ("split in (E, d]; count presented as of E (b = E)", E3, [split_in], True,
     ({"IS-13Ce": "FAIL", "IS-13Cf": "PASS"}, "FAIL")),
    ("reverse split with cash in lieu; count post-split", "2026-03-01",
     [Event("SPLIT_WITH_CASH_IN_LIEU", "2026-01-20", "2026-01-10", "2026-01-10")], True,
     ({"IS-13Ce": "PASS", "IS-13Cf": "FAIL"}, "FAIL")),
    ("split plus buyback in (E, d]; count post-split", "2026-03-01",
     [split_in, Event("BUYBACK", "2026-02-01", "2026-02-05", "2026-02-05")], True,
     ({"IS-13Ce": "PASS", "IS-13Cf": "FAIL"}, "FAIL")),
    ("split in (E, d]; count post-split; no approved standard", "2026-03-01", [split_in], False,
     ({"IS-13Ce": "UNKNOWN", "IS-13Cf": "UNKNOWN"}, "UNKNOWN")),
]
for name, b3, evs, std, expected in combined:
    check(f"Ce+Cf r3: {name}", ce_cf_combined(E3, b3, d3, evs, T3, std), expected)
check("Ce+Cf literal alternative on the compatible retroactive case (not proposed)",
      ce_cf_combined(E3, "2026-03-01", d3, [split_in], T3, True, cf=cf_literal_alternative),
      ({"IS-13Ce": "PASS", "IS-13Cf": "FAIL"}, "FAIL"))

def cf_(acc, ctx, fid, value="100000000", decimals="-6", unit="shares", cik=ISSUER):
    return CandidateFact(acc, ctx, fid, (ISSUER,), cik, CONCEPT, E3, (), unit, value, decimals, "2026-02-10", "2026-02-10")
zero = cf_("acc-1", "c-1", "f-1", value="0")
nodec = cf_("acc-1", "c-1", "f-2", decimals=None)
r_a, r_b = count_conditions_r3([zero, nodec], E3, T3), count_conditions_r3([nodec, zero], E3, T3)
check("two defective facts in one accession: both reasons kept", r_a["records"],
      [("acc-1", "c-1", "f-1", ("VALUE_NOT_FINITE_POSITIVE",)), ("acc-1", "c-1", "f-2", ("PRECISION_MISSING",))])
check("two defective facts in one accession: reverse order identical", r_a == r_b, True)
check("Revision 2 A.4 bookkeeping lost one defect (the reported case)",
      (count_conditions([Fact("acc-1", (ISSUER,), ISSUER, CONCEPT, E3, (), "shares", "0", "-6", "2026-02-10", "2026-02-10"),
                         Fact("acc-1", (ISSUER,), ISSUER, CONCEPT, E3, (), "shares", "100000000", None, "2026-02-10", "2026-02-10")],
                        E3, T3)["defects"]), {"acc-1": ["PRECISION_MISSING"]})
multi = cf_("acc-2", "c-9", "f-7", value="-1", decimals="x", unit="usd")
check("multiple defects on one candidate: all kept", count_conditions_r3([multi], E3, T3)["records"],
      [("acc-2", "c-9", "f-7", ("PRECISION_MALFORMED", "UNIT_NOT_SHARES", "VALUE_NOT_FINITE_POSITIVE"))])
rep1, rep2, other = cf_("acc-3", "c-1", "f-10"), cf_("acc-3", "c-1", "f-11"), cf_("acc-4", "c-2", "f-3", decimals="-3")
reports = [count_conditions_r3(list(p), E3, T3) for p in permutations([rep1, rep2, other])]
check("repeated facts in one filing: every record kept, all 6 orders identical", all(r == reports[0] for r in reports), True)
check("repeated facts in one filing: two records, one filing (not corroboration)",
      (len([x for x in reports[0]["records"] if x[0] == "acc-3"]), reports[0]["filings"]), (2, ["acc-3", "acc-4"]))
check("repeated facts agree: Cc PASS with every precision declaration kept", (reports[0]["IS-13Cc"], reports[0]["precision_declarations"]),
      ("PASS", [("-3", "acc-4", "c-2", "f-3"), ("-6", "acc-3", "c-1", "f-10"), ("-6", "acc-3", "c-1", "f-11")]))
print(f"{len(checks)} illustrative checks hold in total")
```

### A.1–A.5 Output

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

A.4 illustrative predicate checks
ordering E <= d <= T                                               True
ordering rejects d after T                                         False
valid count: Ca, Cb, Cc                                            ('PASS', 'PASS', 'PASS')
invalid value (zero) stays visible and blocks Cb                   ('UNKNOWN', ['VALUE_NOT_FINITE_POSITIVE'])
invalid value (negative) stays visible and blocks Cb               ('UNKNOWN', ['VALUE_NOT_FINITE_POSITIVE'])
invalid value (NaN) stays visible and blocks Cb                    ('UNKNOWN', ['VALUE_NOT_FINITE_POSITIVE'])
invalid value (infinite) stays visible and blocks Cb               ('UNKNOWN', ['VALUE_NOT_FINITE_POSITIVE'])
invalid value (non-numeric) stays visible and blocks Cb            ('UNKNOWN', ['VALUE_MALFORMED'])
entity mismatch: recorded, not bound, Ca UNKNOWN                   ('UNKNOWN', ['acc-combined'])
entity mismatch beside a bound count: recorded, Ca PASS            ('PASS', ['acc-combined'])
missing precision visible as a reason                              ('UNKNOWN', {'acc-nodec': ['PRECISION_MISSING']})
equal values, different precision: both kept, order 1              ('PASS', [('-3', 'acc-10Q'), ('-6', 'acc-10K')])
equal values, different precision: same result in order 2          True
differing values: Cc UNKNOWN (conflict)                            UNKNOWN
a later filing invisible at T does not enter the candidate set     PASS
retroactive post-split count vs earlier unadjusted price: Revision 1 rule PASS
retroactive post-split count vs earlier unadjusted price: Revision 2 rule FAIL
pre-split count at E vs post-split price at d                      FAIL
count basis equals price date: compatible without any standard     PASS
no visible event, no approved standard: UNKNOWN for that reason    UNKNOWN
late-public event: invisible at T; with an approved standard met   PASS
late-public event: invisible at T; no approved standard            UNKNOWN
late-public event: a later research cutoff sees it                 FAIL
late-recorded backfill: RESEARCH_AS_OF(T) sees it                  FAIL
late-recorded backfill: OPERATIONAL_REPLAY_AS_OF(T) would not (illustration only) PASS
comparison snapshot with no weighted-average proxy: E established  2025-12-31
unchanged standalone rule with no proxy: incoherent                ('2025-12-31', 'INCOHERENT_SNAPSHOT')
valid comparison count with no proxy anywhere                      PASS
C6 zero-adjustment special case: EV                                1500.0
C6 adjustment of -50 (lowers equity value): EV                     1550.0
implied margins (zero vs -50 adjustment)                           ('15.0000%', '15.5000%')
31 illustrative checks hold

A.5 Revision 3 illustrative checks
SN-C r3: newer 370-day period beside an older usable one           ('2025-12-31', 'UNSUITABLE_BASIS')
SN-C r3: newer period with unresolved identity                     ('2025-12-31', 'MISSING_PERIOD_IDENTITY')
SN-C r3: newer period with conflicting revenue values              ('2025-12-31', 'VALUE_CONFLICT')
SN-C r3: newer period, equal values, differing verified identities ('2025-12-31', 'REPORTED_IDENTITY_CONFLICT')
SN-C r3: missing NET_DEBT at the latest anchor (older NET_DEBT exists) ('2025-12-31', 'INCOHERENT_SNAPSHOT')
SN-C r3: latest anchor usable                                      ('2025-12-31', 'ESTABLISHED')
Revision 2 wording would fall back to the older period (hazard)    ('2024-12-31', 'ESTABLISHED')
Revision 2 A.4 Cf code excluded SPLIT although its text did not (the reported case) PASS
Ce+Cf r3: split in (E, d]; count presented post-split, b >= d      ({'IS-13Ce': 'PASS', 'IS-13Cf': 'PASS'}, 'PASS')
Ce+Cf r3: split in (E, d]; count presented as of E (b = E)         ({'IS-13Ce': 'FAIL', 'IS-13Cf': 'PASS'}, 'FAIL')
Ce+Cf r3: reverse split with cash in lieu; count post-split        ({'IS-13Ce': 'PASS', 'IS-13Cf': 'FAIL'}, 'FAIL')
Ce+Cf r3: split plus buyback in (E, d]; count post-split           ({'IS-13Ce': 'PASS', 'IS-13Cf': 'FAIL'}, 'FAIL')
Ce+Cf r3: split in (E, d]; count post-split; no approved standard  ({'IS-13Ce': 'UNKNOWN', 'IS-13Cf': 'UNKNOWN'}, 'UNKNOWN')
Ce+Cf literal alternative on the compatible retroactive case (not proposed) ({'IS-13Ce': 'PASS', 'IS-13Cf': 'FAIL'}, 'FAIL')
two defective facts in one accession: both reasons kept            [('acc-1', 'c-1', 'f-1', ('VALUE_NOT_FINITE_POSITIVE',)), ('acc-1', 'c-1', 'f-2', ('PRECISION_MISSING',))]
two defective facts in one accession: reverse order identical      True
Revision 2 A.4 bookkeeping lost one defect (the reported case)     {'acc-1': ['PRECISION_MISSING']}
multiple defects on one candidate: all kept                        [('acc-2', 'c-9', 'f-7', ('PRECISION_MALFORMED', 'UNIT_NOT_SHARES', 'VALUE_NOT_FINITE_POSITIVE'))]
repeated facts in one filing: every record kept, all 6 orders identical True
repeated facts in one filing: two records, one filing (not corroboration) (2, ['acc-3', 'acc-4'])
repeated facts agree: Cc PASS with every precision declaration kept ('PASS', [('-3', 'acc-4', 'c-2', 'f-3'), ('-6', 'acc-3', 'c-1', 'f-10'), ('-6', 'acc-3', 'c-1', 'f-11')])
52 illustrative checks hold in total
```

### What A.1 shows (synthetic; unchanged, zero adjustments)

| Case | What happens | Covered by |
|---|---|---|
| **S2–S4: errors inside the averaging period** | A late buyback, a late issuance, or options that expire before E make the proxy wrong: 16.8333%, 13.1667% and 15.3000% against 15.0000%. The count at E is correct when IS-11, IS-12C and the bridge conditions hold | §3.1 |
| **S5: a split after E** | The count at E does not remove the error: 10.0000% against 15.0000% | IS-13Ce |
| **S6: a buyback after E at a price other than the price on date d** | The count at E does not remove the error: 15.0000% against 14.6000% | IS-13Cf |

## Appendix B: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | §2.4, §6.2, A.2 (committed study artifacts); D-1 to D-5; A.1 and A.4 (synthetic) |
| Proposed change | §3 to §5 |
| Alternative explanations | §2.1 (Alternative A). Also considered and not proposed: a count at d (P-7); the cover-page count (P-3); pricing at E instead of d (changes the price convention); dimensional or derived counts (P-2, P-3); a replay-mode comparison (§3.5) |
| Historical cases affected | None. No stored comparison exists (`internal_base_case` is always `None`, `reverse_dcf.py:2139`), and nothing is rewritten |
| Expected benefit | A comparison share element that does not depend on the proxy, or on a proxy-accuracy criterion. No measured real-data benefit |
| Potential failure mode | Coverage (§7); two labelled implied values (§3.2); QD-7 bias; IS-13Cf's strictness; the scale method verifies declarations, not truth; the predicates are illustrated, not proven (A.4) |
| Simple baseline comparison | Alternative A and the current state (§1, §2.3) |
| Validation results | A.1 to A.3 reproduce the Revision 1 numbers unchanged. A.4 illustrates the Revision 2 predicates (31 checks, unchanged). A.5 adds 21 Revision 3 checks, 52 in total |
| Hidden-test result | Not run. No VALIDATION or reserve evidence was read |
| Decision | Pending at proposal (§8). Approved in part, for comparisons only, on 2026-10-23 (§9) |

## 9. Owner decision (2026-10-23 UTC, bounded; documentation only)

**Recorded** against Revision 3 at head `5ecee18f1141df316af22bc76fa3184f7ddca408`. §0 to §8 and Appendices A and B are preserved as proposed, apart from the §9.3 qualification, which is marked in place. The embedded script and its output are unchanged.

### 9.1 Decisions

| # | Decision |
|---|---|
| **QD-1** | **Approved:** Alternative B for comparisons only |
| **QD-2** | **Approved:** the comparison contract, including select-then-validate anchoring; no fallback to an older period or to the weighted-average proxy; per-candidate evidence records; and the stated condition outcomes |
| **QD-3** | **Approved:** comparison-only scope. Standalone valuation, U6 and P2's per-share return are unchanged |
| **QD-4** | **Approved:** missing or malformed precision is `UNKNOWN`, with every declaration and defect preserved with its provenance |
| **QD-5** | **Approved as a direction only:** presentation consistency (`SV-A`) for scale verification. The extraction rules are unapproved, and this does not establish scale for any real count |
| **QD-6** | **Left unapproved:** the absence-of-event standard. Neither a search log nor a model's assertion supplies it |
| **QD-7** | **Left unresolved:** the non-share-financing policy. None of the options is selected: not the "stated limitation" option, not a refusal rule, not a roll-forward |
| **QD-8** | **Approved:** the source boundaries (§4). This authorizes neither acquisition nor creation of the required manual records (P-8) |
| **QD-9** | **Confirmed:** D-6 reconciliation continues wherever the weighted-average proxy is used. It does not govern the comparison's direct count |
| **QD-10** | **Approved:** pure basis changes are handled by IS-13Ce, economic-claim changes by IS-13Cf, and mixed events by both, within the limits in §9.2 |

### 9.2 Limits on QD-10

- **A name is not a classification.** Calling an event a split does not establish that it is purely proportional or that it involves no other consideration.
- **Evidence is required.** The event's classification and the count's presentation basis must both be established from eligible evidence.
- **The exception must be earned.** An event whose classification is not established does not earn the pure-basis exception. It remains subject to IS-13Cf, and IS-13Ce as well where it may change the basis.
- **Passing Ce waives nothing else.** A compatible count presented by the filer may pass IS-13Ce. That does not waive agreement among competing claims (IS-13Cc) or any other condition.
- **No adjustment by the engine.** No engine rescaling or roll-forward is authorized.

### 9.3 Qualification recorded with this decision

**The statement qualified:** that the stricter split alternative offers "no gain in correctness" (§3.1, and the QD-10 row of §8.1). It holds only when:
- the event's classification as a pure basis change is correctly established from eligible evidence;
- the count's basis compatibility is correctly established in the same way.

It is a conditional design argument, not a general empirical finding. Both passages are marked in place.

### 9.4 Effect and limits

**What is approved.** The approved items are bounded comparison methodology, recorded in this RFC only.
- **Authority documents are not edited.** The accounting RFC, the quality-first RFC, `S0_DECISION_REQUEST.md`, `ENGINE_SPEC.md` and `IMPLEMENTATION_PLAN.md` are untouched.
- **The amendments are not incorporated.** AM-1 to AM-5 are approved in substance for comparisons, but incorporating them into those documents is separate, unauthorized work.

**No real comparison is shown to pass.** Without the QD-6 standard, the `SV-A` extraction rules, data acquisition and the P-8 records:
- IS-13Cd, IS-13Ce and IS-13Cf stay `UNKNOWN`, except where a visible event gives `FAIL`;
- real comparisons remain blocked by their other prerequisites as well (accounting RFC §21.3).

**Not authorized:**
- new research, collection or model calls;
- production records;
- schemas, implementation and activation;
- merging #43.

**Q2 remains unresolved** for standalone valuation and P2's per-share return. The 153 Stage 1 review items and PILOT-POST-1 remain pending.

**Gates:** all unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

## 10. Merge record (2026-10-23 UTC)

**The merge:**
- **Merge:** PR #43 head `bfeac756819ca78232cdaa244118d987ef738b74` was merged into `master` as `ec2803d8fa4bb9673cd8d0b419e602374b672c3a` at 2026-10-23T19:27:59Z.
- **Parents:** base `5c9bac045f4e152bcc83596cef82d8ead0394d46` and the head.
- **Tree:** `59de95200ae055964c18bafada0516db1828bdec`, identical to the prospective merge tree checked before merging.

**Checked before merging:**
- both pins against the live repository;
- the scope: one added file, this RFC;
- the conflict-free prospective tree;
- GitHub reporting MERGEABLE / CLEAN, with no checks configured.

The branch and its four commits (`81e00de`, `c26bc02`, `5ecee18`, `bfeac75`) are preserved.

**Checks, attributed:** the embedded Appendix A diagnostic (52 synthetic, illustrative checks) reproduced its output exactly at `bfeac75`. Links and cited lines were checked. No production tests were run, because no code changed.

**This records design completion only.**
- **Approved, for comparisons only:** QD-1 to QD-5 (QD-5 as a direction) and QD-8 to QD-10, with the §9.2 limits.
- **Unresolved:** QD-6, QD-7 and the scale-extraction rules. No real comparison is shown to pass.
- **Not authorized:** implementation, data acquisition, manual records, schemas, activation, and incorporating AM-1 to AM-5 into adopted authority documents.

**Q2 remains unresolved** for standalone valuation and P2's per-share return. **Gates:** all unchanged.
