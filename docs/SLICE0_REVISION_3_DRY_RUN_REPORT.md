# Slice 0 Revision 3 — Placeholder Dry Run Report

**Status:** updated on 2026-10-21 after round 2. It reports the deterministic placeholder dry run that the owner authorized in protocol Appendix E, completed under Appendix F. The round-1 version of this report is preserved at commit `fbb22d0`.

**Conditions of both rounds:**
- They ran in the git-ignored scratch directory `data/slice0_rev3_dryrun/`, on synthetic fixtures only.
- No model invocation, real case, source fetch or canonical-store write was involved, and none of the eight unused pilot invocations was spent.

**Unchanged:**
- production code, schemas, validators and tests;
- the pilot's frozen artifacts, round-1 scripts and round-1 results (hashes re-verified);
- `SHADOW_ONLY`, TTM restrictions, stage gates and every methodology decision.

Semantic execution remains unauthorized.

**What a pass means.** A pass shows that the pipeline behaves as specified on the synthetic fixtures named. It does not show useful economic reasoning, semantic faithfulness or semantic cost.

---

## 1. Readiness verdict

> **Within the exercised scope, the instrument is mechanically ready for a decision on a semantic run.** All 24 round-2 checks pass (§3), and the four reported defects are repaired, each with a focused regression. Every pipeline piece in Revision 3 has now been exercised on synthetic fixtures: dossier, engine arm with P1 and P2, transcription replay, prompts for D, E, fresh T and the adjudicators, V's step 4, merging, aggregation and rendered tables.

This verdict does not cover:
- the items in §6, in particular real-packet trigger verification and discovery-mode prompts;
- anything semantic.

**Round 1's verdict was premature.** Round 1 reported the exercised components as "mechanically ready", with no false positives. The owner then found four defects that its checks missed, and round 2's regressions found three more of the same kind (§2). The round-1 claim of "no false positive" was also unscoped. Round 2 limits it to the clean fixtures listed in §5.

---

## 2. Defects reproduced and repaired

Regressions ran first against the round-1 instrument (`results/r2/regressions_r1.json`), then against the repaired one (`results/r2/regressions_r2-final.json`).

| # | Defect (round 1) | Round 1 | Repaired |
|---|---|---|---|
| 1 | Deleting `case_id`, `cutoff_applied` and `exercise_label` produced no finding | Not detected | `MISSING_REQUIRED_FIELD` for each, before enumeration |
| 2a | An empty quotation passed | Not detected | `EMPTY_QUOTE` |
| 2b | A non-string quotation crashed the check (found by the regressions) | Crash | `WRONG_TYPE` |
| 3 | In a two-document packet, a locator could name one document and cite the other's chunk | Not detected | `DOCUMENT_CHUNK_MISMATCH`, from the packet's chunk records |
| 4a | An edge with no `cause_id` defaulted to the first cause | Mislabelled `REFUSED` | `NOT_REPLAYABLE`: an explicit cause target is required |
| 4b | An edge whose `cause_id` does not exist (found by the regressions) | Mislabelled `REFUSED` | `NOT_REPLAYABLE`: 0 matches |
| 4c | A valid edge into another cause, behind a production-rejected edge, was judged by edge counts (found by the regressions) | Mislabelled `REFUSED` | `VALIDATED_STORED`, with the edge verified field by field in the intended cause |
| 4d | An ambiguous target (two causes with the same id in the frozen raw output) | Mislabelled `REFUSED` | `NOT_REPLAYABLE`, naming both the ambiguity and the absence of a stored analysis |

---

## 3. Round-2 checks

`results/r2/dryrun_results_r2.json` records each check's fixtures, expected and observed values, what it proves, and what it leaves untested. **All 24 passed.**

