"""S0 data-blocker investigation, part F: RFC Revision 4. APPENDED: parts A-E and their outputs, including
Revision 3's `contract_simulation_r3.py` and `contract_simulation_r3.json`, are read only and never rewritten.

UNIMPLEMENTED reference model. Nothing here is production behaviour, nothing is persisted, and production modules
run unmodified.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation_r4.py

Writes `contract_simulation_r4.json` (deterministic; a rerun must reproduce it byte for byte).

**Owner-reported mismatch (corrected here).** The real engine refuses a visible FACT NET_DEBT of NaN as
NON_NUMERIC. Revision 3's CURRENT and FULL models both reported it as RESOLVED, because Revision 3 re-modelled
the final resolution instead of using the engine's.

**Revision 4: final resolution is the engine's own.** Surviving candidates for a date are passed, in the
repository's read order, to `reverse_dcf._resolve_group`, the same function `_resolve_metric_fact_at` uses.
That preserves:
- **conflict precedence:** VALUE_CONFLICT is checked first, using the engine's own comparison;
- **numeric validation:** NON_NUMERIC on the representative;
- **representative selection:** the lowest `observation_id`.

There is no re-implementation, and no new preference among independent claims.

**Reads.** Every read goes through the repository's RESEARCH_AS_OF or OPERATIONAL_REPLAY_AS_OF query, so it
keeps the shared point-in-time revision resolver.

**Retention of invalid values.** C1 never removes a candidate whose own reported value fails the engine's
numeric check. That candidate stays in group resolution, where the engine's existing checks refuse it or
report a conflict, and C1's contract finding is recorded alongside. No invalid candidate is discarded and no
other value is substituted for it.

**Guard and cash check.** These use only candidates that fully passed C1 ("validated").

**Scope:**
- Out-of-scope producers (FACT NET_DEBT, or DERIVED with no component input) are exempt from C1 and N1b. They
  keep every existing engine resolution check, because they go through the same group resolution.
- Explicit overrides keep their existing validation: `ReverseDCFAssumptions` rejects a non-finite
  `net_debt_override`.

**Controls (any mismatch fails the run):**
- **CURRENT** must equal the engine's `_resolve_metric_fact_at` at the anchor, in reason and resolved value,
  for every synthetic RESEARCH_AS_OF state and for every real-data row of every layout.
- **FULL** must equal the engine whenever every visible candidate is out of scope.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
sys.path.insert(0, str(REPO / "diagnostics" / "annual_period_52_53_week"))
import measure as s0b3  # noqa: E402
import stage1_comparison as s1  # noqa: E402

OUT = HERE / "contract_simulation_r4.json"
R3_OUT = HERE / "contract_simulation_r3.json"


def _local(name: str):
    spec = importlib.util.spec_from_file_location(f"s0_net_debt_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


R3 = _local("contract_simulation_r3")  # Revision 3, unchanged (it loads Revision 2 the same way)
R2 = R3.R2
POLICIES = R2.POLICIES
SEC_DOCUMENT_TYPE = R3.SEC_DOCUMENT_TYPE
COMBINED = R3.COMBINED


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _engine_group(group, date):
    """The engine's own single-period resolution (reverse_dcf._resolve_group), unchanged."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.metrics import MetricValueCategory as C
    return rd._resolve_group(
        list(group), "NET_DEBT", frozenset({C.FACT, C.DERIVED}), require_positive=False,
        period_phrase=f"the snapshot period-end {date.date().isoformat()}",
        value_phrase=f"value for the snapshot period-end {date.date().isoformat()}",
    )


def _fails_engine_numeric_check(observation, date) -> bool:
    _obs, reason, _note, _ids = _engine_group([observation], date)
    return reason is not None and reason.value == "NON_NUMERIC"


