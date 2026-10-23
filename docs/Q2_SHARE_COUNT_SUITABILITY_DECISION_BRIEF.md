# Q2/K12 Decision Brief: Share-Count Suitability for the Reverse DCF

**Current status (2026-10-23 UTC): PRINCIPLES APPROVED IN PART; OPERATIONAL CONTRACT UNAPPROVED (§8).**
- **Approved by the owner (§8.1):** analytical principles only:
  - the five separate questions;
  - five conceptual distinctions between outcomes;
  - D-6;
  - equality of totals is not precision;
  - a search log is not absence;
  - a split factor is for diagnostic use only.

  These are not authorization for persisted fields, a status taxonomy or any production behaviour.
- **Not approved (§8.2):**
  - D-1, as a blanket approval of S-1 to S-8, their outcome mapping or the worked table;
  - the rule treating structural mismatches as material;
  - any new standalone refusal, continuation or precedence rule;
  - D-2, D-3, D-4, D-5, D-7 and D-8.
- **Q2 remains unresolved.** No `SUITABLE` determination and no production behaviour is authorized, and the approved comparison requirements (IS-11 to IS-13) are unchanged.
- **The evidence study in §9** is a proposed design only. It has not been run and is not authorized.

**Status at proposal (Revision 2, preserved):** **PROPOSED — UNAPPROVED.** This is a read-only decision brief, written 2026-10-22 UTC.
- **Baseline:** `master` at `3fc77d43ad8ddf1674e0d28e327c3b6a52141371`. Every line reference below is to that commit.
- **What it approves:** nothing. No Q2 rule, threshold, `UNKNOWN` policy, U6 amendment, data acquisition, schema, implementation or activation.
- **What it changes:** nothing in any authority document, code, schema, data or historical record.
- **Gates:** unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, and the S0 gate is not passed.
- **Revision history:**
  - **Revision 1** (`c251b67`, draft PR #41) is preserved in git. It replaced a first version given only in conversation; §0 lists those corrections.
  - **Revision 2** (`b67cb0a`) makes the contract corrections listed in §0.1. It changes no authority and approves nothing.
  - **Revision 3** (this text) appends the owner's bounded decision (§8) and a proposed evidence-study design (§9, Appendix B). It leaves §0 to §7 and Appendix A as they were proposed.
- **Primary-source disclosure:** FASB ASC text could not be read (HTTP 403 in an earlier session). No statement here relies on ASC 260 or ASC 718.
- **Arithmetic:** every number is synthetic and reproduced by the script in Appendix A.

## 0. Corrections to the first version

1. **Standalone `UNKNOWN` handling.** The first version recommended letting standalone valuations proceed when suitability is `UNKNOWN`, as though that were established. It is not.
   - U6 does not authorize it.
   - U6 also requires refusal when coherence cannot be shown.

   This is now presented as an explicit owner choice (§6, D-3). Comparison-only exclusions such as IS-11 are no longer applied to standalone valuations.
2. **Post-snapshot changes.**
   - The first version treated everything after the snapshot date E as freshness only, and claimed that a buyback or issuance at the market price is approximately neutral per share. **That claim is withdrawn.**
   - P2 names "large issuance or buybacks since the averaging period" as a cause of unsuitability. Market price need not equal model value (Example 8: 15.00 becomes 16.25). A trade at a price other than the price on date d also moves the market-implied value (Example 7).
   - The five questions are now kept apart (§2).
3. **PASS evidence.**
   - Net income divided by diluted EPS was wrongly treated as independent corroboration. It shares its origin with the share count, is limited by rounding, and can check only the weighted-average denominator's gross scale (§4.4).
   - IS-11 concerns instruments outstanding at the snapshot, not dilution earlier in the averaging period. Historical dilution and timing drift are now reconciled separately (§4.3).
   - Equality of the proxy with the period-end count no longer bypasses any other rule.
4. **Outcomes.** Diagnostic and consumer outcomes are now separate for an established mismatch, missing evidence, conflicting evidence and a comparison-scope exclusion. Several reasons can coexist (§5).
5. **Time.** The rules now cover system supersession and public supersession, keep an event's effective date apart from its availability and recording, and give "no event occurred" a defined search scope (§4.4; superseded in Revision 2 by §4.5, where a search log alone is not proof of absence).

### 0.1 Corrections in Revision 2

1. **Scope exclusions are separated from missing evidence (§4.1, §4.2, §5.2).**
   - `SCOPE_EXCLUDED` now means only an *established* violation of IS-11 or IS-12.
   - An unknown IS-11 or IS-12 is `MISSING`, which maps to `UNKNOWN`, and conflicting evidence is `CONFLICT`.
   - A multiclass issuer in a standalone valuation is `POLICY_UNDECIDED`, so S-1 no longer introduces a refusal indirectly.
   - A comparison now records the underlying reverse-DCF status beside the approved O-1/O-2 outcome, rather than inheriting it.
2. **The split rules are completed (S-5).**
   - Counts already on a verified common basis can pass without showing that no split occurred.
   - A recorded factor supports diagnostic reconciliation only. Adjusting the valuation denominator would need separate approval.
   - Missing and conflicting evidence are both defined.
3. **The intervening-change rules are completed (S-7).**
   - Evidence that no event occurred (S-7a) is kept apart from the criterion for assessing a known change (S-7b).
   - The §6 statement is reconciled with the rule text.
4. **Design is separated from deployment (§6).**
   - D-3 is now the future consumer policy and may stay undecided.
   - Production stays unchanged under this documentation-only task, whichever policy is chosen.
   - D-4 now distinguishes events nobody knows about from a known event whose effect has not been assessed.
5. **A search log is no longer treated as proof of absence (§4.5).** `PASS` on absence needs an approved evidentiary criterion (D-8). Until there is one, a negative search is `MISSING`.
6. **The EPS precision is corrected (§4.4, Example 10).** The bounds are asymmetric, the numerator precision is stated, and the treatment of negative EPS is narrowed to the sign, closeness to zero and which numerator applies.
7. **A worked decision table is added (§5.3)**, including simultaneous failure and missing evidence.

## 1. The decision and its authorities

### 1.1 Status of each source

**Current implementation** (code at the baseline):
- **The divisor.** The reverse DCF divides equity value by the latest FACT `DILUTED_SHARES_OUTSTANDING` (`src/investment_engine/expectations/reverse_dcf.py:28`, `:1843`). There is no suitability check.
- **Existing refusals,** which this brief preserves:
  - missing input → `INSUFFICIENT_EVIDENCE`;
  - differing independent values → `VALUE_CONFLICT` → `CONFLICTING_EVIDENCE` (`:892-905`);
  - a snapshot whose inputs lack a common period-end → `INCOHERENT_SNAPSHOT` (`:1707-1731`);
  - verified period identities that differ (`:1733-1745`).
- **Precedence among failed inputs:** a conflict reason takes precedence over other failures (`:359-362`, `:1800-1801`).

**Adopted requirements** (quality-first RFC Revision 3; approved, but v2.5 inactive):
- **U6** (line 60): a TTM snapshot may use "that quarter's weighted-average diluted shares as a separately labelled denominator proxy". "Where the proxy is materially unsuitable or coherence cannot be shown → insufficient evidence."
- **P2 "Share denominator"** (lines 194–198): the same labelled proxy for annual snapshots (the fiscal-year weighted average). "Where the proxy is materially unsuitable (for example, large issuance or buybacks since the averaging period), the result is insufficient evidence, never a silent number (K12)."

**The approved comparison gate** ([accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) §20.1, AC-2, under IS-1 to IS-18):
- **IS-11:** no awards and no other potentially dilutive instruments outstanding at the snapshot date.
- **IS-12:** a single class of common stock, with split-consistent counts.
- **IS-13:** both sides use the U6 proxy, and the share element is resolved only as §10.4 allows. That requires the Q2 rules to be approved and "the diagnostic positively satisfies every rule".

These apply only to comparisons.

**Proposals, not accepted:**
- **K12** (quality-first RFC line 465). Its cover-page divergence threshold is withdrawn ([`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §8).
- **S0 §2.2's rules** (lines 147–158): share class, splits, dates, dilution reconciliation, missing data (`UNKNOWN`) and point in time. Q2 is open.

### 1.2 What Q2 asks, and what lies outside it

**Q2 asks** for rules that decide when the proxy is suitable, before any threshold is set ([`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) line 36). Those rules would give meaning to two existing requirements:
- U6 and P2's "materially unsuitable";
- IS-13's "positively satisfies".

**Implementing U6, not changing it:** classifying the proxy, and refusing a result when the proxy is established to be unsuitable.

**Changing U6, P2 and the approved IS-13:**
- dividing by a different count (period-end, price-date or basic);
- rescaling the proxy, for example by a split factor;
- rolling the share count or `NET_DEBT` forward.

**Not settled by U6:** what a standalone valuation should do when suitability cannot be established. That is a future consumer policy (D-3), which may stay undecided.

**Q3/TTM is separate.** A Q2 rule would be one item on the S0 §3 checklist. It does not enable TTM valuation.

## 2. The economic requirement, as five separate questions

The per-share conversion divides equity value by the claims of the priced common security, measured on one consistent basis.

- **Q-a. Coherence of the historical snapshot.** Do revenue, the share proxy and `NET_DEBT` belong to one reported period ending at E? This is already enforced and is unchanged.
- **Q-b. The proxy's accuracy at E.** How does the fiscal-period weighted-average diluted count compare with common shares outstanding at E?
  - It is an average, so it lags issuance and buybacks during the period (timing drift).
  - It adds a treasury-stock increment for dilutive instruments outstanding *during* the period, some of which may be gone by E (historical dilution).
  - It excludes anti-dilutive instruments.
- **Q-c. Split consistency with the priced security.** Are all counts in the share units of the unadjusted price on date d? Any split, reverse split or stock dividend effective between the start of the averaging period and d changes the units.
- **Q-d. Financing and share changes through d.** Did buybacks, issuance or other financing between E and d change the claims?
  - P2 names these explicitly.
  - Their effect on market-implied value depends on the execution price relative to the price on date d (Example 7). Their effect on model value depends on the price relative to model value (Example 8).
  - This brief does not propose rolling the share count or `NET_DEBT` forward.
- **Q-e. Knowability at T.** What, of the above, was publicly available by the evaluation time T under `RESEARCH_AS_OF`, or recorded by T under `OPERATIONAL_REPLAY_AS_OF`?

**Defining the counts:**
- **Entity:** the filer's consolidated common equity. The engine reads only non-dimensional companyconcept facts (`src/investment_engine/point_in_time/market_data.py:654-667`; [`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) line 60).
- **Class:** one class only (IS-12 for comparisons; an open question for standalone use).
- **Units:** a count of shares, at a verified scale.

**Potential dilution** (options, RSUs, convertibles) is a claim in its own right.
- For comparisons, IS-11 excludes instruments outstanding at E.
- For standalone valuations, no exclusion has been decided. The treasury-stock increment is only an approximation: it uses the average price, ignores time value and drops out-of-the-money awards (Example 5).

## 3. Evidence: what production stores and can establish

**Stored:**
- Only `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding` (`market_data.py:262`), annual or quarter-only (`:440`).
- Each value is a FACT for one accession, with its unit key and verified period identity.
- `publicly_available_at` is the filing acceptance time. Facts without an acceptance time are skipped (`market_data.py:797-804`).
- Claims from different filings are independent: there is no asserted lineage (`src/investment_engine/point_in_time/metrics.py:32-44`). Under Option D, differing values for one period produce `VALUE_CONFLICT`.

**Not stored:**
- basic weighted shares;
- period-end outstanding shares;
- the cover-page count, which S0b-1 removed (`market_data.py:251-261`);
- treasury shares, share classes and the dilutive increment;
- awards;
- repurchased or issued share counts;
- net income, EPS and financing flows;
- split records. `CorporateActionType` has no split member (`src/investment_engine/point_in_time/identity.py:78`), although [`ENGINE_SPEC.md`](ENGINE_SPEC.md) §81.2 (line 3673) requires split factors where applicable.

**What can be established:**
- the proxy's verified period, and its unit key;
- quarter-only diluted weighted averages after E, which are stored and used by S0b-7. These are averages that include dilution, so they can show neither stability nor which component changed.

**What cannot:**
- **Scale.** The committed DEVELOPMENT measurement records an MCD value of 751.8 against 751,800,000 under the same unit key ([`S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md`](S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md) §11.5, line 268).
- **Precision.** companyconcept facts carry no `decimals`, so the rounding of a reported count is unknown.

**Missing evidence is not an established mismatch, and absence is not stability:**
- Retroactive share-count changes appear only as later comparatives. Examples are WMT's exact ×3 and HON's ≈×0.5; their causes are hypotheses under the owner's §13 correction (S0B3 lines 266–267, 363–370).
- The snapshot moves to a new period before such comparatives arrive. The measured grid recorded no same-concept snapshot block (S0B3 §11.7).
- A split after the latest filing is therefore invisible to production when it first affects the unadjusted price.

## 4. Proposed diagnostic rules

These rules are proposed and unapproved.

### 4.1 Statuses

Each rule records exactly one status, with its reasons. The statuses are never merged with one another.

- **`PASS`:** the rule is positively satisfied by evidence visible under the applicable point-in-time semantics (§4.5).
- **`MISMATCH`:** a violation of the rule is *established*.
- **`MISSING`:** the evidence needed to decide the rule is absent. This includes a search that found nothing but meets no approved evidentiary criterion (§4.5).
- **`CONFLICT`:** independent pieces of evidence relevant to the rule disagree.
- **`POLICY_UNDECIDED`:** the evidence is available, but the criterion or the treatment that would evaluate it has not been decided. Examples:
  - a multiclass issuer in a standalone valuation;
  - a known share change whose effect has not been assessed;
  - an accuracy or scale criterion that does not exist yet.

  This status never implies a refusal.
- **`SCOPE_EXCLUDED`** (comparisons only): an *established* violation of the approved comparison scope (IS-11 or IS-12). Being unable to establish the scope is `MISSING`, and conflicting scope evidence is `CONFLICT`. Neither is ever `SCOPE_EXCLUDED`.
- **`NOT_RUN`:** an existing input refusal (S-4, or a missing or conflicting proxy) stopped the evaluation before the diagnostic could run.

### 4.2 The rules

**S-1 Entity and class.**
- **Comparison (IS-12):**
  - one class established → `PASS`;
  - more than one class established → `SCOPE_EXCLUDED`;
  - no class record → `MISSING`;
  - records disagree → `CONFLICT`.
- **Standalone:**
  - one class established → `PASS`;
  - more than one class established → **`POLICY_UNDECIDED`**. Standalone class treatment is open (D-7), and no refusal follows;
  - `MISSING` and `CONFLICT` as for comparisons.
- **Both scopes:** an established mismatch between the counted equity and the priced security (for example, the price belongs to a different instrument) → `MISMATCH`.

**S-2 Reference count at E.**
- One FACT common-shares-outstanding count at E, non-dimensional, in shares → `PASS`.
- Differing independent values → `CONFLICT`.
- None visible → `MISSING`.
- A count established to be at another date or for another entity → `MISMATCH`.

**S-3 Scale.**
- Both the proxy and the reference count pass a scale check whose method and tolerance are approved (§4.4) → `PASS`.
- An established contradiction of unit or scale → `MISMATCH`.
- The check's inputs are absent → `MISSING`.
- The inputs disagree → `CONFLICT`.
- No method has been approved → `POLICY_UNDECIDED`.

**S-4 Snapshot coherence.** The existing S0b-2 and period-identity checks apply unchanged. When they refuse, every other rule is `NOT_RUN`. The diagnostic never reclassifies those refusals.

**S-5 Split basis through d.** S-5 asks whether the proxy, the reference count and the unadjusted price on date d share one split basis. It does **not** require that no split ever occurred.
- **`PASS`** is reached by either of two routes:
  - **(i)** the counts are verified as presented on a stated basis (for example, retroactively adjusted in a filing presented after the last event), **and** affirmative evidence meeting the approved criterion (§4.5, D-8) shows that no basis-changing event took effect between that presentation and d;
  - **(ii)** affirmative evidence meeting the same criterion covers the whole window from the start of the averaging period to d.
- **`MISMATCH`, adjustment not authorized:** a known event changes the basis between the counts and the price, and a factor is recorded.
  - The factor **may** be used for diagnostic reconciliation, for example to explain a conflict between an original and a restated value. That use is recorded.
  - It does **not** authorize rescaling the valuation denominator. That would change U6, P2 and IS-13, and needs separate approval.
  - The stored, unadjusted proxy is therefore established to be on the wrong basis.
- **`MISMATCH`:** a known event, the counts established to be on a different basis, and no factor recorded.
- **`MISSING`:**
  - no evidence about the basis or about events;
  - a known event, but the counts' presentation basis cannot be established;
  - a search that found no event but meets no approved criterion.
- **`CONFLICT`:** sources disagree about an event, its effective date, its factor or the counts' basis.

**S-6 Accuracy at E.**
- The §4.3 components are known and each meets an approved criterion → `PASS`.
- A component is established to fail an approved criterion → `MISMATCH`.
- Components are unavailable → `MISSING`.
- Components disagree → `CONFLICT`.
- The components are known but no criterion has been approved (D-2) → `POLICY_UNDECIDED`.

**S-7 Share and financing changes through d.** S-7 keeps two questions apart.
- **(a) Evidence about whether events occurred:**
  - affirmative no-event evidence meeting an approved criterion (§4.5, D-8) → `PASS`;
  - a search log alone, or no evidence → `MISSING`;
  - sources disagree → `CONFLICT`.
- **(b) The effect of a known event:**
  - a known issuance, buyback or financing event whose effect has not been assessed, because no change criterion exists (D-4) → `POLICY_UNDECIDED`;
  - a known event established to fail an approved change criterion → `MISMATCH`;
  - a known event that meets an approved criterion → `PASS`.
- **No roll-forward** of the share count or `NET_DEBT` is proposed.

**S-8 Comparison scope, IS-11** (comparisons only; not applicable to standalone valuations).
- Established that no instruments were outstanding at E → `PASS`.
- Established that some were → `SCOPE_EXCLUDED`.
- No record → `MISSING`.
- Records disagree → `CONFLICT`.

### 4.3 Reconciling the proxy at E (S-6)

```text
diluted WA = basic WA + dilutive increment            (both for the averaging period)
timing drift          = basic WA − S_E
historical dilution   = dilutive increment
proxy error at E      = diluted WA − S_E = timing drift + historical dilution
```

**What each component needs:**
- **Timing drift** needs the basic weighted average and S_E.
- **Historical dilution** needs the increment, or diluted minus basic.
- IS-11 says nothing about instruments that affected the average earlier in the period and were exercised, expired or forfeited by E.

**Equality is not enough.** A proxy equal to S_E does **not** pass on its own: components can offset. In Example 9, a drift of −3 and historical dilution of +3 net to zero. Every rule still applies, and both components are recorded.

**Reported equality is not quantity equality.** Without `decimals`, equal reported values show only that the rounded figures match, not that the quantities do. No tolerance is proposed.

### 4.4 Scale checks: what an EPS-derived count can and cannot show

**Shared origin.** Diluted EPS is computed by the filer from the same diluted weighted average and an EPS numerator. A count derived from it is not independent evidence of the count.

**The applicable numerator** is income available to common shareholders under the diluted calculation. That means after preferred dividends, with dilutive adjustments, and under two-class allocations where they apply. It is not necessarily reported net income.

**Bounds.** For a known numerator n > 0 (assumed exact; a rounded numerator widens the interval further) and a reported EPS rounded to δ = 0.005, with EPS − δ > 0:

```text
n/(EPS + δ)  ≤  implied count  ≤  n/(EPS − δ)
```

These bounds are **asymmetric** around n/EPS:
- n = 10, EPS = 0.10 gives 95.238…–105.263…, which is −4.76% and +5.26% (about ±5%).
- n = 500, EPS = 5.00 gives 99.900…–100.100…, which is −0.0999% and +0.1001% (Example 10).

**When the EPS interval is near zero or negative:**
- **Near zero:** an interval that contains zero gives no finite bound.
- **Negative:** a negative numerator with a negative EPS interval that excludes zero gives a finite bound, by the same arithmetic with the signs carried.
- **Loss periods:** the diluted EPS count often equals the basic count, because instruments are anti-dilutive. The bound then concerns the count actually used in EPS, which may differ from the instruments that exist.

**What it can and cannot check:**
- **Can:** under these conditions, it can detect a gross scale error in the *weighted-average* tag, such as ×10⁶.
- **Cannot:** it says nothing about the scale of the period-end count S_E.

**No method or tolerance is proposed** (D-5).

### 4.5 Temporal rules and evidence of absence

**`RESEARCH_AS_OF(T)`:**
- An item is visible only if its conservative `publicly_available_at` ≤ T.
- Within one claim lineage, the current version is the latest by public availability (`src/investment_engine/point_in_time/temporal.py:13-14`, `:72-73`).
- SEC share facts carry independent claim ids, so a later filing's restated value coexists and conflicts with the original rather than superseding it (Option D).
- Evidence backfilled after T but public before T is admissible.
- Evidence public after T is never used, even if it concerns an event before T.

**`OPERATIONAL_REPLAY_AS_OF(T)`:**
- An item is visible only if `recorded_at` ≤ T.
- Versions are ranked by recorded time, which is system supersession (`temporal.py:16-17`, `:74-75`).
- Replay reproduces the classification the system could have made, and backfill never changes a replayed result. Stored outcomes are append-only.
- The `superseded_*` fields are informational; current status is recomputed (`temporal.py:28-33`).
- The reverse DCF reads `RESEARCH_AS_OF` only (`reverse_dcf.py:168`).

**Event time is not evidence time.** A split's or buyback's effective or execution date is kept separate from when evidence of it became public and when it was recorded. An event effective before d but disclosed after T is unknowable at T, so the rule gives `MISSING`.

**A search log is not proof of absence.** A record of the sources searched, the window and the search time documents *what was searched*. "Searched these sources and found none" does not by itself establish that no event occurred.

`PASS` on absence (S-5, S-7a) needs an **approved evidentiary criterion**. For example, it might require affirmative issuer evidence that covers the whole window, such as:
- an equity roll-forward, or a point-in-time count at a date on or after d, together with an event disclosure regime the owner accepts as complete for the window;
- with a stated rule for offsetting events (an issuance and a buyback in the same window).

No such criterion is justified or approved here. **It is explicitly unresolved (D-8).** Until it is decided, a negative search is `MISSING`.

## 5. Proposed outcomes

### 5.1 Diagnostic outcome

1. **Every rule's status and reasons are recorded.** Nothing is collapsed.
2. **The overall diagnostic** is `SUITABLE` only if every applicable rule is `PASS`. Otherwise it lists every non-`PASS` rule.
3. **`CONFLICT` is never rewritten as `MISSING`, `UNKNOWN` or `POLICY_UNDECIDED`.** A conflict already stored on an input survives.

### 5.2 Consumer outcomes (proposed)

**Standalone `ExpectationsGap`:**
1. **Existing input refusals come first, unchanged.** Precedence among failed inputs stays as it is: a conflict comes before other failures (`reverse_dcf.py:1800-1801`). The diagnostic is `NOT_RUN`.
2. **`MISMATCH` → `INSUFFICIENT_EVIDENCE`**, under U6's "materially unsuitable".
   - It is *proposed* that a structural basis mismatch (unit, scale or split basis) counts as material, because the quotient is then in different units.
   - Any other mismatch is material only under an approved criterion.
3. **The consumer treatment of the other statuses is undecided (D-3):**
   - diagnostic `CONFLICT`, where it concerns diagnostic evidence rather than the proxy input itself;
   - `MISSING`;
   - `POLICY_UNDECIDED`.

   No refusal or continuation is presumed. Whatever governs, every reason is kept in the evidence notes.
4. **`SCOPE_EXCLUDED` and S-8 do not apply** to standalone valuations.

**Comparison** (the approved AC-9 taxonomy, with an added field):
1. **Two separate fields** are recorded:
   - **(a) the underlying reverse-DCF status** and its reasons, for example `CONFLICTING_EVIDENCE` with its input reason, passed through unchanged;
   - **(b) the comparison outcome**, O-1 or O-2 `NOT_COMPARABLE`.

   A refused gap does not replace the comparison taxonomy. The comparison is O-2, and the gap's refusal stays recorded beside it.
2. **The accounting reasons are:**
   - IS-12 from S-1, and IS-11 from S-8: `PASS` → `PASS`, `SCOPE_EXCLUDED` → `FAIL`, `MISSING` or `CONFLICT` → `UNKNOWN`;
   - IS-13: `PASS` only if the diagnostic is `SUITABLE`. `MISMATCH` gives `FAIL`. `MISSING`, `CONFLICT`, `POLICY_UNDECIDED` or `NOT_RUN` give `UNKNOWN`.
3. **Detail and identifiability.** The diagnostic's own statuses, including `CONFLICT`, are kept in the reason detail. Identifiability passes through unchanged.

### 5.3 Worked decision table (all outcomes proposed)

**Shared assumption.** Unless a row says otherwise, every rule not named is `PASS`. This is hypothetical, because no stored data can currently produce a `PASS`.

1. **The proxy's own input conflicts** (`VALUE_CONFLICT`).
   - **Diagnostic:** `NOT_RUN`.
   - **Standalone:** `CONFLICTING_EVIDENCE` (existing behaviour).
   - **Comparison:** O-2. The underlying status `CONFLICTING_EVIDENCE` is kept, and IS-13 is `UNKNOWN` (not run).
2. **Multiple classes established.**
   - **Diagnostic:** S-1 is `POLICY_UNDECIDED` for standalone and `SCOPE_EXCLUDED` for comparison.
   - **Standalone:** undecided (D-3/D-7), and no refusal is implied.
   - **Comparison:** O-2, IS-12 `FAIL`.
3. **No class record.**
   - **Diagnostic:** S-1 `MISSING`.
   - **Standalone:** undecided (D-3).
   - **Comparison:** O-2, IS-12 `UNKNOWN`. This is not a scope failure.
4. **Instruments outstanding at E established.**
   - **Diagnostic:** S-8 `SCOPE_EXCLUDED`.
   - **Standalone:** not applicable.
   - **Comparison:** O-2, IS-11 `FAIL`.
5. **IS-11 record missing.**
   - **Diagnostic:** S-8 `MISSING`.
   - **Standalone:** not applicable.
   - **Comparison:** O-2, IS-11 `UNKNOWN`.
6. **A known 2-for-1 split after the filing, with a recorded factor and counts on the pre-split basis.**
   - **Diagnostic:** S-5 `MISMATCH`, with the reason "adjustment not authorized". The factor is used for reconciliation only.
   - **Standalone:** `INSUFFICIENT_EVIDENCE`.
   - **Comparison:** O-2, IS-13 `FAIL`.
7. **Counts verified on the post-split basis, with no-event evidence for (presentation, d] meeting an approved criterion.**
   - **Diagnostic:** S-5 `PASS`. No "no split ever" evidence is required.
   - **Standalone:** no effect from S-5.
   - **Comparison:** S-5 is not a blocker.
8. **The sources were searched and no event was found, but no approved criterion exists.**
   - **Diagnostic:** S-5 or S-7a `MISSING`.
   - **Standalone:** undecided (D-3).
   - **Comparison:** O-2, IS-13 `UNKNOWN`.
9. **A buyback in (E, d] is known, and its effect has not been assessed.**
   - **Diagnostic:** S-7b `POLICY_UNDECIDED`.
   - **Standalone:** undecided (D-3/D-4).
   - **Comparison:** O-2, IS-13 `UNKNOWN`.
10. **The S-6 components are known and no criterion exists.**
    - **Diagnostic:** S-6 `POLICY_UNDECIDED`.
    - **Standalone:** undecided (D-3/D-2).
    - **Comparison:** O-2, IS-13 `UNKNOWN`.
11. **Simultaneous: S-2 `CONFLICT` and S-1 `MISSING`.**
    - **Diagnostic:** both are recorded, and the conflict is not erased.
    - **Standalone:** undecided (D-3). Both reasons are kept.
    - **Comparison:** O-2, with IS-13 `UNKNOWN` (conflict detail) and IS-12 `UNKNOWN`.
12. **Simultaneous: S-5 `MISMATCH` and S-2 `MISSING`.**
    - **Diagnostic:** both are recorded.
    - **Standalone:** `INSUFFICIENT_EVIDENCE` (the mismatch), with the missing reason kept.
    - **Comparison:** O-2, IS-13 `FAIL`, with both reasons.

## 6. The owner choices still open

**Rules alone leave suitability unresolved.** Approving S-1 to S-8 does not let any rule that depends on data or on an undecided criterion reach `PASS`:
- **S-2** needs data.
- **S-3** needs D-5 and data.
- **S-5 and S-7a** need D-8 and data.
- **S-6** needs D-2 and data.
- **S-7b** needs D-4 when changes are known.
- **S-1, S-8** and the S-5 basis evidence need records.

No tolerance or evidentiary criterion is defensible from the available evidence, and choosing one for coverage is excluded. The consequence:
- under the proposed comparison mapping, every comparison's share element is `UNKNOWN`;
- the standalone consumer effect of `MISSING` remains undecided.

**Production is unchanged regardless of these choices.** This is a documentation-only task, and no implementation or activation is authorized. That holds whichever future policy is chosen.

**The decisions:**
- **D-1 Rules and outcomes.** Approve the statuses in §4.1, rules S-1 to S-8, the reconciliation in §4.3, the EPS limits in §4.4, the temporal and evidence-of-absence rules in §4.5, and the outcomes and table in §5. This includes the proposed structural-mismatch materiality in §5.2, item 2.
- **D-2 Accuracy criterion at E (S-6).** *Recommended: none yet*, so S-6 stays `POLICY_UNDECIDED` when the components are known.
- **D-3 Future standalone consumer policy** for `MISSING`, non-input `CONFLICT` and `POLICY_UNDECIDED`:
  - (a) refuse with `INSUFFICIENT_EVIDENCE`;
  - (b) proceed, with the proxy labelled and the reasons recorded;
  - (c) leave undecided until an implementation is proposed.

  *Recommended: (c).* No diagnostic can run without data, and the choice affects consumers only once implemented. Whether (b) fits U6 is for the owner to decide.
- **D-4 Known changes through d (S-7b).** The criterion for assessing a known change. *Recommended: none yet*, so such changes stay `POLICY_UNDECIDED`. Events nobody knows about are `MISSING` under S-7a and D-8. No roll-forward is proposed.
- **D-5 Scale check (S-3).** The method and tolerance. *Recommended: none yet*, so S-3 stays `POLICY_UNDECIDED`.
- **D-6 How S0 §2.2's dilution reconciliation relates to IS-11.** *Recommended:* keep the reconciliation in both scopes (§4.3).
- **D-7 Standalone multiclass treatment.** *Recommended: leave undecided*, with no refusal implied (§4.2 S-1).
- **D-8 Evidentiary criterion for "no event"** (S-5, S-7a). *Recommended: leave unresolved*, so a negative search stays `MISSING`.

**Separate later work,** each needing its own authorization:
- **Data:** period-end common shares at E; basic weighted shares; split, stock-dividend, buyback and issuance evidence; class records; scale-check inputs.
- **Schema (D17):** statuses, reasons and the separate comparison fields.
- **Implementation:** the diagnostic in both point-in-time modes.
- **Activation.**
- **A future decision:** a U6, P2 and IS-13 amendment to adjust or replace the denominator, or to roll claims forward.

**Not affected:** Q3/TTM.

**Coverage cost.** This follows from the definitions and was not measured:
- no share element can pass, and comparisons are already blocked by other prerequisites;
- for illustration, all 27 issuer-dates the committed DEVELOPMENT grid found NOT_BLOCKED would be suitability-`MISSING` (S0B3 §11.7).

## 7. Conflicts found (reported, not resolved)

1. **Two docstrings in `reverse_dcf.py` disagree.**
   - The round-3 docstring (`:89-108`) says `diluted_shares` is "always whatever share count was actually reported/outstanding as of that historical date", and that the UNADJUSTED price is "on the same (unadjusted, contemporaneous) basis".
   - The S0b-2 docstring (`:131-134`) and P2 call it a weighted average.
   - Example 4 shows the claim of a common basis fails across a split.
2. **[`ENGINE_SPEC.md`](ENGINE_SPEC.md) §81.2 against the code.** The spec requires split factors where applicable; `CorporateActionType` has none.
3. **S0 §2.2's dilution-reconciliation rule against IS-11.** The two cover different scopes (D-6).
4. **U6 against IS-13.** U6 refuses only on unsuitability or incoherence. IS-13 requires positive satisfaction for comparisons. Standalone handling of `MISSING`, non-input `CONFLICT` and `POLICY_UNDECIDED` is unstated (D-3).

## Appendix A: Synthetic calculations

**Fixed assumptions.**
- The engine formula from `reverse_dcf.py:503`, with g = g_T = 0, N = 5, r = 10% and R_0 = 1,000.
- With those values, m* = r·(P·S + ND)/R_0.
- The underwritten margin is a synthetic 15.5%.
- "True claims at d" are the synthetic claims at the price date d.

### A.1 Script

```python
# Synthetic only. Engine formula (reverse_dcf.py:503) with g = g_T = 0, N = 5, r = 10%, R0 = 1,000.
def px(R, g, m, r, gT, N, nd, sh):
    pv = f = 0.0
    for t in range(1, N + 1):
        f = R * (1 + g) ** t * m
        pv += f / (1 + r) ** t
    return (pv + f * (1 + gT) / (r - gT) / (1 + r) ** N - nd) / sh

def m_star(P, S, ND):                       # implied margin solved by bisection on the engine formula
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if px(1000.0, 0, mid, 0.10, 0, 5, ND, S) < P else (lo, mid)
    return mid

m_u = 0.155                                  # synthetic underwritten margin, fixed
rows = [  # case, P (price at d), proxy S, true claims (S, ND) at the comparison date, ND used by the engine
    ("1 stable",                       10.0, 100.0,       (100.0, 500.0), 500.0),
    ("2 buyback 20 @10, last month",   10.0, 100 - 20/12, (80.0, 700.0),  700.0),
    ("3 issuance 20 @10, last month",  10.0, 100 + 20/12, (120.0, 300.0), 300.0),
    ("4 2:1 split after filing",        5.0, 100.0,       (200.0, 500.0), 500.0),
    ("7 after E: buyback 20 @8",       10.0, 100.0,       (80.0, 660.0),  500.0),
    ("7b after E: buyback 20 @10",     10.0, 100.0,       (80.0, 700.0),  500.0),
]
for name, P, Sp, (St, NDt), NDe in rows:
    a, b = m_star(P, Sp, NDe), m_star(P, St, NDt)
    print(f"{name:32s} m*(engine inputs)={a:.4%}  m*(true claims at d)={b:.4%}  "
          f"gap engine={m_u - a:+.4%}  gap true={m_u - b:+.4%}")

# 5 potential dilution: 10 options, strike 5; treasury-stock increment at price p = 10*(1 - 5/p)
for p_avg in (10.0, 8.0):
    inc = 10 * (1 - 5 / p_avg)
    print(f"5 dilution, avg price {p_avg}: increment {inc:.2f}, m*(diluted)={m_star(10.0, 100 + inc, 500.0):.4%}, "
          f"m*(basic 100)={m_star(10.0, 100.0, 500.0):.4%}, m*(basic + intrinsic claim 50)={0.1 * (1000 + 500 + 50) / 1000:.4%}")

# 6 identical engine inputs, different truths
print("6a", f"{m_star(5.0, 100.0, 500.0):.4%} (no split, price fell)  vs  {m_star(5.0, 200.0, 500.0):.4%} (2:1 split)")
print("6b", f"{m_star(10.0, 100 - 20/12, 700.0):.4%} (flat at 98.33)  vs  {m_star(10.0, 80.0, 700.0):.4%} (late buyback)")

# 8 owner's intrinsic-value example: fixed model EV 2,000
EV = 2000.0
print("8 per-share model value:", (EV - 500) / 100, "->", (EV - (500 + 20 * 10)) / 80)

# 9 offsetting components: basic WA 97 (drift -3 vs S_E 100) + historical dilutive increment 3 = diluted WA 100
basic_wa, inc, S_E = 97.0, 3.0, 100.0
print("9 diluted proxy", basic_wa + inc, "== S_E", S_E, "| drift", basic_wa - S_E, "| historical dilution", inc)

# 10 EPS scale check: known positive numerator n (assumed exact), reported EPS rounded to delta = 0.005, EPS - delta > 0
for eps, n in ((0.10, 10.0), (5.00, 500.0)):
    mid, lo, hi = n / eps, n / (eps + 0.005), n / (eps - 0.005)
    print(f"10 n {n}, EPS {eps:.2f}: count in [{lo:.3f}, {hi:.3f}] around {mid:.3f}  "
          f"(deviations {lo / mid - 1:+.4%} / {hi / mid - 1:+.4%}; asymmetric)")
```

### A.2 Expected output

```text
1 stable                         m*(engine inputs)=15.0000%  m*(true claims at d)=15.0000%  gap engine=+0.5000%  gap true=+0.5000%
2 buyback 20 @10, last month     m*(engine inputs)=16.8333%  m*(true claims at d)=15.0000%  gap engine=-1.3333%  gap true=+0.5000%
3 issuance 20 @10, last month    m*(engine inputs)=13.1667%  m*(true claims at d)=15.0000%  gap engine=+2.3333%  gap true=+0.5000%
4 2:1 split after filing         m*(engine inputs)=10.0000%  m*(true claims at d)=15.0000%  gap engine=+5.5000%  gap true=+0.5000%
7 after E: buyback 20 @8         m*(engine inputs)=15.0000%  m*(true claims at d)=14.6000%  gap engine=+0.5000%  gap true=+0.9000%
7b after E: buyback 20 @10       m*(engine inputs)=15.0000%  m*(true claims at d)=15.0000%  gap engine=+0.5000%  gap true=+0.5000%
5 dilution, avg price 10.0: increment 5.00, m*(diluted)=15.5000%, m*(basic 100)=15.0000%, m*(basic + intrinsic claim 50)=15.5000%
5 dilution, avg price 8.0: increment 3.75, m*(diluted)=15.3750%, m*(basic 100)=15.0000%, m*(basic + intrinsic claim 50)=15.5000%
6a 10.0000% (no split, price fell)  vs  15.0000% (2:1 split)
6b 16.8333% (flat at 98.33)  vs  15.0000% (late buyback)
8 per-share model value: 15.0 -> 16.25
9 diluted proxy 100.0 == S_E 100.0 | drift -3.0 | historical dilution 3.0
10 n 10.0, EPS 0.10: count in [95.238, 105.263] around 100.000  (deviations -4.7619% / +5.2632%; asymmetric)
10 n 500.0, EPS 5.00: count in [99.900, 100.100] around 100.000  (deviations -0.0999% / +0.1001%; asymmetric)
```

### A.3 What each example shows

1. **Stable shares.** The proxy is correct. Production still cannot *establish* that stability without S_E and component data (S-2, S-6).
2. **Buyback late in the year.** The cash is in net debt but the shares are not, so the gap flips sign (Q-b).
3. **Issuance late in the year.** The gap is overstated about 4.7×: +2.33 pp against a true +0.50 pp (Q-b).
4. **A 2-for-1 split after the filing.** The unadjusted post-split price is divided by pre-split shares, which looks falsely cheap (Q-c, S-5).
5. **Potential dilution.** The treasury-stock increment depends on the average price and ignores time value. For comparisons, IS-11 excludes this case.
6. **Identical engine inputs with different truths.** In each pair, the engine cannot tell the cases apart, so suitability is `MISSING`, not `PASS`.
7. **A buyback after E, executed at 8 while the price at d is 10.** The market-implied value differs: 14.6% against 15.0%. Only an execution at the price on date d (7b) leaves it unchanged (Q-d).
8. **The owner's intrinsic-value example.** A buyback at a market price below model value raises model value per share from 15.00 to 16.25. Trading at the market price is therefore not neutral per share in general (Q-d).
9. **Offsetting components.** Equality with S_E conceals a drift of −3 and historical dilution of +3 (§4.3).
10. **The EPS scale check.** The bounds are asymmetric, and their width depends on the size of EPS. The numerator is assumed exact (§4.4).

## 8. Owner decision (2026-10-23 UTC, bounded)

This was recorded against the brief at `b67cb0a1159aa8c0f2afcd31ae3ab57e400a687f` (Revision 2). §0 to §7 and Appendix A are preserved as proposed.

### 8.1 Approved: analytical principles only

1. **Five separate questions.** Snapshot coherence, the proxy's accuracy at E, split consistency, financing and share changes through d, and knowability at T are kept separate (§2).
2. **Five conceptual distinctions.** An established mismatch, missing evidence, conflicting evidence, an undecided policy and an established comparison-scope exclusion are distinguished.
   - These are **conceptual distinctions only**.
   - They do not authorize persisted fields or a new status taxonomy.
3. **D-6.** Timing drift and historical dilution are reconciled separately in **both** scopes. IS-11 at the snapshot does not remove the need to examine dilution during the averaging period (§4.3).
4. **Equality is not precision.** Equality of reported totals neither bypasses the reconciliation nor establishes precision.
5. **A search log is not absence.** It does not establish that an event did not occur.
6. **A split factor is for diagnostic use only.** Reconciling counts with an evidenced split factor does **not** authorize:
   - changing the valuation denominator;
   - rewriting claims;
   - resolving conflicting claims.

### 8.2 Not approved

1. D-1, as a blanket approval of S-1 to S-8, their complete outcome mapping (§5) or the worked table (§5.3).
2. The proposed rule treating every structural mismatch as material (§5.2).
3. Any new standalone refusal, continuation or precedence rule.
4. D-2, D-3, D-4, D-5, D-7 and D-8.

### 8.3 Effect

- **The approved comparison requirements are unchanged:** IS-11, IS-12 and IS-13, with §10.4 of the accounting RFC.
- **Q2 remains unresolved.**
- **No `SUITABLE` determination** and no production behaviour is authorized.
- **U6, P2, `ENGINE_SPEC.md`, code, schemas and data are unchanged.**
- **Gates:** outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, and the S0 gate is not passed.

## 9. Proposed evidence study (design only; not authorized, not run)

**Purpose:** gather the smallest body of evidence that can inform the remaining decisions. It does not authorize S0d or any other stage. No source is fetched, no model is invoked and no record is created by this document.

### 9.1 What can be measured, and what needs a policy judgment regardless

**Measurable for the chosen cases** (descriptive only):
1. The sizes of timing drift and historical dilution, and whether they offset.
2. Whether a reference count S_E, basic weighted shares, the dilutive increment, the EPS numerator and EPS exist in the filings, and at what reported precision (XBRL `decimals`).
3. Scale anomalies among those quantities.
4. Split and stock-dividend events affecting the counts or the price basis, with their effective, announcement and acceptance dates.
5. Share and financing changes in (E, d] that were documented in sources public by d.
6. Mechanically, the effect of each component on the implied margin and on implied price per share (§9.4, M-8).

**These need an owner judgment, whatever the data show:**
- an acceptable accuracy error (D-2);
- the standalone consumer policy (D-3);
- the criterion for a known change (D-4);
- the acceptance of a scale check (D-5). The measured precision can inform it, not decide it;
- multiclass treatment (D-7);
- the evidentiary standard for absence (D-8);
- whether a structural mismatch is material;
- any U6, P2 or IS-13 amendment.

### 9.2 Required quantities, sources, dates, precision and provenance

**For each case** (an issuer, and a fiscal year ending at E), every quantity is recorded with:
- **Provenance:** the accession, the acceptance time, the element and namespace, the context id and period, the unit, any dimensions, and `decimals`.
- **Visibility:** `publicly_available_at` uses the S0B3 conservative bound (S0B3 §2), and the collection time is recorded as the recording time.
- **Claims:** every claim stays independent. Differing values are recorded side by side, never resolved.

**The quantities:**
1. **Q-1 Proxy.** The diluted weighted average (`us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`) for the annual period ending at E, from the original 10-K instance document. Later filings' values for the same period are recorded separately.
2. **Q-2 Basic weighted average.** `us-gaap:WeightedAverageNumberOfSharesOutstandingBasic`, same period and filing.
3. **Q-3 Dilutive increment.** Any tagged increment elements, plus diluted minus basic, labelled as derived. Differences between the two are recorded.
4. **Q-4 Reference count S_E.** `us-gaap:CommonStockSharesOutstanding` at the instant E, from the balance sheet or equity statement.
   - Where they are tagged, `CommonStockSharesIssued` and `TreasuryStockShares` at E are recorded too, as a same-filing reconciliation. They share their origin with Q-4, which is noted.
   - Dimensioned (class) facts are recorded separately and never summed without a class record.
5. **Q-5 Cover-page count.** `dei:EntityCommonStockSharesOutstanding`, with its own date. It is used **only** as evidence of the level after E, never as S_E.
6. **Q-6 EPS inputs.** The diluted EPS numerator (for example `NetIncomeLossAvailableToCommonStockholdersDiluted`) and `EarningsPerShareDiluted`, with `decimals`, for the scale bounds in §4.4.
7. **Q-7 Anti-dilutive exclusions.** `AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount`, where tagged.
8. **Q-8 Split and stock-dividend evidence.** Ratio facts (for example `StockholdersEquityNoteStockSplitConversionRatio1`), the relevant notes, and 8-K announcements, each with its effective, announcement and acceptance dates.
9. **Q-9 Changes in (E, d].** Repurchase tables in 10-Q Part II Item 2, equity statements, subsequent-events notes and cover-page counts, each from a source public by d.

**The dates.** E is the fiscal year-end. d is fixed in advance for every case as **two** evaluation points, with research as of T = d at each:
- d₁, the acceptance date of the original 10-K;
- d₂ = E + 180 days.

**Precision.** XBRL instance documents carry `decimals`; the companyconcept API does not (S0 §1.1). Precision is therefore taken from the instance documents. Where `decimals` is absent, the precision is recorded as unknown, never assumed.

### 9.3 Fixed case selection

**DEVELOPMENT exposure.** All cases come from the frozen 13-issuer DEVELOPMENT set already used in the S0B3 measurement (S0B3 §1): AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH and WMT.
- These issuers have prior exposure: Corpus V2 preregistration, S0B3, N2 and the economic-change pilot.
- The study is descriptive and cannot serve as VALIDATION evidence.
- No VALIDATION or reserve issuer is used (the S0B3 partition checks apply).

**The census: 13 cases.** For each issuer, the latest fiscal year whose original 10-K was public by the fixed cutoff T₀ = 2026-10-01T00:00:00Z, the same cutoff as S0B3.

**Pre-declared flagged cases: 2.** These are the annual issuer-periods that S0B3 §11.5 flagged as possible retroactive share-count changes:
- WMT, fiscal year to 2022-01-31;
- MCD, FY2021.

They are analysed **separately** from the census, because they were chosen on prior signals. HON Q2 2025 is excluded in advance because it is a quarterly period, which belongs to Q3/TTM.

**Rules:**
- No case is added, dropped or replaced after any new evidence is seen.
- The categories (stability, timing change, historical dilution, split, missing evidence) are **reported outcomes, not selection criteria**. A category that does not occur is reported as absent, not filled in with extra cases.
- Cases with missing evidence are kept and counted. Examples are AAPL, HD and JNJ, whose 52/53-week years production cannot anchor.

### 9.4 Measurements fixed before any new results are seen

Each case is measured at E, and at d₁ and d₂ where relevant.

- **M-1 Timing drift:** basic weighted average − S_E, in shares and relative to S_E.
- **M-2 Historical dilution:** diluted − basic, and the tagged increment, with any difference between the two.
- **M-3 Total proxy error:** diluted weighted average − S_E. Offsetting is recorded when |M-1| + |M-2| > |M-3|.
- **M-4 Precision:** the half-unit interval implied by each fact's `decimals`, propagated to M-1 to M-3. A difference that lies within that interval is recorded as "within reported precision", not as zero.
- **M-5 Scale:** the orders of magnitude of Q-1 to Q-6, and the asymmetric EPS-implied count interval of §4.4 where the numerator applies. These are reported, not judged.
- **M-6 Split basis:** the events found, with their dates and factors; whether counts in the original and later filings differ by a recorded factor; and the basis of each count relative to d₁ and d₂.
- **M-7 Changes through d:** the share or financing changes in (E, d] found in sources public by d, listed with each source. When none is found, the result is "none found in the named sources", never "none occurred".
- **M-8 Valuation effect:** for each component, its relative size ε of S_E mapped through the zero-growth identity, Δm*/m* = ε·w.
  - w is the market capitalization's share of EV, taken on the fixed grid {0.25, 0.50, 0.75, 1.00}.
  - Implied price per share scales by 1/(1+ε).
  - No market prices are collected. Appendix B verifies the identity against the engine formula.
- **M-9 Evidence availability:** for every quantity, whether it was available, missing or conflicting under research as of d₁ and d₂. The recording times are kept for any later replay.

**No thresholds.** No tolerance, pass rate or coverage target is defined, and no result is classified as acceptable.

### 9.5 What the study could and could not establish

**Could establish,** for these 15 cases only:
- the observed sizes, signs and offsetting of the components;
- whether the required evidence exists, and with what reported precision;
- concrete instances of basis inconsistency or scale anomaly;
- the mechanical size of their valuation effect.

**Could not establish:**
- **an acceptable error tolerance:** observed differences do not determine one (D-2);
- **population frequencies:** the cases are few, DEVELOPMENT-exposed and mostly large-cap;
- **that a search was complete,** or that no event occurred (D-8);
- **the causes of differences.** Explanations from reading filings remain sourced claims, not established findings;
- **suitability** for any real comparison or standalone result;
- **VALIDATION** evidence of any kind.

### 9.6 Authorizations needed before any execution

1. **E-1 Design freeze.** Approve this design and commit a preregistration manifest before any fetch. The manifest would fix the case list, T₀, d₁ and d₂, the elements, the measurements and the output formats.
2. **E-2 Source collection.** SEC EDGAR only:
   - for each case: the original 10-K and any 10-K/A instance documents, 10-Q instance documents and documents within (E, E+180d], and 8-K filings in the averaging window and (E, d₂];
   - filing indexes and acceptance times.

   The proposed limits are SEC fair-access rules with the production user agent; at most 5 requests per second; **at most 600 requests and 2 GB in total**; and no market prices or other sources.
3. **E-3 Manual work.** One human reader to read the equity, EPS and subsequent-events notes and the repurchase tables for 15 cases, at an estimated 10–15 hours. A second reader would check any classification. **No semantic model participants**, unless they are separately authorized.
4. **E-4 Storage.**
   - Raw files go in a git-ignored directory under `diagnostics/`, with a sha256 manifest.
   - Committing derived tables (CSV or JSON) and a results document needs approval.
   - No production repository records, observations or claims are created.
5. **E-5 Tooling.** A read-only diagnostic script under `diagnostics/`, using the standard library only; the project declares no runtime dependencies. Any new dependency needs approval. It would not change production code.
6. **E-6 Resource limits.** A maximum elapsed time for collection and analysis, and a stop rule: if any limit is reached, stop and report; never extend silently.

## Appendix B: Verifying the M-8 identity

The zero-growth identity behind M-8 is checked against the engine formula (`reverse_dcf.py:503`). Everything is synthetic.

```python
# Study measurement M-8 (Appendix B): effect of a relative share-count error e on the implied margin.
# Zero-growth engine identity: m* = r*(P*S + ND)/R0, so with S_proxy = S_E*(1 + e) and w = P*S_E/(P*S_E + ND):
#   m*(proxy)/m*(S_E) - 1 = e*w ;  implied price per share at fixed m scales by 1/(1 + e).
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

P, S_E = 10.0, 100.0
for w in (0.25, 0.50, 0.75, 1.00):
    ND = P * S_E * (1 / w - 1)                      # net debt that gives market-cap share w of EV
    base = m_star(P, S_E, ND)
    cells = []
    for e in (-0.05, -0.01, 0.01, 0.05):
        rel = m_star(P, S_E * (1 + e), ND) / base - 1
        assert abs(rel - e * w) < 1e-9                # engine solve agrees with the identity
        cells.append(f"{rel:+.4%}")
    print(f"w={w:.2f}  e=-5%: {cells[0]}  e=-1%: {cells[1]}  e=+1%: {cells[2]}  e=+5%: {cells[3]}")
for e in (-0.05, 0.05):
    print(f"per-share value factor at e={e:+.0%}: {1 / (1 + e):.6f}")
```

**Expected output:**

```text
w=0.25  e=-5%: -1.2500%  e=-1%: -0.2500%  e=+1%: +0.2500%  e=+5%: +1.2500%
w=0.50  e=-5%: -2.5000%  e=-1%: -0.5000%  e=+1%: +0.5000%  e=+5%: +2.5000%
w=0.75  e=-5%: -3.7500%  e=-1%: -0.7500%  e=+1%: +0.7500%  e=+5%: +3.7500%
w=1.00  e=-5%: -5.0000%  e=-1%: -1.0000%  e=+1%: +1.0000%  e=+5%: +5.0000%
per-share value factor at e=-5%: 1.052632
per-share value factor at e=+5%: 0.952381
```
