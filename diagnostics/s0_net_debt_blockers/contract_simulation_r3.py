"""S0 data-blocker investigation, part E: RFC Revision 3. APPENDED: parts A-D and their outputs, including
Revision 2's `contract_simulation.py` and `contract_simulation.json`, are read only and never rewritten.

UNIMPLEMENTED reference model. Nothing here is production behaviour, nothing is persisted, and production modules
run unmodified.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation_r3.py

Writes `contract_simulation_r3.json` (deterministic; a rerun must reproduce it byte for byte).

Two owner-reported defects of Revision 2's model are corrected:
1. **Precedence.** Revision 2 applied the unreconciled-total guard before checking whether surviving NET_DEBT
   candidates disagree, which downgraded a real value conflict to INSUFFICIENT. Revision 3 evaluates every
   condition, and a conflict (net-debt values, or same-concept cash) always yields CONFLICT. The guard is then
   reported as an additional reason, never in place of the conflict.
2. **Binding and roles.** Revision 2 accepted a derivation whose components were DERIVED observations with
   `source_id=None`, treating {None} as one filing. Revision 3 defines the supported derivation scope (the SEC
   component path) and requires, for every input:
   - FACT category;
   - a non-null `source_id` that resolves to a `SourceDocument` of source_type SEC_XBRL_FILING, visible under
     the evaluation's mode;
   - the candidate's company and date;
   - a finite numeric value;
   - an exact representation member set plus exactly one cash input.

   The surrounding evidence set is restricted the same way, so unsupported observations cannot supply
   agreement or become filing-bound.

**Scope statement** (no implicit broadening or narrowing):
- **In scope:** a DERIVED NET_DEBT with any input whose `metric_id` is an S0b-5 component id. It must satisfy
  the full contract.
- **Out of scope:**
  - a FACT NET_DEBT, or a DERIVED NET_DEBT with no component-id input. These are passed through exactly as
    today: they are not validated, not guarded, and not refused. They still take part in the engine's value
    conflict.
  - explicit `net_debt_override` values, which bypass resolution and are unchanged.

**Outputs:**
- **Defect demonstrations:** Revision 2's model ("before") against Revision 3's ("after"), with the real
  engine's own net-debt resolution as the control.
- **Precedence cases:** conflict, cash conflict and guard, alone and combined.
- **Binding and role cases.**
- **Revision 2's 17 synthetic cases** re-run under Revision 3.
- **The three real-data ingestion layouts**, with counts and attribution against Revision 2's stored results.

Control: for every synthetic RESEARCH_AS_OF state, the CURRENT policy must agree with the engine's
`reverse_dcf._resolve_metric_fact_at` (the call `evaluate()` makes for net debt at the anchor). The engine has no
OPERATIONAL_REPLAY_AS_OF path, so operational states have no engine control.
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

OUT = HERE / "contract_simulation_r3.json"
R2_OUT = HERE / "contract_simulation.json"
SEC_DOCUMENT_TYPE = "SEC_XBRL_FILING"
COMBINED = "DEBT_TOTAL_LONGTERM_AND_SHORTTERM"


def _local(name: str):
    spec = importlib.util.spec_from_file_location(f"s0_net_debt_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses defined in the module need it registered
    spec.loader.exec_module(module)
    return module


R2 = _local("contract_simulation")  # Revision 2's model, unchanged: used for "before" and shared helpers
Policy, POLICIES = R2.Policy, R2.POLICIES


def _finite(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def assess_r3(read, get, visible_documents, documents, company, t, date, policy) -> dict:
    """Revision 3 reference model for one company, balance-sheet date and evaluation time.
    `read` is the evaluation's point-in-time query; `visible_documents` the document version ids visible under
    the same mode."""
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
        """The SEC filing document an observation is bound to, or None (never equality of missing references)."""
        if o.category is not C.FACT or o.source_id is None:
            return None
        document = documents.get_version(o.source_id)
        if document is None or document.source_type != SEC_DOCUMENT_TYPE or o.source_id not in visible_documents:
            return None
        return o.source_id

    def eligible(o):
        return (o.category is C.FACT and o.company_id == company and o.effective_at == date
                and _finite(o.reported_value) and bound_document(o) is not None)

    candidates = [o for o in vis("NET_DEBT") if o.category in (C.FACT, C.DERIVED)]
    in_scope, out_of_scope, excluded, ineligible_notes = [], [], [], []
    visible_ids = {o.observation_id for m in component_ids for o in vis(m)}
    for c in candidates:
        inputs = [get(i) for i in c.derivation.input_observation_ids] if c.category is C.DERIVED else []
        if c.category is not C.DERIVED or not any(i is not None and i.metric_id in component_ids for i in inputs):
            out_of_scope.append(c)   # passed through unchanged, as today
            continue
        if not (policy.n1prime or policy.c1):
            in_scope.append({"obs": c, "debt_sum": None, "cash_metric": None, "cash": None})
            continue
        reason = None
        # Order: the most specific contract failure is reported first; visibility last.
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
                            ineligible_notes.append(f"ineligible {m} evidence excluded from the same-filing set")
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
                             "cash": cash_in[0].reported_value, "document": document}
        if reason:
            excluded.append({"id": c.observation_id, "value": c.reported_value, "reason": reason})
        else:
            in_scope.append(entry)

    surviving = [e["obs"] for e in in_scope] + out_of_scope
    reasons, notes = [], sorted(set(ineligible_notes))
    values = sorted({o.reported_value for o in surviving}, key=lambda v: (not _finite(v), v if _finite(v) else 0))
    if len(values) > 1:
        reasons.append("NET_DEBT_VALUE_CONFLICT")
    if policy.n1b and in_scope:
        combined_all = [o for o in vis(COMBINED) if o.category is C.FACT]
        combined = [o for o in combined_all if eligible(o)]
        if len(combined) != len(combined_all):
            notes.append("ineligible combined-total evidence present: not used by the guard")
        cash_conflict = False
        for o in combined:
            for k in in_scope:
                for x in vis(k["cash_metric"]):
                    if eligible(x) and x.source_id == o.source_id and x.reported_value != k["cash"]:
                        cash_conflict = True
                others = [m for m in cash_priority if m != k["cash_metric"]]
                if any(eligible(x) and x.source_id == o.source_id for m in others for x in vis(m)):
                    notes.append("a combined-total filing reports cash under a different cash concept: not compared")
        if cash_conflict:
            reasons.append("CASH_VALUE_CONFLICT")
        if any(o.reported_value != k["debt_sum"] for o in combined for k in in_scope):
            reasons.append("UNRECONCILED_COMBINED_DEBT_TOTAL")
        elif combined:
            notes.append("combined total(s) equal the debt sum: numerical equality only (scope, unit and "
                         "independence unknown); same-filing agreement is a consistency check, not corroboration")
    if out_of_scope:
        notes.append("out-of-scope NET_DEBT candidate(s) passed through unchanged (not validated, not guarded)")
    conflict = any(r in ("NET_DEBT_VALUE_CONFLICT", "CASH_VALUE_CONFLICT") for r in reasons)
    if conflict:
        outcome = "CONFLICT"
    elif "UNRECONCILED_COMBINED_DEBT_TOTAL" in reasons:
        outcome = "INSUFFICIENT"
    elif not surviving:
        outcome = "NONE"
    else:
        outcome = "RESOLVED"
    return {"outcome": outcome, "values": values, "reasons": reasons, "excluded": excluded,
            "notes": sorted(set(notes)), "candidates": len(candidates), "out_of_scope": len(out_of_scope)}


def _visible_documents(documents, t, mode):
    versions = documents.research_as_of(t) if mode == "RESEARCH" else documents.operational_replay_as_of(t)
    return {d.document_version_id for d in versions}


def net_debt_condition_r3(read, get, documents, mode, company, t, anchor, policy) -> dict:
    visible_documents = _visible_documents(documents, t, mode)
    dates = sorted({o.effective_at for o in read("NET_DEBT", company, t)})
    per_date = {d: assess_r3(read, get, visible_documents, documents, company, t, d, policy) for d in dates}
    at_anchor = per_date.get(anchor)
    if at_anchor and at_anchor["outcome"] in ("RESOLVED", "CONFLICT", "INSUFFICIENT"):
        condition = {"RESOLVED": "RESOLVED", "CONFLICT": "CONFLICT"}.get(at_anchor["outcome"], "INSUFFICIENT:UNRECONCILED_COMBINED_DEBT_TOTAL")
        return {**at_anchor, "condition": condition}
    elsewhere = any(a["outcome"] in ("RESOLVED", "CONFLICT") for d, a in per_date.items() if d != anchor)
    base = at_anchor or {"outcome": "NONE", "values": [], "reasons": [], "excluded": [], "notes": [], "candidates": 0, "out_of_scope": 0}
    return {**base, "condition": "INCOHERENT_SNAPSHOT" if elsewhere else "MISSING"}


# --------------------------------------------- synthetic construction ------------------------------------------

UTC = dt.timezone.utc
E = dt.datetime(2025, 12, 31, tzinfo=UTC)
PUB = {"K": dt.datetime(2026, 2, 20, 21, tzinfo=UTC), "Q": dt.datetime(2026, 5, 1, 21, tzinfo=UTC),
       "Q2": dt.datetime(2026, 8, 1, 21, tzinfo=UTC), "M": dt.datetime(2026, 2, 20, 21, tzinfo=UTC)}
REC = dt.datetime(2026, 9, 1, tzinfo=UTC)
T = dt.datetime(2026, 10, 1, tzinfo=UTC)
COMPANY = "DEBTCO"


class Builder:
    """Synthetic store built directly from production types. The repository's own provenance checks run on
    every add."""

    def __init__(self):
        from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
        from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
        self.documents = InMemorySourceDocumentRepository()
        self.metrics = InMemoryMetricObservationRepository(self.documents, InMemorySourceChunkRepository(self.documents))
        self.n = 0

    def document(self, key: str, source_type: str = SEC_DOCUMENT_TYPE) -> str:
        from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
        doc_id = f"SYNTH-DOC-{key}"
        if self.documents.get_version(doc_id) is None:
            raw = RawDocumentContent(f"synthetic {source_type} document {key}")
            self.documents.add(SourceDocument(
                document_version_id=doc_id, source_id=doc_id, source_type=source_type, document_location=f"synthetic:{key}",
                raw_content=raw, content_hash=raw.content_hash(), publicly_available_at=PUB[key], ingested_at=REC,
                recorded_at=REC))
        return doc_id

    def fact(self, metric_id, value, key, *, company=COMPANY, date=E, source_type=SEC_DOCUMENT_TYPE):
        from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory as C
        self.n += 1
        doc_id = self.document(key, source_type)
        o = MetricObservation(observation_id=f"F{self.n}-{metric_id}", metric_id=metric_id, company_id=company,
                              category=C.FACT, reported_value=float(value), effective_at=date,
                              publicly_available_at=PUB[key], ingested_at=REC, recorded_at=REC, source_id=doc_id)
        self.metrics.add(o)
        return o

    def derived(self, metric_id, value, inputs, *, company=COMPANY, date=E):
        from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory as C
        self.n += 1
        o = MetricObservation(observation_id=f"D{self.n}-{metric_id}", metric_id=metric_id, company_id=company,
                              category=C.DERIVED, reported_value=float(value), effective_at=date,
                              publicly_available_at=max(i.publicly_available_at for i in inputs), ingested_at=REC,
                              recorded_at=REC, derivation=DerivationInfo(
                                  input_observation_ids=tuple(i.observation_id for i in inputs),
                                  methodology_version="synthetic", formula="synthetic"))
        self.metrics.add(o)
        return o

    def r2_net_debt(self, key, ltdn, dc, cash):
        inputs = [self.fact("LONG_TERM_DEBT_NONCURRENT", ltdn, key), self.fact("DEBT_CURRENT", dc, key),
                  self.fact("CASH_AND_EQUIVALENTS", cash, key)]
        return self.derived("NET_DEBT", ltdn + dc - cash, inputs)


def _engine_control(metrics, t, date):
    """The engine's own net-debt resolution at the anchor (the call reverse_dcf.evaluate makes)."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.metrics import MetricValueCategory as C
    obs, reason, _note, _ids = rd._resolve_metric_fact_at(metrics, "NET_DEBT", COMPANY, t, date,
                                                          allowed_categories=frozenset({C.FACT, C.DERIVED}))
    return {"resolved": obs.reported_value if obs is not None else None, "reason": reason.value if reason else None}


