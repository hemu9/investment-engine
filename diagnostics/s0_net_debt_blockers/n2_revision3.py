"""S0 data-blocker investigation, part L: N2 Revision 3, after the owner's review of Revision 2 (2026-10-12).
APPENDED: parts J (`n2_component_variants.*`) and K (`n2_revision2.*`), and every earlier output, are read only and
never rewritten. Proposal: docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md, Revision 3.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_revision3.py

Read-only. Nothing is persisted and no production module is edited. **Everything labelled REFERENCE MODEL is
the UNIMPLEMENTED, UNAPPROVED N2 proposal.**

**The four gaps the owner reproduced in Revision 2.** Each is reproduced here first with part K's model exactly
as pinned at `34c26c9` (control L1 checks part K's source against that commit):
1. **Decimal arithmetic rounded.** Part K summed `decimal.Decimal` values in the ambient 28-digit context, so
   1E28 + 1 "agreed" with 1E28. Candidate subtraction had the same exposure.
2. **Exactly equal candidates still conflicted.** Revision 2 kept the engine's float conflict detection for
   NET_DEBT candidates, so exact 0.3 and exact 0.3 conflicted as 0.30000000000000004 and 0.3.
3. **Candidate-level UNESTABLISHED was ignored.** Part K's `model_condition` relabelled only NOT_COMPARABLE and
   exact DIFFERENT outcomes. A float-only candidate beside an exact one whose float coincides still resolved.
4. **The cash matrix assumed total incompatibility.** A USD combined total that reconciles, with same-concept
   cash in EUR, only added a note, so the evaluation stayed SOLVED.

**Revision 3 REFERENCE MODEL:**
- **Exact arithmetic.** Every exact sum and difference is a `fractions.Fraction` built from the recorded
  canonical decimals. It is exact and independent of any `decimal` context. Valuation arithmetic stays the
  engine's float.
- **One resolution path.** `resolve_net_debt_r3` replaces the relabelling. It transcribes the production
  `_resolve_net_debt`, comparing candidates with the matrix in both directions and applying UNESTABLISHED at
  candidate level, under the RFC §3.14 precedence. Where no compared evidence carries a recorded unit or exact
  decimal, it **delegates to the unmodified production resolver**.
- **Cash.** Same-concept cash in an incompatible recorded unit, in a filing whose combined total is compared,
  is never a value conflict. Policy A (proposed; a further policy change) makes it an insufficiency. Policy B
  keeps Revision 2's note only. Both are measured.

**Controls** (any failure stops the run):
- **L1.** Part K's source equals `34c26c9`'s, so the reproductions run the pinned model.
- **L2.** The Revision 3 producer differs from part K's only in arithmetic. Its stores equal part K's
  Revision 2 stores on every real-data store, where no decimal needs more than float precision.
- **L3.** On stores with no chunk-bound instant, the Revision 3 resolver reproduces production row for row
  (status, net-debt condition, value, evidence and notes).
- **L4.** The Revision 3 exact outcomes are identical under ambient decimal precisions 5, 28 and 200.
- **L5.** Inputs are hash-verified (parts H and K), and part K's controls are rechecked on its own output.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import decimal
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "n2_revision3.json"
PINNED_K = "34c26c9"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")


def _load(name: str, file: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


K = _load("s0_net_debt_n2_revision2", "n2_revision2.py")  # part K, read only
J = K.J
H = K.H


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# =============================================================================================================
# REFERENCE MODEL (Revision 3): exact arithmetic, independent of any decimal context (RFC §3.12)
# =============================================================================================================

def num_of_r3(observation, chunks):
    """A reported quantity with its exact value as a Fraction of the recorded canonical decimal."""
    if observation.source_chunk_id is not None:
        verified = J.verify_variant(observation, chunks)
        if not isinstance(verified, str):
            return K.Num(Fraction(decimal.Decimal(verified.decimal)), observation.reported_value, verified.unit)
    return K.Num(None, observation.reported_value, None)


def total_r3(nums):
    nums = list(nums)
    value = sum(n.value for n in nums)  # valuation arithmetic: the engine's float sum, in member order
    exact = sum((n.exact for n in nums), Fraction(0)) if all(n.exact is not None for n in nums) else None
    units = {n.unit for n in nums}
    unit = next(iter(units)) if len(units) == 1 and None not in units else None
    return K.Num(exact, value, unit)


def _exact_of_float(value) -> Optional[Fraction]:
    try:
        return Fraction(value)
    except (TypeError, ValueError, OverflowError):
        return None


def compare_r3(a, b) -> str:
    if a.unit is not None and b.unit is not None and a.unit != b.unit:
        return K.NOT_COMPARABLE
    if a.exact is not None and b.exact is not None:
        return K.EQUAL if a.exact == b.exact else K.DIFFERENT
    if a.value != b.value:
        return K.DIFFERENT
    if a.exact is None and b.exact is None:
        return K.EQUAL_AT_FLOAT_PRECISION
    known, float_only = (a.exact, b.value) if a.exact is not None else (b.exact, a.value)
    return K.EQUAL_AT_FLOAT_PRECISION if _exact_of_float(float_only) == known else K.UNESTABLISHED


@contextlib.contextmanager
def r3_arithmetic():
    """Runs part K's producer and C1 overlay with Revision 3's exact arithmetic: their module-level `num_of`,
    `total` and `compare` are rebound for the duration, and restored after. Part K's file is never edited."""
    saved = K.num_of, K.total, K.compare
    K.num_of, K.total, K.compare = num_of_r3, total_r3, compare_r3
    try:
        yield
    finally:
        K.num_of, K.total, K.compare = saved


# =============================================================================================================
# REFERENCE MODEL (Revision 3): the guard and the coherent net-debt resolution path (RFC §3.13, §3.14)
# =============================================================================================================

