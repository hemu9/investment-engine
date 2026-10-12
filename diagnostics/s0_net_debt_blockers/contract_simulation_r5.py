"""S0 data-blocker investigation, part G: RFC Revision 5, the decision-6 comparison. APPENDED: parts A-F and
their outputs are read only and never rewritten.

UNIMPLEMENTED reference models. Nothing here is production behaviour, nothing is persisted, and production
modules run unmodified.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation_r5.py

Writes `contract_simulation_r5.json` (deterministic; a rerun must reproduce it byte for byte).

Two treatments of a candidate that C1 excludes while its value is finite are compared. (Invalid-valued
candidates are never excluded; Revision 4's retention rule is unchanged in both.)

**EXCLUDE (Revision 4, unchanged).** The excluded candidate is removed from the evaluation. Its exclusion
reason is reported.

**COMPARISON_ONLY (the owner's conservative alternative).** The excluded candidate stays a comparison-only claim:
- **Disagreement detection.** The engine's own comparison (`reverse_dcf._values_conflict`, the check
  `_resolve_group` performs first) runs over every visible candidate at the date, in repository read order,
  including comparison-only claims. A difference yields CONFLICTING_EVIDENCE, recording both claims and the
  exclusion reasons. Because the engine checks for a conflict first, a conflict takes precedence over
  NON_NUMERIC exactly as it does today.
- **Valuation input.** Without a conflict, the input is resolved by the engine's own `_resolve_group` over
  permitted candidates only. Permitted means validated in-scope candidates, out-of-scope candidates, and
  retained invalid-valued candidates. Representative selection and the numeric check therefore stay the
  engine's, within the permitted group.
- **What a comparison-only claim never does:** supply the value, establish agreement, or become the
  representative. Equality with a permitted candidate does not validate it.
- **Only comparison-only claims, and they agree:** INSUFFICIENT_EVIDENCE (`NET_DEBT_NOT_REVALIDATED`). Their
  value is never used.
- **Guard and cash check:** unchanged. They use validated candidates, and are reported in addition to any
  conflict.

**Reads.** Every read uses the repository's point-in-time queries, keeping the shared revision resolver and
adding no preference among independent claims.

**Outputs:**
- **Synthetic cases:** the six owner-specified outcomes, V21, invalid values, guard plus conflict, and
  public-availability and recorded-time boundaries. Each has an engine control on the CURRENT policy, and
  any mismatch fails the run.
- **The three real-data ingestion layouts:** N1P, N1P_C1 and FULL under both treatments. They include:
  - an engine control on every row;
  - counts and row-level differences between the treatments;
  - UNH's three affected rows;
  - layout dependence, with the comparison-only claims behind each layout-specific outcome. Those claims are
    derivations the producer stored under a particular ingestion history, which is distinct from C09's
    never-persisted values.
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

OUT = HERE / "contract_simulation_r5.json"


def _local(name: str):
    spec = importlib.util.spec_from_file_location(f"s0_net_debt_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


R4 = _local("contract_simulation_r4")  # Revision 4, unchanged
R3, R2 = R4.R3, R4.R2
POLICIES = R2.POLICIES
TREATMENTS = ("EXCLUDE", "COMPARISON_ONLY")
UNH_ROWS = ("2022-07-01", "2022-10-01", "2023-01-01")


def _jsonable(v):
    return repr(v) if isinstance(v, float) and not math.isfinite(v) else v


def assess_r5(read, get, visible_documents, documents, company, t, date, policy, treatment) -> dict:
    """Revision 4's assessment (EXCLUDE), or the comparison-only alternative built on its exclusions."""
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.metrics import MetricValueCategory as C
    r4 = R4.assess_r4(read, get, visible_documents, documents, company, t, date, policy)
    excluded = {e["id"]: e for e in r4["excluded"]}  # finite-valued exclusions only (Revision 4 retains invalid values)
    visible = [o for o in read("NET_DEBT", company, t) if o.effective_at == date and o.category in (C.FACT, C.DERIVED)]
    base = {**r4, "comparison_only_claims": [], "permitted": len(visible) - len(excluded)}
    if treatment == "EXCLUDE" or not excluded:
        return base
    claims = [{"id": o.observation_id, "value": _jsonable(o.reported_value), "exclusion": excluded[o.observation_id]["reason"]}
              for o in visible if o.observation_id in excluded]
    conflict = rd._values_conflict([o.reported_value for o in visible])  # the engine's own comparison, all claims
    reasons = [r for r in r4["reasons"] if r not in ("NET_DEBT_VALUE_CONFLICT", "NON_NUMERIC")]
    permitted = [o for o in visible if o.observation_id not in excluded]
    if conflict:
        reasons = ["NET_DEBT_VALUE_CONFLICT"] + reasons   # conflict first, as the engine checks it first
        outcome, value = "CONFLICT", None
    elif not permitted:
        reasons = reasons + ["NET_DEBT_NOT_REVALIDATED"]
        outcome, value = ("CONFLICT" if "CASH_VALUE_CONFLICT" in reasons else "INSUFFICIENT"), None
    else:
        return {**base, "comparison_only_claims": claims}  # no disagreement: Revision 4's result from permitted candidates
    return {**r4, "outcome": outcome, "resolved_value": value, "reasons": reasons, "comparison_only_claims": claims,
            "permitted": len(permitted)}


