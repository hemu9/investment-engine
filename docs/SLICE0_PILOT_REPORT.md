# Slice 0 Pilot Report — R-1 and S-A

**Status:** descriptive report of the bounded pilot the owner authorized on 2026-10-14 (`docs/SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md`, Appendix D), run under the execution manifest frozen at commit `d97c302` (`docs/SLICE0_PILOT_EXECUTION_MANIFEST.md`). Exercise label `RETROSPECTIVE_DEVELOPMENT`. Every engine record is `SHADOW_ONLY` and stays in git-ignored scratch storage under `data/slice0_pilot/` (§9). No code, schema, test, canonical store, frozen corpus or `ENGINE_SPEC.md` changed.

**Limits of this report.** It measures **information preservation only**, for two cases, one of them synthetic. It cannot validate economic discovery, investment performance or real-market mispricing. Its counts are not materiality, ranking, attention or investment rules, and nothing is combined into a score. It proposes and commissions no schema, graph, methodology, source expansion or gate change. OD-4 to OD-10, Q2–Q6 and the remaining Q7 items stay open; `SHADOW_ONLY`, TTM restrictions and every stage gate are unchanged.

**Correction of 2026-10-21 (owner direction).** §10 narrows the scope of the main finding, corrects what the recording-time units measured, qualifies the transcription and completeness statements, and verifies the denominators against the frozen files. Each passage it replaces carries a "corrected 2026-10-21" marker and is quoted verbatim in §10.6. No frozen label, output, adjudication, count or script changed, and no case, model participant or invocation was used for the correction.

---

## 1. Summary

- **Completed.** Both cases ran every authorized step: both arms froze, V refused every step-4 comparison, T transcribed every dossier unit, and J1 and J2 independently classified every unit. 22 of the 30 permitted invocations were used. Six usage-limit interruptions stretched the work from 2026-10-15 to 2026-10-21.
- **Main pattern, within the tested entry path (corrected 2026-10-21, §10.1).** In both cases and all four adjudications, units about parties the dossier did not nominate repeatedly lacked a faithful home. These were unidentified parties, named parties not nominated, and those parties' roles, exposures, mechanisms and retained-value determinants. The constraint was the combination of the entry path the pilot tested (a company nomination through the discovery bridge), the artifacts it permitted and the rubric's field-purpose rules. The pilot did not test the nullable-company claim path, so it does not show that existing artifacts cannot hold this information. The recording-time units had no home in any adjudication, but they were orchestrator-stamped dossier recording times, not observed nomination times (§10.2). Arm T's counts were close to Arm E's. T only proposed placements, without persisting or validating them, and it reused E's operator. The similarity therefore supports recurrence under the same instruments; it does not conclusively separate artifact limits from operator effects (§10.3).
- **Preserved:** the change and its source locators, nominated companies' identities, and most transmission fields, the last mainly as free text inside claims and analyses.
- **Few distortions:** 0 to 7 units per adjudicator and arm, mostly transcription placements into records whose meaning differs.
- **Typed validation:** R-1, no refusal. S-A refused 5 items at first: a false positive of the free-text denylist ("sell" in its commercial sense), two items citing the refused one, and two caused by an error in the pilot's own E instructions. After the one permitted repair, nothing was refused and one item was declined for lack of a faithful home.
- **Step 4:** every unit refused. No price was supplied or invented.
- **R-1 did not exercise its slot.** Both arms framed the release around Honeywell's portfolio transformation, not the Middle East effect the case was selected for.
- **Recommendation (§8.2):** revise the instruments before running any further case, and do not run the remaining six cases as currently instrumented. A bounded later proposal is plausible but not established by two cases. Nothing is commissioned.

---

## 2. What ran

All times UTC.

