"""S0 data-blocker investigation, part D. APPENDED: parts A-C and their outputs (`baseline_inventory.json`,
`fetch_manifest.json`, `filing_evidence.json`) are read only and never rewritten.

UNIMPLEMENTED reference model of the revised net-debt contract (RFC Revision 2: N1', C1, N1b). It is simulated
on #24's DEVELOPMENT data and on synthetic cases. Nothing here is production behaviour, nothing is persisted,
and production modules run unmodified.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/contract_simulation.py

Writes `contract_simulation.json` (deterministic; a rerun must reproduce it byte for byte). It contains five
parts.

1. **Reproduction.** Recomputes part C's N1-only counterfactual (P-D) and requires it to equal the stored
   result.

2. **Real data, three ingestion layouts**, each into a fresh store, with production unchanged:
   - SINGLE: one run, as in parts A-C;
   - COMBINED_FIRST: run 1 omits the five debt-component concepts; run 2 supplies them with cash;
   - COMPONENTS_FIRST: run 1 omits the combined total; run 2 supplies it with cash.

   For each layout it records:
   - the real engine's statuses (today's behaviour);
   - the statuses under four consumption policies, applied to the SAME store without changing it:
     - CURRENT: no rule;
     - N1P: corroboration-only R1;
     - N1P_C1: N1P plus re-validation;
     - FULL: N1P_C1 plus the N1b guard.

   A row's status is composed from the engine's own unchanged revenue and diluted-share resolution, together
   with the reference model's net-debt condition at the anchor. Control: CURRENT must reproduce the real
   engine on every row of every layout.

3. **Attribution.** Every row whose status changes is attributed to the rule that changed it.

4. **Evidence basis per assigned row.** Each assigned row is labelled FILING_QUOTED_AT_THIS_ANCHOR (a verified
   quote from a filing visible at that row, in a column dated to the anchor) or CAPTURED_FACT_PATTERN_ONLY.

5. **Synthetic cases.** These run on the production producer: partial ingestion in both orders, later
   conflicting components, identical replay, public-availability and recorded-time boundaries, and N1b
   equality, disagreement and missing-evidence cases. Each records today's outcome and the FULL outcome, and
   asserts the FULL outcome stated in the RFC.

Binding rule used by the reference model: a component belongs to filing document D if its `source_id` is
D's `SourceDocument` reference. That is reference identity; no id is parsed. Rule and representation
membership come only from typed fields (`metric_id`, `category`, `effective_at`, `reported_value`,
`derivation.input_observation_ids`), never from formula text.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
sys.path.insert(0, str(REPO / "diagnostics" / "annual_period_52_53_week"))
import measure as s0b3  # noqa: E402
import stage1_comparison as s1  # noqa: E402



def _local(name: str):
    """Load a module of THIS directory by path (another diagnostics directory also has an `evidence.py`)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"s0_net_debt_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


OUT = HERE / "contract_simulation.json"
EVIDENCE = HERE / "filing_evidence.json"
BASELINE = HERE / "baseline_inventory.json"
COMBINED = "DEBT_TOTAL_LONGTERM_AND_SHORTTERM"
DEBT_PAIRS = {("us-gaap", c) for c in ("LongTermDebtNoncurrent", "LongTermDebt", "DebtCurrent", "ShortTermBorrowings",
                                       "LongTermDebtCurrent")}
COMBINED_PAIR = ("us-gaap", "DebtLongtermAndShorttermCombinedAmount")
CASH_PAIRS = {("us-gaap", "CashAndCashEquivalentsAtCarryingValue"),
              ("us-gaap", "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations")}


@dataclass(frozen=True)
class Policy:
    name: str
    n1prime: bool = False   # R1 is never a sole basis (corroboration-only)
    c1: bool = False        # re-validate each derived candidate against its filing's visible components
    n1b: bool = False       # unreconciled combined-total guard (debt totals) + same-concept cash check


POLICIES = (Policy("CURRENT"), Policy("N1P", n1prime=True), Policy("N1P_C1", n1prime=True, c1=True),
            Policy("FULL", n1prime=True, c1=True, n1b=True))


def _md():
    from investment_engine.point_in_time import market_data
    return market_data


