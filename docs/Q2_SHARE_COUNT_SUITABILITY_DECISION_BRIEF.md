# Q2/K12 Decision Brief: Share-Count Suitability for the Reverse DCF

**Status: PROPOSED — UNAPPROVED.** This is a read-only decision brief, written 2026-10-22 UTC.
- **Baseline:** `master` at `3fc77d43ad8ddf1674e0d28e327c3b6a52141371`. Every line reference below is to that commit.
- **What it approves:** nothing. No Q2 rule, threshold, `UNKNOWN` policy, U6 amendment, data acquisition, schema, implementation or activation.
- **What it changes:** nothing in any authority document, code, schema, data or historical record.
- **Gates:** unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, and the S0 gate is not passed.
- **Revision:** this is the revised brief. It replaces a first version given only in conversation, and §0 lists the corrections.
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
   - Net income divided by diluted EPS was wrongly treated as independent corroboration. It shares its origin with the share count, is limited by rounding, and can check only the weighted-average denominator's gross scale (§4.3).
   - IS-11 concerns instruments outstanding at the snapshot, not dilution earlier in the averaging period. Historical dilution and timing drift are now reconciled separately (§4.2).
   - Equality of the proxy with the period-end count no longer bypasses any other rule.
4. **Outcomes.** Diagnostic and consumer outcomes are now separate for an established mismatch, missing evidence, conflicting evidence and a comparison-scope exclusion. Several reasons can coexist (§5).
5. **Time.** The rules now cover system supersession and public supersession, keep an event's effective date apart from its availability and recording, and give "no event occurred" a defined search scope (§4.4).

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

**Not settled by U6:** whether a standalone valuation proceeds when suitability is `UNKNOWN`. That is an owner choice (D-3).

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

These rules are proposed and unapproved. Each rule records one status, `PASS`, `MISMATCH`, `MISSING` or `CONFLICT`, with reasons.

### 4.1 The rules

**S-1 Entity and class.**
- `PASS`: a record establishes one class of common stock, and the priced security is that class.
- `MISMATCH`: more than one class is established.
- `MISSING`: no record.

**S-2 Reference count at E.**
- `PASS`: one FACT common-shares-outstanding count at E, non-dimensional, in shares, visible under the applicable semantics.
- `CONFLICT`: differing independent values.
- `MISSING`: none.

**S-3 Scale.**
- `PASS`: both the proxy and the reference count pass a scale check whose method and tolerance the owner has approved (§4.3).
- `MISMATCH`: a contradiction of unit or scale is established.
- `MISSING`: no approved check, or no inputs to one.

**S-4 Snapshot coherence.**
- `PASS`: the existing S0b-2 and period-identity checks pass.
- Their existing refusals are unchanged and are not reclassified by this diagnostic.

**S-5 Split basis through d.**
- `PASS`: a record with a defined search scope (§4.4) establishes that no split, reverse split or stock dividend took effect in (proxy period start, d].
- `MISMATCH`: such an event is established and no approved factor exists.
- `MISSING`: no record.

**S-6 Accuracy at E.**
- `PASS`: the reconciliation in §4.2 is complete, and each component meets an owner-approved criterion.
- `MISMATCH`: a component is established to fail an approved criterion.
- `MISSING`: components unavailable, or **no criterion approved**.

**S-7 Changes through d.**
- `PASS`: a record with a defined search scope establishes that no issuance, buyback or other share change occurred in (E, d], or that changes meet an owner-approved criterion.
- `MISMATCH`: a change is established that fails an approved criterion.
- `MISSING`: anything else.

**S-8 Comparison scope** (comparisons only).
- `PASS`: IS-11 and IS-12 hold.
- Otherwise `SCOPE_EXCLUDED`. This rule never applies to standalone valuations.

### 4.2 Reconciling the proxy at E (S-6)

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

**Equality is not enough.** A proxy equal to S_E does **not** pass on its own: components can offset. In Example 9, a drift of −3 and historical dilution of +3 net to exactly zero. Every rule still applies, and both components are recorded.

**Equality of reported values is not equality of quantities.** Without `decimals`, equal reported values show only that the rounded figures match, not that the quantities do. No tolerance is proposed.

### 4.3 Scale checks: what net income ÷ diluted EPS can and cannot show

**Shared origin.** Diluted EPS is computed by the filer from the same diluted weighted average and an EPS numerator. A ratio derived from that EPS is not independent evidence of the count.

**The applicable numerator** is income available to common shareholders under the diluted calculation. That means after preferred dividends, with dilutive adjustments, and under two-class allocations where they apply. It is not necessarily reported net income.