| Id | Scope | Fixtures |
|---|---|---|
| A-1, A-2 | The four defects reproduce on round 1 and pass on round 2 | PH-1 D, PH-3 D, `E_r2`, `E_r2_dupcause`, `T_reg`, `T_reg_dup` |
| B-1 | Clean dossiers produce no findings | PH-1 `D_r2`, PH-3 `D` |
| B-2 | 18 seeded dossier defects each fire as BLOCKING:<br>• structure, required metadata, and required party, determinant and transmission fields;<br>• identity kind, case id and cutoff;<br>• empty or non-string quotation, document–chunk ownership, chunk not in packet, inexact quotation;<br>• evidence-field form, unknown locator, duplicate row;<br>• N/A text, state carrying content, cross-case string. | Mutations of the clean dossiers |
| B-3 | An explicit blank is accepted; an absent key blocks enumeration | PH-1 `D_r2` |
| C-1 to C-3 | `REPORTED_NONE_FOUND` (§4) | PH-1 `D_r2` and mutations |
| D-1 to D-4 | Adjudication parts:<br>• merge;<br>• row checks, including Axis-1 `REPORTED_NONE_FOUND` only where the operator reported `NONE_FOUND`, and the counterexample form;<br>• aggregation with both denominators, the cited counterexample and 9 unresolved disagreements;<br>• a missing scope reaches the report as its own count. | PH-1 `J1_r2`, `J2_r2` |
| E-1, E-2 | Clean engine outputs produce no findings. Seeded defects fire:<br>• a nomination judgment written as a claim (`NOMINATION_AS_CLAIM`);<br>• a decision without its reason;<br>• missing `nomination_decisions`;<br>• the disagreement contract;<br>• the P2 purpose.<br>The harness stages nothing from an invalid E. | PH-1 `E_r2`, PH-3 `E` and mutations |
| E-3 | P2 claims: stored with provenance; returned by id, not by the company query | `engine/PH-1/E-2` |
| F-1, F-2 | Replay of 9 placements: 3 stored, each verified in its intended location; 2 refused by production; 4 not replayable, with the requirement named. Frozen E unchanged; faithfulness never set by replay. | PH-1 `T_r2` against `E-2` |
| F-3 | A malformed T log is refused before replay | Mutated `T_r2` |
| G-1, G-2 | Prompts (§4.1); 14 seeded prompt defects each fire | PH-3 prompts, trigger spec and plan |
| H-1, H-2 | V's step 4 (§4.2) | `V_scenarios.json`, PH-3 `V_inputs` and mutations |
| I-1 | Rendered tables reconcile with values recomputed from the raw outputs. A changed figure, a deleted disagreement row and a changed stored count are each caught. | PH-1 `D_r2`, `J1_r2`, `J2_r2`, `replay-r2-1` |
| J-1 | All 27 exported round-2 engine records were recorded after their synthetic cutoffs | `E-2`, `replay-r2-1`, PH-3 `E-1` |

---

## 4. What round 2 added

**`REPORTED_NONE_FOUND`** (Revision 3 §5.3, R2-1):
- A `NONE_FOUND` unit must declare its search: question, scope (packet documents and/or chunks) and the operator's description.
- Missing pieces are recorded as DEFICIENCY, not BLOCKING. A missing search, an empty scope or a missing question each stay visible as `SCOPE_MISSING` or `FIELDS_MISSING` through enumeration and aggregation (C-2, C-3, D-4).
- These are BLOCKING: a scope outside the packet, a completeness claim, an invented search log, and an unknown scope kind.
- In aggregation, the units stay in the applicable denominator. One fixture adjudicator classed a unit `CONTRADICTED` and cited a counterexample; the disagreement and the counterexample are both kept (D-3).

### 4.1 Prompts

- **What was built.** D, E, fresh-T and adjudicator prompts for PH-3, from the approved Revision 3 §4.1 text, which is read from the protocol file and not retyped.
- **The trigger** quotes `Placeholder company PHCO-3 says its sales of product V will fall by about 5% in 2002 because of placeholder rule Q-3.` It keeps that party, that direction and the packet's own attribution, and is byte-identical for D and E. The instruction's own words name no party and state no direction.
- **Seeded defects detected:**
  - a changed span; a span from the other document's chunk;
  - a removed attribution; words added to E's trigger; a direction added to the instruction;
  - E records given to D; D output given to E; another adjudicator's output given to J;
  - J missing the T log;
  - a selection label; another case's string;
  - text outside the manifest;
  - T planned as a continuation of E; J2 reusing J1's instance.

### 4.2 V's step 4

