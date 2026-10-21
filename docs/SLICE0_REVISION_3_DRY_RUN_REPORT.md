# Slice 0 Revision 3 — Placeholder Dry Run Report

**Status:** report of the one deterministic placeholder dry run that the owner authorized on 2026-10-21 (protocol Appendix E; Revision 3 §5.7). It ran on 2026-10-21 in a new, isolated, git-ignored scratch directory, `data/slice0_rev3_dryrun/`, using clearly synthetic fixtures.

**Not used:** model invocations, real cases, remaining-case eligibility checks, source fetches and canonical-store writes. None of the eight unused pilot invocations was spent.

**Unchanged:** production code and tests, the pilot's frozen artifacts (all 21 hashes in the pilot report's §9 re-verified), `SHADOW_ONLY`, TTM restrictions, stage gates and every methodology decision.

**What a pass means.** A pass shows that the pipeline behaves as specified on synthetic input. It shows nothing about useful economic reasoning or semantic cost. A synthetic record that can be stored demonstrates neither.

---

## 1. Verdict

- **The exercised components are mechanically ready.** All 19 checks passed (§2). Every seeded defect was detected, and no clean fixture produced a false positive. The dry run found and fixed two defects in its own replay code (§4, item 6).
- **The instrument as a whole is not yet fully exercised.** Three pipeline pieces were not run, because the authorization covered no prompts and no real packet:
  - building prompts, including the trigger instruction and its exact-substring span rule (§4.1);
  - adapting V's step-4 script;
  - rendering report tables for a real case.

  These pieces, and one rubric gap (§4, item 1), have to be settled before any semantic run.

---

## 2. Checks

`results/dryrun_results.json` holds each check's expected and observed values. **All 19 passed.**

| Id | Scope | What it proves | What remains untested |
|---|---|---|---|
| DR-01 | Time order | All 22 exported engine records (E-1 and replay-2) were recorded after the synthetic cutoff | Real cutoffs |
| DR-02 | Nullable-company FACT and INFERENCE through the existing extractor | `EvidenceExtractor.extract` stored both with `company_id=None`. `get(id)` returns them; `research_as_of("PHCO-1")` does not. | JSONL persistence (in-memory only); any query for null-company claims other than by id |
| DR-03 | Provenance of P2 claims | Evidence references resolve to packet chunks. Each claim carries its lead id and inherits the document's `publicly_available_at`. | `source_content_hash` is null on the references, which production allows |
| DR-04 | P2 eligibility independent of nomination; nomination kept separate | One lead yielded a P1 nomination and P2 claims. YES and NO decisions were logged as exercise data. The stored claims are exactly the supplied ones, so no decision became a claim. | Whether operators keep nomination judgments out of claim text, which is semantic |
| DR-05 | A company-scoped consumer citing a null-company claim | See §3, items 2 and 3 | Every other consumer; whether such citations are appropriate |
| DR-06 | Unknown subject identity | P2 claims carry no company or security. Their text keeps the UNIDENTIFIED description, and the dossier's unidentified rows enumerate as such. | Whether a reader can recover the subject (rule 5) |
| DR-07 | Complete, refused and incomplete T placements | Results of the seven placements:<br>• 2 `VALIDATED_STORED`<br>• 2 `REFUSED`, each with production's reason<br>• 3 `NOT_REPLAYABLE`, each naming the missing requirement. One is a FACT without evidence, which replay did not rescue with the extractor's document fallback. | Placements into other artifact types; real T output |
| DR-08 | Five replay outcomes kept separate; frozen E untouched | Proposal, constructibility, storage, faithfulness (never set by replay) and retrieval are separate. Retrieval is reported only for stored placements. E-1's files hash identically before and after replay. | Drift between replay's required-input table and production (§4, item 4) |
| DR-09 | Missing-value states | `UNKNOWN`, `UNAVAILABLE`, `NONE_FOUND`, `NOT_APPLICABLE` and blank each enumerate as distinct states | Axis 1 has no status for `NONE_FOUND` (§4, item 1) |
| DR-10 | Shared references | A locator is one source unit, and each reference to it stays its own unit | — |
| DR-11 | Lossless grouping | 25 constituent units from 4 group statements collapse back to the originals exactly | Grouping of fields other than determinants |
| DR-12, DR-14 | Clean dossier and clean engine output | No findings | — |
| DR-13 | Seeded dossier defects | Each of these fires its check:<br>• a malformed evidence field;<br>• an unknown or out-of-packet locator;<br>• an inexact quotation;<br>• a duplicate row id;<br>• a determinant given both in a group and individually;<br>• "N/A" text without a state;<br>• a malformed state object;<br>• a cross-case string. | Semantic errors in well-formed content |
| DR-15 | Corrected disagreement contract; P2 purpose | The contract pre-check rejects a null `challenge_key` and a challenge aimed at another edge. Production refused the same mismatch in replay. The P2 purpose pre-check catches an unlabelled inference and a fact without evidence. | Adequacy of a P2 claim's subject description. Production's handling of a null challenge was observed in the pilot, not re-run here. |
| DR-16 | Cross-case metadata in a step-4 record | The pilot's leak class is detected | Prompt files (none built) |
| DR-17 | Transcription coverage | A dropped and a repeated T entry are both detected | — |
| DR-18 | Multipart merging | Each of these is detected:<br>• an overlap;<br>• a gap inside a declared range;<br>• a unit outside the set;<br>• a duplicate row.<br>Units after the last part are reported as unfinished (J2: 2), not dropped. | — |
| DR-19 | Aggregation | Ten seeded disagreements are each listed with both values; none was resolved. Unfinished units are counted separately. Both denominators are reported where they differ (J2: P3-FAL, P4-ROLE). Preservation is attributed to P1, P2 or company records. | Report-table rendering for a real case |