def assess_r4(read, get, visible_documents, documents, company, t, date, policy) -> dict:
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.metrics import MetricValueCategory as C
    cash_priority = md._CASH_PRIORITY
    reps = md._DEBT_REPRESENTATIONS
    component_ids = set(md.DEBT_COMPONENT_METRIC_IDS.values())
    debt_ids = component_ids - set(cash_priority)
    cache: dict = {}

    def vis(metric_id):
        if metric_id not in cache:
            cache[metric_id] = [o for o in read(metric_id, company, t) if o.effective_at == date]
        return cache[metric_id]

    def bound_document(o):
        if o.category is not C.FACT or o.source_id is None:
            return None
        document = documents.get_version(o.source_id)
        if document is None or document.source_type != SEC_DOCUMENT_TYPE or o.source_id not in visible_documents:
            return None
        return o.source_id

    def eligible(o):
        return (o.category is C.FACT and o.company_id == company and o.effective_at == date
                and _finite(o.reported_value) and bound_document(o) is not None)

    visible_candidates = [o for o in vis("NET_DEBT") if o.category in (C.FACT, C.DERIVED)]  # repository read order
    validated, surviving_ids, excluded, retained, notes = [], set(), [], [], []
    visible_ids = {o.observation_id for m in component_ids for o in vis(m)}
    in_scope_count = 0
    for c in visible_candidates:
        inputs = [get(i) for i in c.derivation.input_observation_ids] if c.category is C.DERIVED else []
        if c.category is not C.DERIVED or not any(i is not None and i.metric_id in component_ids for i in inputs):
            surviving_ids.add(c.observation_id)   # out of scope: exempt from C1/N1b, keeps every engine check
            continue
        in_scope_count += 1
        if not (policy.n1prime or policy.c1):
            surviving_ids.add(c.observation_id)
            continue
        reason = None
        if any(i is None for i in inputs):
            reason = "INPUT_MISSING"
        elif policy.c1 and any(i.category is not C.FACT for i in inputs):
            reason = "INPUT_NOT_FACT"
        elif policy.c1 and any(i.company_id != company or i.company_id != c.company_id for i in inputs):
            reason = "INPUT_COMPANY_MISMATCH"
        elif policy.c1 and any(i.effective_at != date for i in inputs):
            reason = "INPUT_DATE_MISMATCH"
        elif policy.c1 and any(not _finite(i.reported_value) for i in inputs):
            reason = "INPUT_NOT_FINITE"
        elif policy.c1 and any(bound_document(i) is None for i in inputs):
            reason = "INPUT_NOT_BOUND_TO_A_VISIBLE_SEC_FILING"
        elif policy.c1 and len({i.source_id for i in inputs}) != 1:
            reason = "INPUTS_FROM_MORE_THAN_ONE_FILING"
        elif any(i.observation_id not in visible_ids for i in inputs):
            reason = "INPUT_NOT_VISIBLE"
        entry = None
        if reason is None:
            debt_in = [i.metric_id for i in inputs if i.metric_id in debt_ids]
            cash_in = [i for i in inputs if i.metric_id in cash_priority]
            other_in = [i for i in inputs if i.metric_id not in component_ids]
            basis = next((name for name, members in reps if sorted(members) == sorted(debt_in)), None)
            if basis is None or len(cash_in) != 1 or other_in:
                reason = "NOT_EXACTLY_ONE_REPRESENTATION_AND_ONE_CASH_INPUT"
            else:
                document = inputs[0].source_id
                surrounding = {m: [o for o in vis(m) if eligible(o) and o.source_id == document] for m in component_ids}
                for m in component_ids:
                    for o in vis(m):
                        if o.source_id == document and not eligible(o):
                            notes.append(f"ineligible {m} evidence excluded from the same-filing set")
                values = {m: {o.reported_value for o in obs} for m, obs in surrounding.items() if obs}
                debt_sum = sum(i.reported_value for i in inputs if i.metric_id in debt_ids)
                complete = {name: sum(next(iter(values[m])) for m in members) for name, members in reps
                            if all(m in values and len(values[m]) == 1 for m in members)}
                if policy.n1prime and basis == "R1_COMBINED_TOTAL" and not any(
                        n != "R1_COMBINED_TOTAL" and v == debt_sum for n, v in complete.items()):
                    reason = "R1_WITHOUT_A_CONSISTENT_COMPONENT_REPRESENTATION_IN_THE_SAME_FILING"
                elif policy.c1:
                    checks = ["LONG_TERM_DEBT", "LONG_TERM_DEBT_NONCURRENT", "LONG_TERM_DEBT_CURRENT"]
                    priority = next((m for m in cash_priority if m in values), None)
                    if any(len(v) > 1 for v in values.values()):
                        reason = "INCONSISTENT_COMPONENT_VISIBLE"
                    elif len(set(complete.values())) > 1:
                        reason = "REPRESENTATIONS_DISAGREE"
                    elif all(m in values for m in checks) and next(iter(values[checks[0]])) != (
                            next(iter(values[checks[1]])) + next(iter(values[checks[2]]))):
                        reason = "LONG_TERM_DEBT_CROSS_CHECK_FAILED"
                    elif cash_in[0].metric_id != priority:
                        reason = "CASH_NOT_PRIORITY"
                    elif not _finite(c.reported_value) or c.reported_value != debt_sum - cash_in[0].reported_value:
                        reason = "VALUE_NOT_REPRODUCED"
                if reason is None:
                    entry = {"obs": c, "debt_sum": debt_sum, "cash_metric": cash_in[0].metric_id,
                             "cash": cash_in[0].reported_value}
        if reason is None:
            validated.append(entry)
            surviving_ids.add(c.observation_id)
        elif _fails_engine_numeric_check(c, date):
            # Revision 4: never discard an invalid value; the engine's own checks decide.
            retained.append({"id": c.observation_id, "c1_finding": reason})
            surviving_ids.add(c.observation_id)
        else:
            excluded.append({"id": c.observation_id, "value": c.reported_value, "reason": reason})

    survivors = [o for o in visible_candidates if o.observation_id in surviving_ids]
    reasons = []
    resolved_value = None
    if survivors:
        obs, engine_reason, _note, _ids = _engine_group(survivors, date)
        if engine_reason is not None:
            reasons.append({"VALUE_CONFLICT": "NET_DEBT_VALUE_CONFLICT"}.get(engine_reason.value, engine_reason.value))
        else:
            resolved_value = obs.reported_value
    if policy.n1b and validated:
        combined_all = [o for o in vis(COMBINED) if o.category is C.FACT]
        combined = [o for o in combined_all if eligible(o)]
        if len(combined) != len(combined_all):
            notes.append("ineligible combined-total evidence present: not used by the guard")
        cash_conflict = False
        for o in combined:
            for k in validated:
                for x in vis(k["cash_metric"]):
                    if eligible(x) and x.source_id == o.source_id and x.reported_value != k["cash"]:
                        cash_conflict = True
                others = [m for m in cash_priority if m != k["cash_metric"]]
                if any(eligible(x) and x.source_id == o.source_id for m in others for x in vis(m)):
                    notes.append("a combined-total filing reports cash under a different cash concept: not compared")
        if cash_conflict:
            reasons.append("CASH_VALUE_CONFLICT")
        if any(o.reported_value != k["debt_sum"] for o in combined for k in validated):
            reasons.append("UNRECONCILED_COMBINED_DEBT_TOTAL")
        elif combined:
            notes.append("combined total(s) equal the debt sum: numerical equality only (scope, unit and "
                         "independence unknown); same-filing agreement is a consistency check, not corroboration")
    if len(surviving_ids) > in_scope_count - len(excluded) - len(retained) and any(
            o.observation_id in surviving_ids and o.category is C.FACT for o in visible_candidates):
        notes.append("out-of-scope NET_DEBT candidate(s) passed through: exempt from C1/N1b, engine checks retained")
    if retained:
        notes.append("candidate(s) with a value failing the engine's numeric check retained for the engine's checks")
    if any(r in ("NET_DEBT_VALUE_CONFLICT", "CASH_VALUE_CONFLICT") for r in reasons):
        outcome = "CONFLICT"
    elif reasons:
        outcome = "INSUFFICIENT"
    elif not survivors:
        outcome = "NONE"
    else:
        outcome = "RESOLVED"
    return {"outcome": outcome, "resolved_value": resolved_value, "reasons": reasons, "excluded": excluded,
            "retained_invalid": retained, "notes": sorted(set(notes)), "candidates": len(visible_candidates),
            "in_scope": in_scope_count, "survivors": len(survivors)}


