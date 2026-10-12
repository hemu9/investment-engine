"""Annual-period RFC stage 1, after the owner-reported repairs (2026-10-11): behaviour comparison against the
pinned baseline. APPENDED diagnostic: v1-v6 and `stage1_comparison.json` are preserved unchanged.

Read-only diagnostic, not production code. It reuses the unchanged `run` protocol of `stage1_comparison.py`
(the v1 R0 protocol on #24's DEVELOPMENT raw data, re-verified against #24's manifest; RESEARCH_AS_OF), run
once per code version selected by PYTHONPATH:

    PYTHONPATH=<worktree at ebce582>/src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py \
        run baseline@ebce582 <scratch>/baseline.json
    PYTHONPATH=<worktree at e6ca468>/src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py \
        run stage1@e6ca468 <scratch>/stage1_first.json
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison.py \
        run stage1@<repaired commit> <scratch>/stage1_repaired.json
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/stage1_comparison_repaired.py \
        <scratch>/baseline.json <scratch>/stage1_first.json <scratch>/stage1_repaired.json

It writes `stage1_comparison_repaired.json`. For every difference between the baseline and the repaired code it
states which dimensions differ:
- status;
- value (reverse-DCF base revenue, diluted shares and snapshot date; Change Discovery magnitude and the values
  compared);
- evidence (which claim is cited);
- timing (the cited claim's availability, which for Change Discovery's current period is the candidate's
  `publicly_available_at`).

It also records what the repairs changed relative to the first stage-1 implementation. Observation ids differ
between versions by design, so claims are compared through id-free descriptors (metric, category, period end,
value, availability).
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage1_comparison as base  # noqa: E402  (its `run` protocol and classifiers, unchanged)

OUT = HERE / "stage1_comparison_repaired.json"


def _dimensions_rdcf(b: dict, r: dict) -> dict:
    return {
        "status": b["status"] != r["status"],
        "value": (b["base_revenue"], b["diluted_shares"], b["fundamentals_effective_at"])
        != (r["base_revenue"], r["diluted_shares"], r["fundamentals_effective_at"]),
        "evidence": sorted(x[:4] for x in b["evidence"]) != sorted(x[:4] for x in r["evidence"]) or b["evidence"] != r["evidence"],
        "timing": sorted(x[4] for x in b["evidence"]) != sorted(x[4] for x in r["evidence"]),
    }


def _dimensions_cde(b: dict, r: dict) -> dict:
    def values(c):
        return (c["magnitude"], c["current"][3] if c["current"] else None, c["prior"][3] if c["prior"] else None)

    def availability(c, role):
        return c[role][4] if c[role] else None

    return {
        "status": b["status"] != r["status"],
        "value": values(b) != values(r),
        "evidence": (b["current"], b["prior"]) != (r["current"], r["prior"]),
        "timing": {role: [availability(b, role), availability(r, role)] for role in ("current", "prior")
                   if availability(b, role) != availability(r, role)},
    }


def _row_differences(left: dict, right: dict) -> dict:
    """Every reverse-DCF and Change Discovery row that differs between two runs, with its dimensions and cause."""
    out = {}
    for ticker in sorted(base.s0b3.SAMPLE):
        group = "52_53_week" if ticker in base.FIFTY_TWO_FIFTY_THREE_WEEK else "calendar_length"
        rows = []
        for lr, rr in zip(left["issuers"][ticker]["rows"], right["issuers"][ticker]["rows"]):
            assert lr["as_of"] == rr["as_of"]
            if lr["reverse_dcf"] != rr["reverse_dcf"]:
                rows.append({"as_of": lr["as_of"], "engine": "reverse_dcf", "cause": base._classify_rdcf(lr["reverse_dcf"], rr["reverse_dcf"]),
                             "dimensions": _dimensions_rdcf(lr["reverse_dcf"], rr["reverse_dcf"]),
                             "left": lr["reverse_dcf"], "right": rr["reverse_dcf"]})
            for metric_id in base.CDE_METRICS:
                lc, rc = lr["change_discovery"][metric_id], rr["change_discovery"][metric_id]
                if (lc["status"], lc["magnitude"], lc["current"], lc["prior"], lc["excluded_reasons"]) != (
                        rc["status"], rc["magnitude"], rc["current"], rc["prior"], rc["excluded_reasons"]):
                    rows.append({"as_of": lr["as_of"], "engine": "change_discovery", "metric_id": metric_id,
                                 "cause": base._classify_cde(lc, rc), "dimensions": _dimensions_cde(lc, rc),
                                 "left": lc, "right": rc})
        left_ttm = Counter(json.dumps(t[:5]) for t in left["issuers"][ticker]["ttm"])
        right_ttm = Counter(json.dumps(t[:5]) for t in right["issuers"][ticker]["ttm"])
        out[ticker] = {
            "group": group, "rows": rows,
            "covered_facts_identical": left["issuers"][ticker]["covered_fact_descriptors"]
            == right["issuers"][ticker]["covered_fact_descriptors"],
            "ttm_only_left": [{"ttm": json.loads(k), "right_refusals": [m for m in right["issuers"][ticker]["ttm_skips"]
                                                                        if f"..{json.loads(k)[2]} " in m]}
                              for k in sorted((left_ttm - right_ttm).elements())],
            "ttm_only_right": sorted(json.loads(k) for k in (right_ttm - left_ttm).elements()),
            "ttm_skip_categories_left": {k: v for k, v in left["issuers"][ticker]["skip_categories"].items()},
            "ttm_skip_categories_right": {k: v for k, v in right["issuers"][ticker]["skip_categories"].items()},
        }
    return out


def _explain(differences: dict) -> dict:
    """Counts of every difference, by engine, group, cause and the dimensions that differ."""
    totals = Counter()
    for ticker, entry in differences.items():
        for row in entry["rows"]:
            dims = row["dimensions"]
            changed = [d for d in ("status", "value", "evidence") if dims[d]]
            timing = dims["timing"]
            if row["engine"] == "change_discovery":
                changed += [f"timing:{role}" for role in sorted(timing)]
            elif timing:
                changed.append("timing:evidence")
            totals[f"{row['engine']}|{entry['group']}|{row['cause']}|{'+'.join(changed) or 'none'}"] += 1
        for t in entry["ttm_only_left"]:
            causes = sorted({base._skip_category(m) for m in t["right_refusals"]}) or ["UNEXPLAINED"]
            totals[f"ttm_not_built|{entry['group']}|{'/'.join(causes)}|{ticker}:{t['ttm'][2]}"] += 1
        for t in entry["ttm_only_right"]:
            totals[f"ttm_built_only_on_the_right|{entry['group']}|UNEXPLAINED|{ticker}:{t[2]}"] += 1
        if not entry["covered_facts_identical"]:
            totals[f"covered_facts_differ|{entry['group']}|UNEXPLAINED|{ticker}"] += 1
    return dict(sorted(totals.items()))


def main(baseline_path: str, first_path: str, repaired_path: str) -> None:
    baseline, first, repaired = (json.loads(Path(p).read_text()) for p in (baseline_path, first_path, repaired_path))
    assert not baseline["stage1_code"] and first["stage1_code"] and repaired["stage1_code"]
    against_baseline = _row_differences(baseline, repaired)
    repair_effects = _row_differences(first, repaired)
    status_counts = {
        run["label"]: dict(sorted(Counter(r["reverse_dcf"]["status"] for i in run["issuers"].values() for r in i["rows"]).items()))
        for run in (baseline, first, repaired)
    }
    OUT.write_text(json.dumps({
        "label": "APPENDED (stage-1 comparison after the owner-reported repairs of 2026-10-11). v1-v6 and "
                 "stage1_comparison.json unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "base_script_sha256": hashlib.sha256((HERE / "stage1_comparison.py").read_bytes()).hexdigest(),
        "s0b3_manifest_sha256": hashlib.sha256(base.S0B3_MANIFEST.read_bytes()).hexdigest(),
        "prior_outputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in (
            "evidence.json", "followup_v2.json", "followup_v3.json", "followup_v4.json", "followup_v5.json",
            "followup_v6.json", "stage1_comparison.json")},
        "runs": {run["label"]: base._run_summary(run) for run in (baseline, first, repaired)},
        "reverse_dcf_status_counts": status_counts,
        "baseline_vs_repaired": {"explained": _explain(against_baseline), "by_issuer": against_baseline},
        "first_stage1_vs_repaired": {"explained": _explain(repair_effects), "by_issuer": repair_effects},
    }, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"reverse_dcf_status_counts": status_counts,
                      "baseline_vs_repaired": _explain(against_baseline),
                      "first_stage1_vs_repaired": _explain(repair_effects)}, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