def assess(read, get, company: str, t: dt.datetime, date: dt.datetime, policy: Policy) -> dict:
    """Reference model for one company, balance-sheet date and evaluation time. `read(metric_id, company, t)`
    is the evaluation's point-in-time query (RESEARCH_AS_OF or OPERATIONAL_REPLAY_AS_OF), applied to every read."""
    from investment_engine.point_in_time.metrics import MetricValueCategory as C
    md = _md()
    cash_priority = md._CASH_PRIORITY
    reps = md._DEBT_REPRESENTATIONS
    component_ids = tuple(md.DEBT_COMPONENT_METRIC_IDS.values())
    debt_ids = tuple(m for m in component_ids if m not in cash_priority)
    cache: dict = {}

    def vis(metric_id):
        if metric_id not in cache:
            cache[metric_id] = [o for o in read(metric_id, company, t) if o.effective_at == date]
        return cache[metric_id]

    candidates = [o for o in vis("NET_DEBT") if o.category in (C.FACT, C.DERIVED)]
    kept, excluded = [], []
    visible_ids = {o.observation_id for m in component_ids for o in vis(m)}
    for c in candidates:
        if c.category is C.FACT:
            kept.append({"obs": c, "debt_sum": None, "cash_metric": None, "cash": None, "document": c.source_id})
            continue
        inputs = [get(i) for i in c.derivation.input_observation_ids]
        reason = None
        if any(i is None or i.observation_id not in visible_ids for i in inputs):
            reason = "INPUT_NOT_VISIBLE"
        documents = {i.source_id for i in inputs if i is not None}
        if reason is None and len(documents) != 1:
            reason = "INPUTS_FROM_MORE_THAN_ONE_DOCUMENT"
        entry = None
        if reason is None:
            document = next(iter(documents))
            values = {m: {o.reported_value for o in vis(m) if o.source_id == document} for m in component_ids}
            values = {m: v for m, v in values.items() if v}
            debt_in = sorted(i.metric_id for i in inputs if i.metric_id in debt_ids)
            cash_in = [i for i in inputs if i.metric_id in cash_priority]
            debt_sum = sum(i.reported_value for i in inputs if i.metric_id in debt_ids)
            complete = {name: sum(next(iter(values[m])) for m in members) for name, members in reps
                        if all(m in values and len(values[m]) == 1 for m in members)}
            basis = next((name for name, members in reps if sorted(members) == debt_in), None)
            if basis is None:
                reason = "NOT_A_COMPLETE_REPRESENTATION"
            elif policy.n1prime and basis == "R1_COMBINED_TOTAL" and not any(
                    n != "R1_COMBINED_TOTAL" and v == debt_sum for n, v in complete.items()):
                reason = "R1_UNCORROBORATED"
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
                elif len(cash_in) != 1 or cash_in[0].metric_id != priority:
                    reason = "CASH_NOT_PRIORITY"
                elif c.reported_value != debt_sum - cash_in[0].reported_value:
                    reason = "VALUE_NOT_REPRODUCED"
            if reason is None:
                entry = {"obs": c, "debt_sum": debt_sum, "cash_metric": cash_in[0].metric_id if cash_in else None,
                         "cash": cash_in[0].reported_value if cash_in else None, "document": document}
        if reason:
            excluded.append({"id": c.observation_id, "value": c.reported_value, "reason": reason})
        else:
            kept.append(entry)
    guard, notes = None, []
    if policy.n1b and kept:
        combined = [o for o in vis(COMBINED) if o.category is C.FACT]
        unreconciled = [o for o in combined if any(k["debt_sum"] is None or o.reported_value != k["debt_sum"] for k in kept)]
        cash_conflicts = []
        for o in combined:
            for k in kept:
                if k["cash_metric"] is None:
                    continue
                for cash in vis(k["cash_metric"]):
                    if cash.source_id == o.source_id and cash.reported_value != k["cash"]:
                        cash_conflicts.append(cash.observation_id)
                others = [m for m in cash_priority if m != k["cash_metric"]]
                if any(x.source_id == o.source_id for m in others for x in vis(m)):
                    notes.append("a combined-total filing reports cash under a different cash concept: not compared")
        if combined and not unreconciled:
            notes.append("combined total(s) equal the debt sum: numerical equality only (scope, unit and independence unknown)")
        if cash_conflicts:
            guard = "CASH_VALUE_CONFLICT"
        elif unreconciled:
            guard = "UNRECONCILED_COMBINED_DEBT_TOTAL"
    values = sorted({k["obs"].reported_value for k in kept})
    if guard == "CASH_VALUE_CONFLICT":
        outcome = "CONFLICT"
    elif guard:
        outcome = "INSUFFICIENT"
    elif not kept:
        outcome = "NONE"
    elif len(values) > 1:
        outcome = "CONFLICT"
    else:
        outcome = "RESOLVED"
    return {"outcome": outcome, "values": values, "guard": guard, "excluded": excluded,
            "notes": sorted(set(notes)), "candidates": len(candidates)}