def net_debt_condition_r4(read, get, documents, mode, company, t, anchor, policy) -> dict:
    """The net-debt input at the anchor, composed as `_resolve_metric_fact_at` composes it: resolved or refused
    at the anchor; otherwise MISSING (nothing at any date) or INCOHERENT_SNAPSHOT (only other dates)."""
    visible_documents = R3._visible_documents(documents, t, mode)
    dates = sorted({o.effective_at for o in read("NET_DEBT", company, t)})
    per_date = {d: assess_r4(read, get, visible_documents, documents, company, t, d, policy) for d in dates}
    at_anchor = per_date.get(anchor)
    if at_anchor and at_anchor["survivors"]:
        if at_anchor["outcome"] == "RESOLVED":
            condition = "RESOLVED"
        elif at_anchor["outcome"] == "CONFLICT":
            condition = "CONFLICT"
        else:
            condition = "INSUFFICIENT:" + at_anchor["reasons"][0]
        return {**at_anchor, "condition": condition}
    elsewhere = any(a["survivors"] for d, a in per_date.items() if d != anchor)
    base = at_anchor or {"outcome": "NONE", "resolved_value": None, "reasons": [], "excluded": [], "retained_invalid": [],
                         "notes": [], "candidates": 0, "in_scope": 0, "survivors": 0}
    return {**base, "condition": "INCOHERENT_SNAPSHOT" if elsewhere else "MISSING"}