def _control_agrees(engine: dict, current: dict) -> bool:
    if engine["resolved"] is not None:
        return current["outcome"] == "RESOLVED" and current["values"] == [engine["resolved"]]
    if engine["reason"] == "VALUE_CONFLICT":
        return current["outcome"] == "CONFLICT"
    return current["outcome"] == "NONE"


def run_case(build, mode="RESEARCH", t=T) -> dict:
    b = Builder()
    build(b)
    read = b.metrics.research_as_of if mode == "RESEARCH" else b.metrics.operational_replay_as_of
    vis = _visible_documents(b.documents, t, mode)
    current = assess_r3(read, b.metrics.get, vis, b.documents, COMPANY, t, E, POLICIES[0])
    full = assess_r3(read, b.metrics.get, vis, b.documents, COMPANY, t, E, POLICIES[-1])
    before = R2.assess(read, b.metrics.get, COMPANY, t, E, POLICIES[-1])  # Revision 2's model, unchanged
    engine = _engine_control(b.metrics, t, E) if mode == "RESEARCH" else None
    return {
        "engine_control_today": engine,
        "current_policy": {k: current[k] for k in ("outcome", "values")},
        "control_agrees": _control_agrees(engine, current) if engine else "no engine path for OPERATIONAL_REPLAY_AS_OF",
        "revision_2_FULL": {"outcome": before["outcome"], "values": before["values"], "guard": before["guard"],
                            "excluded": [e["reason"] for e in before["excluded"]]},
        "revision_3_FULL": {"outcome": full["outcome"], "values": full["values"], "reasons": full["reasons"],
                            "excluded": [e["reason"] for e in full["excluded"]], "notes": full["notes"]},
    }