def net_debt_condition(read, get, company, t, anchor, policy) -> dict:
    """The net-debt input at the snapshot anchor, composed as the engine composes it: resolved at the anchor,
    otherwise MISSING (nothing consumable at any date) or INCOHERENT_SNAPSHOT (only other dates)."""
    dates = sorted({o.effective_at for o in read("NET_DEBT", company, t)})
    per_date = {d: assess(read, get, company, t, d, policy) for d in dates}
    at_anchor = per_date.get(anchor)
    if at_anchor and at_anchor["outcome"] in ("RESOLVED", "CONFLICT", "INSUFFICIENT"):
        return {**at_anchor, "condition": at_anchor["outcome"] if at_anchor["outcome"] != "INSUFFICIENT"
                else "INSUFFICIENT:" + at_anchor["guard"]}
    usable_elsewhere = any(a["outcome"] in ("RESOLVED", "CONFLICT") for d, a in per_date.items() if d != anchor)
    base = at_anchor or {"outcome": "NONE", "values": [], "guard": None, "excluded": [], "notes": [], "candidates": 0}
    return {**base, "condition": "INCOHERENT_SNAPSHOT" if usable_elsewhere else "MISSING"}


def compose(rev_reason: str, shares_reason: str, nd: dict) -> tuple[str, str]:
    """Engine order (reverse_dcf.evaluate): the first conflict, otherwise the first failure among revenue,
    net debt and diluted shares; price is overridden."""
    conflict = {"VALUE_CONFLICT", "BASIS_CONFLICT", "REPORTED_IDENTITY_CONFLICT"}
    entries = [("revenue", rev_reason, rev_reason in conflict),
               ("net_debt", nd["condition"], nd["condition"] == "CONFLICT"),
               ("diluted_shares", shares_reason, shares_reason in conflict)]
    failed = [(n, r, c) for n, r, c in entries if r not in ("RESOLVED",)]
    if not failed:
        return "SOLVED", "NOT_BLOCKED"
    first = next((e for e in failed if e[2]), failed[0])
    return ("CONFLICTING_EVIDENCE" if first[2] else "INSUFFICIENT_EVIDENCE"), f"{first[0]}:{first[1]}"


# ------------------------------------------------- real data ---------------------------------------------------

def _store(ticker, cik, responses, accepted, layout):
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    md = _md()
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    metrics = InMemoryMetricObservationRepository(docs, chunks)
    identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
    all_pairs = list(s0b3.CONCEPTS)
    runs = {"SINGLE": [all_pairs],
            "COMBINED_FIRST": [[p for p in all_pairs if p not in DEBT_PAIRS], sorted(DEBT_PAIRS | CASH_PAIRS)],
            "COMPONENTS_FIRST": [[p for p in all_pairs if p != COMBINED_PAIR], sorted({COMBINED_PAIR} | CASH_PAIRS)]}[layout]
    for n, pairs in enumerate(runs):
        recorded = s1.RECORDED + dt.timedelta(days=n)
        md.metric_observations_from_xbrl_facts(
            company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in pairs},
            filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics, run_id=f"S0-ND-{layout}-{n}",
            methodology_version="methodology_v2.4", ingested_at=recorded, recorded_at=recorded,
            chunks=chunks, period_identities=identities,
        )
    return docs, chunks, metrics, identities


