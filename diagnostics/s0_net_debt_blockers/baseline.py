"""S0 data-blocker investigation, part A: reproduce the current baseline and inventory every input's condition.

Read-only diagnostic, not production code. Production modules run unmodified (master `f17c3fc`) on fresh
in-memory repositories, fed by #24's hash-verified DEVELOPMENT raw files exactly as in
`diagnostics/annual_period_52_53_week/stage1_comparison.py` (the v1 R0 protocol: the 13 issuers, the 19 grid
dates, availability bound 23:59:59 UTC-05:00 on the EDGAR filing date, never later than the cutoff, and
RESEARCH_AS_OF throughout). Nothing is fetched, persisted or changed; #24's raw files and every earlier diagnostic
output are only read.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/baseline.py

At each issuer-date it records three different things, kept separate:
- the engine's PRIMARY refusal: `ReverseDCFEngine.evaluate`'s own status and blocking note. The engine reports
  one blocker: the first conflict, otherwise the first failed input in the order revenue, net debt, diluted
  shares. So a displayed reason can mask another blocker.
- each input's INDEPENDENT condition: revenue, diluted shares and net debt resolved separately with the
  engine's own resolution functions and snapshot rule (`reverse_dcf._resolve_metric_fact_at` and the engine's
  `_resolve_or_override`/`_apply_period_identity`), so every failing input is inventoried, not only the
  displayed one. A fidelity check requires that this replication's primary blocker equals the engine's
  recorded note on every row.
- for net debt, the EVIDENCE at the snapshot anchor: every captured debt and cash instant fact dated to the
  anchor and visible at the evaluation date (accession, form, concept, unit, value, availability bound), and
  production's own transformation or rejection of each accession at that date.

"Captured" means present in #24's downloaded companyconcept responses, which cover only production's 12
concepts. A concept absent from them is NOT_CAPTURED, never "not reported in the filing".

It writes `baseline_inventory.json` beside this script (deterministic; a rerun must reproduce it byte for
byte) and checks it against the stage-2 comparison: 247 anchors, 22/198/27 statuses and the same per-issuer
primary-blocker counts.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
sys.path.insert(0, str(REPO / "diagnostics" / "annual_period_52_53_week"))
import measure as s0b3  # noqa: E402  (#24's constants: SAMPLE, GRID, CUTOFF, CONCEPTS)
import stage1_comparison as s1  # noqa: E402  (#24 raw-file loading with SHA-256 verification)
import stage2_comparison as s2  # noqa: E402  (the stage-2 primary-blocker categorizer, for the fidelity check)

OUT = HERE / "baseline_inventory.json"
STAGE2 = REPO / "diagnostics" / "annual_period_52_53_week" / "stage2_comparison.json"
RECORDED = s1.RECORDED
SKIP_AT = re.compile(r"^NET_DEBT: skipped period '([^']+)' \(accn '([^']+)'\) -- (.*)$", re.S)
CASH_ONLY = re.compile(r"(\d{4}-\d{2}-\d{2}) \(accn ([0-9-]+)\)")


def _submissions() -> dict:
    """{ticker: {accession: (form, filing date, report date)}} from #24's hash-verified submissions files."""
    manifest = json.loads(s1.S0B3_MANIFEST.read_text())
    out: dict = defaultdict(dict)
    for entry in manifest["entries"]:
        if entry["kind"] not in ("submissions", "submissions_page") or not entry["local_path"]:
            continue
        raw = (REPO / entry["local_path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise SystemExit(f"#24 raw file does not match its manifest: {entry['local_path']}")
        data = json.loads(raw)
        table = data["filings"]["recent"] if entry["kind"] == "submissions" else data
        for accn, form, filed, report in zip(table["accessionNumber"], table["form"], table["filingDate"], table["reportDate"]):
            out[entry["ticker"]][accn] = (form, filed, report)
    return out


def _reason(r) -> str:
    return r.value if r is not None else "RESOLVED"


def _net_debt_condition(obs, reason) -> str:
    if obs is not None:
        return "RESOLVED"
    return {"MISSING": "NO_NET_DEBT_VISIBLE", "INCOHERENT_SNAPSHOT": "NET_DEBT_ONLY_AT_OTHER_DATES",
            "VALUE_CONFLICT": "NET_DEBT_VALUES_DISAGREE_AT_ANCHOR"}.get(reason.value, reason.value)


def _accession_outcome(message: str) -> str:
    for needle, label in (("inconsistent duplicate", "INCONSISTENT_DUPLICATE_COMPONENT"),
                          ("no complete debt representation", "INCOMPLETE_DEBT_REPRESENTATION"),
                          ("no unrestricted cash concept", "NO_UNRESTRICTED_CASH_CONCEPT"),
                          ("conflicting debt representations", "DEBT_REPRESENTATIONS_DISAGREE_WITHIN_FILING")):
        if needle in message:
            return label
    return "OTHER: " + message[:80]


def run() -> dict:
    from investment_engine.expectations import (
        InMemoryExpectationsGapRepository, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable,
    )
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time import market_data
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository, MetricValueCategory
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository

    _manifest, responses, accepted = s1._load_inputs(market_data.decode_sec_json)
    submissions = _submissions()
    assumptions = ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    nd_categories = frozenset({MetricValueCategory.FACT, MetricValueCategory.DERIVED})
    issuers = {}
    for ticker, cik in sorted(s0b3.SAMPLE.items()):
        docs = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(docs)
        metrics = InMemoryMetricObservationRepository(docs, chunks)
        identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
        result = market_data.metric_observations_from_xbrl_facts(
            company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in s0b3.CONCEPTS},
            filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics, run_id="S0-ND-INVESTIGATION",
            methodology_version="methodology_v2.4", ingested_at=RECORDED, recorded_at=RECORDED,
            chunks=chunks, period_identities=identities,
        )
        # Production's own outcome for each (accession, balance-sheet date) it considered for NET_DEBT.
        outcome: dict[tuple[str, str], dict] = {}
        for message in result.skipped:
            m = SKIP_AT.match(message)
            if m:
                outcome[(m.group(2), m.group(1))] = {"outcome": _accession_outcome(m.group(3)), "message": message[:400]}
            elif message.startswith("NET_DEBT:") and "reported cash but no debt concept" in message:
                for end, accn in CASH_ONLY.findall(message):
                    outcome[(accn, end)] = {"outcome": "CASH_ONLY_NO_CAPTURED_DEBT_CONCEPT", "message": None}
        for o in result.observations:
            if o.metric_id == "NET_DEBT":
                accn = o.observation_id.split("-NET_DEBT-")[1].rsplit("-", 3)[0]
                end = o.effective_at.date().isoformat()
                outcome[(accn, end)] = {"outcome": "NET_DEBT_DERIVED", "value": o.reported_value,
                                        "formula": o.derivation.formula}
        # Every captured debt/cash instant fact, as downloaded (the raw evidence, not production's reading of it).
        components = defaultdict(list)
        units_seen = Counter()
        for pair, metric_id in market_data.DEBT_COMPONENT_METRIC_IDS.items():
            for unit, facts in ((responses[ticker].get(pair) or {}).get("units") or {}).items():
                for f in facts:
                    units_seen[f"{pair[1]}:{unit}"] += 1
                    if f.get("start") is not None:
                        continue
                    form, filed, report = submissions[ticker].get(f["accn"], (None, None, None))
                    bound = accepted[ticker].get(f["accn"])
                    components[f["end"]].append({
                        "concept": pair[1], "metric_id": metric_id, "unit": unit, "accn": f["accn"], "value": f["val"],
                        "fact_form": f.get("form"), "submission_form": form, "filing_date": filed, "report_date": report,
                        "availability_bound": bound.isoformat() if bound else None,
                    })
        rows = []
        for as_of in s0b3.GRID:
            engine = ReverseDCFEngine(
                metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                methodology_version="methodology_v2.4", run_id=f"ND-{ticker}-{as_of:%Y%m%d}", documents=docs,
                period_identities=identities,
            )
            gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
            # Independent conditions, by the engine's own functions and snapshot rule (reverse_dcf.py evaluate()).
            rev, rev_identity = engine._apply_period_identity(
                engine._resolve_or_override(None, metrics, "REVENUE", ticker, as_of), None, as_of)
            sh, sh_identity = engine._apply_period_identity(
                engine._resolve_or_override(None, metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of,
                                            require_positive=True), None, as_of)
            rev, sh = list(rev), list(sh)
            latest = {"revenue": rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                      "shares": rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)}
            anchor = max((d for d in latest.values() if d is not None), default=None)
            if anchor is not None:
                for name, res, metric_id in (("revenue", rev, "REVENUE"), ("shares", sh, "DILUTED_SHARES_OUTSTANDING")):
                    if latest[name] is not None and latest[name] != anchor:
                        res[0], res[1], res[2] = None, rd._ResolutionReason.INCOHERENT_SNAPSHOT, rd._incoherence_note(
                            metric_id, anchor, latest[name])
            if (rev[0] is not None and sh[0] is not None and rev_identity is not None and sh_identity is not None
                    and (rev_identity.period_start, rev_identity.period_end) != (sh_identity.period_start, sh_identity.period_end)):
                note = rd._identity_incoherence_note("REVENUE", rev_identity, "DILUTED_SHARES_OUTSTANDING", sh_identity)
                rev[0], rev[1], rev[2] = None, rd._ResolutionReason.INCOHERENT_SNAPSHOT, note
                sh[0], sh[1], sh[2] = None, rd._ResolutionReason.INCOHERENT_SNAPSHOT, note
            if anchor is not None:
                nd = rd._resolve_metric_fact_at(metrics, "NET_DEBT", ticker, as_of, anchor, allowed_categories=nd_categories)
            else:
                nd = rd._resolve_latest_metric_fact(metrics, "NET_DEBT", ticker, as_of, allowed_categories=nd_categories)
            failed = [(name, res) for name, res in (("revenue", rev), ("net_debt", nd), ("diluted_shares", sh)) if res[0] is None]
            primary = next(((n, r) for n, r in failed if r[1] in rd._CONFLICT_REASONS), failed[0] if failed else None)
            engine_note = gap.uncertainty.notes or ""
            replicated = f"blocked: {primary[1][2]}" if primary else None
            fidelity = (replicated == engine_note) if primary else (gap.gap_status.value not in ("INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE"))
            nd_visible = [o for o in metrics.research_as_of("NET_DEBT", ticker, as_of) if o.category in nd_categories]
            row = {
                "as_of": as_of.date().isoformat(), "anchor": anchor.date().isoformat() if anchor else None,
                "engine_status": gap.gap_status.value, "engine_note_head": engine_note[:300],
                "primary": {"input": primary[0], "reason": primary[1][1].value} if primary else None,
                "primary_category_stage2": s2.blocker(gap.gap_status.value, engine_note[:220]),
                "fidelity": fidelity,
                "conditions": {
                    "revenue": {"reason": _reason(rev[1]), "note_head": rev[2][:240],
                                "value": rev[0].reported_value if rev[0] else None},
                    "diluted_shares": {"reason": _reason(sh[1]), "note_head": sh[2][:240],
                                       "value": sh[0].reported_value if sh[0] else None},
                    "net_debt": {"reason": _reason(nd[1]), "condition": _net_debt_condition(nd[0], nd[1]),
                                 "value": nd[0].reported_value if nd[0] else None,
                                 "visible_dates": sorted({o.effective_at.date().isoformat() for o in nd_visible})},
                },
            }
            if anchor is not None:
                end = anchor.date().isoformat()
                visible = [c for c in components.get(end, []) if c["availability_bound"]
                           and dt.datetime.fromisoformat(c["availability_bound"]) <= as_of]
                accns = sorted({c["accn"] for c in visible})
                row["anchor_evidence"] = {
                    "captured_component_facts": sorted(visible, key=lambda c: (c["accn"], c["concept"], c["unit"])),
                    "production_outcome_by_accession": {a: outcome.get((a, end), {"outcome": "NOT_CONSIDERED"}) for a in accns},
                }
            rows.append(row)
        issuers[ticker] = {
            "cik": cik,
            "captured_debt_cash_units": dict(sorted(units_seen.items())),
            "net_debt_skip_messages": sorted(m[:400] for m in result.skipped if m.startswith("NET_DEBT")),
            "net_debt_derived": sorted([a, e, v["value"], v["formula"]] for (a, e), v in outcome.items()
                                       if v["outcome"] == "NET_DEBT_DERIVED"),
            "rows": rows,
        }
    return issuers


