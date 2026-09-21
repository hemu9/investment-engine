# METHOD CHANGE RFC — Validated-Asymmetry Classification Decision Procedure (Revision 3)

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`.
**Methodology version:** proposes an addition under `methodology_v2.2` (§35.3), pending approval.
**Revision history:** Revision 1 (initial draft) was reviewed adversarially; that review found real defects (UNKNOWN silently treated as negative evidence in two places; an ungrounded, binary `PayoffState`; a `ConfirmabilityState` boolean with no temporal semantics; an ad-hoc external-validation threshold; an unverified `materiality_threshold` shortcut; `ScenarioCompletenessAssessment` ignored entirely; no check that the survival horizon and the confirmation horizon refer to the same catalyst; and a rule-ordering dependency the totality proof didn't disclose). Revision 2 replaced Revision 1's decision procedure, restructuring it around per-class evidentiary sufficiency ("epistemic gates outward," §Proposed change), and left the survival/confirmation horizon-alignment question (§8) explicitly marked blocked with no proposed mechanism. **Revision 3 (this revision) resolves that design gap**: §8 now specifies a concrete, minimal, deterministic `CatalystAlignmentState` mechanism (two new opaque reference fields on `SurvivalFinancialFacts`, reusing Phase 7's `subject_kind`/`subject_id` pattern, plus a Phase 8-side alignment function) — design-complete and ready for implementation, though not yet implemented. It does not change §5-7/§9-14's content, and does not touch the external-validation taxonomy RFC, per the explicit instruction that those semantics are separately resolved and not to be revisited here.

**Scope:** the deterministic decision procedure that maps survival, external-validation, mispricing, payoff-asymmetry and confirmability evidence onto exactly one of §35.3's five `ValidatedAsymmetryClass` outcomes, or onto an explicit refusal to classify at all. Does not propose any new evidence-collection mechanism beyond a targeted, separately-filed Phase 5 gap (`docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md`, itself pending, not embedded here), does not compute expected value, and does not change §35.1/§35.2's own qualitative requirements.

---

## Problem

Same as Revision 1: `docs/ENGINE_SPEC.md` §35.3 states five output classes and several hard prohibitions but no decision procedure. This revision additionally documents a second problem the adversarial review surfaced: a decision procedure built the "obvious" way — five enums, a rule list, make every combination map somewhere — silently manufactures classifications the evidence doesn't support, because "make the function total" and "only assert what the evidence establishes" are in tension whenever a required input is genuinely unassessed. Resolving that tension is now the RFC's central design problem, not an afterthought.

## Evidence / rationale

Unchanged from Revision 1 in substance (the five classes' definitions still imply the same partial ordering and hard gates), with one addition: re-reading each class's definition **as a set of factual assertions it makes**, rather than as a slot in an ordering, is what this revision uses to derive the decision procedure (§"Semantic assertions" below), per the explicit instruction to work "from epistemic gates outward" rather than "from five enums inward."

---

## Proposed change

### 1. The epistemic-gates-outward principle (governs everything below)

For every classification attempt, first determine which of the five classes' **own asserted facts** are actually established by the evidence on hand — not which rule fires first in a list. A class may be emitted only when *every* fact its own definition asserts is established. If, for a given candidate, no class's full set of asserted facts is established, **no record is constructed** — never a forced weakest-class default, never a sixth "UNKNOWN" class.

This directly operationalizes: *"A weaker classification must not be emitted merely because a stronger classification cannot be proven if the weaker classification itself makes a claim unsupported by the evidence."* Concretely, this changes the earlier design in one important way: **a class's own evidentiary bar is class-specific, not a single global gate.** `BROKEN_OR_UNDERMINED` needs only a failed survival gate — it makes no claim about validation, payoff, mispricing, or confirmability, so none of those need to be assessed for it to be honestly emitted. `VALIDATED_ASYMMETRY` needs all five dimensions established. The other three sit in between. Global entry gates (Revision 1's `G1`/`G2`) conflated "needed by everything" with "needed by the strongest class," which is exactly the ordering-dependency and false-refusal risk the review found.

### 2. Semantic assertions made by each of the five canonical classes, and what must be established to prove each

| Class | Facts it asserts (§35.3's own words) | What must be established (and from what) |
|---|---|---|
| `BROKEN_OR_UNDERMINED` | "Survival, accounting, governance or thesis-integrity problems overwhelm the apparent upside." | `SurvivalState = FAIL` (from `SurvivalAssessment.survival_status`). **Nothing else.** No `ScenarioSet`, `ValidationState`, `MispricingState`, or `ConfirmabilityState` is required or referenced. |
| `EMERGING_VALIDATION` | "Credible validation is appearing but remains incomplete... concentrated in one validator, or too early." | `SurvivalState` known and `≠ FAIL`; `PayoffState = FAVORABLE_ASYMMETRY` (grounded, §5); `ValidationState` established as genuinely-assessed-and-non-trivial (single- or multi-source — **currently BLOCKED**, §9). Makes **no claim** about mispricing or confirmability — neither is required. |
| `UNVALIDATED_OPTIONALITY` | "Large theoretical upside exists, but independent real-world validation is insufficient." | `SurvivalState` known and `≠ FAIL`; `PayoffState = FAVORABLE_ASYMMETRY` (grounded); `ValidationState` established as genuinely-assessed-and-weak (**currently BLOCKED**, §9 — "insufficient" requires having checked and found short of a bar, which requires the same Phase 5 gap as above). Makes no mispricing/confirmability claim. |
| `LOTTERY_NARRATIVE` | "Driven mainly by TAM, story... without adequate evidence that the probability distribution has improved." | `SurvivalState` known and `≠ FAIL`; `PayoffState = FAVORABLE_ASYMMETRY` (grounded); `ValidationState` established as assessed-with-zero-relationships-found (`ExternalValidationAssessment.relationship_ids == ()`) — **the one validation-strength fact that is threshold-free and computable today.** Makes no mispricing/confirmability claim. |
| `VALIDATED_ASYMMETRY` | "Survival acceptable; independent evidence materially supports the thesis; upside remains meaningfully asymmetric; price/expectations still appear to understate the evidence." | `SurvivalState = PASS` exactly; `ValidationState = MEANINGFUL_MULTI_SOURCE` (**currently BLOCKED pending implementation**, §9); `PayoffState = FAVORABLE_ASYMMETRY` (grounded); `MispricingState = APPEARS_MISPRICED`; `ConfirmabilityState` = a confirmation path is recorded; **and** `CatalystAlignmentState = GROUNDED_CONSISTENT` (design resolved, §8 — **BLOCKED pending implementation** of the two new `SurvivalFinancialFacts` reference fields and the alignment function). |

The table itself is the "prove every decision path establishes every asserted fact" requirement the kickoff asked for — every rule in §"Revised decision procedure" below is a direct transcription of one row.

### 3. Revised classifier input model

| Dimension | Values | Change from Revision 1 |
|---|---|---|
| `SurvivalState` | `PASS, WATCH, FAIL, UNKNOWN` | Unchanged. |
| `ValidationState` | `NOT_ASSESSED, ASSESSED_ZERO_RELATIONSHIPS, ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH` (today); `WEAK, MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE` (added once the Phase 5 gap is closed) | Split into "computable without inventing a threshold" vs. "requires the Phase 5 category/commitment-strength taxonomy" — see §9. `UNKNOWN` renamed to `NOT_ASSESSED` for clarity and to stop it colliding, in prose, with an "assessed and found weak" reading. |
| `MispricingState` | `APPEARS_MISPRICED, APPEARS_PRICED_IN, UNDERIDENTIFIED, NOT_ASSESSED` | Unchanged values. Derivation left as Revision 1 defined it (no `materiality_threshold` shortcut — see §10). |
| `PayoffAssessment` (replaces the bare `PayoffState` enum) | A record: `{state ∈ {FAVORABLE_ASYMMETRY, SYMMETRIC_OR_UNFAVORABLE, INDETERMINATE_INSUFFICIENT_EVIDENCE}, compared_branch_valuation_ranges, scenario_completeness_assessment_id, rationale}` | Replaced with an auditable, evidence-cited record — see §5. |
| `ConfirmabilityState` | `NO_CONFIRMATION_PATH_RECORDED, CONFIRMATION_PATH_RECORDED` | Reduced from Revision 1's implied within/beyond-horizon split — see §6 for why the richer split is not currently sound. |

### 4. Classification-construction gates (what blocks a `ValidatedAsymmetryAssessment` from being constructed at all)

There is no longer a single, uniform pair of entry gates. Instead, each class has its own sufficiency check (§2's table), and the classifier attempts them in strength order (strongest first, so a stronger class is never bypassed in favor of a weaker one it also happens to satisfy — this is the direct fix for the ordering-dependency finding, made explicit rather than implicit):

```
1. Attempt BROKEN_OR_UNDERMINED's proof (needs only SurvivalState).
   - SurvivalState = FAIL                                    -> BROKEN_OR_UNDERMINED. STOP.
   - SurvivalState = UNKNOWN                                  -> REFUSE. STOP. (cannot even
                                                                  rule out BROKEN_OR_UNDERMINED)
   - SurvivalState ∈ {PASS, WATCH}                            -> continue.

