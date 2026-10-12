"""S0 data-blocker investigation, part I: the repaired net-debt implementation (owner review of #32, 2026-10-12)
compared with the initial implementation (ee8d6d9, measured in part H), with the pinned master and with the RFC
reference model. APPENDED: parts A-H and their outputs are read only and never rewritten.

Read-only diagnostic. Nothing is persisted, and production modules run as they are. It runs in two steps:

    # 1. Under the initial implementation (ee8d6d9): export its results
    git worktree add <scratch>/initial-ee8d6d9 ee8d6d9
    PYTHONPATH=<scratch>/initial-ee8d6d9/src:. .venv/bin/python \\
        diagnostics/s0_net_debt_blockers/repair_comparison.py export-initial
    # 2. Under this branch: compare
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/repair_comparison.py compare

Step 1 writes `data/s0_net_debt_blockers/initial_export/<LAYOUT>.json` (git-ignored; derived and reproducible), with
the hashes of the production sources it ran. Step 2 checks those hashes against `ee8d6d9`.

Both steps measure in the same way, using part H's own functions:
- **Inputs:** #24's DEVELOPMENT data, and part H's master export (`data/s0_net_debt_blockers/master_export/`), whose
  hashes are checked against part H's record.
- **Legacy stores:** rebuilt from that export, with part H's fidelity check.
- **Fresh stores:** built by the producer under test, layout by layout. Each run's ingestion result is kept, and
  the store must equal the one part H's own builder produces.
- **Evaluations:** the reverse DCF on all 19 dates, with full notes, and the net-debt input that the engine's own
  `_resolve_net_debt` resolves at the anchor.

Step 2 writes `repair_comparison.json`. For legacy and fresh stores **separately**, it lists every outcome or piece
of evidence that changed between the initial and the repaired implementation:
- **Per evaluation:** status, blocker category, net-debt value, the net-debt input, evidence ids and notes. A notes
  change is classified as the gap-2 append (" | net debt evidence: ...") or as something else.
- **Producer (fresh stores only):** every stored observation, the NET_DEBT and component records, and each run's
  NET_DEBT skips. Legacy stores hold master's own NET_DEBT records and are never re-derived.

It also re-checks:
- that step 1 reproduces part H's committed rows exactly;
- the repaired rows against the RFC reference model (`contract_simulation_r5.py`);
- status counts and the usable set against master, and against part H's summary.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXPORT_DIR = REPO / "data" / "s0_net_debt_blockers" / "initial_export"
OUT = HERE / "repair_comparison.json"
INITIAL = "ee8d6d9"  # the initial implementation of #32, measured in part H
PRODUCTION_SOURCES = (
    "investment_engine/point_in_time/market_data.py",
    "investment_engine/point_in_time/net_debt_components.py",
    "investment_engine/point_in_time/metrics.py",
    "investment_engine/point_in_time/documents.py",
    "investment_engine/point_in_time/storage_jsonl.py",
    "investment_engine/point_in_time/temporal.py",
    "investment_engine/expectations/reverse_dcf.py",
)
NOTE_APPEND = " | net debt evidence: "
ROW_FIELDS = ("status", "category", "net_debt", "net_debt_input", "evidence", "notes")


def _part_h():
    name = "s0_net_debt_implementation_comparison"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / "implementation_comparison.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _source_hashes() -> dict:
    import investment_engine
    root = Path(investment_engine.__file__).resolve().parents[1]
    return {rel: _sha256((root / rel).read_bytes()) for rel in PRODUCTION_SOURCES}


def _is_repaired_code() -> bool:
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    return hasattr(InMemoryMetricObservationRepository, "research_as_of_at_period")


def _fresh_store(H, R2, ticker, cik, responses, accepted, layout):
    """Part H's fresh store (`contract_simulation._store`), keeping each run's ingestion result."""
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    metrics = InMemoryMetricObservationRepository(docs, chunks)
    identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
    all_pairs = list(H.s0b3.CONCEPTS)
    runs = {"SINGLE": [all_pairs],
            "COMBINED_FIRST": [[p for p in all_pairs if p not in R2.DEBT_PAIRS], sorted(R2.DEBT_PAIRS | R2.CASH_PAIRS)],
            "COMPONENTS_FIRST": [[p for p in all_pairs if p != R2.COMBINED_PAIR], sorted({R2.COMBINED_PAIR} | R2.CASH_PAIRS)],
            }[layout]
    results = []
    for n, pairs in enumerate(runs):
        recorded = H.s1.RECORDED + dt.timedelta(days=n)
        results.append(md.metric_observations_from_xbrl_facts(
            company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in pairs},
            filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics, run_id=f"S0-ND-{layout}-{n}",
            methodology_version="methodology_v2.4", ingested_at=recorded, recorded_at=recorded,
            chunks=chunks, period_identities=identities,
        ))
    return (docs, chunks, metrics, identities), results


def _fingerprints(H, metrics) -> Counter:
    return Counter(H._fingerprint(H._observation_record(o)) for o in metrics._by_id.values())


def _evaluate(H, ticker, store, label, model=None) -> list[dict]:
    """Part H's engine rows with full notes, the engine's own net-debt input and, when `model` is given (step 2
    only), the RFC reference model's outcome on the same store (part H's comparison)."""
    docs, _chunks, metrics, _identities = store
    rows = H._engine_rows(ticker, *store, label)
    for i, (row, as_of) in enumerate(zip(rows, H.s0b3.GRID)):
        anchor = dt.datetime.fromisoformat(row["anchor"] + "T00:00:00+00:00") if row["anchor"] else None
        row["category"] = H._category(row["status"], row["notes"])
        row["net_debt_input"] = H._engine_net_debt(metrics, docs, ticker, as_of, anchor)
        if model is not None:
            R2, R5, full, base_rows = model
            outcome = R5.net_debt_condition_r5(metrics.research_as_of, metrics.get, docs, "RESEARCH", ticker, as_of,
                                               anchor, full, "COMPARISON_ONLY")
            status, _p = R2.compose(base_rows[i]["conditions"]["revenue"]["reason"],
                                    base_rows[i]["conditions"]["diluted_shares"]["reason"], outcome)
            row["reference_model"] = {"status": status, "condition": outcome["condition"],
                                      "value": H._value(outcome["resolved_value"]) if outcome["condition"] == "RESOLVED" else None}
    return rows


def _measure(with_reference_model: bool = False) -> dict:
    """The same measurement under whichever implementation is on PYTHONPATH."""
    import investment_engine
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time.net_debt_components import COMPONENT_METRIC_IDS
    H = _part_h()
    R2 = H._local("contract_simulation")
    R5 = H._local("contract_simulation_r5")
    baseline = json.loads((HERE / "baseline_inventory.json").read_text())
    _m, responses, accepted = H.s1._load_inputs(md.decode_sec_json)
    print("measuring under", Path(investment_engine.__file__).resolve().parents[1], file=sys.stderr)
    out = {}
    for layout in H.LAYOUTS:
        export = json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes())
        assert export["pinned_master"] == H.PINNED_MASTER
        out[layout] = {}
        for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
            export_issuer = export["issuers"][ticker]
            legacy = H._legacy_store(ticker, cik, responses, accepted, export_issuer)
            fidelity = (Counter(H._fingerprint(r) for r in export_issuer["observations"]) == _fingerprints(H, legacy[2])
                        and sorted(d["document_version_id"] for d in export_issuer["documents"]) == sorted(legacy[0]._by_version))
            fresh, results = _fresh_store(H, R2, ticker, cik, responses, accepted, layout)
            builder = R2._store(ticker, cik, responses, accepted, layout)
            fresh_prints = _fingerprints(H, fresh[2])
            model = (R2, R5, R5.POLICIES[-1], baseline["issuers"][ticker]["rows"]) if with_reference_model else None
            out[layout][ticker] = {
                "legacy_fidelity": fidelity,
                "fresh_equals_part_h_builder": fresh_prints == _fingerprints(H, builder[2]),
                "legacy": _evaluate(H, ticker, legacy, f"I-legacy-{layout}", model),
                "fresh": _evaluate(H, ticker, fresh, f"I-fresh-{layout}", model),
                "fresh_producer": {
                    "observation_count": sum(fresh_prints.values()),
                    "observations_sha256": _sha256("\n".join(sorted(fresh_prints.elements())).encode()),
                    "net_debt_and_component_records": sorted(
                        (H._observation_record(o) for o in fresh[2]._by_id.values()
                         if o.metric_id in COMPONENT_METRIC_IDS or o.metric_id == "NET_DEBT"),
                        key=lambda r: r["observation_id"]),
                    "runs": [{"net_debt_written": sorted(o.observation_id for o in r.observations if o.metric_id == "NET_DEBT"),
                              "net_debt_skips": [s for s in r.skipped if s.startswith("NET_DEBT")]} for r in results],
                },
            }
    return out


# ------------------------------------------------ step 1 (initial) ---------------------------------------------

def export_initial() -> None:
    try:
        import investment_engine.point_in_time.net_debt_components  # noqa: F401
    except ImportError:
        raise SystemExit("export-initial must run under the initial implementation (PYTHONPATH=<ee8d6d9 worktree>/src)")
    if _is_repaired_code():
        raise SystemExit("export-initial must run under the initial implementation, not the repaired one")
    H = _part_h()
    sources = _source_hashes()
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for layout, issuers in _measure().items():
        (EXPORT_DIR / f"{layout}.json").write_text(json.dumps(
            {"implementation": INITIAL, "layout": layout, "production_sources_sha256": sources,
             "master_export_sha256": _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()), "issuers": issuers},
            sort_keys=True, default=str) + "\n")
        print(layout, "exported")


# ------------------------------------------------ step 2 (repaired) --------------------------------------------

def _git_blob_sha256(commit: str, rel: str) -> str:
    return _sha256(subprocess.run(["git", "show", f"{commit}:src/{rel}"], cwd=REPO, check=True, capture_output=True).stdout)


def _row_changes(initial: dict, repaired: dict) -> dict:
    changes = {}
    for field in ROW_FIELDS:
        if initial[field] != repaired[field]:
            changes[field] = {"initial": initial[field], "repaired": repaired[field]}
    if "notes" in changes:
        before, after = initial["notes"], repaired["notes"]
        changes["notes"]["kind"] = ("GAP2_NET_DEBT_EVIDENCE_APPENDED"
                                    if after.startswith(before) and after[len(before):].startswith(NOTE_APPEND)
                                    else "OTHER")
    return changes


def _store_changes(initial: dict, repaired: dict, store_type: str) -> dict:
    rows, changed, by_field, by_issuer, note_kinds, note_categories = 0, [], Counter(), Counter(), Counter(), Counter()
    for layout, issuers in repaired.items():
        for ticker, measured in issuers.items():
            for before, after in zip(initial[layout][ticker][store_type], measured[store_type]):
                rows += 1
                assert before["as_of"] == after["as_of"] and before["anchor"] == after["anchor"]
                changes = _row_changes(before, after)
                if not changes:
                    continue
                changed.append({"layout": layout, "ticker": ticker, "as_of": after["as_of"], "changes": changes})
                by_issuer[f"{layout}|{ticker}"] += 1
                for field in changes:
                    by_field[field] += 1
                if "notes" in changes:
                    note_kinds[changes["notes"]["kind"]] += 1
                    note_categories[f"{after['status']}:{after['category']}"] += 1
    return {"rows_compared": rows, "rows_changed": len(changed), "changed_rows_by_field": dict(sorted(by_field.items())),
            "changed_rows_by_layout_and_issuer": dict(sorted(by_issuer.items())),
            "notes_changes_by_kind": dict(sorted(note_kinds.items())),
            "notes_changes_by_status_and_primary_blocker": dict(sorted(note_categories.items())),
            "changed_rows": changed}


def _producer_changes(initial: dict, repaired: dict) -> dict:
    changed = []
    for layout, issuers in repaired.items():
        for ticker, measured in issuers.items():
            before, after = initial[layout][ticker]["fresh_producer"], measured["fresh_producer"]
            if before == after:
                continue
            entry = {"layout": layout, "ticker": ticker}
            if before["observations_sha256"] != after["observations_sha256"]:
                entry["observations"] = {"initial_count": before["observation_count"], "repaired_count": after["observation_count"]}
            initial_records = {r["observation_id"]: r for r in before["net_debt_and_component_records"]}
            repaired_records = {r["observation_id"]: r for r in after["net_debt_and_component_records"]}
            entry["records_only_initial"] = sorted(set(initial_records) - set(repaired_records))
            entry["records_only_repaired"] = sorted(set(repaired_records) - set(initial_records))
            entry["records_changed"] = sorted(i for i in set(initial_records) & set(repaired_records)
                                              if initial_records[i] != repaired_records[i])
            entry["runs"] = [{"run": n, "net_debt_written": {"initial": b["net_debt_written"], "repaired": a["net_debt_written"]},
                              "skips_only_initial": [s for s in b["net_debt_skips"] if s not in a["net_debt_skips"]],
                              "skips_only_repaired": [s for s in a["net_debt_skips"] if s not in b["net_debt_skips"]]}
                             for n, (b, a) in enumerate(zip(before["runs"], after["runs"])) if b != a]
            changed.append(entry)
    stores = sum(len(issuers) for issuers in repaired.values())
    return {"stores_compared": stores, "stores_changed": len(changed), "changed_stores": changed}


def _part_h_reproduction(initial: dict, part_h: dict) -> dict:
    compared, mismatches = 0, []
    for layout, issuers in initial.items():
        for ticker, measured in issuers.items():
            for store_type in ("legacy", "fresh"):
                for row, committed in zip(measured[store_type], part_h["rows"][layout][ticker]):
                    compared += 1
                    reference = committed[store_type]
                    for field in ("status", "category", "net_debt", "net_debt_input", "evidence"):
                        if json.loads(json.dumps(row[field], default=str)) != reference[field]:
                            mismatches.append({"layout": layout, "ticker": ticker, "as_of": row["as_of"],
                                               "store": store_type, "field": field})
    return {"rows_compared": compared, "mismatches": mismatches}


def _repaired_summary(H, repaired: dict) -> dict:
    """Status counts, usable sets and reference-model agreement of the repaired implementation (part H's checks)."""
    summary = {"status_counts": {}, "usable_set": {}, "usable_set_changes_vs_master": {}, "reference_model_mismatches": {}}
    for layout, issuers in repaired.items():
        export = json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes())
        master_rows = [(t, r) for t in issuers for r in export["issuers"][t]["engine_rows"]]
        master_usable = {(t, r["as_of"]) for t, r in master_rows if r["status"] == "SOLVED"}
        summary["status_counts"][f"{layout}|master"] = dict(sorted(Counter(r["status"] for _t, r in master_rows).items()))
        summary["usable_set"][f"{layout}|master"] = sorted(f"{t} {d}" for t, d in master_usable)
        for store_type in ("legacy", "fresh"):
            key = f"{layout}|{store_type}"
            flat = [(t, r) for t, measured in issuers.items() for r in measured[store_type]]
            usable = {(t, r["as_of"]) for t, r in flat if r["status"] == "SOLVED"}
            summary["status_counts"][key] = dict(sorted(Counter(r["status"] for _t, r in flat).items()))
            summary["usable_set"][key] = sorted(f"{t} {d}" for t, d in usable)
            summary["usable_set_changes_vs_master"][key] = {
                "lost": sorted(f"{t} {d}" for t, d in master_usable - usable), "gained": sorted(f"{t} {d}" for t, d in usable - master_usable)}
            summary["reference_model_mismatches"][key] = [
                {"ticker": t, "as_of": r["as_of"], "implementation": [r["status"], r["net_debt_input"]],
                 "reference_model": r["reference_model"]}
                for t, r in flat
                if not (r["status"] == r["reference_model"]["status"]
                        and r["net_debt_input"]["condition"] == r["reference_model"]["condition"]
                        and r["net_debt_input"]["value"] == r["reference_model"]["value"])]
    return summary