def real_data() -> dict:
    from investment_engine.expectations import (
        InMemoryExpectationsGapRepository, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable,
    )
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    import stage2_comparison as s2  # noqa: E402
    md = _md()
    _m, responses, accepted = s1._load_inputs(md.decode_sec_json)
    baseline = json.loads(BASELINE.read_text())
    assumptions = ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    out = {}
    for layout in ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST"):
        rows = {}
        for ticker, cik in sorted(s0b3.SAMPLE.items()):
            docs, chunks, metrics, identities = _store(ticker, cik, responses, accepted, layout)
            read, get = metrics.research_as_of, metrics.get
            issuer_rows = []
            for base_row, as_of in zip(baseline["issuers"][ticker]["rows"], s0b3.GRID):
                engine = ReverseDCFEngine(
                    metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                    data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                    methodology_version="methodology_v2.4", run_id=f"D-{layout}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                    period_identities=identities,
                )
                gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
                anchor = max((d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                          rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of))
                              if d is not None), default=None)
                assert anchor is not None and anchor.date().isoformat() == base_row["anchor"], (layout, ticker, as_of)
                rev = base_row["conditions"]["revenue"]["reason"]
                shares = base_row["conditions"]["diluted_shares"]["reason"]
                row = {"as_of": as_of.date().isoformat(), "anchor": base_row["anchor"],
                       "engine": [gap.gap_status.value, s2.blocker(gap.gap_status.value, (gap.uncertainty.notes or "")[:220])]}
                for policy in POLICIES:
                    nd = net_debt_condition(read, get, ticker, as_of, anchor, policy)
                    status, primary = compose(rev, shares, nd)
                    row[policy.name] = {"status": status, "primary": primary, "net_debt": nd["condition"],
                                        "values": nd["values"], "guard": nd["guard"],
                                        "excluded": sorted({e["reason"] for e in nd["excluded"]}), "notes": nd["notes"]}
                issuer_rows.append(row)
            rows[ticker] = issuer_rows
        out[layout] = rows
    return out


def summarize_real(real: dict, baseline: dict) -> dict:
    summary = {"controls": {}, "status_counts": {}, "engine_status_counts": {}, "changes_vs_baseline": {},
               "layout_independence": {}, "attribution": {}}
    base_status = {(t, r["as_of"]): r["engine_status"] for t, i in baseline["issuers"].items() for r in i["rows"]}
    for layout, rows in real.items():
        flat = [(t, r) for t, rs in rows.items() for r in rs]
        summary["engine_status_counts"][layout] = dict(sorted(Counter(r["engine"][0] for _, r in flat).items()))
        summary["controls"][layout] = {
            "CURRENT_reproduces_real_engine_status": all(r["CURRENT"]["status"] == r["engine"][0] for _, r in flat),
            "rows": len(flat)}
        for policy in POLICIES:
            summary["status_counts"][f"{layout}|{policy.name}"] = dict(sorted(Counter(r[policy.name]["status"] for _, r in flat).items()))
        changes = Counter()
        for t, r in flat:
            for name in ("engine",) + tuple(p.name for p in POLICIES if p.name != "CURRENT"):
                status = r[name][0] if name == "engine" else r[name]["status"]
                if status != base_status[(t, r["as_of"])]:
                    changes[f"{name}|{t}: {base_status[(t, r['as_of'])]} -> {status}"] += 1
        summary["changes_vs_baseline"][layout] = dict(sorted(changes.items()))
        attribution = Counter()
        for t, r in flat:
            previous = r["CURRENT"]
            for policy in POLICIES[1:]:
                current = r[policy.name]
                if current["net_debt"] != previous["net_debt"] or current["status"] != previous["status"]:
                    why = "/".join(current["excluded"]) or "-"
                    attribution[f"{layout}|{policy.name} vs previous|{t}|{previous['status']}:{previous['net_debt']} -> "
                                f"{current['status']}:{current['net_debt']} (excluded: {why}; guard: {current['guard']})"] += 1
                previous = current
        summary["attribution"][layout] = dict(sorted(attribution.items()))
    for policy in POLICIES:
        reference = [(t, r["as_of"], r[policy.name]["status"], r[policy.name]["net_debt"]) for t, rs in real["SINGLE"].items() for r in rs]
        summary["layout_independence"][policy.name] = {
            layout: reference == [(t, r["as_of"], r[policy.name]["status"], r[policy.name]["net_debt"]) for t, rs in rows.items() for r in rs]
            for layout, rows in real.items()}
    summary["layout_independence"]["real_engine"] = {
        layout: [(t, r["as_of"], r["engine"][0]) for t, rs in real["SINGLE"].items() for r in rs]
        == [(t, r["as_of"], r["engine"][0]) for t, rs in rows.items() for r in rs] for layout, rows in real.items()}
    return summary