def net_debt_condition_r5(read, get, documents, mode, company, t, anchor, policy, treatment) -> dict:
    visible_documents = R3._visible_documents(documents, t, mode)
    dates = sorted({o.effective_at for o in read("NET_DEBT", company, t)})
    per_date = {d: assess_r5(read, get, visible_documents, documents, company, t, d, policy, treatment) for d in dates}
    at_anchor = per_date.get(anchor)
    if at_anchor and (at_anchor["survivors"] or at_anchor["outcome"] in ("CONFLICT", "INSUFFICIENT")):
        if at_anchor["outcome"] == "RESOLVED":
            condition = "RESOLVED"
        elif at_anchor["outcome"] == "CONFLICT":
            condition = "CONFLICT"
        else:
            condition = "INSUFFICIENT:" + at_anchor["reasons"][0]
        return {**at_anchor, "condition": condition}
    elsewhere = any(a["survivors"] or a["comparison_only_claims"] for d, a in per_date.items() if d != anchor)
    base = at_anchor or {"outcome": "NONE", "resolved_value": None, "reasons": [], "excluded": [], "retained_invalid": [],
                         "notes": [], "survivors": 0, "comparison_only_claims": []}
    return {**base, "condition": "INCOHERENT_SNAPSHOT" if elsewhere else "MISSING"}


# ------------------------------------------------ synthetic cases ----------------------------------------------

UTC = dt.timezone.utc
REC_LATE = dt.datetime(2026, 9, 15, tzinfo=UTC)


class Builder(R4.Builder):
    def excluded_claim(self, value, key="K", recorded_at=None):
        """A finite in-scope NET_DEBT that C1 excludes (its components are DERIVED: INPUT_NOT_FACT)."""
        from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory as C
        rec = recorded_at or R3.REC
        base = self._fact_at("SYNTH_BASE_INPUT", 1.0, key, rec)
        parts = [self._derived_at(m, v, [base], rec) for m, v in
                 (("LONG_TERM_DEBT_NONCURRENT", 700.0), ("DEBT_CURRENT", 100.0), ("CASH_AND_EQUIVALENTS", 200.0))]
        return self._derived_at("NET_DEBT", float(value), parts, rec)

    def _fact_at(self, metric_id, value, key, rec):
        from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory as C
        self.n += 1
        o = MetricObservation(observation_id=f"F{self.n:03d}-{metric_id}", metric_id=metric_id, company_id=R3.COMPANY,
                              category=C.FACT, reported_value=value, effective_at=R3.E, publicly_available_at=R3.PUB[key],
                              ingested_at=rec, recorded_at=rec, source_id=self.document(key))
        self.metrics.add(o)
        return o

    def _derived_at(self, metric_id, value, inputs, rec):
        from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory as C
        self.n += 1
        o = MetricObservation(observation_id=f"D{self.n:03d}-{metric_id}", metric_id=metric_id, company_id=R3.COMPANY,
                              category=C.DERIVED, reported_value=value, effective_at=R3.E,
                              publicly_available_at=max(i.publicly_available_at for i in inputs), ingested_at=rec,
                              recorded_at=rec, derivation=DerivationInfo(
                                  input_observation_ids=tuple(i.observation_id for i in inputs),
                                  methodology_version="synthetic", formula="synthetic"))
        self.metrics.add(o)
        return o

    def usable_600(self, key="K"):
        return self.raw_derived("NET_DEBT", 600.0, self.valid_r2_inputs(key))