def _engine_at(metrics, company, t, anchor) -> dict:
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.metrics import MetricValueCategory as C
    obs, reason, _note, _ids = rd._resolve_metric_fact_at(metrics, "NET_DEBT", company, t, anchor,
                                                          allowed_categories=frozenset({C.FACT, C.DERIVED}))
    return {"reason": reason.value if reason else None, "resolved_value": obs.reported_value if obs is not None else None}


def _as_engine(condition: dict) -> dict:
    """The model's net-debt condition expressed in the engine's vocabulary."""
    c = condition["condition"]
    reason = {"RESOLVED": None, "CONFLICT": "VALUE_CONFLICT", "MISSING": "MISSING",
              "INCOHERENT_SNAPSHOT": "INCOHERENT_SNAPSHOT"}.get(c, c.split(":", 1)[-1])
    return {"reason": reason, "resolved_value": condition["resolved_value"] if c == "RESOLVED" else None}


def _same(engine: dict, model: dict) -> bool:
    return engine["reason"] == model["reason"] and type(engine["resolved_value"]) is type(model["resolved_value"]) \
        and engine["resolved_value"] == model["resolved_value"]


# ---------------------------------------------- synthetic controls ---------------------------------------------

class Builder(R3.Builder):
    """Revision 3's synthetic builder (production types; repository provenance checks on every add), plus raw
    values that the stored types accept but the producer never writes."""

    def raw_fact(self, metric_id, value, key):
        from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory as C
        self.n += 1
        doc_id = self.document(key)
        o = MetricObservation(observation_id=f"F{self.n:03d}-{metric_id}", metric_id=metric_id, company_id=R3.COMPANY,
                              category=C.FACT, reported_value=value, effective_at=R3.E,
                              publicly_available_at=R3.PUB[key], ingested_at=R3.REC, recorded_at=R3.REC, source_id=doc_id)
        self.metrics.add(o)
        return o

    def raw_derived(self, metric_id, value, inputs):
        from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory as C
        self.n += 1
        o = MetricObservation(observation_id=f"D{self.n:03d}-{metric_id}", metric_id=metric_id, company_id=R3.COMPANY,
                              category=C.DERIVED, reported_value=value, effective_at=R3.E,
                              publicly_available_at=max(i.publicly_available_at for i in inputs), ingested_at=R3.REC,
                              recorded_at=R3.REC, derivation=DerivationInfo(
                                  input_observation_ids=tuple(i.observation_id for i in inputs),
                                  methodology_version="synthetic", formula="synthetic"))
        self.metrics.add(o)
        return o

    def valid_r2_inputs(self, key, ltdn=700, dc=100, cash=200):
        return [self.fact("LONG_TERM_DEBT_NONCURRENT", ltdn, key), self.fact("DEBT_CURRENT", dc, key),
                self.fact("CASH_AND_EQUIVALENTS", cash, key)]


NAN, INF = float("nan"), float("inf")

