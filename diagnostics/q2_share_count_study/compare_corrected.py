"""Compares the original Stage 1 outputs with the corrected (deviation 4) outputs. Offline, read-only.

    .venv/bin/python diagnostics/q2_share_count_study/compare_corrected.py

Writes corrected/comparison.json and prints a summary. The original outputs are only read.
"""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
ORIG, CORR = HERE, HERE / "corrected"


def num(v: Any) -> Optional[Decimal]:
    try:
        return Decimal(str(v)) if v is not None else None
    except Exception:
        return None


def same_num(a: Any, b: Any) -> bool:
    na, nb = num(a), num(b)
    return (na is None and nb is None) or (na is not None and nb is not None and na == nb)


def numset(values: list) -> list[str]:
    return sorted({format(num(v).normalize(), "f") for v in values if num(v) is not None}, key=Decimal)


def load(path: Path) -> Any:
    return json.loads(path.read_text())


def rows(path: Path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def compare_diff(o: Optional[dict], c: Optional[dict]) -> dict:
    if not o and not c:
        return {"changed": False}
    o, c = o or {}, c or {}
    fields = {"difference": same_num(o.get("difference"), c.get("difference")),
              "half_width": same_num(o.get("half_width"), c.get("half_width")),
              "within_reported_precision": o.get("within_reported_precision") == c.get("within_reported_precision"),
              "relative_to_S_E": same_num(o.get("relative_to_S_E"), c.get("relative_to_S_E"))}
    return {"changed": not all(fields.values()), "fields_changed": [k for k, ok in fields.items() if not ok],
            "original": {k: o.get(k) for k in fields}, "corrected": {k: c.get(k) for k in fields},
            "corrected_precision_note": c.get("precision_note")}


def main() -> None:
    oa, ca = load(ORIG / "arm_a_measurements.json"), load(CORR / "arm_a_measurements.json")
    ob, cb = load(ORIG / "arm_b_measurements.json"), load(CORR / "arm_b_measurements.json")
    out: dict[str, Any] = {"arm_a": {}, "arm_b": {}}
    counts = {"v1_changed": 0, "v1_total": 0, "v2_conflict_changed": 0, "v2_distinct_changed": 0,
              "v2_contributing_filings_changed": 0, "v2_record_count_differs_from_claim_count": 0, "v2_total": 0,
              "reconciliation_changed": 0, "reconciliation_total": 0, "tagged_increment_changed": 0,
              "eps_changed": 0, "m8_changed": 0, "offsetting_changed": 0}

    for t in oa:
        o, c = oa[t], ca[t]
        res: dict[str, Any] = {"V1": {}, "V2": {}}
        for label, ov in o["V1"].items():
            cv = c["V1"][label]
            changed = (ov.get("status") != cv.get("status") or not same_num(ov.get("value"), cv.get("value"))
                       or ov.get("decimals") != cv.get("decimals"))
            counts["v1_total"] += 1
            counts["v1_changed"] += changed
            res["V1"][label] = {"changed": changed,
                                "original": {k: ov.get(k) for k in ("status", "value", "decimals")},
                                "corrected": {k: cv.get(k) for k in ("status", "value", "tokens", "decimals",
                                                                     "precision_status")}}
        for cut in o["V2"]:
            for label, ov in o["V2"][cut].items():
                cv = c["V2"][cut][label]
                o_acc = sorted({x["accession"] for x in ov["claims"]})
                c_acc = sorted({x["accession"] for x in cv["records"]})
                o_set, c_set = numset(ov["distinct_values"]), cv["distinct_numeric_values"]
                entry = {"conflict": [ov["conflict"], cv["conflict"]],
                         "distinct": [o_set, c_set],
                         "contributing_filings": [o_acc, c_acc],
                         "claims_vs_records": [len(ov["claims"]), len(cv["records"])],
                         "within_filing_disagreement": cv["within_filing_disagreement"]}
                counts["v2_total"] += 1
                counts["v2_conflict_changed"] += ov["conflict"] != cv["conflict"]
                counts["v2_distinct_changed"] += o_set != c_set
                counts["v2_contributing_filings_changed"] += o_acc != c_acc
                counts["v2_record_count_differs_from_claim_count"] += len(ov["claims"]) != len(cv["records"])
                res["V2"][f"{cut} {label}"] = entry
        rec_o, rec_c = o["M-1..M-3"], c["M-1..M-3"]
        res["reconciliation"] = {}
        for k in ("M-1_timing_drift", "M-2_historical_dilution", "M-3_total_proxy_error"):
            d = compare_diff(rec_o.get(k), rec_c.get(k))
            counts["reconciliation_total"] += 1
            counts["reconciliation_changed"] += d["changed"]
            res["reconciliation"][k] = d
        res["offsetting"] = [rec_o.get("offsetting"), rec_c.get("offsetting")]
        counts["offsetting_changed"] += rec_o.get("offsetting") != rec_c.get("offsetting")
        tv_o, tv_c = rec_o.get("M-2_tagged_vs_derived", {}), rec_c.get("M-2_tagged_concepts", {})
        per = tv_c.get("per_concept", {})
        single = len(per) == 1
        same = (single and same_num(tv_o.get("derived_minus_tagged_sum"),
                                    next(iter(per.values()))["derived_minus_tagged"])) or (not per and not tv_o.get("tagged"))
        counts["tagged_increment_changed"] += not same
        res["tagged_increments"] = {"changed": not same, "original_sum_based": tv_o, "corrected_per_concept": per,
                                    "concepts_tagged": len(per)}
        eo, ec = o["M-5"]["eps_interval"], c["M-5"]["eps_interval"]
        eps_same = eo.get("status") == ec.get("status") and (eo.get("interval") or []) == (ec.get("interval") or [])
        counts["eps_changed"] += not eps_same
        res["eps_interval"] = {"changed": not eps_same, "original": eo, "corrected": ec}
        m8_same = json.dumps(o["M-8"], sort_keys=True) == json.dumps(c["M-8"], sort_keys=True)
        counts["m8_changed"] += not m8_same
        res["M-8_changed"] = not m8_same
        out["arm_a"][t] = res

    b_counts = {"own_claim_changed": 0, "visible_conflict_changed": 0, "visible_distinct_changed": 0,
                "reconciliation_changed": 0, "ratio_changed": 0, "views": 0}
    for g in ob:
        out["arm_b"][g] = []
        for vo, vc in zip(ob[g]["views"], cb[g]["views"]):
            oo, oc = vo["own_claim"], vc["own_claim"]
            own_changed = (oo.get("status") != oc.get("status") or not same_num(oo.get("value"), oc.get("value"))
                           or oo.get("decimals") != oc.get("decimals"))
            o_set, c_set = numset(vo["visible_claims"]["distinct_values"]), vc["visible_claims"]["distinct_numeric_values"]
            rec_changed = any(compare_diff(vo["per_filing_reconciliation"].get(k), vc["per_filing_reconciliation"].get(k))["changed"]
                              for k in ("M-1_timing_drift", "M-2_historical_dilution", "M-3_total_proxy_error"))
            ratio_changed = not same_num(vo["ratio_to_original"], vc["ratio_to_original"])
            b_counts["views"] += 1
            b_counts["own_claim_changed"] += own_changed
            b_counts["visible_conflict_changed"] += vo["visible_claims"]["conflict"] != vc["visible_claims"]["conflict"]
            b_counts["visible_distinct_changed"] += o_set != c_set
            b_counts["reconciliation_changed"] += rec_changed
            b_counts["ratio_changed"] += ratio_changed
            out["arm_b"][g].append({"accession": vo["accession"], "own_claim_changed": own_changed,
                                    "conflict": [vo["visible_claims"]["conflict"], vc["visible_claims"]["conflict"]],
                                    "distinct": [o_set, c_set], "claims_vs_records":
                                    [len(vo["visible_claims"]["claims"]), len(vc["visible_claims"]["records"])],
                                    "reconciliation_changed": rec_changed, "ratio_changed": ratio_changed})

    o_rev = {(r["arm"], r["case"], r["item"]) for r in rows(ORIG / "semantic_review_items.csv")}
    c_rev_rows = rows(CORR / "semantic_review_items.csv")
    c_rev = {(r["arm"], r["case"], r["item"]) for r in c_rev_rows}
    o_lim = {tuple(r.values()) for r in rows(ORIG / "limitation_log.csv")}
    c_lim = {tuple(r.values()) for r in rows(CORR / "limitation_log.csv")}
    o_av = {(r["case"], r["cutoff"], r["quantity"]): (r["V1_status"], r["V2_conflict"]) for r in rows(ORIG / "availability.csv")}
    c_av = {(r["case"], r["cutoff"], r["quantity"]): (r["V1_status"], r["V2_conflict"]) for r in rows(CORR / "availability.csv")}
    out["review_items"] = {"original": len(o_rev), "corrected": len(c_rev),
                           "removed": sorted(map(list, o_rev - c_rev)), "added": sorted(map(list, c_rev - o_rev)),
                           "corrected_by_origin": {k: sum(1 for r in c_rev_rows if r["origin"] == k)
                                                   for k in sorted({r["origin"] for r in c_rev_rows})}}
    out["limitations"] = {"removed": sorted(map(list, o_lim - c_lim)), "added": sorted(map(list, c_lim - o_lim))}
    out["availability_changed"] = sorted([list(k) + list(o_av[k]) + list(c_av[k]) for k in o_av if o_av[k] != c_av.get(k)])
    out["facts_csv_identical"] = (ORIG / "facts.csv").read_bytes() == (CORR / "facts.csv").read_bytes()
    out["counts"] = {"arm_a": counts, "arm_b": b_counts}
    (CORR / "comparison.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({"counts": out["counts"], "review_items": {k: out["review_items"][k] for k in
                                                               ("original", "corrected", "removed", "added",
                                                                "corrected_by_origin")},
                      "limitations": out["limitations"], "availability_changed": out["availability_changed"],
                      "facts_csv_identical": out["facts_csv_identical"]}, indent=2, default=str))


if __name__ == "__main__":
    main()