2. Attempt to establish PayoffAssessment (needs ScenarioSet + valuation_range on
   all three branches + a ScenarioCompletenessAssessment on file, §5/§7).
   - No ScenarioSet referenced, or PayoffAssessment.state = INDETERMINATE          -> REFUSE. STOP.
   - PayoffAssessment.state = SYMMETRIC_OR_UNFAVORABLE                              -> REFUSE. STOP.
     (taxonomy inapplicable -- none of the remaining four classes' definitions
     apply to a non-asymmetric payoff profile)
   - PayoffAssessment.state = FAVORABLE_ASYMMETRY                                   -> continue.

   [If a ScenarioCompletenessAssessment exists but records an unresolved, applicable
   material omitted risk (§7), PayoffAssessment.state may still be FAVORABLE_ASYMMETRY,
   but VALIDATED_ASYMMETRY becomes unreachable in step 4 below -- same treatment as
   SurvivalState = WATCH.]

3. Determine ValidationState from threshold-free facts only (§9).
   - No ExternalValidationAssessment referenced -> NOT_ASSESSED
   - ExternalValidationAssessment.relationship_ids == ()      -> ASSESSED_ZERO_RELATIONSHIPS
   - ExternalValidationAssessment.relationship_ids non-empty  -> ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH
                                                                  (pending the Phase 5 RFC)

   - ValidationState = NOT_ASSESSED                            -> REFUSE. STOP.
   - ValidationState = ASSESSED_ZERO_RELATIONSHIPS              -> LOTTERY_NARRATIVE. STOP.
     (every fact LOTTERY_NARRATIVE asserts is now established: survival not failed,
     payoff favorable and grounded, validation assessed and found to be zero)
   - ValidationState = ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH -> REFUSE. STOP.
     (cannot currently distinguish EMERGING_VALIDATION / UNVALIDATED_OPTIONALITY /
     VALIDATED_ASYMMETRY without the blocked Phase 5 taxonomy -- see §9)

4. [Forward-compatible, not currently reachable -- documented now so this RFC does not
   need a rewrite once the Phase 5 taxonomy classifier-side wiring (§9) and the
   CatalystAlignmentState mechanism (§8, design resolved, implementation pending) both land]
   Once ValidationState can resolve to WEAK / MEANINGFUL_SINGLE_SOURCE / MEANINGFUL_MULTI_SOURCE:
   - ValidationState = WEAK                                    -> UNVALIDATED_OPTIONALITY
   - ValidationState ∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}:
       IF SurvivalState = PASS
          AND ValidationState = MEANINGFUL_MULTI_SOURCE
          AND MispricingState = APPEARS_MISPRICED
          AND ConfirmabilityState = CONFIRMATION_PATH_RECORDED
          AND CatalystAlignmentState = GROUNDED_CONSISTENT (§8)
       THEN VALIDATED_ASYMMETRY
       ELSE EMERGING_VALIDATION