# name -> (build, expected FULL engine-vocabulary result or None when FULL must equal the engine)
CONTROLS = {
    "V01 FACT NaN alone (owner case)": (lambda b: b.raw_fact("NET_DEBT", NAN, "K"), None),
    "V02 FACT +inf": (lambda b: b.raw_fact("NET_DEBT", INF, "K"), None),
    "V03 FACT -inf": (lambda b: b.raw_fact("NET_DEBT", -INF, "K"), None),
    "V04 FACT None": (lambda b: b.raw_fact("NET_DEBT", None, "K"), None),
    "V05 FACT string '600'": (lambda b: b.raw_fact("NET_DEBT", "600", "K"), None),
    "V06 FACT bool True": (lambda b: b.raw_fact("NET_DEBT", True, "K"), None),
    "V07 FACT list [600] (stored as a tuple)": (lambda b: b.raw_fact("NET_DEBT", [600], "K"), None),
    "V08 FACT mapping {'v': 600}": (lambda b: b.raw_fact("NET_DEBT", {"v": 600}, "K"), None),
    "V09 out-of-scope DERIVED NaN (non-component inputs)": (
        lambda b: b.raw_derived("NET_DEBT", NAN, [b.fact("OTHER_PRODUCER_DEBT", 700, "K"), b.fact("OTHER_PRODUCER_CASH", 200, "K")]), None),
    "V10 FACT NaN and FACT 600": (lambda b: (b.raw_fact("NET_DEBT", NAN, "K"), b.raw_fact("NET_DEBT", 600.0, "Q")), None),
    "V11 two FACT NaN claims (repeated invalid)": (lambda b: (b.raw_fact("NET_DEBT", NAN, "K"), b.raw_fact("NET_DEBT", NAN, "Q")), None),
    "V12 two FACT None claims (repeated invalid)": (lambda b: (b.raw_fact("NET_DEBT", None, "K"), b.raw_fact("NET_DEBT", None, "Q")), None),
    "V13 two FACT 'x' claims (repeated invalid)": (lambda b: (b.raw_fact("NET_DEBT", "x", "K"), b.raw_fact("NET_DEBT", "x", "Q")), None),
    "V14 FACT True (lower id) and FACT 1.0 (equal under the engine's comparison)": (
        lambda b: (b.raw_fact("NET_DEBT", True, "K"), b.raw_fact("NET_DEBT", 1.0, "Q")), None),
    "V15 FACT 1.0 (lower id) and FACT True": (lambda b: (b.raw_fact("NET_DEBT", 1.0, "K"), b.raw_fact("NET_DEBT", True, "Q")), None),
    "V16 two FACT 600 claims (representative selection)": (
        lambda b: (b.raw_fact("NET_DEBT", 600.0, "K"), b.raw_fact("NET_DEBT", 600.0, "Q")), None),
    "V17 out-of-scope DERIVED 500 and FACT -inf": (
        lambda b: (b.raw_derived("NET_DEBT", 500.0, [b.fact("OTHER_PRODUCER_DEBT", 700, "K"), b.fact("OTHER_PRODUCER_CASH", 200, "K")]),
                   b.raw_fact("NET_DEBT", -INF, "Q")), None),
    # in-scope candidates mixed with invalid values (FULL expectations stated; the engine column is today's control)
    "V18 valid in-scope R2 600 and out-of-scope FACT NaN": (
        lambda b: (b.raw_derived("NET_DEBT", 600.0, b.valid_r2_inputs("K")), b.raw_fact("NET_DEBT", NAN, "Q")),
        {"reason": "VALUE_CONFLICT", "resolved_value": None}),
    "V19 in-scope candidate with valid inputs but NaN value": (
        lambda b: b.raw_derived("NET_DEBT", NAN, b.valid_r2_inputs("K")), {"reason": "NON_NUMERIC", "resolved_value": None}),
    "V20 in-scope NaN candidate from DERIVED components (fails C1) beside out-of-scope FACT 600": (
        lambda b: (b.raw_derived("NET_DEBT", NAN, [b.derived("LONG_TERM_DEBT_NONCURRENT", 700, [b.fact("SYNTH_BASE_INPUT", 1, "K")]),
                                                    b.derived("DEBT_CURRENT", 100, [b.fact("SYNTH_BASE_INPUT", 1, "K")]),
                                                    b.derived("CASH_AND_EQUIVALENTS", 200, [b.fact("SYNTH_BASE_INPUT", 1, "K")])]),
                   b.raw_fact("NET_DEBT", 600.0, "Q")),
        {"reason": "VALUE_CONFLICT", "resolved_value": None}),
    "V21 in-scope 600 from DERIVED components (fails C1, finite) beside out-of-scope FACT 650": (
        lambda b: (b.raw_derived("NET_DEBT", 600.0, [b.derived("LONG_TERM_DEBT_NONCURRENT", 700, [b.fact("SYNTH_BASE_INPUT", 1, "K")]),
                                                      b.derived("DEBT_CURRENT", 100, [b.fact("SYNTH_BASE_INPUT", 1, "K")]),
                                                      b.derived("CASH_AND_EQUIVALENTS", 200, [b.fact("SYNTH_BASE_INPUT", 1, "K")])]),
                   b.raw_fact("NET_DEBT", 650.0, "Q")),
        {"reason": None, "resolved_value": 650.0}),
    "V22 in-scope NaN-valued candidate (valid inputs, debt 800) and combined 850 elsewhere": (
        lambda b: (b.raw_derived("NET_DEBT", NAN, b.valid_r2_inputs("K")), b.fact(COMBINED, 850, "Q2")),
        {"reason": "NON_NUMERIC", "resolved_value": None}),
}