class ModelReason:
    """A proposed reason that does not exist in production. It carries `.value` as `_ResolutionReason` does. It is
    never a conflict reason, so the engine reports it as INSUFFICIENT_EVIDENCE."""

    def __init__(self, value: str) -> None:
        self.value = value

    def __repr__(self) -> str:
        return f"ModelReason({self.value!r})"


@dataclasses.dataclass
class GuardR3:
    cash_conflicts: list
    unreconciled: list          # DIFFERENT combined totals (approved UNRECONCILED_COMBINED_DEBT_TOTAL)
    not_comparable_totals: list  # combined totals in a different recorded unit
    unestablished: list         # totals or cash whose exact comparison is unestablished
    cash_not_comparable: list   # same-concept cash in a different recorded unit (policy A: an insufficiency)
    notes: list
    recorded: bool              # any compared quantity carries a recorded unit or exact decimal


def candidate_parts(view, candidate, chunks):
    from investment_engine.point_in_time.net_debt_components import CASH_PRIORITY, DEBT_COMPONENT_IDS
    inputs = [view.get(i) for i in candidate.observation.derivation.input_observation_ids]
    debt = total_r3(num_of_r3(i, chunks) for i in inputs if i.metric_id in DEBT_COMPONENT_IDS)
    cash = next(num_of_r3(i, chunks) for i in inputs if i.metric_id in CASH_PRIORITY)
    return debt, cash


def guard_r3(view, validated, chunks, cash_policy: str) -> GuardR3:
    from investment_engine.point_in_time.metrics import MetricValueCategory
    from investment_engine.point_in_time.net_debt_components import CASH_PRIORITY, DEBT_TOTAL_LONGTERM_AND_SHORTTERM
    g = GuardR3([], [], [], [], [], [], False)
    if not validated:
        return g
    combined_all = [o for o in view.visible(DEBT_TOTAL_LONGTERM_AND_SHORTTERM) if o.category is MetricValueCategory.FACT]
    combined = [o for o in combined_all if view.eligible(o)]
    notes = []
    if len(combined) != len(combined_all):
        notes.append("ineligible combined-total evidence is present and is not used by the guard")
    units_recorded_for_equality = True
    for total_obs in combined:
        t = num_of_r3(total_obs, chunks)
        for candidate in validated:
            debt, cash_used = candidate_parts(view, candidate, chunks)
            g.recorded = g.recorded or any(n.exact is not None or n.unit is not None for n in (t, debt, cash_used))
            if t.unit is None or debt.unit is None:
                units_recorded_for_equality = False
            result = compare_r3(t, debt)
            target = {K.DIFFERENT: g.unreconciled, K.NOT_COMPARABLE: g.not_comparable_totals,
                      K.UNESTABLISHED: g.unestablished}.get(result)
            if target is not None and total_obs not in target:
                target.append(total_obs)
            for cash in view.visible(candidate.cash_metric):
                if view.eligible(cash) and cash.source_id == total_obs.source_id:
                    c = num_of_r3(cash, chunks)
                    g.recorded = g.recorded or c.exact is not None or c.unit is not None
                    cash_result = compare_r3(c, cash_used)
                    if cash_result == K.DIFFERENT:
                        g.cash_conflicts.append((cash, total_obs, candidate))
                    elif cash_result == K.NOT_COMPARABLE:
                        g.cash_not_comparable.append((cash, total_obs, candidate))
                    elif cash_result == K.UNESTABLISHED and cash not in g.unestablished:
                        g.unestablished.append(cash)
            other_cash = [m for m in CASH_PRIORITY if m != candidate.cash_metric]
            if any(view.eligible(x) and x.source_id == total_obs.source_id for m in other_cash for x in view.visible(m)):
                notes.append("a combined-total filing reports cash under a different cash concept, which is not compared")
    if g.not_comparable_totals:
        notes.append("COMBINED_TOTAL_NOT_COMPARABLE: " + ", ".join(o.observation_id for o in g.not_comparable_totals)
                     + " carry a recorded unit different from the validated debt sum's; neither agreement nor a value "
                       "difference")
    if g.unestablished:
        notes.append("EXACT_COMPARISON_UNESTABLISHED: " + ", ".join(o.observation_id for o in g.unestablished)
                     + " coincide with the validated figure only as floats")
    if g.cash_not_comparable:
        notes.append("COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE: " + ", ".join(
            f"{cash.observation_id} (filing of {total.observation_id})" for cash, total, _c in g.cash_not_comparable)
                     + " report the candidate's cash concept in a different recorded unit; never a value conflict"
                     + ("" if cash_policy == "A" else " (noted only: policy B)"))
    if combined and not (g.unreconciled or g.not_comparable_totals or g.unestablished):
        notes.append("visible combined total(s) equal the validated debt sum: numerical equality only "
                     + ("in one recorded unit (scope and independence unknown)" if units_recorded_for_equality
                        else "(scope, unit and independence unknown)") + "; not corroboration")
    g.notes = sorted(set(notes))
    return g