# ------------------------------------------- evidence basis per row --------------------------------------------

def _column_label(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    month = d.strftime("%b") + ("" if d.month == 5 else ".")
    return f"{month} {d.day:02d}, {d.year}"


def evidence_basis(evidence: dict, baseline: dict) -> dict:
    filings = _local("baseline")._submissions()
    quoted = defaultdict(set)  # (ticker, accession) -> column labels with a verified ROW quote
    for q in evidence["quotes"].values():
        if q["spec"][0] == "ROW" and q["verified"]:
            quoted[q["spec"][1]].add(q["column"])
    out = Counter()
    for key, dates in evidence["row_assignment_dates"].items():
        _family, ticker, _cause = key.split("|", 2)
        rows = {r["as_of"]: r for r in baseline["issuers"][ticker]["rows"]}
        for as_of in dates:
            row = rows[as_of]
            label = _column_label(row["anchor"])
            ok = False
            for accn, columns in quoted.items():
                filed = filings[ticker].get(accn, (None, None, None))[1]
                bound = s0b3.availability_bound(filed) if filed else None
                if bound and bound <= dt.datetime.fromisoformat(as_of + "T00:00:00+00:00") and any(label in c for c in columns):
                    ok = True
            out[f"{key}|{'FILING_QUOTED_AT_THIS_ANCHOR' if ok else 'CAPTURED_FACT_PATTERN_ONLY'}"] += 1
    return dict(sorted(out.items()))


# ------------------------------------------------ synthetic cases ----------------------------------------------

K, Q = "0008888-26-000003", "0008888-26-000050"
ACCEPTED = {K: dt.datetime(2026, 2, 20, 21, tzinfo=dt.timezone.utc), Q: dt.datetime(2026, 5, 1, 21, tzinfo=dt.timezone.utc)}
E = dt.datetime(2025, 12, 31, tzinfo=dt.timezone.utc)
R1_AT = dt.datetime(2026, 9, 1, tzinfo=dt.timezone.utc)
R2_AT = dt.datetime(2026, 9, 2, tzinfo=dt.timezone.utc)
T_K_ONLY = dt.datetime(2026, 4, 1, tzinfo=dt.timezone.utc)
T_BOTH = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)
T_LATE = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)
T_BETWEEN_RECORDS = dt.datetime(2026, 9, 1, 12, tzinfo=dt.timezone.utc)


def _resp(*facts):
    """facts: (concept, value, accession[, unit])."""
    out: dict = {}
    for concept, value, accn, *unit in facts:
        out.setdefault(("us-gaap", concept), {"units": {}})["units"].setdefault(unit[0] if unit else "USD", []).append(
            {"end": "2025-12-31", "val": value, "accn": accn})
    return out


LTDN, DC, COMB, CASH, CASHD = ("LongTermDebtNoncurrent", "DebtCurrent", "DebtLongtermAndShorttermCombinedAmount",
                               "CashAndCashEquivalentsAtCarryingValue",
                               "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations")
R2K = [(LTDN, 700, K), (DC, 100, K), (CASH, 200, K)]