def _a1(b):  # owner's exact case
    b.r2_net_debt("K", 700, 100, 200)
    b.r2_net_debt("Q", 800, 100, 200)
    b.fact(COMBINED, 850, "Q2")


def _b1(b):  # owner's exact case: DERIVED components, source_id None
    base = b.fact("SYNTH_BASE_INPUT", 1, "K")
    parts = [b.derived("LONG_TERM_DEBT_NONCURRENT", 700, [base]), b.derived("DEBT_CURRENT", 100, [base]),
             b.derived("CASH_AND_EQUIVALENTS", 200, [base])]
    b.derived("NET_DEBT", 600, parts)


CASES_R3 = {
    # 1. precedence (net-debt conflict, cash conflict and guard, alone and together)
    "A1 owner case: valid R2 600 (K) and 700 (Q), both cash 200; Q2 reports combined 850, no cash": (_a1, "CONFLICT",
        ["NET_DEBT_VALUE_CONFLICT", "UNRECONCILED_COMBINED_DEBT_TOTAL"]),
    "A2 value conflict + cash conflict + guard (Q2 combined 850 + cash 250)": (
        lambda b: (_a1(b), b.fact("CASH_AND_EQUIVALENTS", 250, "Q2")), "CONFLICT",
        ["NET_DEBT_VALUE_CONFLICT", "CASH_VALUE_CONFLICT", "UNRECONCILED_COMBINED_DEBT_TOTAL"]),
    "A3 cash conflict + guard, one candidate (K 600; Q2 combined 850 + cash 250)": (
        lambda b: (b.r2_net_debt("K", 700, 100, 200), b.fact(COMBINED, 850, "Q2"), b.fact("CASH_AND_EQUIVALENTS", 250, "Q2")),
        "CONFLICT", ["CASH_VALUE_CONFLICT", "UNRECONCILED_COMBINED_DEBT_TOTAL"]),
    "A4 value conflict; combined 800 reconciles K (debt 800) but not Q (debt 900)": (
        lambda b: (b.r2_net_debt("K", 700, 100, 200), b.r2_net_debt("Q", 800, 100, 200), b.fact(COMBINED, 800, "Q2")),
        "CONFLICT", ["NET_DEBT_VALUE_CONFLICT", "UNRECONCILED_COMBINED_DEBT_TOTAL"]),
    "A5 guard only (K 600; Q2 combined 850, no cash)": (
        lambda b: (b.r2_net_debt("K", 700, 100, 200), b.fact(COMBINED, 850, "Q2")), "INSUFFICIENT", ["UNRECONCILED_COMBINED_DEBT_TOTAL"]),
    "A6 value conflict only, no combined total": (
        lambda b: (b.r2_net_debt("K", 700, 100, 200), b.r2_net_debt("Q", 800, 100, 200)), "CONFLICT", ["NET_DEBT_VALUE_CONFLICT"]),
    "A7 cash conflict only, combined total equal to the debt sum (K 600; Q2 combined 800 + cash 250)": (
        lambda b: (b.r2_net_debt("K", 700, 100, 200), b.fact(COMBINED, 800, "Q2"), b.fact("CASH_AND_EQUIVALENTS", 250, "Q2")),
        "CONFLICT", ["CASH_VALUE_CONFLICT"]),
    # 2. binding and component roles
    "B1 owner case: DERIVED components (source_id None) -> DERIVED NET_DEBT 600": (_b1, "NONE", []),
    "B2 FACT components bound to a non-SEC document type": (
        lambda b: b.derived("NET_DEBT", 600, [b.fact("LONG_TERM_DEBT_NONCURRENT", 700, "M", source_type="MANUAL_UPLOAD"),
                                              b.fact("DEBT_CURRENT", 100, "M", source_type="MANUAL_UPLOAD"),
                                              b.fact("CASH_AND_EQUIVALENTS", 200, "M", source_type="MANUAL_UPLOAD")]), "NONE", []),
    "B3 inputs from two filings (debt in K, cash in Q)": (
        lambda b: b.derived("NET_DEBT", 600, [b.fact("LONG_TERM_DEBT_NONCURRENT", 700, "K"), b.fact("DEBT_CURRENT", 100, "K"),
                                              b.fact("CASH_AND_EQUIVALENTS", 200, "Q")]), "NONE", []),
    "B4 an input belongs to another company": (
        lambda b: b.derived("NET_DEBT", 600, [b.fact("LONG_TERM_DEBT_NONCURRENT", 700, "K", company="OTHERCO"),
                                              b.fact("DEBT_CURRENT", 100, "K"), b.fact("CASH_AND_EQUIVALENTS", 200, "K")]), "NONE", []),
    "B5 an input is dated to another balance-sheet date": (
        lambda b: b.derived("NET_DEBT", 600, [b.fact("LONG_TERM_DEBT_NONCURRENT", 700, "K", date=dt.datetime(2025, 9, 30, tzinfo=UTC)),
                                              b.fact("DEBT_CURRENT", 100, "K"), b.fact("CASH_AND_EQUIVALENTS", 200, "K")]), "NONE", []),
    "B6 a non-finite input (NaN) under a finite NET_DEBT": (
        lambda b: b.derived("NET_DEBT", 600, [b.fact("LONG_TERM_DEBT_NONCURRENT", float("nan"), "K"),
                                              b.fact("DEBT_CURRENT", 100, "K"), b.fact("CASH_AND_EQUIVALENTS", 200, "K")]), "NONE", []),
    "B7 two cash inputs": (
        lambda b: b.derived("NET_DEBT", 600, [b.fact("LONG_TERM_DEBT_NONCURRENT", 700, "K"), b.fact("DEBT_CURRENT", 100, "K"),
                                              b.fact("CASH_AND_EQUIVALENTS", 200, "K"),
                                              b.fact("CASH_AND_EQUIVALENTS_INCL_DISCONTINUED_OPERATIONS", 0, "K")]), "NONE", []),
    "B8 an extra debt input beyond R2": (
        lambda b: b.derived("NET_DEBT", 640, [b.fact("LONG_TERM_DEBT_NONCURRENT", 700, "K"), b.fact("DEBT_CURRENT", 100, "K"),
                                              b.fact("SHORT_TERM_BORROWINGS", 40, "K"), b.fact("CASH_AND_EQUIVALENTS", 200, "K")]), "NONE", []),
    "B9 DERIVED components cannot make an R1 basis consistent (combined 800 + cash in K; DERIVED R2 parts equal)": (
        lambda b: (b.derived("NET_DEBT", 600, [b.fact(COMBINED, 800, "K"), b.fact("CASH_AND_EQUIVALENTS", 200, "K")]),
                   b.derived("LONG_TERM_DEBT_NONCURRENT", 700, [b.fact("SYNTH_BASE_INPUT", 1, "K")]),
                   b.derived("DEBT_CURRENT", 100, [b.fact("SYNTH_BASE_INPUT", 1, "K")])), "NONE", []),
    "B10 out of scope: FACT NET_DEBT 650 (filer-disclosed) with a different combined total visible -- passed through": (
        lambda b: (b.fact("NET_DEBT", 650, "K"), b.fact(COMBINED, 900, "K")), "RESOLVED", []),
    "B11 out of scope: DERIVED NET_DEBT from non-component inputs -- passed through": (
        lambda b: b.derived("NET_DEBT", 500, [b.fact("OTHER_PRODUCER_DEBT", 700, "K"), b.fact("OTHER_PRODUCER_CASH", 200, "K")]),
        "RESOLVED", []),
    "B12 out-of-scope FACT 650 and an in-scope valid R2 600 disagree -- the conflict is kept": (
        lambda b: (b.fact("NET_DEBT", 650, "Q"), b.r2_net_debt("K", 700, 100, 200)), "CONFLICT", ["NET_DEBT_VALUE_CONFLICT"]),
}


