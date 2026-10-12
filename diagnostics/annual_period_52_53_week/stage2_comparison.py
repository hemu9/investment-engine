"""Annual-period RFC stage 2: behaviour comparison against the pinned master. APPENDED diagnostic: v1-v6,
`stage1_comparison.json` and `stage1_comparison_repaired.json` are preserved unchanged.

Read-only diagnostic, not production code. It reuses the unchanged `run` protocol of `stage1_comparison.py`: the
v1 R0 protocol on #24's DEVELOPMENT raw data, every raw file re-verified against #24's SHA-256 manifest (the source
data is never refreshed), RESEARCH_AS_OF throughout. It runs once per code version, selected by PYTHONPATH:

    PYTHONPATH=<worktree at da4d5f7>/src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py \
        run master@da4d5f7 <scratch>/master.json
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py \
        run stage2@<commit> <scratch>/stage2.json
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/stage2_comparison.py \
        <scratch>/master.json <scratch>/stage2.json

It writes `stage2_comparison.json`, which classifies every change in:
- observations and period-identity records;
- snapshot anchors;
- reverse-DCF statuses and their blocking reasons;
- Change Discovery comparisons;
- TTM construction.

It also tallies the valuation blockers that remain after recognition. Counts are reported as measured; they are
not forced to match the v1 counterfactual (`evidence.json`, today's consumers under D1).
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage1_comparison as base  # noqa: E402  (its unchanged `run` protocol)

OUT = HERE / "stage2_comparison.json"


def blocker(status: str, notes: str) -> str:
    """The reverse-DCF row's outcome category, from its recorded (truncated) note text."""
    if status not in ("INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE"):
        return "NOT_BLOCKED"
    for needle, label in (
        ("ELAPSED_370", "53_WEEK_BASE_REFUSED"),
        ("differ in period start", "REVENUE_SHARES_PERIOD_START_INCOHERENT"),
        ("verified period identities differ", "REPORTED_IDENTITY_CONFLICT"),
        ("no verified period identity", "MISSING_PERIOD_IDENTITY"),
        ("metric_id='NET_DEBT'", "NET_DEBT"),
        ("metric_id='REVENUE'", "REVENUE"),
        ("metric_id='DILUTED_SHARES_OUTSTANDING'", "DILUTED_SHARES"),
    ):
        if needle in notes:
            if label in ("NET_DEBT", "REVENUE", "DILUTED_SHARES"):
                if "disagree" in notes:
                    return f"{label}_VALUE_CONFLICT"
                if "incoherent" in notes:
                    return f"{label}_NOT_AT_ANCHOR"
                if "no FACT" in notes or "no DERIVED" in notes or "is visible" in notes:
                    return f"{label}_MISSING"
                return f"{label}_OTHER"
            return label
    return "OTHER: " + notes[:80]