# (id, description, runs [(facts, recorded_at)], queries [(mode, T, expected FULL outcome, expected FULL values)])
CASES = (
    ("C01", "fresh store, one run: R2 only", [(R2K, R1_AT)], [("RESEARCH", T_LATE, "RESOLVED", [600.0])]),
    ("C02", "fresh store, one run: R1 alone (combined 900, cash 200)", [([(COMB, 900, K), (CASH, 200, K)], R1_AT)],
     [("RESEARCH", T_LATE, "NONE", [])]),
    ("C03", "one run: R1 and R2 agree (800)", [([(COMB, 800, K)] + R2K, R1_AT)], [("RESEARCH", T_LATE, "RESOLVED", [600.0])]),
    ("C04", "one run: R1 900 and R2 800 disagree", [([(COMB, 900, K)] + R2K, R1_AT)], [("RESEARCH", T_LATE, "NONE", [])]),
    ("C05", "owner case: run 1 combined 900 + cash; run 2 the full set", [([(COMB, 900, K), (CASH, 200, K)], R1_AT),
                                                                          ([(COMB, 900, K)] + R2K, R2_AT)],
     [("RESEARCH", T_LATE, "NONE", [])]),
    ("C06", "partial ingestion, combined first: run 2 supplies only components + cash", [([(COMB, 900, K), (CASH, 200, K)], R1_AT),
                                                                                         (R2K, R2_AT)],
     [("RESEARCH", T_LATE, "NONE", [])]),
    ("C07", "partial ingestion, components first: run 2 supplies only combined + cash", [(R2K, R1_AT),
                                                                                        ([(COMB, 900, K), (CASH, 200, K)], R2_AT)],
     [("RESEARCH", T_LATE, "NONE", []), ("OPERATIONAL", T_BETWEEN_RECORDS, "RESOLVED", [600.0]),
      ("OPERATIONAL", T_LATE, "NONE", []), ("RESEARCH", T_K_ONLY, "NONE", [])]),
    ("C08", "identical replay of C01", [(R2K, R1_AT), (R2K, R2_AT)], [("RESEARCH", T_LATE, "RESOLVED", [600.0])]),
    ("C09", "later inconsistent component (noncurrent 750) -- limitation without N2", [(R2K, R1_AT),
                                                                                       ([(LTDN, 750, K), (DC, 100, K), (CASH, 200, K)], R2_AT)],
     [("RESEARCH", T_LATE, "RESOLVED", [600.0])]),
    ("C10", "public-availability boundary: 10-Q (public 2026-05-01) carries combined 850 + cash 200",
     [(R2K + [(COMB, 850, Q), (CASH, 200, Q)], R1_AT)],
     [("RESEARCH", T_K_ONLY, "RESOLVED", [600.0]), ("RESEARCH", T_BOTH, "INSUFFICIENT", [600.0])]),
    ("C11", "N1b equality: 10-Q combined 800 + cash 200", [(R2K + [(COMB, 800, Q), (CASH, 200, Q)], R1_AT)],
     [("RESEARCH", T_BOTH, "RESOLVED", [600.0])]),
    ("C12", "N1b missing cash: 10-Q combined 850, no cash", [(R2K + [(COMB, 850, Q)], R1_AT)],
     [("RESEARCH", T_BOTH, "INSUFFICIENT", [600.0])]),
    ("C13", "N1b different cash figure: 10-Q combined 800 + cash 250", [(R2K + [(COMB, 800, Q), (CASH, 250, Q)], R1_AT)],
     [("RESEARCH", T_BOTH, "CONFLICT", [600.0])]),
    ("C14", "N1b two filings, different combined totals: 10-K 800 (agrees), 10-Q 850 + cash 200",
     [([(COMB, 800, K)] + R2K + [(COMB, 850, Q), (CASH, 200, Q)], R1_AT)], [("RESEARCH", T_BOTH, "INSUFFICIENT", [600.0])]),
    ("C15", "N1b unit not verifiable: 10-Q combined 800 tagged EUR + cash 200", [(R2K + [(COMB, 800, Q, "EUR"), (CASH, 200, Q)], R1_AT)],
     [("RESEARCH", T_BOTH, "RESOLVED", [600.0])]),
    ("C16", "N1b different cash concept: 10-Q combined 850 + cash-incl-discontinued 210", [(R2K + [(COMB, 850, Q), (CASHD, 210, Q)], R1_AT)],
     [("RESEARCH", T_BOTH, "INSUFFICIENT", [600.0])]),
    ("C17", "N1b equal combined total in the SAME filing as R1 basis (C03) seen from a later 10-Q repeating it",
     [([(COMB, 800, K)] + R2K + [(COMB, 800, Q), (CASH, 200, Q)], R1_AT)], [("RESEARCH", T_BOTH, "RESOLVED", [600.0])]),
)