```

Because each step either **STOPs with a class** (every fact for that class now proven) or **STOPs with REFUSE** (a required fact is unknowable) or **continues** (the fact needed for this step was established, unlocking the next), there is no rule-ordering ambiguity: the procedure is a decision *tree*, not a list of independently-matchable predicates, and each leaf is reached by exactly one path. §12 gives the exhaustive path enumeration.

### 5. Revised `PayoffAssessment` model

Answering the kickoff's explicit questions:

- **Reference point:** the base-case branch is the anchor. This matches the bull/base/bear framing itself (base = the expected/central case) and how §24's reverse-implied-expectations concept treats a base/consensus case as the comparison point for deviation.
- **Are probabilities sufficient? No.** Payoff asymmetry is a statement about the *shape* of the outcome distribution ("how attractive is the outcome distribution *if the thesis is correct*," §35 — a conditional framing, independent of how likely each branch is). Probability weighting belongs to expected-value analysis, explicitly out of scope for Phase 8 (§9 below).
- **Is outcome magnitude necessary? Yes**, and it must be present on **all three** branches (bull, base, bear), not two of three — a payoff-asymmetry judgment inherently compares three points; missing any one leaves the comparison structurally incomplete.
- **Must the magnitude field be economic value, not an operating metric?** **Yes.** `valuation_range` is the only `ScenarioBranch` field that represents investment/economic value; `revenue_range`/`margin_range`/`fcf_range` are operating metrics that do not translate to investor payoff without an unstated (and out-of-scope) valuation model. **Revision 1's "revenue_range may substitute" idea is withdrawn** — it is not justified by anything in §35/§36 and is not adopted. If `valuation_range` is absent on any branch, `PayoffAssessment.state = INDETERMINATE_INSUFFICIENT_EVIDENCE`, full stop; no fallback field is consulted.
- **How are ranges compared without false precision?** By a qualitative, cited, non-arithmetic judgment — not a computed ratio or difference. No numeric "asymmetry threshold" is proposed (inventing one would itself be an unapproved methodology choice, exactly what this RFC must avoid). The judgment compares the three `valuation_range`s as stated and reaches a qualitative conclusion.
- **Do probabilities matter to `PayoffAssessment` itself?** No — see above. They matter only to a later, explicitly out-of-scope expected-value calculation.
- **Can this remain a qualitative analyst/model judgment, grounded in explicit fields and provenance? Yes** — this is the model adopted here, and it is the right shape precisely because §36/§35.3 never authorize a numeric payoff-asymmetry formula.
- **What evidence must be present before the judgment is allowed?**
  1. All three `ScenarioBranch`es of the referenced `ScenarioSet` have a populated `valuation_range`.
  2. At least one `ScenarioCompletenessAssessment` exists for the `ScenarioSet` (§7) — an un-reviewed scenario distribution cannot be trusted as a complete read of payoff shape, regardless of how favorable the three stated ranges look.
  3. The judgment cites which branches' `valuation_range` values it actually compared (an evidence reference, mirroring `SynthesisFinding`'s "must cite something real" rule) and states a non-empty rationale.

**Proposed record shape** (specification only — no code written by this RFC):

```
PayoffAssessment:
  state: FAVORABLE_ASYMMETRY | SYMMETRIC_OR_UNFAVORABLE | INDETERMINATE_INSUFFICIENT_EVIDENCE
  scenario_set_id: str
  compared_branch_valuation_ranges: tuple of (scenario_branch_id, valuation_range) actually cited
  scenario_completeness_assessment_id: str          # required whenever state != INDETERMINATE
  rationale: str                                     # required, non-empty
