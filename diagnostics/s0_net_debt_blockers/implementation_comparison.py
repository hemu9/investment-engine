"""S0 data-blocker investigation, part H: the implemented net-debt contract (owner authorization 2026-10-12)
compared with the pinned `master` baseline and with the RFC's reference model. APPENDED: parts A-G and their
outputs are read only and never rewritten.

Read-only diagnostic. Nothing is persisted, and production modules run as they are. It runs in two steps:

    # 1. Under the pinned master (f17c3fc): export legacy stores and master's own engine results
    git worktree add <scratch>/master-f17c3fc f17c3fc
    PYTHONPATH=<scratch>/master-f17c3fc/src:. .venv/bin/python \\
        diagnostics/s0_net_debt_blockers/implementation_comparison.py export-master
    # 2. Under this branch: compare
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/implementation_comparison.py compare

Step 1 writes `data/s0_net_debt_blockers/master_export/<LAYOUT>.json` (git-ignored; derived and reproducible).
For each of the three ingestion layouts of #24's DEVELOPMENT data (SINGLE, COMBINED_FIRST and
COMPONENTS_FIRST, as in part D), it exports:
- every document;
- every observation's fingerprint;
- the debt-component and NET_DEBT observations exactly as master's producer stored them;
- master's engine results on all 19 dates.

Step 2 writes `implementation_comparison.json`. For each layout it:
- **Reconstructs the legacy store** that master's producer populated. That is every master document, then
  the unchanged revenue and share ingestion, then master's debt components and NET_DEBT derivations, in
  master's insertion order. Fidelity check: the reconstructed store's full observation fingerprint must equal
  master's export, and any difference fails the run.
- **Builds a fresh store** with this branch's repaired producer (N1′ and P0).
- **Evaluates this branch's reverse DCF** on both stores, recording the status, the stored evidence, the
  notes, and the net-debt input resolved by the engine's own `_resolve_net_debt` at the anchor.
- **Applies the RFC reference model** (`contract_simulation_r5.py`, N1′ + C1 + N1b + COMPARISON_ONLY) to both
  stores. Every row where the implementation and the model differ is listed.
- **Compares with master's baseline:** status counts, the usable (SOLVED) set, evidence changes and
  ingestion-history dependence.

Counts and refusal reasons are measured, not assumed. A claim of preserved disagreement covers only evidence
actually stored. C09 (a component value the producer never stores) is out of reach of every store and engine
here.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
sys.path.insert(0, str(REPO / "diagnostics" / "annual_period_52_53_week"))
import measure as s0b3  # noqa: E402
import stage1_comparison as s1  # noqa: E402
import stage2_comparison as s2  # noqa: E402

EXPORT_DIR = REPO / "data" / "s0_net_debt_blockers" / "master_export"
OUT = HERE / "implementation_comparison.json"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")
PINNED_MASTER = "f17c3fc3a491d30c48ac25ac0c5a89243cdc0624"


def _local(name: str):
    spec = importlib.util.spec_from_file_location(f"s0_net_debt_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _iso(value):
    return value.isoformat() if value is not None else None


def _value(value):
    if isinstance(value, float) and not math.isfinite(value):
        return {"non_finite": repr(value)}
    return value


def _assumptions():
    from investment_engine.expectations import ReverseDCFAssumptions, TargetVariable
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )


def _engine_rows(ticker, docs, chunks, metrics, identities, label) -> list[dict]:
    from investment_engine.expectations import InMemoryExpectationsGapRepository, ReverseDCFEngine
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    rows = []
    for as_of in s0b3.GRID:
        engine = ReverseDCFEngine(
            metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
            data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
            methodology_version="methodology_v2.4", run_id=f"H-{label}-{ticker}-{as_of:%Y%m%d}", documents=docs,
            period_identities=identities,
        )
        gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=_assumptions())
        anchor = max((d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                  rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d),
                     default=None)
        rows.append({"as_of": as_of.date().isoformat(), "anchor": anchor.date().isoformat() if anchor else None,
                     "status": gap.gap_status.value, "notes": gap.uncertainty.notes or "",
                     "evidence": sorted(gap.evidence), "net_debt": _value(gap.assumptions.get("net_debt"))})
    return rows


def _observation_record(o) -> dict:
    return {"observation_id": o.observation_id, "metric_id": o.metric_id, "company_id": o.company_id,
            "category": o.category.value, "value": _value(o.reported_value), "effective_at": _iso(o.effective_at),
            "publicly_available_at": _iso(o.publicly_available_at), "ingested_at": _iso(o.ingested_at),
            "recorded_at": _iso(o.recorded_at), "claim_id": o.claim_id, "source_id": o.source_id,
            "source_chunk_id": o.source_chunk_id, "source_content_hash": o.source_content_hash,
            "derivation": None if o.derivation is None else {
                "inputs": list(o.derivation.input_observation_ids), "methodology_version": o.derivation.methodology_version,
                "formula": o.derivation.formula}}


def _fingerprint(record: dict) -> str:
    return json.dumps(record, sort_keys=True, default=str)


# ------------------------------------------------- step 1 (master) ---------------------------------------------

def export_master() -> None:
    try:
        import investment_engine.point_in_time.net_debt_components  # noqa: F401
        raise SystemExit("export-master must run under the pinned master's code (PYTHONPATH=<master worktree>/src)")
    except ImportError:
        pass
    from investment_engine.point_in_time import market_data as md
    R2 = _local("contract_simulation")
    _m, responses, accepted = s1._load_inputs(md.decode_sec_json)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for layout in LAYOUTS:
        issuers = {}
        for ticker, cik in sorted(s0b3.SAMPLE.items()):
            docs, chunks, metrics, identities = R2._store(ticker, cik, responses, accepted, layout)
            documents = [{"document_version_id": d.document_version_id, "source_id": d.source_id,
                          "source_type": d.source_type, "document_location": d.document_location,
                          "raw_text": d.raw_content.text, "content_hash": d.content_hash,
                          "publicly_available_at": _iso(d.publicly_available_at), "ingested_at": _iso(d.ingested_at),
                          "recorded_at": _iso(d.recorded_at), "source_published_at": _iso(d.source_published_at),
                          "metadata": dict(d.metadata)} for d in docs._by_version.values()]
            observations = [_observation_record(o) for o in metrics._by_id.values()]  # master insertion order
            issuers[ticker] = {"documents": documents, "observations": observations,
                               "engine_rows": _engine_rows(ticker, docs, chunks, metrics, identities, f"master-{layout}")}
        (EXPORT_DIR / f"{layout}.json").write_text(json.dumps(
            {"pinned_master": PINNED_MASTER, "layout": layout, "issuers": issuers}, sort_keys=True) + "\n")
        print(layout, "exported")


# ------------------------------------------------ step 2 (this branch) -----------------------------------------

def _legacy_store(ticker, cik, responses, accepted, export_issuer):
    """The store master's producer populated, rebuilt under this branch's code: master's documents, then the
    unchanged revenue and share ingestion, then master's own debt components and NET_DEBT derivations."""
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.documents import (
        InMemorySourceChunkRepository, InMemorySourceDocumentRepository, RawDocumentContent, SourceDocument,
    )
    from investment_engine.point_in_time.metrics import (
        DerivationInfo, InMemoryMetricObservationRepository, MetricObservation, MetricValueCategory,
    )
    from investment_engine.point_in_time.net_debt_components import COMPONENT_METRIC_IDS
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    metrics = InMemoryMetricObservationRepository(docs, chunks)
    identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
    parse = lambda s: dt.datetime.fromisoformat(s) if s else None  # noqa: E731
    for d in export_issuer["documents"]:
        raw = RawDocumentContent(d["raw_text"])
        docs.add(SourceDocument(
            document_version_id=d["document_version_id"], source_id=d["source_id"], source_type=d["source_type"],
            document_location=d["document_location"], raw_content=raw, content_hash=d["content_hash"],
            publicly_available_at=parse(d["publicly_available_at"]), ingested_at=parse(d["ingested_at"]),
            recorded_at=parse(d["recorded_at"]), source_published_at=parse(d["source_published_at"]), metadata=d["metadata"]))
    non_debt = [p for p in s0b3.CONCEPTS if p not in md.DEBT_COMPONENT_METRIC_IDS]
    md.metric_observations_from_xbrl_facts(  # every layout ingests these in its first run, at RECORDED
        company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in non_debt},
        filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics, run_id="H-LEGACY",
        methodology_version="methodology_v2.4", ingested_at=s1.RECORDED, recorded_at=s1.RECORDED,
        chunks=chunks, period_identities=identities,
    )
    for r in export_issuer["observations"]:
        if r["metric_id"] not in COMPONENT_METRIC_IDS and r["metric_id"] != "NET_DEBT":
            continue
        value = r["value"]
        if isinstance(value, dict):
            value = float(value["non_finite"])
        metrics.add(MetricObservation(
            observation_id=r["observation_id"], metric_id=r["metric_id"], company_id=r["company_id"],
            category=MetricValueCategory(r["category"]), reported_value=value, effective_at=parse(r["effective_at"]),
            publicly_available_at=parse(r["publicly_available_at"]), ingested_at=parse(r["ingested_at"]),
            recorded_at=parse(r["recorded_at"]), claim_id=r["claim_id"], source_id=r["source_id"],
            source_chunk_id=r["source_chunk_id"], source_content_hash=r["source_content_hash"],
            derivation=None if r["derivation"] is None else DerivationInfo(
                input_observation_ids=tuple(r["derivation"]["inputs"]),
                methodology_version=r["derivation"]["methodology_version"], formula=r["derivation"]["formula"]),
        ))
    return docs, chunks, metrics, identities