def compare() -> None:
    if not _is_repaired_code():
        raise SystemExit("compare must run under this branch's repaired code (PYTHONPATH=src)")
    H = _part_h()
    part_h_raw = (HERE / "implementation_comparison.json").read_bytes()
    part_h = json.loads(part_h_raw)
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in H.LAYOUTS}
    if master_hashes != part_h["master_export_sha256"]:
        raise SystemExit(f"the master export differs from the one part H measured: {master_hashes}")
    initial, initial_hashes, initial_sources = {}, {}, {}
    for layout in H.LAYOUTS:
        raw = (EXPORT_DIR / f"{layout}.json").read_bytes()
        export = json.loads(raw)
        assert export["implementation"] == INITIAL and export["master_export_sha256"] == master_hashes[layout]
        initial_hashes[layout] = _sha256(raw)
        initial_sources[layout] = export["production_sources_sha256"]
        initial[layout] = export["issuers"]
    expected_sources = {rel: _git_blob_sha256(INITIAL, rel) for rel in PRODUCTION_SOURCES}
    sources_verified = all(sources == expected_sources for sources in initial_sources.values())
    if not sources_verified:
        raise SystemExit("the initial export did not run the production sources of ee8d6d9")
    repaired = json.loads(json.dumps(_measure(with_reference_model=True), default=str))
    checks = {
        "legacy_reconstruction_fidelity": all(m["legacy_fidelity"] for i in repaired.values() for m in i.values())
                                          and all(m["legacy_fidelity"] for i in initial.values() for m in i.values()),
        "fresh_store_equals_part_h_builder": all(m["fresh_equals_part_h_builder"] for i in repaired.values() for m in i.values())
                                             and all(m["fresh_equals_part_h_builder"] for i in initial.values() for m in i.values()),
    }
    if not all(checks.values()):
        raise SystemExit(f"a fidelity check failed: {checks}")
    repaired_summary = _repaired_summary(H, repaired)
    out = {
        "label": "S0 data-blocker investigation, part I (APPENDED): the repaired net-debt implementation (owner review of "
                 "#32, 2026-10-12) compared with the initial implementation (ee8d6d9, part H), master and the RFC "
                 "reference model. Read-only.",
        "initial_implementation": INITIAL,
        "pinned_master": H.PINNED_MASTER,
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "inputs_sha256": {"master_export": master_hashes, "initial_export": initial_hashes,
                          "implementation_comparison.json": _sha256(part_h_raw),
                          **{n: _sha256((HERE / n).read_bytes()) for n in (
                              "implementation_comparison.py", "baseline_inventory.json", "contract_simulation.py",
                              "contract_simulation_r5.py")}},
        "production_sources_sha256": {"initial (verified against git)": expected_sources, "repaired": _source_hashes()},
        "checks": {**checks, "initial_export_ran_ee8d6d9_sources": sources_verified},
        "initial_export_reproduces_part_h": _part_h_reproduction(initial, part_h),
        "changes_initial_to_repaired": {
            "legacy_stores": {"evaluations": _store_changes(initial, repaired, "legacy"),
                              "producer": "not applicable: legacy stores hold master's own NET_DEBT records, rebuilt "
                                          "from the export; the repaired producer never re-derives them"},
            "fresh_stores": {"evaluations": _store_changes(initial, repaired, "fresh"),
                             "producer": _producer_changes(initial, repaired)},
        },
        "repaired_summary": repaired_summary,
        "repaired_status_counts_equal_part_h": {
            key: repaired_summary["status_counts"][key] == part_h["summary"]["status_counts"][key]
            for key in repaired_summary["status_counts"]},
        "repaired_usable_set_equal_part_h": {
            key: repaired_summary["usable_set"][key] == part_h["summary"]["usable_set"][key]
            for key in repaired_summary["usable_set"]},
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    brief = {
        "checks": out["checks"],
        "part_h_reproduction_mismatches": len(out["initial_export_reproduces_part_h"]["mismatches"]),
        "legacy": {k: v for k, v in out["changes_initial_to_repaired"]["legacy_stores"]["evaluations"].items() if k != "changed_rows"},
        "fresh": {k: v for k, v in out["changes_initial_to_repaired"]["fresh_stores"]["evaluations"].items() if k != "changed_rows"},
        "fresh_producer_stores_changed": out["changes_initial_to_repaired"]["fresh_stores"]["producer"]["stores_changed"],
        "reference_model_mismatches": {k: len(v) for k, v in repaired_summary["reference_model_mismatches"].items()},
        "status_counts_equal_part_h": out["repaired_status_counts_equal_part_h"],
        "usable_set_equal_part_h": out["repaired_usable_set_equal_part_h"],
    }
    print(json.dumps(brief, indent=1))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "export-initial":
        export_initial()
    elif command == "compare":
        compare()
    else:
        raise SystemExit(__doc__)