def classify_net_debt(row: dict) -> str:
    """The net-debt cause at the anchor, from the evidence alone (never from the displayed refusal)."""
    cond = row["conditions"]["net_debt"]["condition"]
    if cond == "RESOLVED":
        return "RESOLVED"
    if cond == "NET_DEBT_VALUES_DISAGREE_AT_ANCHOR":
        return "CROSS_FILING_DISAGREEMENT"
    ev = row.get("anchor_evidence") or {}
    outcomes = sorted({v["outcome"] for v in ev.get("production_outcome_by_accession", {}).values()})
    if not ev.get("captured_component_facts"):
        return "NO_CAPTURED_DEBT_OR_CASH_FACT_AT_ANCHOR"
    return "+".join(outcomes)


def summarize(issuers: dict) -> dict:
    rows = [(t, r) for t, i in issuers.items() for r in i["rows"]]
    stage2 = json.loads(STAGE2.read_text())
    primary_counts = dict(sorted(Counter(f"{t}:{r['primary_category_stage2']}" for t, r in rows).items()))
    masked = Counter()
    combos = Counter()
    nd_cause = Counter()
    nd_cause_rows = defaultdict(list)
    for t, r in rows:
        c = r["conditions"]
        failing = [n for n in ("revenue", "net_debt", "diluted_shares") if c[n]["reason"] != "RESOLVED"]
        combos[f"{t}|" + ("+".join(f"{n}:{c[n]['reason']}" for n in failing) or "ALL_RESOLVED")] += 1
        if r["primary"]:
            for n in failing:
                if n != r["primary"]["input"]:
                    masked[f"{t}|{n}:{c[n]['reason']} masked by {r['primary']['input']}:{r['primary']['reason']}"] += 1
        cause = classify_net_debt(r)
        nd_cause[f"{t}|{cause}"] += 1
        nd_cause_rows[f"{t}|{cause}"].append(r["as_of"])
    return {
        "checks": {
            "anchor_rows": sum(r["anchor"] is not None for _, r in rows),
            "status_counts": dict(sorted(Counter(r["engine_status"] for _, r in rows).items())),
            "fidelity_rows": sum(r["fidelity"] for _, r in rows), "rows": len(rows),
            "primary_counts_equal_stage2": primary_counts == stage2["reverse_dcf_blockers_by_issuer"]["stage2"],
            "status_counts_equal_stage2": dict(sorted(Counter(r["engine_status"] for _, r in rows).items()))
            == stage2["reverse_dcf_status_counts"]["stage2"],
            "anchors_equal_stage2": sum(r["anchor"] is not None for _, r in rows) == stage2["anchor_present_rows"]["stage2"],
        },
        "primary_blocker_counts": primary_counts,
        "independent_condition_combinations": dict(sorted(combos.items())),
        "blockers_masked_by_the_primary_refusal": dict(sorted(masked.items())),
        "net_debt_cause_at_anchor": dict(sorted(nd_cause.items())),
        "net_debt_cause_dates": {k: v for k, v in sorted(nd_cause_rows.items())},
    }


def main() -> None:
    issuers = run()
    summary = summarize(issuers)
    out = {
        "label": "S0 data-blocker investigation, part A (baseline inventory). Read-only; #24 raw data; RESEARCH_AS_OF.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "s0b3_manifest_sha256": hashlib.sha256(s1.S0B3_MANIFEST.read_bytes()).hexdigest(),
        "stage2_comparison_sha256": hashlib.sha256(STAGE2.read_bytes()).hexdigest(),
        "summary": summary, "issuers": issuers,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(summary["checks"], indent=1))
    if not (summary["checks"]["fidelity_rows"] == summary["checks"]["rows"] == 247
            and summary["checks"]["primary_counts_equal_stage2"] and summary["checks"]["status_counts_equal_stage2"]
            and summary["checks"]["anchors_equal_stage2"]):
        raise SystemExit("baseline reproduction FAILED -- see checks")


if __name__ == "__main__":
    main()