def synthetic_r3() -> dict:
    out = {}
    for name, (build, expected_outcome, expected_reasons) in CASES_R3.items():
        result = run_case(build)
        r3 = result["revision_3_FULL"]
        result["expected_revision_3"] = [expected_outcome, expected_reasons]
        result["as_expected"] = r3["outcome"] == expected_outcome and r3["reasons"] == expected_reasons
        out[name] = result
    return out


def revision_2_cases_under_r3() -> dict:
    """Revision 2's 17 cases (production producer), re-run under the Revision 3 model."""
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    out = {}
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
        results = []
        for mode, t, expected, expected_values in queries:
            read = metrics.research_as_of if mode == "RESEARCH" else metrics.operational_replay_as_of
            vis = _visible_documents(docs, t, mode)
            current = assess_r3(read, metrics.get, vis, docs, "DEBTCO", t, R2.E, POLICIES[0])
            full = assess_r3(read, metrics.get, vis, docs, "DEBTCO", t, R2.E, POLICIES[-1])
            engine = None
            if mode == "RESEARCH":
                from investment_engine.expectations import reverse_dcf as rd
                from investment_engine.point_in_time.metrics import MetricValueCategory as C
                obs, reason, _n, _i = rd._resolve_metric_fact_at(metrics, "NET_DEBT", "DEBTCO", t, R2.E,
                                                                 allowed_categories=frozenset({C.FACT, C.DERIVED}))
                engine = {"resolved": obs.reported_value if obs else None, "reason": reason.value if reason else None}
            results.append({
                "mode": mode, "t": t.isoformat(), "engine_control_today": engine,
                "control_agrees": _control_agrees(engine, current) if engine else "no engine path for OPERATIONAL_REPLAY_AS_OF",
                "revision_2_expected": [expected, expected_values],
                "revision_3_FULL": {"outcome": full["outcome"], "values": full["values"], "reasons": full["reasons"],
                                    "excluded": [e["reason"] for e in full["excluded"]]},
                "same_outcome_as_revision_2": full["outcome"] == expected,
            })
        out[case_id] = {"description": description, "queries": results}
    return out