def candidate_num(candidate, view, chunks):
    """Exact amounts and units come only from validated provenance: an in-scope candidate that passed C1, whose
    every input is a verified variant. Comparison-only, retained-invalid and out-of-scope candidates are float-only
    with an unrecorded unit, exactly as the engine sees them today."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.net_debt_components import CASH_PRIORITY, DEBT_COMPONENT_IDS
    value = candidate.observation.reported_value
    if candidate.role is not rd._NetDebtRole.VALIDATED:
        return K.Num(None, value, None)
    inputs = [view.get(i) for i in candidate.observation.derivation.input_observation_ids]
    nums = [num_of_r3(i, chunks) for i in inputs]
    if any(n.exact is None for n in nums):
        return K.Num(None, value, None)
    debt = total_r3(n for n, i in zip(nums, inputs) if i.metric_id in DEBT_COMPONENT_IDS)
    cash = [n for n, i in zip(nums, inputs) if i.metric_id in CASH_PRIORITY][0]
    units = {debt.unit, cash.unit}
    unit = next(iter(units)) if len(units) == 1 and None not in units else None
    return K.Num(debt.exact - cash.exact, value, unit)


def resolve_net_debt_r3(metric_observations, documents, metric_id, company_id, as_of, period_end, *, chunks,
                        cash_policy, original):
    """REFERENCE MODEL. A transcription of production `_resolve_net_debt` with Revision 3's comparisons and
    precedence (RFC §3.14). It delegates to `original` (the unmodified production resolver) whenever no candidate
    and no guard comparison involves a recorded unit or exact decimal."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.net_debt_components import is_finite_number
    facts = rd._visible_facts(metric_observations, metric_id, company_id, as_of, rd._NET_DEBT_CATEGORIES)
    if not facts:
        return original(metric_observations, documents, metric_id, company_id, as_of, period_end)
    if period_end is None:
        period = max(o.effective_at for o in facts)
        period_phrase, value_phrase = "the latest period", "latest value"
    else:
        period = period_end
        if not any(o.effective_at == period for o in facts):
            return original(metric_observations, documents, metric_id, company_id, as_of, period_end)
        period_phrase = f"the snapshot period-end {period.date().isoformat()}"
        value_phrase = f"value for the snapshot period-end {period.date().isoformat()}"
    group = [o for o in facts if o.effective_at == period]
    view = rd._NetDebtView(metric_observations, documents, company_id, as_of, period)
    candidates = [rd._classify_net_debt_candidate(o, view) for o in group]
    validated = [c for c in candidates if c.role is rd._NetDebtRole.VALIDATED]
    comparison_only = [c for c in candidates if c.role is rd._NetDebtRole.COMPARISON_ONLY]
    retained = [c for c in candidates if c.role is rd._NetDebtRole.RETAINED_INVALID]
    permitted = [c.observation for c in candidates if c.role is not rd._NetDebtRole.COMPARISON_ONLY]
    nums = [candidate_num(c, view, chunks) for c in candidates]
    guard = guard_r3(view, validated, chunks, cash_policy)
    if not guard.recorded and all(n.exact is None and n.unit is None for n in nums):
        return original(metric_observations, documents, metric_id, company_id, as_of, period_end)

    pairs = [compare_r3(a, b) for i, a in enumerate(nums) for b in nums[i + 1:]]
    value_conflict = K.DIFFERENT in pairs
    candidates_not_comparable = K.NOT_COMPARABLE in pairs
    candidates_unestablished = K.UNESTABLISHED in pairs
    guard_insufficient = bool(guard.unreconciled or guard.not_comparable_totals or guard.unestablished
                              or (cash_policy == "A" and guard.cash_not_comparable))
    details = rd._net_debt_details(comparison_only, retained, guard.cash_conflicts, guard.unreconciled, validated, guard.notes)
    category_names = "/".join(sorted(c.value for c in rd._NET_DEBT_CATEGORIES))
    group_ids = tuple(sorted(o.observation_id for o in group))

    if not (comparison_only or retained or guard.cash_conflicts or guard_insufficient or candidates_not_comparable
            or candidates_unestablished):
        # The production fast path (`_resolve_group`), with the matrix in place of float `_values_conflict`.
        if value_conflict:
            return rd._NetDebtResolution(
                None, rd._ResolutionReason.VALUE_CONFLICT,
                f"independent {category_names} observations for metric_id={metric_id!r} disagree for {period_phrase}",
                group_ids, evidence_note=details)
        representative = sorted(group, key=lambda o: o.observation_id)[0]
        if not is_finite_number(representative.reported_value):
            return rd._NetDebtResolution(None, rd._ResolutionReason.NON_NUMERIC,
                                         f"metric_id={metric_id!r}'s {value_phrase} is not a finite number", group_ids,
                                         evidence_note=details)
        return rd._NetDebtResolution(representative, None, "", group_ids, evidence_note=details)

    guard_ids = ({o.observation_id for o in guard.unreconciled + guard.not_comparable_totals + guard.unestablished}
                 | {x.observation_id for triple in guard.cash_conflicts + guard.cash_not_comparable for x in triple[:2]})
    all_ids = tuple(sorted(set(group_ids) | guard_ids))
    comparison_only_ids = tuple(sorted(c.observation.observation_id for c in comparison_only))
    suffix = f"; {details}" if details else ""

    def blocked(reason, text):
        return rd._NetDebtResolution(None, reason, f"{text}{suffix} [{reason.value}]", all_ids,
                                     comparison_only_ids=comparison_only_ids, evidence_note=details,
                                     note_carries_evidence=True)

    if value_conflict:
        return blocked(rd._ResolutionReason.VALUE_CONFLICT,
                       f"independent {category_names} observations for metric_id={metric_id!r} disagree for "
                       f"{period_phrase}, including claims that consumer validation excluded from supplying the value")
    if guard.cash_conflicts:
        return blocked(rd._ResolutionReason.CASH_VALUE_CONFLICT,
                       f"a filing that reports a combined debt total for {period_phrase} reports cash under the same "
                       "concept as the validated net-debt candidate with a different value")
    if candidates_not_comparable:
        return blocked(ModelReason("NET_DEBT_CANDIDATES_NOT_COMPARABLE"),
                       f"visible {category_names} candidates for {period_phrase} carry different recorded units; they "
                       "are neither in agreement nor in conflict, and no unit is converted or preferred")
    if candidates_unestablished:
        return blocked(ModelReason("NET_DEBT_EXACT_COMPARISON_UNESTABLISHED"),
                       f"visible {category_names} candidates for {period_phrase} coincide only as floats while a "
                       "recorded exact amount cannot be compared exactly with a float-only candidate")
    if not permitted:
        return blocked(rd._ResolutionReason.NET_DEBT_NOT_REVALIDATED,
                       f"every visible {category_names} observation for metric_id={metric_id!r} at {period_phrase} "
                       "failed consumer validation, so none may supply the value and no other period is substituted")
    representative = sorted(permitted, key=lambda o: o.observation_id)[0]
    if not is_finite_number(representative.reported_value):
        return blocked(rd._ResolutionReason.NON_NUMERIC, f"metric_id={metric_id!r}'s {value_phrase} is not a finite number")
    if guard.unreconciled:
        return blocked(rd._ResolutionReason.UNRECONCILED_COMBINED_DEBT_TOTAL,
                       f"a visible combined debt total for {period_phrase} is not reconciled with the validated net-debt basis")
    if guard.not_comparable_totals:
        return blocked(ModelReason("COMBINED_TOTAL_NOT_COMPARABLE"),
                       f"a visible combined debt total for {period_phrase} carries a recorded unit different from the "
                       "validated net-debt basis, so reconciliation cannot be established")
    if guard.unestablished:
        return blocked(ModelReason("EXACT_COMPARISON_UNESTABLISHED"),
                       f"a visible combined-total figure for {period_phrase} coincides with the validated basis only as floats")
    if cash_policy == "A" and guard.cash_not_comparable:
        return blocked(ModelReason("COMBINED_TOTAL_FILING_CASH_NOT_COMPARABLE"),
                       f"a filing that reports a combined debt total for {period_phrase} reports the candidate's cash "
                       "concept in a different recorded unit, so the cash check cannot be performed")
    return rd._NetDebtResolution(representative, None, "", all_ids, comparison_only_ids=comparison_only_ids,
                                 evidence_note=details)