def _engine_net_debt(metrics, docs, ticker, as_of, anchor) -> dict:
    """The net-debt input as this branch's engine resolves it at the anchor (its own `_resolve_net_debt`)."""
    from investment_engine.expectations import reverse_dcf as rd
    resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", ticker, as_of, anchor)
    reason = resolution.reason.value if resolution.reason else None
    condition = {None: "RESOLVED", "VALUE_CONFLICT": "CONFLICT", "CASH_VALUE_CONFLICT": "CONFLICT", "MISSING": "MISSING",
                 "INCOHERENT_SNAPSHOT": "INCOHERENT_SNAPSHOT"}.get(reason, f"INSUFFICIENT:{reason}")
    return {"condition": condition, "reason": reason,
            "value": _value(resolution.observation.reported_value) if resolution.observation else None,
            "comparison_only": list(resolution.comparison_only_ids)}


def _category(status: str, notes: str) -> str:
    for token, label in (("[NET_DEBT_NOT_REVALIDATED]", "NET_DEBT_NOT_REVALIDATED"),
                         ("[UNRECONCILED_COMBINED_DEBT_TOTAL]", "NET_DEBT_UNRECONCILED_COMBINED_TOTAL"),
                         ("[CASH_VALUE_CONFLICT]", "NET_DEBT_CASH_VALUE_CONFLICT")):
        if token in notes:
            return label
    if "[VALUE_CONFLICT]" in notes and "metric_id='NET_DEBT'" in notes:
        return "NET_DEBT_VALUE_CONFLICT_WITH_COMPARISON_ONLY_CLAIM"
    return s2.blocker(status, notes[:220])