T_BEFORE_Q = dt.datetime(2026, 4, 1, tzinfo=UTC)      # Q (public 2026-05-01) not yet public
T_BETWEEN = dt.datetime(2026, 9, 10, tzinfo=UTC)       # after REC (2026-09-01), before REC_LATE
T_AFTER = dt.datetime(2026, 10, 1, tzinfo=UTC)

# name -> (build, [(mode, t, expected EXCLUDE outcome/value, expected COMPARISON_ONLY outcome/value/reasons)])
CASES = {
    "D1 usable 600 and an excluded finite 650": (
        lambda b: (b.usable_600(), b.excluded_claim(650)),
        [("RESEARCH", T_AFTER, ("RESOLVED", 600.0), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
    "D2 usable 600 and an excluded finite 600": (
        lambda b: (b.usable_600(), b.excluded_claim(600)),
        [("RESEARCH", T_AFTER, ("RESOLVED", 600.0), ("RESOLVED", 600.0, []))]),
    "D3 only one excluded finite candidate (600)": (
        lambda b: b.excluded_claim(600),
        [("RESEARCH", T_AFTER, ("NONE", None), ("INSUFFICIENT", None, ["NET_DEBT_NOT_REVALIDATED"]))]),
    "D4 two excluded finite candidates, 600 and 650": (
        lambda b: (b.excluded_claim(600), b.excluded_claim(650, "Q")),
        [("RESEARCH", T_AFTER, ("NONE", None), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
    "D5 two excluded finite candidates, both 600": (
        lambda b: (b.excluded_claim(600), b.excluded_claim(600, "Q")),
        [("RESEARCH", T_AFTER, ("NONE", None), ("INSUFFICIENT", None, ["NET_DEBT_NOT_REVALIDATED"]))]),
    "D6 retained invalid (in-scope NaN, valid inputs) and an excluded finite 600": (
        lambda b: (b.raw_derived("NET_DEBT", float("nan"), b.valid_r2_inputs("K")), b.excluded_claim(600, "Q")),
        [("RESEARCH", T_AFTER, ("INSUFFICIENT", None), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
    "D7 out-of-scope FACT 'x' (invalid) and an excluded finite 600": (
        lambda b: (b.raw_fact("NET_DEBT", "x", "K"), b.excluded_claim(600, "Q")),
        [("RESEARCH", T_AFTER, ("INSUFFICIENT", None), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
    "D8 out-of-scope FACT NaN alone, no excluded claim (control: NON_NUMERIC kept)": (
        lambda b: b.raw_fact("NET_DEBT", float("nan"), "K"),
        [("RESEARCH", T_AFTER, ("INSUFFICIENT", None), ("INSUFFICIENT", None, ["NON_NUMERIC"]))]),
    "D9 guard alongside a conflict: usable 600 (debt 800), excluded 650, combined 850 (Q2)": (
        lambda b: (b.usable_600(), b.excluded_claim(650, "Q"), b.fact(R3.COMBINED, 850, "Q2")),
        [("RESEARCH", T_AFTER, ("INSUFFICIENT", None), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT", "UNRECONCILED_COMBINED_DEBT_TOTAL"]))]),
    "D10 V21: excluded finite 600 (DERIVED components) beside out-of-scope FACT 650": (
        lambda b: (b.excluded_claim(600), b.raw_fact("NET_DEBT", 650.0, "Q")),
        [("RESEARCH", T_AFTER, ("RESOLVED", 650.0), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
    "D11 public-availability boundary: excluded 650 bound to Q (public 2026-05-01) beside usable 600 (K)": (
        lambda b: (b.usable_600(), b.excluded_claim(650, "Q")),
        [("RESEARCH", T_BEFORE_Q, ("RESOLVED", 600.0), ("RESOLVED", 600.0, [])),
         ("RESEARCH", T_AFTER, ("RESOLVED", 600.0), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
    "D12 recorded-time boundary: excluded 650 recorded 2026-09-15 beside usable 600 recorded 2026-09-01": (
        lambda b: (b.usable_600(), b.excluded_claim(650, "K", recorded_at=REC_LATE)),
        [("OPERATIONAL", T_BETWEEN, ("RESOLVED", 600.0), ("RESOLVED", 600.0, [])),
         ("OPERATIONAL", T_AFTER, ("RESOLVED", 600.0), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"])),
         ("RESEARCH", T_BETWEEN, ("RESOLVED", 600.0), ("CONFLICT", None, ["NET_DEBT_VALUE_CONFLICT"]))]),
}


def synthetic() -> tuple[dict, list]:
    out, failures = {}, []
    full = POLICIES[-1]
    for name, (build, queries) in CASES.items():
        b = Builder()
        build(b)
        results = []
        for mode, t, exp_exclude, exp_alt in queries:
            read = b.metrics.research_as_of if mode == "RESEARCH" else b.metrics.operational_replay_as_of
            exclude = net_debt_condition_r5(read, b.metrics.get, b.documents, mode, R3.COMPANY, t, R3.E, full, "EXCLUDE")
            alt = net_debt_condition_r5(read, b.metrics.get, b.documents, mode, R3.COMPANY, t, R3.E, full, "COMPARISON_ONLY")

            def summary(r):
                outcome = "NONE" if r["condition"] in ("MISSING", "INCOHERENT_SNAPSHOT") else r["outcome"]
                return outcome, (r["resolved_value"] if r["condition"] == "RESOLVED" else None)
            ex_ok = summary(exclude) == exp_exclude
            alt_ok = summary(alt) == exp_alt[:2] and alt["reasons"] == exp_alt[2]
            entry = {"mode": mode, "t": t.isoformat(),
                     "EXCLUDE": {"outcome": summary(exclude)[0], "value": _jsonable(summary(exclude)[1]), "reasons": exclude["reasons"],
                                 "excluded": [e["reason"] for e in exclude["excluded"]]},
                     "COMPARISON_ONLY": {"outcome": summary(alt)[0], "value": _jsonable(summary(alt)[1]), "reasons": alt["reasons"],
                                         "comparison_only_claims": alt["comparison_only_claims"]},
                     "expected": {"EXCLUDE": list(exp_exclude), "COMPARISON_ONLY": list(exp_alt)},
                     "as_expected": ex_ok and alt_ok}
            if not (ex_ok and alt_ok):
                failures.append(f"{name} {mode}@{t.isoformat()}: not as stated")
            if mode == "RESEARCH":
                engine = R4._engine_at(b.metrics, R3.COMPANY, t, R3.E)
                current = R4._as_engine(net_debt_condition_r5(read, b.metrics.get, b.documents, mode, R3.COMPANY, t, R3.E,
                                                              POLICIES[0], "COMPARISON_ONLY"))
                entry["engine_today"] = {k: _jsonable(v) for k, v in engine.items()}
                entry["CURRENT_matches_engine"] = R4._same(engine, current)
                if not entry["CURRENT_matches_engine"]:
                    failures.append(f"{name} {mode}@{t.isoformat()}: CURRENT != engine")
            else:
                entry["engine_today"] = "no engine path for OPERATIONAL_REPLAY_AS_OF"
            results.append(entry)
        out[name] = results
    return out, failures


# ------------------------------------------------- real data ---------------------------------------------------

def real_data() -> tuple[dict, list]:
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
                    methodology_version="methodology_v2.4", run_id=f"G-{layout}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                    period_identities=identities,
                )
                gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
                anchor = max(d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                         rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d)
                rev = base_row["conditions"]["revenue"]["reason"]
                shares = base_row["conditions"]["diluted_shares"]["reason"]
                row = {"as_of": as_of.date().isoformat(), "anchor": anchor.date().isoformat(), "engine": gap.gap_status.value}
                current = net_debt_condition_r5(metrics.research_as_of, metrics.get, docs, "RESEARCH", ticker, as_of, anchor,
                                                POLICIES[0], "EXCLUDE")
                status, _p = R2.compose(rev, shares, current)
                if status != gap.gap_status.value or not R4._same(R4._engine_at(metrics, ticker, as_of, anchor), R4._as_engine(current)):
                    failures.append(f"{layout}|{ticker}|{row['as_of']}: CURRENT != engine")
                for policy in POLICIES[1:]:
                    for treatment in TREATMENTS:
                        nd = net_debt_condition_r5(metrics.research_as_of, metrics.get, docs, "RESEARCH", ticker, as_of, anchor,
                                                   policy, treatment)
                        status, _p = R2.compose(rev, shares, nd)
                        row[f"{policy.name}|{treatment}"] = {
                            "status": status, "net_debt": nd["condition"], "reasons": nd["reasons"],
                            "excluded": sorted({e["reason"] for e in nd["excluded"]}),
                            "comparison_only_claims": nd["comparison_only_claims"]}
                issuer_rows.append(row)
            rows[ticker] = issuer_rows
        out[layout] = rows
    return out, failures


def summarize(real: dict) -> dict:
    keys = [f"{p.name}|{t}" for p in POLICIES[1:] for t in TREATMENTS]
    summary = {"status_counts": {}, "treatment_differences": {}, "layout_independence": {}, "layout_dependent_rows": {},
               "unh_three_rows": {}}
    for layout, rows in real.items():
        flat = [(t, r) for t, rs in rows.items() for r in rs]
        for k in keys:
            summary["status_counts"][f"{layout}|{k}"] = dict(sorted(Counter(r[k]["status"] for _, r in flat).items()))
        diffs = Counter()
        for t, r in flat:
            for p in POLICIES[1:]:
                a, b = r[f"{p.name}|EXCLUDE"], r[f"{p.name}|COMPARISON_ONLY"]
                if (a["status"], a["net_debt"]) != (b["status"], b["net_debt"]):
                    reasons = sorted({c["exclusion"] for c in b["comparison_only_claims"]})
                    diffs[f"{p.name}|{t}: {a['status']}:{a['net_debt']} -> {b['status']}:{b['net_debt']} "
                          f"(comparison-only claim exclusion: {'/'.join(reasons) or '-'})"] += 1
        summary["treatment_differences"][layout] = dict(sorted(diffs.items()))
        summary["unh_three_rows"][layout] = {r["as_of"]: {k: [r[k]["status"], r[k]["net_debt"]] for k in keys}
                                             for r in rows["UNH"] if r["as_of"] in UNH_ROWS}
    for k in keys:
        ref = {(t, r["as_of"]): (r[k]["status"], r[k]["net_debt"]) for t, rs in real["SINGLE"].items() for r in rs}
        summary["layout_independence"][k] = {}
        dependent = Counter()
        for layout, rows in real.items():
            same = True
            for t, rs in rows.items():
                for r in rs:
                    if (r[k]["status"], r[k]["net_debt"]) != ref[(t, r["as_of"])]:
                        same = False
                        claims = sorted({(c["exclusion"]) for c in r[k]["comparison_only_claims"]})
                        dependent[f"{layout}|{t}: SINGLE {ref[(t, r['as_of'])][0]} -> {r[k]['status']}:{r[k]['net_debt']} "
                                  f"(comparison-only claims stored in this layout: {'/'.join(claims) or '-'})"] += 1
            summary["layout_independence"][k][layout] = same
        summary["layout_dependent_rows"][k] = dict(sorted(dependent.items()))
    return summary


def main() -> None:
    synth, synth_failures = synthetic()
    real, real_failures = real_data()
    summary = summarize(real)
    failures = synth_failures + real_failures
    out = {
        "label": "S0 data-blocker investigation, part G (APPENDED; RFC Revision 5): decision-6 comparison of EXCLUDE "
                 "(Revision 4) and COMPARISON_ONLY. UNIMPLEMENTED reference models. Earlier scripts and outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "inputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in (
            "contract_simulation_r4.py", "contract_simulation_r4.json", "contract_simulation_r3.py", "contract_simulation.py",
            "baseline_inventory.json")},
        "failures": failures, "synthetic_cases": synth, "real_data_summary": summary, "real_data_rows": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"failures": failures}, indent=1))
    for name, results in synth.items():
        for q in results:
            print(name[:58].ljust(58), q["mode"][:4], q["t"][:10], "| EXCLUDE", q["EXCLUDE"]["outcome"], q["EXCLUDE"]["value"],
                  "| ALT", q["COMPARISON_ONLY"]["outcome"], q["COMPARISON_ONLY"]["value"], q["COMPARISON_ONLY"]["reasons"])
    print(json.dumps(summary["status_counts"], indent=0))
    print(json.dumps({k: summary[k] for k in ("treatment_differences", "layout_independence", "layout_dependent_rows", "unh_three_rows")}, indent=1))
    if failures:
        raise SystemExit(f"failures: {failures}")


if __name__ == "__main__":
    main()
