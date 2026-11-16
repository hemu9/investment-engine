"""SB-1 POST HOC checks, added after the results were seen (not in SB1_PLAN.md; never criteria). Stored files only.

    python3 -I -B diagnostics/six_q/sb1/sb1_posthoc.py     -> sb1/sb1_posthoc.json

P1  shuffle test: within each date, shuffle the sentiment labels among strong companies (5,000 times, fixed seed) and count how
    often the out-of-favour group does as well as H1 did, and how often out-minus-in is at least the observed gap.
P2  strict fall: H1 restricted to companies whose 12-month return was below zero (in 2021 the bottom third included risers).
P3  survivorship: strong-tier companies with no price history (so in no group), and how many bad outcomes added to H1 would
    flip criterion 1 (H1 above H2) and criterion 3 (more than half above the date median).
"""

import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402

PRIMARY = ["2018-11-09", "2019-11-08", "2020-11-10", "2021-11-10"]
N_SHUFFLE, SEED = 5000, 20261116


def once(sel):
    seen, out = set(), []
    for x in sorted(sel, key=lambda x: x["T"]):
        if x["cik"] not in seen:
            seen.add(x["cik"])
            out.append(x)
    return out


def med(sel, k="rel5"):
    v = [x[k] for x in sel if x.get(k) is not None]
    return statistics.median(v) if v else None


def flips(h1_vals, h2_median):
    """Smallest number of added outcomes below everything (worst case) that puts H1's median at or below H2's, and that
    leaves no more than half of H1 above zero."""
    k1 = next(k for k in range(0, 200) if statistics.median(sorted(h1_vals) + [-9.0] * k) <= h2_median)
    pos = sum(1 for v in h1_vals if v > 0)
    k3 = next(k for k in range(0, 200) if pos / (len(h1_vals) + k) <= 0.5)
    return k1, k3


def run():
    rows = json.loads((HERE / "sb1_rows.json").read_text())
    prim = [x for x in rows if x["T"] in PRIMARY]
    out = {"label": "POST HOC (added after SB-1 results were seen; not criteria)"}
    # P1
    strong = [x for x in prim if x["tier"] == "Strong" and x["fav"] is not None]
    o1, o2 = med(once([x for x in strong if x["fav"] == "out"])), med(once([x for x in strong if x["fav"] == "in"]))
    rng = random.Random(SEED)
    bydate = {T: [x for x in strong if x["T"] == T] for T in PRIMARY}
    gap = level = 0
    for _ in range(N_SHUFFLE):
        perm = []
        for xs in bydate.values():
            labs = [x["fav"] for x in xs]
            rng.shuffle(labs)
            perm += [dict(x, fav=lab) for x, lab in zip(xs, labs)]
        a, b = med(once([x for x in perm if x["fav"] == "out"])), med(once([x for x in perm if x["fav"] == "in"]))
        gap += (a - b) >= (o1 - o2)
        level += a >= o1
    out["P1_shuffle"] = {"observed_H1": round(o1, 4), "observed_H2": round(o2, 4), "shuffles": N_SHUFFLE, "seed": SEED,
                         "share_gap_at_least_observed": round(gap / N_SHUFFLE, 4), "share_out_median_at_least_H1": round(level / N_SHUFFLE, 4)}
    # P2
    h1 = [x for x in prim if x["group"] == "H1"]
    neg = [x for x in h1 if x["trailing"] < 0]
    o = once(neg)
    out["P2_strict_fall"] = {"distinct": len(o), "once_median_5y": round(med(o), 4), "share_above_0": round(sum(x["rel5"] > 0 for x in o) / len(o), 4),
                             "by_date": {T: {"n": len([x for x in neg if x["T"] == T]), "median": round(med([x for x in neg if x["T"] == T]), 4)} for T in PRIMARY},
                             "h1_rows_with_positive_trailing_return": sum(1 for x in h1 if x["trailing"] >= 0)}
    # P3
    B = json.loads((SQ / "qv1" / "qv1_partB.json").read_text())
    miss = {}
    for T in PRIMARY:
        for k, r in B["dates"][T]["rows"].items():
            if r.get("tier") == "Strong" and r.get("status") == "no price":
                miss.setdefault(int(k), []).append(T)
    names = {}
    for c in miss:
        try:
            names[c] = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{c:010d}.json")).get("name")
        except Exception as e:  # noqa: BLE001
            names[c] = f"unavailable ({type(e).__name__})"
    k1, k3 = flips([x["rel5"] for x in once(h1)], o2)
    out["P3_survivorship"] = {"strong_no_price_rows": sum(len(v) for v in miss.values()), "strong_no_price_distinct": len(miss),
                              "names": sorted(f"{names[c]} ({', '.join(t[:4] for t in ts)})" for c, ts in miss.items()),
                              "worst_case_added_to_flip_criterion_1": k1, "worst_case_added_to_flip_criterion_3": k3,
                              "note": "Why each stopped trading is not in the archive. Takeovers (usually at a premium) and failures (losses) are both in the list."}
    (HERE / "sb1_posthoc.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    run()