# ------------------------------------------------- real data ---------------------------------------------------

def real_data_r3() -> dict:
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
    out = {}
    for layout in ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST"):
        rows = {}
        for ticker, cik in sorted(s0b3.SAMPLE.items()):
            docs, chunks, metrics, identities = R2._store(ticker, cik, responses, accepted, layout)
            issuer_rows = []
            for base_row, as_of in zip(baseline["issuers"][ticker]["rows"], s0b3.GRID):
                engine = ReverseDCFEngine(
                    metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                    data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                    methodology_version="methodology_v2.4", run_id=f"E-{layout}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                    period_identities=identities,
                )
                gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
                anchor = max(d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                         rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d)
                rev = base_row["conditions"]["revenue"]["reason"]
                shares = base_row["conditions"]["diluted_shares"]["reason"]
                row = {"as_of": as_of.date().isoformat(), "engine": gap.gap_status.value}
                for policy in POLICIES:
                    nd = net_debt_condition_r3(metrics.research_as_of, metrics.get, docs, "RESEARCH", ticker, as_of, anchor, policy)
                    status, primary = R2.compose(rev, shares, nd)
                    row[policy.name] = {"status": status, "net_debt": nd["condition"], "reasons": nd["reasons"],
                                        "excluded": sorted({e["reason"] for e in nd["excluded"]})}
                issuer_rows.append(row)
            rows[ticker] = issuer_rows
        out[layout] = rows
    return out