def main(master_path: str, stage2_path: str) -> None:
    master, stage2 = json.loads(Path(master_path).read_text()), json.loads(Path(stage2_path).read_text())
    by_issuer = {}
    totals = Counter()
    for ticker in sorted(base.s0b3.SAMPLE):
        group = "52_53_week" if ticker in base.FIFTY_TWO_FIFTY_THREE_WEEK else "calendar_length"
        m, s = master["issuers"][ticker], stage2["issuers"][ticker]
        m_cov, s_cov = Counter(json.dumps(d) for d in m["covered_fact_descriptors"]), Counter(json.dumps(d) for d in s["covered_fact_descriptors"])
        added = [json.loads(k) for k in sorted((s_cov - m_cov).elements())]
        removed = [json.loads(k) for k in sorted((m_cov - s_cov).elements())]
        m_ttm, s_ttm = Counter(json.dumps(t[:5]) for t in m["ttm"]), Counter(json.dumps(t[:5]) for t in s["ttm"])
        rows = []
        for mr, sr in zip(m["rows"], s["rows"]):
            assert mr["as_of"] == sr["as_of"]
            md, sd = mr["reverse_dcf"], sr["reverse_dcf"]
            mb, sb = blocker(md["status"], md["notes_head"]), blocker(sd["status"], sd["notes_head"])
            row = {"as_of": mr["as_of"]}
            if mr["anchor"] != sr["anchor"]:
                row["anchor"] = [mr["anchor"], sr["anchor"]]
                totals[f"anchor_changed|{group}"] += 1
            if (md["status"], mb, md["base_revenue"], md["diluted_shares"]) != (sd["status"], sb, sd["base_revenue"], sd["diluted_shares"]):
                row["reverse_dcf"] = {"master": [md["status"], mb, md["base_revenue"], md["fundamentals_effective_at"]],
                                      "stage2": [sd["status"], sb, sd["base_revenue"], sd["fundamentals_effective_at"]],
                                      "stage2_notes_head": sd["notes_head"]}
                totals[f"reverse_dcf|{group}|{md['status']}:{mb} -> {sd['status']}:{sb}"] += 1
            elif md["evidence"] != sd["evidence"]:
                row["reverse_dcf_evidence_only"] = True
                totals[f"reverse_dcf_evidence_only|{group}"] += 1
            cde = {}
            for metric_id in base.CDE_METRICS:
                mc, sc = mr["change_discovery"][metric_id], sr["change_discovery"][metric_id]
                if (mc["status"], mc["magnitude"], mc["current"], mc["prior"], mc["excluded_reasons"]) != (
                        sc["status"], sc["magnitude"], sc["current"], sc["prior"], sc["excluded_reasons"]):
                    cde[metric_id] = {"master": [mc["status"], mc["magnitude"], mc["current"], mc["prior"], mc["excluded_reasons"]],
                                      "stage2": [sc["status"], sc["magnitude"], sc["current"], sc["prior"], sc["excluded_reasons"]],
                                      "stage2_summary_head": sc["summary_head"]}
                    reason = "/".join(sc["excluded_reasons"]) or "-"
                    totals[f"change_discovery|{group}|{metric_id}|{mc['status']} -> {sc['status']} ({reason})"] += 1
            if cde:
                row["change_discovery"] = cde
            if len(row) > 1:
                rows.append(row)
        ttm_only_master = [json.loads(k) for k in sorted((m_ttm - s_ttm).elements())]
        ttm_only_stage2 = [json.loads(k) for k in sorted((s_ttm - m_ttm).elements())]
        for t in ttm_only_master:
            totals[f"ttm_not_built_in_stage2|{group}|{ticker}"] += 1
        for t in ttm_only_stage2:
            totals[f"ttm_built_only_in_stage2|{group}|{ticker}"] += 1
        new_ttm_skips = sorted(set(s["ttm_skips"]) - set(m["ttm_skips"]))
        for message in new_ttm_skips:
            totals[f"ttm_refusal_new_in_stage2|{group}|{base._skip_category(message)}"] += 1
        added_metrics = Counter(d[0] for d in added)
        for metric_id, n in added_metrics.items():
            totals[f"covered_observations_added|{group}|{metric_id}"] += n
        if removed:
            totals[f"covered_observations_removed|{group}|UNEXPLAINED"] += len(removed)
        by_issuer[ticker] = {
            "group": group,
            "covered_observations_added": added, "covered_observations_removed": removed,
            "period_identity_records": {"master": m["period_identity_records"], "stage2": s["period_identity_records"]},
            "ttm_counts": [len(m["ttm"]), len(s["ttm"])], "ttm_only_in_master": ttm_only_master,
            "ttm_only_in_stage2": ttm_only_stage2, "ttm_refusals_new_in_stage2": new_ttm_skips,
            "rows": rows,
        }
    blockers = {
        label: dict(sorted(Counter(f"{t}:{blocker(r['reverse_dcf']['status'], r['reverse_dcf']['notes_head'])}"
                                   for t, i in run["issuers"].items() for r in i["rows"]).items()))
        for label, run in (("master", master), ("stage2", stage2))
    }
    status_counts = {label: dict(sorted(Counter(r["reverse_dcf"]["status"] for i in run["issuers"].values() for r in i["rows"]).items()))
                     for label, run in (("master", master), ("stage2", stage2))}
    anchors = {label: sum(r["anchor"] is not None for i in run["issuers"].values() for r in i["rows"])
               for label, run in (("master", master), ("stage2", stage2))}
    ttm_totals = {label: sum(len(i["ttm"]) for i in run["issuers"].values()) for label, run in (("master", master), ("stage2", stage2))}
    OUT.write_text(json.dumps({
        "label": "APPENDED (stage-2 comparison against the pinned master). Earlier outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "base_script_sha256": hashlib.sha256((HERE / "stage1_comparison.py").read_bytes()).hexdigest(),
        "s0b3_manifest_sha256": hashlib.sha256(base.S0B3_MANIFEST.read_bytes()).hexdigest(),
        "prior_outputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in (
            "evidence.json", "followup_v2.json", "followup_v3.json", "followup_v4.json", "followup_v5.json",
            "followup_v6.json", "stage1_comparison.json", "stage1_comparison_repaired.json")},
        "runs": {run["label"]: base._run_summary(run) for run in (master, stage2)},
        "reverse_dcf_status_counts": status_counts, "anchor_present_rows": anchors, "ttm_totals": ttm_totals,
        "reverse_dcf_blockers_by_issuer": blockers,
        "difference_totals": dict(sorted(totals.items())), "by_issuer": by_issuer,
    }, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"reverse_dcf_status_counts": status_counts, "anchor_present_rows": anchors, "ttm_totals": ttm_totals,
                      "difference_totals": dict(sorted(totals.items()))}, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
