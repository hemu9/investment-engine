"""Annual-period RFC stage 1: behaviour comparison against the pinned baseline (`ebce582`, master before
stage 1), on the #24 DEVELOPMENT raw data. APPENDED diagnostic: v1-v6 outputs are preserved unchanged.

Read-only diagnostic, not production code. Production modules run unmodified on fresh in-memory repositories;
the same script runs once against each code version, selected by PYTHONPATH:

    PYTHONPATH=<baseline worktree>/src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py \
        run baseline <scratch>/baseline.json
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py run stage1 <scratch>/stage1.json
    .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py compare <scratch>/baseline.json \
        <scratch>/stage1.json

`compare` writes `stage1_comparison.json` beside this script: every difference with both sides in full and
its classified cause, and, for everything identical, counts and SHA-256 digests of each run's full output
(each `run` is deterministic, so a reviewer can regenerate and check them). Protocol (the v1 R0 protocol of `evidence.py`): the 13 DEVELOPMENT issuers of #24, every raw
file re-verified against #24's SHA-256 manifest, availability bounds as in #24 (23:59:59 UTC-05:00 on the
filing date, never later than the cutoff), RESEARCH_AS_OF throughout. Each code version decodes the raw bytes
exactly as its own production fetch does (plain `json.loads` at the baseline; `decode_sec_json` in stage 1).
At each of the 19 grid dates: one reverse-DCF evaluation (v1's assumptions, market price overridden) and one
Change Discovery evaluation per duration metric. Observation ids differ by design between the versions (stage 1
uses variant ids), so rows are compared through id-free descriptors: (metric, period end, value,
availability). No VALIDATION or reserve evidence is read.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import inspect
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))
import measure as s0b3  # noqa: E402  (read-only reuse of the #24 measurement's constants and helpers)

OUT = HERE / "stage1_comparison.json"
S0B3_MANIFEST = REPO / "diagnostics" / "s0b3_restatement_incidence" / "fetch_manifest.json"
FIFTY_TWO_FIFTY_THREE_WEEK = ("AAPL", "HD", "JNJ")
CDE_METRICS = ("REVENUE", "REVENUE_QUARTERLY", "DILUTED_SHARES_OUTSTANDING", "DILUTED_SHARES_OUTSTANDING_QUARTERLY")
COVERED = ("REVENUE", "REVENUE_QUARTERLY", "REVENUE_YTD_HALF", "REVENUE_YTD_THREE_QUARTER", "DILUTED_SHARES_OUTSTANDING",
           "DILUTED_SHARES_OUTSTANDING_QUARTERLY")
RECORDED = dt.datetime(2026, 10, 12, tzinfo=dt.timezone.utc)


def _load_inputs(decode):
    manifest = json.loads(S0B3_MANIFEST.read_text())
    submissions = defaultdict(dict)
    responses = defaultdict(dict)
    for entry in manifest["entries"]:
        raw = (REPO / entry["local_path"]).read_bytes() if entry["local_path"] else None
        if raw is not None and hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise SystemExit(f"#24 raw file does not match its manifest: {entry['local_path']}")
        if entry["kind"] in ("submissions", "submissions_page") and raw is not None:
            data = json.loads(raw)
            table = data["filings"]["recent"] if entry["kind"] == "submissions" else data
            for accn, filing_date in zip(table["accessionNumber"], table["filingDate"]):
                submissions[entry["ticker"]][accn] = filing_date
        elif entry["kind"] == "companyconcept":
            responses[entry["ticker"]][tuple(entry["concept"].split(":"))] = decode(raw) if raw is not None else None
    accepted = {}
    for ticker in s0b3.SAMPLE:
        bounds = {}
        for response in responses[ticker].values():
            for facts in (response or {}).get("units", {}).values():
                for f in facts:
                    dates = [d for d in (submissions[ticker].get(f["accn"]), f.get("filed")) if d]
                    bound = s0b3.availability_bound(max(dates)) if dates else None
                    if bound is not None and bound <= s0b3.CUTOFF:
                        bounds[f["accn"]] = bound
        accepted[ticker] = bounds
    return manifest, responses, accepted


def _descriptor(observation) -> list:
    return [observation.metric_id, observation.category.value, observation.effective_at.date().isoformat(),
            observation.reported_value, observation.publicly_available_at.isoformat()]


def _skip_category(message: str) -> str:
    for key in ("TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY", "visible figures disagree on unit", "visible figures disagree [",
                "more than one annual period", "more than one prior comparable period", "more than one current period",
                "elapsed days (", "no prior comparable period", "no annual figure", "has no stored observation",
                "missing or marked inconsistent", "failed validation", "refused (STRING_VALUE)",
                "refused (NON_NUMERIC_VALUE)", "refused (NON_FINITE_VALUE)", "same variant was retrieved",
                "classified as OTHER", "inconsistent duplicate", "not written", "cannot be canonically encoded"):
        if key in message:
            return key
    return message.split(":")[0] + ": other"


def run(label: str, out_path: str) -> None:
    from investment_engine.change_discovery import ChangeDiscoveryEngine, ChangeFamily, definition_governed_only
    from investment_engine.change_discovery import InMemoryChangeCandidateRepository, InMemoryRejectionMemoryRepository
    from investment_engine.expectations import (
        InMemoryExpectationsGapRepository, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable,
    )
    from investment_engine.expectations.reverse_dcf import _latest_effective_at
    from investment_engine.point_in_time import market_data
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import (
        InMemoryMetricDefinitionRepository, InMemoryMetricObservationRepository, MetricDefinition,
    )
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository

    stage1 = "period_identities" in inspect.signature(market_data.metric_observations_from_xbrl_facts).parameters
    decode = market_data.decode_sec_json if stage1 else json.loads
    manifest, responses, accepted = _load_inputs(decode)
    issuers = {}
    for ticker, cik in sorted(s0b3.SAMPLE.items()):
        docs = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(docs)
        metrics = InMemoryMetricObservationRepository(docs, chunks)
        extra = {}
        identities = None
        if stage1:
            from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
            identities = InMemoryReportedPeriodIdentityRepository(documents=docs, chunks=chunks, metric_observations=metrics)
            extra = {"chunks": chunks, "period_identities": identities}
        result = market_data.metric_observations_from_xbrl_facts(
            company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in s0b3.CONCEPTS},
            filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics, run_id="STAGE1-COMPARISON",
            methodology_version="methodology_v2.4", ingested_at=RECORDED, recorded_at=RECORDED, **extra,
        )
        produced = Counter(o.metric_id for o in result.observations)
        covered = sorted(_descriptor(o) for o in result.observations if o.metric_id in COVERED)
        ttms = sorted([*_descriptor(o), sorted(_descriptor(metrics.get(i)) for i in o.derivation.input_observation_ids)]
                      for o in result.observations if o.metric_id == "REVENUE_TTM")
        records = None
        if stage1:
            records = Counter()
            for o in result.observations:
                record = identities.get_exact(o.observation_id)
                if record is not None:
                    records[f"{record.variant.value}:{record.period_kind.value}:"
                            f"{record.annual_length_class.value if record.annual_length_class else '-'}"] += 1
            records = dict(sorted(records.items()))
        definitions = InMemoryMetricDefinitionRepository()
        for metric_id in CDE_METRICS:
            definitions.add(MetricDefinition(
                metric_id=metric_id, name=metric_id, unit=None, description="comparison diagnostic definition",
                publicly_available_at=dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc),
                ingested_at=dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc),
                recorded_at=dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc),
            ))
        engine_extra = {"documents": docs, "period_identities": identities} if stage1 else {}
        cde_extra = {"period_identities": identities} if stage1 else {}
        rows = []
        for as_of in s0b3.GRID:
            reverse_dcf = ReverseDCFEngine(
                metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                methodology_version="methodology_v2.4", run_id=f"CMP-{ticker}-{as_of:%Y%m%d}", **engine_extra,
            )
            gap = reverse_dcf.evaluate(
                company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of,
                assumptions=ReverseDCFAssumptions(
                    target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
                    forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
                    market_price_override=100.0,
                ),
            )
            revenue_latest = _latest_effective_at(metrics, "REVENUE", ticker, as_of)
            shares_latest = _latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)
            anchor = max((d for d in (revenue_latest, shares_latest) if d is not None), default=None)
            cde = {}
            for metric_id in CDE_METRICS:
                engine = ChangeDiscoveryEngine(
                    observations=metrics, definitions=definitions, documents=docs, data_health=InMemoryDataHealthRunRepository(),
                    candidates=InMemoryChangeCandidateRepository(), rejections=InMemoryRejectionMemoryRepository(),
                    methodology_version="methodology_v2.4", run_id="CMP", comparison_semantics=definition_governed_only,
                    **cde_extra,
                )
                candidate = engine.evaluate(company_id=ticker, security_id=ticker, metric_id=metric_id,
                                            change_family=ChangeFamily.DEMAND, as_of=as_of)
                cde[metric_id] = {
                    "status": candidate.comparability_status.value,
                    "magnitude": round(candidate.magnitude, 9) if candidate.magnitude is not None else None,
                    "current": _descriptor(candidate.current_state) if candidate.current_state else None,
                    "prior": _descriptor(candidate.prior_state) if candidate.prior_state else None,
                    "excluded_reasons": [p.reason for p in candidate.excluded_prior_periods],
                    "summary_head": candidate.change_summary[:160],
                }
            rows.append({
                "as_of": as_of.isoformat(), "anchor": anchor.date().isoformat() if anchor else None,
                "reverse_dcf": {
                    "status": gap.gap_status.value,
                    "base_revenue": gap.assumptions.get("base_revenue"),
                    "diluted_shares": gap.assumptions.get("diluted_shares"),
                    "fundamentals_effective_at": gap.fundamentals_effective_at.date().isoformat() if gap.fundamentals_effective_at else None,
                    "evidence": sorted(_descriptor(metrics.get(i)) for i in gap.evidence if metrics.get(i) is not None),
                    "notes_head": gap.uncertainty.notes[:220],
                    "interim_freshness": gap.interim_freshness_provenance.outcome.value if gap.interim_freshness_provenance else None,
                },
                "change_discovery": cde,
            })
        issuers[ticker] = {
            "produced_by_metric": dict(sorted(produced.items())), "covered_fact_descriptors": covered,
            "ttm": ttms, "skip_categories": dict(sorted(Counter(_skip_category(s) for s in result.skipped).items())),
            "ttm_skips": sorted(s[:600] for s in result.skipped if s.startswith("REVENUE_TTM")),
            "period_identity_records": records, "rows": rows,
        }
    Path(out_path).write_text(json.dumps({
        "label": label, "stage1_code": stage1,
        "producer_signature": sorted(inspect.signature(market_data.metric_observations_from_xbrl_facts).parameters),
        "issuers": issuers,
    }, indent=1, sort_keys=True, default=str) + "\n")


def _same_except_availability(a, b) -> bool:
    """Descriptors (or descriptor lists) equal in metric, category, period end and value; only availability differs."""
    if a is None or b is None:
        return a is b
    if a and isinstance(a[0], list):
        return sorted(x[:4] for x in a) == sorted(x[:4] for x in b)
    return a[:4] == b[:4]


REPRESENTATIVE_ORDER = ("REPRESENTATIVE_ORDER (variant ids change which agreeing claim the unchanged "
                        "sort-by-observation-id rule cites; same status, values and magnitude)")


def _classify_rdcf(base: dict, new: dict) -> str:
    if (base["status"], base["base_revenue"], base["diluted_shares"]) == (new["status"], new["base_revenue"], new["diluted_shares"]) \
            and _same_except_availability(base["evidence"], new["evidence"]):
        return REPRESENTATIVE_ORDER
    notes = new["notes_head"]
    if "differ in period start" in notes:
        return "REVENUE_SHARES_PERIOD_START_INCOHERENT (D4)"
    if "verified period identities differ" in notes:
        return "REPORTED_IDENTITY_CONFLICT (D4)"
    if "no verified period identity" in notes or "mixes governed" in notes:
        return "MISSING_PERIOD_IDENTITY (D4)"
    if base["evidence"] != new["evidence"] and base["status"] == new["status"]:
        return "same status, different evidence descriptors"
    return "UNEXPLAINED"


def _classify_cde(base: dict, new: dict) -> str:
    if (base["status"], base["magnitude"]) == (new["status"], new["magnitude"]) and \
            _same_except_availability(base["current"], new["current"]) and _same_except_availability(base["prior"], new["prior"]):
        return REPRESENTATIVE_ORDER
    reasons = set(new["excluded_reasons"]) | {w for w in ("PERIOD_IDENTITY_MISSING", "MIXED_PERIOD_IDENTITY_GOVERNANCE",
                                                           "INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD",
                                                           "GOVERNED_OBSERVATION_LOOKUP_SEMANTICS")
                                              if w in new["summary_head"]}
    for reason in ("ANNUAL_LENGTH_CLASS_NOT_COMPARABLE", "UNIT_MISMATCH", "PERIOD_KIND_MISMATCH",
                   "INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD", "PERIOD_IDENTITY_MISSING", "MIXED_PERIOD_IDENTITY_GOVERNANCE"):
        if reason in reasons:
            return f"{reason} (D4/D5)"
    return "UNEXPLAINED"


def _digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _run_summary(run_: dict) -> dict:
    issuers = {}
    for ticker, v in run_["issuers"].items():
        issuers[ticker] = {
            "produced_by_metric": v["produced_by_metric"], "skip_categories": v["skip_categories"],
            "period_identity_records": v["period_identity_records"],
            "covered_fact_descriptors": {"count": len(v["covered_fact_descriptors"]),
                                         "sha256": _digest(v["covered_fact_descriptors"])},
            "ttm": {"count": len(v["ttm"]), "sha256": _digest(v["ttm"])},
            "ttm_skips": {"count": len(v["ttm_skips"]), "sha256": _digest(v["ttm_skips"])},
            "rows": {"count": len(v["rows"]), "sha256": _digest(v["rows"])},
            "reverse_dcf_status_counts": dict(sorted(Counter(r["reverse_dcf"]["status"] for r in v["rows"]).items())),
            "change_discovery_status_counts": {
                m: dict(sorted(Counter(r["change_discovery"][m]["status"] for r in v["rows"]).items())) for m in CDE_METRICS
            },
        }
    return {"label": run_["label"], "stage1_code": run_["stage1_code"], "producer_signature": run_["producer_signature"],
            "full_output_sha256": _digest(run_), "issuers": issuers}


def compare(baseline_path: str, stage1_path: str) -> None:
    baseline, stage1 = json.loads(Path(baseline_path).read_text()), json.loads(Path(stage1_path).read_text())
    assert not baseline["stage1_code"] and stage1["stage1_code"], "pass the baseline run first, then the stage-1 run"
    differences = {}
    totals = Counter()
    for ticker in sorted(s0b3.SAMPLE):
        b, s = baseline["issuers"][ticker], stage1["issuers"][ticker]
        group = "52_53_week" if ticker in FIFTY_TWO_FIFTY_THREE_WEEK else "calendar_length"
        b_ttm = Counter(json.dumps(t[:5]) for t in b["ttm"])
        s_ttm = Counter(json.dumps(t[:5]) for t in s["ttm"])
        entry = {
            "group": group,
            "covered_facts_identical": b["covered_fact_descriptors"] == s["covered_fact_descriptors"],
            "covered_fact_counts": [len(b["covered_fact_descriptors"]), len(s["covered_fact_descriptors"])],
            "ttm_counts": [len(b["ttm"]), len(s["ttm"])],
            "ttm_only_in_baseline": [
                {"ttm": ttm, "stage1_refusals": [m for m in s["ttm_skips"] if f"..{ttm[2]} " in m]}
                for ttm in sorted(json.loads(k) for k in (b_ttm - s_ttm).elements())
            ],
            "ttm_only_in_stage1": sorted(json.loads(k) for k in (s_ttm - b_ttm).elements()),
            "ttm_with_different_input_descriptors": sorted(
                bt[:5] for bt in b["ttm"] if json.dumps(bt[:5]) in s_ttm
                and sorted(bt[5]) != sorted(next(st[5] for st in s["ttm"] if st[:5] == bt[:5]))
            ),
            "stage1_ttm_refusals": {k: v for k, v in s["skip_categories"].items() if k in (
                "TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY", "visible figures disagree on unit", "visible figures disagree [",
                "more than one annual period", "more than one prior comparable period", "more than one current period",
                "elapsed days (", "has no stored observation", "failed validation")},
            "baseline_skip_categories": b["skip_categories"], "stage1_skip_categories": s["skip_categories"],
            "stage1_period_identity_records": s["period_identity_records"],
            "reverse_dcf_changes": [], "change_discovery_changes": [],
        }
        for br, sr in zip(b["rows"], s["rows"]):
            assert br["as_of"] == sr["as_of"]
            if br["anchor"] != sr["anchor"]:
                entry.setdefault("anchor_changes", []).append([br["as_of"], br["anchor"], sr["anchor"]])
            bd, sd = br["reverse_dcf"], sr["reverse_dcf"]
            if (bd["status"], bd["base_revenue"], bd["diluted_shares"], bd["evidence"]) != (
                    sd["status"], sd["base_revenue"], sd["diluted_shares"], sd["evidence"]):
                cause = _classify_rdcf(bd, sd)
                entry["reverse_dcf_changes"].append({"as_of": br["as_of"], "cause": cause, "baseline": bd, "stage1": sd})
                totals[f"reverse_dcf:{group}:{cause}"] += 1
            for metric_id in CDE_METRICS:
                bc, sc = br["change_discovery"][metric_id], sr["change_discovery"][metric_id]
                if (bc["status"], bc["magnitude"], bc["current"], bc["prior"]) != (sc["status"], sc["magnitude"], sc["current"], sc["prior"]):
                    cause = _classify_cde(bc, sc)
                    entry["change_discovery_changes"].append({
                        "as_of": br["as_of"], "metric_id": metric_id, "cause": cause, "baseline": bc, "stage1": sc,
                    })
                    totals[f"change_discovery:{group}:{cause}"] += 1
        for t in entry["ttm_only_in_baseline"]:
            causes = sorted({_skip_category(m) for m in t["stage1_refusals"]}) or ["UNEXPLAINED"]
            totals[f"ttm_not_built_in_stage1:{group}:{'/'.join(causes)}"] += 1
        if entry["ttm_with_different_input_descriptors"]:
            totals[f"ttm_inputs_differ:{group}"] += len(entry["ttm_with_different_input_descriptors"])
        for t in entry["ttm_only_in_stage1"]:
            totals[f"ttm_built_only_in_stage1:{group}:UNEXPLAINED"] += 1
        if not entry["covered_facts_identical"]:
            totals[f"covered_facts_differ:{group}"] += 1
        differences[ticker] = entry
    status_counts = {
        label: dict(sorted(Counter(r["reverse_dcf"]["status"] for i in run_["issuers"].values() for r in i["rows"]).items()))
        for label, run_ in (("baseline", baseline), ("stage1", stage1))
    }
    anchors = {label: sum(r["anchor"] is not None for i in run_["issuers"].values() for r in i["rows"])
               for label, run_ in (("baseline", baseline), ("stage1", stage1))}
    OUT.write_text(json.dumps({
        "label": "APPENDED (stage-1 implementation comparison). v1-v6 outputs unchanged. Production modules of each code "
                 "version, unmodified, on fresh in-memory repositories; DEVELOPMENT raw data of #24, re-verified.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "s0b3_manifest_sha256": hashlib.sha256(S0B3_MANIFEST.read_bytes()).hexdigest(),
        "prior_outputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in (
            "evidence.json", "followup_v2.json", "followup_v3.json", "followup_v4.json", "followup_v5.json", "followup_v6.json")},
        "grid": [t.isoformat() for t in s0b3.GRID],
        "reverse_dcf_status_counts": status_counts, "anchor_present_rows": anchors,
        "difference_totals": dict(sorted(totals.items())), "by_issuer": differences,
        "baseline_run": _run_summary(baseline), "stage1_run": _run_summary(stage1),
    }, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"reverse_dcf_status_counts": status_counts, "anchor_present_rows": anchors,
                      "difference_totals": dict(sorted(totals.items())),
                      "ttm_counts": {t: d["ttm_counts"] for t, d in differences.items()},
                      "covered_facts_identical": {t: d["covered_facts_identical"] for t, d in differences.items()}},
                     indent=1))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 4 and sys.argv[1] == "compare":
        compare(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