```

`state = INDETERMINATE_INSUFFICIENT_EVIDENCE` whenever precondition 1 or 2 above is not met — this is the structural fix for Revision 1's silent "missing magnitude data defaults to unfavorable" defect (§1/§6 of the adversarial review). No numeric expected-value arithmetic is introduced anywhere in this record.

### 6. Revised `ConfirmabilityState` model

The adversarial review's proposed fix (compare the earliest linked `Forecast`/`ExpectedEvent` against the base branch's `horizon_end`) is **not adopted**, for a reason the kickoff's own framing surfaces: `scenario_set_id` is the *only* linkage `Forecast`/`ExpectedEvent` carry to a `ScenarioSet` — there is no linkage to a specific branch, a specific `conditions_required` entry, or any other structural proof that a given forecast/event actually resolves the *same causal claim* the scenario depends on. What the schema can honestly establish is: **"a confirmation path has been recorded and asserted (by whoever created it) to relate to this scenario set"** — the same epistemic standard every other reference-by-id in this codebase carries (e.g. `SynthesisFinding.supporting_claim_ids` is verified to exist and belong to the right company, never verified to actually support the finding's prose). This is evidence of *asserted* relevance, not *verified* relevance, and the state name should say so rather than imply more than the schema can prove.

A second, independent problem: Phase 8 deliberately has **no canonical single "thesis horizon"** — each `ScenarioBranch` carries its own independent `horizon_start`/`horizon_end` by design, and §81.13's thesis-level horizon field is explicitly deferred to Phase 9. Picking "the base branch's `horizon_end`" as *the* relevant horizon to compare against, as the earlier review proposed, has no textual grounding — it would be an arbitrary anchor invented by Phase 8, not a canonical one. **Until Phase 9 defines a canonical thesis-level horizon (or Phase 8 is given an explicit, caller-asserted "primary horizon" field to compare against — itself a proposal for a later slice, not decided here), a within-horizon/beyond-horizon distinction cannot be soundly computed**, and this RFC does not attempt it.

**Adopted state model (existence only, honestly named):**

```
ConfirmabilityState ∈ {NO_CONFIRMATION_PATH_RECORDED, CONFIRMATION_PATH_RECORDED}
```

`NO_CONFIRMATION_PATH_RECORDED` proves only that *no confirmation path is recorded* — never that the thesis genuinely has none (§4 of the kickoff, directly). `CONFIRMATION_PATH_RECORDED` proves only that a path was *asserted as relevant by its author* — never that it has been verified to actually resolve the specific claim in question. This is a strictly more honest, and strictly less capable, state than Revision 1's boolean — the horizon-relevance distinction is *not currently achievable*, and is documented here as a known, open limitation (§13) rather than faked with an arbitrary anchor.

### 7. Treatment of `ScenarioCompletenessAssessment`

Not ignored, and not treated as a positive score — treated as an **epistemic gate on `PayoffAssessment`**, per the explicit instruction:

- **No `ScenarioCompletenessAssessment` exists for the referenced `ScenarioSet`:** `PayoffAssessment.state` cannot be anything other than `INDETERMINATE_INSUFFICIENT_EVIDENCE` — an un-reviewed scenario distribution's stated ranges cannot be trusted as a complete read of the payoff shape, regardless of how favorable they look. This blocks all four non-`BROKEN_OR_UNDERMINED` classes (§4 step 2), matching how `BROKEN_OR_UNDERMINED` alone needs no `ScenarioSet`/`PayoffAssessment` at all.
- **A `ScenarioCompletenessAssessment` exists, with every `OmittedRiskReview` either `applicable=False` or `applicable=True` with an evident, addressed mitigation:** `PayoffAssessment` may proceed normally; no cap.
- **A `ScenarioCompletenessAssessment` exists, but records at least one `OmittedRiskReview` with `applicable=True`** (a material, applicable omitted risk that the completeness layer itself flagged): `PayoffAssessment.state` may still be `FAVORABLE_ASYMMETRY` if the magnitude preconditions hold, **but `VALIDATED_ASYMMETRY` becomes unreachable** for this candidate — the same treatment `SurvivalState = WATCH` already gets (§4 step 4). This is a gate on the ceiling, not a penalty on the floor: `EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE` remain reachable if their own conditions otherwise hold. Rationale: classifying something as the highest-confidence bucket while the system's own completeness layer says the scenario distribution may be missing a material risk would contradict the very evidence the classifier is supposed to be reading.

### 8. Survival / confirmation horizon-alignment invariant — RESOLVED DESIGN (pending approval and implementation)

**The semantic gap, confirmed by inspection, restated precisely.** `SurvivalAssessment`'s `runway_vs_catalyst_status` (via `compute_runway_vs_catalyst`, `research/survival.py`) is computed by comparing `cash_runway_months` against a **caller-supplied, free-standing `catalyst_horizon_months`** on `SurvivalFinancialFacts` — a plain, unsourced float (deliberately exempt from the `source_observation_ids` provenance rule, since it is "an analytical assumption about catalyst timing, not a reported/measured financial fact") with **no reference to any `ScenarioSet`, `Forecast`, or `ExpectedEvent` id at all**. Phase 8's `ConfirmabilityState` (§6) is derived independently from `Forecast`/`ExpectedEvent` records referencing a `scenario_set_id`. Nothing today lets a caller verify these describe the same catalyst — a company could be assessed as surviving comfortably past "catalyst A" (an assumption asserted at survival-assessment time) while the actual confirmation path recorded in Phase 8 concerns an unrelated "event B" months or years later.

**What each existing horizon-like field actually represents (they are not interchangeable):**

| Field | What it represents | Owner |
|---|---|---|
| `SurvivalFinancialFacts.catalyst_horizon_months` | An unsourced analytical *assumption* about how far away "the next major catalyst" is, used only to compare against cash runway. | Phase 5 |
| `SurvivalDimension.ABILITY_TO_REACH_NEXT_MAJOR_CATALYST` | A separate, qualitative (LLM-interpreted) concern-level judgment about the same general question — not itself dated, not cross-checked against `catalyst_horizon_months`. | Phase 5 |
| `ScenarioBranch.horizon_start`/`horizon_end` | When a given bull/base/bear *outcome* is expected to play out — typically the outer bound over which a scenario resolves, not the date of the next confirming data point. | Phase 8 |
| `Forecast.target_date` / `ExpectedEvent.expected_date`/window | The specific date a specific falsifiable question resolves or a specific milestone is expected — the actual dated confirming/disconfirming event. | Phase 8 |
| `ValueOfDelayAssessment.catalyst_window_start`/`_end` | §81.12's *research-timing* catalyst window — whether the window to act on **research itself** is still open, anchored to a `ResearchTimingRecord`. Answers "should we research this now or can it wait," never "when does the business/thesis resolve." | Phase 7 |
| §39 `Thesis.catalysts` | Named in `ENGINE_SPEC.md` §39's own field list as its own, distinct Thesis-level concept — **not yet defined beyond the name**, and explicitly out of scope for Phase 8 per the approved Phase 8/Phase 9 boundary. | Phase 9 (not yet built) |

**No canonical thesis-level horizon exists today**, and none should be invented by Phase 8: §39 already reserves `catalysts` as a future Thesis-level field, and §81.13 explicitly defers the "primary evaluation horizon, expected catalyst window, expected fundamental realization period" to whichever phase assembles the Thesis. Building a parallel canonical horizon inside Phase 8 now would pre-empt that Phase 9 design. The right question for Phase 8 to answer instead is narrower and fully answerable today: **can this specific `SurvivalAssessment`'s catalyst assumption be tied, by reference, to this specific `Forecast`/`ExpectedEvent`, so the two can be deterministically cross-checked?**

**Phase 7's `ValueOfDelayAssessment` is confirmed irrelevant here and must not be repurposed.** Its `catalyst_window_start`/`_end` answers a research-prioritization question (is it worth researching/acting on this now), entirely orthogonal to "will the company still be solvent when the thesis-resolving evidence arrives." The two share a name by coincidence of English, not by shared semantics; reusing it would silently conflate research latency with thesis-resolution timing.

**Whether `ScenarioBranch` horizons belong in this comparison:** only as an optional, non-blocking sanity check, not as the primary comparison. A scenario's `horizon_end` describes when the ultimate *outcome* plays out (often years), while "the next major catalyst" survival needs to reach is typically a much nearer-term specific event *within* that horizon. The primary comparison should be against the specific referenced `Forecast`/`ExpectedEvent`'s own date; a scenario horizon can, optionally, additionally confirm that date isn't absurdly outside the relevant branch's own stated window.

**Proposed minimal contract — solvable with two new opaque reference fields on an existing object, no new domain object required.** Per the codebase's own established layering (later phases import earlier ones' types, never the reverse — Phase 5's `survival.py` must never import anything from `investment_engine.forecasts`/`investment_engine.underwriting`), the reference cannot be a typed `Forecast`/`ExpectedEvent` id field on the Phase 5 side. The existing, already-approved precedent for exactly this situation is Phase 7's `ResearchTimingRecord.subject_kind`/`subject_id` — an opaque string pair naming *what kind* of artifact is referenced and *which one*, resolved by whichever later phase can actually see both sides. This RFC proposes the identical pattern:

```
SurvivalFinancialFacts (Phase 5, research/survival.py) gains:
  catalyst_subject_kind: Optional[str] = None   # e.g. "Forecast", "ExpectedEvent" -- opaque to Phase 5
  catalyst_subject_id: Optional[str] = None     # the specific id, opaque to Phase 5