def synthetic() -> dict:
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    md = _md()
    results = {}
    for case_id, description, runs, queries in CASES:
        docs = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(docs)
        metrics = InMemoryMetricObservationRepository(docs, chunks)
        identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
        run_log = []
        for n, (facts, recorded) in enumerate(runs):
            result = md.metric_observations_from_xbrl_facts(
                company_id="DEBTCO", cik=8888, concept_responses=_resp(*facts), filing_accepted_at=ACCEPTED,
                documents=docs, metric_observations=metrics, run_id=f"{case_id}-{n}", methodology_version="synthetic",
                ingested_at=recorded, recorded_at=recorded, chunks=chunks, period_identities=identities,
            )
            run_log.append({"written": sorted(o.metric_id for o in result.observations),
                            "net_debt_skips": sorted(s[:160] for s in result.skipped if s.startswith("NET_DEBT"))})
        query_results = []
        for mode, t, expected, expected_values in queries:
            read = metrics.research_as_of if mode == "RESEARCH" else metrics.operational_replay_as_of
            today = assess(read, metrics.get, "DEBTCO", t, E, Policy("CURRENT"))
            full = assess(read, metrics.get, "DEBTCO", t, E, POLICIES[-1])
            visible_values = sorted(k for k in today["values"])
            query_results.append({
                "mode": mode, "t": t.isoformat(), "today": {"outcome": today["outcome"], "values": visible_values},
                "FULL": {k: full[k] for k in ("outcome", "values", "guard", "excluded", "notes")},
                "expected_FULL": [expected, expected_values],
                "as_expected": full["outcome"] == expected and (expected in ("NONE",) or full["values"] == expected_values),
            })
        results[case_id] = {"description": description, "runs": run_log, "queries": query_results}
    return results


def main() -> None:
    counterfactual_p_d = _local("evidence").counterfactual_p_d  # part C, unchanged
    evidence_raw = EVIDENCE.read_bytes()
    evidence = json.loads(evidence_raw)
    baseline_raw = BASELINE.read_bytes()
    baseline = json.loads(baseline_raw)
    stored = evidence["UNIMPLEMENTED_COUNTERFACTUAL_P_D"]
    cf = counterfactual_p_d()
    status_counts = dict(sorted(Counter(r["status"] for rows in cf["runs"]["P-D"].values() for r in rows).items()))
    reproduced = (status_counts == stored["status_counts"]
                  and json.loads(json.dumps(cf["hidden_net_debt_observations"], default=str)) == stored["hidden_net_debt_observations"])
    if not reproduced:
        raise SystemExit("part C's N1-only counterfactual did not reproduce")
    real = real_data()
    summary = summarize_real(real, baseline)
    if not all(c["CURRENT_reproduces_real_engine_status"] for c in summary["controls"].values()):
        raise SystemExit("control failed: CURRENT does not reproduce the real engine")
    synth = synthetic()
    failures = [f"{c}:{q['mode']}@{q['t']}" for c, v in synth.items() for q in v["queries"] if not q["as_expected"]]
    out = {
        "label": "S0 data-blocker investigation, part D (APPENDED). UNIMPLEMENTED reference model of RFC Revision 2 "
                 "(N1', C1, N1b). Not production behaviour; nothing persisted.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "inputs_sha256": {"baseline_inventory.json": hashlib.sha256(baseline_raw).hexdigest(),
                          "filing_evidence.json": hashlib.sha256(evidence_raw).hexdigest(),
                          "evidence.py": hashlib.sha256((HERE / "evidence.py").read_bytes()).hexdigest()},
        "n1_only_counterfactual_reproduced": {"reproduced": reproduced, "status_counts": status_counts},
        "real_data_summary": summary,
        "evidence_basis_of_assigned_rows": evidence_basis(evidence, baseline),
        "synthetic_cases": synth, "synthetic_failures": failures,
        "real_data_rows": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: out[k] for k in ("n1_only_counterfactual_reproduced", "synthetic_failures")}, indent=1))
    print(json.dumps({k: summary[k] for k in ("controls", "status_counts", "engine_status_counts", "layout_independence",
                                              "attribution")}, indent=1))
    if failures:
        raise SystemExit(f"synthetic cases not as stated in the RFC: {failures}")


if __name__ == "__main__":
    main()