def summarize_real_r3(real: dict, r2_rows: dict) -> dict:
    summary = {"controls": {}, "status_counts": {}, "layout_independence": {}, "differences_from_revision_2": {},
               "attribution": {}}
    for layout, rows in real.items():
        flat = [(t, r) for t, rs in rows.items() for r in rs]
        summary["controls"][layout] = all(r["CURRENT"]["status"] == r["engine"] for _, r in flat)
        for policy in POLICIES:
            summary["status_counts"][f"{layout}|{policy.name}"] = dict(sorted(Counter(r[policy.name]["status"] for _, r in flat).items()))
        diffs = Counter()
        for t, rs in rows.items():
            for r, old in zip(rs, r2_rows[layout][t]):
                for policy in POLICIES:
                    if r[policy.name]["status"] != old[policy.name]["status"]:
                        diffs[f"{policy.name}|{t}: {old[policy.name]['status']} -> {r[policy.name]['status']}"] += 1
        summary["differences_from_revision_2"][layout] = dict(sorted(diffs.items()))
        attribution = Counter()
        for t, r in flat:
            previous = r["CURRENT"]
            for policy in POLICIES[1:]:
                current = r[policy.name]
                if (current["status"], current["net_debt"]) != (previous["status"], previous["net_debt"]):
                    attribution[f"{policy.name} vs previous|{t}|{previous['status']}:{previous['net_debt']} -> "
                                f"{current['status']}:{current['net_debt']} (excluded: {'/'.join(current['excluded']) or '-'}; "
                                f"reasons: {'/'.join(current['reasons']) or '-'})"] += 1
                previous = current
        summary["attribution"][layout] = dict(sorted(attribution.items()))
    for policy in POLICIES:
        ref = [(t, r["as_of"], r[policy.name]["status"], r[policy.name]["net_debt"]) for t, rs in real["SINGLE"].items() for r in rs]
        summary["layout_independence"][policy.name] = {
            layout: ref == [(t, r["as_of"], r[policy.name]["status"], r[policy.name]["net_debt"]) for t, rs in rows.items() for r in rs]
            for layout, rows in real.items()}
    return summary


