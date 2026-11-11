"""TF-1 (TF1_PLAN.md): rescreen the 19 stale-figure companies with a date-based YTD fallback. Sensitivity only.

    python3 -I diagnostics/six_q/tf1/tf1.py screen   -> tf1_sq3.json
    python3 -I diagnostics/six_q/tf1/tf1.py tenk
    python3 -I diagnostics/six_q/tf1/tf1.py run      -> tf1_output.json
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ / "uw1"), str(SQ / "uw2"), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402
import uw2_checks  # noqa: E402

f.CAPS.update({"sec": 540})
_orig = s3.ytd_one
GREEN = "Price needs common growth"


def ytd_fallback(cf, concept, accn, cur_end):
    r = _orig(cf, concept, accn, cur_end)
    if r is not None:
        return r
    ce = s3.d(cur_end)
    fs = [x for x in s1.unit_facts(cf, concept, "USD") if x.get("start") and s1.days(x) is not None]
    starts = {}
    for x in fs:  # a fiscal-year boundary: some annual fact ends the day before x starts
        starts.setdefault(x["start"], []).append(x)
    ann_ends = {x["end"] for x in fs if 350 <= s1.days(x) <= 380}
    cur = [x for x in fs if abs((s3.d(x["end"]) - ce).days) <= 14 and (s3.d(x["start"]) - dt.timedelta(days=1)).isoformat() in ann_ends and s1.days(x) < 350]
    if not cur:
        return None
    c = max(cur, key=lambda x: (x["end"], x["filed"]))
    prior = [x for x in fs if 350 <= (s3.d(c["end"]) - s3.d(x["end"])).days <= 380 and abs(s1.days(x) - s1.days(c)) <= 10]
    if not prior:
        return None
    p = max(prior, key=lambda x: x["filed"])
    return {"cur": c["val"], "prior": p["val"], "days": s1.days(c), "fallback": True}


def stale_list():
    sw = json.loads((SQ / "ttm_sweep.json").read_text())["companies"]
    return sorted({k.split(":")[1] for k in sw})  # placeholder, replaced below


def targets():
    out = {}
    for path, name in ((SQ / "sixq3_output.json", "SQ-3"), (SQ / "bs1" / "bs1_sq3.json", "BS-1")):
        o = json.loads(path.read_text()); o = o.get("companies", o)
        for t, r in o.items():
            if r.get("status") == "included" and any("ttm_basis: FY0 (YTD missing" in x for x in r.get("flags", [])):
                out[t] = (name, r)
    return out


def screen():
    s3.ytd_one = ytd_fallback
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    out = {}
    for t, (src, old) in sorted(targets().items()):
        cik = uw1.CMAP[t]
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        price = (old["price"]["session"], old["price"]["close"])
        new = s3.compute3(t, sub, cf, price, cpi["deflator_to_2015"], br, dt.date(2026, 11, 10))
        new["group"] = old.get("group")
        lab = lambda r: tuple(((r.get("Q1") or {}).get(b) or {}).get("label") for b in ("strict", "upkeep"))  # noqa: E731
        out[t] = {"source": src, "basis_before": old.get("basis"), "basis_after": new.get("basis"), "Q1_before": lab(old), "Q1_after": lab(new),
                  "owner_cash_before_m": old["owner_cash_usd_m"]["strict"], "owner_cash_after_m": (new.get("owner_cash_usd_m") or {}).get("strict"),
                  "flags_after": new.get("flags"), "sq3_after": new}
        print(t, src, out[t]["basis_after"], "| oc", round(out[t]["owner_cash_before_m"]), "->", out[t]["owner_cash_after_m"] and round(out[t]["owner_cash_after_m"]),
              "|", out[t]["Q1_before"], "->", out[t]["Q1_after"])
    (HERE / "tf1_sq3.json").write_text(json.dumps({"plan": "TF1_PLAN.md", "influence": "SHADOW_ONLY (sensitivity)", "companies": out}, indent=1, sort_keys=True, default=str) + "\n")


def green(r):
    return r["sq3_after"].get("status") == "included" and all(x == GREEN for x in r["Q1_after"])


def tenk():
    T = json.loads((HERE / "tf1_sq3.json").read_text())["companies"]
    exc = f._excluded_ciks()
    for t in sorted(t for t, r in T.items() if green(r)):
        _, k, doc = uw1.tenk(t)
        local = f"sec/filings/uw1/{t}_10k.htm"
        if not s1.has_file(f"data/six_q/raw/{local}"):
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{uw1.CMAP[t]}/{k['accessionNumber'].replace('-', '')}/{doc}", local, f"10-K {t} (TF-1)", f.SEC_UA, exc)


def run():
    T = json.loads((HERE / "tf1_sq3.json").read_text())["companies"]
    br = s1.base_rates()
    out = {}
    for t in sorted(t for t, r in T.items() if green(r)):
        sq = T[t]["sq3_after"]
        r = uw1.underwrite(t, sq, "close", br)
        r["uw2"] = uw2.stress(r)
        r["uw2_checks"] = uw2_checks.check(t, r["uw2"]["owner_cash_used_usd_m"])
        out[t] = r
        s = r["scenarios"]
        print(t, [s[k]["return_10y"] for k in ("bear", "base", "bull")], "lopsided", r["lopsided_on_price"], "S2", r["uw2"]["S2_bear_return_from_mean3"])
    (HERE / "tf1_output.json").write_text(json.dumps({"plan": "TF1_PLAN.md", "influence": "SHADOW_ONLY (sensitivity)", "companies": out}, indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    {"screen": screen, "tenk": tenk, "run": run}[sys.argv[1]]()