Invariant: both present or both absent (paired, mirroring source_observation_ids'
pairing discipline); if present, catalyst_horizon_months must also be present
(a reference with nothing to align describes nothing).
```

Phase 5 never resolves this reference itself — it remains as opaque to `survival.py` as `subject_kind`/`subject_id` already are to Phase 7. The actual cross-check is a new, small, deterministic function living on the **Phase 8 side** (wherever the eventual classifier lives, since only Phase 8 code may legitimately import both `research.survival` and `forecasts`/`underwriting` types):

```
CatalystAlignmentState:
  NOT_ESTABLISHED       -- no catalyst_horizon_months, or no catalyst_subject_kind/_id reference
                            -- nothing to check; blocks VALIDATED_ASYMMETRY, is NOT negative evidence
  REFERENCE_UNRESOLVED  -- a reference is present but does not resolve to a real Forecast/ExpectedEvent
                            for the same company_id/security_id -- blocks; also not negative (could be
                            a stale/mistaken reference, not proof of misalignment)
  GROUNDED_CONSISTENT   -- the reference resolves; re-running compute_runway_vs_catalyst using the
                            REAL distance from facts_as_of to the referenced object's own date (in
                            place of the raw catalyst_horizon_months assumption) still yields SUFFICIENT
  GROUNDED_INCONSISTENT -- the reference resolves, but the grounded recomputation yields INSUFFICIENT --
                            a genuine, informative finding that survival and the actual confirming
                            event are misaligned