def compare() -> None:
    try:
        import investment_engine.point_in_time.net_debt_components  # noqa: F401
    except ImportError:
        raise SystemExit("compare must run under this branch's code (PYTHONPATH=src)")
    from investment_engine.point_in_time import market_data as md
    R2 = _local("contract_simulation")
    R5 = _local("contract_simulation_r5")
    baseline = json.loads((HERE / "baseline_inventory.json").read_text())
    _m, responses, accepted = s1._load_inputs(md.decode_sec_json)
    exports, export_hashes = {}, {}
    for layout in LAYOUTS:
        raw = (EXPORT_DIR / f"{layout}.json").read_bytes()
        export_hashes[layout] = hashlib.sha256(raw).hexdigest()
        exports[layout] = json.loads(raw)
        assert exports[layout]["pinned_master"] == PINNED_MASTER
    full = R5.POLICIES[-1]
    rows_out = {}
    fidelity = {}
    producer = {}
    for layout in LAYOUTS:
        rows_out[layout] = {}
        fidelity[layout] = {}
        producer[layout] = {}
        for ticker, cik in sorted(s0b3.SAMPLE.items()):
            export_issuer = exports[layout]["issuers"][ticker]
            legacy = _legacy_store(ticker, cik, responses, accepted, export_issuer)
            fingerprints_master = Counter(_fingerprint(r) for r in export_issuer["observations"])
            fingerprints_legacy = Counter(_fingerprint(_observation_record(o)) for o in legacy[2]._by_id.values())
            documents_equal = sorted(d["document_version_id"] for d in export_issuer["documents"]) == sorted(legacy[0]._by_version)
            fidelity[layout][ticker] = {"observations_equal": fingerprints_master == fingerprints_legacy,
                                        "documents_equal": documents_equal,
                                        "observations": sum(fingerprints_master.values())}
            fresh = R2._store(ticker, cik, responses, accepted, layout)
            fresh_net_debt = [o for o in fresh[2]._by_id.values() if o.metric_id == "NET_DEBT"]
            legacy_net_debt = [o for o in legacy[2]._by_id.values() if o.metric_id == "NET_DEBT"]
            producer[layout][ticker] = {
                "net_debt_observations": {"legacy": len(legacy_net_debt), "fresh": len(fresh_net_debt)},
                "net_debt_ids_only_in_legacy": len({o.observation_id for o in legacy_net_debt} - {o.observation_id for o in fresh_net_debt}),
                "net_debt_ids_only_in_fresh": len({o.observation_id for o in fresh_net_debt} - {o.observation_id for o in legacy_net_debt}),
                "same_id_different_value": sum(1 for o in fresh_net_debt for p in legacy_net_debt
                                               if o.observation_id == p.observation_id and o.reported_value != p.reported_value),
            }
            engine = {"legacy": _engine_rows(ticker, *legacy, f"legacy-{layout}"),
                      "fresh": _engine_rows(ticker, *fresh, f"fresh-{layout}")}
            out_rows = []
            for i, (as_of, base_row) in enumerate(zip(s0b3.GRID, baseline["issuers"][ticker]["rows"])):
                master_row = export_issuer["engine_rows"][i]
                row = {"as_of": as_of.date().isoformat(), "master": {
                    "status": master_row["status"], "category": s2.blocker(master_row["status"], master_row["notes"][:220]),
                    "net_debt": master_row["net_debt"], "evidence": master_row["evidence"]}}
                for store_type, (docs, chunks, metrics, identities) in (("legacy", legacy), ("fresh", fresh)):
                    e = engine[store_type][i]
                    anchor = dt.datetime.fromisoformat(e["anchor"] + "T00:00:00+00:00") if e["anchor"] else None
                    assert e["anchor"] == base_row["anchor"] == master_row["anchor"], (layout, ticker, e["as_of"])
                    impl = _engine_net_debt(metrics, docs, ticker, as_of, anchor)
                    model = R5.net_debt_condition_r5(metrics.research_as_of, metrics.get, docs, "RESEARCH", ticker, as_of,
                                                     anchor, full, "COMPARISON_ONLY")
                    model_status, _p = R2.compose(base_row["conditions"]["revenue"]["reason"],
                                                  base_row["conditions"]["diluted_shares"]["reason"], model)
                    model_value = _value(model["resolved_value"]) if model["condition"] == "RESOLVED" else None
                    def metric_of(observation_id, _stores=(metrics, legacy[2])):
                        found = next((s.get(observation_id) for s in _stores if s.get(observation_id) is not None), None)
                        return found.metric_id if found is not None else "PRICE_OR_OTHER"
                    row[store_type] = {
                        "status": e["status"], "category": _category(e["status"], e["notes"]), "net_debt": e["net_debt"],
                        "net_debt_input": impl, "evidence": e["evidence"],
                        "evidence_added_vs_master": sorted(f"{metric_of(i)}|{i}" for i in set(e["evidence"]) - set(master_row["evidence"])),
                        "evidence_removed_vs_master": sorted(f"{metric_of(i)}|{i}" for i in set(master_row["evidence"]) - set(e["evidence"])),
                        "reference_model": {"status": model_status, "condition": model["condition"], "value": model_value},
                        "matches_reference_model": (e["status"] == model_status and impl["condition"] == model["condition"]
                                                    and impl["value"] == model_value),
                    }
                out_rows.append(row)
            rows_out[layout][ticker] = out_rows
    if not all(v["observations_equal"] and v["documents_equal"] for f in fidelity.values() for v in f.values()):
        raise SystemExit(f"legacy-store reconstruction does not match the master export: {fidelity}")
    summary = _summarize(rows_out, producer)
    out = {
        "label": "S0 data-blocker investigation, part H (APPENDED): the implemented net-debt contract (owner authorization "
                 "2026-10-12) compared with the pinned master and with the RFC reference model. Read-only.",
        "pinned_master": PINNED_MASTER,
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "master_export_sha256": export_hashes,
        "inputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in (
            "baseline_inventory.json", "contract_simulation.py", "contract_simulation_r5.py", "contract_simulation_r5.json")},
        "legacy_reconstruction_fidelity": fidelity,
        "producer_net_debt_observations": producer,
        "summary": summary,
        "rows": rows_out,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps(summary["status_counts"], indent=1))
    print(json.dumps({k: summary[k] for k in ("reference_model_mismatches", "layout_independence", "usable_set")}, indent=1))