@contextlib.contextmanager
def r3_consumer(chunks, cash_policy: str = "A"):
    """Part K's C1 overlay (eligibility and C1 numeric steps) with Revision 3's arithmetic, the PRODUCTION guard
    restored (Revision 3 calls its own guard from its resolver), and the Revision 3 resolver in place of
    `_resolve_net_debt` for the duration."""
    from investment_engine.expectations import reverse_dcf as rd
    production_guard, production_resolver = rd._net_debt_guard, rd._resolve_net_debt
    with r3_arithmetic(), K.n2_r2_consumer(chunks, {}):
        rd._net_debt_guard = production_guard

        def resolver(metric_observations, documents, metric_id, company_id, as_of, period_end):
            return resolve_net_debt_r3(metric_observations, documents, metric_id, company_id, as_of, period_end,
                                       chunks=chunks, cash_policy=cash_policy, original=production_resolver)
        rd._resolve_net_debt = resolver
        try:
            yield
        finally:
            rd._resolve_net_debt = production_resolver


# =============================================================================================================
# Synthetic harness and cases (SYNTHETIC fixtures; not market evidence)
# =============================================================================================================

ACC1, ACC2, ACC3 = J.SYN_ACCN, J.SYN_OTHER_ACCN, "0009999-26-000003"
J.SYN_ACCEPTED.setdefault(ACC3, dt.datetime(2026, 6, 1, 21, tzinfo=dt.timezone.utc))
T = J.T


def r3_ingest(store, *, recorded_at, spec, accn):
    with r3_arithmetic():
        return K.ingest(store, policy="N2_R2", company_id=J.SYN_COMPANY, cik=J.SYN_CIK, responses=K.responses(spec, accn),
                        accepted=J.SYN_ACCEPTED, recorded_at=recorded_at, run_id=f"L-{recorded_at:%m%d}")


def add_manual_fact(store, observation_id, metric_id, value, public_at, recorded_at):
    from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory
    store[2].add(MetricObservation(
        observation_id=observation_id, metric_id=metric_id, company_id=J.SYN_COMPANY, category=MetricValueCategory.FACT,
        reported_value=value, effective_at=J.SYN_E, publicly_available_at=public_at, ingested_at=recorded_at,
        recorded_at=recorded_at, source_id="MANUAL-SYN"))


def evaluate_with(model: str, engine, store, as_of) -> dict:
    """model: 'K' (part K's Revision 2 overlay and relabelling, as pinned), 'R3A' / 'R3B' (Revision 3, cash policy)."""
    from investment_engine.expectations import reverse_dcf as rd
    docs, chunks, metrics, _i = store
    if model == "K":
        row = K.evaluate(engine, store, as_of, "N2_R2")
        return {"status": row["model_status"], "net_debt": row["model_net_debt"]["condition"],
                "value": row["model_net_debt"]["value"], "engine_status_under_overlay": row["engine_status"]}
    with r3_consumer(chunks, cash_policy=model[-1]):
        gap = engine.evaluate(company_id=J.SYN_COMPANY, security_id="SYN-SEC", as_of=as_of, assumptions=H._assumptions())
        resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", J.SYN_COMPANY, as_of, J.SYN_E)
    reason = resolution.reason.value if resolution.reason else None
    return {"status": gap.gap_status.value, "net_debt": K._condition(reason),
            "value": H._value(resolution.observation.reported_value) if resolution.observation else None,
            "representative": resolution.observation.observation_id if resolution.observation else None,
            "evidence": sorted(J.descriptor(store, i) for i in gap.evidence), "notes": gap.uncertainty.notes or ""}