- **Scenarios.** Seven synthetic scenarios each yield the complete expected set of refusal reasons: missing price, placeholder-only price, missing, conflicting and unverified inputs, no inputs, and asserted model inapplicability.
- **The PH-3 record** holds refusals only. No price, valuation or comparison field appears, and the diagnostic placeholder numbers are never written.
- **Detected:** an added price field, another case's party, and a dropped refusal reason.
- **Rewritten, not reused.** The pilot's hard-coded issuer rule was the source of the pilot's cross-case leak. V was rewritten without it, in scratch; the pilot script is unchanged.

---

## 5. Production behaviour observed, and clean fixtures exercised

**Production behaviour,** for these fixtures and harness choices only:
- Null-company FACT and INFERENCE claims are stored, returned by `get(id)`, and not returned by `research_as_of(company)`.
- With P2 claims supplied, `CausalAnalyst` stored an edge citing one, and `ResearchSynthesizer` stored a finding citing another. `CausalAnalyst` accepts only evidence ids among the claims supplied to it.
- Both roles reject an invalid item and still store the record without it.
- `CausalAnalyst` refuses an entire analysis whose causes share an id.
- The extractor attaches the source document to a FACT that cites no evidence. Replay does not rely on this.

**No false alarms, only on these clean fixtures:**
- dossier checks: `fixtures/PH-1/D_r2.json`, `fixtures/PH-3/D.json`;
- engine-output checks: `fixtures/PH-1/E_r2.json`, `fixtures/PH-3/E.json`;
- adjudication rows: PH-1 `J1_r2` and `J2_r2`;
- prompt checks: the four PH-3 prompts and `plan_r2.json`;
- step-4 checks: `results/r2/V_PH-3.json`.

No claim is made beyond them.

---

## 6. Remaining limitations

- **Real packets.** The trigger span rule was exercised on a synthetic packet only. A real case's span must be extracted and verified at F0 of any authorized run.
- **Discovery-mode prompts** (Revision 2 Appendix A) were not built.
- **Replay coverage:**
  - only three placement kinds have handlers;
  - the required-input table is a hand-kept mirror of `causal_analyst.py` and must be re-verified at F0;
  - content matching allows exact or whitespace-normalized equality only.
- **Consumers.** Only `CausalAnalyst` and `ResearchSynthesizer` were observed citing null-company claims.
- **Persistence.** Engine records were held only in in-memory repositories.
- **Prompt splitting.** Prompts are split by `### NAME` headings. Material containing such a heading on its own line would break reconstruction; none does here.
- **Unverifiable here:**
  - ambient context outside the prompt (Revision 3 §6.6);
  - run cancellation (never tested with a model, as instructed);
  - whether a declared search was actually made.
- **Semantic questions are untouched:**
  - whether null-company claims faithfully and recoverably hold the units that had no home in the pilot;
  - whether a claim reachable only by id or through a citing record is an adequate operational home.

---

## 7. Smallest unresolved question

> On real content, can null-company (P2) claims faithfully and recoverably hold the units that lacked a home in the pilot, given that existing interfaces return them only by id or through a company record that cites them?

- **No deterministic precondition for this question remains open** beyond the F0 checks any authorized run would perform: span extraction and verification, and re-verification of the replay requirement table.
- **Answering it needs semantic work,** so it would need a separate authorization, with a budget and an accepted overshoot (Revision 3 §6.2–§6.4).
- **Nothing is scheduled and no RFC is commissioned.**

---

## 8. Reproducibility

- **Environment:** Python 3.14.5. Scripts that import production code use the repository `.venv`.
- **Commands,** from the repository root. Runs never overwrite an existing directory, so a rerun needs a fresh scratch root or new labels.

**Round 1** (unchanged; see commit `fbb22d0`): `setup_packets.py`, `engine_arm_v3.py` (E-1, replay-2), `make_fixtures.py`, `run_dryrun.py replay-2`.

**Round 2**, with `P=PYTHONPATH=src:data/slice0_rev3_dryrun/harness` and `H=data/slice0_rev3_dryrun/harness`:

```
$P .venv/bin/python $H/setup_packets_r2.py
$P .venv/bin/python $H/engine_arm_v3.py PH-1 data/slice0_rev3_dryrun/fixtures/PH-1/E_r2.json E-2
$P .venv/bin/python $H/engine_arm_v3.py PH-1 data/slice0_rev3_dryrun/fixtures/PH-1/E_r2_dupcause.json E-2dup
$P .venv/bin/python $H/regressions_r2.py r1
$P .venv/bin/python $H/engine_arm_r2.py PH-3 data/slice0_rev3_dryrun/fixtures/PH-3/E.json E-1
python3 $H/v_step4_r2.py scenarios data/slice0_rev3_dryrun/fixtures/V_scenarios.json data/slice0_rev3_dryrun/results/r2/v_scenarios.json
python3 $H/v_step4_r2.py case PH-3 data/slice0_rev3_dryrun/fixtures/PH-3/D.json data/slice0_rev3_dryrun/engine/PH-3/E-1 data/slice0_rev3_dryrun/fixtures/PH-3/V_inputs.json data/slice0_rev3_dryrun/results/r2/V_PH-3.json
python3 $H/make_fixtures_r2.py
$P .venv/bin/python $H/engine_arm_r2.py PH-1 data/slice0_rev3_dryrun/fixtures/PH-1/E_r2.json replay-r2-1 data/slice0_rev3_dryrun/fixtures/PH-1/T_r2.json data/slice0_rev3_dryrun/engine/PH-1/E-2
$P .venv/bin/python $H/regressions_r2.py r2 -final
$P .venv/bin/python $H/run_dryrun_r2.py
```

**Preserved intermediate output.** The first repaired regression run (`results/r2/regressions_r2.json`, and the `reg-r2-*` runs) is kept. It predates the round-2 initializer change; the `-final` runs supersede it.

**File hashes** (SHA-256, first 16 hex digits). Full hashes of every input are in `results/r2/dryrun_results_r2.json`.

| File | Hash |
|---|---|
| `harness/setup_packets_r2.py` | `9252c17ec06198bf` |
| `harness/rev3_r2.py` | `ea10203749cee80c` |
| `harness/engine_arm_r2.py` | `7c4810da5cc7f977` |
| `harness/regressions_r2.py` | `c78ca938fed549fb` |
| `harness/make_fixtures_r2.py` | `397b9ba8bdfe6722` |
| `harness/prompts_r2.py` | `5be3e30f07e13141` |
| `harness/v_step4_r2.py` | `5912304c78608868` |
| `harness/render_r2.py` | `7a5ac6bb75829130` |
| `harness/run_dryrun_r2.py` | `e3f9ffd23804413b` |
| `packets/packets_r2.json` | `dd1f7e3bd829cbc6` |
| `fixtures/PH-1/D_r2.json`, `E_r2.json`, `E_r2_dupcause.json` | `94b740ec7e4b52c1`, `4e7972ae6358885f`, `be2cb31e6f385e0c` |
| `fixtures/PH-1/T_r2.json`, `T_reg.json`, `T_reg_dup.json` | `cfb2f29068d80758`, `11ce4a896a2b9964`, `fe9878b4de66b4f3` |
| `fixtures/PH-3/D.json`, `E.json`, `trigger.json`, `V_inputs.json` | `0a7b84120cf8e423`, `059d4f960cd3ad1c`, `62158919dfb27b49`, `6361946c5a86d979` |
| `fixtures/V_scenarios.json`, `fixtures/plan_r2.json` | `68773075471adcec`, `d2c7faa1dfc5e7c7` |
| `engine/PH-1/E-2/records.json`, `engine/PH-1/replay-r2-1/log.json`, `engine/PH-3/E-1/records.json` | `1b8b088b1a37aaa9`, `0b50b30868afe136`, `088250269bb11095` |
| `results/r2/regressions_r1.json`, `regressions_r2-final.json` | `595690104ce2fa78`, `6abc71c404871ce2` |
| `results/r2/dryrun_results_r2.json` | `3c8110de11f9e411` |
| `results/r2/tables_PH-1.md` | `2e3bafa509b13f90` |
| `results/r2/V_PH-3.json`, `v_scenarios.json` | `1e8cd49549241af2`, `73b99d053c3c73d2` |
| `results/r2/prompts/PH-3/{D,E,T,J}.txt` | `3f1c4d5647d8501f`, `16cf53ddbc98f376`, `9fe3abf13bdd5d0a`, `1ffed80503c635c7` |
