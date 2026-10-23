# Q2 Stage 2 pilot report

**Status:** generated mechanically from the execution artifacts. The free texts and interpretations below are model output, reproduced verbatim and **not assessed**. Nothing here adjudicates a reading, resolves a review item, or changes any measurement, record or gate.

**Harness:** `stage2-pilot-exec-1`, frozen 2026-10-23T05:43:23.512964+00:00. Rules sha256 `d7e96b294fb4a64f…`; SDK `anthropic` 1.11.0 (pre-existing, verified against the PyPI wheel).

## 1. Resource use

| Item | Value |
|---|---|
| Token-count attempts | 6 of 6 |
| Messages attempts | 6 of 6 |
| Ledger charge (conservative) | US$1.494896 (stop threshold US$5.25) |
| Reported input tokens | 169,764 |
| Reported output tokens (thinking included) | 40,792 |
| Run stopped | — |

| Request | Counted input | Upper estimate | Transport | Stop reason | Input | Output (thinking) | Charge | Basis |
|---|---|---|---|---|---|---|---|---|
| MCD INITIAL_READER | 23,940 | $0.445336 | RETURNED | end_turn | 23940 | 5993 (3496) | $0.21562 | REPORTED_USAGE |
| MCD BLINDED_VERIFIER | 23,986 | $0.4455384 | RETURNED | end_turn | 23986 | 7530 (3715) | $0.246544 | REPORTED_USAGE |
| WMT INITIAL_READER | 30,924 | $0.4760656 | RETURNED | end_turn | 30924 | 8315 (3171) | $0.289996 | REPORTED_USAGE |
| WMT BLINDED_VERIFIER | 30,970 | $0.476268 | RETURNED | end_turn | 30970 | 7913 (2727) | $0.28214 | REPORTED_USAGE |
| JNJ INITIAL_READER | 29,949 | $0.4717756 | RETURNED | end_turn | 29949 | 5956 (1856) | $0.238916 | REPORTED_USAGE |
| JNJ BLINDED_VERIFIER | 29,995 | $0.471978 | RETURNED | end_turn | 29995 | 5085 (1604) | $0.22168 | REPORTED_USAGE |

## 2. Response states and categorical agreement

### JNJ

Response states: reader `COMPLETE`, verifier `COMPLETE`. Categorical sub-questions with the same substantive value: **2 of 2**. Free-text semantic agreement: **unassessed**.

| Sub-question | Reader (checked) | Reader class | Verifier (checked) | Verifier class | Categorical agreement | Shared support families |
|---|---|---|---|---|---|---|
| JNJ-1 | The tagged fact us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements (context c-1, 2024-12-30..2025-12-28, value 124100000 shares, displayed 124.1 at scale 6) sits in the filing's EPS reconciliation table. There, the row containing the displayed value is described as "Potential shares exercisable under stock option plans". The table states amounts in millions. | QUALIFIED | In the rendered EPS reconciliation (Note 15), the tagged increment is the row 'Potential shares exercisable under stock option plans', 124.1 for 2025, in a table headed '(In Millions Except Per Share Amounts)'. The tagged fact is IncrementalCommonSharesAttributableToShareBasedPaymentArrangements, context c-1, 2024-12-30..2025-12-28, displayed 124.1 at scale 6, value 124100000 shares. | SUPPORTED_BY_CHECKS | NOT_APPLICABLE_FREE_TEXT | 4 |
| JNJ-2 | NO | SUPPORTED_BY_CHECKS | NO | SUPPORTED_BY_CHECKS | SAME_SUBSTANTIVE_VALUE | 2 |
| JNJ-3 | NOT_COMPARABLE | SUPPORTED_BY_CHECKS | NOT_COMPARABLE | SUPPORTED_BY_CHECKS | SAME_SUBSTANTIVE_VALUE | 2 |

### MCD

Response states: reader `COMPLETE`, verifier `COMPLETE`. Categorical sub-questions with the same substantive value: **0 of 2**. Free-text semantic agreement: **unassessed**.

| Sub-question | Reader (checked) | Reader class | Verifier (checked) | Verifier class | Categorical agreement | Shared support families |
|---|---|---|---|---|---|---|
| MCD-1 | — | CHECK_FAILED | Millions of shares. The income statement table that renders both rows has the header "In millions, except per share data". The rows read "Weighted-average shares outstanding–basic \| 713.4" and "Weighted-average shares outstanding–diluted \| 716.4" for 2025, so they are presented in millions of shares. The accompanying EPS disclosure likewise states share figures "(in millions of shares)". | SUPPORTED_BY_CHECKS | NOT_COMPARED_CHECK_FAILED | — |
| MCD-2 | — | CHECK_FAILED | — | CHECK_FAILED | NOT_COMPARED_CHECK_FAILED | — |
| MCD-3 | — | CHECK_FAILED | CONSISTENT | SUPPORTED_BY_CHECKS | NOT_COMPARED_CHECK_FAILED | — |

### WMT

Response states: reader `COMPLETE`, verifier `COMPLETE`. Categorical sub-questions with the same substantive value: **2 of 2**. Free-text semantic agreement: **unassessed**.

| Sub-question | Reader (checked) | Reader class | Verifier (checked) | Verifier class | Categorical agreement | Shared support families |
|---|---|---|---|---|---|---|
| WMT-1 | For this fact, us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identifies the Common Stock component of equity. In the Consolidated Statements of Shareholders' Equity, that is the 'Common Stock' / 'Shares' column, as distinct from the other equity components (Capital in Excess of Par Value, Retained Earnings, Accumulated Other Comprehensive Loss, noncontrolling interest). In the rendered statement, the fact at 2026-01-31 corresponds to the 'Balances as of January 31, 2026' entry of 7,969 in that column. | QUALIFIED | Within the packet, us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identifies the 'Common Stock' equity component. The labels read 'Common Stock [Member]' (standard role) and 'Common Stock' (terse role). In the presentation of the ConsolidatedStatementsofShareholdersEquity role, the member sits under us-gaap_ParentMember. The c-56 fact (us-gaap:CommonStockSharesOutstanding, instant 2026-01-31, displayed 7,969) is contained in the rendered Consolidated Statements of Shareholders' Equity. There, the 'Common Stock' column has a 'Shares' sub-column, and the 'Balances as of January 31, 2026' row shows 7,969 in that position. So the member identifies the common-stock-shares column of the equity roll-forward. It does not identify a sub-class or a partial slice of shares. | QUALIFIED | NOT_APPLICABLE_FREE_TEXT | 6 |
| WMT-2 | AFFIRMATIVE_STATEMENT_FOUND | SUPPORTED_BY_CHECKS (SINGLE_SOURCE_SUPPORT) | AFFIRMATIVE_STATEMENT_FOUND | SUPPORTED_BY_CHECKS (SINGLE_SOURCE_SUPPORT) | SAME_SUBSTANTIVE_VALUE | 1 |
| WMT-3 | YES | QUALIFIED | YES | SUPPORTED_BY_CHECKS | SAME_SUBSTANTIVE_VALUE | 4 |