```

`VALIDATED_ASYMMETRY`'s conjunction (§4/§11) gains a fifth, final conjunct: `CatalystAlignmentState = GROUNDED_CONSISTENT`. No numeric tolerance/threshold is introduced for "how close is close enough" — the check reuses the exact existing `compute_runway_vs_catalyst` comparison (`cash_runway_months >= catalyst_horizon_months`), substituting a grounded, dated distance for the ungrounded assumption, rather than inventing a new comparison rule.

**What this mechanism can and cannot prove.** It can deterministically prove *referential* alignment — that survival's catalyst assumption and a specific Forecast/ExpectedEvent name the same thing and that the runway comparison holds against that object's real date. It **cannot** prove *semantic* relevance — that the referenced `Forecast`/`ExpectedEvent` actually, correctly captures "the next major catalyst" the causal thesis depends on. That remains, as it does everywhere else in this codebase (e.g. `SynthesisFinding`'s citations), an assertion made by whoever constructs the reference, not something an id match can verify. This is an accepted, inherent limit, not a defect unique to this mechanism.

**Deterministic vs. judgment-based, summarized:**

| Deterministic (this mechanism computes it) | Requires analyst/model judgment (not verifiable by this mechanism) |
|---|---|
| Whether `catalyst_subject_kind`/`_id` resolves to a real, existing object | Whether that object is genuinely "the next major catalyst" the causal thesis depends on |
| The calendar distance from `facts_as_of` to the referenced object's own date | Whether `catalyst_horizon_months` itself was a reasonable estimate before grounding |
| Whether the grounded distance still yields `SUFFICIENT` via the existing, unmodified `compute_runway_vs_catalyst` formula | Which of possibly several upcoming events is "the" relevant one to reference, when more than one exists |

This closes the design gap: `VALIDATED_ASYMMETRY` is no longer blocked by an *undefined* mechanism, only by the ordinary fact that the mechanism above is not yet implemented (§H of the sibling taxonomy RFC's own "no production code in a design task" discipline applies equally here) and by the §9 `ValidationState` dependency. Once `catalyst_subject_kind`/`_id` exist on `SurvivalFinancialFacts` and the `CatalystAlignmentState` function is implemented, this conjunct becomes checkable with no further design work.

### 9. External-validation gap and current-state restriction

Confirmed by inspection of `research/validation.py` and re-stated precisely, per the kickoff's five-point instruction:

1. **What Phase 5 can represent today:** per-relationship `validator_credibility`/`domain_relevance`/`diligence_depth`/`economic_exposure`/`reputational_exposure`/`recency` (`AssessmentLevel`: LOW/MEDIUM/HIGH/UNKNOWN), `evidence_directness` (DIRECT/RELAYED/UNKNOWN), `validator_identity_status` (NAMED/UNDISCLOSED), `validator_independence_group` (dedup), `current_status` (ACTIVE/TERMINATED/LAPSED/UNKNOWN), and free-text `relationship_type`/`economic_validation_evidence`. At the assessment-envelope level, `ExternalValidationAssessment.relationship_ids` being empty vs. absent already cleanly distinguishes "assessed, found nothing" from "never assessed" (`validation.py:405-415`) — this is a genuine, already-solved piece of infrastructure this RFC reuses directly.
2. **What §35.2 requires conceptually but Phase 5 cannot represent:** a category/commitment-strength axis distinguishing independent customer/commercial validation, strategic/technical partnership, financing/investor participation, regulatory/third-party certification, and affiliated/conflicted evidence — §35.2's own prose states this ladder in words ("pilot < deployment < signed contract < non-cancellable commitment") but no field captures it.
3. **Can Phase 8 safely consume an existing Phase 5 aggregate without inventing methodology?** For **existence** (any relationship recorded at all) and **zero-vs-nonzero** (did the assessment find anything at all) — **yes**, both are plain, threshold-free facts already exposed. For **strength/quality** (weak vs. meaningful, single- vs. multi-source in the sense that actually matters — independent commercial proof, not merely distinct investors) — **no**, doing so today would require inventing a threshold over `economic_exposure`/`domain_relevance`/`current_status` exactly as Revision 1 did, which the kickoff correctly identified as a new normative rule dressed up as a consequence of "the fields exist."
4. **Marking it blocked:** confirmed. `ValidationState` is restricted, until `docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` (or an equivalent) is approved and implemented, to exactly three threshold-free values: `NOT_ASSESSED`, `ASSESSED_ZERO_RELATIONSHIPS`, `ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH`. The last of these is a genuine "cannot currently distinguish `WEAK` from `MEANINGFUL_*`" state and routes to refusal (§4 step 3), never to a guessed class in either direction.
5. **Separate RFC drafted:** `docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md` (this task; DRAFT, not approved), proposing a `RelationshipCategory` + `CommitmentStrength` closed-enum extension to `ValidatorRelationship`, scoped narrowly (no scoring formula, no sub-categorization beyond what §35.2's own prose already implies).

**Consequence for this RFC:** `EMERGING_VALIDATION`, `UNVALIDATED_OPTIONALITY`, and `VALIDATED_ASYMMETRY` are all **blocked today** insofar as each requires a validation-strength distinction beyond "zero vs. nonzero." Only `LOTTERY_NARRATIVE` (needs `ASSESSED_ZERO_RELATIONSHIPS`, a threshold-free fact) and `BROKEN_OR_UNDERMINED` (needs no validation information at all) are soundly classifiable today. This is a direct, intended consequence of taking "do not invent the threshold here" literally, not an oversight.

### 10. Verified treatment of reverse-DCF sensitivity / `materiality_threshold`

**Verified, and the proposed shortcut is withdrawn.** Reading `assess_identifiability` (`expectations/identifiability.py`) directly:

```python
alternatives = ()
if materiality_threshold is not None and solved_x is not None:
    alternatives = tuple(point for point in sensitivity_ranges if ... > materiality_threshold)