def run_case_l(case: dict, model: str) -> dict:
    """Ingestion with the producer matching the model (part K's for 'K'; Revision 3's otherwise); evaluations and
    reads; immutability of earlier observations and stored evaluations checked after every step."""
    store, engine, gaps = J._syn_store()
    metrics = store[2]
    steps, violations, snap_obs, snap_gaps = [], [], {}, {}
    for step in case["steps"]:
        kind = step[0]
        if kind == "ingest":
            recorded_at, spec = step[1], step[2]
            accn = (step[3] if len(step) > 3 else None) or ACC1
            override = step[4] if len(step) > 4 else None
            if override is not None:
                # A step pinned to another producer (PRODUCTION for a legacy store, N2_R1 for Revision 1), as in part K.
                written, skipped, _c = K.ingest(store, policy=override, company_id=J.SYN_COMPANY, cik=J.SYN_CIK,
                                                responses=K.responses(spec, accn), accepted=J.SYN_ACCEPTED,
                                                recorded_at=recorded_at, run_id=f"L-{recorded_at:%m%d}")
            elif model == "K":
                written, skipped, _c = K.ingest(store, policy="N2_R2", company_id=J.SYN_COMPANY, cik=J.SYN_CIK,
                                                responses=K.responses(spec, accn), accepted=J.SYN_ACCEPTED,
                                                recorded_at=recorded_at, run_id=f"L-{recorded_at:%m%d}")
            else:
                written, skipped, _c = r3_ingest(store, recorded_at=recorded_at, spec=spec, accn=accn)
            steps.append({"ingest": recorded_at.isoformat(), "accession": accn,
                          "written": sorted(f"{o.metric_id}={o.reported_value!r}" for o in written),
                          "skips": [s for s in skipped if s.startswith("NET_DEBT")]})
        elif kind == "manual_fact":
            _k, oid, metric_id, value, public_at, recorded_at = step
            add_manual_fact(store, oid, metric_id, value, public_at, recorded_at)
            steps.append({"manual_fact": oid, "metric": metric_id, "value": value})
        elif kind == "evaluate":
            steps.append({"evaluate": {"as_of": step[1].isoformat(), **evaluate_with(model, engine, store, step[1])}})
        elif kind == "operational_read":
            steps.append({"operational_read": step[1].isoformat(), "NET_DEBT": sorted(
                repr(o.reported_value) for o in metrics.operational_replay_as_of_at_period("NET_DEBT", J.SYN_COMPANY, step[1],
                                                                                          effective_at=J.SYN_E))})
        for oid, fp in snap_obs.items():
            current = metrics.get(oid)
            if current is None or H._fingerprint(H._observation_record(current)) != fp:
                violations.append(f"observation {oid} changed")
        for gid, fp in snap_gaps.items():
            if gaps.get(gid) is None or J._gap_fingerprint(gaps.get(gid)) != fp:
                violations.append(f"evaluation {gid} changed")
        snap_obs = {o.observation_id: H._fingerprint(H._observation_record(o)) for o in metrics._by_id.values()}
        snap_gaps = {g.expectations_gap_id: J._gap_fingerprint(g) for g in gaps.for_security("SYN-SEC")}
    return {"steps": steps, "immutability_violations": violations}