def main() -> None:
    r2_raw = R2_OUT.read_bytes()
    r2 = json.loads(r2_raw)
    demos = synthetic_r3()
    r2_cases = revision_2_cases_under_r3()
    real = real_data_r3()
    summary = summarize_real_r3(real, r2["real_data_rows"])
    failures = [n for n, v in demos.items() if not v["as_expected"]]
    control_failures = [n for n, v in demos.items() if v["control_agrees"] is False] + [
        f"{c}:{q['t']}" for c, v in r2_cases.items() for q in v["queries"] if q["control_agrees"] is False]
    changed_r2_cases = [f"{c}:{q['mode']}@{q['t']}" for c, v in r2_cases.items() for q in v["queries"] if not q["same_outcome_as_revision_2"]]
    out = {
        "label": "S0 data-blocker investigation, part E (APPENDED; RFC Revision 3). UNIMPLEMENTED reference model. "
                 "Revision 2's script and output are unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "inputs_sha256": {"contract_simulation.py": hashlib.sha256((HERE / "contract_simulation.py").read_bytes()).hexdigest(),
                          "contract_simulation.json": hashlib.sha256(r2_raw).hexdigest(),
                          "baseline_inventory.json": hashlib.sha256((HERE / "baseline_inventory.json").read_bytes()).hexdigest()},
        "defect_demonstrations_and_cases": demos, "case_failures": failures, "engine_control_failures": control_failures,
        "revision_2_cases_under_revision_3": r2_cases, "revision_2_cases_with_a_changed_outcome": changed_r2_cases,
        "real_data_summary": summary, "real_data_rows": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"case_failures": failures, "engine_control_failures": control_failures,
                      "revision_2_cases_with_a_changed_outcome": changed_r2_cases}, indent=1))
    for name, v in demos.items():
        print(name[:70], "| engine:", v["engine_control_today"], "| R2:", v["revision_2_FULL"]["outcome"], v["revision_2_FULL"]["values"],
              "| R3:", v["revision_3_FULL"]["outcome"], v["revision_3_FULL"]["values"], v["revision_3_FULL"]["reasons"], v["revision_3_FULL"]["excluded"])
    print(json.dumps({k: summary[k] for k in ("controls", "status_counts", "layout_independence", "differences_from_revision_2")}, indent=1))
    if failures or control_failures:
        raise SystemExit("Revision 3 cases or engine controls failed")


if __name__ == "__main__":
    main()