**Rounding.** EPS reported to the cent bounds the implied count only within ±0.005/EPS (Example 10):
- ±5.0% at an EPS of 0.10;
- ±0.1% at 5.00.

Near-zero or negative EPS gives no useful bound.

**What it can and cannot check:**
- **Can:** under stated conditions, it can detect a gross scale error in the *weighted-average* tag, such as a ×10⁶ difference.
- **Cannot:** it says nothing about the scale of the period-end count S_E. That would need its own check.

**No method or tolerance is proposed.** Both are owner decisions (D-5).

### 4.4 Temporal rules

**`RESEARCH_AS_OF(T)`:**
- An item is visible only if its conservative `publicly_available_at` ≤ T.
- Within one claim lineage, the current version is the latest by public availability (`src/investment_engine/point_in_time/temporal.py:13-15`, `:72-73`).
- SEC share facts carry independent claim ids, so a later filing's restated value does not supersede the original. The two coexist and conflict (Option D).
- Evidence backfilled after T but public before T is admissible.
- Evidence public after T is never used, even if it concerns an event before T.

**`OPERATIONAL_REPLAY_AS_OF(T)`:**
- An item is visible only if `recorded_at` ≤ T.
- Versions are ranked by recorded time, which is system supersession (`temporal.py:16-17`, `:74-75`).
- Replay reproduces the classification the system could have made, and backfill never changes a replayed result. Stored outcomes are append-only.
- The `superseded_*` fields are informational; current status is recomputed (`temporal.py:28-33`).
- The reverse DCF currently reads `RESEARCH_AS_OF` only (`reverse_dcf.py:168`), so a replay of the diagnostic would need implementation.

**Event time is not evidence time.** A split's or buyback's *effective* or *execution* date is kept separate from when evidence of it became public and when it was recorded.
- An event effective before d but disclosed after T is unknowable at T, so the rule gives `MISSING`.
- Under `RESEARCH_AS_OF`, the classification never uses that later disclosure.