status = UNDERIDENTIFIED if alternatives else PARTIALLY_IDENTIFIED
```

`materiality_threshold is not None` is **not** a stable indicator that sensitivity analysis was actually performed, for two independent reasons: (a) a caller can supply a rich, non-empty `sensitivity_ranges` list *without* a `materiality_threshold`, and the function silently ignores all of it, returning `PARTIALLY_IDENTIFIED` exactly as if no perturbation had ever been examined; (b) even when `materiality_threshold is not None`, `IdentifiabilityAssessment` (the *stored* object) never preserves how many `sensitivity_ranges` were actually examined — only the filtered `materially_different_alternatives` subset survives, so a stored, empty `materially_different_alternatives` is genuinely ambiguous between "many alternatives were tested and none were material" and "the input list itself was empty." This is a **Phase 4 data-completeness gap**, not a Phase 8 problem to solve by inspecting an incidental field.

**Decision:** the classifier's `MispricingState = APPEARS_MISPRICED` derivation is **kept exactly as Revision 1 originally stated it before the proposed strengthening** — `treated_as_meaningful_market_expectation is True` and `potential_mismatch_note` populated — with an explicit documented caveat that whether the underlying `PARTIALLY_IDENTIFIED` reflects genuine robustness-testing is **not verifiable** from currently-stored fields. No sentinel-field shortcut is adopted. A future Phase 4 RFC (not drafted here, and not currently load-bearing since `VALIDATED_ASYMMETRY` is already blocked by §8/§9 regardless) could close this by having `IdentifiabilityAssessment` preserve the count of `sensitivity_ranges` actually examined, independent of `materiality_threshold`.

**The central conclusion is unchanged and reaffirmed:** `VALIDATED_ASYMMETRY` requires `MispricingState = APPEARS_MISPRICED` exactly; `UNDERIDENTIFIED`, `APPEARS_PRICED_IN`, and `NOT_ASSESSED` all block it identically. `EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE` make no mispricing claim at all and are unaffected by this dimension (§2's table).

### 11. Revised decision procedure

See §4 for the full tree. Restated as a flat table for the auditable "every combination maps to exactly one outcome" check, using only states reachable *today* (post-Phase-5-RFC states are shown in brackets for forward reference and are not currently reachable):

| Step reached | Condition | Outcome |
|---|---|---|
| 1 | `SurvivalState = UNKNOWN` | REFUSE |
| 1 | `SurvivalState = FAIL` | `BROKEN_OR_UNDERMINED` |
| 2 | `SurvivalState ∈ {PASS,WATCH}`, no `ScenarioSet`, or `PayoffAssessment = INDETERMINATE` | REFUSE |
| 2 | ...and `PayoffAssessment = SYMMETRIC_OR_UNFAVORABLE` | REFUSE |
| 3 | ...and `PayoffAssessment = FAVORABLE_ASYMMETRY`, `ValidationState = NOT_ASSESSED` | REFUSE |
| 3 | ...and `ValidationState = ASSESSED_ZERO_RELATIONSHIPS` | `LOTTERY_NARRATIVE` |
| 3 | ...and `ValidationState = ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH` | REFUSE (blocked, §9) |
| 4 (not yet reachable) | [`ValidationState = WEAK`] | [`UNVALIDATED_OPTIONALITY`] |
| 4 (not yet reachable) | [`ValidationState ∈ {SINGLE,MULTI}`, full `VALIDATED_ASYMMETRY` conjunction incl. `CatalystAlignmentState = GROUNDED_CONSISTENT`, §8] | [`VALIDATED_ASYMMETRY`] |
| 4 (not yet reachable) | [`ValidationState ∈ {SINGLE,MULTI}`, conjunction not fully met] | [`EMERGING_VALIDATION`] |

Every row is reached by exactly one path through the tree in §4 (each step either terminates or narrows the remaining state space disjointly), so totality and mutual exclusivity hold by construction, not by an unstated ordering convention — this directly closes the ordering-dependency finding from the adversarial review.

### 12. Boundary-case examples, including every epistemically incomplete case

| # | SurvivalState | ScenarioSet/Completeness | ValidationState | MispricingState | Confirmability | Result | Category |
|---|---|---|---|---|---|---|---|
| 1 | `UNKNOWN` | (anything) | (anything) | (anything) | (anything) | REFUSE | Blocks entirely — survival itself unassessed |
| 2 | `FAIL` | none referenced at all | `NOT_ASSESSED` | `NOT_ASSESSED` | none | `BROKEN_OR_UNDERMINED` | Actual negative evidence — needs nothing else |
| 3 | `PASS` | `ScenarioSet` exists, no `ScenarioCompletenessAssessment` | `ASSESSED_ZERO_RELATIONSHIPS` | `APPEARS_MISPRICED` | recorded | REFUSE | Blocks — `PayoffAssessment` cannot be established without a completeness review (§7), regardless of how favorable the raw ranges look |
| 4 | `PASS` | all 3 branches have `valuation_range`; completeness reviewed, no applicable omitted risk | `NOT_ASSESSED` | `APPEARS_MISPRICED` | recorded | REFUSE | Blocks — validation genuinely never assessed; not "insufficient," just unknown |
| 5 | `PASS` | same as #4 | `ASSESSED_ZERO_RELATIONSHIPS` | `APPEARS_MISPRICED` | recorded | `LOTTERY_NARRATIVE` | Actual negative evidence — validation was checked and found to be zero |
| 6 | `PASS` | same as #4 | `ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH` | `APPEARS_MISPRICED` | recorded | REFUSE | Blocked, not negative — relationships exist, strength cannot be determined today (§9); NOT the same as "weak" |
| 7 | `WATCH` | same as #4 | `ASSESSED_ZERO_RELATIONSHIPS` | `APPEARS_MISPRICED` | recorded | `LOTTERY_NARRATIVE` | `WATCH` (not `FAIL`) does not block the lower classes — only `VALIDATED_ASYMMETRY`'s exact-`PASS` requirement is affected, and that class is unreachable here anyway (blocked by #9's validation gap) |
| 8 | `PASS` | only 2 of 3 branches have `valuation_range` | `ASSESSED_ZERO_RELATIONSHIPS` | `APPEARS_MISPRICED` | recorded | REFUSE | `PayoffAssessment = INDETERMINATE` — magnitude comparison requires all three branches, never defaulted to unfavorable |
| 9 | `PASS` | completeness exists, one `OmittedRiskReview.applicable=True` unaddressed | `ASSESSED_ZERO_RELATIONSHIPS` | `APPEARS_MISPRICED` | recorded | `LOTTERY_NARRATIVE` | The completeness gate only caps `VALIDATED_ASYMMETRY` (§7); it does not block `LOTTERY_NARRATIVE` here since that class was already the outcome |
| 10 | `PASS` | same as #4 | `ASSESSED_ZERO_RELATIONSHIPS` | `NOT_ASSESSED` | none recorded | `LOTTERY_NARRATIVE` | Mispricing and confirmability are irrelevant to `LOTTERY_NARRATIVE`'s own asserted facts (§2) — never required, never checked |
| 11 | `PASS` | `PayoffAssessment = SYMMETRIC_OR_UNFAVORABLE` (fully evidenced, just not asymmetric) | `MEANINGFUL_MULTI_SOURCE` (hypothetical, post-Phase-5-RFC) | `APPEARS_MISPRICED` | recorded | REFUSE | Taxonomy inapplicable — a well-validated, fairly-priced, non-asymmetric business is out of scope for all five classes |
| 12 (hypothetical, post-Phase-5-RFC) | `PASS` | favorable, completeness clean | `MEANINGFUL_MULTI_SOURCE` | `UNDERIDENTIFIED` | recorded | `EMERGING_VALIDATION` | `VALIDATED_ASYMMETRY` blocked by mispricing not being affirmatively established — real validation preserved as a fact, top bucket withheld |
| 13 (hypothetical, post-§9-implementation and post-§8-implementation) | `PASS` | favorable, completeness clean | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | recorded, `CatalystAlignmentState = GROUNDED_CONSISTENT` | `VALIDATED_ASYMMETRY` | Every one of the five asserted facts is established |

Rows 3, 4, 6, and 8 are the four canonical "epistemically incomplete" patterns the kickoff specifically asked to be distinguished (see §14 for the crisp classification of each).

---

## Alternative explanations / risks

- **Retained from Revision 1, still valid:** a numeric expected-value formula for `PayoffAssessment` was considered and rejected (§36's "use ranges, not false precision"; would also be an unapproved scoring formula). Collapsing validation-strength states was considered and rejected for the same reason as before (erases a real distinction).
- **New risk: the current-state restriction (§9) makes the classifier unable to emit `EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`VALIDATED_ASYMMETRY` for any candidate until the Phase 5 RFC lands**, which will look, operationally, like the classifier "doesn't work" for most real candidates that have *some* recorded validator relationships (the common case). This is treated as an accepted, deliberate cost, not a defect — the alternative (inventing the threshold now) is exactly what this revision was tasked with not doing.
- **New risk: `ScenarioCompletenessAssessment`'s gating role (§7) could become a rubber-stamp** if a completeness review is trivially satisfied (e.g., a caller reviews only categories they know are inapplicable). This RFC does not add new economic methodology to prevent that — it is a pre-existing property of `ScenarioCompletenessAssessment`'s own design (already flagged in the Phase 8 checkpoint), inherited here, not introduced by this RFC.
- **New risk: `ConfirmabilityState`'s reduced, existence-only semantics (§6) may under-detect genuinely well-confirmable theses** whose recorded forecast/event happens to fall outside whatever future horizon check is eventually built. This is an accepted conservative bias, consistent with the kickoff's own stated priority ("optimize for making it difficult... to confidently label something asymmetric").
- **This RFC does not, and should not, optimize for producing more `VALIDATED_ASYMMETRY` outcomes** — if anything, this revision makes the top three classes *harder* to reach than Revision 1 did, which is the intended direction of travel.