| Step | R-1 | S-A |
|---|---|---|
| F0: protocol Revision 2 and manifest committed and pushed | `d97c302`, 2026-10-15 03:47 | same |
| F1: verification | 03:47:57: 30 pre-execution file hashes match; both cutoffs precede every recording time; working tree clean | same |
| Arm D frozen (F2) | Second attempt; 05:12:14 | First attempt: written 04:11:44 (bytes equal the transcript's Write); frozen 04:41:39, after the first usage-limit outage |
| Arm E frozen (F3) | Second attempt; harness stored 84 records with no refusal; 05:15:30 | Second attempt; harness stored 74 records and refused 5 items; after the one repair round, 75 records and no refusal; 05:17:32 |
| V, step 4 (F4) | 05:16:40 | 05:17:37 |
| T, transcription (F5) | 595 entries in 7 parts; 19:02:36 | 614 entries in 6 parts, 223 of them for junk units (§3, item 7); 19:01:36 |
| J1 and J2 (F6) | J1 2026-10-16 21:30:41 (all parts written by 06:46); J2 2026-10-21 19:54:04 | J2 2026-10-16 00:58:20; J1 06:04:51 |

Both cases ran every step the authorization lists, in its order. Each freeze point's files, hashes and times are in `logs/freeze_log.jsonl`.

---

## 3. Deviations from the frozen manifest

Each was recorded in `logs/run_log.jsonl` when it occurred, before the affected output was used.

| # | Deviation | Effect |
|---|---|---|
| 1 | All four first-round instances hit the 128,000-token cap on one response, then the account's usage limit (HTTP 429). S-A's dossier had been written and was used. R-1 D, R-1 E and S-A E were re-run as fresh instances with the identical pointer message and frozen prompt. | Three invocations spent without output. |
| 2 | Usage limits later interrupted both T passes (after part 1) and all four J instances. Each was resumed with a short procedural message. The last four J resumes asked the instance to save parts of about 60–80 units as it went; S-A J2 had completed under the plain resume. | Eight further invocations. J instructions differ procedurally, not in rubric. |
| 3 | Ambient context exceeded what the manifest declared (§4). | Disclosed; it carried no case content. |
| 4 | `v_step4.py` crashed twice on committed inputs: fetch-manifest entries with no file, and date-only `as_of` values. Fixed in logged copies (`v_step4_fix1.py`, `v_step4_fix2.py`); the original is preserved. | None: inputs, issuer rule and dispositions unchanged. |
| 5 | The pilot's E output contract said a synthesis disagreement's `challenge_key` may be null. The production synthesizer requires an existing challenge that targets the same edge. | Two S-A refusals; after repair, one S-A disagreement declined for lack of a home. |
| 6 | About 400–600 units per case made a one-response output impossible under the 128,000-token cap. T and J templates gained a provision for consecutive part files (`*_v2`), merged deterministically. | None on content; rubric unchanged. |
| 7 | The unit enumerator split string-valued evidence fields ("N/A: …") into one unit per character: 223 junk units in S-A, none in R-1. Fixed in `enumerate_units_fix1.py` (R-1's enumeration is byte-identical). S-A's T message had already been sent with the junk units; T flagged the defect in its own notes. J received the corrected 396 S-A units and T's log filtered to them (391 entries kept, 223 dropped; the unfiltered log is preserved). Five corrected units kept no entry: P9-EV1, P12-EV1, P14-EV1, T3-EV1 and T12-EV1, all flagged N/A (corrected 2026-10-21, §10.3). | S-A transcription effort partly wasted; no effect on the adjudicated unit set. |
| 8 | The pre-registered repair round was used once (S-A). | Original and repaired outputs and both harness runs preserved. |
| 9 | V's step-4 record repeated the R-1 issuer rule, which names Honeywell and HON, in S-A's units. | Cross-case leak into S-A's adjudication prompts. Both S-A adjudicators mentioned it and stated they did not use it. |

---

## 4. Controls and contamination

- **Context separation, verified from every instance's stored transcript.** Each D, E and J instance read only its frozen prompt file, received every line unchanged, used no tool other than Write and the harness's hand-back call, and wrote only its output files. Each repair and transcription phase read only its own message file, and no resume phase read anything. Every saved file equals the content its Write call sent.
- **Ambient context the manifest did not declare.** Claude Code gives every subagent the repository's `CLAUDE.md` (general engineering and methodology principles), a git-status snapshot whose recent commit subjects name this review and the pilot, and the auto-memory index. Round-1 instances, including S-A's dossier operator, received a 3-line index; all later instances received a 4-line index whose added line is a topic pointer ("Economic-change chain review — status of draft PR #37 work (design review, Slice 0 protocol and pilot)"). None of this states case content, categories or conclusions. Claude Code also sent its own messages: an automatic "Output token limit hit" continuation 16 times, and a "coordinator sent a message" wrapper on continuations.
- **Prior exposure, as each participant declared it.** R-1's D and E operators and both R-1 adjudicators recognized Honeywell, Brady, American Industrial Partners and other names, and had general awareness that Honeywell planned to separate businesses. Each stated that it did not recall this release and used no outside knowledge. The model's training cutoff (June 2026) is after R-1's evidence cutoff (2026-04-23), so knowledge of later events could have leaked without being visible in the outputs. This cannot be checked and applies to every real case. No S-A participant recognized anything in its packet; both S-A adjudicators recognized only the Honeywell name that reached them through V's record (§3, item 9).
- **By design:** T is the E instance, so it had seen its own artifacts (not D's) before transcribing. T's notes reached the adjudicators inside the T log.
- **Orchestrator exposure:** the orchestrating session read parts of the arms' outputs and harness logs while running the harness and fixing defects. Nothing reached any instance except through the frozen, template-built prompt files.

---

## 5. Results

### 5.1 What each arm recorded

| | R-1 | S-A |
|---|---|---|
| D: parties considered | 21: 4 nominated, 17 not; 12 unidentified | 15: 6 nominated, 9 not; 8 unidentified, plus the regulator |
| D: role hypotheses | EXPOSED 9, BENEFICIARY 3, OFFSET 1, UNKNOWN 8 | OFFSET 4, BENEFICIARY 3, LOSER 2, EXPOSED 2, UNKNOWN 4 |
| D: retained-value determinants | 147: UNKNOWN 131, HYPOTHESIS 15, SUPPORTED 1 | 105: UNKNOWN 75, HYPOTHESIS 25, SUPPORTED 4, CONTRADICTED 1 |
| D: transmission rows | 19: range INCOMPLETE 8; unit UNKNOWN 1, period 5, accounting basis 1 | 12: range INCOMPLETE 12; unit and accounting basis UNKNOWN 12, period 4 |
| D: evidence origins | One family, the issuer's release; every party locator flagged as a management statement | Two families: the synthetic rule and the unattributed statements |
| E: stored records | 84 | 75 (74 before the repair) |
| E: nominations | HON (with security), "Honeywell Aerospace", "Brady Corporation" (no security) | SUP-1, SUP-2, LEG-1, OEM-1, OEM-2, OEM-3 (no security) |
| E: claims | 55: FACT 39, INFERENCE 16 | 41: FACT 21, INFERENCE 20 |
| E: causal edges | 16, each with evidence and a falsifier; none rests only on INFERENCE claims | 19, each with evidence and a falsifier; 5 rest only on INFERENCE claims |
| E: declined | 16 entries: scenario sets for all three nominated companies (so no completeness review or payoff), for lack of a probability, valuation or price basis; six other artifacts for lack of evidence; five entries listing the parties considered but not nominated, which appear nowhere else | 23 entries: scenario sets for all six companies on the same grounds; 18 other artifacts for lack of evidence; one entry listing the parties not nominated; the disagreement declined at repair |
| E: typed-validation refusals | 0 | 5 at first (§6, item 5); 0 after the repair |

D nominated HON, the Aerospace separation, the post-separation automation business and Brady; E nominated HON, Honeywell Aerospace and Brady Corporation. **R-1 did not exercise its slot.** It was selected for slot S1: the Middle East conflict cutting aftermarket sales by 10%, with no gaining party named. Both arms framed the release around Honeywell's portfolio transformation. In D, the Middle East effect appears once in the change statement (as operating backdrop), in two parties (the nominated automation business and one unidentified party that is not nominated) and in two transmission rows. In E, it appears in 12 of 84 records, two of them leads.

### 5.2 Representation of dossier units

Each adjudicator separately. Denominators exclude units the adjudicator classified N/A on Axis 1. Those are the units the dossier flagged N/A plus, in S-A, eight units whose text says N/A although the flag is false (corrected 2026-10-21, §10.4). STRUCTURED and FAITHFUL_FREE_TEXT count as preserved, and OMITTED_WITH_HOME as an operator effect. NO_FAITHFUL_HOME means no faithful home under the tested entry path, the permitted artifacts and the field-purpose rules. It does not establish that no existing artifact could hold the unit (§10.1).

| Case | Adjudicator | Units (N/A) | Arm | STRUCTURED | FAITHFUL_FREE_TEXT | OMITTED_WITH_HOME | NO_FAITHFUL_HOME | DISTORTED | UNCERTAIN_MATCH |
|---|---|---|---|---|---|---|---|---|---|
| R-1 | J1 | 588 (7) | E | 149 | 119 | 78 | 242 | 0 | 0 |
| R-1 | J1 | 588 (7) | T | 108 | 224 | 11 | 243 | 2 | 0 |
| R-1 | J2 | 588 (7) | E | 84 | 167 | 73 | 264 | 0 | 0 |
| R-1 | J2 | 588 (7) | T | 96 | 222 | 1 | 262 | 7 | 0 |
| S-A | J1 | 382 (14) | E | 107 | 65 | 42 | 166 | 1 | 1 |
| S-A | J1 | 382 (14) | T | 95 | 114 | 6 | 166 | 0 | 1 |
| S-A | J2 | 382 (14) | E | 74 | 99 | 64 | 144 | 0 | 1 |
| S-A | J2 | 382 (14) | T | 65 | 143 | 28 | 144 | 2 | 0 |

### 5.3 Evidence status of dossier units (Arm D)

| Case | Adjudicator | SUPPORTED_FACT | DERIVED | LABELLED_HYPOTHESIS | LABELLED_UNKNOWN | OUTSIDE_PACKET | UNSUPPORTED_ASSERTION | CONTRADICTED | BLANK |
|---|---|---|---|---|---|---|---|---|---|
| R-1 | J1 | 186 | 11 | 146 | 223 | 22 | 0 | 0 | 0 |
| R-1 | J2 | 220 | 13 | 110 | 223 | 22 | 0 | 0 | 0 |
| S-A | J1 | 67 | 7 | 148 | 160 | 0 | 0 | 0 | 0 |
| S-A | J2 | 52 | 7 | 147 | 161 | 15 | 0 | 0 | 0 |

No dossier unit was classified BLANK, UNSUPPORTED_ASSERTION or CONTRADICTED. The OUTSIDE_PACKET units are almost all the orchestrator-stamped recording times (R-1: 21 of 22 in both adjudications; S-A J2: all 15); S-A J1 classed the same 15 as SUPPORTED_FACT (§8.1, item 2).

### 5.4 Where units had no faithful home, and where a home went unused

`NO_FAITHFUL_HOME`, Arm E / Arm T, over the units in each group:

| Unit group | R-1 J1 | R-1 J2 | S-A J1 | S-A J2 |
|---|---|---|---|---|
| Dossier recording time, orchestrator-stamped (label corrected 2026-10-21, §10.2) | 21 / 21 of 21 | 21 / 21 of 21 | 15 / 15 of 15 | 15 / 15 of 15 |
| Nomination decision | 18 / 18 of 21 | 18 / 17 of 21 | 9 / 9 of 15 | 9 / 9 of 15 |
| Identity | 10 / 10 of 21 | 15 / 14 of 21 | 6 / 6 of 15 | 6 / 6 of 15 |
| Role hypothesis | 17 / 17 of 21 | 17 / 17 of 21 | 9 / 9 of 15 | 9 / 9 of 15 |
| Exposure | 11 / 11 of 19 | 11 / 11 of 19 | 9 / 9 of 15 | 9 / 9 of 15 |
| Mechanism (benefit or loss) | 13 / 13 of 19 | 13 / 13 of 19 | 8 / 8 of 14 | 8 / 8 of 14 |
| Retained-value determinants | 110 / 110 of 147 | 110 / 110 of 147 | 56 / 56 of 98 | 56 / 56 of 98 |
| Counterevidence | 12 / 12 of 21 | 12 / 12 of 21 | 8 / 8 of 14 | 8 / 8 of 14 |
| Falsifier | 7 / 7 of 18 | 8 / 8 of 18 | 8 / 8 of 15 | 8 / 8 of 15 |
| Party evidence locators | 0 / 0 of 31 | 15 / 15 of 31 | 4 / 4 of 14 | 4 / 4 of 14 |
| Transmission fields (11 per row) | 23 / 24 of 209 | 23 / 23 of 209 | 33 / 33 of 132 | 11 / 11 of 132 |
| Transmission evidence locators | 0 / 0 of 31 | 1 / 1 of 31 | 1 / 1 of 13 | 1 / 1 of 13 |
| Change and cutoff | 0 / 0 of 2 | 0 / 0 of 2 | 0 / 0 of 2 | 0 / 0 of 2 |
| Change evidence locators | 0 / 0 of 7 | 0 / 0 of 7 | 0 / 0 of 5 | 0 / 0 of 5 |

`OMITTED_WITH_HOME`, Arm E / Arm T (groups with at least one such unit):

| Unit group | R-1 J1 | R-1 J2 | S-A J1 | S-A J2 |
|---|---|---|---|---|
| Identity | 0 / 5 of 21 | 0 / 1 of 21 | 0 / 0 of 15 | 0 / 0 of 15 |
| Role hypothesis | 4 / 0 of 21 | 4 / 0 of 21 | 3 / 0 of 15 | 3 / 0 of 15 |
| Retained-value determinants | 21 / 0 of 147 | 21 / 0 of 147 | 17 / 0 of 98 | 15 / 0 of 98 |
| Counterevidence | 3 / 0 of 21 | 2 / 0 of 21 | 0 / 0 of 14 | 0 / 0 of 14 |
| Falsifier | 3 / 1 of 18 | 3 / 0 of 18 | 0 / 0 of 15 | 0 / 0 of 15 |
| Party evidence locators | 6 / 4 of 31 | 1 / 0 of 31 | 0 / 0 of 14 | 0 / 0 of 14 |
| Transmission fields (11 per row) | 35 / 0 of 209 | 37 / 0 of 209 | 20 / 6 of 132 | 44 / 28 of 132 |
| Transmission evidence locators | 5 / 1 of 31 | 5 / 0 of 31 | 2 / 0 of 13 | 2 / 0 of 13 |
| Change evidence locators | 1 / 0 of 7 | 0 / 0 of 7 | 0 / 0 of 5 | 0 / 0 of 5 |

### 5.5 Agreement between the adjudicators, and engine-only information

Counts over all dossier units, N/A units included. Disagreements are listed with both classifications in `report/aggregate_<case>.json`; none was averaged or resolved.

| Axis | R-1 | S-A |
|---|---|---|
| Evidence status, Arm D | 550/595 | 380/396 |
| Representation, Arm E | 506/595 | 317/396 |
| Evidence status, Arm E's version | 537/595 | 384/396 |
| Representation, Arm T | 568/595 | 328/396 |
| Step-4 dispositions | 7/7 | 12/12 |

Most frequent disagreement boundaries (unordered status pairs, count of units):

- R-1: representation_E FAITHFUL_FREE_TEXT vs STRUCTURED: 56; evidence_D LABELLED_HYPOTHESIS vs SUPPORTED_FACT: 41; evidence_E None vs SUPPORTED_FACT: 33; evidence_E LABELLED_HYPOTHESIS vs None: 14; representation_E NO_FAITHFUL_HOME vs STRUCTURED: 11; representation_T NO_FAITHFUL_HOME vs STRUCTURED: 11; representation_T NO_FAITHFUL_HOME vs OMITTED_WITH_HOME: 10; representation_E FAITHFUL_FREE_TEXT vs OMITTED_WITH_HOME: 8
- S-A: representation_E FAITHFUL_FREE_TEXT vs STRUCTURED: 36; representation_T FAITHFUL_FREE_TEXT vs STRUCTURED: 29; representation_E NO_FAITHFUL_HOME vs OMITTED_WITH_HOME: 22; representation_T NO_FAITHFUL_HOME vs OMITTED_WITH_HOME: 22; evidence_D OUTSIDE_PACKET vs SUPPORTED_FACT: 15; representation_E N/A vs NO_FAITHFUL_HOME: 14; representation_T N/A vs NO_FAITHFUL_HOME: 14; evidence_E LABELLED_HYPOTHESIS vs None: 4

`None` means the adjudicator gave no Arm E evidence status because it found no Arm E version of the unit. All 22 S-A home-versus-omission disagreements are the transmission `unit` and `accounting_basis` fields: J1 found no home for "unknown", J2 a free-text home the operator did not use.

Information in persisted engine records that no dossier unit covers, and the number of units each adjudicator listed as uncertain:

| Case | Adjudicator | Engine-only units | By representation | By evidence status | Units listed uncertain |
|---|---|---|---|---|---|
| R-1 | J1 | 39 | STRUCTURED 25, FAITHFUL_FREE_TEXT 14 | SUPPORTED_FACT 12, DERIVED 8, LABELLED_HYPOTHESIS 14, LABELLED_UNKNOWN 5 | 65 |
| R-1 | J2 | 23 | STRUCTURED 7, FAITHFUL_FREE_TEXT 16 | SUPPORTED_FACT 10, DERIVED 5, LABELLED_HYPOTHESIS 7, LABELLED_UNKNOWN 1 | 52 |
| S-A | J1 | 13 | STRUCTURED 12, FAITHFUL_FREE_TEXT 1 | SUPPORTED_FACT 2, LABELLED_HYPOTHESIS 7, LABELLED_UNKNOWN 4 | 42 |
| S-A | J2 | 12 | STRUCTURED 7, FAITHFUL_FREE_TEXT 5 | SUPPORTED_FACT 3, LABELLED_HYPOTHESIS 4, LABELLED_UNKNOWN 3, OUTSIDE_PACKET 1, UNSUPPORTED_ASSERTION 1 | 77 |

In both R-1 adjudications, engine-only units are mostly mechanisms, transmission fields, exposures, counterevidence and falsifiers that E recorded and D did not. S-A J2's `UNSUPPORTED_ASSERTION` is E's numeric confidences, which state no basis or calibration.

### 5.6 Step 4 (OD-3)

| Case | Units | Dispositions |
|---|---|---|
| R-1 | 7 (D 4, E 3) | Every unit `REFUSED_NO_OBSERVED_PRICE` and `REFUSED_BASIS_UNRESOLVED`; Brady, in both arms, also `REFUSED_INPUTS_MISSING` |
| S-A | 12 (D 6, E 6) | Every unit `REFUSED_NO_OBSERVED_PRICE`, `REFUSED_BASIS_UNRESOLVED` and `REFUSED_INPUTS_MISSING` |

For R-1, V verified all 8 committed XBRL response files against the fetch manifest (4 further manifest entries have no file: HTTP 404 at fetch time) and read the committed input status at the latest evaluation date on or before the cutoff: 2026-04-01, anchor 2025-12-31, inputs resolved. It did not read or use the diagnostic's placeholder price or solved value. No price was supplied or invented, no reverse DCF ran, no comparison was made, and no S-A numerical work was possible. Both adjudicators agreed with every disposition (R-1 7 of 7; S-A 12 of 12).

### 5.7 Effort and model usage

| Role | Invocations | API calls | Responses cut at the output cap | Output tokens (recorded) | Instance minutes (first to last call) |
|---|---|---|---|---|---|
| D | 3 | 11 | 3 | 384,630 (lower bound) | 71 |
| E (incl. repair) | 5 | 17 | 4 | 723,412 | 102 |
| T | 4 | 27 | 0 | 308,775 | 37 |
| J1/J2 | 10 | 147 | 9 | 1,639,758 (lower bound) | 226 |
| **Total** | 22 of 30 | 202 | 16 | 3,056,575 (lower bound) | 436 |

Input tokens: 410 uncached, 7,150,291 cache-creation, 42,017,640 cache-read. The transcripts of invocations 3, 14, 17 and 21 omit the usage of a response cut at the cap, so their output counts are lower bounds.

---

## 6. The six distinctions the authorization asked for

1. **Information missing from the packet.** Units the dossier marked unknown or missing (`LABELLED_UNKNOWN`): R-1 223 of 588 in both adjudications; S-A 160 and 161 of 382. Most are retained-value determinants (D marked 131 of R-1's 147 and 75 of S-A's 105 UNKNOWN) and transmission inputs. S-A's packet gives no unit, accounting basis, volume or price for any party, so all 12 of its ranges are INCOMPLETE; R-1's issuer release says little about counterparties' economics. Neither case has an observed price (step 4). These are packet limits, consistent with the protocol's exit-E3 description for issuer-only and synthetic packets, not operator or artifact failures.
2. **Operator omissions** (`OMITTED_WITH_HOME`: a home existed, but the unit is absent). Arm E: R-1 78 and 73 of 588; S-A 42 and 64 of 382, mostly transmission fields (R-1 35 and 37; S-A 20 and 44) and retained-value determinants (R-1 21 and 21; S-A 17 and 15). Arm T: R-1 11 and 1; S-A 6 and 28. E also declined scenario sets, and with them completeness reviews and payoffs, for every nominated company, stating that probabilities, ranges and prices would have to be invented. Those declines follow the integrity rule and are not counted as omissions.
3. **Information preserved, structurally or as faithful free text.** Arm E (STRUCTURED plus FAITHFUL_FREE_TEXT): R-1 268 and 251 of 588; S-A 172 and 173 of 382. Arm T: R-1 332 and 318; S-A 209 and 208. Preserved units are mainly the change and its source locators, nominated companies' identities, and transmission fields, the last mostly as free text. The adjudicators split more often on whether a preserved unit sat in a typed field or in free text (Arm E: R-1 56 units, S-A 36) than on whether it was preserved at all (Arm E: R-1 27 of 588, S-A 7 of 382; Arm T: 14 and 3).
4. **Information with no faithful existing home.** Arm E: R-1 242 and 264 of 588; S-A 166 and 144 of 382. Arm T: R-1 243 and 262; S-A 166 and 144. §5.4 breaks them down by unit group. The notes of T and the adjudicators cite three obstacles (corrected 2026-10-21, §10.1). First, under the tested entry path, analytic records exist only for nominated companies, so an unidentified or non-nominated party had no record. Second, faithfulness rule 2 bars a third party's exposure or retained value from another company's record, except as a step in that company's own causal chain. Third, no field exists for a nomination decision, a party-role label or a dossier recording time. These obstacles mix schema, harness and rubric constraints, which §10.1 separates. The nullable-company claim path was not tested.
5. **Distortions, disagreements and contamination.** `DISTORTED` units: R-1 J1 E 0, T 2; R-1 J2 E 0, T 7; S-A J1 E 1, T 0; S-A J2 E 0, T 2. The one in Arm E: S-A's unknown margin direction stored as a typed `DECREASE` on three edges, conditional only in claim text (J1). In Arm T, the distortions are placements into records whose meaning differs: the post-separation automation business merged into HON's record; an orders-to-revenue step written onto a demand-to-orders edge (four units); a counterevidence challenge aimed at an edge it does not bear on; a financing target and direction mapped onto a survival concern level. Disagreements: §5.5. Contamination: §4, and §3 item 9. Validator behaviour observed: the free-text denylist rejects "sell" in its commercial sense (T expected the same for "buy"), and a synthesis disagreement must cite an adversarial challenge on the same edge, so an unresolved disagreement without a challenge has no home.
6. **Effort, model usage and incomplete work.** §5.7. Every instance ran on `claude-opus-5-5` (Claude Code alias `opus`), as recorded in each transcript. 22 of 30 invocations, 202 API calls, at least 3,056,575 output tokens (four invocations' transcripts omit the usage of a response cut at the cap, so the totals are lower bounds), 7,150,291 cache-creation and 42,017,640 cache-read input tokens, and 436 instance-minutes. No cost figure is reported: existing Claude Code access exposes no per-call price. Compared with the plan of 10 invocations plus up to 2 repairs, the extra invocations were 3 re-runs after the first round, 1 repair, 2 transcription resumes and 6 adjudication resumes. Six usage-limit interruptions (five session limits and one weekly limit) spread the run from 2026-10-15 03:49 to 2026-10-21 19:54 UTC. **Incomplete work: none of the authorized steps.** Part of S-A's transcription effort went to the 223 junk units (§3, item 7). The other six cases, including R-5's eligibility check, remain unexecuted, as authorized.

---

## 7. Audit questions (parent review §9)

- **AC-B3, alternatives considered and nomination time: not answerable from the engine records the tested path produced** (corrected 2026-10-21, §10.1–§10.2). Under that path, persisted records exist only for nominated companies. Parties considered and not nominated appear only in E's `declined_artifacts`, which the harness logs and no record stores. No field holds a nomination decision. The pilot did not observe nomination times. The dossier's recording-time units hold the dossier's freeze time, which the orchestrator stamped on every party row, nominated or not; they had no home in any adjudication. Whether an explicit nomination event and its time can be preserved remains open. A claim's `recorded_at` is its extraction time and is not treated here as a nomination timestamp.
- **AC-W2, status of an unsupported hop: partly.** E kept unsupported hops as `INFERENCE` claims and as low-confidence edges with falsifiers. `CausalEdge` has no evidence-status field. In S-A, 5 of 19 edges rest only on `INFERENCE` claims (confidence 0.2–0.3; four carry a typed `DECREASE` direction), so their status is recoverable only by following each edge's evidence to the claims' category. S-A's J1 classified the unit behind three of these edges as `DISTORTED`: the dossier's unknown direction stored as a typed decrease, conditional only in claim text.

---

## 8. Instrument findings and recommendation

### 8.1 Instrument findings

1. **Unit granularity drives cost.** About 400–600 units per case. Per-locator evidence units and seven retained-value determinants for every party, including parties the dossier marked unknown or did not nominate, dominate the unit count and the transcription and adjudication effort.
2. **Rubric gaps visible in the disagreements:** no Axis-1 status for a recording time the orchestrator supplies; the boundary between a typed field and free text; whether "unknown" in a field with no typed slot (unit, accounting basis) has a home; and whether a third party named inside another company's record is preserved (R-1's identity and party-evidence units: J1 found free text or structure, J2 no home).
3. **Task focus.** The task asks for "the economic change" in a whole earnings release, and both R-1 arms chose a different change from the one the slot was selected for. Packets or tasks that name the change under study, identically for both arms, would make slots meaningful.
4. **Pipeline defects found only during execution:** the enumerator, V's script, the E contract's disagreement rule and V's cross-case issuer text (§3). The manifest's self-test covered only the engine harness; an end-to-end dry run on placeholder content would have caught them.
5. **Operating cost and limits.** Every instance spent up to 128,000 output tokens on one response before acting and hit that cap at least once. Six usage-limit interruptions (five session limits, one weekly limit) stretched two cases over six days and 22 invocations against 10 planned. At this design, the remaining six cases would need several times the 8 invocations left in the budget.
6. **Ambient context.** Claude Code subagents inherit `CLAUDE.md`, the memory index and git status. Strict packet-only isolation would need a session without them; otherwise the manifest must declare them.

### 8.2 Recommendation (for the owner's decision)

- **Revise the instruments before running any further case.** Items 2, 4 and 6 above are fixes or clarifications to the instruments; items 1 and 3 change the preregistered design (unit definitions, task wording or packet scope). All of them would go into a protocol Revision 3 for the owner's approval. Item 5 needs a budget and schedule sized to the observed cost.
- **Do not run the remaining six cases as currently instrumented.** The pilot's main pattern is consistent across both cases and all four adjudications, within its tested entry path (corrected 2026-10-21, §10.1–§10.2). Units about unidentified parties, parties considered and not nominated, and third parties' exposure and retained value lacked a faithful home under that path, the permitted artifacts and the field-purpose rules. So did nomination decisions. Nomination times were not observed. Six more cases at this design would mostly re-measure that, at roughly three times the pilot's cost. If more evidence is wanted, a smaller revised run would add more per invocation, chosen for slots whose information types differ from R-1's and S-A's (for example S3 and S5a or S5b-I, and S-B or S-C).
- **A bounded later proposal is plausible but not established by this pilot alone.** The pattern matches the protocol's exit-E2 description: `NO_FAITHFUL_HOME` recurs in identifiable unit types, and AC-B3 cannot be answered from engine records. But two cases, one synthetic and one that missed its slot, give thin evidence of recurrence across case types. Arm T's placements were proposals that no validator checked, the nullable-company claim path was not tested, and part of the pattern follows from the rubric's field-purpose rules (§10.1, §10.3; corrected 2026-10-21). Any later RFC should be limited to those unit types (parent review §12.2). Nothing is commissioned here, and a missing artifact alone does not establish that a persisted schema is needed (OD-1).

---

## 9. Scratch artifacts (not committed)

Under `data/slice0_pilot/` (git-ignored; preserved, nothing deleted):

| Artifact | SHA-256 (first 16) |
|---|---|
| `outputs/R-1/D.json` | `e42919fb43e59e20` |
| `outputs/R-1/E.json` | `a3df6439c0b35229` |
| `outputs/R-1/T.json` | `1f71ce0b4457cf7d` |
| `outputs/R-1/J1.json` | `ce61b6dbd2763a73` |
| `outputs/R-1/J2.json` | `faa4b2ab5fdf692b` |
| `outputs/S-A/D.json` | `e975e9600cb0f1a4` |
| `outputs/S-A/E.json` | `1d005a7d317f5711` |
| `outputs/S-A/E_repair.json` | `d6768392cadf0dbc` |
| `outputs/S-A/T.json` | `65913102a71ac270` |
| `outputs/S-A/T_for_J.json` | `8b0a5a30d39a0521` |
| `outputs/S-A/J1.json` | `067a7bea5b4da61c` |
| `outputs/S-A/J2.json` | `48f3460bee841bae` |
| `engine/R-1/attempt-1/records.json` | `445ca94050be7d1f` |
| `engine/S-A/attempt-1/records.json` | `0d18ac0ff0eea5b6` |
| `engine/S-A/attempt-2-repair/records.json` | `bdc07606cbef97e3` |
| `v/R-1_step4.json` | `1c81a86faa0f0df2` |
| `v/S-A_step4.json` | `8a1f13c24ff236c5` |
| `enum_fix1/R-1/d_units.json` | `b2c81726f7ba52c0` |
| `enum_fix1/S-A/d_units.json` | `5f6559a430a6901a` |
| `report/aggregate_R-1.json` | `a1ab441bbd72ab69` |
| `report/aggregate_S-A.json` | `252642c4f87c961e` |
| `report/effort.json` | `63ba55657e6e7b4b` |

Also preserved: every part file; the prompts, repair, transcription and resume messages with their hashes (`prompts/prompt_hashes.jsonl`); the harness scripts, including the original and fixed versions; the packets; the flawed and corrected enumerations; per-instance transcript checks (`logs/transcripts/`); and the logs `logs/freeze_log.jsonl` (every frozen file's hash and time), `logs/call_ledger.jsonl` (every invocation and outcome) and `logs/run_log.jsonl` (every event and deviation).

---

## 10. Correction of 2026-10-21

**Owner direction, 2026-10-21.** Further execution is paused. This correction uses only the existing pilot artifacts:
- no case was run, no model participant was invoked, and none of the eight unused invocations was spent;
- no frozen label, output, adjudication or script changed;
- verification used two new read-only scripts, stored with their outputs under `data/slice0_pilot/correction_20261021/` (git-ignored; §10.5).

The proposed protocol Revision 3 that follows from this correction is `docs/SLICE0_PROTOCOL_REVISION_3_PROPOSAL.md`. It is not approved.

### 10.1 Scope of the main finding

**What the pilot tested.** Arm E reached research by one route:
- `extract_state_inception_leads` stored leads, whose `company_id` may be null.
- A company entered research only through a nomination. The harness passed each nomination to `bridge_open_world_lead_to_evidence`, which requires a non-blank `company_id` (`research/discovery_bridge.py:192`).
- E's output contract stated that "A nomination is the only way a company enters research" and that "Claims extracted for one company cannot be used in another company's artifacts" (`prompts/templates/E_output.txt`, lines 14 and 8).
- The harness passed each company's roles only that company's claims (`harness/run_engine_arm.py:324`).
- E's contract had no free-notes field. `declined_artifacts` were logged, and no record stored them.

**What the pilot did not test.** Inspected read-only at `9acd50d`; nothing was constructed.
- `ResearchClaim.company_id` is `Optional[str]` (`research/claims.py:97`).
- `EvidenceExtractor.extract` accepts `company_id: Optional[str]` (`research/evidence_extractor.py:297`) and writes it onto every claim it creates (`:352`). The bridge design lists extracted claims as company-optional (`docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md:36`).
- Seven consumer checks reject a claim that belongs to a *different* company but admit a claim with no company: `research/adversarial_analyst.py:338`, `adversarial.py:271`, `alternative_hypothesis_analyst.py:359`, `research_synthesizer.py:361`, `synthesis.py:448`, `survival_analyst.py:381` and `survival.py:504`.
- The `CausalAnalysis` repository checks that a cited claim exists and that its timestamps are not later than the analysis's (`research/causal.py:461-477`). No company comparison was found there.

The same inspection shows limits of that path. These are readings of the code, not test results:
- Only `FACT` and `INFERENCE` claims can be constructed (`claims.py:57`). A nomination decision is a judgment, so it is not an honest claim.
- A claim has no typed party, role or nomination field, only free-text `claim_type` and `claim_text`.
- The claim repository's queries take a company (`claims.py:191-194`, `:265`). No documented query returns null-company claims; they can be reached only by id or through a record that cites them.
- The analytic records the pilot used declare `company_id: str`: `CausalAnalysis`, `SurvivalAssessment`, `ValidatorRelationship`, `ExternalValidationAssessment`, `AdversarialChallenge` and its assessment, `AlternativeHypothesis`, `ResearchSynthesis` and `ScenarioSet`.
- The pilot's field-purpose table (manifest §8, deviation 2) defined a claim's purpose as "concerning the claim's company_id". It left the purpose of a claim with no company undefined.
- Leads may have no company, but by design their `claimed_state` never states who benefits (`open_world_discovery/state_inception.py:36`, `:111`).

So it is unknown whether a null-company claim could faithfully hold some of these units. Finding out would need two things: a rubric decision on what such a claim may hold, and an approved test path (Revision 3 proposal, §3). This correction does not assume the path solves the problem, does not repurpose any field, and created no record.

**Where the frozen no-home labels fall.** The table groups the labels by the dossier's own row flags; no label was changed (`nfh_out.json`). It counts NO_FAITHFUL_HOME as Arm E / Arm T, over applicable units:

| Unit location | R-1 J1 | R-1 J2 | S-A J1 | S-A J2 |
|---|---|---|---|---|
| Rows of unidentified parties, not nominated | 147 / 147 of 181 | 161 / 161 of 181 | 114 / 114 of 117 | 114 / 114 of 117 |
| Rows of named parties, not nominated | 50 / 50 of 72 | 56 / 56 of 72 | 3 / 3 of 6 | 3 / 3 of 6 |
| Rows of nominated parties | 1 / 1 of 65 | 2 / 0 of 65 | 0 / 0 of 92 | 0 / 0 of 92 |
| Dossier recording time (P-TIME) | 21 / 21 of 21 | 21 / 21 of 21 | 15 / 15 of 15 | 15 / 15 of 15 |
| Transmission rows | 23 / 24 of 240 | 24 / 24 of 240 | 34 / 34 of 145 | 12 / 12 of 145 |
| Case level | 0 / 0 of 9 | 0 / 0 of 9 | 0 / 0 of 7 | 0 / 0 of 7 |

In every adjudication, at most two of the no-home units in party rows lie in rows the dossier nominated. Under the tested path, only a nomination creates records, so this is the concentration that path would produce. The table describes that path; it does not test any other. "Nominated" here is D's flag. In R-1, D nominated four parties and E three (§5.1).

**Constraint sources, kept apart.** The frozen labels do not record which constraint produced each no-home label. The table below therefore separates the constraints by kind and gives the evidence for each. Counting each kind would need a re-adjudication, which was not done.

| Source | What it constrained in the pilot | Evidence |
|---|---|---|
| Schema or validator | Analytic records are for one company. No field holds a nomination decision, a party-role label or an external recording time. Claims are FACT or INFERENCE only. `CausalEdge` has no evidence-status field (AC-W2). A synthesis disagreement must cite a challenge on the same edge. `ScenarioBranch` numbers carry no unit, period, basis or citation. The free-text denylist rejects "sell". | Code locations above; §5.4–§7 |
| Pilot harness and E contract | A nomination through the bridge was the only route into research, and no null-company claim route was offered. Each company's roles received only its own claims. There was no free-notes field, and `declined_artifacts` were transient. The contract wrongly allowed a null `challenge_key` (§3, item 5). | `E_output.txt`; `run_engine_arm.py` |
| Faithfulness rubric | Rule 2 (subject) bars a third party's exposure, benefit or retained value from another company's record, except as a step in that company's chain. The pilot's field-purpose completion tied a claim's purpose to its company, and a lead's `claimed_state` never states who benefits. Rule 4 (granularity) also applied. P-TIME was enumerated as an information unit. | `field_purposes.txt`; T's obstacles and the adjudicators' notes |
| Operator omissions | `OMITTED_WITH_HOME`: Arm E, R-1 78 and 73 of 588, S-A 42 and 64 of 382; Arm T, R-1 11 and 1, S-A 6 and 28 (§6, item 2) | Frozen labels |
| Unresolved adjudicator disagreements | Typed field versus free text: Arm E, R-1 56 units, S-A 36. Home versus omission for "unknown" unit and accounting basis: S-A, 22 per arm. Whether a third party named inside another company's record is preserved: R-1 Arm E identity, 10 versus 15 units without a home; party locators, 0 versus 15. N/A versus no home: 14 S-A units (§10.4). P-TIME evidence status: S-A, SUPPORTED_FACT versus OUTSIDE_PACKET. None is resolved here. | `report/aggregate_<case>.json` |

**Exceptions that stay visible.**
- Third-party information can appear within a company's causal chain. Rule 2 allows it as a step in that chain, and the pilot used this: possible entry by other suppliers appears as an unknown in SUP-1's causal analysis.
- `ValidatorRelationship` records an undisclosed validator as a first-class state (`ValidatorIdentityStatus.UNDISCLOSED`, `research/validation.py:77-82`). It holds the relationship's economics in its own fields (`:247-254`).

Both serve limited purposes: one company's own chain, and the economics of one validator relationship. Neither shows that general value-capture information about other parties already has an adequate home.

### 10.2 What the timing units measured

- Every P-TIME unit holds the case's dossier freeze time:
  - R-1: `2026-10-15T05:12:14.319468+00:00`, on all 21 party rows;
  - S-A: `2026-10-15T04:41:39.577034+00:00`, on all 15 rows. The S-A dossier file was written at 04:11:44, about 30 minutes earlier (`logs/freeze_log.jsonl`).
- The enumerator stamped this value on every row, nominated or not, and labelled it "dossier freeze time (orchestrator-stamped)" (`harness/enumerate_units_fix1.py:73`). D's output contract had no per-row time field.
- **These units are therefore orchestrator-stamped dossier recording times.** No nomination decision's time was observed in either arm. §5.4's row label and §7's AC-B3 entry are corrected accordingly.
- **A separate question stays open: can an explicit nomination event and its time be preserved?** The bridge design treats the call-site `company_id` on the resulting records as capturing the nomination (`DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md:108`). A claim's `recorded_at`, however, is its extraction time. This correction does not treat it as a nomination timestamp, and the pilot gives no measurement either way.
- The adjudicators split on these units' evidence status. In S-A, J1 classed all 15 SUPPORTED_FACT and J2 all 15 OUTSIDE_PACKET; in R-1, both classed all 21 OUTSIDE_PACKET. The split reflects that they are exercise metadata, not packet content (Revision 3 proposal, §5.1).

### 10.3 Transcription and completeness

- **T's placements were proposals that nothing validated.** Each T entry records a unit, a target artifact, record and field, the proposed text, a placement kind and an obstacle. No placement was persisted or passed through the harness or a production validator. The engine store holds only E's runs and the harness self-test. Arm T's STRUCTURED and FAITHFUL_FREE_TEXT counts are therefore adjudicated proposals, not demonstrated valid storage.
- **T reused E's operator**, as Appendix D permitted. Close E and T counts therefore support recurrence under the same instruments and operator. They do not conclusively separate artifact limits from operator effects.
- **R-1 coverage:** 595 entries for 595 units, one each.
- **S-A coverage:** 396 corrected units and 391 retained entries, with no duplicates and none outside the unit set.
  - Five units have no entry: P9-EV1, P12-EV1, P14-EV1, T3-EV1 and T12-EV1. All five are flagged N/A. In T's original log, those ids belonged to junk units with different content, so the filter dropped them (§3, item 7).
  - Every one of the 390 units not flagged N/A has an entry, and so does one flagged unit (P15-MECH).
  - **Applicable-unit transcription coverage is complete, but not every corrected unit received a transcription entry.**

### 10.4 Units whose text says N/A although the flag is false

- **Which units.** S-A has eight, all in row P15, the regulator REG: P15-RV1 to P15-RV7 ("N/A: not a commercial party.") and P15-CTR ("N/A: no hypothesis about REG's economics."). R-1 has none.
- **Why the flag is false.** The enumerator sets `marked_na` only on string-valued units. Determinants and counterevidence are objects, so their text was not checked (`enumerate_units_fix1.py:44`, `:61`).
- **How the adjudicators treated them.**
  - Axis 1: both adjudicators classified all eight N/A, so both excluded them from every denominator, together with S-A's six flagged units: 382 = 396 − 6 − 8.
  - Representation: they split. J1 classed all 14 S-A N/A units NO_FAITHFUL_HOME in both arms; J2 classed them N/A. This is the "N/A vs NO_FAITHFUL_HOME: 14" disagreement in §5.5. J2 also recorded an alternative reading: `LABELLED_UNKNOWN`, with no faithful home in either arm.
  - R-1: the 7 flagged units are exactly the 7 that both adjudicators classed N/A. J1 classed them NO_FAITHFUL_HOME 6 and OMITTED_WITH_HOME 1 in Arm E, and NO_FAITHFUL_HOME 6 and FAITHFUL_FREE_TEXT 1 in Arm T. J2 classed all 7 NO_FAITHFUL_HOME. They are outside the denominators either way.
- **If the flag alone had governed** (not adopted), S-A's denominator would be 390. J1's NO_FAITHFUL_HOME count would be 174 in each arm instead of 166. J2's eight units would carry `N/A` on representation, which Axis 2 does not define.
- **A related contract conflict.** D's contract asked for locator lists, but it also said to write "N/A: <reason>" wherever a field does not apply.
  - 138 R-1 units and 86 S-A units, all determinants or counterevidence, hold such a string in their evidence sub-field. Most read "no packet evidence" or "packet silent".
  - Seven S-A counterevidence fields read "N/A: none found". This mixes negative evidence with non-applicability.
  - The three flagged S-A party-evidence units (P9-EV1, P12-EV1 and P14-EV1) read "party not in packet; considered by inference". That describes missing packet evidence, not non-applicability.
  - No label was changed for any of these units. Revision 3 proposes separate states (proposal §5.3).

### 10.5 Deterministic verification

Rerun on 2026-10-21 against the frozen files, whose SHA-256 prefixes all equal §9:

| Check | R-1 | S-A |
|---|---|---|
| Unit ids: count, distinct, duplicates | 595, 595, none | 396, 396, none |
| Units flagged N/A; units J1 and J2 classed N/A on Axis 1 | 7; 7 and 7 | 6; 14 and 14 (§10.4) |
| Units each adjudicator classified; missing; extra | 595; 0; 0 | 396; 0; 0 |
| §5.2 and §5.3 rows | All reproduce | All reproduce |
| §5.4 groups | All reproduce | All reproduce |
| §5.5 agreement counts | 550, 506, 537, 568 of 595 | 380, 317, 384, 328 of 396 |
| T entries; duplicates; outside the unit set; units without an entry | 595; 0; 0; none | 391; 0; 0; 5, all flagged N/A |
| P-TIME units; distinct values | 21; 1 | 15; 1 |

Scripts and outputs (SHA-256 prefix): `verify_pilot.py` `cdda62b02bddf122`, `verify_out.json` `6c9cae9da16fc81a`, `nfh_breakdown.py` `52183c7e8926eb88`, `nfh_out.json` `bb356faba4191344`. The §5.7 totals were re-read from `report/effort.json` and are unchanged. The §5.6 step-4 dispositions were not recomputed.

### 10.6 Passages replaced by this correction (verbatim)

§1, second bullet:

> - **Main pattern, consistent across both cases and all four adjudications.** Existing artifacts had no faithful home for information about parties other than the company a record is about: unidentified parties, parties considered but not nominated, and those parties' roles, exposures, mechanisms and retained-value determinants. They also had no home for the time a nomination was made (every recording-time unit, in every adjudication). Transcription (Arm T) found almost exactly the same counts as natural production (Arm E), so these are artifact limits, not operator effects.

§5.2, opening sentence:

> Each adjudicator separately; denominators exclude units the dossier marked N/A. STRUCTURED and FAITHFUL_FREE_TEXT count as preserved; OMITTED_WITH_HOME is an operator effect; NO_FAITHFUL_HOME is an artifact limit.

§5.4, first row label of the first table:

> | Nomination recording time | …

§6, item 4, closing sentences:

> The adjudicators' notes give three causes. Analytic records are scoped to one company, so an unidentified party has no record at all. Faithfulness rule 2 bars a third party's exposure or retained value from another company's record. And no field exists for a nomination decision, a party-role label or a dossier recording time.

§7, AC-B3:

> - **AC-B3, alternatives considered and nomination time: not answerable from engine records alone.** Persisted records exist only for nominated companies. Parties considered and not nominated appear only in E's `declined_artifacts`, which the harness logs and no record stores. No field holds a nomination decision or its time (every recording-time unit had no home in all four adjudications: 21 of 21 for R-1, 15 of 15 for S-A). The dossier answers the question, but its recording time is supplied by the orchestrator, not by the operator.

§8.2, second bullet, opening sentence:

> The pilot's main finding is structural and consistent across both cases and all four adjudications: existing company-scoped artifacts have no faithful home for unidentified parties, for parties considered and not nominated, for third parties' exposure and retained value, or for nomination decisions and their times.

§3, item 7, and §8.2's third bullet were extended, not replaced: the five S-A units without a transcription entry, and the qualifications on Arm T and the untested path.