## 3. Side by side (verbatim model output; semantic agreement unassessed)

### JNJ-1

> How does the packet label or describe the quantity reported as the tagged increment for this period?

**INITIAL_READER** — checked `The tagged fact us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements (context c-1, 2024-12-30..2025-12-28, value 124100000 shares, displayed 124.1 at scale 6) sits in the filing's EPS reconciliation table. There, the row containing the displayed value is described as "Potential shares exercisable under stock option plans". The table states amounts in millions.` (SUBSTANTIVE); annotations: QUALIFIED_UNVERIFIED_MAPPING

- Original answer: `The tagged fact us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements (context c-1, 2024-12-30..2025-12-28, value 124100000 shares, displayed 124.1 at scale 6) sits in the filing's EPS reconciliation table. There, the row containing the displayed value is described as "Potential shares exercisable under stock option plans". The table states amounts in millions.`, status `SUPPORTED_BY_PACKET`
- Interpretation: The description rests on the rendered EPS reconciliation table (JNJ-B1T-004), which is recorded as containing inline fact JNJ-B1F-009 by byte position. That is a structural association, not the naming-convention association covered by the execution notice. The displayed 124.1 appears in the 2025 column of the row "Potential shares exercisable under stock option plans". The label-linkbase terse label (JNJ-CL-002) carries the same wording. The standard label (JNJ-CL-001) reads "Incremental Common Shares Attributable to Dilutive Effect of Share-Based Payment Arrangements". Both label excerpts are tied to the concept only by the prefix_LocalName convention, which is unverified, and the answer does not depend on them.
- support `S1` (JNJ-A-009; D2 ok, D5 MATCH, survives): "FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit shares \| decimals -5 \| value 124100000"
- support `S2` (JNJ-B1F-009; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 124.1"
- support `S3` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Potential shares exercisable under stock option plans \| 124.1 \| 77.7 \| 94.1"
- support `S7` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "(In Millions Except Per Share Amounts) \| 2025 \| 2024 \| 2023"
- support `S8` (JNJ-B2-004; D2 ok, D5 NOT_CHECKABLE, survives): "The following is a reconciliation of basic net earnings per share to diluted net earnings per share for the fiscal years ended December 28, 2025, December 29, 2024 and December 31, 2023:"
- support `S9` (JNJ-CL-002; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| role http://www.xbrl.org/2003/role/terseLabel \| lang en-US \| Potential shares exercisable under stock option plans (in shares)"

**BLINDED_VERIFIER** — checked `In the rendered EPS reconciliation (Note 15), the tagged increment is the row 'Potential shares exercisable under stock option plans', 124.1 for 2025, in a table headed '(In Millions Except Per Share Amounts)'. The tagged fact is IncrementalCommonSharesAttributableToShareBasedPaymentArrangements, context c-1, 2024-12-30..2025-12-28, displayed 124.1 at scale 6, value 124100000 shares.` (SUBSTANTIVE)

- Original answer: `In the rendered EPS reconciliation (Note 15), the tagged increment is the row 'Potential shares exercisable under stock option plans', 124.1 for 2025, in a table headed '(In Millions Except Per Share Amounts)'. The tagged fact is IncrementalCommonSharesAttributableToShareBasedPaymentArrangements, context c-1, 2024-12-30..2025-12-28, displayed 124.1 at scale 6, value 124100000 shares.`, status `SUPPORTED_BY_PACKET`
- Interpretation: The row identification rests on the rendered table (JNJ-B1T-004), which the packet says CONTAINS inline fact JNJ-B1F-009 (displayed 124.1). It does not depend on the label linkbase. The 2025 column corresponds to the fiscal year ended December 28, 2025 (S11), matching the fact's period. JNJ-A-009 and JNJ-B1F-009 are the same tagged fact and are not independent. The standard label in S8, 'Incremental Common Shares Attributable to Dilutive Effect of Share-Based Payment Arrangements', and the terse label in S9 are linked to the concept only by the prefix_LocalName naming convention, which is unverified. They are not needed for this answer. The S8 standard label describes the concept generically, not the filer's line item.
- support `S1` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Potential shares exercisable under stock option plans \| 124.1 \| 77.7 \| 94.1"
- support `S5` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "(In Millions Except Per Share Amounts) \| 2025 \| 2024 \| 2023"
- support `S6` (JNJ-B1F-009; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 124.1"
- support `S7` (JNJ-A-009; D2 ok, D5 MATCH, survives): "FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit shares \| decimals -5 \| value 124100000"
- support `S11` (JNJ-B2-004; D2 ok, D5 NOT_CHECKABLE, survives): "The following is a reconciliation of basic net earnings per share to diluted net earnings per share for the fiscal years ended December 28, 2025, December 29, 2024 and December 31, 2023:"
- counter `S8` (JNJ-CL-001; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Incremental Common Shares Attributable to Dilutive Effect of Share-Based Payment Arrangements"

### JNJ-2

> Does the packet establish that this quantity is the increment included in the diluted weighted average for 2024-12-30..2025-12-28? If NO, state in the interpretation the quantity the packet indicates instead.

**INITIAL_READER** — checked `NO` (SUBSTANTIVE)

- Original answer: `NO`, status `SUPPORTED_BY_PACKET`
- Interpretation: The reconciliation for 2025 presents the following sequence: "Average shares outstanding — basic" 2,407.4; "Potential shares exercisable under stock option plans" 124.1 (the tagged fact); "Less: shares repurchased under treasury stock method" (102.1); "Adjusted average shares outstanding — diluted" 2,429.4. The tagged quantity is therefore the gross number of potential shares exercisable under stock option plans, before the treasury-stock-method deduction. The packet indicates that the amount actually included in the diluted weighted average is this gross figure net of the (102.1) shares repurchased under the treasury stock method. That net amount is not separately tagged in the packet, and I have not computed it. The standard label (S10) speaks of a 'dilutive effect' increment, but it is linked to the concept only by the unverified naming convention. It does not override the filing's own row placement and description.
- support `S2` (JNJ-B1F-009; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 124.1"
- support `S3` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Potential shares exercisable under stock option plans \| 124.1 \| 77.7 \| 94.1"
- support `S4` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Less: shares repurchased under treasury stock method \| (102.1) \| (55.6) \| (67.2)"
- support `S5` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Adjusted average shares outstanding — diluted \| 2,429.4 \| 2,429.4 \| 2,560.4"
- support `S6` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Average shares outstanding — basic \| 2,407.4 \| 2,407.3 \| 2,533.5"
- support `S7` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "(In Millions Except Per Share Amounts) \| 2025 \| 2024 \| 2023"
- counter `S10` (JNJ-CL-001; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Incremental Common Shares Attributable to Dilutive Effect of Share-Based Payment Arrangements"

**BLINDED_VERIFIER** — checked `NO` (SUBSTANTIVE)

- Original answer: `NO`, status `SUPPORTED_BY_PACKET`
- Interpretation: The reconciliation presents basic average shares (2,407.4), then the tagged 124.1 'Potential shares exercisable under stock option plans', then 'Less: shares repurchased under treasury stock method' (102.1), and then the diluted total (2,429.4). The tagged quantity is therefore a gross figure: potential option shares before the treasury-stock-method deduction. It is not the net increment that enters the diluted weighted average. The packet indicates that the amount actually included is the gross potential shares net of the (102.1) repurchased shares. The only contrary hint is the concept's standard label (S8), which mentions 'Dilutive Effect'. That label's link to the concept is unverified, and it is a generic taxonomy label rather than the filer's rendered row. This conclusion does not depend on label or presentation associations.
- support `S1` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Potential shares exercisable under stock option plans \| 124.1 \| 77.7 \| 94.1"
- support `S2` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Less: shares repurchased under treasury stock method \| (102.1) \| (55.6) \| (67.2)"
- support `S3` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Average shares outstanding — basic \| 2,407.4 \| 2,407.3 \| 2,533.5"
- support `S4` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Adjusted average shares outstanding — diluted \| 2,429.4 \| 2,429.4 \| 2,560.4"
- support `S6` (JNJ-B1F-009; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 124.1"
- counter `S8` (JNJ-CL-001; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Incremental Common Shares Attributable to Dilutive Effect of Share-Based Payment Arrangements"

### JNJ-3

> Is the tagged quantity comparable to diluted minus basic for the same period?

**INITIAL_READER** — checked `NOT_COMPARABLE` (SUBSTANTIVE)

- Original answer: `NOT_COMPARABLE`, status `SUPPORTED_BY_PACKET`
- Interpretation: The basic (2,407,400,000) and diluted (2,429,400,000) weighted averages are tagged for the same context c-1 and period, with unit shares and decimals -5. In the filing's reconciliation, the tagged quantity (124.1 million) is followed by a separately presented deduction, "Less: shares repurchased under treasury stock method \| (102.1)", before reaching the diluted average. Diluted minus basic therefore reflects the net effect after that deduction, while the tagged value is the gross potential shares. The two quantities measure different things for the same period. No values were recomputed. The standard label, which describes a dilutive-effect increment, is associated only by the unverified naming convention and is not relied on.
- support `S2` (JNJ-B1F-009; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 124.1"
- support `S3` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Potential shares exercisable under stock option plans \| 124.1 \| 77.7 \| 94.1"
- support `S4` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Less: shares repurchased under treasury stock method \| (102.1) \| (55.6) \| (67.2)"
- support `S5` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Adjusted average shares outstanding — diluted \| 2,429.4 \| 2,429.4 \| 2,560.4"
- support `S6` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Average shares outstanding — basic \| 2,407.4 \| 2,407.3 \| 2,533.5"
- support `S11` (JNJ-A-004; D2 ok, D5 MATCH, survives): "FACT us-gaap:WeightedAverageNumberOfSharesOutstandingBasic \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit shares \| decimals -5 \| value 2407400000"
- support `S12` (JNJ-A-005; D2 ok, D5 MATCH, survives): "FACT us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit shares \| decimals -5 \| value 2429400000"
- counter `S10` (JNJ-CL-001; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Incremental Common Shares Attributable to Dilutive Effect of Share-Based Payment Arrangements"

**BLINDED_VERIFIER** — checked `NOT_COMPARABLE` (SUBSTANTIVE)

- Original answer: `NOT_COMPARABLE`, status `SUPPORTED_BY_PACKET`
- Interpretation: In the filer's reconciliation, the step from basic (2,407.4) to diluted (2,429.4) consists of two presented lines: +124.1 potential shares and less (102.1) treasury-stock-method repurchases. Diluted minus basic therefore corresponds to the combined effect of both lines. The tagged quantity is only the first, gross line, so it is not comparable to diluted minus basic for 2024-12-30..2025-12-28. No reported value has been rescaled or recomputed. The packet contains no separately tagged net-increment fact.
- support `S1` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Potential shares exercisable under stock option plans \| 124.1 \| 77.7 \| 94.1"
- support `S2` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Less: shares repurchased under treasury stock method \| (102.1) \| (55.6) \| (67.2)"
- support `S3` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Average shares outstanding — basic \| 2,407.4 \| 2,407.3 \| 2,533.5"
- support `S4` (JNJ-B1T-004; D2 ok, D5 NOT_CHECKABLE, survives): "Adjusted average shares outstanding — diluted \| 2,429.4 \| 2,429.4 \| 2,560.4"
- support `S6` (JNJ-B1F-009; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2024-12-30..2025-12-28 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 124.1"

### MCD-1

> What presentation unit, if any, does the filing state for the weighted-average share rows in which these facts appear?

**INITIAL_READER** — checked `—` (CHECK_FAILED); reasons: MISSING_ANSWER

**BLINDED_VERIFIER** — checked `Millions of shares. The income statement table that renders both rows has the header "In millions, except per share data". The rows read "Weighted-average shares outstanding–basic \| 713.4" and "Weighted-average shares outstanding–diluted \| 716.4" for 2025, so they are presented in millions of shares. The accompanying EPS disclosure likewise states share figures "(in millions of shares)".` (SUBSTANTIVE)

- Original answer: `Millions of shares. The income statement table that renders both rows has the header "In millions, except per share data". The rows read "Weighted-average shares outstanding–basic \| 713.4" and "Weighted-average shares outstanding–diluted \| 716.4" for 2025, so they are presented in millions of shares. The accompanying EPS disclosure likewise states share figures "(in millions of shares)".`, status `SUPPORTED_BY_PACKET`
- Interpretation: This rests on the rendered table text and the table's own header. It does not rest on the prefix_LocalName label or presentation association. The rows are not per-share data, so the "In millions" header applies to them, giving millions of shares. The inline facts for these rows carry scale none (basic) and scale 0 (diluted), with unit xbrli:shares and displayed values 713.4 and 716.4. Read literally, the tagged values are 713.4 and 716.4 shares, which does not match the stated presentation unit. That mismatch concerns the tagging, not the presentation unit the filing states.
- support `S1` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "In millions, except per share data \| Years ended December 31, 2025 \| 2024 \| 2023"
- support `S2` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "Weighted-average shares outstanding–basic \| 713.4 \| 718.3 \| 727.9"
- support `S3` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "Weighted-average shares outstanding–diluted \| 716.4 \| 721.9 \| 732.3"
- support `S4` (MCD-B4-001; D2 ok, D5 NOT_CHECKABLE, survives): "Diluted weighted-average shares include weighted-average shares outstanding plus the dilutive effect of share-based compensation calculated using the treasury stock method, of (in millions of shares): 2025–3.0; 2024–3.6; 2023–4.4."
- counter `S5` (MCD-B1F-002; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:WeightedAverageNumberOfSharesOutstandingBasic \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals 1 \| scale none \| format none \| sign none \| displayed 713.4"
- counter `S6` (MCD-B1F-003; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals 1 \| scale 0 \| format none \| sign none \| displayed 716.4"
- counter `S8` (MCD-A-002; D2 ok, D5 MATCH, survives): "FACT us-gaap:WeightedAverageNumberOfSharesOutstandingBasic \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit shares \| decimals 1 \| value 713.4"
- counter `S9` (MCD-A-003; D2 ok, D5 MATCH, survives): "FACT us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit shares \| decimals 1 \| value 716.4"

### MCD-2

> Does the packet establish that the two weighted-average facts and the increment fact are expressed in the same unit or in different units?

**INITIAL_READER** — checked `—` (CHECK_FAILED); reasons: MISSING_ANSWER

**BLINDED_VERIFIER** — checked `—` (CHECK_FAILED); reasons: STATEMENT_CITED_BOTH_WAYS

- Original answer: `SAME`, status `SUPPORTED_BY_PACKET`
- Interpretation: The unit is the same at both levels the packet shows. First, the declared XBRL unit is shares for all three facts: xbrli:shares in the inline facts and shares in the extracted instance. Second, the stated presentation unit is millions of shares for both: the income statement says "In millions" and the EPS note says "(in millions of shares)". What differs is the scale attribute, not the unit. The weighted-average facts have scale none or 0, so their tagged values are 713.4 and 716.4. The increment fact has scale 6, so its tagged value is 3000000.0. The tagged magnitudes therefore sit on different bases, but no unit difference is stated. This answer does not depend on the label or presentation linkbase association.
- support `S1` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "In millions, except per share data \| Years ended December 31, 2025 \| 2024 \| 2023"
- support `S4` (MCD-B4-001; D2 ok, D5 NOT_CHECKABLE, survives): "Diluted weighted-average shares include weighted-average shares outstanding plus the dilutive effect of share-based compensation calculated using the treasury stock method, of (in millions of shares): 2025–3.0; 2024–3.6; 2023–4.4."
- support `S5` (MCD-B1F-002; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:WeightedAverageNumberOfSharesOutstandingBasic \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals 1 \| scale none \| format none \| sign none \| displayed 713.4"
- support `S6` (MCD-B1F-003; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals 1 \| scale 0 \| format none \| sign none \| displayed 716.4"
- support `S7` (MCD-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 3.0"
- support `S5` (MCD-B1F-002; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:WeightedAverageNumberOfSharesOutstandingBasic \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals 1 \| scale none \| format none \| sign none \| displayed 713.4"
- support `S6` (MCD-B1F-003; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals 1 \| scale 0 \| format none \| sign none \| displayed 716.4"
- support `S7` (MCD-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 3.0"

### MCD-3

> Read in the units the packet establishes, is the difference between the diluted and basic weighted averages consistent with the tagged increment for the same period?

**INITIAL_READER** — checked `—` (CHECK_FAILED); reasons: MISSING_ANSWER

**BLINDED_VERIFIER** — checked `CONSISTENT` (SUBSTANTIVE)

- Original answer: `CONSISTENT`, status `SUPPORTED_BY_PACKET`
- Interpretation: Read in the presentation unit the packet establishes (millions of shares): diluted 716.4 minus basic 713.4 gives 3.0. The EPS note states the dilutive effect for 2025 as 3.0 (in millions of shares), and the tagged increment is displayed as 3.0 with scale 6. The note also says diluted weighted-average shares equal weighted-average shares outstanding plus this dilutive effect, so the difference matches the increment. If the tagged instance values were instead taken literally (713.4 and 716.4 shares against 3000000.0 shares), they would not reconcile. That gap comes from the scale attributes of the weighted-average tags, not from the stated units, so I treat it as counterevidence. No reported value was rescaled. The basic, diluted and increment facts are not independent of their inline counterparts; they share the same origin. This answer does not depend on the label or presentation linkbase association.
- support `S1` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "In millions, except per share data \| Years ended December 31, 2025 \| 2024 \| 2023"
- support `S2` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "Weighted-average shares outstanding–basic \| 713.4 \| 718.3 \| 727.9"
- support `S3` (MCD-B1T-001; D2 ok, D5 NOT_CHECKABLE, survives): "Weighted-average shares outstanding–diluted \| 716.4 \| 721.9 \| 732.3"
- support `S4` (MCD-B4-001; D2 ok, D5 NOT_CHECKABLE, survives): "Diluted weighted-average shares include weighted-average shares outstanding plus the dilutive effect of share-based compensation calculated using the treasury stock method, of (in millions of shares): 2025–3.0; 2024–3.6; 2023–4.4."
- support `S7` (MCD-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit xbrli:shares \| decimals -5 \| scale 6 \| format none \| sign none \| displayed 3.0"
- counter `S8` (MCD-A-002; D2 ok, D5 MATCH, survives): "FACT us-gaap:WeightedAverageNumberOfSharesOutstandingBasic \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit shares \| decimals 1 \| value 713.4"
- counter `S9` (MCD-A-003; D2 ok, D5 MATCH, survives): "FACT us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit shares \| decimals 1 \| value 716.4"
- counter `S10` (MCD-A-007; D2 ok, D5 MATCH, survives): "FACT us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements \| context c-1 \| 2025-01-01..2025-12-31 \| dimensions none \| unit shares \| decimals -5 \| value 3000000.0"

### WMT-1

> According to the packet's labels, presentation and disclosures, what does the member us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identify for this fact?

**INITIAL_READER** — checked `For this fact, us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identifies the Common Stock component of equity. In the Consolidated Statements of Shareholders' Equity, that is the 'Common Stock' / 'Shares' column, as distinct from the other equity components (Capital in Excess of Par Value, Retained Earnings, Accumulated Other Comprehensive Loss, noncontrolling interest). In the rendered statement, the fact at 2026-01-31 corresponds to the 'Balances as of January 31, 2026' entry of 7,969 in that column.` (SUBSTANTIVE); annotations: QUALIFIED_UNVERIFIED_MAPPING

- Original answer: `For this fact, us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identifies the Common Stock component of equity. In the Consolidated Statements of Shareholders' Equity, that is the 'Common Stock' / 'Shares' column, as distinct from the other equity components (Capital in Excess of Par Value, Retained Earnings, Accumulated Other Comprehensive Loss, noncontrolling interest). In the rendered statement, the fact at 2026-01-31 corresponds to the 'Balances as of January 31, 2026' entry of 7,969 in that column.`, status `SUPPORTED_BY_PACKET`
- Interpretation: The fact (S1, S2) is CommonStockSharesOutstanding at instant 2026-01-31, qualified by StatementEquityComponentsAxis=CommonStockMember. The inline fact (S2) is listed as contained in the rendered shareholders' equity table. Its displayed value 7,969 matches the January 31, 2026 balance in the column headed 'Common Stock' / 'Shares' (S3, S4, S5). Matching the displayed value to that cell is my reading; the packet gives no explicit cell coordinates. On that basis the member marks the equity-statement column (component) in which the share balance is reported. It does not appear to mark one share class or partition among several. The label excerpts ('Common Stock [Member]', 'Common Stock', 'Equity Components [Axis]'; S6, S7, S10) and the presentation arcs placing the member under ParentMember within the axis/domain of the shareholders' equity statement role (S8, S9) are consistent with this. Under the execution notice, however, those label and presentation excerpts are tied to the tagged concepts only by the unverified prefix_LocalName naming convention. The answer therefore rests primarily on the table containment and rendered column header, with the label and presentation evidence as corroboration. The packet shows no other member of this axis carrying a CommonStockSharesOutstanding fact at 2026-01-31.
- support `S1` (WMT-A-007; D2 ok, D5 MATCH, survives): "FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit shares \| decimals -6 \| value 7969000000"
- support `S2` (WMT-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit xbrli:shares \| decimals -6 \| scale 6 \| format ixt:num-dot-decimal \| sign none \| displayed 7,969"
- support `S3` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "(Amounts in millions) \| Common Stock \| Excess of \| Retained \| Comprehensive \| Shareholders' \| Noncontrolling \| Shareholders'"
- support `S4` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Shares \| Amount \| Par Value \| Earnings \| Loss \| Equity \| Interest \| Equity"
- support `S5` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Balances as of January 31, 2026 \| 7,969 \| 797 \| 6,816 \| 104,774 \| (12,770) \| 99,617 \| 6,270 \| 105,887"
- support `S6` (WMT-CL-012; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_CommonStockMember \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Common Stock [Member]"
- support `S7` (WMT-CL-013; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_CommonStockMember \| role http://www.xbrl.org/2003/role/terseLabel \| lang en-US \| Common Stock"
- support `S8` (WMT-CP-006; D2 ok, D5 NOT_CHECKABLE, survives): "PRESENTATION role http://www.walmart.com/role/ConsolidatedStatementsofShareholdersEquity \| us-gaap_ParentMember -> us-gaap_CommonStockMember \| order 1 \| preferredLabel http://www.xbrl.org/2003/role/terseLabel"
- support `S9` (WMT-CP-007; D2 ok, D5 NOT_CHECKABLE, survives): "PRESENTATION role http://www.walmart.com/role/ConsolidatedStatementsofShareholdersEquity \| us-gaap_StatementEquityComponentsAxis -> us-gaap_EquityComponentDomain \| order 1 \| preferredLabel http://www.xbrl.org/2003/role/terseLabel"
- support `S10` (WMT-CL-004; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_StatementEquityComponentsAxis \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Equity Components [Axis]"

**BLINDED_VERIFIER** — checked `Within the packet, us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identifies the 'Common Stock' equity component. The labels read 'Common Stock [Member]' (standard role) and 'Common Stock' (terse role). In the presentation of the ConsolidatedStatementsofShareholdersEquity role, the member sits under us-gaap_ParentMember. The c-56 fact (us-gaap:CommonStockSharesOutstanding, instant 2026-01-31, displayed 7,969) is contained in the rendered Consolidated Statements of Shareholders' Equity. There, the 'Common Stock' column has a 'Shares' sub-column, and the 'Balances as of January 31, 2026' row shows 7,969 in that position. So the member identifies the common-stock-shares column of the equity roll-forward. It does not identify a sub-class or a partial slice of shares.` (SUBSTANTIVE); annotations: QUALIFIED_UNVERIFIED_MAPPING

- Original answer: `Within the packet, us-gaap:CommonStockMember on us-gaap:StatementEquityComponentsAxis identifies the 'Common Stock' equity component. The labels read 'Common Stock [Member]' (standard role) and 'Common Stock' (terse role). In the presentation of the ConsolidatedStatementsofShareholdersEquity role, the member sits under us-gaap_ParentMember. The c-56 fact (us-gaap:CommonStockSharesOutstanding, instant 2026-01-31, displayed 7,969) is contained in the rendered Consolidated Statements of Shareholders' Equity. There, the 'Common Stock' column has a 'Shares' sub-column, and the 'Balances as of January 31, 2026' row shows 7,969 in that position. So the member identifies the common-stock-shares column of the equity roll-forward. It does not identify a sub-class or a partial slice of shares.`, status `SUPPORTED_BY_PACKET`
- Interpretation: The label (S6, S7) and presentation (S8, S9, S10, S11) evidence is linked to the tagged concepts only by the prefix_LocalName naming convention, which has not been verified. The answer does not rest on that link alone. The packet states that table WMT-B1T-002 CONTAINS inline fact WMT-B1F-007. The displayed value 7,969 matches the first numeric cell of the 'Balances as of January 31, 2026' row, which falls under the 'Common Stock' / 'Shares' headings (S3, S4, S5). The period-end label 'Ending balances (in shares)' and the order 15 periodEndLabel arc are consistent with this reading, but they also depend on the unverified association. Matching the fact to a specific column is my reading of the rendered layout; the packet does not state it as a cell-level mapping. The heading text in WMT-B2-002 (S12) places the table as the Consolidated Statements of Shareholders' Equity.
- support `S1` (WMT-A-007; D2 ok, D5 MATCH, survives): "FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit shares \| decimals -6 \| value 7969000000"
- support `S2` (WMT-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit xbrli:shares \| decimals -6 \| scale 6 \| format ixt:num-dot-decimal \| sign none \| displayed 7,969"
- support `S3` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "(Amounts in millions) \| Common Stock \| Excess of \| Retained \| Comprehensive \| Shareholders' \| Noncontrolling \| Shareholders'"
- support `S4` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Balances as of January 31, 2026 \| 7,969 \| 797 \| 6,816 \| 104,774 \| (12,770) \| 99,617 \| 6,270 \| 105,887"
- support `S5` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Shares \| Amount \| Par Value \| Earnings \| Loss \| Equity \| Interest \| Equity"
- support `S6` (WMT-CL-012; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_CommonStockMember \| role http://www.xbrl.org/2003/role/label \| lang en-US \| Common Stock [Member]"
- support `S7` (WMT-CL-013; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_CommonStockMember \| role http://www.xbrl.org/2003/role/terseLabel \| lang en-US \| Common Stock"
- support `S8` (WMT-CP-006; D2 ok, D5 NOT_CHECKABLE, survives): "PRESENTATION role http://www.walmart.com/role/ConsolidatedStatementsofShareholdersEquity \| us-gaap_ParentMember -> us-gaap_CommonStockMember \| order 1 \| preferredLabel http://www.xbrl.org/2003/role/terseLabel"
- support `S9` (WMT-CP-008; D2 ok, D5 NOT_CHECKABLE, survives): "PRESENTATION role http://www.walmart.com/role/ConsolidatedStatementsofShareholdersEquity \| us-gaap_StatementTable -> us-gaap_StatementEquityComponentsAxis \| order 1 \| preferredLabel http://www.xbrl.org/2003/role/terseLabel"
- support `S10` (WMT-CP-005; D2 ok, D5 NOT_CHECKABLE, survives): "PRESENTATION role http://www.walmart.com/role/ConsolidatedStatementsofShareholdersEquity \| us-gaap_IncreaseDecreaseInStockholdersEquityRollForward -> us-gaap_CommonStockSharesOutstanding \| order 15 \| preferredLabel http://www.xbrl.org/2003/role/periodEndLabel"
- support `S11` (WMT-CL-002; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_CommonStockSharesOutstanding \| role http://www.xbrl.org/2003/role/periodEndLabel \| lang en-US \| Ending balances (in shares)"
- support `S12` (WMT-B2-002; D2 ok, D5 NOT_CHECKABLE, survives): "Consolidated Statements of Shareholders' Equity"

### WMT-2

> Does the packet contain a source statement of common shares outstanding at 2026-01-31 that is not expressed through that dimension?

**INITIAL_READER** — checked `AFFIRMATIVE_STATEMENT_FOUND` (SUBSTANTIVE); annotations: SINGLE_SOURCE_SUPPORT

- Original answer: `AFFIRMATIVE_STATEMENT_FOUND`, status `SUPPORTED_BY_PACKET`
- Interpretation: The Shareholders' Equity narrative (S11) states in prose that 8.0 billion shares of $0.10 par value common stock were issued and outstanding as of January 31, 2026 and 2025. The excerpt is a rendered text block with METADATA 'none', so the statement is not expressed through StatementEquityComponentsAxis or CommonStockMember in this packet. It is stated at a coarser precision (one decimal place in billions) than the dimensional fact. S12 states that no preferred stock was issued or outstanding for any period presented. Whether the narrative figure is itself separately tagged is not shown.
- support `S11` (WMT-B3-003; D2 ok, D5 NOT_CHECKABLE, survives): "The total authorized shares of $0.10 par value common stock is 33.0 billion, of which 8.0 billion were issued and outstanding as of January 31, 2026 and 2025."
- support `S12` (WMT-B3-003; D2 ok, D5 NOT_CHECKABLE, survives): "The total authorized shares of $0.10 par value preferred stock is 0.1 billion; none of which were issued or outstanding for any period presented."

**BLINDED_VERIFIER** — checked `AFFIRMATIVE_STATEMENT_FOUND` (SUBSTANTIVE); annotations: SINGLE_SOURCE_SUPPORT

- Original answer: `AFFIRMATIVE_STATEMENT_FOUND`, status `SUPPORTED_BY_PACKET`
- Interpretation: The Shareholders' Equity text in WMT-B3-003 (S13) states in prose that 8.0 billion shares of $0.10 par value common stock 'were issued and outstanding as of January 31, 2026 and 2025.' This narrative statement is not expressed through us-gaap:StatementEquityComponentsAxis. It is stated at one decimal in billions and covers two dates jointly. It is less precise than the dimensional fact, and I do not reconcile the two values. The packet does not show whether or how this sentence is tagged. A presentation arc ClassOfStockDomain -> CommonStockMember in the ShareholdersEquityNarrativeDetails role (S14) suggests a different axis may apply to narrative tags, but no such fact is in the packet. Either way, the statement exists as filing text.
- support `S13` (WMT-B3-003; D2 ok, D5 NOT_CHECKABLE, survives): "The total authorized shares of $0.10 par value common stock is 33.0 billion, of which 8.0 billion were issued and outstanding as of January 31, 2026 and 2025."

### WMT-3

> Can the period-end count of common shares outstanding at 2026-01-31 be read from the packet without summing dimensional facts? A YES must identify the single statement or fact relied on and must not assume that any summation is valid.

**INITIAL_READER** — checked `YES` (SUBSTANTIVE); annotations: QUALIFIED_UNVERIFIED_MAPPING

- Original answer: `YES`, status `SUPPORTED_BY_PACKET`
- Interpretation: The single fact relied on is us-gaap:CommonStockSharesOutstanding, context c-56, instant 2026-01-31, StatementEquityComponentsAxis=CommonStockMember, value 7969000000 shares (S1). WMT-B1F-007 (S2) is the same origin (the inline rendering, displayed 7,969 at scale 6) and is not independent evidence. Reading this one fact involves no summation. The member designates the Common Stock column of the equity statement (see WMT-1), and the fact is reported as that column's ending balance (S5). S11 independently states in prose, at coarser precision, that 8.0 billion common shares were issued and outstanding at January 31, 2026, with only one class described and no preferred shares outstanding (S12). This is consistent with the single dimensional fact being the period-end common share count rather than one part of a total. No value has been summed, rescaled or recomputed. The period-end-label presentation (S13, S14) is corroborative only; it depends on the unverified naming-convention association, and the answer does not depend on it.
- support `S1` (WMT-A-007; D2 ok, D5 MATCH, survives): "FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit shares \| decimals -6 \| value 7969000000"
- support `S2` (WMT-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit xbrli:shares \| decimals -6 \| scale 6 \| format ixt:num-dot-decimal \| sign none \| displayed 7,969"
- support `S5` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Balances as of January 31, 2026 \| 7,969 \| 797 \| 6,816 \| 104,774 \| (12,770) \| 99,617 \| 6,270 \| 105,887"
- support `S11` (WMT-B3-003; D2 ok, D5 NOT_CHECKABLE, survives): "The total authorized shares of $0.10 par value common stock is 33.0 billion, of which 8.0 billion were issued and outstanding as of January 31, 2026 and 2025."
- support `S12` (WMT-B3-003; D2 ok, D5 NOT_CHECKABLE, survives): "The total authorized shares of $0.10 par value preferred stock is 0.1 billion; none of which were issued or outstanding for any period presented."
- support `S13` (WMT-CP-005; D2 ok, D5 NOT_CHECKABLE, survives): "PRESENTATION role http://www.walmart.com/role/ConsolidatedStatementsofShareholdersEquity \| us-gaap_IncreaseDecreaseInStockholdersEquityRollForward -> us-gaap_CommonStockSharesOutstanding \| order 15 \| preferredLabel http://www.xbrl.org/2003/role/periodEndLabel"
- support `S14` (WMT-CL-002; D2 ok, D5 NOT_CHECKABLE, survives): "LABEL us-gaap_CommonStockSharesOutstanding \| role http://www.xbrl.org/2003/role/periodEndLabel \| lang en-US \| Ending balances (in shares)"

**BLINDED_VERIFIER** — checked `YES` (SUBSTANTIVE)

- Original answer: `YES`, status `SUPPORTED_BY_PACKET`
- Interpretation: I rely on the single tagged fact us-gaap:CommonStockSharesOutstanding, context c-56, instant 2026-01-31, StatementEquityComponentsAxis=CommonStockMember, value 7969000000 shares (WMT-A-007). Its inline rendering is WMT-B1F-007, displayed 7,969 at scale 6; the two excerpts are the same origin, not independent. Reading this value requires no summation: it is one fact with one member, rendered as the 'Balances as of January 31, 2026' entry in the Common Stock 'Shares' column of the equity statement. I make no assumption that any dimensional facts sum to a total. The packet does not establish whether a non-dimensional (default) fact for this concept exists. The narrative statement of 8.0 billion issued and outstanding (S13) is consistent at its coarser stated precision; it is not a separate precise count, and I do not reconcile the precisions. Weighted-average share figures (e.g., 7,983) are period averages, not period-end counts, so they are not used. Identifying this member as the full common stock component, rather than a partial slice, rests partly on the rendered table and partly on unverified label/presentation associations (see WMT-1).
- support `S1` (WMT-A-007; D2 ok, D5 MATCH, survives): "FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit shares \| decimals -6 \| value 7969000000"
- support `S2` (WMT-B1F-007; D2 ok, D5 MATCH, survives): "INLINE FACT us-gaap:CommonStockSharesOutstanding \| context c-56 \| instant 2026-01-31 \| dimensions us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember \| unit xbrli:shares \| decimals -6 \| scale 6 \| format ixt:num-dot-decimal \| sign none \| displayed 7,969"
- support `S4` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Balances as of January 31, 2026 \| 7,969 \| 797 \| 6,816 \| 104,774 \| (12,770) \| 99,617 \| 6,270 \| 105,887"
- support `S5` (WMT-B1T-002; D2 ok, D5 NOT_CHECKABLE, survives): "Shares \| Amount \| Par Value \| Earnings \| Loss \| Equity \| Interest \| Equity"
- support `S13` (WMT-B3-003; D2 ok, D5 NOT_CHECKABLE, survives): "The total authorized shares of $0.10 par value common stock is 33.0 billion, of which 8.0 billion were issued and outstanding as of January 31, 2026 and 2025."

## 4. Questions each response left open (verbatim; not assessed)

- **JNJ INITIAL_READER**, JNJ-2: The packet contains no separately tagged net incremental share amount included in the diluted average. The net amount is only implied by the reconciliation rows. *Evidence needed:* A tagged fact or explicit text giving the net incremental shares (potential shares less treasury-stock-method repurchases) for 2024-12-30..2025-12-28.
- **JNJ INITIAL_READER**, JNJ-1: The association of the label excerpts (JNJ-CL-001, JNJ-CL-002) and presentation excerpts with the tagged concept is unverified (naming convention only). The answer instead relies on the rendered table containing the inline fact. *Evidence needed:* Verified label and presentation linkbase locators resolving to the us-gaap concept, plus the taxonomy schema (.xsd) defining the role titles.
- **JNJ BLINDED_VERIFIER**, JNJ-2: Whether the filing tags the net increment, or the (102.1) treasury-stock-method line, under any concept. No such fact appears in the packet, and absence from the packet is not evidence of absence. *Evidence needed:* Any tagged fact in the filing representing the net dilutive increment, or a tagged fact for the treasury-stock-method repurchase line.
- **JNJ BLINDED_VERIFIER**, JNJ-1: The labels in JNJ-CL-001 and JNJ-CL-002 are associated with the concept only by naming convention. The answer relies on the rendered table instead. *Evidence needed:* A verified label-linkbase association (loc href to the concept) for JNJ-CL-001 and JNJ-CL-002.
- **MCD INITIAL_READER**, MCD-2: The packet does not explain why the weighted-average inline facts carry scale none/0 (tagged as 713.4 and 716.4 shares) while being rendered under an 'In millions' header, whereas the increment carries scale 6 (3,000,000 shares). *Evidence needed:* Filer documentation or a corrected or amended filing explaining the scale attributes applied to the weighted-average share facts.
- **MCD BLINDED_VERIFIER**, MCD-2: The packet does not explain why the weighted-average facts carry scale none or 0 while the presentation header states millions and the increment fact carries scale 6. The tagged instance magnitudes (713.4 and 716.4 shares versus 3000000.0 shares) are on different bases. *Evidence needed:* An explicit filer statement or corrected tagging showing the intended scale of the WeightedAverageNumberOfSharesOutstandingBasic and WeightedAverageNumberOfDilutedSharesOutstanding facts.
- **MCD BLINDED_VERIFIER**, MCD-3: The consistency holds when values are read in the stated presentation unit (millions of shares). It does not hold for the literal tagged instance values. *Evidence needed:* The EPS text block or schedule, if tagged elsewhere (packet notes say these are not tagged), or a corrected instance. These would confirm the reconciliation in the instance itself and not only in the rendered presentation.
- **WMT INITIAL_READER**, WMT-1: The label and presentation excerpts are associated with the tagged member and axis only by the naming convention prefix_LocalName. That association is not verified. *Evidence needed:* A verified linkage, such as the taxonomy schema/locator resolution, tying the us-gaap_ local names in the label and presentation linkbases to the tagged concepts.
- **WMT INITIAL_READER**, WMT-2: Whether the narrative '8.0 billion ... issued and outstanding' statement is itself tagged, and if so with what concept and dimensions. *Evidence needed:* The inline XBRL markup surrounding the 8.0 billion narrative figure, or a corresponding fact line.
- **WMT INITIAL_READER**, WMT-3: Whether the full filing contains other CommonStockSharesOutstanding facts at 2026-01-31: under other members of the equity components axis, under the class of stock axis on which CommonStockMember is also presented (WMT-CP-013), or with no dimensions. The packet is a selection, so absence here is not evidence of absence. *Evidence needed:* A complete fact list for CommonStockSharesOutstanding at 2026-01-31, plus the definition and calculation linkbases (not in the packet).
- **WMT BLINDED_VERIFIER**, WMT-1: Whether the label and presentation lines are actually attached to us-gaap:CommonStockMember and us-gaap:CommonStockSharesOutstanding. *Evidence needed:* Verified label and presentation linkbase locators, resolved to the concept QNames, rather than the prefix_LocalName naming-convention association.
- **WMT BLINDED_VERIFIER**, WMT-2: Whether the narrative '8.0 billion ... issued and outstanding' sentence is tagged, and if so on which axis/member (for example a class-of-stock axis). *Evidence needed:* The tagged fact(s), if any, underlying the 8.0 billion narrative sentence, with their context dimensions.
- **WMT BLINDED_VERIFIER**, WMT-3: Whether a non-dimensional (default-context) CommonStockSharesOutstanding fact, or another share-count fact, exists for 2026-01-31 outside the selected excerpts. *Evidence needed:* A full fact list for us-gaap:CommonStockSharesOutstanding at instant 2026-01-31 across all contexts, and any cover-page share-count facts.

## 5. For the owner's review

- Every `SUPPORTED_BY_CHECKS` or `QUALIFIED` reading above is a *proposed* reading. Passing the checks shows faithful, bound quotation and matching literal metadata only, not correctness.
- `QUALIFIED` readings rely on a label or presentation excerpt whose association with the concept is unverified (convention-based).
- `SINGLE_SOURCE_SUPPORT` marks support resting on one evidence family or one tagged fact.
- Reader and verifier share the model and the packet; agreement is not independent evidence.
- All 153 Stage 1 review items remain pending. No reading is adopted.

