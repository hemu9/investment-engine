"""AN-2 Part T, descriptive add-on (post-hoc, after review 4 M1): mean and median gaps against group N, and a company-resampled
95% range for the median gap (2,000 draws, seed 20261111). Not a significance test.
No arguments: version 1 files -> an2_t_resample.json. With file names (version 2): -> an2_t_v2_resample.json."""

import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WARN = ("B1", "B2", "B5", "B7")
GROUPS = {"W": lambda f: any(k in f for k in WARN), "A": lambda f: bool(f), "B1": lambda f: "B1" in f, "B2": lambda f: "B2" in f,
          "B5": lambda f: "B5" in f, "B6": lambda f: "B6" in f, "B8": lambda f: "B8" in f, "B9": lambda f: "B9" in f}


def gaps(rows):
    by = {}
    for x in rows:
        if x["xs5"] is not None:
            by.setdefault(x["cik"], []).append(x)
    ciks = sorted(by)
    out = {}
    for g, sel in GROUPS.items():
        def med_gap(rs):
            a = [x["xs5"] for x in rs if sel(x["flags"])]
            b = [x["xs5"] for x in rs if not x["flags"]]
            return (statistics.median(a) - statistics.median(b)) if a and b else None
        allr = [x for c in ciks for x in by[c]]
        a = [x["xs5"] for x in allr if sel(x["flags"])]
        b = [x["xs5"] for x in allr if not x["flags"]]
        rnd = random.Random(20261111)
        draws = []
        for _ in range(2000):
            rs = [x for c in (rnd.choice(ciks) for _ in ciks) for x in by[c]]
            v = med_gap(rs)
            if v is not None:
                draws.append(v)
        draws.sort()
        out[g] = {"n": len(a), "median_gap": med_gap(allr), "mean_gap": statistics.mean(a) - statistics.mean(b),
                  "range95": [draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws)) - 1]],
                  "share_of_draws_group_ahead": sum(1 for v in draws if v > 0) / len(draws)}
    return out


if __name__ == "__main__":
    res = {}
    files = sys.argv[1:] or ["an2_t_output.json", "an2_t_output_revfix.json"]
    out = (HERE / "an2_t_v2_resample.json") if sys.argv[1:] else (HERE / "an2_t_resample.json")
    for fn in files:
        res[fn] = gaps(json.loads((HERE / fn).read_text())["rows"])
    out.write_text(json.dumps(res, indent=1) + "\n")
    for fn, r in res.items():
        print("==", fn)
        for g, v in r.items():
            print(f"  {g:<3} n {v['n']:>4}  median gap {v['median_gap']*100:+6.1f}  mean gap {v['mean_gap']*100:+6.1f}  95% {v['range95'][0]*100:+6.1f}..{v['range95'][1]*100:+6.1f}  group ahead in {v['share_of_draws_group_ahead']*100:.0f}% of draws")