**"No event occurred" needs a defined search scope.** The record must name:
- the sources searched (for example the issuer's 10-K, 10-Q and 8-K filings, and named exchange or corporate-action notices);
- the window searched;
- the time of the search;
- each source's availability.

Absence from the current feed, or from stored data, never establishes that no event occurred.

## 5. Proposed outcomes

### 5.1 Diagnostic outcome

1. **Statuses are kept separately:**
   - `MISMATCH` (established);
   - `MISSING` (evidence absent);
   - `CONFLICT` (differing evidence);
   - `SCOPE_EXCLUDED` (comparisons only).
2. **The overall diagnostic** is `SUITABLE` only if every applicable rule is `PASS`. Otherwise it records **every** non-`PASS` rule, with its status and reasons, and nothing is collapsed.
3. **`CONFLICT` is never rewritten as `MISSING` or `UNKNOWN`.** A conflict already stored on an input survives in the record.

### 5.2 Consumer outcomes

**Standalone `ExpectationsGap`:**
1. **Existing input refusals come first, unchanged.** Precedence among failed inputs stays as it is: a conflict comes before other failures (`reverse_dcf.py:1800-1801`). The diagnostic runs only on a resolved proxy.
2. **Proposed precedence among diagnostic statuses (new):**
   - `CONFLICT` → `CONFLICTING_EVIDENCE`;
   - else `MISMATCH` → `INSUFFICIENT_EVIDENCE` (U6's "materially unsuitable");
   - else `MISSING` → **owner choice D-3**.
   - Every reason is kept in the evidence notes whichever status governs.
3. **`SCOPE_EXCLUDED` does not apply** to standalone valuations.

**Comparison:**
1. **Inheritance.** If the standalone gap is refused, the comparison inherits that state and carries no implied value.
2. **IS-13.** The comparison's IS-13 is `PASS` only when the diagnostic is `SUITABLE` with S-8 `PASS`. Otherwise IS-13 is `FAIL` (for `MISMATCH` or `SCOPE_EXCLUDED`) or `UNKNOWN` (for `MISSING` or `CONFLICT`), and the result is `NOT_COMPARABLE` under the approved AC-9 categories.
3. **Detail is preserved.** The diagnostic's own statuses, including `CONFLICT`, are kept in the reason detail.
4. **Identifiability passes through unchanged.**

## 6. The owner choices still open

**Rules alone leave suitability unresolved.** Approving S-1 to S-8 without D-2, D-4 and D-5 means S-6, S-7 and S-3 can never reach `PASS`:
- no evidence the engine currently stores can satisfy S-1, S-2, S-3, S-5, S-6 or S-7;
- no tolerance or criterion is defensible from the available evidence;
- choosing one to improve coverage is excluded.

The direct consequence:
- every comparison's share element is `UNKNOWN`;
- standalone behaviour depends on D-3.

**The decisions:**
- **D-1 Rules and outcomes.** Approve the targets in §2, rules S-1 to S-8, the reconciliation in §4.2, the temporal rules in §4.4 and the outcomes in §5. This includes the proposed precedence in §5.2, item 2.
- **D-2 Accuracy at E.** The S-6 criterion. Possible forms:
  - exact recorded equality of each component, which needs known precision;
  - a relative tolerance, whose level is arbitrary and leverage-dependent;
  - a decision-invariance test, which hides errors of magnitude;
  - or **none yet**, leaving S-6 `MISSING`.

  *Recommended: none yet.*
- **D-3 Standalone `MISSING`.** One of:
  - (a) refuse with `INSUFFICIENT_EVIDENCE`, which is conservative and **blocks every current standalone result**;
  - (b) proceed, with the proxy labelled and the missing rules recorded (this needs a schema field);
  - (c) keep today's behaviour unchanged until data exist.

  No option is presumed. *My recommendation is (c), as the smallest change, with (a) as the conservative alternative.* Only (a) and (b) would change consumer behaviour, and whether (b) fits U6 is for the owner to decide.
- **D-4 Intervening changes (S-7).** Choose whether undocumented changes through d count as `MISSING` (recommended) or need a criterion, and state that no roll-forward is authorized.
- **D-5 Scale check (S-3).** The method and tolerance, or none yet (recommended).
- **D-6 How S0 §2.2's dilution-reconciliation rule relates to IS-11.** Keep it in both scopes, as §4.2 does (recommended).

**Separate later work,** each needing its own authorization:
- **Data:** period-end common shares at E; basic weighted shares; split, stock-dividend, buyback and issuance records with defined search scopes; class records; scale-check inputs.
- **Schema (D17):** diagnostic statuses and reasons, and the denominator label.
- **Implementation:** the diagnostic in both point-in-time modes.
- **Activation.**
- **A future decision:** a U6, P2 and IS-13 amendment to divide by a verified same-date count, or to roll claims forward.

**Not affected:** Q3/TTM.

**Coverage cost of the recommended path.** This follows from the definitions and was not measured:
- **Comparisons:** no comparison's share element can pass, and comparisons are already blocked by other prerequisites.
- **Standalone results:** unchanged under D-3(c), blocked entirely under D-3(a).
- **Illustration:** all 27 issuer-dates the committed DEVELOPMENT grid found NOT_BLOCKED would be suitability `MISSING` (S0B3 §11.7).

## 7. Conflicts found (reported, not resolved)

1. **Two docstrings in `reverse_dcf.py` disagree.**
   - The round-3 docstring (`:89-108`) says `diluted_shares` is "always whatever share count was actually reported/outstanding as of that historical date", and that the UNADJUSTED price is "on the same (unadjusted, contemporaneous) basis".
   - The S0b-2 docstring (`:131-134`) and P2 call it a weighted average.
   - Example 4 shows the claim of a common basis fails across a split.
2. **[`ENGINE_SPEC.md`](ENGINE_SPEC.md) §81.2 against the code.** The spec requires split factors where applicable; `CorporateActionType` has none.
3. **S0 §2.2's dilution-reconciliation rule against IS-11.** The two cover different scopes (D-6).
4. **U6 against IS-13.** U6 refuses only on unsuitability or incoherence. IS-13 requires positive satisfaction for comparisons. Standalone handling of `MISSING` is unstated (D-3).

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

# 10 EPS scale check: rounding of reported EPS to cents
for eps, ni in ((0.10, 10.0), (5.00, 500.0)):
    lo, hi = ni / (eps + 0.005), ni / (eps - 0.005)
    print(f"10 NI {ni}, EPS {eps:.2f} (+/-0.005): implied diluted WA in [{lo:.2f}, {hi:.2f}]  (+/-{(hi - lo) / 2 / (ni / eps):.1%})")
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
10 NI 10.0, EPS 0.10 (+/-0.005): implied diluted WA in [95.24, 105.26]  (+/-5.0%)
10 NI 500.0, EPS 5.00 (+/-0.005): implied diluted WA in [99.90, 100.10]  (+/-0.1%)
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
9. **Offsetting components.** Equality with S_E conceals a drift of −3 and historical dilution of +3 (§4.2).
10. **The EPS scale check.** Its precision depends on the size of EPS (§4.3).
