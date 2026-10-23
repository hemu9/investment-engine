# Q2 Stage 2 pilot: reporting corrections (appended 2026-10-23)

**Status:** an additive correction to how the pilot execution was reported, made at the owner's request after the run.

**Unchanged:** every frozen request, raw response, ledger entry, check result, comparison, `summary.json` and `PILOT_REPORT.md`, all as committed in `e8a71d5`. Nothing here changes a checked value.

**Run status:** no API call, token count, retry or new collection was made, and no new model participant was used.

**Machine-readable form:** [`reporting_corrections.json`](reporting_corrections.json).

## C-1. Status layers kept separate

The frozen label `COMPLETE` (from `checks.response_state`) means only two things: the HTTP request returned 200 with `stop_reason: "end_turn"`, and the output parsed and matched the frozen schema, case and role. It says nothing about whether every sub-question was answered. The run is therefore reported in five layers:

| Response | Transport and stop | Schema valid | Answer completeness | Deterministic checks | Interpretive support |
|---|---|---|---|---|---|
| MCD reader | 200, `end_turn` | yes | **0 of 3**: an incomplete substantive response | **three `MISSING_ANSWER` failures**; its 10 statements pass D2, D3 and D5 but support no answer | not assessed |
| MCD verifier | 200, `end_turn` | yes | 3 of 3 | MCD-1 and MCD-3 pass; MCD-2 `CHECK_FAILED` (`STATEMENT_CITED_BOTH_WAYS`) | not assessed |
| WMT reader | 200, `end_turn` | yes | 3 of 3 | all pass | not assessed |
| WMT verifier | 200, `end_turn` | yes | 3 of 3 | all pass | not assessed |
| JNJ reader | 200, `end_turn` | yes | 3 of 3 | all pass | not assessed |
| JNJ verifier | 200, `end_turn` | yes | 3 of 3 | all pass | not assessed |

**What "interpretive support: not assessed" means.** The instrument checks structure, exact quotation, source binding and copied literal metadata. It never assesses whether an interpretation is right. The only assessment of interpretive support is the unblinded source check in [`SOURCE_CHECK_MEMO.md`](SOURCE_CHECK_MEMO.md), made by this session.

**Two corrections to earlier wording:**
- **Response count:** protocol §13.3 says "All 12 responses are `COMPLETE`". The run had **6** responses: 3 cases × 2 roles.
- **Completeness:** "COMPLETE" there should be read as "transport, stop reason and schema valid". It does not mean "complete answers". The MCD reader's response was **incomplete**.

## C-2. Why an empty answer set passed the schema: correcting an overstatement

Earlier reporting said the output schema "could not require" a non-empty `answers` array. Protocol §13.3 says so, as did the execution summary given to the owner. **That overstated the interface limit.** The accurate statement separates three things:

1. **The array-length limit of structured outputs.** The documentation allows `minItems` of 0 or 1 only. A schema could therefore have required **at least one** answer. It could not have required **exactly three** through array length.
2. **The chosen schema.** The frozen schema used an `answers` array with **no `minItems`**, and nothing else forced each sub-question to be present. A different shape was available within the documented features, and it was not used: an object with one required property per sub-question id, with `additionalProperties: false`. That shape appears able to require every sub-question. It was not tested.
3. **The exactly-once validator.** Check D1 detected the absence after the fact, as designed, and recorded three `MISSING_ANSWER` failures.

**No rerun.** Any schema change is a separate future proposal. This pilot is not rerun.

## C-3. Qualification summary: a dependency the mechanical label missed

**How the label works.** The post-check annotation `QUALIFIED_UNVERIFIED_MAPPING` considered only **directly cited** label (`CL`) and presentation (`CP`) excerpts. A dependency reached through another answer's reasoning is invisible to it.

**WMT verifier, WMT-3.** The checked value is `YES`, and the frozen class is `SUPPORTED_BY_CHECKS`. Its frozen interpretation states:

> "Identifying this member as the full common stock component, rather than a partial slice, rests partly on the rendered table and partly on unverified label/presentation associations (see WMT-1)."

**The appended qualification** is a reporting layer only, `QUALIFIED_SELF_REPORTED_MAPPING_DEPENDENCY`. With it, this reading is reported as **QUALIFIED**, not as plainly supported.

**What does not change:**
- the frozen checked answer;
- the frozen class.

The mechanical label's earlier result does **not** show that the reading was independent of the mappings.

**Review of the other substantive interpretations.** The run produced 14 substantive checked answers. The other 13 interpretations were read for any statement of reliance on labels, presentation, or another sub-question's mapping-dependent answer.
- **Already `QUALIFIED` (four):** both WMT-1 answers, the WMT reader's WMT-3, and the JNJ reader's JNJ-1.
- **No such dependency stated (nine):**
  - the MCD verifier on MCD-1 and MCD-3;
  - both roles on WMT-2, JNJ-2 and JNJ-3;
  - the JNJ verifier on JNJ-1.

Where the label excerpts appear in JNJ-2 and JNJ-3, they are cited as counterevidence or declared "not relied on".

**Corrected reporting classes,** reporting layer only:

| Sub-question | Reader | Verifier |
|---|---|---|
| MCD-1 | no answer | supported by checks |
| MCD-2 | no answer | check failed |
| MCD-3 | no answer | supported by checks |
| WMT-1 | QUALIFIED | QUALIFIED |
| WMT-2 | supported by checks, single source | supported by checks, single source |
| WMT-3 | QUALIFIED | **QUALIFIED (self-reported dependency; appended)** |
| JNJ-1 | QUALIFIED | supported by checks |
| JNJ-2 | supported by checks | supported by checks |
| JNJ-3 | supported by checks | supported by checks |

"Supported by checks" means only that the reading passed D1–D6 with surviving quotations. It is not a judgement that the reading is correct.

## C-4. The SDK and the execution notice

**The SDK is an implementation detail, not a deviation.** The authorized official `anthropic` SDK was already installed in `.venv` at an exact version, **1.11.0**. That version was recorded in `freeze.json`, together with a byte-for-byte check of the installed files against the official PyPI wheel (wheel sha256 `52f97b2c…`). Reinstalling it was unnecessary, and nothing about the run required it.

**Correcting earlier framing.** Earlier records presented this as "P-3. No SDK installation" with a compatibility rationale (protocol §13.1, `AUTHORIZATION.md`). That framing should be read only as documentation of the version used.

**The execution notice** was fixed before the run:
- its text is in `execution_config.json` → `execution_notice`;
- its sha256 and every request's hash were recorded in `freeze.json`, committed in `2c87774` before the first API call;
- it was prepended unchanged to every user message.