def _run_control(build) -> dict:
    b = Builder()
    build(b)
    t, E = R3.T, R3.E
    read = b.metrics.research_as_of
    engine = _engine_at(b.metrics, R3.COMPANY, t, E)
    current = net_debt_condition_r4(read, b.metrics.get, b.documents, "RESEARCH", R3.COMPANY, t, E, POLICIES[0])
    full = net_debt_condition_r4(read, b.metrics.get, b.documents, "RESEARCH", R3.COMPANY, t, E, POLICIES[-1])
    r3_vis = R3._visible_documents(b.documents, t, "RESEARCH")
    revision_3 = {}
    for label, policy in (("CURRENT", POLICIES[0]), ("FULL", POLICIES[-1])):
        try:  # Revision 3's model, unchanged; its failures are recorded, not hidden
            r = R3.assess_r3(read, b.metrics.get, r3_vis, b.documents, R3.COMPANY, t, E, policy)
            revision_3[label] = [r["outcome"], [repr(v) for v in r["values"]]]
        except Exception as e:  # noqa: BLE001
            revision_3[label] = [f"ERROR: {type(e).__name__}: {str(e)[:80]}", []]
    return {"engine": engine, "current": current, "full": full, "revision_3": revision_3}


def _jsonable(v):
    return repr(v) if isinstance(v, float) and not math.isfinite(v) else v


def controls() -> tuple[dict, list]:
    out, failures = {}, []
    for name, (build, expected_full) in CONTROLS.items():
        r = _run_control(build)
        current, full = _as_engine(r["current"]), _as_engine(r["full"])
        current_ok = _same(r["engine"], current)
        full_target = r["engine"] if expected_full is None else expected_full
        full_ok = _same(full_target, full)
        if not current_ok:
            failures.append(f"{name}: CURRENT != engine")
        if not full_ok:
            failures.append(f"{name}: FULL != {'engine' if expected_full is None else 'stated expectation'}")
        out[name] = {
            "engine_today": {k: _jsonable(v) for k, v in r["engine"].items()},
            "revision_3_models": r["revision_3"],
            "revision_4_CURRENT": {k: _jsonable(v) for k, v in current.items()}, "CURRENT_matches_engine": current_ok,
            "revision_4_FULL": {k: _jsonable(v) for k, v in full.items()},
            "FULL_target": "engine (all candidates out of scope)" if expected_full is None else {k: _jsonable(v) for k, v in expected_full.items()},
            "FULL_matches_target": full_ok,
            "FULL_detail": {"reasons": r["full"]["reasons"], "excluded": [e["reason"] for e in r["full"]["excluded"]],
                            "retained_invalid": r["full"]["retained_invalid"], "notes": r["full"]["notes"]},
        }
    return out, failures