---

## 3. Production behaviour observed

These observations hold for these fixtures and the harness choice stated. They are not generalized to other consumers.

1. **Storage and retrieval.** `EvidenceExtractor` stores FACT and INFERENCE claims with `company_id=None`. The repository returns them by id. The company-scoped query `research_as_of` does not return them, as expected from its signature.
2. **The harness choice.** The harness gave PHCO-1's roles its P1 claims plus every P2 claim of the case. Under that choice:
   - `CausalAnalyst` stored an edge whose evidence is a null-company INFERENCE claim;
   - `ResearchSynthesizer` stored a finding citing a null-company FACT claim.
3. **What decides whether a citation is allowed.** `CausalAnalyst` accepts only evidence ids that are among the claims the caller supplies (`causal_analyst.py:319-324`). Whether a null-company claim can be cited therefore depends on what the harness supplies.
4. **Rejected items do not block the record.** In both cases below, the record was stored without the placed content, and replay correctly reports `REFUSED`.
   - `ResearchSynthesizer` rejected a disagreement linking a challenge to an edge it does not target.
   - `CausalAnalyst` rejected an edge with confidence 1.5.
5. **The extractor's document fallback.** The extractor attaches the source document as evidence to a FACT that cites none (`evidence_extractor.py:339-345`). Replay does not rely on this (Revision 3 §3.2).
6. **Counterevidence on causal edges.** `CausalAnalyst` requires `contradictory_evidence_ids` to be supplied explicitly; an empty list means "none found" (`causal_analyst.py:309-315`). This corrects a Revision 3 coverage cell (§4, item 2).

---

## 4. Instrument findings

1. **Open rubric gap: Axis 1 has no evidence status for `NONE_FOUND`.** Revision 3 keeps negative evidence in the denominator (§5.3), but Axis 1 has no status for "looked, found nothing". The fixtures deliberately seeded a split on two such units, `LABELLED_UNKNOWN` against `SUPPORTED_FACT`, and the rubric gives no rule to settle it. This needs the owner's decision before any adjudication; it is not resolved here.
2. **Corrected in Revision 3 §2.** The counterevidence cell wrongly implied that no artifact distinguishes "none found" from "not looked". Causal edges do (§3, item 6). The rest of that cell, on claims, stands.
3. **Added as Revision 3 Appendix A.** The dossier, engine-arm and transcription contracts as the dry run exercised them. Revision 3 had described them only in prose.
4. **Replay's required-input table is a hand-kept mirror of production.** It mirrors the causal-edge rules in `causal_analyst.py` and could drift as production changes. A future run should re-verify it at F0.
5. **Inherited id prefix.** P1 records carry run ids beginning `SLICE0-PILOT-`, because the verbatim pilot harness builds them. This is cosmetic, but a future harness should override it to avoid confusion in audits.
6. **Two dry-run defects, found and fixed.** Earlier outputs are preserved, and every reported result comes from `replay-2`.
   - The first replay marked a synthesis placement `VALIDATED_STORED`, although production had rejected the placed disagreement and stored the synthesis without it. A placement now counts as stored only if its content is present in the stored record. That run is preserved as `engine/PH-1/replay-0-superseded/`.
   - `replay-1` kept augmented causal analyses and syntheses in its repositories but did not export them to `records.json`. They are now exported, including records stored without the placed content.

---

## 5. Not tested