### Open sub-questions (not resolved by this RFC; flagged for reviewer decision)

1. Whether `ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH` combined with `current_status` being `TERMINATED`/`LAPSED` for *every* referenced relationship (a threshold-free, purely categorical fact) should be allowed to support `UNVALIDATED_OPTIONALITY` even before the Phase 5 RFC lands. Not adopted here to keep this revision's scope tight, but flagged as a plausible, low-risk future refinement that doesn't require the blocked taxonomy.
2. Whether `ScenarioCompletenessAssessment`'s gating role (§7) should also apply, with equal force, to `EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE`, or only to `VALIDATED_ASYMMETRY` as proposed. This revision applies it only to the top bucket, on the theory that a merely-favorable-but-possibly-incomplete payoff read is still informative enough for the lower-confidence classes; a reviewer may disagree.
3. **RESOLVED, this revision:** the horizon-alignment mechanism is now specified (§8) — `catalyst_subject_kind`/`catalyst_subject_id` on `SurvivalFinancialFacts`, plus a Phase 8-side `CatalystAlignmentState` function. What remains open is only implementation (not yet built — no production code was written specifying this design) and the specific placement of the alignment function (this note recommends it live alongside the eventual classifier, not inside `research/survival.py`, to respect the existing phase-layering direction — not otherwise decided here).
4. Whether a canonical, Phase-9-owned thesis-level horizon (once it exists) should retroactively enable the within/beyond-horizon `ConfirmabilityState` split this revision declines to build now, and whether it should also let `CatalystAlignmentState` (§8) compare against a canonical thesis horizon instead of a single referenced `Forecast`/`ExpectedEvent`.
5. Whether `CatalystAlignmentState = GROUNDED_INCONSISTENT` (§8) should have a consequence beyond blocking `VALIDATED_ASYMMETRY` — e.g., whether a confirmed survival/catalyst mismatch is itself informative enough to feed into a future `BROKEN_OR_UNDERMINED`-adjacent reading. Not adopted here; §8 only specifies that it blocks the top bucket.

## Historical cases affected

None yet — no `ValidatedAsymmetryAssessment` has ever been produced.

## Expected benefit

A decision procedure that can only assert what the evidence, as currently representable, actually supports — closing the specific failure mode ("confidently labeling something asymmetric when the evidence does not justify it") the adversarial review was commissioned to find, at the cost of being usable for fewer classes today than Revision 1 claimed to support.

## Potential failure mode

- Operational: very few candidates will receive any classification at all until the §9 classifier-side wiring and the §8 `CatalystAlignmentState` mechanism are actually implemented. This should be treated as evidence the architecture is being honest about its current limits, not as evidence the classifier is broken.
- The per-class evidentiary table (§2) is itself a proposed reading of §35.3's prose, not a mechanically-derived one — a reviewer could reasonably require additional facts for `EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE` beyond what's listed (e.g., requiring `MispricingState` to be at least `NOT_ASSESSED`-and-not-actively-contradicted for `LOTTERY_NARRATIVE`). This revision deliberately keeps each class's bar to only the facts its own definition text asserts, to avoid smuggling in additional, unstated requirements.

## Simple baseline comparison

Unchanged from Revision 1: a single weighted/multiplied composite score is explicitly forbidden by §35.3 itself; there is no simpler *structured* alternative than the gate/tree procedure above, and "an arbitrary caller-supplied enum" remains explicitly forbidden by the Phase 8 kickoff.

## Validation results

Unchanged three-stage distinction from Revision 1 (design approval now; implementation verification once built; empirical validation no earlier than Phase 11). No empirical results exist.

## Hidden-test result

Not yet run.

## Decision

**PENDING — not yet approved.** This revision replaces Revision 1's decision procedure. It is explicitly narrower in what it can classify today: only `BROKEN_OR_UNDERMINED` and `LOTTERY_NARRATIVE` are soundly implementable without further work; `EMERGING_VALIDATION` and `UNVALIDATED_OPTIONALITY` are blocked on the (now-approved, now-implemented at the schema level) external-validation taxonomy's classifier-side wiring (§9); `VALIDATED_ASYMMETRY` is additionally blocked on the `CatalystAlignmentState` mechanism (§8), whose **design is now resolved by this revision** but which is not yet implemented (`catalyst_subject_kind`/`catalyst_subject_id` do not yet exist on `SurvivalFinancialFacts`, and no alignment function has been written). No `ValidatedAsymmetryAssessment` schema, repository, or classifier function has been implemented; `docs/ENGINE_SPEC.md` §35.3 remains unchanged. Implementation should not proceed until this RFC and its §8 design are approved and the necessary schema/function additions exist — implementation may then proceed incrementally, since `BROKEN_OR_UNDERMINED`/`LOTTERY_NARRATIVE` do not depend on either blocker and could, in principle, be implemented and reviewed as their own first slice once this RFC itself is approved.