def cases() -> dict:
    r1, r2, r3 = T(2026, 9, 1), T(2026, 10, 1), T(2026, 10, 5)
    octo = T(2026, 10, 15)
    e28 = "10000000000000000000000000000"

    def r2spec(noncurrent, current, cash, unit="USD", combined=None, cash_unit=None):
        spec = {"LongTermDebtNoncurrent": [(unit, noncurrent)], "DebtCurrent": [(unit, current)],
                "CashAndCashEquivalentsAtCarryingValue": [(cash_unit or unit, cash)]}
        if combined is not None:
            spec["DebtLongtermAndShorttermCombinedAmount"] = [(unit, combined)]
        return spec

    def combined_only(total, cash, total_unit="USD", cash_unit="USD"):
        return {"DebtLongtermAndShorttermCombinedAmount": [(total_unit, total)],
                "CashAndCashEquivalentsAtCarryingValue": [(cash_unit, cash)]}

    usd600 = r2spec("700", "100", "200")
    return {
        # ---- 1: exact arithmetic ----------------------------------------------------------------------------------
        "L1_owner_case_1E28_plus_1_vs_1E28": {
            "what": "Noncurrent 1E28, current 1, combined 1E28, cash 0 (one response): totals differ by exactly one.",
            "steps": [("ingest", r1, r2spec(e28, "1", "0", combined=e28)), ("evaluate", octo)]},
        "L1b_widely_separated_exponents": {
            "what": "Noncurrent 1E30, current 1E-30, combined 1E30, cash 0.",
            "steps": [("ingest", r1, r2spec("1e30", "1e-30", "0", combined="1e30")), ("evaluate", octo)]},
        "L1c_cancellation_between_candidates": {
            "what": "Filing 1: noncurrent 1E30, current 1, cash 1E30 (exact net 1; float 0.0). Filing 2: noncurrent 1, "
                    "current 0, cash 0 (exact 1; float 1.0).",
            "steps": [("ingest", r1, r2spec("1e30", "1", "1e30")), ("ingest", r2, r2spec("1", "0", "0"), ACC2),
                      ("evaluate", octo)]},
        "L1d_long_coefficients_agree_exactly": {
            "what": "Noncurrent 12345678901234567890123456789.5, current 0.5, combined 12345678901234567890123456790, "
                    "cash 0: agreement that only exact arithmetic establishes.",
            "steps": [("ingest", r1, r2spec("12345678901234567890123456789.5", "0.5", "0",
                                            combined="12345678901234567890123456790")), ("evaluate", octo)]},
        # ---- 2: exactly equal candidates ----------------------------------------------------------------------------
        "L2_owner_case_exact_equal_candidates": {
            "what": "Filing 1 (lower id): 0.1 + 0.2 - 0 (float 0.30000000000000004). Filing 2: 0.3 + 0 - 0 (float 0.3).",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "0")), ("ingest", r2, r2spec("0.3", "0", "0"), ACC2),
                      ("evaluate", octo)]},
        "L2r_reversed_ingestion_order": {
            "what": "L2 with filing 2 ingested first.",
            "steps": [("ingest", r1, r2spec("0.3", "0", "0"), ACC2), ("ingest", r2, r2spec("0.1", "0.2", "0")),
                      ("evaluate", octo)]},
        "L2id_representative_id_order": {
            "what": "L2 with the contents swapped between accessions: the 0.3 candidate now has the lower id.",
            "steps": [("ingest", r1, r2spec("0.3", "0", "0")), ("ingest", r2, r2spec("0.1", "0.2", "0"), ACC2),
                      ("evaluate", octo)]},
        "L2b_public_availability_boundary": {
            "what": "L2: filing 2 public 2026-05-01. RESEARCH_AS_OF 2026-04-15 sees filing 1 only; 2026-10-15 both.",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "0")), ("ingest", r2, r2spec("0.3", "0", "0"), ACC2),
                      ("evaluate", T(2026, 4, 15)), ("evaluate", octo)]},
        "L2c_recorded_time_boundary": {
            "what": "L2: OPERATIONAL_REPLAY_AS_OF reads of NET_DEBT at system times before and after filing 2 was recorded.",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "0")), ("operational_read", T(2026, 9, 15)),
                      ("ingest", r2, r2spec("0.3", "0", "0"), ACC2), ("operational_read", octo)]},
        # ---- 3: candidate-level UNESTABLISHED ------------------------------------------------------------------------
        "L3_owner_case_float_only_FACT_vs_exact_candidate": {
            "what": "An out-of-scope NET_DEBT FACT 9007199254740992.0 (unit unrecorded); a valid derivation from exact "
                    "debt 9007199254740993 and cash 0 (float 9007199254740992.0).",
            "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 9007199254740992.0, T(2026, 2, 21), T(2026, 8, 1)),
                      ("ingest", r1, r2spec("9007199254740993", "0", "0")), ("evaluate", octo)]},
        "L3c_precedence_with_a_genuine_comparable_conflict": {
            "what": "L3 plus a third, comparable USD derivation of 9007199254741000 that genuinely differs.",
            "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 9007199254740992.0, T(2026, 2, 21), T(2026, 8, 1)),
                      ("ingest", r1, r2spec("9007199254740993", "0", "0")),
                      ("ingest", r2, r2spec("9007199254741000", "0", "0"), ACC2), ("evaluate", octo)]},
        "L3o_control_float_only_FACT_exactly_representable": {
            "what": "An out-of-scope NET_DEBT FACT 600.0 beside a valid USD derivation of exactly 600.",
            "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 600.0, T(2026, 2, 21), T(2026, 8, 1)),
                      ("ingest", r1, usd600), ("evaluate", octo)]},
        "L3b_public_availability_boundary": {
            "what": "L3 with the FACT public only from 2026-06-01: before, the derivation alone resolves.",
            "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 9007199254740992.0, T(2026, 6, 1), T(2026, 8, 1)),
                      ("ingest", r1, r2spec("9007199254740993", "0", "0")), ("evaluate", T(2026, 4, 15)),
                      ("evaluate", octo)]},
        # ---- 4: cash in an incompatible unit ------------------------------------------------------------------------
        "L4_owner_case_USD_total_reconciles_EUR_cash": {
            "what": "Valid USD R2 (debt 800, cash 200); another filing: combined 800 USD, same-concept cash 250 EUR.",
            "steps": [("ingest", r1, usd600), ("ingest", r2, combined_only("800", "250", cash_unit="EUR"), ACC2),
                      ("evaluate", octo)]},
        "L4b_equal_number_cash_in_EUR": {
            "what": "As L4, cash 200 EUR.",
            "steps": [("ingest", r1, usd600), ("ingest", r2, combined_only("800", "200", cash_unit="EUR"), ACC2),
                      ("evaluate", octo)]},
        "L4c_unreconciled_total_and_EUR_cash": {
            "what": "As L4, combined 850 USD: the approved unreconciled outcome takes precedence.",
            "steps": [("ingest", r1, usd600), ("ingest", r2, combined_only("850", "250", cash_unit="EUR"), ACC2),
                      ("evaluate", octo)]},
        "L4d_public_availability_boundary": {
            "what": "L4: the other filing public 2026-05-01: RESEARCH_AS_OF 2026-04-15 and 2026-10-15.",
            "steps": [("ingest", r1, usd600), ("ingest", r2, combined_only("800", "250", cash_unit="EUR"), ACC2),
                      ("evaluate", T(2026, 4, 15)), ("evaluate", octo)]},
        # ---- comparable conflict alongside incompatible evidence ---------------------------------------------------
        "L5_comparable_conflict_beside_incompatible_candidate": {
            "what": "USD 600 (filing 1), USD 650 (filing 2), EUR 600 (filing 3): the comparable conflict prevails.",
            "steps": [("ingest", r1, usd600), ("ingest", r2, r2spec("700", "150", "200"), ACC2),
                      ("ingest", r3, r2spec("700", "100", "200", unit="EUR"), ACC3), ("evaluate", octo)]},
        "L5b_comparable_conflict_beside_incompatible_cash": {
            "what": "Valid USD R2 600; filing 2: combined 800 USD with USD cash 250 (a conflict) and filing 3: combined "
                    "800 USD with EUR cash 250.",
            "steps": [("ingest", r1, usd600), ("ingest", r2, combined_only("800", "250"), ACC2),
                      ("ingest", r3, combined_only("800", "250", cash_unit="EUR"), ACC3), ("evaluate", octo)]},
    }