def _summarize(rows_out: dict, producer: dict) -> dict:
    summary = {"status_counts": {}, "category_counts": {}, "usable_set": {}, "usable_set_changes_vs_master": {},
               "status_changes_vs_master": {}, "evidence_changes_vs_master": {}, "reference_model_mismatches": {},
               "layout_independence": {}, "fresh_vs_legacy": {}, "producer_totals": {}}
    for layout, issuers in rows_out.items():
        flat = [(t, r) for t, rs in issuers.items() for r in rs]
        summary["status_counts"][f"{layout}|master"] = dict(sorted(Counter(r["master"]["status"] for _, r in flat).items()))
        master_usable = {(t, r["as_of"]) for t, r in flat if r["master"]["status"] == "SOLVED"}
        summary["usable_set"][f"{layout}|master"] = sorted(f"{t} {d}" for t, d in master_usable)
        for store_type in ("legacy", "fresh"):
            key = f"{layout}|{store_type}"
            summary["status_counts"][key] = dict(sorted(Counter(r[store_type]["status"] for _, r in flat).items()))
            summary["status_counts"][f"{key}|reference_model"] = dict(sorted(Counter(
                r[store_type]["reference_model"]["status"] for _, r in flat).items()))
            summary["category_counts"][key] = dict(sorted(Counter(f"{t}:{r[store_type]['category']}" for t, r in flat).items()))
            usable = {(t, r["as_of"]) for t, r in flat if r[store_type]["status"] == "SOLVED"}
            summary["usable_set"][key] = sorted(f"{t} {d}" for t, d in usable)
            summary["usable_set_changes_vs_master"][key] = {
                "lost": sorted(f"{t} {d}" for t, d in master_usable - usable), "gained": sorted(f"{t} {d}" for t, d in usable - master_usable)}
            summary["status_changes_vs_master"][key] = dict(sorted(Counter(
                f"{t}: {r['master']['status']}:{r['master']['category']} -> {r[store_type]['status']}:{r[store_type]['category']}"
                for t, r in flat if (r["master"]["status"], r["master"]["category"]) != (r[store_type]["status"], r[store_type]["category"])
            ).items()))
            added = Counter()
            removed = Counter()
            for t, r in flat:
                for i in r[store_type]["evidence_added_vs_master"]:
                    added[f"{t}:{i.split('|')[0]}"] += 1
                for i in r[store_type]["evidence_removed_vs_master"]:
                    removed[f"{t}:{i.split('|')[0]}"] += 1
            summary["evidence_changes_vs_master"][key] = {
                "rows_with_changed_evidence": sum(1 for _, r in flat if r[store_type]["evidence_added_vs_master"] or r[store_type]["evidence_removed_vs_master"]),
                "ids_added_by_issuer_and_kind": dict(sorted(added.items())), "ids_removed_by_issuer_and_kind": dict(sorted(removed.items())),
                "rows_whose_net_debt_input_holds_comparison_only_claims": dict(sorted(Counter(
                    t for t, r in flat if r[store_type]["net_debt_input"]["comparison_only"]).items())),
                "solved_rows_holding_comparison_only_claims": sum(
                    1 for _, r in flat if r[store_type]["net_debt_input"]["comparison_only"] and r[store_type]["status"] == "SOLVED"),
            }
            summary["reference_model_mismatches"][key] = [
                {"ticker": t, "as_of": r["as_of"], "implementation": [r[store_type]["status"], r[store_type]["net_debt_input"]],
                 "reference_model": r[store_type]["reference_model"]}
                for t, r in flat if not r[store_type]["matches_reference_model"]]
        summary["fresh_vs_legacy"][layout] = dict(sorted(Counter(
            f"{t}: legacy {r['legacy']['status']}:{r['legacy']['net_debt_input']['condition']} -> fresh {r['fresh']['status']}:{r['fresh']['net_debt_input']['condition']}"
            for t, r in flat if (r["legacy"]["status"], r["legacy"]["net_debt_input"]["condition"]) != (r["fresh"]["status"], r["fresh"]["net_debt_input"]["condition"])
        ).items()))
        summary["producer_totals"][layout] = {
            "net_debt_observations_legacy": sum(v["net_debt_observations"]["legacy"] for v in producer[layout].values()),
            "net_debt_observations_fresh": sum(v["net_debt_observations"]["fresh"] for v in producer[layout].values()),
            "ids_only_in_legacy": sum(v["net_debt_ids_only_in_legacy"] for v in producer[layout].values()),
            "ids_only_in_fresh": sum(v["net_debt_ids_only_in_fresh"] for v in producer[layout].values()),
            "same_id_different_value": sum(v["same_id_different_value"] for v in producer[layout].values()),
        }
    for store_type in ("master", "legacy", "fresh"):
        def signature(layout):
            return {(t, r["as_of"]): (r[store_type]["status"] if store_type == "master" else r[store_type]["status"],
                                      None if store_type == "master" else r[store_type]["net_debt_input"]["condition"])
                    for t, rs in rows_out[layout].items() for r in rs}
        reference = signature("SINGLE")
        result = {}
        for layout in LAYOUTS:
            current = signature(layout)
            differing = sorted(f"{t} {d}: {reference[(t, d)]} -> {current[(t, d)]}" for (t, d) in reference if reference[(t, d)] != current[(t, d)])
            status_differing = sum(1 for k in reference if reference[k][0] != current[k][0])
            usable_ref = {k for k, v in reference.items() if v[0] == "SOLVED"}
            usable_cur = {k for k, v in current.items() if v[0] == "SOLVED"}
            result[layout] = {"identical_status_and_net_debt_condition": not differing, "rows_with_different_status": status_differing,
                              "usable_set_identical_to_SINGLE": usable_ref == usable_cur,
                              "differences_by_issuer": dict(Counter(x.split(" ")[0] for x in differing))}
        summary["layout_independence"][store_type] = result
    return summary


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "export-master":
        export_master()
    elif command == "compare":
        compare()
    else:
        raise SystemExit(__doc__)
