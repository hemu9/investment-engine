"""F-3: rerun SQ-4 on stored data (SQ-3 close set, BS-1, TTAN), compare with the original outputs, and underwrite the SQ-4 greens.

    python3 -I diagnostics/six_q/sq4_rerun.py screen    -> sq4_output.json, SQ4_CHANGES.md
    python3 -I diagnostics/six_q/sq4_rerun.py tenk      (10-Ks missing for new greens; SEC cap 600)
    python3 -I diagnostics/six_q/sq4_rerun.py underwrite -> sq4_uw.json
"""

import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "uw1"), str(HERE / "uw2"), str(HERE.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq4 as s4  # noqa: E402
import sixq_fetch as f  # noqa: E402
import uw1  # noqa: E402
import uw2  # noqa: E402
import uw2_checks  # noqa: E402

f.CAPS.update({"sec": 600})
RUN = dt.date(2026, 11, 10)
GREEN = "Price needs common growth"


def originals():
    sets = {"SQ-3": json.loads((HERE / "sixq3_output.json").read_text())["companies"],
            "BS-1": json.loads((HERE / "bs1" / "bs1_sq3.json").read_text()),
            "TTAN": {"TTAN": json.loads((HERE / "ttan" / "ttan_output.json").read_text())["sq3"]}}
    out = {}
    for name, comp in sets.items():
        for t, r in comp.items():
            if r.get("price") and t in uw1.CMAP:
                out[(name, t)] = r
    return out


def labels(r):
    q = lambda k, b=None: ((r.get(k) or {}).get(b) or {}).get("label") if b else (r.get(k) if isinstance(r.get(k), str) else (r.get(k) or {}).get("label"))  # noqa: E731
    return {"status": r.get("status"), "basis": r.get("basis"), "Q1s": q("Q1", "strict"), "Q1u": q("Q1", "upkeep"), "Q2": r.get("Q2"),
            "Q3": r.get("Q3"), "Q4": q("Q4"), "Q6s": q("Q6", "strict"), "Q6u": q("Q6", "upkeep"), "nso": r.get("not_screened_out"),
            "oc": (r.get("owner_cash_usd_m") or {}).get("strict")}


def screen():
    br = s1.base_rates()
    cpi = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
    res, changes = {}, []
    for (name, t), old in sorted(originals().items()):
        cik = uw1.CMAP[t]
        sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
        cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
        price = (old["price"]["session"], old["price"]["close"])
        try:
            new = s4.compute4(t, sub, cf, price, cpi["deflator_to_2015"], br, RUN)
        except Exception as exc:  # reported, not hidden
            new = {"ticker": t, "status": f"error: {type(exc).__name__}: {exc}"}
        new["group"] = old.get("group")
        res[f"{name}:{t}"] = new
        a, b = labels(old), labels(new)
        diff = {k: (a[k], b[k]) for k in a if a[k] != b[k] and not (k == "oc" and a[k] and b[k] and abs(a[k] - b[k]) <= 0.005 * max(abs(a[k]), abs(b[k])))}
        if diff:
            changes.append((name, t, diff, new.get("sq4", {})))
    (HERE / "sq4_output.json").write_text(json.dumps({"rules": "SQ4_RULES.md", "influence": "SHADOW_ONLY", "companies": res}, indent=1, sort_keys=True, default=str) + "\n")
    lines = ["# SQ-4 rerun: every change against the original outputs", "",
             f"Stored data only, {RUN}. {len(res)} companies rerun; {len(changes)} with any change. Owner cash shown in $M (strict); changes under 0.5% are ignored.", "",
             "| Set | Ticker | Changed fields (before → after) | SQ-4 notes |", "|---|---|---|---|"]
    for name, t, diff, n in changes:
        ds = "; ".join(f"{k}: {v[0]} → {v[1]}" for k, v in diff.items())
        lines.append(f"| {name} | {t} | {ds} | {'; '.join(n.get('notes', [])[:3])}{' …' if len(n.get('notes', [])) > 3 else ''} {n.get('D2', '')} |")
    (HERE / "SQ4_CHANGES.md").write_text("\n".join(lines) + "\n")
    print(len(res), "rerun;", len(changes), "changed")
    for name, t, diff, _ in changes:
        print(" ", name, t, {k: v for k, v in diff.items()})


def greens():
    o = json.loads((HERE / "sq4_output.json").read_text())["companies"]
    return {k: r for k, r in o.items() if r.get("status") == "included" and all(((r.get("Q1") or {}).get(b) or {}).get("label") == GREEN for b in ("strict", "upkeep"))}


def tenk():
    exc = f._excluded_ciks()
    for k in sorted(greens()):
        t = k.split(":")[1]
        if not s1.has_file(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm"):
            _, kk, doc = uw1.tenk(t)
            f._get("sec", f"https://www.sec.gov/Archives/edgar/data/{uw1.CMAP[t]}/{kk['accessionNumber'].replace('-', '')}/{doc}",
                   f"sec/filings/uw1/{t}_10k.htm", f"10-K {t} (SQ-4 rerun)", f.SEC_UA, exc)


def underwrite():
    br = s1.base_rates()
    out = {}
    for k, sq in sorted(greens().items()):
        t = k.split(":")[1]
        if not s1.has_file(f"data/six_q/raw/sec/filings/uw1/{t}_10k.htm"):
            out[k] = {"status": "10-K not on disk"}
            continue
        r = s4.underwrite4(t, sq, "close", br, RUN)
        if r["lopsided_on_price"]:
            r["uw2"] = uw2.stress(r)
            r["uw2_checks"] = uw2_checks.check(t, r["uw2"]["owner_cash_used_usd_m"])
        out[k] = r
        s = r["scenarios"]
        print(k, [s[x]["return_10y"] for x in ("bear", "base", "bull")], "lopsided", r["lopsided_on_price"],
              (r.get("uw2") or {}).get("S2_bear_return_from_mean3"), "basis", sq.get("basis"))
    (HERE / "sq4_uw.json").write_text(json.dumps({"rules": "SQ4_RULES.md", "influence": "SHADOW_ONLY", "companies": out}, indent=1, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    {"screen": screen, "tenk": tenk, "underwrite": underwrite}[sys.argv[1]]()