def earlier_cases_under_r4() -> tuple[dict, list]:
    """Revision 3's A/B cases and Revision 2's C01-C17, with engine controls on CURRENT (RESEARCH_AS_OF)."""
    out, failures = {}, []
    for name, (build, expected_outcome, expected_reasons) in R3.CASES_R3.items():
        b = Builder()
        build(b)
        engine = _engine_at(b.metrics, R3.COMPANY, R3.T, R3.E)
        current = _as_engine(net_debt_condition_r4(b.metrics.research_as_of, b.metrics.get, b.documents, "RESEARCH",
                                                   R3.COMPANY, R3.T, R3.E, POLICIES[0]))
        full = net_debt_condition_r4(b.metrics.research_as_of, b.metrics.get, b.documents, "RESEARCH",
                                     R3.COMPANY, R3.T, R3.E, POLICIES[-1])
        same_as_r3 = full["outcome"] == expected_outcome and full["reasons"] == expected_reasons
        if not _same(engine, current):
            failures.append(f"{name}: CURRENT != engine")
        out[name] = {"engine_today": engine, "CURRENT_matches_engine": _same(engine, current),
                     "revision_4_FULL": [full["outcome"], full["reasons"], full["resolved_value"]],
                     "revision_3_expected": [expected_outcome, expected_reasons], "same_as_revision_3": same_as_r3}
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    for case_id, description, runs, queries in R2.CASES:
        docs = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(docs)
        metrics = InMemoryMetricObservationRepository(docs, chunks)
        identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
        for n, (facts, recorded) in enumerate(runs):
            md.metric_observations_from_xbrl_facts(
                company_id="DEBTCO", cik=8888, concept_responses=R2._resp(*facts), filing_accepted_at=R2.ACCEPTED,
                documents=docs, metric_observations=metrics, run_id=f"{case_id}-{n}", methodology_version="synthetic",
                ingested_at=recorded, recorded_at=recorded, chunks=chunks, period_identities=identities)
        for mode, t, expected, _values in queries:
            read = metrics.research_as_of if mode == "RESEARCH" else metrics.operational_replay_as_of
            full = net_debt_condition_r4(read, metrics.get, docs, mode, "DEBTCO", t, R2.E, POLICIES[-1])
            entry = {"revision_4_FULL": [full["outcome"], full["reasons"], full["resolved_value"]],
                     "revision_2_expected": expected, "same_outcome_as_revision_2": full["outcome"] == expected}
            if mode == "RESEARCH":
                engine = _engine_at(metrics, "DEBTCO", t, R2.E)
                current = _as_engine(net_debt_condition_r4(read, metrics.get, docs, mode, "DEBTCO", t, R2.E, POLICIES[0]))
                entry.update({"engine_today": engine, "CURRENT_matches_engine": _same(engine, current)})
                if not _same(engine, current):
                    failures.append(f"{case_id}@{t.isoformat()}: CURRENT != engine")
            else:
                entry["engine_today"] = "no engine path for OPERATIONAL_REPLAY_AS_OF"
            out[f"{case_id} {mode} {t.isoformat()}"] = entry
    return out, failures


def override_control() -> dict:
    from investment_engine.expectations import ReverseDCFAssumptions, TargetVariable
    from investment_engine.expectations.reverse_dcf import ReverseDCFConfigurationError
    results = {}
    for label, value in (("NaN", NAN), ("+inf", INF), ("600", 600.0)):
        try:
            ReverseDCFAssumptions(target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0,
                                  discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
                                  fixed_terminal_growth=0.03, net_debt_override=value)
            results[label] = "accepted"
        except ReverseDCFConfigurationError as e:
            results[label] = f"rejected: {str(e)[:80]}"
    return results


# ------------------------------------------------- real data ---------------------------------------------------

def real_data_r4() -> tuple[dict, list]:
    from investment_engine.expectations import (
        InMemoryExpectationsGapRepository, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable,
    )
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    _m, responses, accepted = s1._load_inputs(md.decode_sec_json)
    baseline = json.loads((HERE / "baseline_inventory.json").read_text())
    assumptions = ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    out, failures = {}, []
    for layout in ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST"):
        rows = {}
        for ticker, cik in sorted(s0b3.SAMPLE.items()):
            docs, chunks, metrics, identities = R2._store(ticker, cik, responses, accepted, layout)
            issuer_rows = []
            for base_row, as_of in zip(baseline["issuers"][ticker]["rows"], s0b3.GRID):
                engine = ReverseDCFEngine(
                    metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                    data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                    methodology_version="methodology_v2.4", run_id=f"F-{layout}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                    period_identities=identities,
                )
                gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
                anchor = max(d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                         rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d)
                rev = base_row["conditions"]["revenue"]["reason"]
                shares = base_row["conditions"]["diluted_shares"]["reason"]
                engine_nd = _engine_at(metrics, ticker, as_of, anchor)
                row = {"as_of": as_of.date().isoformat(), "engine": gap.gap_status.value}
                for policy in POLICIES:
                    nd = net_debt_condition_r4(metrics.research_as_of, metrics.get, docs, "RESEARCH", ticker, as_of, anchor, policy)
                    status, _primary = R2.compose(rev, shares, nd)
                    row[policy.name] = {"status": status, "net_debt": nd["condition"], "reasons": nd["reasons"],
                                        "excluded": sorted({e["reason"] for e in nd["excluded"]}),
                                        "retained_invalid": len(nd["retained_invalid"])}
                    if policy.name == "CURRENT":
                        if not _same(engine_nd, _as_engine(nd)):
                            failures.append(f"{layout}|{ticker}|{row['as_of']}: CURRENT net debt != engine")
                        if status != gap.gap_status.value:
                            failures.append(f"{layout}|{ticker}|{row['as_of']}: CURRENT status != engine")
                issuer_rows.append(row)
            rows[ticker] = issuer_rows
        out[layout] = rows
    return out, failures