# =============================================================================================================
# Real data
# =============================================================================================================

def evaluate_rows_r3(store, ticker, label, cash_policy) -> list[dict]:
    from investment_engine.expectations import InMemoryExpectationsGapRepository, ReverseDCFEngine
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    docs, chunks, metrics, identities = store
    rows = []
    for as_of in H.s0b3.GRID:
        anchor = max((d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                  rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d),
                     default=None)
        with r3_consumer(chunks, cash_policy=cash_policy):
            engine = ReverseDCFEngine(
                metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                methodology_version="methodology_v2.4", run_id=f"L-{label}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                period_identities=identities)
            gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=H._assumptions())
            condition = H._engine_net_debt(metrics, docs, ticker, as_of, anchor)
        notes = gap.uncertainty.notes or ""
        rows.append({"as_of": as_of.date().isoformat(), "status": gap.gap_status.value,
                     "category": H._category(gap.gap_status.value, notes), "net_debt_input": condition,
                     "evidence": sorted(gap.evidence), "evidence_descriptors": sorted(J.descriptor(store, i) for i in gap.evidence),
                     "notes": notes})
    return rows


def _diff(base: dict, other: dict, with_notes: bool) -> dict:
    changes = Counter()
    examples = []
    for ticker, rows in base.items():
        for a, b in zip(rows, other[ticker]):
            fields = [f for f in ("status", "category") if a[f] != b[f]]
            if (a["net_debt_input"]["condition"], a["net_debt_input"]["value"]) != (b["net_debt_input"]["condition"], b["net_debt_input"]["value"]):
                fields.append("net_debt_input")
            if a["evidence"] != b["evidence"]:
                fields.append("evidence_ids")
            if a["evidence_descriptors"] != b["evidence_descriptors"]:
                fields.append("evidence_descriptors")
            if with_notes and a.get("notes") != b.get("notes"):
                fields.append("notes")
            changes.update(fields)
            if fields and len(examples) < 8:
                examples.append({"ticker": ticker, "as_of": a["as_of"], "fields": fields,
                                 "base": [a["status"], a["net_debt_input"], (a.get("notes") or "")[-240:]],
                                 "other": [b["status"], b["net_debt_input"], (b.get("notes") or "")[-240:]]})
    return {"rows_changed_by_field": dict(sorted(changes.items())), "examples": examples}


def _summary(rows_by_issuer: dict) -> dict:
    flat = [(t, r) for t, rs in rows_by_issuer.items() for r in rs]
    return {"rows": len(flat), "status_counts": dict(sorted(Counter(r["status"] for _t, r in flat).items())),
            "usable": sorted(f"{t} {r['as_of']}" for t, r in flat if r["status"] == "SOLVED"),
            "net_debt_conditions": dict(sorted(Counter(r["net_debt_input"]["condition"] for _t, r in flat).items()))}


def real_data(responses_by_ticker, accepted) -> tuple[dict, dict]:
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    R2c = H._local("contract_simulation")
    controls = {"L2_r3_producer_equals_part_K_on_real_data": True, "L3_delegation_reproduces_production": True}
    out = {"fresh_stores": {}, "legacy_stores": {}}
    for layout in LAYOUTS:
        runs = J._runs(layout, R2c)
        rows = {"PRODUCTION": {}, "K_REVISION_2": {}, "R3_POLICY_A": {}, "R3_POLICY_B": {}}
        for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
            stores = {}
            for policy in ("PRODUCTION", "K", "R3"):
                store = J._new_store()
                for n, pairs in enumerate(runs):
                    kwargs = dict(company_id=ticker, cik=cik, responses={p: responses_by_ticker[ticker].get(p) for p in pairs},
                                  accepted=accepted[ticker], recorded_at=H.s1.RECORDED + dt.timedelta(days=n),
                                  run_id=f"S0-ND-{layout}-{n}")
                    if policy == "PRODUCTION":
                        K.ingest(store, policy="PRODUCTION", **kwargs)
                    elif policy == "K":
                        K.ingest(store, policy="N2_R2", **kwargs)
                    else:
                        with r3_arithmetic():
                            K.ingest(store, policy="N2_R2", **kwargs)
                stores[policy] = store
            if J.fingerprints(stores["K"]) != J.fingerprints(stores["R3"]):
                controls["L2_r3_producer_equals_part_K_on_real_data"] = False
            rows["PRODUCTION"][ticker] = evaluate_rows_r3(stores["PRODUCTION"], ticker, f"{layout}-P", "A")
            reference = K.evaluate_rows(stores["PRODUCTION"], ticker, "CURRENT", f"{layout}-P0")
            if [(r["status"], r["net_debt_input"], r["evidence"]) for r in reference] != \
                    [(r["status"], r["net_debt_input"], r["evidence"]) for r in rows["PRODUCTION"][ticker]]:
                controls["L3_delegation_reproduces_production"] = False
            rows["K_REVISION_2"][ticker] = K.evaluate_rows(stores["K"], ticker, "N2_R2", f"{layout}-K")
            rows["R3_POLICY_A"][ticker] = evaluate_rows_r3(stores["R3"], ticker, f"{layout}-A", "A")
            rows["R3_POLICY_B"][ticker] = evaluate_rows_r3(stores["R3"], ticker, f"{layout}-B", "B")
        out["fresh_stores"][layout] = {
            "summary": {k: _summary(v) for k, v in rows.items()},
            "changes": {"R3 (A) vs production": _diff(rows["PRODUCTION"], rows["R3_POLICY_A"], with_notes=True),
                        "R3 (A) vs Revision 2 (part K)": _diff(rows["K_REVISION_2"], rows["R3_POLICY_A"], with_notes=False),
                        "R3 (B) vs R3 (A)": _diff(rows["R3_POLICY_A"], rows["R3_POLICY_B"], with_notes=True)}}
    for layout in LAYOUTS:
        rows = {"as_is|PRODUCTION": {}, "as_is|R3": {}, "plus_one_run|PRODUCTION": {}, "plus_one_run|R3": {}}
        for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
            for key in rows:
                store = H._legacy_store(ticker, cik, responses_by_ticker, accepted, exports[layout]["issuers"][ticker])
                if key.startswith("plus_one_run"):
                    kwargs = dict(company_id=ticker, cik=cik, responses={p: responses_by_ticker[ticker].get(p) for p in H.s0b3.CONCEPTS},
                                  accepted=accepted[ticker], recorded_at=H.s1.RECORDED + J.REINGEST_OFFSET,
                                  run_id=f"L-REINGEST-{layout}")
                    if key.endswith("PRODUCTION"):
                        K.ingest(store, policy="PRODUCTION", **kwargs)
                    else:
                        with r3_arithmetic():
                            K.ingest(store, policy="N2_R2", **kwargs)
                if key.endswith("PRODUCTION"):
                    rows[key][ticker] = K.evaluate_rows(store, ticker, "CURRENT", f"{layout}-{key}")
                    for r in rows[key][ticker]:
                        r["notes"] = None  # part K's rows do not record notes; compared without them
                else:
                    rows[key][ticker] = evaluate_rows_r3(store, ticker, f"{layout}-{key}", "A")
        if _diff(rows["as_is|PRODUCTION"], rows["as_is|R3"], with_notes=False)["rows_changed_by_field"]:
            controls["L3_delegation_reproduces_production"] = False
        out["legacy_stores"][layout] = {
            "summary": {k: _summary(v) for k, v in rows.items()},
            "changes": {"as is: R3 vs production": _diff(rows["as_is|PRODUCTION"], rows["as_is|R3"], with_notes=False),
                        "plus one run: R3 vs production": _diff(rows["plus_one_run|PRODUCTION"], rows["plus_one_run|R3"],
                                                                with_notes=False)}}
    return out, controls