- The trigger instruction, prompt building, and the exact-substring span rule on a real packet.
- V's step-4 script, beyond a cross-case scan of a placeholder record.
- JSONL repositories for engine records.
- Consumers other than `CausalAnalyst` and `ResearchSynthesizer`.
- Placement kinds other than P2 claims, causal-analysis augmentations and synthesis disagreements.
- Report-table rendering.
- Run cancellation. It stays unverified: no model was launched to test it, as instructed.
- **Semantic questions, which cannot be tested mechanically:**
  - whether P2 claims faithfully hold units that lacked a home in the pilot;
  - whether a claim reachable only by id or through a citing record is an adequate operational home.

---

## 6. Smallest unresolved question

> On real content, can null-company claims faithfully and recoverably hold the units that lacked a home in the pilot, given that existing interfaces return them only by id or through a company record that cites them?

- This is the question that bears on the pilot's main pattern. The dry run shows that such claims can be written, stored and cited. Whether they are faithful and recoverable is a semantic question that this dry run cannot answer.
- **Deterministic preconditions, before any work toward it:**
  1. the owner's decision on the `NONE_FOUND` status (§4, item 1);
  2. a placeholder check of prompt building, the trigger span rule and V's adaptation.
- **Nothing is scheduled or commissioned.** Any semantic work would need a separate authorization with a budget and an accepted overshoot (Revision 3 §6.2–§6.4).

---

## 7. Reproducibility

- **Environment:** Python 3.14.5 (repository `.venv` for scripts that import production code), at branch commit `038e39d`.
- **Commands, from the repository root:**

```
PYTHONPATH=src .venv/bin/python data/slice0_rev3_dryrun/harness/setup_packets.py
PYTHONPATH=src:data/slice0_rev3_dryrun/harness .venv/bin/python data/slice0_rev3_dryrun/harness/engine_arm_v3.py PH-1 data/slice0_rev3_dryrun/fixtures/PH-1/E.json E-1
python3 data/slice0_rev3_dryrun/harness/make_fixtures.py
PYTHONPATH=src:data/slice0_rev3_dryrun/harness .venv/bin/python data/slice0_rev3_dryrun/harness/engine_arm_v3.py PH-1 data/slice0_rev3_dryrun/fixtures/PH-1/E.json replay-2 data/slice0_rev3_dryrun/fixtures/PH-1/T.json
python3 data/slice0_rev3_dryrun/harness/run_dryrun.py replay-2
```

- **Run directories.** Engine runs never overwrite an existing attempt directory. A rerun therefore needs a fresh scratch root or new attempt labels.
- **Determinism.** Record timestamps are genuine wall-clock times and differ between runs. Ids, claim content and check outcomes are deterministic.

**File hashes** (SHA-256, first 16 hex digits):

| File | Hash |
|---|---|
| `harness/setup_packets.py` | `11b3a370c29ee8c2` |
| `harness/pilot_run_engine_arm_copy.py` (equal to the pilot's `run_engine_arm.py`) | `e91ebe50f3525d9a` |
| `harness/engine_arm_v3.py` | `c257c76e2d5ce00f` |
| `harness/rev3.py` | `026116c904b0e7e6` |
| `harness/make_fixtures.py` | `e2e8ebe14d8b88d1` |
| `harness/run_dryrun.py` | `4c28f73e0a49f4ec` |
| `packets/packets.json` | `4c6ccb1d083b1a0e` |
| `fixtures/PH-1/D.json` | `a50a881d8fae2ee0` |
| `fixtures/PH-1/E.json` | `2d8d349f4c008596` |
| `fixtures/PH-1/T.json` | `7996d56e6b1832f8` |
| `fixtures/PH-1/V.json` | `e69cb25aa6e2b351` |
| `fixtures/PH-1/SEEDED.json` | `47d86666cc200ad8` |
| `fixtures/PH-1/J1.part1.json`, `J1.part2.json` | `c467449f18a9e1c3`, `de601af4fd7aba87` |
| `fixtures/PH-1/J2.part1.json`, `J2.part2.json` | `635b028b96e8326d`, `6d1a6c7ee791d3c9` |
| `engine/PH-1/E-1/records.json`, `log.json` | `1a50ef5ac571c9cb`, `bfea831e4ce31dad` |
| `engine/PH-1/replay-2/records.json`, `log.json` | `2da28b1d1579b880`, `6ddf340931e275b9` |
| `results/dryrun_results.json` | `28a374e0077ce7c4` |
| `results/aggregate.json` | `6e395ad6eb3a605d` |

`results/dryrun_results.json` also records the full SHA-256 of every input it read.