def summarize(real: dict, r3_rows: dict) -> dict:
    summary = {"status_counts": {}, "layout_independence": {}, "differences_from_revision_3": {}, "attribution": {}}
    for layout, rows in real.items():
        flat = [(t, r) for t, rs in rows.items() for r in rs]
        for policy in POLICIES:
            summary["status_counts"][f"{layout}|{policy.name}"] = dict(sorted(Counter(r[policy.name]["status"] for _, r in flat).items()))
        diffs = Counter()
        for t, rs in rows.items():
            for r, old in zip(rs, r3_rows[layout][t]):
                for policy in POLICIES:
                    if r[policy.name]["status"] != old[policy.name]["status"]:
                        diffs[f"{policy.name}|{t}: {old[policy.name]['status']} -> {r[policy.name]['status']}"] += 1
        summary["differences_from_revision_3"][layout] = dict(sorted(diffs.items()))
        attribution = Counter()
        for t, r in flat:
            previous = r["CURRENT"]
            for policy in POLICIES[1:]:
                current = r[policy.name]
                if (current["status"], current["net_debt"]) != (previous["status"], previous["net_debt"]):
                    attribution[f"{policy.name} vs previous|{t}|{previous['status']}:{previous['net_debt']} -> "
                                f"{current['status']}:{current['net_debt']} (excluded: {'/'.join(current['excluded']) or '-'})"] += 1
                previous = current
        summary["attribution"][layout] = dict(sorted(attribution.items()))
    for policy in POLICIES:
        ref = [(t, r["as_of"], r[policy.name]["status"], r[policy.name]["net_debt"]) for t, rs in real["SINGLE"].items() for r in rs]
        summary["layout_independence"][policy.name] = {
            layout: ref == [(t, r["as_of"], r[policy.name]["status"], r[policy.name]["net_debt"]) for t, rs in rows.items() for r in rs]
            for layout, rows in real.items()}
    return summary


def main() -> None:
    r3_raw = R3_OUT.read_bytes()
    r3 = json.loads(r3_raw)
    control_results, control_failures = controls()
    earlier, earlier_failures = earlier_cases_under_r4()
    real, real_failures = real_data_r4()
    summary = summarize(real, r3["real_data_rows"])
    failures = control_failures + earlier_failures + real_failures
    out = {
        "label": "S0 data-blocker investigation, part F (APPENDED; RFC Revision 4). UNIMPLEMENTED reference model whose "
                 "final resolution is the engine's own _resolve_group. Earlier scripts and outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "inputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in (
            "contract_simulation_r3.py", "contract_simulation_r3.json", "contract_simulation.py", "baseline_inventory.json")},
        "control_failures": failures,
        "invalid_value_controls": control_results,
        "earlier_cases_under_revision_4": earlier,
        "earlier_cases_with_a_changed_outcome": [n for n, v in earlier.items()
                                                 if not v.get("same_as_revision_3", v.get("same_outcome_as_revision_2", True))],
        "override_control": override_control(),
        "real_data_summary": summary, "real_data_rows": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: out[k] for k in ("control_failures", "earlier_cases_with_a_changed_outcome", "override_control")}, indent=1))
    for name, v in control_results.items():
        print(name[:62].ljust(62), "| engine", v["engine_today"], "| R3", v["revision_3_models"]["FULL"], "| R4 FULL", v["revision_4_FULL"],
              v["FULL_detail"]["excluded"], [x["c1_finding"] for x in v["FULL_detail"]["retained_invalid"]])
    print(json.dumps({k: summary[k] for k in ("status_counts", "layout_independence", "differences_from_revision_3")}, indent=1))
    if failures:
        raise SystemExit(f"control mismatches: {failures}")


if __name__ == "__main__":
    main()