# =============================================================================================================

def main() -> None:
    from investment_engine.point_in_time import market_data as md
    pinned = subprocess.run(["git", "show", f"{PINNED_K}:diagnostics/s0_net_debt_blockers/n2_revision2.py"], cwd=REPO,
                            check=True, capture_output=True).stdout
    controls = {"L1_part_K_source_is_the_pinned_34c26c9": _sha256(pinned) == _sha256((HERE / "n2_revision2.py").read_bytes())}
    part_k = json.loads((HERE / "n2_revision2.json").read_text())
    controls["L5_part_K_recorded_controls_all_pass"] = all(part_k["controls"].values())
    part_h = json.loads((HERE / "implementation_comparison.json").read_text())
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    controls["L5_master_export_hash_verified"] = master_hashes == part_h["master_export_sha256"]
    _manifest, responses_by_ticker, accepted = H.s1._load_inputs(md.decode_sec_json)  # hash-verified

    synthetic = {}
    precision_invariant = True
    for name, case in cases().items():
        results = {"Revision 2 as pinned (part K model, 34c26c9)": run_case_l(case, "K"),
                   "Revision 3, cash policy A (proposed)": run_case_l(case, "R3A"),
                   "Revision 3, cash policy B (Revision 2's note only)": run_case_l(case, "R3B")}
        by_precision = {}
        for precision in (5, 200):
            with decimal.localcontext() as context:
                context.prec = precision
                by_precision[precision] = {"K": run_case_l(case, "K"), "R3A": run_case_l(case, "R3A")}
        if any(by_precision[p]["R3A"] != results["Revision 3, cash policy A (proposed)"] for p in by_precision):
            precision_invariant = False
        results["Revision 2 as pinned, by ambient decimal precision"] = {
            str(p): [s["evaluate"]["net_debt"] for s in by_precision[p]["K"]["steps"] if "evaluate" in s] for p in by_precision}
        synthetic[name] = {"what": case["what"], **results}
    controls["L4_r3_outcomes_independent_of_ambient_precision"] = precision_invariant

    rechecks = {}
    for label, source in (("part K cases", K.cases()), ("part J cases", J.synthetic_cases())):
        for name, case in source.items():
            r3 = run_case_l(case, "R3A")
            k = run_case_l(case, "K")
            rechecks[f"{label}: {name}"] = {
                "Revision 2 (part K model)": [s["evaluate"]["net_debt"] for s in k["steps"] if "evaluate" in s],
                "Revision 3 (A)": [s["evaluate"]["net_debt"] for s in r3["steps"] if "evaluate" in s],
                "immutability_violations": r3["immutability_violations"]}
    real, real_controls = real_data(responses_by_ticker, accepted)
    controls.update(real_controls)
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")
    out = {
        "label": "S0 data-blocker investigation, part L (APPENDED): N2 Revision 3. The N2 behaviour is an UNIMPLEMENTED, "
                 "UNAPPROVED REFERENCE MODEL; the baseline is current production (master 0338f5c). Read-only.",
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "pinned_revision_2": PINNED_K,
        "inputs_sha256": {"master_export": master_hashes, **{n: _sha256((HERE / n).read_bytes()) for n in (
            "n2_revision2.py", "n2_revision2.json", "n2_component_variants.py", "n2_component_variants.json",
            "implementation_comparison.json")}},
        "controls": controls,
        "synthetic_cases": synthetic,
        "rechecks_of_earlier_synthetic_cases": rechecks,
        "real_data": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls}, indent=1))


if __name__ == "__main__":
    main()
